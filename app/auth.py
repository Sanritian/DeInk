import base64
import hashlib
import hmac
import json
import secrets
import sys
import time
from pathlib import Path
from typing import Any

from fastapi import HTTPException, Request, Response, status

from . import runtime_settings, storage
from .config import settings


SESSION_COOKIE = "paper_cleaner_session"
SESSION_MAX_AGE_SECONDS = 7 * 24 * 60 * 60
JOB_ACCESS_MAX_AGE_SECONDS = 2 * 60 * 60
PASSWORD_ITERATIONS = 260_000


class UserExistsError(ValueError):
    """Raised when attempting to create a user whose phone number already exists."""


def _lock_path() -> Path:
    return storage.lock_path_for(settings.data_dir)


def ensure_auth_storage() -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    get_auth_secret()
    load_user_store()


def authenticate_user(phone: str, password: str) -> dict[str, str] | None:
    phone = normalize_phone(phone)
    with storage.locked(_lock_path()):
        record: dict[str, Any] | None = None
        for user in load_user_store()["users"]:
            if normalize_phone(user.get("phone", "")) != phone:
                continue
            if not user.get("active", True):
                return None
            record = dict(user)
            break
    if record is None:
        return None
    if verify_password(password, str(record.get("password_hash", ""))):
        return public_user(record)
    return None


def require_user(request: Request) -> dict[str, str]:
    user = get_request_user(request)
    if user:
        return user
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="not authenticated")


def get_request_user(request: Request) -> dict[str, str] | None:
    token = request.cookies.get(SESSION_COOKIE)
    payload = decode_session_token(token)
    if payload:
        phone = normalize_phone(str(payload.get("phone", "")))
        matched: dict[str, Any] | None = None
        with storage.locked(_lock_path()):
            for user in load_user_store()["users"]:
                if normalize_phone(user.get("phone", "")) == phone and user.get("active", True):
                    matched = dict(user)
                    break
        if matched is not None:
            try:
                token_stamp = int(payload.get("pwd_at", 0))
            except (TypeError, ValueError):
                token_stamp = -1
            if token_stamp == password_stamp(matched):
                return public_user(matched)
        # Invalid/stale cookie: fall through to API key authentication.

    api_key_user = get_api_key_user(request)
    if api_key_user:
        return api_key_user
    return None


def get_api_key_user(request: Request) -> dict[str, str] | None:
    if "authorization" not in request.headers:
        return None
    from .api_keys import request_user_from_api_key

    return request_user_from_api_key(request.headers.get("authorization"))


def password_stamp(user: dict[str, Any]) -> int:
    return int(user.get("password_set_at") or 0)


def bump_password_stamp(user: dict[str, Any]) -> None:
    user["password_set_at"] = max(int(time.time()), password_stamp(user) + 1)


def set_login_cookie(response: Response, user: dict[str, str]) -> None:
    phone = normalize_phone(user["phone"])
    with storage.locked(_lock_path()):
        record = next(
            (item for item in load_user_store()["users"] if normalize_phone(item.get("phone", "")) == phone),
            None,
        )
        stamp = password_stamp(record) if record else 0
    token = create_session_token(phone, stamp)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )


def clear_login_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, secure=settings.cookie_secure)


ROLES = {"admin", "user"}


def _normalize_role(user: dict[str, Any]) -> str:
    role = str(user.get("role") or "").strip().lower()
    if role in ROLES:
        return role
    return "admin" if user.get("username") == "admin" else "user"


def is_admin(user: dict[str, Any]) -> bool:
    return _normalize_role(user) == "admin"


