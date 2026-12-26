import re
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

from . import storage
from .config import Settings, settings


_SETTINGS_FILE_NAME = "app_settings.json"
_MAX_SIGNUP_CREDITS = 1_000_000
_MAX_URL_LENGTH = 500
_CREDENTIAL_PATTERN = re.compile(r"^[A-Za-z0-9+/=_-]{4,256}$")
_PROVIDER_NAMES = ("tencent", "baidu")
_BAIDU_WORDS_TYPES = ("handprint_mix", "handwring_only")


def settings_path(cfg: Settings = settings) -> Path:
    return Path(cfg.data_dir) / _SETTINGS_FILE_NAME


def _lock_path(cfg: Settings) -> Path:
    return storage.lock_path_for(cfg.data_dir)


def load_settings_overrides(cfg: Settings = settings) -> dict[str, Any]:
    path = settings_path(cfg)
    with storage.locked(_lock_path(cfg)):
        if not path.exists():
            return {}
        raw = storage.read_json_strict(path)
    if not isinstance(raw, dict):
        raise storage.CorruptDataError("配置数据格式错误：app_settings.json")
    return raw


def _write_settings_overrides(overrides: dict[str, Any], cfg: Settings = settings) -> None:
    with storage.locked(_lock_path(cfg)):
        storage.atomic_write_json(settings_path(cfg), overrides, mode=0o600)


def _signup_credits(overrides: dict[str, Any], cfg: Settings) -> int:
    raw = overrides.get("signup_credits", cfg.signup_credits)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = int(cfg.signup_credits)
    return max(0, min(value, _MAX_SIGNUP_CREDITS))


def get_signup_credits(cfg: Settings = settings) -> int:
    return _signup_credits(load_settings_overrides(cfg), cfg)


def get_faka_purchase_url(cfg: Settings = settings) -> str:
    overrides = load_settings_overrides(cfg)
    raw = overrides.get("faka_purchase_url", cfg.faka_purchase_url)
    return str(raw or "").strip()


def _tencent_credentials(overrides: dict[str, Any], cfg: Settings) -> dict[str, str]:
    secret_id = str(overrides.get("tencent_secret_id") or cfg.tencent_secret_id or "").strip()
    secret_key = str(overrides.get("tencent_secret_key") or cfg.tencent_secret_key or "").strip()
    return {"secret_id": secret_id, "secret_key": secret_key}


def get_tencent_credentials(cfg: Settings = settings) -> dict[str, str]:
    return _tencent_credentials(load_settings_overrides(cfg), cfg)


def apply_tencent_credentials(cfg: Settings = settings) -> Settings:
    creds = get_tencent_credentials(cfg)
    secret_id = creds["secret_id"] or None
    secret_key = creds["secret_key"] or None
    if secret_id == cfg.tencent_secret_id and secret_key == cfg.tencent_secret_key:
        return cfg
    return replace(cfg, tencent_secret_id=secret_id, tencent_secret_key=secret_key)


def _normalize_provider(value: Any, fallback: str = "tencent") -> str:
    candidate = str(value or "").strip().lower()
    return candidate if candidate in _PROVIDER_NAMES else fallback


def get_clean_provider(cfg: Settings = settings) -> str:
    overrides = load_settings_overrides(cfg)
    raw = overrides.get("clean_provider", cfg.clean_provider)
    return _normalize_provider(raw)


def get_question_provider(cfg: Settings = settings) -> str:
    overrides = load_settings_overrides(cfg)
    raw = overrides.get("question_provider", cfg.question_provider)
    return _normalize_provider(raw)


def _baidu_credentials(overrides: dict[str, Any], cfg: Settings) -> dict[str, str]:
    api_key = str(overrides.get("baidu_api_key") or cfg.baidu_api_key or "").strip()
    secret_key = str(overrides.get("baidu_secret_key") or cfg.baidu_secret_key or "").strip()
    return {"api_key": api_key, "secret_key": secret_key}


def get_baidu_credentials(cfg: Settings = settings) -> dict[str, str]:
    return _baidu_credentials(load_settings_overrides(cfg), cfg)


def apply_baidu_credentials(cfg: Settings = settings) -> Settings:
    creds = get_baidu_credentials(cfg)
    api_key = creds["api_key"] or None
    secret_key = creds["secret_key"] or None
    if api_key == cfg.baidu_api_key and secret_key == cfg.baidu_secret_key:
        return cfg
    return replace(cfg, baidu_api_key=api_key, baidu_secret_key=secret_key)


