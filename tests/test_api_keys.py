import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from fastapi import HTTPException

from app import api_keys, auth
from app.config import settings


class ApiKeyTest(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.tempdir.name)
        temp_settings = replace(settings, data_dir=self.data_dir)
        self.patchers = [
            mock.patch.object(auth, "settings", temp_settings),
            mock.patch.object(api_keys, "settings", temp_settings),
        ]
        for patcher in self.patchers:
            patcher.start()
        auth.create_or_update_user("root", "13800000000", "secret1", role="admin")
        auth.create_or_update_user("student", "13900000000", "secret2")

    def tearDown(self):
        for patcher in self.patchers:
            patcher.stop()
        self.tempdir.cleanup()

    def test_create_and_authenticate(self):
        record, raw = api_keys.create_api_key("脚本", "13800000000", scope="jobs", created_by="13800000000")
        self.assertTrue(raw.startswith("dink_"))
        self.assertEqual(record["scope"], "jobs")
        self.assertTrue(record["prefix"])
        self.assertNotIn("key_hash", record)

        stored = json.loads((self.data_dir / "api_keys.json").read_text(encoding="utf-8"))
        self.assertNotIn(raw, json.dumps(stored))
        self.assertTrue(stored["keys"][0]["key_hash"])

        matched = api_keys.request_user_from_api_key(f"Bearer {raw}")
        self.assertIsNotNone(matched)
        self.assertEqual(matched["phone"], "13800000000")
        self.assertEqual(matched["role"], "admin")
        self.assertEqual(matched["scope"], "jobs")
        self.assertEqual(matched["auth_type"], "api_key")

        self.assertIsNone(api_keys.request_user_from_api_key(f"Bearer {raw}x"))
        self.assertIsNone(api_keys.request_user_from_api_key(raw))
        self.assertIsNone(api_keys.request_user_from_api_key("Bearer something"))

    def test_scope_admin_requires_admin_owner(self):
        with self.assertRaises(ValueError):
            api_keys.create_api_key("bad", "13900000000", scope="admin")
        record, _ = api_keys.create_api_key("school", "13900000000", scope="jobs")
        self.assertEqual(record["scope"], "jobs")
        _, raw_admin = api_keys.create_api_key("all", "13800000000", scope="admin")
        self.assertEqual(api_keys.request_user_from_api_key(f"Bearer {raw_admin}")["scope"], "admin")

    def test_disable_expire_and_delete(self):
        record, raw = api_keys.create_api_key("temp", "13800000000", scope="jobs", expires_days=30)
        self.assertGreater(record["expires_at"], record["created_at"])

        api_keys.update_api_key(record["id"], active=False)
        self.assertIsNone(api_keys.request_user_from_api_key(f"Bearer {raw}"))
        api_keys.update_api_key(record["id"], active=True)
        self.assertIsNotNone(api_keys.request_user_from_api_key(f"Bearer {raw}"))

        store = api_keys.load_api_keys()
        store["keys"][0]["expires_at"] = 1
        api_keys.write_api_keys(store)
        self.assertIsNone(api_keys.request_user_from_api_key(f"Bearer {raw}"))

        removed = api_keys.delete_api_key(record["id"])
        self.assertEqual(removed["id"], record["id"])
        self.assertEqual(api_keys.list_api_keys(), [])
        with self.assertRaises(FileNotFoundError):
            api_keys.delete_api_key(record["id"])

    def test_inactive_owner_disables_key(self):
        record, raw = api_keys.create_api_key("teacher", "13900000000", scope="jobs")
        self.assertIsNotNone(api_keys.request_user_from_api_key(f"Bearer {raw}"))
        auth.update_user("13900000000", active=False)
        self.assertIsNone(api_keys.request_user_from_api_key(f"Bearer {raw}"))

    def test_validation(self):
        with self.assertRaises(ValueError):
            api_keys.create_api_key(" ", "13800000000")
        with self.assertRaises(ValueError):
            api_keys.create_api_key("x", "13800000000", scope="root")
        with self.assertRaises(ValueError):
            api_keys.create_api_key("x", "13700000000")
        record, _ = api_keys.create_api_key("ok", "13800000000")
        with self.assertRaises(ValueError):
            api_keys.update_api_key(record["id"], name="  ")


    def test_daily_limit_blocks_after_quota_and_resets_next_day(self):
        record, raw = api_keys.create_api_key("限次", "13900000000", daily_limit=2)
        self.assertEqual(record["daily_limit"], 2)
        self.assertEqual(record["usage_today"], 0)
        self.assertIsNotNone(api_keys.request_user_from_api_key(f"Bearer {raw}"))
        self.assertIsNotNone(api_keys.request_user_from_api_key(f"Bearer {raw}"))
        self.assertEqual(api_keys.list_api_keys()[0]["usage_today"], 2)
        with self.assertRaises(HTTPException) as ctx:
            api_keys.request_user_from_api_key(f"Bearer {raw}")
        self.assertEqual(ctx.exception.status_code, 429)

        store = api_keys.load_api_keys()
        store["keys"][0]["usage_day"] = "2000-01-01"
        api_keys.write_api_keys(store)
        self.assertIsNotNone(api_keys.request_user_from_api_key(f"Bearer {raw}"))
        self.assertEqual(api_keys.list_api_keys()[0]["usage_today"], 1)

        updated = api_keys.update_api_key(record["id"], daily_limit=0)
        self.assertEqual(updated["daily_limit"], 0)
        for _ in range(3):
            self.assertIsNotNone(api_keys.request_user_from_api_key(f"Bearer {raw}"))
        with self.assertRaises(ValueError):
            api_keys.create_api_key("负数限额", "13900000000", daily_limit=-1)


if __name__ == "__main__":
    unittest.main()