def require_admin(request: Request) -> dict[str, str]:
    user = require_user(request)
    if not is_admin(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要管理员权限")
    if user.get("scope") not in {None, "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="该密钥没有 admin 作用域")
    return user


def _validate_user_fields(
    username: str,
    phone: str,
    password: str | None,
    *,
    role: str | None = None,
    require_password: bool = True,
) -> tuple[str, str]:
    phone = normalize_phone(phone)
    username = username.strip()
    if not username:
        raise ValueError("用户名不能为空")
    if not phone:
        raise ValueError("手机号不能为空")
    if require_password:
        if not password:
            raise ValueError("密码不能为空")
        if len(password) < 6:
            raise ValueError("密码至少 6 位")
    elif password is not None and len(password) < 6:
        raise ValueError("密码至少 6 位")
    if role is not None and role not in ROLES:
        raise ValueError("角色只能为 admin 或 user")
    return username, phone


def _create_user_with_hash(
    username: str,
    phone: str,
    password_hash: str,
    *,
    role: str = "user",
    active: bool = True,
    check_duplicate: bool = True,
) -> dict[str, Any]:
    """Create a user while the caller already holds the storage lock."""
    store = load_user_store()
    users = store["users"]
    normalized = normalize_phone(phone)
    if check_duplicate:
        for user in users:
            if normalize_phone(user.get("phone", "")) == normalized:
                raise UserExistsError("该手机号已注册")
    user = {
        "username": username,
        "phone": normalized,
        "password_hash": password_hash,
        "active": active,
        "role": role,
        "credits": runtime_settings.get_signup_credits(settings),
        "created_at": int(time.time()),
    }
    bump_password_stamp(user)
    users.append(user)
    write_user_store(store)
    return public_user(user)


def create_user(
    username: str,
    phone: str,
    password: str,
    *,
    role: str = "user",
    active: bool = True,
) -> dict[str, Any]:
    username, phone = _validate_user_fields(username, phone, password, role=role)
    password_hash = hash_password(password)
    with storage.locked(_lock_path()):
        return _create_user_with_hash(
            username,
            phone,
            password_hash,
            role=role,
            active=active,
            check_duplicate=True,
        )


def create_or_update_user(
    username: str,
    phone: str,
    password: str,
    *,
    active: bool = True,
    role: str | None = None,
) -> dict[str, Any]:
    username, phone = _validate_user_fields(username, phone, password, role=role)
    password_hash = hash_password(password)
    with storage.locked(_lock_path()):
        store = load_user_store()
        users = store["users"]
        for user in users:
            if normalize_phone(user.get("phone", "")) == phone:
                user.update(
                    {
                        "username": username,
                        "phone": phone,
                        "password_hash": password_hash,
                        "active": active,
                        "role": role or _normalize_role(user),
                        "updated_at": int(time.time()),
                    }
                )
                bump_password_stamp(user)
                write_user_store(store)
                return public_user(user)

        return _create_user_with_hash(
            username,
            phone,
            password_hash,
            role=role or "user",
            active=active,
            check_duplicate=False,
        )


def update_user(
    phone: str,
    *,
    username: str | None = None,
    password: str | None = None,
    role: str | None = None,
    active: bool | None = None,
) -> dict[str, Any]:
    phone = normalize_phone(phone)
    if username is not None and not username.strip():
        raise ValueError("用户名不能为空")
    if password is not None and len(password) < 6:
        raise ValueError("密码至少 6 位")
    if role is not None and role not in ROLES:
        raise ValueError("角色只能为 admin 或 user")
    if not phone:
        raise ValueError("手机号不能为空")
    password_hash = hash_password(password) if password is not None else None

    with storage.locked(_lock_path()):
        store = load_user_store()
        target = next((user for user in store["users"] if normalize_phone(user.get("phone", "")) == phone), None)
        if target is None:
            raise FileNotFoundError("用户不存在")

        will_be_active = target.get("active", True) if active is None else active
        will_be_admin = is_admin(target) if role is None else role == "admin"
        if not (will_be_active and will_be_admin):
            _ensure_admin_remains(store, exclude=target)

        if username is not None:
            target["username"] = username.strip()
        if password_hash is not None:
            target["password_hash"] = password_hash
            bump_password_stamp(target)
        if role is not None:
            target["role"] = role
        if active is not None:
            target["active"] = active
        target["updated_at"] = int(time.time())
        write_user_store(store)
        return public_user(target)


def delete_user(phone: str) -> dict[str, Any]:
    phone = normalize_phone(phone)
    with storage.locked(_lock_path()):
        store = load_user_store()
        target = next((user for user in store["users"] if normalize_phone(user.get("phone", "")) == phone), None)
        if target is None:
            raise FileNotFoundError("用户不存在")
        _ensure_admin_remains(store, exclude=target)
        store["users"] = [user for user in store["users"] if user is not target]
        write_user_store(store)
        return public_user(target)


def _ensure_admin_remains(store: dict[str, Any], *, exclude: dict[str, Any]) -> None:
    remaining = [
        user
        for user in store["users"]
        if user is not exclude and user.get("active", True) and is_admin(user)
    ]
    if not remaining:
        raise ValueError("至少需要保留一个可用的管理员账号")


def list_users() -> list[dict[str, str]]:
    with storage.locked(_lock_path()):
        users = load_user_store()["users"]
    return sorted(users, key=lambda user: (not is_admin(user), str(user.get("created_at") or 0), user["username"]))


def needs_setup() -> bool:
    """首次部署：还没有任何用户时需要在前台创建管理员。损坏时 fail-closed。"""
    users_path = users_file()
    with storage.locked(_lock_path()):
        if not users_path.exists():
            return True
        try:
            raw = storage.read_json_strict(users_path)
        except Exception:
            return False
        if isinstance(raw, list):
            users = raw
        elif isinstance(raw, dict) and isinstance(raw.get("users"), list):
            users = raw["users"]
        else:
            return False
        return not any(isinstance(item, dict) for item in users)


def create_initial_admin(username: str, phone: str, password: str) -> dict[str, Any]:
    if not needs_setup():
        raise PermissionError("已完成初始化，请直接登录")
    username, phone = _validate_user_fields(username, phone, password, role="admin")
    password_hash = hash_password(password)
    with storage.locked(_lock_path()):
        if not needs_setup():
            raise PermissionError("已完成初始化，请直接登录")
        return _create_user_with_hash(
            username,
            phone,
            password_hash,
            role="admin",
            active=True,
            check_duplicate=False,
        )


def load_user_store() -> dict[str, Any]:
    users_path = users_file()
    with storage.locked(_lock_path()):
        if not users_path.exists():
            # 首次部署由前台初始化流程创建管理员，不再自动生成默认账号
            return {"users": []}

        raw = storage.read_json_strict(users_path)
        if isinstance(raw, list):
            raw = {"users": raw}
        if not isinstance(raw, dict) or not isinstance(raw.get("users"), list):
            raise RuntimeError("用户文件格式错误，应为 {\"users\": [...]}")

        changed = False
        default_credits = runtime_settings.get_signup_credits(settings)
        for user in raw["users"]:
            if not isinstance(user, dict):
                raise RuntimeError("用户文件格式错误，users 只能包含对象")
            user["username"] = str(user.get("username") or "").strip()
            user["phone"] = normalize_phone(str(user.get("phone") or ""))
            user["active"] = bool(user.get("active", True))

            normalized_role = _normalize_role(user)
            if user.get("role") != normalized_role:
                user["role"] = normalized_role
                changed = True

            plain_password = user.pop("password", None)
            if plain_password:
                user["password_hash"] = hash_password(str(plain_password))
                user["updated_at"] = int(time.time())
                bump_password_stamp(user)
                changed = True

            raw_credits = user.get("credits", default_credits)
            try:
                credits = int(raw_credits)
            except (TypeError, ValueError):
                credits = default_credits
            if credits < 0:
                credits = default_credits
            if user.get("credits") != credits:
                user["credits"] = credits
                changed = True

            if not user["username"] or not user["phone"] or not user.get("password_hash"):
                raise RuntimeError("用户文件格式错误，每个用户都需要 username、phone、password_hash 或 password")

        if changed:
            write_user_store(raw)
        return raw


def write_user_store(store: dict[str, Any]) -> None:
    path = users_file()
    with storage.locked(_lock_path()):
        storage.atomic_write_json(path, store, mode=0o600)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("ascii"), PASSWORD_ITERATIONS)
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt}${b64encode(digest)}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations, salt, expected = password_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("ascii"), int(iterations))
        return hmac.compare_digest(b64encode(digest).encode("ascii"), expected.encode("ascii"))
    except Exception:
        return False


