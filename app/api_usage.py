import time
from pathlib import Path
from typing import Any

from . import storage
from .config import Settings, settings


_MAX_RECORDS = 500
_PROVIDERS = ("tencent", "baidu")
_ACTIONS = ("erase", "detect")


def _lock_path(cfg: Settings) -> Path:
    return storage.lock_path_for(cfg.data_dir)


def usage_file(cfg: Settings | None = None) -> Path:
    cfg = cfg or settings
    return cfg.data_dir / "api_usage.json"


def _empty_counts() -> dict[str, dict[str, int]]:
    return {action: {"ok": 0, "failed": 0} for action in _ACTIONS}


def _empty_providers() -> dict[str, dict[str, dict[str, int]]]:
    return {provider: _empty_counts() for provider in _PROVIDERS}


def _empty_ledger() -> dict[str, Any]:
    return {
        "version": 1,
        "updated_at": 0,
        "totals": _empty_providers(),
        "daily": {},
        "records": [],
    }


def _normalize_provider(provider: Any) -> str | None:
    value = str(provider or "").strip().lower()
    return value if value in _PROVIDERS else None


def _normalize_action(action: Any) -> str | None:
    value = str(action or "").strip().lower()
    return value if value in _ACTIONS else None


def _load(cfg: Settings | None = None) -> dict[str, Any]:
    path = usage_file(cfg)
    if not path.exists():
        return _empty_ledger()
    raw = storage.read_json_lenient(path, _empty_ledger)
    if not isinstance(raw, dict):
        return _empty_ledger()
    ledger = _empty_ledger()
    totals = raw.get("totals")
    if isinstance(totals, dict):
        for provider in _PROVIDERS:
            block = totals.get(provider)
            if not isinstance(block, dict):
                continue
            for action in _ACTIONS:
                counts = block.get(action)
                if isinstance(counts, dict):
                    ledger["totals"][provider][action]["ok"] = max(0, int(counts.get("ok") or 0))
                    ledger["totals"][provider][action]["failed"] = max(0, int(counts.get("failed") or 0))
    daily = raw.get("daily")
    if isinstance(daily, dict):
        for day, day_block in daily.items():
            if not isinstance(day, str) or not isinstance(day_block, dict):
                continue
            normalized_day = _empty_providers()
            for provider in _PROVIDERS:
                block = day_block.get(provider)
                if not isinstance(block, dict):
                    continue
                for action in _ACTIONS:
                    counts = block.get(action)
                    if isinstance(counts, dict):
                        normalized_day[provider][action]["ok"] = max(0, int(counts.get("ok") or 0))
                        normalized_day[provider][action]["failed"] = max(0, int(counts.get("failed") or 0))
            if any(
                normalized_day[provider][action][status]
                for provider in _PROVIDERS
                for action in _ACTIONS
                for status in ("ok", "failed")
            ):
                ledger["daily"][day] = normalized_day
    records = raw.get("records")
    if isinstance(records, list):
        ledger["records"] = [item for item in records if isinstance(item, dict)][-_MAX_RECORDS:]
    try:
        ledger["updated_at"] = int(raw.get("updated_at") or 0)
    except (TypeError, ValueError):
        ledger["updated_at"] = 0
    return ledger


def _write(ledger: dict[str, Any], cfg: Settings | None = None) -> None:
    cfg = cfg or settings
    with storage.locked(_lock_path(cfg)):
        storage.atomic_write_json(usage_file(cfg), ledger, mode=0o600)


def record_api_call(
    provider: str,
    action: str,
    ok: bool,
    *,
    page: int | None = None,
    job_id: str | None = None,
    owner_phone: str | None = None,
    request_id: str | None = None,
    error: str | None = None,
    cfg: Settings | None = None,
    now: int | None = None,
) -> dict[str, Any] | None:
    """Record one real cloud OCR request (success or failure) for billing reconciliation."""
    cfg = cfg or settings
    normalized_provider = _normalize_provider(provider)
    normalized_action = _normalize_action(action)
    if not normalized_provider or not normalized_action:
        return None
    timestamp = int(now if now is not None else time.time())
    day = time.strftime("%Y-%m-%d", time.localtime(timestamp))
    status = "ok" if ok else "failed"
    record: dict[str, Any] = {
        "at": timestamp,
        "day": day,
        "provider": normalized_provider,
        "action": normalized_action,
        "status": status,
    }
    if page is not None:
        try:
            record["page"] = int(page)
        except (TypeError, ValueError):
            pass
    if job_id:
        record["job_id"] = str(job_id)
    if owner_phone:
        record["owner_phone"] = str(owner_phone)
    if request_id:
        record["request_id"] = str(request_id)
    if error:
        record["error"] = str(error)[:300]
    with storage.locked(_lock_path(cfg)):
        ledger = _load(cfg)
        ledger["totals"][normalized_provider][normalized_action][status] += 1
        day_block = ledger["daily"].setdefault(day, _empty_providers())
        day_block[normalized_provider][normalized_action][status] += 1
        ledger["records"].append(record)
        if len(ledger["records"]) > _MAX_RECORDS:
            ledger["records"] = ledger["records"][-_MAX_RECORDS:]
        ledger["updated_at"] = timestamp
        _write(ledger, cfg)
    return record