def _bool_override(overrides: dict[str, Any], key: str, env_value: bool) -> bool:
    raw = overrides.get(key, env_value)
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, (int, float)):
        return bool(raw)
    return str(raw).strip().lower() in {"1", "true", "yes", "on"}


def _baidu_options(overrides: dict[str, Any], cfg: Settings) -> dict[str, bool]:
    return {
        "enable_detect": _bool_override(overrides, "baidu_enable_detect", cfg.baidu_enable_detect),
        "enable_ori": _bool_override(overrides, "baidu_enable_ori", cfg.baidu_enable_ori),
    }


def get_baidu_options(cfg: Settings = settings) -> dict[str, bool]:
    return _baidu_options(load_settings_overrides(cfg), cfg)


def _tencent_erase_options(overrides: dict[str, Any], cfg: Settings) -> dict[str, bool]:
    return {
        "crop": _bool_override(overrides, "tencent_erase_crop", cfg.tencent_erase_crop),
        "deskew": _bool_override(overrides, "tencent_erase_deskew", cfg.tencent_erase_deskew),
        "sharpen": _bool_override(overrides, "tencent_erase_sharpen", cfg.tencent_erase_sharpen),
        "color": _bool_override(overrides, "tencent_erase_color", cfg.tencent_erase_color),
    }


def get_tencent_erase_options(cfg: Settings = settings) -> dict[str, bool]:
    return _tencent_erase_options(load_settings_overrides(cfg), cfg)


def _tencent_question_options(overrides: dict[str, Any], cfg: Settings) -> dict[str, bool]:
    return {
        "enable_image_crop": _bool_override(overrides, "tencent_q_enable_image_crop", cfg.tencent_q_enable_image_crop),
        "only_detect_border": _bool_override(overrides, "tencent_q_only_border", cfg.tencent_q_only_border),
        "use_new_model": _bool_override(overrides, "tencent_q_use_new_model", cfg.tencent_use_new_model),
        "allow_cross_column": _bool_override(overrides, "tencent_q_allow_cross_column", cfg.tencent_q_allow_cross_column),
    }


def get_tencent_question_options(cfg: Settings = settings) -> dict[str, bool]:
    return _tencent_question_options(load_settings_overrides(cfg), cfg)


def _baidu_question_options(overrides: dict[str, Any], cfg: Settings) -> dict[str, Any]:
    words_type = str(overrides.get("baidu_q_words_type") or cfg.baidu_q_words_type or "handprint_mix").strip().lower()
    if words_type not in _BAIDU_WORDS_TYPES:
        words_type = "handprint_mix"
    return {
        "detect_direction": _bool_override(overrides, "baidu_q_detect_direction", cfg.baidu_q_detect_direction),
        "enhance": _bool_override(overrides, "baidu_q_enhance", cfg.baidu_q_enhance),
        "splice_text": _bool_override(overrides, "baidu_q_splice_text", cfg.baidu_q_splice_text),
        "words_type": words_type,
    }


def get_baidu_question_options(cfg: Settings = settings) -> dict[str, Any]:
    return _baidu_question_options(load_settings_overrides(cfg), cfg)


def _mask_secret(value: str, visible: int = 4) -> str:
    if not value:
        return ""
    if len(value) <= visible * 2:
        return "*" * len(value)
    return f"{value[:visible]}****{value[-visible:]}"


def _credential_source(overrides: dict[str, Any], key: str, env_value: str | None) -> str:
    if str(overrides.get(key) or "").strip():
        return "admin"
    return "env" if str(env_value or "").strip() else "none"


