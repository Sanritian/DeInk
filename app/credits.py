import secrets
import time
import uuid
from pathlib import Path
from typing import Any

from . import auth, storage


_MAX_LOGS = 1000
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class InsufficientCreditsError(ValueError):
    """Raised when a user does not have enough credits for an operation."""


def _settings():
    return auth.settings


def _lock_path() -> Path:
    return storage.lock_path_for(_settings().data_dir)


def _store() -> dict[str, Any]:
    return auth.load_user_store()


def _find_user(store: dict[str, Any], phone: str) -> dict[str, Any]:
    normalized = auth.normalize_phone(phone)
    for user in store["users"]:
        if auth.normalize_phone(str(user.get("phone", ""))) == normalized:
            return user
    raise FileNotFoundError("用户不存在")


def _is_exempt(user: dict[str, Any]) -> bool:
    return auth.is_admin(user)


def _current_credits(user: dict[str, Any]) -> int:
    try:
        return max(0, int(user.get("credits", _settings().signup_credits)))
    except (TypeError, ValueError):
        return max(0, int(_settings().signup_credits))


def _logs_file() -> Path:
    return _settings().data_dir / "credit_logs.json"


def _load_logs() -> list[dict[str, Any]]:
    path = _logs_file()
    if not path.exists():
        return []
    raw = storage.read_json_lenient(path, list)
    if isinstance(raw, dict):
        raw = raw.get("logs", [])
    return raw if isinstance(raw, list) else []


def _write_logs(logs: list[dict[str, Any]]) -> None:
    storage.atomic_write_json(_logs_file(), {"logs": logs[-_MAX_LOGS:]}, mode=0o600)


def _append_log(
    phone: str,
    delta: int,
    action: str,
    reason: str,
    balance: int | None,
    *,
    operator: str | None = None,
) -> dict[str, Any]:
    entry = {
        "id": uuid.uuid4().hex[:12],
        "phone": auth.normalize_phone(phone),
        "delta": int(delta),
        "balance": balance,
        "action": action,
        "reason": reason,
        "operator": auth.normalize_phone(operator) if operator else None,
        "created_at": int(time.time()),
    }
    logs = _load_logs()
    logs.append(entry)
    _write_logs(logs)
    return entry


def get_credits_summary(phone: str) -> dict[str, Any]:
    with storage.locked(_lock_path()):
        store = _store()
        user = _find_user(store, phone)
        return {
            "phone": auth.normalize_phone(phone),
            "credits": _current_credits(user),
            "unlimited": _is_exempt(user),
        }


def get_balance(phone: str) -> int:
    return get_credits_summary(phone)["credits"]


