import shutil
import time
from pathlib import Path
from typing import Any

from .config import Settings, settings
from .pipeline import job_summary, read_json


def jobs_root(cfg: Settings | None = None) -> Path:
    cfg = cfg or settings
    return cfg.data_dir / "jobs" / "by-user"


def list_all_jobs(cfg: Settings | None = None) -> list[dict[str, Any]]:
    root = jobs_root(cfg)
    if not root.exists():
        return []

    jobs: list[dict[str, Any]] = []
    for meta_path in root.glob("*/*/meta.json"):
        job_dir = meta_path.parent
        try:
            metadata = read_json(meta_path)
        except Exception:
            continue
        owner = metadata.get("owner") or {}
        job_phone = str(owner.get("phone") or job_dir.parent.name)
        summary = job_summary(metadata, job_dir)
        summary.update(
            {
                "owner_username": str(owner.get("username") or ""),
                "owner_phone": job_phone,
                "size_bytes": directory_size(job_dir),
            }
        )
        jobs.append(summary)
    return sorted(jobs, key=lambda item: item.get("created_at", 0), reverse=True)


def delete_job(owner_phone: str, job_id: str, cfg: Settings | None = None) -> bool:
    phone = "".join(character for character in str(owner_phone) if character.isdigit())
    if not phone or "/" in job_id or "\\" in job_id or job_id in {"", ".", ".."}:
        return False
    target = jobs_root(cfg) / phone / job_id
    if not target.is_dir():
        return False
    shutil.rmtree(target, ignore_errors=True)
    return True


def jobs_count_by_phone(cfg: Settings | None = None) -> dict[str, int]:
    counts: dict[str, int] = {}
    root = jobs_root(cfg)
    if not root.exists():
        return counts
    for meta_path in root.glob("*/*/meta.json"):
        phone = meta_path.parent.parent.name
        counts[phone] = counts.get(phone, 0) + 1
    return counts


def _path_size(path: Path) -> int:
    total = 0
    for item in path.rglob("*"):
        try:
            if item.is_file():
                total += item.stat().st_size
        except OSError:
            continue
    return total


def storage_bytes(cfg: Settings | None = None) -> int:
    cfg = cfg or settings
    if not cfg.data_dir.exists():
        return 0
    return _path_size(cfg.data_dir)


def directory_size(path: Path) -> int:
    return _path_size(path)


def admin_overview(
    users: list[dict[str, Any]],
    jobs: list[dict[str, Any]],
    cfg: Settings | None = None,
) -> dict[str, Any]:
    cfg = cfg or settings
    total_pages = sum(int(job.get("pages_count") or 0) for job in jobs)
    total_questions = sum(int(job.get("questions_count") or 0) for job in jobs)
    exported_jobs = sum(1 for job in jobs if job.get("has_output"))
    active_users = sum(1 for user in users if user.get("active", True))
    now = int(time.time())
    day_ago = now - 24 * 60 * 60
    jobs_today = sum(1 for job in jobs if int(job.get("created_at") or 0) >= day_ago)
    return {
        "users_total": len(users),
        "users_active": active_users,
        "users_admin": sum(1 for user in users if user.get("role") == "admin"),
        "jobs_total": len(jobs),
        "jobs_exported": exported_jobs,
        "jobs_today": jobs_today,
        "pages_total": total_pages,
        "questions_total": total_questions,
        "storage_bytes": storage_bytes(cfg),
        "generated_at": now,
    }
