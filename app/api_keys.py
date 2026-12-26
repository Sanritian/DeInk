import hashlib
import secrets
import time
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status

from . import storage
from .auth import is_admin, load_user_store, normalize_phone, public_user
from .config import Settings, settings


KEY_PREFIX = "dink_"
SCOPES = {"jobs", "admin"}


def _lock_path(cfg: Settings) -> Path:
    return storage.lock_path_for(cfg.data_dir)


def api_keys_file(cfg: Settings | None = None) -> Path:
    cfg = cfg or settings
    return cfg.data_dir / "api_keys.json"


def load_api_keys(cfg: Settings | None = None) -> dict[str, Any]:
    cfg = cfg or settings
    path = api_keys_file(cfg)
    with storage.locked(_lock_path(cfg)):
        if not path.exists():
            return {"keys": []}
        raw = storage.read_json_strict(path)
    if isinstance(raw, list):
        raw = {"keys": raw}
    if not isinstance(raw, dict) or not isinstance(raw.get("keys"), list):
        raise storage.CorruptDataError("密钥数据格式错误：api_keys.json")
    return raw


def write_api_keys(store: dict[str, Any], cfg: Settings | None = None) -> None:
    cfg = cfg or settings
    path = api_keys_file(cfg)
    with storage.locked(_lock_path(cfg)):
        storage.atomic_write_json(path, store, mode=0o600)


def hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def generate_key() -> str:
    return KEY_PREFIX + secrets.token_urlsafe(32)


def today_key(now: int | None = None) -> str:
    return time.strftime("%Y-%m-%d", time.localtime(now if now is not None else int(time.time())))


def _normalize_daily_limit(value: Any) -> int:
    if value is None or value == "":
        return 0
    try:
        limit = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("每日限额必须是不小于 0 的整数") from exc
    if limit < 0:
        raise ValueError("每日限额不能为负数")
    return limit


def public_key(record: dict[str, Any]) -> dict[str, Any]:
    today = today_key()
    used_today = int(record.get("usage_count") or 0) if str(record.get("usage_day") or "") == today else 0
    return {
        "id": str(record.get("id") or ""),
        "name": str(record.get("name") or ""),
        "prefix": str(record.get("prefix") or ""),
        "owner_phone": str(record.get("owner_phone") or ""),
        "scope": str(record.get("scope") or "jobs"),
        "active": bool(record.get("active", True)),
        "created_at": int(record.get("created_at") or 0),
        "created_by": str(record.get("created_by") or ""),
        "last_used_at": int(record.get("last_used_at") or 0),
        "expires_at": int(record.get("expires_at") or 0),
        "daily_limit": int(record.get("daily_limit") or 0),
        "usage_today": used_today,
    }


def is_expired(record: dict[str, Any], now: int | None = None) -> bool:
    expires_at = int(record.get("expires_at") or 0)
    if expires_at <= 0:
        return False
    return expires_at <= (now if now is not None else int(time.time()))


def list_api_keys(cfg: Settings | None = None) -> list[dict[str, Any]]:
    store = load_api_keys(cfg)
    records = [public_key(item) for item in store["keys"] if isinstance(item, dict)]
    return sorted(records, key=lambda item: item.get("created_at", 0), reverse=True)


def create_api_key(
    name: str,
    owner_phone: str,
    *,
    scope: str = "jobs",
    expires_days: int | None = None,
    daily_limit: int = 0,
    created_by: str = "",
    cfg: Settings | None = None,
) -> tuple[dict[str, Any], str]:
    cfg = cfg or settings
    name = name.strip()
    if not name:
        raise ValueError("密钥名称不能为空")
    if scope not in SCOPES:
        raise ValueError("scope 只能为 jobs 或 admin")
    daily_limit = _normalize_daily_limit(daily_limit)

    with storage.locked(_lock_path(cfg)):
        owner = find_owner(owner_phone, cfg)
        if owner is None:
            raise ValueError("所属用户不存在")
        if scope == "admin" and not is_admin(owner):
            raise ValueError("admin 作用域只能分配给管理员账号")

        raw_key = generate_key()
        now = int(time.time())
        record = {
            "id": secrets.token_hex(8),
            "name": name,
            "prefix": raw_key[:12],
            "key_hash": hash_key(raw_key),
            "owner_phone": normalize_phone(owner_phone),
            "scope": scope,
            "active": True,
            "created_at": now,
            "created_by": created_by,
            "last_used_at": 0,
            "expires_at": now + expires_days * 24 * 60 * 60 if expires_days else 0,
            "daily_limit": daily_limit,
            "usage_day": "",
            "usage_count": 0,
        }
        store = load_api_keys(cfg)
        store["keys"].append(record)
        write_api_keys(store, cfg)
    return public_key(record), raw_key


