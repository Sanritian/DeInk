import io
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

from app import api_keys, auth, credits, pipeline, runtime_settings, storage
from app.config import settings
from app.pipeline import PageInfo


def png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (40, 50), "white").save(buffer, format="PNG")
    return buffer.getvalue()


class HardeningTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cfg = replace(
            settings,
            data_dir=self.root,
            signup_credits=10,
            auto_crop_images=False,
            enhance_print_background=False,
        )
        self.auth_patch = patch.object(auth, "settings", self.cfg)
        self.auth_patch.start()

    def tearDown(self):
        self.auth_patch.stop()
        self.temp.cleanup()

    def test_corrupt_critical_files_raise_and_logs_are_lenient(self):
        for name, reader in (
            ("api_keys.json", lambda: api_keys.load_api_keys(self.cfg)),
            ("app_settings.json", lambda: runtime_settings.load_settings_overrides(self.cfg)),
            ("redeem_codes.json", lambda: credits._load_codes()),
            ("users.json", lambda: auth.load_user_store()),
        ):
            path = self.root / name
            path.write_text("{broken", encoding="utf-8")
            with self.subTest(name=name):
                with self.assertRaises(storage.CorruptDataError):
                    reader()
            path.unlink()

        (self.root / "credit_logs.json").write_text("{broken", encoding="utf-8")
        self.assertEqual(credits._load_logs(), [])

    def test_upload_size_limits(self):
        with patch.object(pipeline, "MAX_UPLOAD_FILE_BYTES", 50):
            with self.assertRaisesRegex(ValueError, "单个上传文件不能超过 25MB"):
                pipeline.create_job([(io.BytesIO(b"x" * 100), "big.png")], {"username": "u", "phone": "13800000000"}, self.cfg)
        with patch.object(pipeline, "MAX_UPLOAD_TOTAL_BYTES", 30), patch.object(pipeline, "MAX_UPLOAD_FILE_BYTES", 25):
            with self.assertRaisesRegex(ValueError, "总大小不能超过 100MB"):
                pipeline.create_job(
                    [(io.BytesIO(b"x" * 20), "a.png"), (io.BytesIO(b"x" * 20), "b.png")],
                    {"username": "u", "phone": "13800000000"},
                    self.cfg,
                )
        self.assertEqual(list((self.root / "jobs").glob("*/*/*")) if (self.root / "jobs").exists() else [], [])

    def test_decode_mask_validation(self):
        with self.assertRaisesRegex(ValueError, "不合法"):
            pipeline._decode_mask("not-base64!!")
        with self.assertRaisesRegex(ValueError, "过大"):
            with patch.object(pipeline, "MAX_MASK_BASE64_CHARS", 4):
                pipeline._decode_mask("aGVsbG8=")
        with self.assertRaisesRegex(ValueError, "尺寸超出限制"):
            with patch.object(pipeline, "MAX_MASK_SIDE", 10):
                import base64

                pipeline._decode_mask(base64.b64encode(png_bytes()).decode("ascii"))

    def test_detect_report_tracks_succeeded_and_failed_pages(self):
        job_id, owner = "1234567890abcdef", "13800000000"
        job_dir = self.root / "jobs" / "by-user" / owner / job_id
        (job_dir / "cleaned_pages").mkdir(parents=True)
        for page in (1, 2):
            Image.new("RGB", (40, 50), "white").save(job_dir / "cleaned_pages" / f"page-{page:03d}.png")
        meta = {
            "job_id": job_id,
            "owner": {"username": "u", "phone": owner},
            "pages": [vars(PageInfo(1, "original", "cleaned", 40, 50)), vars(PageInfo(2, "original", "cleaned", 40, 50))],
            "questions": [
                {"id": "p2-q1", "page": 2, "index": 1, "label": "1", "bbox": [0, 0, 10, 10], "text": "", "source": "tencent"}
            ],
            "ocr_usage": {},
        }
        (job_dir / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        (job_dir / "question_pages").mkdir()
        Image.new("RGB", (40, 50), "black").save(job_dir / "question_pages" / "page-002.png")

        class Splitter:
            provider = "tencent"

            def detect(self, *, image_path, page, output_path):
                if page == 2:
                    raise RuntimeError("page 2 failed")
                Image.new("RGB", (40, 50), "black").save(output_path)
                return SimpleNamespace(width=40, height=50, questions=[], request_id="req-1")

        with patch.object(pipeline, "_create_question_splitter", return_value=Splitter()):
            result, succeeded, failed = pipeline.detect_job_questions_report(job_id, owner, self.cfg)
        self.assertEqual(succeeded, [1])
        self.assertEqual(failed, [2])
        self.assertEqual(result["pages"][0]["question_image_url"], "/api/jobs/{job_id}/question-pages/1")
        self.assertIsNone(result["pages"][1]["question_image_url"])
        self.assertEqual(result["questions"], [])
        self.assertFalse((job_dir / "question_pages" / "page-002.png").exists())
        self.assertIn("page 2 failed", result["pages"][1]["question_error"])

    def test_export_rejects_unknown_question_id(self):
        job_id, owner = "1234567890abcdef", "13800000000"
        job_dir = self.root / "jobs" / "by-user" / owner / job_id
        (job_dir / "cleaned_pages").mkdir(parents=True)
        Image.new("RGB", (40, 50), "white").save(job_dir / "cleaned_pages" / "page-001.png")
        meta = {
            "job_id": job_id,
            "pages": [vars(PageInfo(1, "original", "cleaned", 40, 50))],
            "questions": [
                {"id": "p1-q1", "page": 1, "index": 1, "label": "1", "bbox": [0, 0, 10, 10], "text": "", "source": "tencent"}
            ],
        }
        (job_dir / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "部分题目不存在"):
            pipeline.export_images(job_id, owner, ["p1-missing"], cfg=self.cfg)
        with self.assertRaisesRegex(ValueError, "部分题目不存在"):
            pipeline.export_pdf(job_id, owner, ["p1-missing"], cfg=self.cfg)


if __name__ == "__main__":
    unittest.main()