def create_session_token(phone: str, pwd_at: int = 0) -> str:
    payload = {
        "kind": "session",
        "phone": normalize_phone(phone),
        "pwd_at": int(pwd_at),
        "exp": int(time.time()) + SESSION_MAX_AGE_SECONDS,
    }
    payload_text = json.dumps(payload, ensure_ascii=True, separators=(",", ":"))
    payload_part = b64encode(payload_text.encode("utf-8"))
    signature = sign(payload_part.encode("ascii"))
    return f"{payload_part}.{signature}"


def decode_session_token(token: str | None) -> dict[str, Any] | None:
    payload = decode_signed_payload(token)
    if not payload or payload.get("kind") != "session":
        return None
    return payload


def create_job_access_token(phone: str, job_id: str) -> str:
    payload = {
        "kind": "job-access",
        "phone": normalize_phone(phone),
        "job_id": str(job_id),
        "exp": int(time.time()) + JOB_ACCESS_MAX_AGE_SECONDS,
    }
    payload_text = json.dumps(payload, ensure_ascii=True, separators=(",", ":"))
    payload_part = b64encode(payload_text.encode("utf-8"))
    signature = sign(payload_part.encode("ascii"))
    return f"{payload_part}.{signature}"


def verify_job_access_token(token: str | None, job_id: str) -> str | None:
    payload = decode_signed_payload(token)
    if not payload:
        return None
    if payload.get("kind") != "job-access" or str(payload.get("job_id", "")) != str(job_id):
        return None
    phone = normalize_phone(str(payload.get("phone", "")))
    if not phone:
        return None
    with storage.locked(_lock_path()):
        for user in load_user_store()["users"]:
            if normalize_phone(user.get("phone", "")) == phone and user.get("active", True):
                return phone
    return None


