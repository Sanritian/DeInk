import base64
import functools
import inspect
import io
import json
import math
import re
import shutil
import statistics
import threading
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

import cv2
import fitz
import numpy as np
from PIL import Image, ImageFilter, ImageMath, ImageOps

from . import api_usage, runtime_settings, storage
from .config import Settings, settings
from .page_geometry import rectify_page_photo
from .providers.baidu_ocr import BaiduHandwritingEraser, BaiduQuestionSplitter
from .providers.tencent_ocr import TencentHandwritingEraser, TencentQuestionSplitter


MAX_UPLOAD_FILE_BYTES = 25 * 1024 * 1024
MAX_UPLOAD_TOTAL_BYTES = 100 * 1024 * 1024
MAX_MASK_BASE64_CHARS = 24_000_000
MAX_MASK_BYTES = 16 * 1024 * 1024
MAX_MASK_SIDE = 20_000
MAX_MASK_PIXELS = 80_000_000

_JOB_LOCKS: dict[tuple[str, str], threading.RLock] = {}
_JOB_LOCKS_GUARD = threading.Lock()


def _job_lock(cfg: Settings, job_id: str) -> threading.RLock:
    key = (str(Path(cfg.data_dir)), str(job_id))
    with _JOB_LOCKS_GUARD:
        lock = _JOB_LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()
            _JOB_LOCKS[key] = lock
        return lock


def _lock_job(func: Callable[..., Any]) -> Callable[..., Any]:
    """Serialize mutations of one job's meta/exports while keeping different jobs parallel."""
    signature = inspect.signature(func)

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        bound = signature.bind(*args, **kwargs)
        bound.apply_defaults()
        cfg = bound.arguments.get("cfg") or settings
        job_id = bound.arguments.get("job_id")
        with _job_lock(cfg, str(job_id)):
            return func(*args, **kwargs)

    return wrapper


def _create_handwriting_eraser(cfg: Settings) -> Any:
    if runtime_settings.get_clean_provider(cfg) == "baidu":
        return BaiduHandwritingEraser(cfg)
    return TencentHandwritingEraser(cfg)


def _create_question_splitter(cfg: Settings) -> Any:
    if runtime_settings.get_question_provider(cfg) == "baidu":
        return BaiduQuestionSplitter(cfg)
    return TencentQuestionSplitter(cfg)


SUPPORTED_IMAGES = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}


@dataclass
class PageInfo:
    page: int
    image_url: str
    cleaned_image_url: str
    width: int
    height: int
    question_image_url: str | None = None
    question_width: int | None = None
    question_height: int | None = None
    manual_erased: bool = False
    cleaned_error: str | None = None
    cleaned_available: bool = True
    question_error: str | None = None


@dataclass
class Question:
    id: str
    page: int
    index: int
    label: str
    bbox: list[int]
    text: str
    source: str


def empty_ocr_usage() -> dict[str, Any]:
    return {
        "erase_calls": 0,
        "erase_failed": 0,
        "detect_calls": 0,
        "detect_failed": 0,
        "total_calls": 0,
        "failed_calls": 0,
        "records": [],
    }


def _derive_ocr_usage(meta: dict[str, Any]) -> dict[str, Any]:
    usage = empty_ocr_usage()
    cleaning = meta.get("cleaning") or {}
    for entry in cleaning.get("pages") or []:
        if not isinstance(entry, dict):
            continue
        usage["erase_calls"] += 1
        if entry.get("error"):
            usage["erase_failed"] += 1
    for page in meta.get("pages") or []:
        if page.get("question_image_url"):
            usage["detect_calls"] += 1
    usage["total_calls"] = usage["erase_calls"] + usage["detect_calls"]
    usage["failed_calls"] = usage["erase_failed"] + usage["detect_failed"]
    return usage


def _normalized_ocr_usage(meta: dict[str, Any]) -> dict[str, Any]:
    usage = meta.get("ocr_usage")
    if not isinstance(usage, dict):
        usage = _derive_ocr_usage(meta)
        meta["ocr_usage"] = usage
        return usage
    for key in ("erase_calls", "erase_failed", "detect_calls", "detect_failed", "total_calls", "failed_calls"):
        try:
            usage[key] = int(usage.get(key) or 0)
        except (TypeError, ValueError):
            usage[key] = 0
    usage["erase_calls"] = max(usage["erase_calls"], 0)
    usage["erase_failed"] = max(usage["erase_failed"], 0)
    usage["detect_calls"] = max(usage["detect_calls"], 0)
    usage["detect_failed"] = max(usage["detect_failed"], 0)
    if not usage["total_calls"]:
        usage["total_calls"] = usage["erase_calls"] + usage["detect_calls"]
    if not usage["failed_calls"]:
        usage["failed_calls"] = usage["erase_failed"] + usage["detect_failed"]
    if not isinstance(usage.get("records"), list):
        usage["records"] = []
    return usage


def ocr_usage_summary(meta: dict[str, Any]) -> dict[str, Any]:
    usage = _normalized_ocr_usage(meta)
    return {
        "erase_calls": usage["erase_calls"],
        "erase_failed": usage["erase_failed"],
        "detect_calls": usage["detect_calls"],
        "detect_failed": usage["detect_failed"],
        "total_calls": usage["total_calls"],
        "failed_calls": usage["failed_calls"],
        "records": list(usage.get("records") or [])[-200:],
    }


def _record_ocr_call(
    meta: dict[str, Any],
    action: str,
    page: int,
    ok: bool,
    request_id: str | None = None,
    error: str | None = None,
    *,
    provider: str | None = None,
    cfg: Settings | None = None,
) -> None:
    usage = _normalized_ocr_usage(meta)
    calls_key = "erase_calls" if action == "erase" else "detect_calls"
    failed_key = "erase_failed" if action == "erase" else "detect_failed"
    usage[calls_key] += 1
    if not ok:
        usage[failed_key] += 1
    usage["total_calls"] = usage["erase_calls"] + usage["detect_calls"]
    usage["failed_calls"] = usage["erase_failed"] + usage["detect_failed"]
    record: dict[str, Any] = {
        "action": action,
        "page": int(page),
        "status": "ok" if ok else "failed",
        "at": int(time.time()),
    }
    if request_id:
        record["request_id"] = str(request_id)
    if error:
        record["error"] = str(error)[:300]
    usage.setdefault("records", []).append(record)
    if len(usage["records"]) > 300:
        usage["records"] = usage["records"][-300:]
    meta["ocr_usage"] = usage
    if provider:
        owner = meta.get("owner") if isinstance(meta.get("owner"), dict) else {}
        try:
            api_usage.record_api_call(
                provider,
                action,
                ok,
                page=page,
                job_id=meta.get("job_id"),
                owner_phone=owner.get("phone"),
                request_id=request_id,
                error=error,
                cfg=cfg,
            )
        except Exception:
            # 用量账本仅用于对账，写入失败不能影响主流程或掩盖真实错误。
            pass


def _upsert_cleaning_entry(cleaning: dict[str, Any], entry: dict[str, Any]) -> None:
    entries = cleaning.setdefault("pages", [])
    if not isinstance(entries, list):
        entries = []
        cleaning["pages"] = entries
    for index, current in enumerate(entries):
        if isinstance(current, dict) and int(current.get("page", 0)) == int(entry.get("page", 0)):
            entries[index] = entry
            return
    entries.append(entry)


