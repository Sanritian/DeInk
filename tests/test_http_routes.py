import asyncio
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from fastapi import HTTPException, Response
from PIL import Image
from starlette.requests import Request

from app import admin, api_keys, auth, credits, main as app_main, runtime_settings, storage
from app.config import settings


def make_request(*, cookie: str | None = None, authorization: str | None = None) -> Request:
    headers: list[tuple[bytes, bytes]] = []
    if cookie:
        headers.append((b"cookie", f"{auth.SESSION_COOKIE}={cookie}".encode("ascii")))
    if authorization:
        headers.append((b"authorization", authorization.encode("ascii")))
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "query_string": b"",
            "headers": headers,
            "server": ("test", 80),
            "client": ("test", 1),
            "scheme": "http",
            "root_path": "",
            "http_version": "1.1",
        }
    )


def cookie_value(response: Response) -> str:
    header = response.headers.get("set-cookie") or ""
    return header.split(";", 1)[0].split("=", 1)[1]


def png_upload(name: str):
    import io

    buffer = io.BytesIO()
    Image.new("RGB", (40, 50), "white").save(buffer, format="PNG")
    buffer.seek(0)
    return buffer, name


class RouteSecurityTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cfg = replace(settings, data_dir=self.root, signup_credits=10, cookie_secure=False)
        self.patchers = [
            mock.patch.object(auth, "settings", self.cfg),
            mock.patch.object(app_main, "settings", self.cfg),
            mock.patch.object(runtime_settings, "settings", self.cfg),
            mock.patch.object(api_keys, "settings", self.cfg),
            mock.patch.object(admin, "settings", self.cfg),
        ]
        for patcher in self.patchers:
            patcher.start()
        auth.ensure_auth_storage()

    def tearDown(self):
        for patcher in self.patchers:
            patcher.stop()
        self.temp.cleanup()

    def _setup_admin(self):
        response = Response()
        result = app_main.setup_admin(
            app_main.SetupRequest(
                username="admin",
                phone="13800000000",
                password="secret123",
                confirm_password="secret123",
            ),
            response,
        )
        return result, cookie_value(response)

    def test_setup_requires_matching_password_and_is_one_time(self):
        with self.assertRaises(HTTPException) as ctx:
            app_main.setup_admin(
                app_main.SetupRequest(
                    username="admin", phone="13800000000", password="secret123", confirm_password="other123"
                ),
                Response(),
            )
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertTrue(auth.needs_setup())

        with self.assertRaises(HTTPException) as ctx:
            app_main.setup_admin(
                app_main.SetupRequest(username="admin", phone="13800000000", password="short"),
                Response(),
            )
        self.assertEqual(ctx.exception.status_code, 400)

        result, token = self._setup_admin()
        self.assertEqual(result["user"]["role"], "admin")
        self.assertFalse(auth.needs_setup())
        me = auth.require_user(make_request(cookie=token))
        self.assertEqual(me["phone"], "13800000000")

        with self.assertRaises(HTTPException) as ctx:
            app_main.setup_admin(
                app_main.SetupRequest(username="x", phone="13900000000", password="secret123"),
                Response(),
            )
        self.assertEqual(ctx.exception.status_code, 403)

    def test_register_duplicate_returns_409_and_grants_signup_credits(self):
        response = Response()
        result = app_main.register(
            app_main.RegisterRequest(username="学生", phone="13900000001", password="secret123"),
            response,
        )
        self.assertEqual(result["user"]["credits"], 10)
        token = cookie_value(response)
        me = auth.require_user(make_request(cookie=token))
        self.assertEqual(me["phone"], "13900000001")
        logs = credits.get_credit_logs("13900000001")
        self.assertEqual(logs[0]["action"], "signup")

        with self.assertRaises(HTTPException) as ctx:
            app_main.register(
                app_main.RegisterRequest(username="重复", phone="13900000001", password="secret123"),
                Response(),
            )
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertEqual(len(auth.list_users()), 1)

    def test_admin_create_user_records_signup_bonus_and_rejects_duplicate(self):
        _, admin_cookie = self._setup_admin()
        admin_user = auth.require_admin(make_request(cookie=admin_cookie))
        result = app_main.admin_create_user(
            app_main.AdminUserCreate(username="新同学", phone="13900000002", password="secret123"),
            admin_user,
        )
        self.assertEqual(result["user"]["credits"], 10)
        logs = credits.get_credit_logs("13900000002")
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["action"], "signup")
        self.assertEqual(logs[0]["delta"], 10)
        with self.assertRaises(HTTPException) as ctx:
            app_main.admin_create_user(
                app_main.AdminUserCreate(username="重复", phone="13900000002", password="secret123"),
                admin_user,
            )
        self.assertEqual(ctx.exception.status_code, 409)

    def test_credits_endpoints(self):
        self._setup_admin()
        user = auth.create_user("学生", "13900000003", "secret123")
        summary = app_main.get_credits(user)
        self.assertEqual(summary["credits"], 10)
        created = credits.generate_redeem_codes(1, 5, created_by="13800000000")
        redeemed = app_main.redeem_credits(app_main.RedeemRequest(code=created["codes"][0]), user)
        self.assertEqual(redeemed["credits"], 15)
        self.assertIn("兑换成功", redeemed["message"])
        with self.assertRaises(HTTPException) as ctx:
            app_main.redeem_credits(app_main.RedeemRequest(code=created["codes"][0]), user)
        self.assertEqual(ctx.exception.status_code, 400)

    def test_api_key_scope_permissions_and_negative_limit(self):
        _, admin_cookie = self._setup_admin()
        admin_user = auth.require_admin(make_request(cookie=admin_cookie))
        jobs_created = app_main.admin_create_api_key(
            app_main.ApiKeyCreate(name="jobs", owner_phone="13800000000", scope="jobs"), admin_user
        )
        jobs_secret = jobs_created["secret"]
        admin_created = app_main.admin_create_api_key(
            app_main.ApiKeyCreate(name="admin", owner_phone="13800000000", scope="admin"), admin_user
        )
        admin_secret = admin_created["secret"]

        with self.assertRaises(HTTPException) as ctx:
            auth.require_admin(make_request(authorization=f"Bearer {jobs_secret}"))
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("admin", ctx.exception.detail)

        overview = app_main.admin_overview_api(auth.require_admin(make_request(authorization=f"Bearer {admin_secret}")))
        self.assertEqual(overview["users_total"], 1)

        with self.assertRaises(HTTPException) as ctx:
            app_main.admin_update_api_key(
                jobs_created["key"]["id"], app_main.ApiKeyUpdate(daily_limit=-1), admin_user
            )
        self.assertEqual(ctx.exception.status_code, 400)

        with self.assertRaises(HTTPException) as ctx:
            app_main.admin_update_api_key(
                admin_created["key"]["id"], app_main.ApiKeyUpdate(daily_limit=-5), admin_user
            )
        self.assertEqual(ctx.exception.status_code, 400)

    def test_api_key_daily_limit_enforced_over_http(self):
        _, admin_cookie = self._setup_admin()
        admin_user = auth.require_admin(make_request(cookie=admin_cookie))
        created_key = app_main.admin_create_api_key(
            app_main.ApiKeyCreate(name="limited", owner_phone="13800000000", scope="jobs", daily_limit=2),
            admin_user,
        )
        secret = created_key["secret"]
        # Invalid cookie should fall back to the API key.
        app_main.list_jobs(auth.require_user(make_request(cookie="bogus", authorization=f"Bearer {secret}")))
        app_main.list_jobs(auth.require_user(make_request(authorization=f"Bearer {secret}")))
        with self.assertRaises(HTTPException) as ctx:
            app_main.list_jobs(auth.require_user(make_request(authorization=f"Bearer {secret}")))
        self.assertEqual(ctx.exception.status_code, 429)

    def test_admin_job_preview_download_delete(self):
        _, admin_cookie = self._setup_admin()
        admin_user = auth.require_admin(make_request(cookie=admin_cookie))
        job_dir = self.root / "jobs" / "by-user" / "13800000000" / "0123456789abcdef"
        job_dir.mkdir(parents=True)
        (job_dir / "output.pdf").write_bytes(b"%PDF-1.4")

        preview = app_main.admin_job_preview("13800000000", "0123456789abcdef", admin_user)
        self.assertEqual(preview.path, job_dir / "output.pdf")
        download = app_main.admin_job_download("13800000000", "0123456789abcdef", admin_user)
        self.assertEqual(download.path, job_dir / "output.pdf")

        with self.assertRaises(HTTPException) as ctx:
            app_main.admin_job_file("13800000000", "../etc")
        self.assertEqual(ctx.exception.status_code, 404)
        with self.assertRaises(HTTPException) as ctx:
            app_main.admin_job_file("13800000000", "missing")
        self.assertEqual(ctx.exception.status_code, 404)

        self.assertEqual(
            app_main.admin_delete_job("13800000000", "0123456789abcdef", admin_user), {"ok": True}
        )
        self.assertFalse(job_dir.exists())
        with self.assertRaises(HTTPException) as ctx:
            app_main.admin_delete_job("13800000000", "0123456789abcdef", admin_user)
        self.assertEqual(ctx.exception.status_code, 404)

    def test_corrupt_critical_data_raises_and_maps_to_500(self):
        (self.root / "users.json").write_text("{broken", encoding="utf-8")
        self.assertFalse(auth.needs_setup())
        with self.assertRaises(storage.CorruptDataError):
            auth.load_user_store()
        response = app_main.corrupt_data_handler(make_request(), storage.CorruptDataError("boom"))
        self.assertEqual(response.status_code, 500)
        self.assertIn("数据文件损坏", json.loads(response.body.decode("utf-8"))["detail"])

    def test_body_size_limit_middleware(self):
        async def scenario(headers, chunks):
            sent: list[dict] = []
            calls = {"index": 0}

            async def receive():
                index = calls["index"]
                calls["index"] += 1
                if index < len(chunks):
                    return {"type": "http.request", "body": chunks[index], "more_body": index < len(chunks) - 1}
                return {"type": "http.disconnect"}

            async def send(message):
                sent.append(message)

            async def app(scope, receive, send):
                while True:
                    message = await receive()
                    if message.get("type") != "http.request" or not message.get("more_body"):
                        break

            middleware = app_main.BodySizeLimitMiddleware(app, max_bytes=10)
            scope = {"type": "http", "headers": headers}
            await middleware(scope, receive, send)
            return sent

        sent = asyncio.run(scenario([(b"content-length", b"100")], [b"x" * 100]))
        self.assertEqual(sent[0]["status"], 413)
        self.assertEqual(sent[0]["headers"][0][0], b"content-type")

        sent = asyncio.run(scenario([], [b"123456", b"123456"]))
        self.assertEqual(sent[0]["status"], 413)

        sent = asyncio.run(scenario([], [b"12345", b"12345"]))
        self.assertEqual(sent, [])


if __name__ == "__main__":
    unittest.main()