def _expand(block: dict[str, Any] | None) -> dict[str, Any]:
    result: dict[str, Any] = {}
    block = block if isinstance(block, dict) else {}
    for provider in _PROVIDERS:
        provider_block = block.get(provider) if isinstance(block.get(provider), dict) else {}
        provider_result: dict[str, Any] = {}
        provider_ok = 0
        provider_failed = 0
        for action in _ACTIONS:
            counts = provider_block.get(action) if isinstance(provider_block.get(action), dict) else {}
            action_ok = max(0, int(counts.get("ok") or 0))
            action_failed = max(0, int(counts.get("failed") or 0))
            provider_result[action] = {
                "ok": action_ok,
                "failed": action_failed,
                "total": action_ok + action_failed,
            }
            provider_ok += action_ok
            provider_failed += action_failed
        provider_result["ok"] = provider_ok
        provider_result["failed"] = provider_failed
        provider_result["total"] = provider_ok + provider_failed
        result[provider] = provider_result
    return result


def _range_days(days: int, now: int) -> list[str]:
    start = now - max(0, days - 1) * 24 * 60 * 60
    return [
        time.strftime("%Y-%m-%d", time.localtime(start + offset * 24 * 60 * 60))
        for offset in range(days)
    ]


def _aggregate_days(daily: dict[str, Any], dates: list[str]) -> dict[str, Any]:
    block = _empty_providers()
    for day in dates:
        day_block = daily.get(day)
        if not isinstance(day_block, dict):
            continue
        for provider in _PROVIDERS:
            source = day_block.get(provider)
            if not isinstance(source, dict):
                continue
            for action in _ACTIONS:
                counts = source.get(action)
                if not isinstance(counts, dict):
                    continue
                block[provider][action]["ok"] += max(0, int(counts.get("ok") or 0))
                block[provider][action]["failed"] += max(0, int(counts.get("failed") or 0))
    return block


def usage_summary(cfg: Settings | None = None, *, days: int = 14, now: int | None = None) -> dict[str, Any]:
    cfg = cfg or settings
    timestamp = int(now if now is not None else time.time())
    days = max(1, min(90, int(days)))
    with storage.locked(_lock_path(cfg)):
        ledger = _load(cfg)
    daily = ledger["daily"]
    today = time.strftime("%Y-%m-%d", time.localtime(timestamp))
    last7 = _range_days(7, timestamp)
    last30 = _range_days(30, timestamp)
    daily_rows: list[dict[str, Any]] = []
    for day in reversed(_range_days(days, timestamp)):
        expanded = _expand(daily.get(day))
        row: dict[str, Any] = {"date": day}
        for provider in _PROVIDERS:
            provider_row = expanded[provider]
            row[provider] = {
                "erase": provider_row["erase"]["total"],
                "detect": provider_row["detect"]["total"],
                "ok": provider_row["ok"],
                "failed": provider_row["failed"],
                "total": provider_row["total"],
            }
        daily_rows.append(row)
    records = sorted(
        ledger["records"][-100:],
        key=lambda item: int(item.get("at") or 0),
        reverse=True,
    )
    return {
        "generated_at": timestamp,
        "today": today,
        "days": days,
        "totals": _expand(ledger["totals"]),
        "today_counts": _expand(daily.get(today)),
        "last7d": _expand(_aggregate_days(daily, last7)),
        "last30d": _expand(_aggregate_days(daily, last30)),
        "daily": daily_rows,
        "records": records,
        "updated_at": max((int(item.get("at") or 0) for item in ledger["records"]), default=ledger["updated_at"]),
    }