def create_job(
    upload_files: list[tuple[Any, str]],
    owner: dict[str, str],
    cfg: Settings = settings,
    reserve_callback: Callable[[int], None] | None = None,
) -> dict[str, Any]:
    if not upload_files:
        raise ValueError("请上传文件")
    if len(upload_files) > cfg.max_pages:
        raise ValueError(f"上传文件数超过上限 {cfg.max_pages} 个")

    job_id = uuid.uuid4().hex[:16]
    job_dir = job_dir_for(owner["phone"], job_id, cfg)
    pages_dir = job_dir / "pages"
    job_dir.mkdir(parents=True, exist_ok=False)
    pages_dir.mkdir(parents=True, exist_ok=True)

    source_paths: list[Path] = []
    total_bytes = 0
    try:
        for index, (upload_file, filename) in enumerate(upload_files, start=1):
            suffix = Path(filename or f"upload-{index}").suffix.lower()
            if len(upload_files) > 1 and suffix == ".pdf":
                raise ValueError("一次上传多个文件时只支持图片；PDF 请单独上传")
            upload_path = job_dir / f"source-{index:03d}{suffix or '.bin'}"
            file_bytes = 0
            with upload_path.open("wb") as out:
                while True:
                    chunk = upload_file.read(1024 * 1024)
                    if not chunk:
                        break
                    file_bytes += len(chunk)
                    total_bytes += len(chunk)
                    if file_bytes > MAX_UPLOAD_FILE_BYTES:
                        raise ValueError("单个上传文件不能超过 25MB")
                    if total_bytes > MAX_UPLOAD_TOTAL_BYTES:
                        raise ValueError("一次上传的文件总大小不能超过 100MB")
                    out.write(chunk)
            source_paths.append(upload_path)

        pages = render_uploaded_pages(source_paths, pages_dir, cfg)
        now = int(time.time())
        metadata = {
            "job_id": job_id,
            "filename": upload_files[0][1] if len(upload_files) == 1 else f"{len(upload_files)} files",
            "owner": {
                "username": owner["username"],
                "phone": owner["phone"],
            },
            "created_at": now,
            "updated_at": now,
            "pages": [asdict(page) for page in pages],
            "questions": [],
            "questions_detected": False,
            "cleaning": {"provider": runtime_settings.get_clean_provider(cfg), "pages": []},
            "ocr_usage": empty_ocr_usage(),
        }
        write_json(job_dir / "meta.json", metadata)
        if reserve_callback is not None:
            reserve_callback(len(pages))
        clean_job_pages(job_dir, metadata, pages, cfg)
    except Exception:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise
    return metadata


def list_user_jobs(owner_phone: str, cfg: Settings = settings) -> list[dict[str, Any]]:
    root = user_jobs_dir(owner_phone, cfg)
    if not root.exists():
        return []

    jobs: list[dict[str, Any]] = []
    for meta_path in root.glob("*/meta.json"):
        try:
            metadata = read_json(meta_path)
        except Exception:
            continue
        jobs.append(job_summary(metadata, meta_path.parent))
    return sorted(jobs, key=lambda item: item.get("created_at", 0), reverse=True)


def read_job_metadata(job_id: str, owner_phone: str, cfg: Settings = settings) -> dict[str, Any]:
    return read_json(job_dir_for(owner_phone, job_id, cfg) / "meta.json")


def job_dir_for(owner_phone: str, job_id: str, cfg: Settings = settings) -> Path:
    if not re.fullmatch(r"[0-9a-f]{16}", job_id):
        raise FileNotFoundError("job not found")
    return user_jobs_dir(owner_phone, cfg) / job_id


def user_jobs_dir(owner_phone: str, cfg: Settings = settings) -> Path:
    phone = normalize_owner_phone(owner_phone)
    root = cfg.data_dir / "jobs" / "by-user" / phone
    root.mkdir(parents=True, exist_ok=True)
    return root


def normalize_owner_phone(owner_phone: str) -> str:
    phone = "".join(character for character in str(owner_phone) if character.isdigit())
    if not phone:
        raise ValueError("用户手机号不能为空")
    return phone


def job_summary(metadata: dict[str, Any], job_dir: Path) -> dict[str, Any]:
    pages = metadata.get("pages") or []
    questions = metadata.get("questions") or []
    output_path = job_dir / "output.pdf"
    usage = ocr_usage_summary(metadata)
    return {
        "job_id": metadata.get("job_id"),
        "filename": metadata.get("filename") or "未命名",
        "created_at": int(metadata.get("created_at") or job_dir.stat().st_mtime),
        "updated_at": int(metadata.get("updated_at") or job_dir.stat().st_mtime),
        "pages_count": len(pages),
        "questions_count": len(questions),
        "questions_detected": bool(metadata.get("questions_detected")),
        "has_output": output_path.exists(),
        "ocr_calls": usage["total_calls"],
        "ocr_erase_calls": usage["erase_calls"],
        "ocr_detect_calls": usage["detect_calls"],
        "ocr_failed_calls": usage["failed_calls"],
    }


def render_uploaded_pages(source_paths: list[Path], pages_dir: Path, cfg: Settings) -> list[PageInfo]:
    pages: list[PageInfo] = []
    next_page = 1
    for source_path in source_paths:
        rendered = render_pages(source_path, pages_dir, cfg, start_page=next_page)
        pages.extend(rendered)
        next_page += len(rendered)
        if len(pages) > cfg.max_pages:
            raise ValueError(f"页数超过上限 {cfg.max_pages} 页")
    return pages


def render_pages(upload_path: Path, pages_dir: Path, cfg: Settings, start_page: int = 1) -> list[PageInfo]:
    suffix = upload_path.suffix.lower()
    pages: list[PageInfo] = []

    if suffix == ".pdf":
        with fitz.open(upload_path) as document:
            if start_page + len(document) - 1 > cfg.max_pages:
                raise ValueError(f"PDF 页数超过上限 {cfg.max_pages} 页")
            scale = cfg.render_dpi / 72
            matrix = fitz.Matrix(scale, scale)
            for offset, page in enumerate(document):
                page_no = start_page + offset
                pixmap = page.get_pixmap(matrix=matrix, alpha=False)
                image_path = pages_dir / f"page-{page_no:03d}.png"
                pixmap.save(image_path)
                pages.append(
                    PageInfo(
                        page=page_no,
                        image_url=f"/api/jobs/{{job_id}}/pages/{page_no}",
                        cleaned_image_url=f"/api/jobs/{{job_id}}/cleaned-pages/{page_no}",
                        width=pixmap.width,
                        height=pixmap.height,
                    )
                )
        return pages

    if suffix not in SUPPORTED_IMAGES:
        raise ValueError("只支持 PDF、PNG、JPG、JPEG、BMP、WEBP")

    with Image.open(upload_path) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.thumbnail((2600, 3600), Image.Resampling.LANCZOS)
        if cfg.auto_crop_images:
            image = normalize_uploaded_page_photo(image)
        image_path = pages_dir / f"page-{start_page:03d}.png"
        image.save(image_path)
        width, height = image.size
        pages.append(
            PageInfo(
                page=start_page,
                image_url=f"/api/jobs/{{job_id}}/pages/{start_page}",
                cleaned_image_url=f"/api/jobs/{{job_id}}/cleaned-pages/{start_page}",
                width=width,
                height=height,
            )
        )
    return pages