def get_admin_settings(cfg: Settings = settings) -> dict[str, Any]:
    with storage.locked(_lock_path(cfg)):
        overrides = load_settings_overrides(cfg)
        creds = _tencent_credentials(overrides, cfg)
        baidu = _baidu_credentials(overrides, cfg)
        baidu_options = _baidu_options(overrides, cfg)
        clean_provider = _normalize_provider(overrides.get("clean_provider", cfg.clean_provider))
        question_provider = _normalize_provider(overrides.get("question_provider", cfg.question_provider))
        tc_erase = _tencent_erase_options(overrides, cfg)
        tc_q = _tencent_question_options(overrides, cfg)
        baidu_q = _baidu_question_options(overrides, cfg)
        return {
            "signup_credits": _signup_credits(overrides, cfg),
            "faka_purchase_url": str(overrides.get("faka_purchase_url", cfg.faka_purchase_url) or "").strip(),
            "env_signup_credits": int(cfg.signup_credits),
            "env_faka_purchase_url": str(cfg.faka_purchase_url or "").strip(),
            "tencent_secret_id_masked": _mask_secret(creds["secret_id"]),
            "tencent_secret_key_masked": _mask_secret(creds["secret_key"], visible=2),
            "tencent_secret_id_source": _credential_source(overrides, "tencent_secret_id", cfg.tencent_secret_id),
            "tencent_secret_key_source": _credential_source(overrides, "tencent_secret_key", cfg.tencent_secret_key),
            "tencent_configured": bool(creds["secret_id"] and creds["secret_key"]),
            "clean_provider": clean_provider,
            "question_provider": question_provider,
            "env_clean_provider": _normalize_provider(cfg.clean_provider),
            "env_question_provider": _normalize_provider(cfg.question_provider),
            "baidu_api_key_masked": _mask_secret(baidu["api_key"]),
            "baidu_secret_key_masked": _mask_secret(baidu["secret_key"], visible=2),
            "baidu_api_key_source": _credential_source(overrides, "baidu_api_key", cfg.baidu_api_key),
            "baidu_secret_key_source": _credential_source(overrides, "baidu_secret_key", cfg.baidu_secret_key),
            "baidu_configured": bool(baidu["api_key"] and baidu["secret_key"]),
            "baidu_enable_detect": baidu_options["enable_detect"],
            "baidu_enable_ori": baidu_options["enable_ori"],
            "env_baidu_enable_detect": bool(cfg.baidu_enable_detect),
            "env_baidu_enable_ori": bool(cfg.baidu_enable_ori),
            "tencent_erase_crop": tc_erase["crop"],
            "tencent_erase_deskew": tc_erase["deskew"],
            "tencent_erase_sharpen": tc_erase["sharpen"],
            "tencent_erase_color": tc_erase["color"],
            "tencent_q_enable_image_crop": tc_q["enable_image_crop"],
            "tencent_q_only_border": tc_q["only_detect_border"],
            "tencent_q_use_new_model": tc_q["use_new_model"],
            "tencent_q_allow_cross_column": tc_q["allow_cross_column"],
            "baidu_q_detect_direction": baidu_q["detect_direction"],
            "baidu_q_enhance": baidu_q["enhance"],
            "baidu_q_splice_text": baidu_q["splice_text"],
            "baidu_q_words_type": baidu_q["words_type"],
            "updated_at": int(overrides.get("updated_at") or 0),
            "overridden": bool(overrides),
        }


