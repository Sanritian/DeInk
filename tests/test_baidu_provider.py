import base64
import io
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from app import pipeline, runtime_settings
from app.config import Settings
from app.providers import baidu_ocr
from app.providers.baidu_ocr import (
    BaiduHandwritingEraser,
    BaiduQuestionSplitter,
    bbox_from_qus_location,
    clear_token_cache,
)


def _png_bytes(size=(200, 300), color=(240, 240, 240)) -> bytes:
    image = Image.new("RGB", size, color)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class _FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
        self.ok = 200 <= status_code < 400
        self.text = json.dumps(payload, ensure_ascii=False)

    def json(self):
        return self._payload


class BaiduProviderTests(unittest.TestCase):
    def setUp(self):
        clear_token_cache()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cfg = Settings(
            data_dir=self.root,
            baidu_api_key="BAIDUKEY123456",
            baidu_secret_key="BAIDUSECRET123456",
        )
        self.image_path = self.root / "page.png"
        self.image_path.write_bytes(_png_bytes())

    def tearDown(self):
        clear_token_cache()
        self.tmp.cleanup()

    def test_bbox_from_qus_location_shapes(self):
        width, height = 600, 800
        self.assertEqual(
            bbox_from_qus_location([100, 50, 500, 150], width, height),
            [100, 50, 500, 150],
        )
        self.assertEqual(
            bbox_from_qus_location(
                [{"x": 10, "y": 20}, {"x": 210, "y": 20}, {"x": 210, "y": 80}, {"x": 10, "y": 80}],
                width,
                height,
            ),
            [10, 20, 210, 80],
        )
        self.assertEqual(
            bbox_from_qus_location([[10, 20], [110, 20], [110, 70], [10, 70]], width, height),
            [10, 20, 110, 70],
        )
        # [x, y, w, h] style when x2/y2 ordering is not usable
        self.assertEqual(
            bbox_from_qus_location([10, 20, 100, 50], 600, 40),
            [10, 20, 110, 40],
        )
        self.assertIsNone(bbox_from_qus_location([], width, height))
        self.assertIsNone(bbox_from_qus_location([5, 5, 0, 0], width, height))

    def test_access_token_cached_and_refreshed_on_invalid_token(self):
        calls = []

        def fake_post(url, params=None, data=None, headers=None, timeout=None):
            calls.append({"url": url, "params": params, "data": data})
            if url == baidu_ocr.BAIDU_OAUTH_URL:
                return _FakeResponse({"access_token": "token-A", "expires_in": 2592000})
            if len([c for c in calls if "paper_cut_edu" in c["url"]]) == 1:
                return _FakeResponse({"error_code": 110, "error_msg": "Access token invalid"})
            return _FakeResponse({"log_id": 7, "qus_result_num": 0})

        with patch("app.providers.baidu_ocr.requests.post", side_effect=fake_post):
            client = baidu_ocr.BaiduOcrClient(self.cfg.baidu_api_key, self.cfg.baidu_secret_key)
            result = client.post("/paper_cut_edu", {"image": "abc"})
        self.assertEqual(result["log_id"], 7)
        token_calls = [c for c in calls if c["url"] == baidu_ocr.BAIDU_OAUTH_URL]
        ocr_calls = [c for c in calls if "paper_cut_edu" in c["url"]]
        self.assertEqual(len(token_calls), 2)
        self.assertEqual(len(ocr_calls), 2)
        self.assertEqual(ocr_calls[0]["params"]["access_token"], "token-A")
        self.assertEqual(token_calls[0]["params"]["client_id"], self.cfg.baidu_api_key)

    def test_ocr_error_code_raises_runtime_error(self):
        def fake_post(url, params=None, data=None, headers=None, timeout=None):
            if url == baidu_ocr.BAIDU_OAUTH_URL:
                return _FakeResponse({"access_token": "token-A", "expires_in": 2592000})
            return _FakeResponse({"error_code": 17, "error_msg": "Open api daily request limit reached", "log_id": 99})

        with patch("app.providers.baidu_ocr.requests.post", side_effect=fake_post):
            with self.assertRaisesRegex(RuntimeError, r"error_code:17.*limit reached"):
                baidu_ocr.BaiduOcrClient("k", "s").post("/remove_handwriting_v2", {"image": "abc"})

    def test_missing_credentials_raise_clear_error(self):
        cfg = replace(self.cfg, baidu_api_key=None, baidu_secret_key=None)
        with self.assertRaisesRegex(RuntimeError, "BAIDU_OCR_API_KEY"):
            BaiduHandwritingEraser(cfg)
        with self.assertRaisesRegex(RuntimeError, "BAIDU_OCR_API_KEY"):
            BaiduQuestionSplitter(cfg)

    def test_eraser_sends_options_and_saves_png(self):
        captured = {}
        processed = base64.b64encode(_png_bytes((120, 90), (255, 255, 255))).decode("ascii")

        def fake_post(self_client, path, payload):
            captured["path"] = path
            captured["payload"] = payload
            return {"log_id": 12345, "image_processed": processed}

        runtime_settings.update_admin_settings(self.cfg, baidu_enable_detect=False, baidu_enable_ori=True)
        output = self.root / "cleaned.png"
        with patch.object(baidu_ocr.BaiduOcrClient, "post", fake_post):
            result = BaiduHandwritingEraser(self.cfg).erase(self.image_path, output)
        self.assertEqual(captured["path"], "/remove_handwriting_v2")
        self.assertEqual(captured["payload"]["enable_detect"], "false")
        self.assertEqual(captured["payload"]["enable_ori"], "1")
        self.assertIn("image", captured["payload"])
        self.assertTrue(output.exists())
        with Image.open(output) as image:
            self.assertEqual(image.size, (120, 90))
        self.assertEqual(result["request_id"], "12345")

    def test_splitter_parses_questions_and_saves_aligned_image(self):
        response = {
            "log_id": 888,
            "qus_result_num": 2,
            "qus_result": [
                {
                    "qus_type": 0,
                    "qus_location": [10, 20, 200, 20, 200, 120, 10, 120],
                    "elem_text": {"stem_text": "1. 下列说法正确的是", "option_text": "A. 甲 B. 乙"},
                },
                {
                    "qus_type": 3,
                    "qus_location": {"qus_location": [[20, 150], [180, 150], [180, 260], [20, 260]]},
                    "qus_element": [{"elem_word": [{"word": "2. 计算题"}]}],
                },
            ],
        }
        captured = {}

        def fake_post(self_client, path, payload):
            captured["path"] = path
            captured["payload"] = payload
            return response

        output = self.root / "question_pages" / "page-001.png"
        with patch.object(baidu_ocr.BaiduOcrClient, "post", fake_post):
            detected = BaiduQuestionSplitter(self.cfg).detect(self.image_path, 1, output)
        self.assertEqual(captured["path"], "/paper_cut_edu")
        self.assertEqual(captured["payload"]["splice_text"], "true")
        self.assertEqual(captured["payload"]["detect_direction"], "false")
        self.assertEqual(captured["payload"]["enhance"], "false")
        self.assertTrue(output.exists())
        self.assertTrue(output.with_suffix(".json").exists())
        with Image.open(output) as image:
            self.assertEqual(image.size, (200, 300))
        self.assertEqual((detected.width, detected.height), (200, 300))
        self.assertEqual(detected.request_id, "888")
        self.assertEqual(len(detected.questions), 2)
        first, second = detected.questions
        self.assertEqual(first.bbox, [10, 20, 200, 120])
        self.assertEqual(first.label, "1")
        self.assertEqual(first.source, "baidu")
        self.assertIn("下列说法正确", first.text)
        self.assertEqual(second.bbox, [20, 150, 180, 260])
        self.assertEqual(second.label, "2")
        self.assertEqual(second.text, "2. 计算题")

    def test_splitter_raises_when_no_question_detected(self):
        def fake_post(self_client, path, payload):
            return {"log_id": 1, "qus_result_num": 0, "qus_result": []}

        output = self.root / "q.png"
        with patch.object(baidu_ocr.BaiduOcrClient, "post", fake_post):
            with self.assertRaisesRegex(RuntimeError, "未识别到题目区域"):
                BaiduQuestionSplitter(self.cfg).detect(self.image_path, 1, output)

    def test_admin_settings_override_providers_and_baidu_credentials(self):
        self.assertEqual(runtime_settings.get_clean_provider(self.cfg), "tencent")
        self.assertEqual(runtime_settings.get_question_provider(self.cfg), "tencent")
        self.assertTrue(runtime_settings.get_baidu_options(self.cfg)["enable_detect"])
        self.assertFalse(runtime_settings.get_baidu_options(self.cfg)["enable_ori"])

        updated = runtime_settings.update_admin_settings(
            self.cfg,
            clean_provider="baidu",
            question_provider="baidu",
            baidu_api_key="AdminKey9999",
            baidu_secret_key="AdminSecret8888",
            baidu_enable_detect=False,
            baidu_enable_ori=True,
        )
        self.assertEqual(updated["clean_provider"], "baidu")
        self.assertEqual(updated["question_provider"], "baidu")
        self.assertTrue(updated["baidu_configured"])
        self.assertEqual(updated["baidu_api_key_masked"], "Admi****9999")
        self.assertEqual(updated["baidu_secret_key_masked"], "Ad****88")
        self.assertNotIn("AdminSecret8888", json.dumps(updated, ensure_ascii=False))
        self.assertFalse(updated["baidu_enable_detect"])
        self.assertTrue(updated["baidu_enable_ori"])

        applied = runtime_settings.apply_baidu_credentials(self.cfg)
        self.assertEqual(applied.baidu_api_key, "AdminKey9999")
        self.assertEqual(applied.baidu_secret_key, "AdminSecret8888")
        self.assertEqual(runtime_settings.get_clean_provider(self.cfg), "baidu")

        # blank credentials keep current values
        keep = runtime_settings.update_admin_settings(self.cfg, baidu_api_key="  ", baidu_secret_key=None)
        self.assertEqual(keep["baidu_api_key_masked"], "Admi****9999")

        with self.assertRaisesRegex(ValueError, "tencent 或 baidu"):
            runtime_settings.update_admin_settings(self.cfg, clean_provider="other")
        with self.assertRaisesRegex(ValueError, "tencent 或 baidu"):
            runtime_settings.update_admin_settings(self.cfg, question_provider="other")
        with self.assertRaisesRegex(ValueError, "格式不正确"):
            runtime_settings.update_admin_settings(self.cfg, baidu_api_key="bad key!")
        with self.assertRaisesRegex(ValueError, "布尔值"):
            runtime_settings.update_admin_settings(self.cfg, baidu_enable_detect="yes")
        with self.assertRaisesRegex(ValueError, "布尔值"):
            runtime_settings.update_admin_settings(self.cfg, baidu_enable_ori=1)

        cleared = runtime_settings.update_admin_settings(self.cfg, clear_baidu_credentials=True)
        self.assertEqual(cleared["baidu_api_key_source"], "env")
        self.assertEqual(cleared["baidu_api_key_masked"], "BAID****3456")
        env_applied = runtime_settings.apply_baidu_credentials(self.cfg)
        self.assertEqual(env_applied.baidu_api_key, self.cfg.baidu_api_key)
        # Without .env credentials either, clearing admin creds ends up unconfigured.
        bare_cfg = replace(self.cfg, baidu_api_key=None, baidu_secret_key=None)
        self.assertFalse(runtime_settings.get_admin_settings(bare_cfg)["baidu_configured"])


    def test_provider_tunable_params_defaults_and_overrides(self):
        self.assertEqual(
            runtime_settings.get_tencent_erase_options(self.cfg),
            {"crop": False, "deskew": False, "sharpen": False, "color": True},
        )
        self.assertEqual(
            runtime_settings.get_tencent_question_options(self.cfg),
            {"enable_image_crop": True, "only_detect_border": False, "use_new_model": True, "allow_cross_column": False},
        )
        self.assertEqual(
            runtime_settings.get_baidu_question_options(self.cfg),
            {"detect_direction": False, "enhance": False, "splice_text": True, "words_type": "handprint_mix"},
        )
        updated = runtime_settings.update_admin_settings(
            self.cfg,
            tencent_erase_crop=True,
            tencent_erase_deskew=True,
            tencent_erase_sharpen=True,
            tencent_erase_color=False,
            tencent_q_enable_image_crop=False,
            tencent_q_only_border=True,
            tencent_q_use_new_model=False,
            tencent_q_allow_cross_column=True,
            baidu_q_detect_direction=True,
            baidu_q_enhance=True,
            baidu_q_splice_text=False,
            baidu_q_words_type="handwring_only",
        )
        self.assertTrue(updated["tencent_erase_crop"])
        self.assertFalse(updated["tencent_erase_color"])
        self.assertFalse(updated["tencent_q_use_new_model"])
        self.assertTrue(updated["tencent_q_allow_cross_column"])
        self.assertEqual(updated["baidu_q_words_type"], "handwring_only")
        self.assertEqual(
            runtime_settings.get_tencent_erase_options(self.cfg),
            {"crop": True, "deskew": True, "sharpen": True, "color": False},
        )
        self.assertEqual(
            runtime_settings.get_tencent_question_options(self.cfg),
            {"enable_image_crop": False, "only_detect_border": True, "use_new_model": False, "allow_cross_column": True},
        )
        self.assertEqual(
            runtime_settings.get_baidu_question_options(self.cfg),
            {"detect_direction": True, "enhance": True, "splice_text": False, "words_type": "handwring_only"},
        )
        with self.assertRaisesRegex(ValueError, "布尔值"):
            runtime_settings.update_admin_settings(self.cfg, tencent_erase_crop="yes")
        with self.assertRaisesRegex(ValueError, "handprint_mix 或 handwring_only"):
            runtime_settings.update_admin_settings(self.cfg, baidu_q_words_type="invalid")

    def test_tencent_eraser_payload_uses_tunable_options(self):
        runtime_settings.update_admin_settings(
            self.cfg,
            tencent_erase_crop=True,
            tencent_erase_deskew=False,
            tencent_erase_sharpen=True,
            tencent_erase_color=False,
        )
        eraser = pipeline.TencentHandwritingEraser.__new__(pipeline.TencentHandwritingEraser)
        eraser.options = runtime_settings.get_tencent_erase_options(self.cfg)
        captured = {}
        png = _png_bytes((40, 40))

        def fake_call(action, payload):
            captured["action"] = action
            captured["payload"] = payload
            return {"RequestId": "req-1", "ImageBase64": base64.b64encode(png).decode("ascii")}

        eraser._call = fake_call
        output = self.root / "tc-cleaned.png"
        result = eraser.erase(self.image_path, output)
        self.assertEqual(captured["action"], "EraseHandwrittenImageOCR")
        payload = captured["payload"]
        self.assertEqual(payload["Crop"], 1)
        self.assertEqual(payload["Deskew"], 0)
        self.assertEqual(payload["Sharpen"], 1)
        self.assertEqual(payload["Grayscale"], 0)
        self.assertIn("ImageBase64", payload)
        self.assertTrue(output.exists())
        self.assertEqual(result["request_id"], "req-1")

    def test_tencent_splitter_request_uses_tunable_options(self):
        runtime_settings.update_admin_settings(
            self.cfg,
            tencent_q_enable_image_crop=False,
            tencent_q_only_border=True,
            tencent_q_use_new_model=False,
            tencent_q_allow_cross_column=True,
        )
        splitter = pipeline.TencentQuestionSplitter.__new__(pipeline.TencentQuestionSplitter)
        splitter.options = runtime_settings.get_tencent_question_options(self.cfg)
        splitter.use_new_model = splitter.options["use_new_model"]
        captured = {}

        class _Stop(Exception):
            pass

        class FakeClient:
            def QuestionSplitOCR(self, req):
                captured["req"] = req
                raise _Stop()

        splitter.client = FakeClient()
        with patch("app.pipeline.image_base64_under_limit", return_value="BASE64"):
            with self.assertRaises(_Stop):
                splitter.detect(self.image_path, 1, self.root / "q.png")
        req = captured["req"]
        self.assertEqual(req.ImageBase64, "BASE64")
        self.assertFalse(req.EnableImageCrop)
        self.assertTrue(req.EnableOnlyDetectBorder)
        self.assertFalse(req.UseNewModel)
        self.assertTrue(req.AllowCrossColumn)

    def test_baidu_splitter_payload_uses_tunable_options(self):
        runtime_settings.update_admin_settings(
            self.cfg,
            baidu_q_detect_direction=True,
            baidu_q_enhance=True,
            baidu_q_splice_text=False,
            baidu_q_words_type="handwring_only",
        )
        captured = {}

        def fake_post(self_client, path, payload):
            captured["payload"] = payload
            return {
                "log_id": 1,
                "qus_result_num": 1,
                "qus_result": [
                    {
                        "qus_location": [10, 10, 150, 100],
                        "qus_element": [{"elem_word": [{"word": "1. 题目"}]}],
                    }
                ],
            }

        splitter = BaiduQuestionSplitter(self.cfg)
        with patch.object(baidu_ocr.BaiduOcrClient, "post", fake_post):
            splitter.detect(self.image_path, 1, self.root / "bq.png")
        payload = captured["payload"]
        self.assertEqual(payload["detect_direction"], "true")
        self.assertEqual(payload["enhance"], "true")
        self.assertEqual(payload["splice_text"], "false")
        self.assertEqual(payload["words_type"], "handwring_only")
        self.assertEqual(payload["only_split"], "false")

    def test_pipeline_factories_switch_between_tencent_and_baidu(self):
        cfg = replace(
            self.cfg,
            tencent_secret_id="AKIDtest0123456789",
            tencent_secret_key="testSecretKey0123456789",
        )
        self.assertIsInstance(pipeline._create_handwriting_eraser(cfg), pipeline.TencentHandwritingEraser)
        self.assertIsInstance(pipeline._create_question_splitter(cfg), pipeline.TencentQuestionSplitter)
        runtime_settings.update_admin_settings(self.cfg, clean_provider="baidu", question_provider="baidu")
        self.assertIsInstance(pipeline._create_handwriting_eraser(cfg), BaiduHandwritingEraser)
        self.assertIsInstance(pipeline._create_question_splitter(cfg), BaiduQuestionSplitter)


if __name__ == "__main__":
    unittest.main()