def detect_questions(job_dir: Path, pages: list[PageInfo], cfg: Settings) -> list[Question]:
    questions: list[Question] = []
    splitter = _create_question_splitter(cfg)
    # Do not replace images referenced by an existing result until every page
    # succeeds. Failed attempts retain their diagnostics inside the job.
    attempt_dir = job_dir / "question_attempts" / uuid.uuid4().hex

    for page in pages:
        cleaned_path = job_dir / "cleaned_pages" / f"page-{page.page:03d}.png"
        if not cleaned_path.exists():
            raise RuntimeError(f"第 {page.page} 页清痕图不存在，无法识别题目")
        question_path = attempt_dir / f"page-{page.page:03d}.png"
        detected = splitter.detect(image_path=cleaned_path, page=page.page, output_path=question_path)
        page.question_image_url = f"/api/jobs/{{job_id}}/question-pages/{page.page}"
        page.question_width = detected.width
        page.question_height = detected.height
        questions.extend(detected.questions)

    question_dir = job_dir / "question_pages"
    question_dir.mkdir(parents=True, exist_ok=True)
    for path in attempt_dir.iterdir():
        path.replace(question_dir / path.name)
    attempt_dir.rmdir()
    return questions


def _question_sort_key(item: dict[str, Any]) -> tuple[int, int, int, int]:
    bbox = item.get("bbox") or [0, 0, 0, 0]
    return (
        int(item.get("page", 0)),
        int(bbox[1]),
        int(bbox[0]),
        int(item.get("index", 0)),
    )


def _replace_page_questions(meta: dict[str, Any], page: int, detected_questions: list[Any]) -> None:
    kept = [question for question in meta.get("questions", []) if int(question.get("page", 0)) != int(page)]
    for question in detected_questions:
        item = asdict(question) if isinstance(question, Question) else dict(question)
        item["page"] = int(item.get("page", page))
        item["bbox"] = [int(value) for value in item.get("bbox", [])]
        kept.append(item)
    kept.sort(key=_question_sort_key)
    meta["questions"] = kept


def _recompute_questions_detected(meta: dict[str, Any]) -> bool:
    pages = meta.get("pages") or []
    detected = bool(pages) and all(bool(page.get("question_image_url")) for page in pages)
    meta["questions_detected"] = detected
    return detected


def _detect_one_page(
    job_dir: Path,
    meta: dict[str, Any],
    page: PageInfo,
    splitter: Any,
    cfg: Settings | None = None,
) -> bool:
    cleaned_path = job_dir / "cleaned_pages" / f"page-{page.page:03d}.png"
    if not cleaned_path.exists():
        page.cleaned_available = False
        page.question_error = f"第 {page.page} 页清痕图不存在，无法识别题目"
        return False

    attempt_dir = job_dir / "question_attempts" / uuid.uuid4().hex
    attempt_path = attempt_dir / f"page-{page.page:03d}.png"
    provider = getattr(splitter, "provider", None) or runtime_settings.get_question_provider(cfg or settings)
    try:
        attempt_dir.mkdir(parents=True, exist_ok=True)
        detected = splitter.detect(image_path=cleaned_path, page=page.page, output_path=attempt_path)
        if not attempt_path.exists():
            raise RuntimeError(f"第 {page.page} 页题目识别未返回校正图，请重试")
        question_dir = job_dir / "question_pages"
        question_dir.mkdir(parents=True, exist_ok=True)
        for old in question_dir.glob(f"page-{page.page:03d}.*"):
            old.unlink(missing_ok=True)
        for path in attempt_dir.iterdir():
            path.replace(question_dir / path.name)
        shutil.rmtree(attempt_dir, ignore_errors=True)

        page.question_image_url = f"/api/jobs/{{job_id}}/question-pages/{page.page}"
        page.question_width = int(detected.width)
        page.question_height = int(detected.height)
        page.question_error = None
        _replace_page_questions(meta, page.page, list(detected.questions))
        _invalidate_exports(job_dir, meta)
        _record_ocr_call(
            meta,
            "detect",
            page.page,
            True,
            request_id=getattr(detected, "request_id", None),
            provider=provider,
            cfg=cfg,
        )
        return True
    except Exception as exc:
        shutil.rmtree(attempt_dir, ignore_errors=True)
        message = str(exc).strip()[:500] or f"第 {page.page} 页题目识别失败"
        # 失败页不留旧检测结果与旧裁切图，避免导出/界面把过期结果当成本次成功。
        page.question_image_url = None
        page.question_width = None
        page.question_height = None
        meta["questions"] = [
            question for question in meta.get("questions", []) if int(question.get("page", 0)) != int(page.page)
        ]
        question_dir = job_dir / "question_pages"
        if question_dir.exists():
            for old in question_dir.glob(f"page-{page.page:03d}.*"):
                old.unlink(missing_ok=True)
        _invalidate_exports(job_dir, meta)
        page.question_error = message
        _record_ocr_call(meta, "detect", page.page, False, error=message, provider=provider, cfg=cfg)
        return False


def _failed_page_summary(page: PageInfo) -> str:
    return f"第 {page.page} 页：{page.question_error or '识别失败'}"


@_lock_job
def detect_job_questions_report(
    job_id: str, owner_phone: str, cfg: Settings = settings, force: bool = False
) -> tuple[dict[str, Any], list[int], list[int]]:
    """Detect questions and report which pages succeeded/failed so callers can bill accurately."""
    job_dir = job_dir_for(owner_phone, job_id, cfg)
    meta_path = job_dir / "meta.json"
    metadata = read_json(meta_path)
    pages = [PageInfo(**page) for page in metadata["pages"]]
    if force:
        targets = [
            page
            for page in pages
            if page.cleaned_available is not False
            and (job_dir / "cleaned_pages" / f"page-{page.page:03d}.png").exists()
        ]
    else:
        targets = [page for page in pages if not page.question_image_url]
    if not targets:
        metadata["pages"] = [asdict(page) for page in pages]
        _recompute_questions_detected(metadata)
        metadata["updated_at"] = int(time.time())
        write_json(meta_path, metadata)
        return metadata, [], []

    target_pages = {page.page for page in targets}
    splitter = _create_question_splitter(cfg)
    succeeded: list[int] = []
    failed: list[int] = []
    for page in pages:
        if page.page not in target_pages:
            continue
        page.question_error = None
        metadata["pages"] = [asdict(item) for item in pages]
        ok = _detect_one_page(job_dir, metadata, page, splitter, cfg=cfg)
        if ok:
            succeeded.append(page.page)
        else:
            failed.append(page.page)
        metadata["pages"] = [asdict(item) for item in pages]
        metadata["updated_at"] = int(time.time())
        write_json(meta_path, metadata)

    _recompute_questions_detected(metadata)
    metadata["updated_at"] = int(time.time())
    write_json(meta_path, metadata)
    failed_pages = [page for page in pages if page.question_error]
    cached = [page for page in pages if page.question_image_url]
    if failed_pages and not cached:
        raise RuntimeError("题目识别失败：" + "；".join(_failed_page_summary(page) for page in failed_pages))
    return metadata, succeeded, failed


def detect_job_questions(
    job_id: str, owner_phone: str, cfg: Settings = settings, force: bool = False
) -> dict[str, Any]:
    metadata, _, _ = detect_job_questions_report(job_id, owner_phone, cfg, force)
    return metadata