def update_admin_settings(
    cfg: Settings = settings,
    *,
    signup_credits: int | None = None,
    faka_purchase_url: str | None = None,
    tencent_secret_id: str | None = None,
    tencent_secret_key: str | None = None,
    clear_tencent_credentials: bool = False,
    clean_provider: str | None = None,
    question_provider: str | None = None,
    baidu_api_key: str | None = None,
    baidu_secret_key: str | None = None,
    clear_baidu_credentials: bool = False,
    baidu_enable_detect: bool | None = None,
    baidu_enable_ori: bool | None = None,
    tencent_erase_crop: bool | None = None,
    tencent_erase_deskew: bool | None = None,
    tencent_erase_sharpen: bool | None = None,
    tencent_erase_color: bool | None = None,
    tencent_q_enable_image_crop: bool | None = None,
    tencent_q_only_border: bool | None = None,
    tencent_q_use_new_model: bool | None = None,
    tencent_q_allow_cross_column: bool | None = None,
    baidu_q_detect_direction: bool | None = None,
    baidu_q_enhance: bool | None = None,
    baidu_q_splice_text: bool | None = None,
    baidu_q_words_type: str | None = None,
) -> dict[str, Any]:
    with storage.locked(_lock_path(cfg)):
        overrides = load_settings_overrides(cfg)
        if signup_credits is not None:
            if isinstance(signup_credits, bool):
                raise ValueError("注册赠送次数必须为整数")
            try:
                credits_value = int(signup_credits)
            except (TypeError, ValueError) as exc:
                raise ValueError("注册赠送次数必须为整数") from exc
            if credits_value < 0 or credits_value > _MAX_SIGNUP_CREDITS:
                raise ValueError(f"注册赠送次数需在 0 到 {_MAX_SIGNUP_CREDITS} 之间")
            overrides["signup_credits"] = credits_value
        if faka_purchase_url is not None:
            url = str(faka_purchase_url).strip()
            if len(url) > _MAX_URL_LENGTH:
                raise ValueError("发卡网购买链接过长")
            if url and not (url.startswith("http://") or url.startswith("https://")):
                raise ValueError("发卡网购买链接需以 http:// 或 https:// 开头")
            overrides["faka_purchase_url"] = url
        if clear_tencent_credentials:
            overrides.pop("tencent_secret_id", None)
            overrides.pop("tencent_secret_key", None)
        for key, label, raw_value in (
            ("tencent_secret_id", "腾讯云 SecretId", tencent_secret_id),
            ("tencent_secret_key", "腾讯云 SecretKey", tencent_secret_key),
        ):
            if raw_value is None:
                continue
            value = str(raw_value).strip()
            if not value:
                continue
            if not _CREDENTIAL_PATTERN.fullmatch(value):
                raise ValueError(f"{label} 格式不正确（仅支持 4~256 位字母、数字及 + / = _ -）")
            overrides[key] = value
        if clean_provider is not None:
            provider = str(clean_provider).strip().lower()
            if provider not in _PROVIDER_NAMES:
                raise ValueError("清痕引擎仅支持 tencent 或 baidu")
            overrides["clean_provider"] = provider
        if question_provider is not None:
            provider = str(question_provider).strip().lower()
            if provider not in _PROVIDER_NAMES:
                raise ValueError("切题引擎仅支持 tencent 或 baidu")
            overrides["question_provider"] = provider
        if baidu_enable_detect is not None:
            if not isinstance(baidu_enable_detect, bool):
                raise ValueError("百度去手写边缘检测开关必须为布尔值")
            overrides["baidu_enable_detect"] = baidu_enable_detect
        if baidu_enable_ori is not None:
            if not isinstance(baidu_enable_ori, bool):
                raise ValueError("百度去手写方向转正开关必须为布尔值")
            overrides["baidu_enable_ori"] = baidu_enable_ori
        if clear_baidu_credentials:
            overrides.pop("baidu_api_key", None)
            overrides.pop("baidu_secret_key", None)
        for key, label, raw_value in (
            ("baidu_api_key", "百度智能云 API Key", baidu_api_key),
            ("baidu_secret_key", "百度智能云 Secret Key", baidu_secret_key),
        ):
            if raw_value is None:
                continue
            value = str(raw_value).strip()
            if not value:
                continue
            if not _CREDENTIAL_PATTERN.fullmatch(value):
                raise ValueError(f"{label} 格式不正确（仅支持 4~256 位字母、数字及 + / = _ -）")
            overrides[key] = value
        for key, label, raw_bool in (
            ("tencent_erase_crop", "腾讯云清痕切边开关", tencent_erase_crop),
            ("tencent_erase_deskew", "腾讯云清痕弯曲矫正开关", tencent_erase_deskew),
            ("tencent_erase_sharpen", "腾讯云清痕增强锐化开关", tencent_erase_sharpen),
            ("tencent_erase_color", "腾讯云清痕彩色输出开关", tencent_erase_color),
            ("tencent_q_enable_image_crop", "腾讯云切题切边矫正开关", tencent_q_enable_image_crop),
            ("tencent_q_only_border", "腾讯云切题仅检测边框开关", tencent_q_only_border),
            ("tencent_q_use_new_model", "腾讯云切题模型开关", tencent_q_use_new_model),
            ("tencent_q_allow_cross_column", "腾讯云切题跨栏检测开关", tencent_q_allow_cross_column),
            ("baidu_q_detect_direction", "百度切题朝向检测开关", baidu_q_detect_direction),
            ("baidu_q_enhance", "百度切题图像增强开关", baidu_q_enhance),
            ("baidu_q_splice_text", "百度切题文本拼接开关", baidu_q_splice_text),
        ):
            if raw_bool is None:
                continue
            if not isinstance(raw_bool, bool):
                raise ValueError(f"{label}必须为布尔值")
            overrides[key] = raw_bool
        if baidu_q_words_type is not None:
            words_type = str(baidu_q_words_type).strip().lower()
            if words_type not in _BAIDU_WORDS_TYPES:
                raise ValueError("百度切题文字类型仅支持 handprint_mix 或 handwring_only")
            overrides["baidu_q_words_type"] = words_type
        overrides["updated_at"] = int(time.time())
        _write_settings_overrides(overrides, cfg)
        return get_admin_settings(cfg)
