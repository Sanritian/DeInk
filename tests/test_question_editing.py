import io
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from app.config import settings
from app.pipeline import (
    Question,
    add_manual_question,
    create_job,
    delete_questions,
    detect_job_questions,
    job_summary,
    list_user_jobs,
    merge_questions,
    ocr_usage_summary,
    read_json,
    retry_clean_page,
    retry_question_page,
    write_json,
)
from app.providers.tencent_ocr import QuestionDetection


class FakeEraser:
    fail_pages: set[int] = set()

    def __init__(self, cfg):
        self.cfg = cfg

    def erase(self, image_path: Path, output_path: Path) -> dict:
        page = int(image_path.stem.split("-")[-1])
        if page in type(self).fail_pages:
            raise RuntimeError(f"erase failed page {page}")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(image_path) as image:
            image.convert("RGB").save(output_path, format="PNG")
        return {"request_id": f"req-erase-{page}", "bytes": output_path.stat().st_size}


class FakeSplitter:
    fail_pages: set[int] = set()
    calls: list[int] = []

    def __init__(self, cfg):
        self.cfg = cfg

    def detect(self, *, image_path: Path, page: int, output_path: Path) -> QuestionDetection:
        type(self).calls.append(page)
        if page in type(self).fail_pages:
            raise RuntimeError(f"detect failed page {page}")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(image_path) as image:
            image.convert("RGB").save(output_path, format="PNG")
        output_path.with_suffix(".json").write_text(json.dumps({"RequestId": f"req-detect-{page}"}))
        return QuestionDetection(
            questions=[
                Question(
                    id=f"p{page}-q1",
                    page=page,
                    index=1,
                    label="1",
                    bbox=[10, 10, 80, 60],
                    text="",
                    source="tencent",
                )
            ],
            width=200,
            height=300,
            request_id=f"req-detect-{page}",
        )


def png_upload(name: str, size=(100, 120)):
    buffer = io.BytesIO()
    Image.new("RGB", size, "white").save(buffer, format="PNG")
    buffer.seek(0)
    return (buffer, name)


class QuestionEditingTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cfg = replace(
            settings,
            data_dir=self.root,
            auto_crop_images=False,
            enhance_print_background=False,
        )
        self.owner = {"username": "tester", "phone": "13900000000"}
        FakeEraser.fail_pages = set()
        FakeSplitter.fail_pages = set()
        FakeSplitter.calls = []

    def tearDown(self):
        self.temp.cleanup()

    def make_job(self, pages: int = 2) -> dict:
        uploads = [png_upload(f"page-{index}.png") for index in range(1, pages + 1)]
        with patch("app.pipeline.TencentHandwritingEraser", FakeEraser):
            return create_job(uploads, self.owner, cfg=self.cfg)

    def job_dir(self, job_id: str) -> Path:
        return self.root / "jobs" / "by-user" / self.owner["phone"] / job_id

    def test_cleaning_failure_is_per_page_and_single_page_retry_works(self):
        FakeEraser.fail_pages = {2}
        with patch("app.pipeline.TencentHandwritingEraser", FakeEraser):
            metadata = create_job(
                [png_upload("page-1.png"), png_upload("page-2.png")], self.owner, cfg=self.cfg
            )
        first, second = metadata["pages"]
        self.assertTrue(first["cleaned_available"])
        self.assertIsNone(first["cleaned_error"])
        self.assertFalse(second["cleaned_available"])
        self.assertIn("erase failed page 2", second["cleaned_error"])
        self.assertTrue((self.job_dir(metadata["job_id"]) / "cleaned_pages/page-001.png").exists())
        self.assertFalse((self.job_dir(metadata["job_id"]) / "cleaned_pages/page-002.png").exists())
        cleaning = {item["page"]: item for item in metadata["cleaning"]["pages"]}
        self.assertEqual(cleaning[1]["request_id"], "req-erase-1")
        self.assertIn("error", cleaning[2])
        usage = metadata["ocr_usage"]
        self.assertEqual((usage["erase_calls"], usage["erase_failed"]), (2, 1))
        self.assertEqual((usage["total_calls"], usage["failed_calls"]), (2, 1))
        self.assertEqual(len(usage["records"]), 2)
        self.assertEqual(usage["records"][1]["status"], "failed")
        summary = job_summary(metadata, self.job_dir(metadata["job_id"]))
        self.assertEqual((summary["ocr_calls"], summary["ocr_failed_calls"]), (2, 1))
        self.assertEqual(list_user_jobs(self.owner["phone"], cfg=self.cfg)[0]["ocr_calls"], 2)

        FakeEraser.fail_pages = set()
        with patch("app.pipeline.TencentHandwritingEraser", FakeEraser):
            retried = retry_clean_page(metadata["job_id"], self.owner["phone"], 2, cfg=self.cfg)
        second = retried["pages"][1]
        self.assertTrue(second["cleaned_available"])
        self.assertIsNone(second["cleaned_error"])
        self.assertTrue((self.job_dir(metadata["job_id"]) / "cleaned_pages/page-002.png").exists())
        cleaning = {item["page"]: item for item in retried["cleaning"]["pages"]}
        self.assertEqual(cleaning[2]["request_id"], "req-erase-2")
        usage = retried["ocr_usage"]
        self.assertEqual((usage["erase_calls"], usage["erase_failed"]), (3, 1))
        self.assertEqual(len(usage["records"]), 3)

    def test_failed_retry_keeps_existing_cleaned_page_and_records_failure(self):
        metadata = self.make_job(pages=1)
        job_id = metadata["job_id"]
        page_file = self.job_dir(job_id) / "cleaned_pages/page-001.png"
        before = page_file.read_bytes()
        FakeEraser.fail_pages = {1}
        with patch("app.pipeline.TencentHandwritingEraser", FakeEraser):
            with self.assertRaisesRegex(RuntimeError, "erase failed page 1"):
                retry_clean_page(job_id, self.owner["phone"], 1, cfg=self.cfg)
        saved = read_json(self.job_dir(job_id) / "meta.json")
        self.assertTrue(saved["pages"][0]["cleaned_available"])
        self.assertIn("erase failed page 1", saved["pages"][0]["cleaned_error"])
        self.assertEqual(page_file.read_bytes(), before)
        self.assertEqual(saved["ocr_usage"]["erase_failed"], 1)
        self.assertEqual(saved["ocr_usage"]["erase_calls"], 2)

    def test_detection_partial_failure_then_retry_single_page_and_reuse_cache(self):
        metadata = self.make_job(pages=2)
        job_id = metadata["job_id"]
        FakeSplitter.fail_pages = {2}
        with patch("app.pipeline.TencentQuestionSplitter", FakeSplitter):
            result = detect_job_questions(job_id, self.owner["phone"], cfg=self.cfg)
        page1, page2 = result["pages"]
        self.assertIsNotNone(page1["question_image_url"])
        self.assertIsNone(page2["question_image_url"])
        self.assertIn("detect failed page 2", page2["question_error"])
        self.assertFalse(result["questions_detected"])
        self.assertEqual([item["id"] for item in result["questions"]], ["p1-q1"])
        self.assertTrue((self.job_dir(job_id) / "question_pages/page-001.png").exists())
        self.assertFalse((self.job_dir(job_id) / "question_pages/page-002.png").exists())
        usage = result["ocr_usage"]
        self.assertEqual((usage["erase_calls"], usage["detect_calls"], usage["detect_failed"]), (2, 2, 1))
        self.assertEqual((usage["total_calls"], usage["failed_calls"]), (4, 1))

        FakeSplitter.fail_pages = set()
        FakeSplitter.calls = []
        with patch("app.pipeline.TencentQuestionSplitter", FakeSplitter):
            retried = retry_question_page(job_id, self.owner["phone"], 2, cfg=self.cfg)
        self.assertEqual(FakeSplitter.calls, [2])
        page1, page2 = retried["pages"]
        self.assertIsNone(page1["question_error"])
        self.assertIsNone(page2["question_error"])
        self.assertIsNotNone(page2["question_image_url"])
        self.assertTrue(retried["questions_detected"])
        self.assertEqual(sorted(item["id"] for item in retried["questions"]), ["p1-q1", "p2-q1"])
        usage = retried["ocr_usage"]
        self.assertEqual((usage["detect_calls"], usage["detect_failed"]), (3, 1))
        self.assertEqual((usage["total_calls"], usage["failed_calls"]), (5, 1))
        self.assertEqual(usage["records"][-1]["request_id"], "req-detect-2")

        FakeSplitter.calls = []
        with patch("app.pipeline.TencentQuestionSplitter", FakeSplitter):
            cached = detect_job_questions(job_id, self.owner["phone"], cfg=self.cfg)
        self.assertEqual(FakeSplitter.calls, [])
        self.assertEqual(cached["ocr_usage"]["detect_calls"], 3)
        self.assertTrue(cached["questions_detected"])

    def test_force_redetection_replaces_existing_questions(self):
        metadata = self.make_job(pages=2)
        job_id = metadata["job_id"]
        with patch("app.pipeline.TencentQuestionSplitter", FakeSplitter):
            first = detect_job_questions(job_id, self.owner["phone"], cfg=self.cfg)
        self.assertEqual(sorted(item["id"] for item in first["questions"]), ["p1-q1", "p2-q1"])
        self.assertEqual(first["ocr_usage"]["detect_calls"], 2)

        meta_path = self.job_dir(job_id) / "meta.json"
        meta = read_json(meta_path)
        meta["questions"][0]["label"] = "旧题号"
        write_json(meta_path, meta)

        FakeSplitter.calls = []
        with patch("app.pipeline.TencentQuestionSplitter", FakeSplitter):
            forced = detect_job_questions(job_id, self.owner["phone"], cfg=self.cfg, force=True)
        self.assertEqual(FakeSplitter.calls, [1, 2])
        self.assertEqual(forced["ocr_usage"]["detect_calls"], 4)
        self.assertEqual(forced["questions"][0]["label"], "1")
        self.assertEqual(sorted(item["id"] for item in forced["questions"]), ["p1-q1", "p2-q1"])

        FakeSplitter.calls = []
        with patch("app.pipeline.TencentQuestionSplitter", FakeSplitter):
            cached = detect_job_questions(job_id, self.owner["phone"], cfg=self.cfg)
        self.assertEqual(FakeSplitter.calls, [])
        self.assertEqual(cached["ocr_usage"]["detect_calls"], 4)

    def test_all_detection_pages_failing_still_persists_page_errors(self):
        metadata = self.make_job(pages=2)
        job_id = metadata["job_id"]
        FakeSplitter.fail_pages = {1, 2}
        with patch("app.pipeline.TencentQuestionSplitter", FakeSplitter):
            with self.assertRaisesRegex(RuntimeError, "题目识别失败"):
                detect_job_questions(job_id, self.owner["phone"], cfg=self.cfg)
        saved = read_json(self.job_dir(job_id) / "meta.json")
        self.assertTrue(all("detect failed" in page["question_error"] for page in saved["pages"]))
        self.assertEqual((saved["ocr_usage"]["detect_calls"], saved["ocr_usage"]["detect_failed"]), (2, 2))

    def test_retrying_one_page_cleaning_keeps_other_page_detection(self):
        metadata = self.make_job(pages=2)
        job_id = metadata["job_id"]
        with patch("app.pipeline.TencentQuestionSplitter", FakeSplitter):
            detected = detect_job_questions(job_id, self.owner["phone"], cfg=self.cfg)
        self.assertTrue(detected["questions_detected"])
        with patch("app.pipeline.TencentHandwritingEraser", FakeEraser):
            updated = retry_clean_page(job_id, self.owner["phone"], 2, cfg=self.cfg)
        page1, page2 = updated["pages"]
        self.assertIsNotNone(page1["question_image_url"])
        self.assertEqual([item["id"] for item in updated["questions"]], ["p1-q1"])
        self.assertIsNone(page2["question_image_url"])
        self.assertFalse(updated["questions_detected"])
        self.assertTrue((self.job_dir(job_id) / "question_pages/page-001.png").exists())
        self.assertFalse((self.job_dir(job_id) / "question_pages/page-002.png").exists())
        self.assertEqual(updated["ocr_usage"]["erase_calls"], 3)

    def test_manual_add_delete_merge_use_question_geometry_and_clear_exports(self):
        metadata = self.make_job(pages=1)
        job_id = metadata["job_id"]
        with patch("app.pipeline.TencentQuestionSplitter", FakeSplitter):
            detect_job_questions(job_id, self.owner["phone"], cfg=self.cfg)
        job_dir = self.job_dir(job_id)
        saved = read_json(job_dir / "meta.json")
        saved["last_export"] = {"created_at": 1, "regions": [], "question_ids": []}
        write_json(job_dir / "meta.json", saved)
        (job_dir / "output.pdf").write_bytes(b"%PDF")
        (job_dir / "images").mkdir(exist_ok=True)
        Image.new("RGB", (10, 10)).save(job_dir / "images/page-001.png")

        added = add_manual_question(
            job_id, self.owner["phone"], 1, [150, 250, 250, 350], "补充题", cfg=self.cfg
        )
        manual = next(item for item in added["questions"] if item["source"] == "manual")
        self.assertEqual(manual["id"], "p1-m1")
        self.assertEqual(manual["bbox"], [150, 250, 200, 300])
        self.assertEqual(manual["label"], "补充题")
        self.assertEqual(manual["index"], 2)
        self.assertNotIn("last_export", added)
        self.assertFalse((job_dir / "output.pdf").exists())
        self.assertFalse((job_dir / "images").exists())
        persisted = read_json(job_dir / "meta.json")
        self.assertEqual(len(persisted["questions"]), 2)

        second = add_manual_question(job_id, self.owner["phone"], 1, [20, 120, 150, 200], cfg=self.cfg)
        second_manual = next(item for item in second["questions"] if item["id"] == "p1-m2")
        self.assertEqual(second_manual["label"], "新增3")

        merged = merge_questions(
            job_id, self.owner["phone"], ["p1-q1", "p1-m1"], cfg=self.cfg
        )
        self.assertEqual(len(merged["questions"]), 2)
        merged_item = next(item for item in merged["questions"] if item["id"] == "p1-q1")
        self.assertEqual(merged_item["source"], "merged")
        self.assertEqual(merged_item["bbox"], [10, 10, 200, 300])
        self.assertEqual(merged_item["label"], "1-补充题")

        deleted = delete_questions(job_id, self.owner["phone"], ["p1-m2"], cfg=self.cfg)
        self.assertEqual([item["id"] for item in deleted["questions"]], ["p1-q1"])
        self.assertEqual(len(read_json(job_dir / "meta.json")["questions"]), 1)

    def test_manual_question_validation_and_cross_page_merge(self):
        metadata = self.make_job(pages=2)
        job_id = metadata["job_id"]
        with self.assertRaisesRegex(ValueError, "不存在"):
            add_manual_question(job_id, self.owner["phone"], 3, [1, 1, 30, 30], cfg=self.cfg)
        with self.assertRaisesRegex(ValueError, "太小"):
            add_manual_question(job_id, self.owner["phone"], 1, [10, 10, 20, 20], cfg=self.cfg)
        with self.assertRaisesRegex(ValueError, "至少选择两个"):
            merge_questions(job_id, self.owner["phone"], ["p1-m1"], cfg=self.cfg)
        with self.assertRaisesRegex(ValueError, "不存在"):
            delete_questions(job_id, self.owner["phone"], ["missing"], cfg=self.cfg)
        add_manual_question(job_id, self.owner["phone"], 1, [10, 10, 80, 60], cfg=self.cfg)
        add_manual_question(job_id, self.owner["phone"], 2, [10, 10, 80, 60], cfg=self.cfg)
        with self.assertRaisesRegex(ValueError, "同一页"):
            merge_questions(job_id, self.owner["phone"], ["p1-m1", "p2-m1"], cfg=self.cfg)

    def test_legacy_metadata_derives_ocr_usage(self):
        meta = {
            "job_id": "0123456789abcdef",
            "pages": [
                {"page": 1, "question_image_url": "/api/jobs/{job_id}/question-pages/1"},
                {"page": 2},
            ],
            "cleaning": {
                "pages": [
                    {"page": 1, "request_id": "r1"},
                    {"page": 2, "error": "failed"},
                ]
            },
        }
        usage = ocr_usage_summary(meta)
        self.assertEqual((usage["erase_calls"], usage["erase_failed"]), (2, 1))
        self.assertEqual((usage["detect_calls"], usage["detect_failed"]), (1, 0))
        self.assertEqual((usage["total_calls"], usage["failed_calls"]), (3, 1))


if __name__ == "__main__":
    unittest.main()