@_lock_job
def retry_question_page(job_id: str, owner_phone: str, page: int, cfg: Settings = settings) -> dict[str, Any]:
    job_dir = job_dir_for(owner_phone, job_id, cfg)
    meta_path = job_dir / "meta.json"
    metadata = read_json(meta_path)
    pages = [PageInfo(**item) for item in metadata["pages"]]
    page_info = next((item for item in pages if item.page == int(page)), None)
    if page_info is None:
        raise ValueError(f"第 {page} 页不存在")
    splitter = _create_question_splitter(cfg)
    page_info.question_error = None
    ok = _detect_one_page(job_dir, metadata, page_info, splitter, cfg=cfg)
    metadata["pages"] = [asdict(item) for item in pages]
    _recompute_questions_detected(metadata)
    metadata["updated_at"] = int(time.time())
    write_json(meta_path, metadata)
    if not ok:
        raise RuntimeError(page_info.question_error or f"第 {page} 页识别失败")
    return metadata


def _select_export_items(
    meta: dict[str, Any],
    question_ids: list[str],
    regions: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    if regions:
        return normalize_export_regions(regions)
    question_map = {item["id"]: item for item in meta["questions"]}
    missing = [qid for qid in question_ids if qid not in question_map]
    if missing:
        raise ValueError("部分题目不存在或已被删除，请重新选择")
    return [question_map[qid] for qid in question_ids]


def _selected_crops(
    job_dir: Path,
    meta: dict[str, Any],
    selected: list[dict[str, Any]],
    cfg: Settings,
) -> list[tuple[int, Image.Image]]:
    crops: list[tuple[int, Image.Image]] = []
    pages_by_number = {int(page["page"]): page for page in meta["pages"]}
    for question in selected:
        page = int(question["page"])
        page_info = pages_by_number.get(page)
        if page_info is None:
            raise ValueError(f"第 {page} 页不存在")
        image_dir = "question_pages" if page_info.get("question_image_url") else "cleaned_pages"
        page_path = job_dir / image_dir / f"page-{page:03d}.png"
        if not page_path.exists():
            raise RuntimeError(f"第 {page} 页选题图片不存在，请重新识别后导出")
        with Image.open(page_path) as page_image:
            page_image = page_image.convert("RGB")
            bbox = expand_bbox(question["bbox"], page_image.width, page_image.height, padding=14)
            crop = page_image.crop(tuple(bbox))
            crops.append((page, normalize_print_background(crop, enhance=cfg.enhance_print_background)))
    return crops


def stack_long_image(images: list[Image.Image], gap: int = 24) -> Image.Image:
    width = max(image.width for image in images)
    height = sum(image.height for image in images) + gap * (len(images) - 1)
    canvas = Image.new("RGB", (width, height), "white")
    y = 0
    for image in images:
        canvas.paste(image, ((width - image.width) // 2, y))
        y += image.height + gap
    return canvas


@_lock_job
def export_pdf(
    job_id: str,
    owner_phone: str,
    question_ids: list[str],
    regions: list[dict[str, Any]] | None = None,
    cfg: Settings = settings,
) -> Path:
    job_dir = job_dir_for(owner_phone, job_id, cfg)
    meta = read_json(job_dir / "meta.json")
    selected = _select_export_items(meta, question_ids, regions)
    if not selected:
        return export_cleaned_pages(job_dir, meta, cfg)

    crops = [crop for _, crop in _selected_crops(job_dir, meta, selected, cfg)]

    output_path = job_dir / "output.pdf"
    build_a4_pdf(crops, output_path)
    meta["updated_at"] = int(time.time())
    meta["last_export"] = {
        "created_at": meta["updated_at"],
        "regions": selected,
        "question_ids": question_ids,
    }
    write_json(job_dir / "meta.json", meta)
    return output_path


@_lock_job
def export_images(
    job_id: str,
    owner_phone: str,
    question_ids: list[str],
    regions: list[dict[str, Any]] | None = None,
    cfg: Settings = settings,
) -> list[dict[str, Any]]:
    """Save one long PNG per page for the current selection (or one PNG per cleaned page for a full export)."""
    job_dir = job_dir_for(owner_phone, job_id, cfg)
    meta = read_json(job_dir / "meta.json")
    selected = _select_export_items(meta, question_ids, regions)
    crops = _selected_crops(job_dir, meta, selected, cfg) if selected else []

    images_dir = job_dir / "images"
    if images_dir.exists():
        for old in images_dir.glob("page-*.png"):
            old.unlink()
    images_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []
    if crops:
        by_page: dict[int, list[Image.Image]] = {}
        for page, crop in crops:
            by_page.setdefault(page, []).append(crop)
        for page in sorted(by_page):
            image = stack_long_image(by_page[page])
            path = images_dir / f"page-{page:03d}.png"
            image.save(path, format="PNG")
            results.append({"page": page, "width": image.width, "height": image.height, "path": str(path)})
        return results

    for page in meta["pages"]:
        page_no = int(page["page"])
        cleaned_page_path = job_dir / "cleaned_pages" / f"page-{page_no:03d}.png"
        if not cleaned_page_path.exists():
            raise RuntimeError(f"第 {page_no} 页清痕图不存在，无法导出")
        with Image.open(cleaned_page_path) as page_image:
            image = normalize_print_background(page_image, enhance=cfg.enhance_print_background)
            path = images_dir / f"page-{page_no:03d}.png"
            image.save(path, format="PNG")
            results.append({"page": page_no, "width": image.width, "height": image.height, "path": str(path)})
    return results


def _decode_mask(mask_data: str) -> Image.Image:
    if not mask_data or not isinstance(mask_data, str):
        raise ValueError("缺少擦除蒙版")
    value = mask_data.strip()
    if value.startswith("data:") and "," in value:
        value = value.split(",", 1)[1]
    value = re.sub(r"\s+", "", value)
    if not value:
        raise ValueError("缺少擦除蒙版")
    if len(value) > MAX_MASK_BASE64_CHARS:
        raise ValueError("擦除蒙版过大，请缩小涂抹范围后重试")
    try:
        raw = base64.b64decode(value, validate=True)
    except Exception as exc:
        raise ValueError("擦除蒙版数据不合法") from exc
    if len(raw) > MAX_MASK_BYTES:
        raise ValueError("擦除蒙版过大，请缩小涂抹范围后重试")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            width, height = image.size
            if (
                width <= 0
                or height <= 0
                or width > MAX_MASK_SIDE
                or height > MAX_MASK_SIDE
                or width * height > MAX_MASK_PIXELS
            ):
                raise ValueError("擦除蒙版尺寸超出限制")
            return image.convert("L")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("擦除蒙版数据不合法") from exc


def _invalidate_exports(job_dir: Path, meta: dict[str, Any]) -> None:
    meta.pop("last_export", None)
    images_dir = job_dir / "images"
    if images_dir.exists():
        shutil.rmtree(images_dir, ignore_errors=True)
    output_pdf = job_dir / "output.pdf"
    if output_pdf.exists():
        output_pdf.unlink()


def _invalidate_page_detection(job_dir: Path, meta: dict[str, Any], page: int) -> None:
    """Drop detection cached for one page while keeping other pages' results."""
    page_no = int(page)
    meta["questions"] = [
        question for question in meta.get("questions", []) if int(question.get("page", 0)) != page_no
    ]
    for page_info in meta.get("pages", []):
        if int(page_info.get("page", 0)) == page_no:
            page_info["question_image_url"] = None
            page_info["question_width"] = None
            page_info["question_height"] = None
            page_info["question_error"] = None
    question_dir = job_dir / "question_pages"
    if question_dir.exists():
        for old in question_dir.glob(f"page-{page_no:03d}.*"):
            old.unlink(missing_ok=True)
        try:
            if not any(question_dir.iterdir()):
                question_dir.rmdir()
        except OSError:
            pass
    attempts_dir = job_dir / "question_attempts"
    if attempts_dir.exists():
        shutil.rmtree(attempts_dir, ignore_errors=True)
    _invalidate_exports(job_dir, meta)
    _recompute_questions_detected(meta)


def _job_page(job_dir: Path, meta: dict[str, Any], page: int) -> tuple[Path, dict[str, Any]]:
    page_info = next((item for item in meta.get("pages", []) if int(item.get("page", 0)) == int(page)), None)
    if page_info is None:
        raise ValueError(f"第 {page} 页不存在")
    cleaned_path = job_dir / "cleaned_pages" / f"page-{int(page):03d}.png"
    if not cleaned_path.exists():
        raise RuntimeError(f"第 {page} 页清痕图不存在")
    return cleaned_path, page_info


def erase_painted_area(pixels: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Erase everything the user painted plus ink fringes/tails, leaving clean paper."""
    height, width = mask.shape[:2]
    scale = min(width, height)
    grow = max(5, int(round(scale * 0.012)))
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (grow * 2 + 1, grow * 2 + 1))
    # Grow the painted region to swallow anti-aliased edges of ink strokes.
    region = cv2.dilate(mask, kernel)

    # Absorb dark ink connected to the painted region (short tails the brush missed).
    gray = cv2.cvtColor(pixels, cv2.COLOR_RGB2GRAY)
    paper_level = max(150, int(np.percentile(gray, 75)))
    ink_threshold = max(90, paper_level - 40)
    ink = np.where(gray < ink_threshold, 255, 0).astype(np.uint8)
    step = max(3, grow)
    band = cv2.getStructuringElement(cv2.MORPH_RECT, (step | 1, step | 1))
    for _ in range(2):
        nearby = cv2.dilate(region, band)
        added = cv2.bitwise_and(ink, nearby)
        added[region > 0] = 0
        if not added.any():
            break
        region = cv2.bitwise_or(region, added)

    erased = cv2.inpaint(pixels, region, max(4, grow), cv2.INPAINT_TELEA)

    # Inpainting can smear ink from nearby strokes; force any dark residue inside the region to paper tone.
    ring = cv2.dilate(region, band)
    ring[region > 0] = 0
    ring_pixels = pixels[ring > 0]
    if len(ring_pixels):
        luminance = ring_pixels.mean(axis=1)
        bright = ring_pixels[luminance >= np.percentile(luminance, 60)]
        paper_color = np.median(bright, axis=0).astype(np.uint8)
        erased_luminance = erased.mean(axis=2)
        smudge = ((region > 0) & (erased_luminance < float(paper_color.mean()) - 14)).astype(np.uint8) * 255
        if smudge.any():
            smudge = cv2.dilate(smudge, np.ones((3, 3), np.uint8), iterations=1)
            smudge[region == 0] = 0
            erased[smudge > 0] = paper_color
    return erased


@_lock_job
def manual_erase_page(
    job_id: str,
    owner_phone: str,
    page: int,
    mask_data: str,
    cfg: Settings = settings,
) -> dict[str, Any]:
    """Erase user-painted strokes from the cleaned page image using inpainting."""
    job_dir = job_dir_for(owner_phone, job_id, cfg)
    meta_path = job_dir / "meta.json"
    meta = read_json(meta_path)
    cleaned_path, page_info = _job_page(job_dir, meta, page)
    mask_image = _decode_mask(mask_data)

    with Image.open(cleaned_path) as source:
        page_image = source.convert("RGB")
    width, height = page_image.size
    mask = np.array(mask_image.resize((width, height), Image.Resampling.NEAREST))
    mask = np.where(mask > 32, 255, 0).astype("uint8")
    if not mask.any():
        raise ValueError("没有需要擦除的内容，请先在图上涂抹")

    backup = job_dir / "auto_cleaned_pages" / f"page-{int(page):03d}.png"
    backup.parent.mkdir(parents=True, exist_ok=True)
    if not backup.exists():
        shutil.copy2(cleaned_path, backup)

    pixels = np.array(page_image)
    erased = erase_painted_area(pixels, mask)
    Image.fromarray(erased).save(cleaned_path, format="PNG")

    page_info["width"], page_info["height"] = width, height
    page_info["manual_erased"] = True
    _invalidate_page_detection(job_dir, meta, int(page))
    meta["updated_at"] = int(time.time())
    write_json(meta_path, meta)
    return meta


@_lock_job
def restore_auto_clean(job_id: str, owner_phone: str, page: int, cfg: Settings = settings) -> dict[str, Any]:
    """Restore the Tencent-cleaned page saved before the first manual erase."""
    job_dir = job_dir_for(owner_phone, job_id, cfg)
    meta_path = job_dir / "meta.json"
    meta = read_json(meta_path)
    cleaned_path, page_info = _job_page(job_dir, meta, page)
    backup = job_dir / "auto_cleaned_pages" / f"page-{int(page):03d}.png"
    if not backup.exists():
        raise ValueError("该页没有手动擦除记录")
    shutil.copy2(backup, cleaned_path)
    backup.unlink()
    with Image.open(cleaned_path) as image:
        page_info["width"], page_info["height"] = image.size
    page_info["manual_erased"] = False
    _invalidate_page_detection(job_dir, meta, int(page))
    meta["updated_at"] = int(time.time())
    write_json(meta_path, meta)
    return meta


def _question_geometry(page_info: dict[str, Any]) -> tuple[int, int]:
    if page_info.get("question_image_url") and page_info.get("question_width") and page_info.get("question_height"):
        return int(page_info["question_width"]), int(page_info["question_height"])
    return int(page_info.get("width", 0)), int(page_info.get("height", 0))


def _sort_meta_questions(meta: dict[str, Any]) -> None:
    meta["questions"] = sorted(meta.get("questions", []), key=_question_sort_key)


def _save_question_edit(job_dir: Path, meta: dict[str, Any]) -> None:
    _sort_meta_questions(meta)
    _invalidate_exports(job_dir, meta)
    meta["updated_at"] = int(time.time())
    write_json(job_dir / "meta.json", meta)


@_lock_job
def add_manual_question(
    job_id: str,
    owner_phone: str,
    page: int,
    bbox: list[int],
    label: str | None = None,
    cfg: Settings = settings,
) -> dict[str, Any]:
    job_dir = job_dir_for(owner_phone, job_id, cfg)
    meta = read_json(job_dir / "meta.json")
    page_entry = next((item for item in meta.get("pages", []) if int(item.get("page", 0)) == int(page)), None)
    if page_entry is None:
        raise ValueError(f"第 {page} 页不存在")
    if page_entry.get("cleaned_available") is False:
        raise ValueError(f"第 {page} 页清痕图尚未就绪，无法添加题目框")
    image_dir = "question_pages" if page_entry.get("question_image_url") else "cleaned_pages"
    image_path = job_dir / image_dir / f"page-{int(page):03d}.png"
    if not image_path.exists():
        raise RuntimeError(f"第 {page} 页图片不存在，无法添加题目框")
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        raise ValueError("题目范围 bbox 不合法")
    try:
        x1, x2 = sorted((int(bbox[0]), int(bbox[2])))
        y1, y2 = sorted((int(bbox[1]), int(bbox[3])))
    except (TypeError, ValueError) as exc:
        raise ValueError("题目范围 bbox 不合法") from exc
    width, height = _question_geometry(page_entry)
    x1, y1, x2, y2 = _clamp_bbox([x1, y1, x2, y2], width, height)
    if x2 - x1 < 16 or y2 - y1 < 16:
        raise ValueError("题目框范围太小，请拖大一些再保存")

    existing = meta.setdefault("questions", [])
    used_ids = {str(item.get("id")) for item in existing}
    suffix = 1
    while f"p{int(page)}-m{suffix}" in used_ids:
        suffix += 1
    next_index = max([int(item.get("index", 0)) for item in existing if int(item.get("page", 0)) == int(page)] or [0]) + 1
    clean_label = (label or "").strip()[:24] or f"新增{next_index}"
    existing.append(
        {
            "id": f"p{int(page)}-m{suffix}",
            "page": int(page),
            "index": next_index,
            "label": clean_label,
            "bbox": [x1, y1, x2, y2],
            "text": "",
            "source": "manual",
        }
    )
    _save_question_edit(job_dir, meta)
    return meta


@_lock_job
def delete_questions(
    job_id: str,
    owner_phone: str,
    question_ids: list[str],
    cfg: Settings = settings,
) -> dict[str, Any]:
    job_dir = job_dir_for(owner_phone, job_id, cfg)
    meta = read_json(job_dir / "meta.json")
    ids = list(dict.fromkeys(str(item) for item in question_ids if str(item)))
    if not ids:
        raise ValueError("请先选择要删除的题目框")
    existing = meta.get("questions", [])
    found = [item for item in existing if str(item.get("id")) in ids]
    if len(found) != len(ids):
        raise ValueError("部分题目框不存在，请刷新后重试")
    remove = set(ids)
    meta["questions"] = [item for item in existing if str(item.get("id")) not in remove]
    _save_question_edit(job_dir, meta)
    return meta


@_lock_job
def merge_questions(
    job_id: str,
    owner_phone: str,
    question_ids: list[str],
    cfg: Settings = settings,
) -> dict[str, Any]:
    job_dir = job_dir_for(owner_phone, job_id, cfg)
    meta = read_json(job_dir / "meta.json")
    ids = list(dict.fromkeys(str(item) for item in question_ids if str(item)))
    if len(ids) < 2:
        raise ValueError("至少选择两个题目框才能合并")
    existing = meta.get("questions", [])
    found = [item for item in existing if str(item.get("id")) in ids]
    if len(found) != len(ids):
        raise ValueError("部分题目框不存在，请刷新后重试")
    pages = {int(item.get("page", 0)) for item in found}
    if len(pages) != 1:
        raise ValueError("只能合并同一页的题目框")
    ordered = sorted(
        found,
        key=lambda item: (
            int((item.get("bbox") or [0, 0, 0, 0])[1]),
            int((item.get("bbox") or [0, 0, 0, 0])[0]),
            int(item.get("index", 0)),
        ),
    )
    page_entry = next((item for item in meta.get("pages", []) if int(item.get("page", 0)) == int(ordered[0]["page"])), None)
    if page_entry is None:
        raise ValueError("题目所在页不存在")
    width, height = _question_geometry(page_entry)
    merged_bbox = [
        min(int(item["bbox"][0]) for item in ordered),
        min(int(item["bbox"][1]) for item in ordered),
        max(int(item["bbox"][2]) for item in ordered),
        max(int(item["bbox"][3]) for item in ordered),
    ]
    merged_bbox = _clamp_bbox(merged_bbox, width, height)
    labels = [str(item.get("label") or "").strip() for item in ordered]
    if len(set(labels)) == 1 and labels[0]:
        merged_label = labels[0][:24]
    else:
        merged_label = f"{labels[0]}-{labels[-1]}"[:24]
    texts: list[str] = []
    for item in ordered:
        text = str(item.get("text") or "").strip()
        if text and text not in texts:
            texts.append(text)
    keep = ordered[0]
    merged_ids = {str(item.get("id")) for item in ordered}
    keep.update(
        {
            "index": min(int(item.get("index", 0)) for item in ordered),
            "label": merged_label or f"合并{keep.get('index', 1)}",
            "bbox": merged_bbox,
            "text": "\n".join(texts)[:160],
            "source": "merged",
        }
    )
    meta["questions"] = [
        keep if str(item.get("id")) == str(keep.get("id")) else item
        for item in existing
        if str(item.get("id")) not in (merged_ids - {str(keep.get("id"))})
    ]
    _save_question_edit(job_dir, meta)
    return meta


def export_cleaned_pages(job_dir: Path, meta: dict[str, Any], cfg: Settings = settings) -> Path:
    pages: list[Image.Image] = []
    for page in meta["pages"]:
        page_no = int(page["page"])
        cleaned_page_path = job_dir / "cleaned_pages" / f"page-{page_no:03d}.png"
        if not cleaned_page_path.exists():
            raise RuntimeError(f"第 {page_no} 页清痕图不存在，无法导出")
        with Image.open(cleaned_page_path) as page_image:
            pages.append(normalize_print_background(page_image, enhance=cfg.enhance_print_background))

    output_path = job_dir / "output.pdf"
    build_a4_pdf(pages, output_path)
    meta["updated_at"] = int(time.time())
    meta["last_export"] = {
        "created_at": meta["updated_at"],
        "regions": [],
        "question_ids": [],
    }
    write_json(job_dir / "meta.json", meta)
    return output_path


def normalize_export_regions(regions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for index, region in enumerate(regions, start=1):
        bbox = region.get("bbox")
        if not isinstance(bbox, list) or len(bbox) != 4:
            raise ValueError(f"第 {index} 个导出区域 bbox 不合法")
        normalized.append(
            {
                "id": region.get("id") or f"region-{index}",
                "page": int(region["page"]),
                "bbox": [int(value) for value in bbox],
                "label": region.get("label") or f"区域 {index}",
                "question_ids": [str(value) for value in region.get("question_ids", [])],
            }
        )
    return normalized


def clean_job_pages(
    job_dir: Path,
    metadata: dict[str, Any],
    pages: list[PageInfo],
    cfg: Settings,
    only_page: int | None = None,
) -> None:
    cleaned_dir = job_dir / "cleaned_pages"
    cleaned_dir.mkdir(parents=True, exist_ok=True)
    eraser = _create_handwriting_eraser(cfg)
    provider = runtime_settings.get_clean_provider(cfg)
    meta_path = job_dir / "meta.json"
    cleaning = metadata.setdefault("cleaning", {"provider": provider, "pages": []})
    cleaning["provider"] = provider

    targets = [page for page in pages if only_page is None or page.page == int(only_page)]
    for page in targets:
        page_no = page.page
        source_path = job_dir / "pages" / f"page-{page_no:03d}.png"
        target_path = cleaned_dir / f"page-{page_no:03d}.png"
        attempt_dir = job_dir / "clean_attempts"
        attempt_path = attempt_dir / f"page-{page_no:03d}-{uuid.uuid4().hex[:8]}.png"
        try:
            if not source_path.exists():
                raise RuntimeError(f"第 {page_no} 页原图不存在")
            result = eraser.erase(source_path, attempt_path)
            if not attempt_path.exists():
                raise RuntimeError(f"第 {page_no} 页清痕服务未返回图片")
            attempt_path.replace(target_path)
            with Image.open(target_path) as image:
                page.width, page.height = image.size
            page.cleaned_error = None
            page.cleaned_available = True
            page.manual_erased = False
            page.question_error = None
            _upsert_cleaning_entry(
                cleaning,
                {"page": page_no, "request_id": result.get("request_id"), "bytes": result.get("bytes")},
            )
            _record_ocr_call(metadata, "erase", page_no, True, request_id=result.get("request_id"), provider=provider, cfg=cfg)
        except Exception as exc:
            try:
                attempt_path.unlink(missing_ok=True)
            except OSError:
                pass
            message = str(exc).strip()[:500] or f"第 {page_no} 页清痕失败"
            page.cleaned_error = message
            page.cleaned_available = target_path.exists()
            _upsert_cleaning_entry(cleaning, {"page": page_no, "error": message})
            _record_ocr_call(metadata, "erase", page_no, False, error=message, provider=provider, cfg=cfg)
        finally:
            metadata["pages"] = [asdict(item) for item in pages]
            metadata["updated_at"] = int(time.time())
            write_json(meta_path, metadata)
            if attempt_dir.exists() and not any(attempt_dir.iterdir()):
                attempt_dir.rmdir()


@_lock_job
def retry_clean_page(job_id: str, owner_phone: str, page: int, cfg: Settings = settings) -> dict[str, Any]:
    job_dir = job_dir_for(owner_phone, job_id, cfg)
    meta_path = job_dir / "meta.json"
    metadata = read_json(meta_path)
    pages = [PageInfo(**item) for item in metadata["pages"]]
    page_info = next((item for item in pages if item.page == int(page)), None)
    if page_info is None:
        raise ValueError(f"第 {page} 页不存在")
    clean_job_pages(job_dir, metadata, pages, cfg, only_page=page_info.page)
    metadata = read_json(meta_path)
    page_entry = next((item for item in metadata.get("pages", []) if int(item.get("page", 0)) == int(page)), None)
    if page_entry is None:
        raise ValueError(f"第 {page} 页不存在")
    if page_entry.get("cleaned_error"):
        raise RuntimeError(page_entry["cleaned_error"])
    backup = job_dir / "auto_cleaned_pages" / f"page-{int(page):03d}.png"
    if backup.exists():
        backup.unlink()
    page_entry["manual_erased"] = False
    _invalidate_page_detection(job_dir, metadata, int(page))
    metadata["updated_at"] = int(time.time())
    write_json(meta_path, metadata)
    return metadata


def build_a4_pdf(images: list[Image.Image], output_path: Path) -> None:
    # Keep source pixels instead of resampling to a 150-DPI sheet and then
    # JPEG-encoding it. Placement stays in physical A4 coordinates.
    a4_width, a4_height = fitz.paper_size("a4")
    margin, gap = 70 * 72 / 150, 36 * 72 / 150
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with fitz.open() as document:
        page = document.new_page(width=a4_width, height=a4_height)
        cursor_y = margin
        for image in images:
            image = image.convert("RGB")
            scale = min((a4_width - 2 * margin) / image.width, (a4_height - 2 * margin) / image.height, 72 / 150)
            width, height = image.width * scale, image.height * scale
            if cursor_y + height > a4_height - margin and cursor_y > margin:
                page = document.new_page(width=a4_width, height=a4_height)
                cursor_y = margin
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            page.insert_image(fitz.Rect(margin, cursor_y, margin + width, cursor_y + height), stream=buffer.getvalue())
            cursor_y += height + gap
        document.save(output_path, deflate=True)


def normalize_print_background(image: Image.Image, *, enhance: bool = False) -> Image.Image:
    image = image.convert("RGB")
    if not enhance:
        return image
    gray = ImageOps.grayscale(image)
    gray = flatten_page_shadow(gray)
    histogram = gray.histogram()
    total = sum(histogram)
    if total <= 0:
        return image.copy()

    black_point = histogram_percentile(histogram, total, 0.03)
    paper_point = histogram_percentile(histogram, total, 0.72)
    if paper_point < 170:
        paper_point = histogram_percentile(histogram, total, 0.90)

    white_point = min(245, max(175, paper_point))
    black_point = max(0, min(125, black_point + 8))
    if white_point - black_point < 45:
        black_point = max(0, white_point - 90)

    span = max(1, white_point - black_point)
    lut: list[int] = []
    for pixel in range(256):
        if pixel <= black_point:
            lut.append(0)
        elif pixel >= white_point:
            lut.append(255)
        else:
            value = (pixel - black_point) / span
            lut.append(round(255 * (value ** 0.58)))

    normalized = gray.point(lut)
    normalized = normalized.point(lambda pixel: 255 if pixel >= 214 else pixel)
    return normalized.convert("RGB")


def normalize_uploaded_page_photo(image: Image.Image) -> Image.Image:
    if min(image.size) < 360:
        return image

    rectified = rectify_page_photo(image)
    if rectified is not None:
        return rectified

    angle = estimate_page_rotation_angle(image)
    if 0.35 <= abs(angle) <= 12:
        rotated = image.rotate(angle, Image.Resampling.BICUBIC, expand=True, fillcolor="white")
        detection_image = image.rotate(angle, Image.Resampling.BICUBIC, expand=True, fillcolor=(0, 0, 0))
    else:
        rotated = image
        detection_image = image

    bbox = detect_page_crop_bbox(detection_image)
    if not bbox or not is_reasonable_page_crop(bbox, detection_image.width, detection_image.height):
        return rotated
    return rotated.crop(tuple(bbox))


def estimate_page_rotation_angle(image: Image.Image) -> float:
    detection = page_detection_thumbnail(image)
    mask, width, height = paper_mask_for_detection(detection)
    points = page_top_edge_points(mask, width, height)
    if len(points) < 24:
        return 0.0

    x_values = [point[0] for point in points]
    if max(x_values) - min(x_values) < width * 0.35:
        return 0.0

    slope, intercept, residual = robust_line_fit(points)
    if abs(slope) < 0.006 or residual > min(width, height) * 0.045:
        return 0.0

    angle = math.degrees(math.atan(slope))
    if abs(angle) > 12:
        return 0.0
    return angle


def detect_page_crop_bbox(image: Image.Image) -> list[int] | None:
    detection = page_detection_thumbnail(image)
    mask, width, height = paper_mask_for_detection(detection)

    min_row_hits = max(12, int(width * 0.12))
    row_counts = [sum(mask[y * width : (y + 1) * width]) for y in range(height)]
    row_run = largest_index_run([index for index, hits in enumerate(row_counts) if hits >= min_row_hits], row_counts)
    if not row_run:
        return None
    y1, y2 = row_run[0], row_run[-1] + 1

    min_col_hits = max(12, int((y2 - y1) * 0.12))
    col_counts: list[int] = []
    for x in range(width):
        hits = 0
        for y in range(y1, y2):
            hits += mask[y * width + x]
        col_counts.append(hits)
    col_run = largest_index_run([index for index, hits in enumerate(col_counts) if hits >= min_col_hits], col_counts)
    if not col_run:
        return None
    x1, x2 = col_run[0], col_run[-1] + 1

    scale_x = image.width / detection.width
    scale_y = image.height / detection.height
    padding = max(2, int(min(image.size) * 0.006))
    return [
        max(0, int(x1 * scale_x) - padding),
        max(0, int(y1 * scale_y) - padding),
        min(image.width, int(x2 * scale_x) + padding),
        min(image.height, int(y2 * scale_y) + padding),
    ]


def page_detection_thumbnail(image: Image.Image, max_edge: int = 900) -> Image.Image:
    detection = image.convert("RGB")
    detection.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
    return detection


def paper_mask_for_detection(image: Image.Image) -> tuple[bytearray, int, int]:
    image = image.convert("RGB")
    gray = ImageOps.grayscale(image)
    saturation = image.convert("HSV").split()[1]
    threshold = otsu_threshold(gray.histogram())
    base_threshold = max(105, min(185, threshold + 8))
    high_threshold = max(172, base_threshold + 28)

    gray_data = gray.tobytes()
    saturation_data = saturation.tobytes()
    mask = bytearray(len(gray_data))
    for index, gray_value in enumerate(gray_data):
        saturation_value = saturation_data[index]
        if gray_value >= high_threshold or (gray_value >= base_threshold and saturation_value <= 95):
            mask[index] = 1
    return mask, image.width, image.height


def page_top_edge_points(mask: bytearray, width: int, height: int) -> list[tuple[int, int]]:
    points: list[tuple[int, int]] = []
    step = max(1, width // 260)
    run_height = max(4, height // 160)
    half_width = max(1, width // 320)

    for x in range(0, width, step):
        found_y: int | None = None
        for y in range(0, max(1, height - run_height)):
            hits = 0
            total = 0
            for yy in range(y, y + run_height):
                row = yy * width
                for xx in range(max(0, x - half_width), min(width, x + half_width + 1)):
                    total += 1
                    hits += mask[row + xx]
            if hits >= max(3, int(total * 0.55)):
                found_y = y
                break
        if found_y is not None:
            points.append((x, found_y))

    if len(points) < 24:
        return points

    y_values = sorted(point[1] for point in points)
    low = y_values[int(len(y_values) * 0.05)]
    high = y_values[int(len(y_values) * 0.95)]
    return [(x, y) for x, y in points if low - 10 <= y <= high + 10]


def robust_line_fit(points: list[tuple[int, int]]) -> tuple[float, float, float]:
    active = points
    for _ in range(2):
        slope, intercept = line_fit(active)
        residuals = [abs(y - (slope * x + intercept)) for x, y in active]
        if not residuals:
            return 0.0, 0.0, 0.0
        median_residual = statistics.median(residuals)
        cutoff = max(8.0, median_residual * 2.5)
        filtered = [point for point, residual in zip(active, residuals) if residual <= cutoff]
        if len(filtered) < max(24, len(active) // 2):
            break
        active = filtered

    slope, intercept = line_fit(active)
    residuals = [abs(y - (slope * x + intercept)) for x, y in active]
    return slope, intercept, statistics.median(residuals) if residuals else 0.0


def line_fit(points: list[tuple[int, int]]) -> tuple[float, float]:
    count = len(points)
    if count == 0:
        return 0.0, 0.0
    mean_x = sum(x for x, _ in points) / count
    mean_y = sum(y for _, y in points) / count
    denominator = sum((x - mean_x) ** 2 for x, _ in points)
    if denominator <= 0:
        return 0.0, mean_y
    slope = sum((x - mean_x) * (y - mean_y) for x, y in points) / denominator
    return slope, mean_y - slope * mean_x


def largest_index_run(indices: list[int], weights: list[int]) -> list[int]:
    if not indices:
        return []

    runs: list[list[int]] = []
    current = [indices[0]]
    for index in indices[1:]:
        if index == current[-1] + 1:
            current.append(index)
        else:
            runs.append(current)
            current = [index]
    runs.append(current)

    return max(runs, key=lambda run: (sum(weights[index] for index in run), len(run)))


def is_reasonable_page_crop(bbox: list[int], width: int, height: int) -> bool:
    x1, y1, x2, y2 = bbox
    crop_width = x2 - x1
    crop_height = y2 - y1
    if crop_width <= 0 or crop_height <= 0:
        return False
    if crop_width < width * 0.45 or crop_height < height * 0.45:
        return False

    area_ratio = (crop_width * crop_height) / max(1, width * height)
    return 0.30 <= area_ratio <= 1.0


def otsu_threshold(histogram: list[int]) -> int:
    total = sum(histogram)
    if total <= 0:
        return 160

    sum_total = sum(value * count for value, count in enumerate(histogram))
    sum_background = 0.0
    weight_background = 0
    best_threshold = 160
    best_variance = -1.0

    for value, count in enumerate(histogram):
        weight_background += count
        if weight_background <= 0:
            continue
        weight_foreground = total - weight_background
        if weight_foreground <= 0:
            break

        sum_background += value * count
        mean_background = sum_background / weight_background
        mean_foreground = (sum_total - sum_background) / weight_foreground
        variance = weight_background * weight_foreground * (mean_background - mean_foreground) ** 2
        if variance > best_variance:
            best_variance = variance
            best_threshold = value

    return best_threshold


def flatten_page_shadow(gray: Image.Image) -> Image.Image:
    radius = max(18, min(96, min(gray.size) // 18))
    background = gray.filter(ImageFilter.GaussianBlur(radius=radius))
    background = background.point(lambda pixel: max(1, pixel))
    flattened = ImageMath.eval("convert(a * 255 / b, 'L')", a=gray, b=background)
    return ImageOps.autocontrast(flattened, cutoff=1)


def histogram_percentile(histogram: list[int], total: int, percentile: float) -> int:
    target = total * percentile
    count = 0
    for value, bucket in enumerate(histogram):
        count += bucket
        if count >= target:
            return value
    return 255


def image_base64_under_limit(image_path: Path, limit_chars: int = 9_500_000) -> str:
    with Image.open(image_path) as image:
        image = image.convert("RGB")
        scale = 1.0
        quality = 90
        while True:
            candidate = image
            if scale < 1.0:
                candidate = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
            buffer = io.BytesIO()
            candidate.save(buffer, format="JPEG", quality=quality, optimize=True)
            data = buffer.getvalue()
            encoded = base64.b64encode(data)
            if len(encoded) <= limit_chars:
                return encoded.decode("ascii")
            if quality > 68:
                quality -= 8
            else:
                scale *= 0.86


def parse_question_label(text: str, default_label: str) -> str:
    compact = re.sub(r"\s+", "", text or "")
    match = re.match(r"^([0-9]{1,3}[.、)）]|[一二三四五六七八九十]{1,4}[.、])", compact)
    if not match:
        return default_label
    return match.group(1).rstrip(".、)）")


def expand_bbox(bbox: list[int], width: int, height: int, padding: int) -> list[int]:
    return _clamp_bbox([bbox[0] - padding, bbox[1] - padding, bbox[2] + padding, bbox[3] + padding], width, height)


def _clamp_bbox(bbox: list[int], width: int, height: int) -> list[int]:
    x1, y1, x2, y2 = bbox
    return [max(0, int(x1)), max(0, int(y1)), min(width, int(x2)), min(height, int(y2))]


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    storage.atomic_write_json(path, data, mode=0o600)
