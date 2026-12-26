import io
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from app import auth, credits, runtime_settings
from app.config import settings
from app.pipeline import create_job
from app.providers.tencent_ocr import TencentHandwritingEraser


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
        return {"request_id": f"req-{page}", "bytes": output_path.stat().st_size}


def png_upload(name: str):
    buffer = io.BytesIO()
    Image.new("RGB", (80, 100), "white").save(buffer, format="PNG")
    buffer.seek(0)
    return (buffer, name)


class CreditsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cfg = replace(settings, data_dir=self.root, signup_credits=10, auto_crop_images=False, enhance_print_background=False)
        self.auth_patch = patch.object(auth, "settings", self.cfg)
        self.auth_patch.start()
        FakeEraser.fail_pages = set()
        auth.ensure_auth_storage()
        self.user = auth.create_or_update_user("学生甲", "13900000001", "secret123", role="user")
        credits.record_signup_bonus(self.user["phone"], self.user["credits"])

    def tearDown(self):
        self.auth_patch.stop()
        self.temp.cleanup()

    def test_new_user_gets_default_credits_and_public_user_exposes_it(self):
        self.assertEqual(self.user["credits"], 10)
        loaded = auth.authenticate_user("13900000001", "secret123")
        self.assertEqual(loaded["credits"], 10)
        account = next(item for item in auth.list_users() if item["phone"] == "13900000001")
        self.assertEqual(account["credits"], 10)
        logs = credits.get_credit_logs("13900000001")
        self.assertEqual(logs[0]["action"], "signup")
        self.assertEqual(logs[0]["delta"], 10)

    def test_legacy_user_store_migrates_default_credits(self):
        path = self.root / "users.json"
        path.write_text(json.dumps({"users": [
            {"username": "old", "phone": "13900000002", "password": "secret123", "active": True, "role": "user"},
            {"username": "bad", "phone": "13900000003", "password": "secret123", "active": True, "role": "user", "credits": -5},
        ]}), encoding="utf-8")
        store = auth.load_user_store()
        by_phone = {item["phone"]: item for item in store["users"]}
        self.assertEqual(by_phone["13900000002"]["credits"], 10)
        self.assertEqual(by_phone["13900000003"]["credits"], 10)

    def test_reserve_refund_and_insufficient_balance(self):
        phone = self.user["phone"]
        reserved = credits.reserve_credits(phone, 3, "上传清痕")
        self.assertEqual(reserved, 3)
        self.assertEqual(credits.get_balance(phone), 7)
        credits.settle_credits(phone, reserved, 2, "清痕失败退款")
        self.assertEqual(credits.get_balance(phone), 8)
        credits.refund_credits(phone, 2, "识别失败退款")
        self.assertEqual(credits.get_balance(phone), 10)
        with self.assertRaisesRegex(credits.InsufficientCreditsError, "可用次数不足：本次需要 11 次，当前剩余 10 次"):
            credits.reserve_credits(phone, 11, "上传清痕")
        self.assertEqual(credits.get_balance(phone), 10)

    def test_admin_accounts_are_exempt(self):
        admin_user = auth.create_or_update_user("管理员", "13800009999", "secret123", role="admin")
        self.assertEqual(credits.reserve_credits(admin_user["phone"], 5, "测试"), 0)
        self.assertEqual(credits.get_balance(admin_user["phone"]), 10)
        summary = credits.get_credits_summary(admin_user["phone"])
        self.assertTrue(summary["unlimited"])

    def test_admin_adjust_credits_modes_and_validation(self):
        phone = self.user["phone"]
        result = credits.admin_adjust_credits(phone, "set", 25, "活动赠送", operator="13800000000")
        self.assertEqual((result["credits"], result["delta"]), (25, 15))
        result = credits.admin_adjust_credits(phone, "add", 5, "补充", operator="13800000000")
        self.assertEqual((result["credits"], result["delta"]), (30, 5))
        result = credits.admin_adjust_credits(phone, "subtract", 10, "扣减", operator="13800000000")
        self.assertEqual((result["credits"], result["delta"]), (20, -10))
        with self.assertRaisesRegex(ValueError, "不能为负数"):
            credits.admin_adjust_credits(phone, "set", -1)
        with self.assertRaisesRegex(ValueError, "不能为负数"):
            credits.admin_adjust_credits(phone, "subtract", 100)
        with self.assertRaises(FileNotFoundError):
            credits.admin_adjust_credits("13999999999", "set", 1)
        logs = credits.get_credit_logs(phone)
        self.assertEqual([entry["action"] for entry in logs[:3]], ["admin_adjust"] * 3)

    def test_generate_and_redeem_codes_once(self):
        created = credits.generate_redeem_codes(3, 5, created_by="13800000000", prefix="DINK")
        self.assertEqual(len(created["codes"]), 3)
        self.assertEqual(len(set(created["codes"])), 3)
        self.assertTrue(all(code.startswith("DINK-") for code in created["codes"]))
        code = created["codes"][0]
        result = credits.redeem_code("13900000001", f"  {code.lower()}  ")
        self.assertEqual((result["added"], result["credits"]), (5, 15))
        with self.assertRaisesRegex(ValueError, "已被使用"):
            credits.redeem_code("13900000001", code)
        with self.assertRaisesRegex(ValueError, "不存在"):
            credits.redeem_code("13900000001", "DINK-NOPE-NOPE-NOPE")
        listed = credits.list_redeem_codes()
        redeemed = next(item for item in listed if item["code"] == code)
        self.assertEqual(redeemed["used_by"], "13900000001")
        logs = credits.get_credit_logs("13900000001")
        self.assertEqual(len(logs), 2)
        log = logs[0]
        self.assertEqual(log["action"], "redeem")
        self.assertEqual(log["delta"], 5)
        self.assertEqual(log["balance"], 15)
        self.assertEqual(log["phone"], "13900000001")

    def test_generate_code_limits(self):
        with self.assertRaises(ValueError):
            credits.generate_redeem_codes(0, 10)
        with self.assertRaises(ValueError):
            credits.generate_redeem_codes(201, 10)
        with self.assertRaises(ValueError):
            credits.generate_redeem_codes(1, 0)

    def test_admin_settings_override_signup_credits_and_faka_url(self):
        self.assertEqual(runtime_settings.get_signup_credits(self.cfg), 10)
        self.assertEqual(runtime_settings.get_faka_purchase_url(self.cfg), "")
        updated = runtime_settings.update_admin_settings(
            self.cfg,
            signup_credits=25,
            faka_purchase_url="https://faka.example.com/item/1",
        )
        self.assertEqual(updated["signup_credits"], 25)
        self.assertEqual(updated["faka_purchase_url"], "https://faka.example.com/item/1")
        self.assertTrue((self.root / "app_settings.json").exists())
        # New users get the configured signup credits; existing users keep theirs.
        new_user = auth.create_user("新用户", "13900000009", "secret123", role="user")
        self.assertEqual(new_user["credits"], 25)
        self.assertEqual(credits.get_balance(self.user["phone"]), 10)
        self.assertEqual(runtime_settings.get_faka_purchase_url(self.cfg), "https://faka.example.com/item/1")
        with self.assertRaisesRegex(ValueError, "需以 http"):
            runtime_settings.update_admin_settings(self.cfg, faka_purchase_url="javascript:alert(1)")
        with self.assertRaisesRegex(ValueError, "需在 0"):
            runtime_settings.update_admin_settings(self.cfg, signup_credits=-1)
        cleared = runtime_settings.update_admin_settings(self.cfg, faka_purchase_url="")
        self.assertEqual(cleared["faka_purchase_url"], "")

    def test_public_config_exposes_providers_and_retention(self):
        from app import main as app_main

        cfg = replace(
            self.cfg,
            clean_provider="baidu",
            question_provider="baidu",
            job_retention_days=14,
        )
        with patch.object(app_main, "settings", cfg):
            config = app_main.public_config()
        self.assertEqual(config["signup_credits"], 10)
        self.assertEqual(config["clean_provider"], "baidu")
        self.assertEqual(config["question_provider"], "baidu")
        self.assertEqual(config["job_retention_days"], 14)

        runtime_settings.update_admin_settings(self.cfg, signup_credits=18)
        with patch.object(app_main, "settings", self.cfg):
            updated = app_main.public_config()
        self.assertEqual(updated["signup_credits"], 18)
        self.assertEqual(updated["clean_provider"], self.cfg.clean_provider)
        self.assertEqual(updated["question_provider"], self.cfg.question_provider)

    def test_admin_settings_override_tencent_credentials(self):
        cfg = replace(self.cfg, tencent_secret_id="env-id-1234", tencent_secret_key="env-key-5678")
        self.assertEqual(
            runtime_settings.get_tencent_credentials(cfg),
            {"secret_id": "env-id-1234", "secret_key": "env-key-5678"},
        )
        before = runtime_settings.get_admin_settings(cfg)
        self.assertEqual(before["tencent_secret_id_source"], "env")
        self.assertEqual(before["tencent_secret_key_source"], "env")
        self.assertTrue(before["tencent_configured"])
        updated = runtime_settings.update_admin_settings(
            cfg,
            tencent_secret_id="AKIDtestSecretId0001",
            tencent_secret_key="SecretKeyTestValue0001",
        )
        self.assertEqual(updated["tencent_secret_id_source"], "admin")
        self.assertEqual(updated["tencent_secret_key_source"], "admin")
        self.assertEqual(updated["tencent_secret_id_masked"], "AKID****0001")
        self.assertNotIn("SecretKeyTestValue0001", json.dumps(updated))
        resolved = runtime_settings.apply_tencent_credentials(cfg)
        self.assertEqual(resolved.tencent_secret_id, "AKIDtestSecretId0001")
        self.assertEqual(resolved.tencent_secret_key, "SecretKeyTestValue0001")
        eraser = TencentHandwritingEraser(cfg)
        self.assertEqual(eraser.secret_id, "AKIDtestSecretId0001")
        self.assertEqual(eraser.secret_key, "SecretKeyTestValue0001")
        # 留空保存保持原后台配置
        runtime_settings.update_admin_settings(cfg, tencent_secret_id="  ", tencent_secret_key="")
        self.assertEqual(runtime_settings.get_tencent_credentials(cfg)["secret_id"], "AKIDtestSecretId0001")
        with self.assertRaisesRegex(ValueError, "格式不正确"):
            runtime_settings.update_admin_settings(cfg, tencent_secret_key="bad key!")
        # 清除后台配置后回退到环境变量
        cleared = runtime_settings.update_admin_settings(cfg, clear_tencent_credentials=True)
        self.assertEqual(cleared["tencent_secret_id_source"], "env")
        self.assertEqual(cleared["tencent_secret_key_source"], "env")
        self.assertEqual(
            runtime_settings.get_tencent_credentials(cfg),
            {"secret_id": "env-id-1234", "secret_key": "env-key-5678"},
        )

    def test_create_job_invokes_reserve_callback_and_failure_cleans_job(self):
        owner = {"username": "学生甲", "phone": "13900000001"}
        calls = []
        with patch("app.pipeline.TencentHandwritingEraser", FakeEraser):
            metadata = create_job([png_upload("a.png"), png_upload("b.png")], owner, cfg=self.cfg, reserve_callback=lambda count: calls.append(count))
        self.assertEqual(calls, [2])
        self.assertEqual(len(metadata["pages"]), 2)

        def deny(count):
            raise credits.InsufficientCreditsError("可用次数不足")

        before = list((self.root / "jobs").glob("**/meta.json")) if (self.root / "jobs").exists() else []
        with patch("app.pipeline.TencentHandwritingEraser", FakeEraser):
            with self.assertRaises(credits.InsufficientCreditsError):
                create_job([png_upload("c.png")], owner, cfg=self.cfg, reserve_callback=deny)
        after = list((self.root / "jobs").glob("**/meta.json")) if (self.root / "jobs").exists() else []
        self.assertEqual(len(before), len(after))


if __name__ == "__main__":
    unittest.main()