def get_credit_logs(phone: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    with storage.locked(_lock_path()):
        logs = _load_logs()
    if phone:
        normalized = auth.normalize_phone(phone)
        logs = [item for item in logs if auth.normalize_phone(str(item.get("phone", ""))) == normalized]
    return list(reversed(logs[-max(1, int(limit)):]))


def record_signup_bonus(phone: str, credits: int) -> None:
    with storage.locked(_lock_path()):
        _append_log(phone, int(credits), "signup", "注册赠送次数", int(credits))


def reserve_credits(phone: str, amount: int, reason: str = "") -> int:
    """Reserve credits before calling a paid OCR API. Admin accounts are exempt."""
    amount = int(amount)
    if amount <= 0:
        return 0
    with storage.locked(_lock_path()):
        store = _store()
        user = _find_user(store, phone)
        if _is_exempt(user):
            return 0
        balance = _current_credits(user)
        if balance < amount:
            raise InsufficientCreditsError(f"可用次数不足：本次需要 {amount} 次，当前剩余 {balance} 次")
        target = balance - amount
        # 先写流水再扣余额：若扣款写盘失败最多留下一条未生效的流水，不会出现已扣款却未计入 reserved 的情况。
        _append_log(phone, -amount, "reserve", reason or "预扣次数", target)
        user["credits"] = target
        user["updated_at"] = int(time.time())
        auth.write_user_store(store)
        return amount


def refund_credits(phone: str, amount: int, reason: str = "") -> int:
    amount = int(amount)
    if amount <= 0:
        return 0
    with storage.locked(_lock_path()):
        store = _store()
        user = _find_user(store, phone)
        if _is_exempt(user):
            return 0
        user["credits"] = _current_credits(user) + amount
        user["updated_at"] = int(time.time())
        auth.write_user_store(store)
        try:
            _append_log(phone, amount, "refund", reason or "次数退回", user["credits"])
        except Exception:
            # 退款以余额为准，流水属于尽力而为的审计记录。
            pass
        return amount


def settle_credits(phone: str, reserved: int, success_count: int, reason: str = "未使用次数退回") -> int:
    refundable = max(0, int(reserved) - max(0, int(success_count)))
    if refundable:
        return refund_credits(phone, refundable, reason)
    return 0


def admin_adjust_credits(
    phone: str,
    mode: str,
    amount: int,
    reason: str = "",
    operator: str | None = None,
) -> dict[str, Any]:
    """Change a user's credit balance. mode: set | add | subtract."""
    mode = (mode or "set").strip().lower()
    if mode not in {"set", "add", "subtract"}:
        raise ValueError("调整方式只能为 set、add 或 subtract")
    amount = int(amount)
    reason = (reason or "").strip()[:200]
    with storage.locked(_lock_path()):
        store = _store()
        user = _find_user(store, phone)
        current = _current_credits(user)
        if mode == "set":
            if amount < 0:
                raise ValueError("次数不能为负数")
            target = amount
        elif mode == "add":
            if amount <= 0:
                raise ValueError("增加的次数必须大于 0")
            target = current + amount
        else:
            if amount <= 0:
                raise ValueError("扣除的次数必须大于 0")
            target = current - amount
            if target < 0:
                raise ValueError("扣除后次数不能为负数")
        user["credits"] = target
        user["updated_at"] = int(time.time())
        auth.write_user_store(store)
        try:
            _append_log(
                phone,
                target - current,
                "admin_adjust",
                reason or f"管理员调整次数（{mode}）",
                target,
                operator=operator,
            )
        except Exception:
            # 流水写入失败时尽量把余额恢复原值，避免出现“余额已改但无流水”的不一致。
            try:
                rollback_store = _store()
                rollback_user = _find_user(rollback_store, phone)
                rollback_user["credits"] = current
                rollback_user["updated_at"] = int(time.time())
                auth.write_user_store(rollback_store)
            except Exception:
                pass
            raise
        return {"phone": auth.normalize_phone(phone), "credits": target, "delta": target - current}


def _codes_file() -> Path:
    return _settings().data_dir / "redeem_codes.json"


def _load_codes() -> list[dict[str, Any]]:
    path = _codes_file()
    if not path.exists():
        return []
    raw = storage.read_json_strict(path)
    if isinstance(raw, dict):
        raw = raw.get("codes", [])
    if not isinstance(raw, list):
        raise storage.CorruptDataError("卡密数据格式错误：redeem_codes.json")
    return raw


def _write_codes(codes: list[dict[str, Any]]) -> None:
    storage.atomic_write_json(_codes_file(), {"codes": codes}, mode=0o600)


def _snapshot(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def _restore(path: Path, text: str | None) -> None:
    try:
        if text is None:
            path.unlink(missing_ok=True)
        else:
            storage.atomic_write_text(path, text, mode=0o600)
    except Exception:
        pass


def _random_code(prefix: str = "DINK") -> str:
    groups = ["".join(secrets.choice(_CODE_ALPHABET) for _ in range(4)) for _ in range(3)]
    label = "".join(character for character in prefix.upper() if character.isalnum())[:8] or "DINK"
    return f"{label}-{'-'.join(groups)}"


def generate_redeem_codes(
    count: int = 10,
    credits: int = 10,
    *,
    created_by: str | None = None,
    prefix: str = "DINK",
) -> dict[str, Any]:
    count = int(count)
    credits = int(credits)
    if not 1 <= count <= 200:
        raise ValueError("生成数量需在 1 到 200 之间")
    if not 1 <= credits <= 100000:
        raise ValueError("每张卡密次数需在 1 到 100000 之间")
    with storage.locked(_lock_path()):
        codes = _load_codes()
        existing = {str(item.get("code", "")).upper() for item in codes}
        batch = f"{time.strftime('%Y%m%d')}-{secrets.token_hex(3)}"
        created_at = int(time.time())
        created: list[dict[str, Any]] = []
        while len(created) < count:
            code = _random_code(prefix)
            if code in existing:
                continue
            existing.add(code)
            item = {
                "code": code,
                "credits": credits,
                "batch": batch,
                "created_at": created_at,
                "created_by": auth.normalize_phone(created_by) if created_by else None,
                "used_by": None,
                "used_at": None,
            }
            created.append(item)
        codes.extend(created)
        _write_codes(codes)
        return {"batch": batch, "count": count, "credits": credits, "codes": [item["code"] for item in created], "items": created}


def list_redeem_codes(limit: int | None = None) -> list[dict[str, Any]]:
    with storage.locked(_lock_path()):
        codes = _load_codes()
    if limit is not None:
        codes = codes[-max(1, int(limit)):]
    return list(reversed(codes))


def redeem_code(phone: str, code: str) -> dict[str, Any]:
    normalized_code = "".join(str(code or "").strip().upper().split())
    if not normalized_code:
        raise ValueError("请输入卡密")
    with storage.locked(_lock_path()):
        codes = _load_codes()
        target = next((item for item in codes if str(item.get("code", "")).upper() == normalized_code), None)
        if target is None:
            raise ValueError("卡密不存在，请检查输入")
        if target.get("used_by"):
            raise ValueError("该卡密已被使用")
        added = int(target.get("credits") or 0)
        if added <= 0:
            raise ValueError("卡密次数无效，请联系管理员")
        store = _store()
        user = _find_user(store, phone)
        users_path = auth.users_file()
        logs_path = _logs_file()
        codes_path = _codes_file()
        snapshots = {
            users_path: _snapshot(users_path),
            logs_path: _snapshot(logs_path),
            codes_path: _snapshot(codes_path),
        }
        user["credits"] = _current_credits(user) + added
        user["updated_at"] = int(time.time())
        target["used_by"] = auth.normalize_phone(phone)
        target["used_at"] = int(time.time())
        try:
            auth.write_user_store(store)
            _write_codes(codes)
            _append_log(phone, added, "redeem", f"兑换卡密 {normalized_code}", user["credits"])
        except Exception:
            # 核销与加次必须一致：任一步失败则把三个文件恢复到操作前。
            for path, text in snapshots.items():
                _restore(path, text)
            raise
        return {
            "phone": auth.normalize_phone(phone),
            "code": normalized_code,
            "added": added,
            "credits": user["credits"],
            "balance": user["credits"],
        }
