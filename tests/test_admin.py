import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from app import admin, auth
from app.config import settings


class AdminAuthTest(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.tempdir.name)
        temp_settings = replace(settings, data_dir=self.data_dir)
        self.patchers = [
            mock.patch.object(auth, "settings", temp_settings),
            mock.patch.object(admin, "settings", temp_settings),
        ]
        for patcher in self.patchers:
            patcher.start()

    def tearDown(self):
        for patcher in self.patchers:
            patcher.stop()
        self.tempdir.cleanup()

    def test_first_run_setup_creates_initial_admin(self):
        self.assertTrue(auth.needs_setup())
        created = auth.create_initial_admin("root", "13800000000", "secret123")
        self.assertEqual(created["role"], "admin")
        self.assertFalse(auth.needs_setup())
        self.assertIsNotNone(auth.authenticate_user("13800000000", "secret123"))
        with self.assertRaises(PermissionError):
            auth.create_initial_admin("root2", "13700000000", "secret123")
        with self.assertRaisesRegex(ValueError, "已注册"):
            auth.create_user("dup", "13800000000", "secret123")

    def test_legacy_store_without_role_defaults_admin_by_username(self):
        (self.data_dir / "users.json").write_text(
            json.dumps(
                {
                    "users": [
                        {"username": "admin", "phone": "13800000000", "password": "secret1"},
                        {"username": "student", "phone": "13900000000", "password": "secret2"},
                    ]
                }
            ),
            encoding="utf-8",
        )
        users = {item["phone"]: item for item in auth.load_user_store()["users"]}
        self.assertEqual(users["13800000000"]["role"], "admin")
        self.assertEqual(users["13900000000"]["role"], "user")
        self.assertEqual(auth.authenticate_user("13900000000", "secret2")["role"], "user")

    def test_cannot_remove_or_demote_last_admin(self):
        auth.create_or_update_user("root", "13800000000", "secret1", role="admin")
        with self.assertRaises(ValueError):
            auth.delete_user("13800000000")
        with self.assertRaises(ValueError):
            auth.update_user("13800000000", role="user")
        with self.assertRaises(ValueError):
            auth.update_user("13800000000", active=False)

    def test_second_admin_allows_demoting_first(self):
        auth.create_or_update_user("root", "13800000000", "secret1", role="admin")
        auth.create_or_update_user("root2", "13700000000", "secret3", role="admin")
        updated = auth.update_user("13800000000", role="user")
        self.assertEqual(updated["role"], "user")
        self.assertEqual(len(auth.list_users()), 2)

    def test_password_change_invalidates_old_session_token(self):
        auth.create_or_update_user("root", "13800000000", "secret1", role="admin")
        user = auth.authenticate_user("13800000000", "secret1")
        record = auth.load_user_store()["users"][0]
        token = auth.create_session_token(user["phone"], auth.password_stamp(record))
        payload = auth.decode_session_token(token)
        self.assertEqual(payload["pwd_at"], auth.password_stamp(record))

        auth.update_user("13800000000", password="secret2")
        new_record = auth.load_user_store()["users"][0]
        self.assertNotEqual(auth.password_stamp(new_record), payload["pwd_at"])
        self.assertIsNone(auth.authenticate_user("13800000000", "secret1"))
        self.assertIsNotNone(auth.authenticate_user("13800000000", "secret2"))

    def test_validation_rules(self):
        auth.create_or_update_user("root", "13800000000", "secret1", role="admin")
        with self.assertRaises(ValueError):
            auth.create_or_update_user("bad", "13600000000", "short", role="user")
        with self.assertRaises(ValueError):
            auth.create_or_update_user("bad", "13600000000", "secret1", role="owner")
        with self.assertRaises(ValueError):
            auth.create_or_update_user(" ", "13600000000", "secret1", role="user")
        with self.assertRaises(FileNotFoundError):
            auth.update_user("13500000000", username="ghost")

    def test_admin_overview_counts(self):
        root = self.data_dir / "jobs" / "by-user" / "13800000000" / "0123456789abcdef"
        root.mkdir(parents=True)
        (root / "meta.json").write_text(
            json.dumps(
                {
                    "job_id": "0123456789abcdef",
                    "filename": "paper.png",
                    "owner": {"username": "root", "phone": "13800000000"},
                    "created_at": 1700000000,
                    "updated_at": 1700000000,
                    "pages": [{"page": 1}, {"page": 2}],
                    "questions": [{"id": "q1"}],
                    "questions_detected": True,
                }
            ),
            encoding="utf-8",
        )
        (root / "output.pdf").write_bytes(b"%PDF-1.4")
        auth.create_or_update_user("root", "13800000000", "secret1", role="admin")

        jobs = admin.list_all_jobs()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["owner_username"], "root")
        self.assertEqual(jobs[0]["pages_count"], 2)
        self.assertTrue(jobs[0]["has_output"])

        overview = admin.admin_overview(auth.list_users(), jobs)
        self.assertEqual(overview["jobs_total"], 1)
        self.assertEqual(overview["pages_total"], 2)
        self.assertEqual(overview["questions_total"], 1)
        self.assertEqual(overview["jobs_exported"], 1)
        self.assertEqual(overview["users_admin"], 1)
        self.assertGreater(overview["storage_bytes"], 0)

        self.assertEqual(admin.jobs_count_by_phone(), {"13800000000": 1})
        self.assertTrue(admin.delete_job("13800000000", "0123456789abcdef"))
        self.assertFalse(root.exists())
        self.assertFalse(admin.delete_job("13800000000", "../etc"))
        self.assertEqual(admin.list_all_jobs(), [])


class UserJobDeleteTest(unittest.TestCase):
    def test_delete_user_job_endpoint_scopes_to_owner(self):
        from app import main as app_main

        with mock.patch.object(app_main, "delete_job", return_value=True) as delete_mock:
            result = app_main.delete_user_job("0123456789abcdef", user={"phone": "13800000000"})
        self.assertEqual(result, {"ok": True})
        delete_mock.assert_called_once_with("13800000000", "0123456789abcdef")

        with mock.patch.object(app_main, "delete_job", return_value=False):
            with self.assertRaises(app_main.HTTPException) as ctx:
                app_main.delete_user_job("0123456789abcdef", user={"phone": "13800000000"})
        self.assertEqual(ctx.exception.status_code, 404)


class SetupTest(unittest.TestCase):
    def test_first_run_requires_setup_and_creates_admin(self):
        from app import main as app_main

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            temp = replace(settings, data_dir=root)
            with mock.patch.object(auth, "settings", temp), mock.patch.object(app_main, "settings", temp):
                self.assertTrue(auth.needs_setup())
                self.assertTrue(app_main.public_config()["needs_setup"])
                self.assertEqual(auth.load_user_store()["users"], [])
                self.assertFalse((root / "users.json").exists())
                self.assertFalse((root / "admin-password.txt").exists())

                with self.assertRaises(ValueError):
                    auth.create_initial_admin(" ", "13900000005", "secret123")
                self.assertTrue(auth.needs_setup())
                self.assertEqual(auth.load_user_store()["users"], [])

                created = auth.create_initial_admin("站长", "13900000003", "secret123")
                self.assertEqual(created["role"], "admin")
                self.assertEqual(created["phone"], "13900000003")
                self.assertTrue((root / "users.json").exists())
                self.assertFalse(auth.needs_setup())
                self.assertFalse(app_main.public_config()["needs_setup"])

                with self.assertRaises(PermissionError):
                    auth.create_initial_admin("再来一个", "13900000004", "secret123")


if __name__ == "__main__":
    unittest.main()