def decode_signed_payload(token: str | None) -> dict[str, Any] | None:
    if not token or not isinstance(token, str) or "." not in token:
        return None
    try:
        payload_part, signature = token.rsplit(".", 1)
        expected = sign(payload_part).encode("ascii")
        provided = signature.encode("ascii")
        if not hmac.compare_digest(expected, provided):
            return None
        payload = json.loads(b64decode(payload_part).decode("utf-8"))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    try:
        expires = int(payload.get("exp", 0))
    except (TypeError, ValueError):
        return None
    if expires < int(time.time()):
        return None
    return payload


def sign(value: bytes) -> str:
    payload = value.encode("utf-8") if isinstance(value, str) else value
    return b64encode(hmac.new(get_auth_secret(), payload, hashlib.sha256).digest())


def get_auth_secret() -> bytes:
    path = settings.data_dir / "auth_secret.txt"
    with storage.locked(_lock_path()):
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            try:
                existing = path.read_text(encoding="utf-8").strip()
            except OSError:
                existing = ""
            if existing:
                return existing.encode("utf-8")
        secret = secrets.token_urlsafe(48) + "\n"
        storage.atomic_write_text(path, secret, mode=0o600)
        return secret.strip().encode("utf-8")


def public_user(user: dict[str, Any]) -> dict[str, Any]:
    default_credits = runtime_settings.get_signup_credits(settings)
    try:
        credits = max(0, int(user.get("credits", default_credits)))
    except (TypeError, ValueError):
        credits = max(0, default_credits)
    return {
        "username": str(user["username"]),
        "phone": str(user["phone"]),
        "role": _normalize_role(user),
        "credits": credits,
    }


def public_account(user: dict[str, Any], job_count: int | None = None) -> dict[str, Any]:
    account: dict[str, Any] = {
        **public_user(user),
        "active": bool(user.get("active", True)),
        "created_at": int(user.get("created_at") or 0),
        "updated_at": int(user.get("updated_at") or user.get("created_at") or 0),
    }
    if job_count is not None:
        account["jobs_count"] = job_count
    return account


def normalize_phone(phone: str) -> str:
    return "".join(character for character in str(phone).strip() if character.isdigit())


def users_file() -> Path:
    return settings.data_dir / "users.json"


def b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.b64decode((value + padding).encode("ascii"), altchars=b"-_", validate=True)


def main(argv: list[str]) -> int:
    try:
        if len(argv) in {5, 6} and argv[1] == "add-user":
            role = argv[5] if len(argv) == 6 else None
            user = create_or_update_user(argv[2], argv[3], argv[4], role=role)
            print(f"saved user: {user['username']} {user['phone']} {user['role']}")
            return 0
        if len(argv) == 4 and argv[1] == "set-password":
            user = update_user(argv[2], password=argv[3])
            print(f"updated password: {user['username']} {user['phone']}")
            return 0
        if len(argv) == 4 and argv[1] == "set-role":
            user = update_user(argv[2], role=argv[3])
            print(f"updated role: {user['username']} {user['phone']} {user['role']}")
            return 0
        if len(argv) == 4 and argv[1] == "set-active":
            active = argv[3].strip().lower() in {"1", "true", "yes", "on", "active"}
            user = update_user(argv[2], active=active)
            print(f"updated active: {user['username']} {user['phone']} {'active' if active else 'disabled'}")
            return 0
        if len(argv) == 3 and argv[1] == "delete-user":
            user = delete_user(argv[2])
            print(f"deleted user: {user['username']} {user['phone']}")
            return 0
        if len(argv) == 2 and argv[1] == "list-users":
            for user in list_users():
                active = "active" if user.get("active", True) else "disabled"
                print(f"{user['username']}\t{user['phone']}\t{_normalize_role(user)}\t{active}")
            return 0
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}")
        return 1
    print("usage:")
    print("  python -m app.auth add-user <username> <phone> <password> [admin|user]")
    print("  python -m app.auth set-password <phone> <password>")
    print("  python -m app.auth set-role <phone> <admin|user>")
    print("  python -m app.auth set-active <phone> <active|disabled>")
    print("  python -m app.auth delete-user <phone>")
    print("  python -m app.auth list-users")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
