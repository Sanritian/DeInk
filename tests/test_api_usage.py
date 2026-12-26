import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from app import api_usage, pipeline
from app.config import Settings


class ApiUsageLedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = Settings(data_dir=Path(self.tmp.name))
        # Fixed "now" at local noon to stay independent of test run hour.
        now = time.time()
        local = time.localtime(now)
        self.now = int(time.mktime((local.tm_year, local.tm_mon, local.tm_mday, 12, 0, 0, 0, 0, -1)))
        self.day = time.strftime("%Y-%m-%d", time.localtime(self.now))

    def tearDown(self):
        self.tmp.cleanup()

    def test_record_and_summarize_by_provider_and_action(self):
        api_usage.record_api_call(
            "baidu", "erase", True, page=1, job_id="job-1", owner_phone="13800000000",
            request_id="log-1", cfg=self.cfg, now=self.now,
        )
        api_usage.record_api_call(
            "baidu", "erase", False, page=2, job_id="job-1", owner_phone="13800000000",
            error="limit reached", cfg=self.cfg, now=self.now + 5,
        )
        api_usage.record_api_call("baidu", "detect", True, page=1, cfg=self.cfg, now=self.now + 10)
        api_usage.record_api_call("tencent", "detect", True, page=3, request_id="req-9", cfg=self.cfg, now=self.now + 15)
        # Invalid entries are ignored.
        self.assertIsNone(api_usage.record_api_call("other", "erase", True, cfg=self.cfg, now=self.now))
        self.assertIsNone(api_usage.record_api_call("tencent", "unknown", True, cfg=self.cfg, now=self.now))

        file_path = api_usage.usage_file(self.cfg)
        self.assertTrue(file_path.exists())
        self.assertEqual(file_path.stat().st_mode & 0o777, 0o600)

        summary = api_usage.usage_summary(self.cfg, days=14, now=self.now + 20)
        today = summary["today_counts"]
        self.assertEqual(today["baidu"]["erase"], {"ok": 1, "failed": 1, "total": 2})
        self.assertEqual(today["baidu"]["detect"], {"ok": 1, "failed": 0, "total": 1})
        self.assertEqual(today["tencent"]["detect"]["total"], 1)
        self.assertEqual(today["tencent"]["erase"]["total"], 0)
        self.assertEqual(summary["totals"]["baidu"]["total"], 3)
        self.assertEqual(summary["totals"]["baidu"]["failed"], 1)
        self.assertEqual(summary["totals"]["tencent"]["total"], 1)
        self.assertEqual(summary["last7d"]["baidu"]["total"], 3)
        self.assertEqual(summary["last30d"]["tencent"]["detect"]["total"], 1)
        # Records are returned newest first with details.
        self.assertEqual(summary["records"][0]["provider"], "tencent")
        self.assertEqual(summary["records"][1]["page"], 1)
        failed = [item for item in summary["records"] if item["status"] == "failed"][0]
        self.assertEqual(failed["error"], "limit reached")
        self.assertEqual(failed["owner_phone"], "13800000000")
        # Daily rows cover 14 days newest first.
        self.assertEqual(len(summary["daily"]), 14)
        self.assertEqual(summary["daily"][0]["date"], self.day)
        self.assertEqual(summary["daily"][0]["baidu"]["total"], 3)
        self.assertEqual(summary["daily"][0]["tencent"]["total"], 1)

    def test_time_ranges_exclude_older_calls(self):
        day = 24 * 60 * 60
        api_usage.record_api_call("tencent", "erase", True, cfg=self.cfg, now=self.now)
        api_usage.record_api_call("tencent", "erase", True, cfg=self.cfg, now=self.now - 3 * day)
        api_usage.record_api_call("baidu", "detect", True, cfg=self.cfg, now=self.now - 10 * day)
        api_usage.record_api_call("baidu", "detect", False, cfg=self.cfg, now=self.now - 40 * day)
        summary = api_usage.usage_summary(self.cfg, days=14, now=self.now)
        self.assertEqual(summary["today_counts"]["tencent"]["erase"]["total"], 1)
        self.assertEqual(summary["last7d"]["tencent"]["erase"]["total"], 2)
        self.assertEqual(summary["last7d"]["baidu"]["detect"]["total"], 0)
        self.assertEqual(summary["last30d"]["baidu"]["detect"], {"ok": 1, "failed": 0, "total": 1})
        self.assertEqual(summary["totals"]["baidu"]["detect"], {"ok": 1, "failed": 1, "total": 2})
        self.assertEqual(summary["totals"]["tencent"]["erase"]["total"], 2)

    def test_corrupted_ledger_file_is_reset(self):
        api_usage.usage_file(self.cfg).write_text("{not json", encoding="utf-8")
        self.assertEqual(api_usage.usage_summary(self.cfg, now=self.now)["totals"]["baidu"]["total"], 0)
        api_usage.record_api_call("baidu", "erase", True, cfg=self.cfg, now=self.now)
        self.assertEqual(api_usage.usage_summary(self.cfg, now=self.now)["totals"]["baidu"]["erase"]["total"], 1)

    def test_pipeline_record_ocr_call_feeds_global_ledger(self):
        meta = {
            "job_id": "abc123",
            "owner": {"username": "admin", "phone": "13800000000"},
            "ocr_usage": {},
        }
        with mock.patch("app.api_usage.time.time", return_value=self.now):
            pipeline._record_ocr_call(
                meta, "erase", 2, True, request_id="rid-1", provider="baidu", cfg=self.cfg
            )
            pipeline._record_ocr_call(
                meta, "detect", 2, False, error="boom", provider="tencent", cfg=self.cfg
            )
        summary = api_usage.usage_summary(self.cfg, days=14, now=self.now)
        baidu = summary["today_counts"]["baidu"]
        tencent = summary["today_counts"]["tencent"]
        self.assertEqual(baidu["erase"]["total"], 1)
        self.assertEqual(tencent["detect"]["failed"], 1)
        failed = next(item for item in summary["records"] if item["status"] == "failed")
        ok = next(item for item in summary["records"] if item["status"] == "ok")
        self.assertEqual(failed["job_id"], "abc123")
        self.assertEqual(failed["owner_phone"], "13800000000")
        self.assertEqual(failed["error"], "boom")
        self.assertEqual(ok["request_id"], "rid-1")
        # Task-level usage remains intact.
        self.assertEqual(meta["ocr_usage"]["erase_calls"], 1)
        self.assertEqual(meta["ocr_usage"]["detect_failed"], 1)


if __name__ == "__main__":
    unittest.main()