def find_owner(owner_phone: str, cfg: Settings | None = None) -> dict[str, Any] | None:
    phone = normalize_phone(owner_phone)
    for user in load_user_store()["users"]:
        if normalize_phone(user.get("phone", "")) == phone and user.get("active", True):
            return user
    return None


def update_api_key(
    key_id: str,
    *,
    name: str | None = None,
    active: bool | None = None,
    daily_limit: int | None = None,
    cfg: Settings | None = None,
) -> dict[str, Any]:
    cfg = cfg or settings
    with storage.locked(_lock_path(cfg)):
        store = load_api_keys(cfg)
        target = next((item for item in store["keys"] if item.get("id") == key_id), None)
        if target is None:
            raise FileNotFoundError("密钥不存在")
        if name is not None:
            if not name.strip():
                raise ValueError("密钥名称不能为空")
            target["name"] = name.strip()
        if active is not None:
            target["active"] = active
        if daily_limit is not None:
            target["daily_limit"] = _normalize_daily_limit(daily_limit)
        write_api_keys(store, cfg)
    return public_key(target)


def delete_api_key(key_id: str, cfg: Settings | None = None) -> dict[str, Any]:
    cfg = cfg or settings
    with storage.locked(_lock_path(cfg)):
        store = load_api_keys(cfg)
        target = next((item for item in store["keys"] if item.get("id") == key_id), None)
        if target is None:
            raise FileNotFoundError("密钥不存在")
        store["keys"] = [item for item in store["keys"] if item.get("id") != key_id]
        write_api_keys(store, cfg)
    return public_key(target)


def parse_bearer(header: str | None) -> str | None:
    if not header:
        return None
    parts = header.strip().split(None, 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token if token.startswith(KEY_PREFIX) else None


def authenticate_api_key(raw_key: str, cfg: Settings | None = None) -> dict[str, Any] | None:
    cfg = cfg or settings
    if not raw_key or not raw_key.startswith(KEY_PREFIX):
        return None
    digest = hash_key(raw_key)
    with storage.locked(_lock_path(cfg)):
        store = load_api_keys(cfg)
        now = int(time.time())
        for record in store["keys"]:
            if not isinstance(record, dict):
                continue
            if not secrets.compare_digest(str(record.get("key_hash") or ""), digest):
                continue
            if not record.get("active", True) or is_expired(record, now):
                return None
            owner = find_owner(str(record.get("owner_phone") or ""), cfg)
            if owner is None:
                return None
            if record.get("scope") == "admin" and not is_admin(owner):
                return None
            day = today_key(now)
            used = int(record.get("usage_count") or 0) if str(record.get("usage_day") or "") == day else 0
            limit = int(record.get("daily_limit") or 0)
            if limit > 0 and used >= limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"该密钥今日调用次数已达上限（{limit} 次/天），请明天再试或联系管理员调整",
                )
            record["usage_day"] = day
            record["usage_count"] = used + 1
            record["last_used_at"] = now
            write_api_keys(store, cfg)
            return {"record": public_key(record), "user": owner}
    return None


def request_user_from_api_key(header: str | None, cfg: Settings | None = None) -> dict[str, Any] | None:
    raw_key = parse_bearer(header)
    if not raw_key:
        return None
    matched = authenticate_api_key(raw_key, cfg)
    if not matched:
        return None
    user = public_user(matched["user"])
    user["auth_type"] = "api_key"
    user["scope"] = matched["record"]["scope"]
    user["key_id"] = matched["record"]["id"]
    return user
