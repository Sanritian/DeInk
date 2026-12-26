import json
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import api_usage, credits, runtime_settings, storage
from .admin import admin_overview, delete_job, jobs_count_by_phone, list_all_jobs
from .api_keys import create_api_key, delete_api_key, list_api_keys, update_api_key
from .auth import (
    UserExistsError,
    authenticate_user,
    clear_login_cookie,
    create_initial_admin,
    create_job_access_token,
    create_user,
    delete_user,
    ensure_auth_storage,
    get_request_user,
    list_users,
    needs_setup,
    normalize_phone,
    public_account,
    require_admin,
    require_user,
    set_login_cookie,
    update_user,
    verify_job_access_token,
)
from .cleanup import start_cleanup_worker
from .config import settings
from .pipeline import (
    MAX_UPLOAD_TOTAL_BYTES,
    add_manual_question,
    create_job,
    delete_questions,
    detect_job_questions_report,
    export_images,
    export_pdf,
    job_dir_for,
    list_user_jobs,
    manual_erase_page,
    merge_questions,
    ocr_usage_summary,
    read_job_metadata,
    restore_auto_clean,
    retry_clean_page,
    retry_question_page,
)


MAX_REQUEST_BODY_BYTES = MAX_UPLOAD_TOTAL_BYTES + 5 * 1024 * 1024


class _BodyTooLarge(Exception):
    pass


class BodySizeLimitMiddleware:
    """Reject oversized request bodies while reading, before multipart spools unbounded bytes."""

    def __init__(self, app, max_bytes: int = MAX_REQUEST_BODY_BYTES) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        headers = {key.lower(): value for key, value in scope.get("headers") or []}
        content_length = headers.get(b"content-length")
        if content_length:
            try:
                if int(content_length) > self.max_bytes:
                    await self._too_large(send)
                    return
            except ValueError:
                pass

        received = 0
        started = False

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message.get("type") == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise _BodyTooLarge()
            return message

        async def tracking_send(message):
            nonlocal started
            if message.get("type") == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, limited_receive, tracking_send)
        except _BodyTooLarge:
            if not started:
                await self._too_large(send)

    @staticmethod
    async def _too_large(send) -> None:
        body = json.dumps({"detail": "上传内容过大，单次请求不能超过 100MB"}, ensure_ascii=False).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [
                    (b"content-type", b"application/json; charset=utf-8"),
                    (b"content-length", str(len(body)).encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})


app = FastAPI(title="DeInk", version="0.1.0")
app.add_middleware(BodySizeLimitMiddleware)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")


@app.exception_handler(storage.CorruptDataError)
def corrupt_data_handler(request: Request, exc: storage.CorruptDataError) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": "服务端数据文件损坏，原文件已备份，请联系管理员处理"},
    )


class ExportRegion(BaseModel):
    id: str | None = None
    page: int
    bbox: list[int]
    label: str | None = None
    question_ids: list[str] = Field(default_factory=list)


class ExportRequest(BaseModel):
    question_ids: list[str] = Field(default_factory=list)
    regions: list[ExportRegion] = Field(default_factory=list)


class ManualEraseRequest(BaseModel):
    page: int = Field(ge=1)
    mask: str = Field(min_length=1)


class ManualEraseRestoreRequest(BaseModel):
    page: int = Field(ge=1)


class PageRetryRequest(BaseModel):
    page: int = Field(ge=1)


class ManualQuestionRequest(BaseModel):
    page: int = Field(ge=1)
    bbox: list[int] = Field(min_length=4, max_length=4)
    label: str | None = None


class QuestionIdsRequest(BaseModel):
    question_ids: list[str] = Field(default_factory=list)


class LoginRequest(BaseModel):
    phone: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    phone: str
    password: str
    confirm_password: str | None = None


class CreditsAdjustRequest(BaseModel):
    mode: str = "set"
    amount: int
    reason: str = ""


class RedeemRequest(BaseModel):
    code: str


class RedeemCodeCreateRequest(BaseModel):
    count: int = 10
    credits: int = 10
    prefix: str = "DINK"


class AdminSettingsUpdate(BaseModel):
    signup_credits: int | None = None
    faka_purchase_url: str | None = None
    tencent_secret_id: str | None = None
    tencent_secret_key: str | None = None
    clear_tencent_credentials: bool = False
    clean_provider: str | None = None
    question_provider: str | None = None
    baidu_api_key: str | None = None
    baidu_secret_key: str | None = None
    clear_baidu_credentials: bool = False
    baidu_enable_detect: bool | None = None
    baidu_enable_ori: bool | None = None
    tencent_erase_crop: bool | None = None
    tencent_erase_deskew: bool | None = None
    tencent_erase_sharpen: bool | None = None
    tencent_erase_color: bool | None = None
    tencent_q_enable_image_crop: bool | None = None
    tencent_q_only_border: bool | None = None
    tencent_q_use_new_model: bool | None = None
    tencent_q_allow_cross_column: bool | None = None
    baidu_q_detect_direction: bool | None = None
    baidu_q_enhance: bool | None = None
    baidu_q_splice_text: bool | None = None
    baidu_q_words_type: str | None = None


class AdminUserCreate(BaseModel):
    username: str
    phone: str
    password: str
    role: str = "user"


class AdminUserUpdate(BaseModel):
    username: str | None = None
    password: str | None = None
    role: str | None = None
    active: bool | None = None


class ApiKeyCreate(BaseModel):
    name: str
    owner_phone: str
    scope: str = "jobs"
    expires_days: int | None = None
    daily_limit: int = 0


class ApiKeyUpdate(BaseModel):
    name: str | None = None
    active: bool | None = None
    daily_limit: int | None = None


class SetupRequest(BaseModel):
    username: str
    phone: str
    password: str
    confirm_password: str | None = None


@app.on_event("startup")
def startup() -> None:
    ensure_auth_storage()
    start_cleanup_worker()


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    template = Path(__file__).parent / "templates" / "index.html"
    return HTMLResponse(
        template.read_text(encoding="utf-8"),
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/health")
def health() -> dict:
    creds = runtime_settings.get_tencent_credentials(settings)
    baidu = runtime_settings.get_baidu_credentials(settings)
    return {
        "ok": True,
        "tencent_configured": bool(creds["secret_id"] and creds["secret_key"]),
        "baidu_configured": bool(baidu["api_key"] and baidu["secret_key"]),
        "clean_provider": runtime_settings.get_clean_provider(settings),
        "question_provider": runtime_settings.get_question_provider(settings),
    }


@app.get("/admin", response_class=HTMLResponse)
def admin_page() -> HTMLResponse:
    template = Path(__file__).parent / "templates" / "admin.html"
    return HTMLResponse(
        template.read_text(encoding="utf-8"),
        headers={"Cache-Control": "no-store"},
    )


@app.post("/api/auth/login")
def login(request: LoginRequest, response: Response) -> dict:
    user = authenticate_user(request.phone, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="手机号或密码错误")
    set_login_cookie(response, user)
    return {"authenticated": True, "user": user}


@app.post("/api/auth/register")
def register(request: RegisterRequest, response: Response) -> dict:
    phone = normalize_phone(request.phone)
    if not phone:
        raise HTTPException(status_code=400, detail="手机号不能为空")
    if request.confirm_password is not None and request.confirm_password != request.password:
        raise HTTPException(status_code=400, detail="两次输入的密码不一致")
    try:
        created = create_user(request.username, phone, request.password, role="user")
    except UserExistsError as exc:
        raise HTTPException(status_code=409, detail=f"{exc}，请直接登录") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    credits.record_signup_bonus(created["phone"], int(created.get("credits", 0)))
    set_login_cookie(response, created)
    return {"authenticated": True, "user": created}


@app.post("/api/auth/logout")
def logout(response: Response) -> dict:
    clear_login_cookie(response)
    return {"ok": True}


@app.get("/api/auth/me")
def me(user: dict = Depends(require_user)) -> dict:
    return {"authenticated": True, "user": user}


@app.get("/api/public-config")
def public_config() -> dict:
    return {
        "signup_credits": runtime_settings.get_signup_credits(settings),
        "clean_provider": runtime_settings.get_clean_provider(settings),
        "question_provider": runtime_settings.get_question_provider(settings),
        "job_retention_days": int(settings.job_retention_days),
        "needs_setup": needs_setup(),
    }


@app.post("/api/auth/setup")
def setup_admin(request: SetupRequest, response: Response) -> dict:
    if not needs_setup():
        raise HTTPException(status_code=403, detail="已完成初始化，请直接登录")
    if request.confirm_password is not None and request.confirm_password != request.password:
        raise HTTPException(status_code=400, detail="两次输入的密码不一致")
    try:
        created = create_initial_admin(request.username, request.phone, request.password)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    set_login_cookie(response, created)
    return {"authenticated": True, "user": created}


@app.get("/api/credits")
def get_credits(user: dict = Depends(require_user)) -> dict:
    summary = credits.get_credits_summary(user["phone"])
    return {
        "credits": summary["credits"],
        "unlimited": summary["unlimited"],
        "purchase_url": runtime_settings.get_faka_purchase_url(settings),
        "signup_credits": runtime_settings.get_signup_credits(settings),
        "logs": credits.get_credit_logs(user["phone"], limit=20),
    }


@app.post("/api/credits/redeem")
def redeem_credits(request: RedeemRequest, user: dict = Depends(require_user)) -> dict:
    try:
        result = credits.redeem_code(user["phone"], request.code)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    result["message"] = f"兑换成功，增加 {result['added']} 次，当前剩余 {result['credits']} 次"
    return result


@app.get("/api/jobs")
def list_jobs(user: dict = Depends(require_user)) -> dict:
    return {"jobs": list_user_jobs(user["phone"])}


@app.delete("/api/jobs/{job_id}")
def delete_user_job(job_id: str, user: dict = Depends(require_user)) -> dict:
    if not delete_job(user["phone"], job_id):
        raise HTTPException(status_code=404, detail="job not found")
    return {"ok": True}


@app.get("/api/admin/overview")
def admin_overview_api(user: dict = Depends(require_admin)) -> dict:
    return admin_overview(admin_user_records(jobs_count_by_phone()), list_all_jobs())


@app.get("/api/admin/api-usage")
def admin_api_usage(days: int = 14, user: dict = Depends(require_admin)) -> dict:
    return {"usage": api_usage.usage_summary(settings, days=max(1, min(90, int(days))))}


@app.get("/api/admin/settings")
def admin_get_settings(user: dict = Depends(require_admin)) -> dict:
    return {"settings": runtime_settings.get_admin_settings(settings)}


@app.put("/api/admin/settings")
def admin_update_settings(payload: AdminSettingsUpdate, user: dict = Depends(require_admin)) -> dict:
    try:
        updated = runtime_settings.update_admin_settings(
            settings,
            signup_credits=payload.signup_credits,
            faka_purchase_url=payload.faka_purchase_url,
            tencent_secret_id=payload.tencent_secret_id,
            tencent_secret_key=payload.tencent_secret_key,
            clear_tencent_credentials=payload.clear_tencent_credentials,
            clean_provider=payload.clean_provider,
            question_provider=payload.question_provider,
            baidu_api_key=payload.baidu_api_key,
            baidu_secret_key=payload.baidu_secret_key,
            clear_baidu_credentials=payload.clear_baidu_credentials,
            baidu_enable_detect=payload.baidu_enable_detect,
            baidu_enable_ori=payload.baidu_enable_ori,
            tencent_erase_crop=payload.tencent_erase_crop,
            tencent_erase_deskew=payload.tencent_erase_deskew,
            tencent_erase_sharpen=payload.tencent_erase_sharpen,
            tencent_erase_color=payload.tencent_erase_color,
            tencent_q_enable_image_crop=payload.tencent_q_enable_image_crop,
            tencent_q_only_border=payload.tencent_q_only_border,
            tencent_q_use_new_model=payload.tencent_q_use_new_model,
            tencent_q_allow_cross_column=payload.tencent_q_allow_cross_column,
            baidu_q_detect_direction=payload.baidu_q_detect_direction,
            baidu_q_enhance=payload.baidu_q_enhance,
            baidu_q_splice_text=payload.baidu_q_splice_text,
            baidu_q_words_type=payload.baidu_q_words_type,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"settings": updated}


@app.get("/api/admin/users")
def admin_list_users(user: dict = Depends(require_admin)) -> dict:
    counts = jobs_count_by_phone()
    return {"users": admin_user_records(counts)}


@app.post("/api/admin/users")
def admin_create_user(payload: AdminUserCreate, user: dict = Depends(require_admin)) -> dict:
    try:
        created = create_user(
            payload.username,
            payload.phone,
            payload.password,
            role=payload.role,
        )
    except UserExistsError as exc:
        raise HTTPException(status_code=409, detail=f"{exc}，请直接编辑对应用户") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    credits.record_signup_bonus(created["phone"], int(created.get("credits", 0)))
    return {"user": public_account(admin_user_by_phone(created["phone"]), jobs_count_by_phone().get(created["phone"], 0))}


@app.patch("/api/admin/users/{phone}")
def admin_update_user(phone: str, payload: AdminUserUpdate, user: dict = Depends(require_admin)) -> dict:
    try:
        updated = update_user(
            phone,
            username=payload.username,
            password=payload.password,
            role=payload.role,
            active=payload.active,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"user": public_account(admin_user_by_phone(updated["phone"]), jobs_count_by_phone().get(updated["phone"], 0))}


@app.delete("/api/admin/users/{phone}")
def admin_delete_user(phone: str, user: dict = Depends(require_admin)) -> dict:
    try:
        removed = delete_user(phone)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"deleted": removed}


@app.post("/api/admin/users/{phone}/credits")
def admin_adjust_user_credits(phone: str, payload: CreditsAdjustRequest, user: dict = Depends(require_admin)) -> dict:
    try:
        result = credits.admin_adjust_credits(
            phone,
            payload.mode,
            payload.amount,
            payload.reason,
            operator=user["phone"],
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    target = admin_user_by_phone(result["phone"])
    return {"user": public_account(target, jobs_count_by_phone().get(result["phone"], 0))}


@app.get("/api/admin/redeem-codes")
def admin_list_redeem_codes(user: dict = Depends(require_admin)) -> dict:
    return {"codes": credits.list_redeem_codes()}


@app.post("/api/admin/redeem-codes")
def admin_create_redeem_codes(payload: RedeemCodeCreateRequest, user: dict = Depends(require_admin)) -> dict:
    try:
        created = credits.generate_redeem_codes(
            payload.count,
            payload.credits,
            created_by=user["phone"],
            prefix=payload.prefix,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return created


@app.get("/api/admin/credits/logs")
def admin_credit_logs(phone: str | None = None, user: dict = Depends(require_admin)) -> dict:
    return {"logs": credits.get_credit_logs(phone, limit=100)}


@app.get("/api/admin/jobs")
def admin_list_jobs(user: dict = Depends(require_admin)) -> dict:
    return {"jobs": list_all_jobs()}


@app.get("/api/admin/api-keys")
def admin_list_api_keys(user: dict = Depends(require_admin)) -> dict:
    return {"keys": list_api_keys()}


@app.post("/api/admin/api-keys")
def admin_create_api_key(payload: ApiKeyCreate, user: dict = Depends(require_admin)) -> dict:
    expires_days = payload.expires_days if payload.expires_days and payload.expires_days > 0 else None
    try:
        record, raw_key = create_api_key(
            payload.name,
            payload.owner_phone,
            scope=payload.scope,
            expires_days=expires_days,
            daily_limit=payload.daily_limit,
            created_by=user["phone"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"key": record, "secret": raw_key}


@app.patch("/api/admin/api-keys/{key_id}")
def admin_update_api_key(key_id: str, payload: ApiKeyUpdate, user: dict = Depends(require_admin)) -> dict:
    try:
        record = update_api_key(
            key_id, name=payload.name, active=payload.active, daily_limit=payload.daily_limit
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"key": record}


@app.delete("/api/admin/api-keys/{key_id}")
def admin_delete_api_key(key_id: str, user: dict = Depends(require_admin)) -> dict:
    try:
        record = delete_api_key(key_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"deleted": record}


@app.delete("/api/admin/jobs/{owner_phone}/{job_id}")
def admin_delete_job(owner_phone: str, job_id: str, user: dict = Depends(require_admin)) -> dict:
    if not delete_job(owner_phone, job_id):
        raise HTTPException(status_code=404, detail="job not found")
    return {"ok": True}


@app.get("/api/admin/jobs/{owner_phone}/{job_id}/preview.pdf")
def admin_job_preview(owner_phone: str, job_id: str, user: dict = Depends(require_admin)):
    output = admin_job_file(owner_phone, job_id)
    return FileResponse(
        output,
        media_type="application/pdf",
        filename=f"deink-{job_id}.pdf",
        content_disposition_type="inline",
    )


@app.get("/api/admin/jobs/{owner_phone}/{job_id}/download.pdf")
def admin_job_download(owner_phone: str, job_id: str, user: dict = Depends(require_admin)):
    output = admin_job_file(owner_phone, job_id)
    return FileResponse(
        output,
        media_type="application/pdf",
        filename=f"deink-{job_id}.pdf",
        content_disposition_type="attachment",
    )


def admin_job_file(owner_phone: str, job_id: str) -> Path:
    phone = "".join(character for character in owner_phone if character.isdigit())
    if not phone or "/" in job_id or "\\" in job_id or job_id in {"", ".", ".."}:
        raise HTTPException(status_code=404, detail="job not found")
    output = settings.data_dir / "jobs" / "by-user" / phone / job_id / "output.pdf"
    if not output.is_file():
        raise HTTPException(status_code=404, detail="export not found")
    return output


def admin_user_records(counts: dict[str, int]) -> list[dict]:
    records: list[dict] = []
    for item in list_users():
        record = public_account(item, counts.get(item["phone"], 0))
        records.append(record)
    return records


def admin_user_by_phone(phone: str) -> dict:
    for item in list_users():
        if item["phone"] == phone:
            return item
    raise HTTPException(status_code=404, detail="用户不存在")


def _pending_detect_pages(job_id: str, phone: str, force: bool = False) -> list[int]:
    metadata = read_job_metadata(job_id, phone)
    job_dir = job_dir_for(phone, job_id)
    pending: list[int] = []
    for item in metadata.get("pages", []):
        page_no = int(item.get("page", 0))
        if item.get("question_image_url") and not force:
            continue
        if item.get("cleaned_available") is False:
            continue
        if not (job_dir / "cleaned_pages" / f"page-{page_no:03d}.png").exists():
            continue
        pending.append(page_no)
    return pending


@app.post("/api/jobs")
def upload(files: list[UploadFile] = File(...), user: dict = Depends(require_user)) -> dict:
    reserved = 0

    def reserve(page_count: int) -> None:
        nonlocal reserved
        reserved += credits.reserve_credits(user["phone"], page_count, f"上传清痕（{page_count} 页）")

    try:
        metadata = create_job(
            [(file.file, file.filename or f"upload-{index}") for index, file in enumerate(files, start=1)],
            user,
            reserve_callback=reserve,
        )
    except credits.InsufficientCreditsError as exc:
        raise HTTPException(status_code=402, detail=str(exc)) from exc
    except storage.CorruptDataError:
        raise
    except Exception as exc:
        if reserved:
            credits.refund_credits(user["phone"], reserved, "清痕失败退款")
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if reserved:
        successes = sum(1 for page in metadata.get("pages", []) if not page.get("cleaned_error"))
        credits.settle_credits(user["phone"], reserved, successes, f"清痕失败退款（{reserved - successes} 页）")
    return hydrate_metadata_urls(metadata)


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str, user: dict = Depends(require_user)) -> dict:
    try:
        metadata = read_job_metadata(job_id, user["phone"])
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="job not found")
    return hydrate_metadata_urls(metadata)


@app.post("/api/jobs/{job_id}/questions")
def detect_questions(
    job_id: str, force: bool = False, user: dict = Depends(require_user)
) -> dict:
    pending: list[int] = []
    reserved = 0
    succeeded: list[int] = []
    try:
        pending = _pending_detect_pages(job_id, user["phone"], force=force)
        if pending:
            reserved = credits.reserve_credits(user["phone"], len(pending), f"识别题目（{len(pending)} 页）")
        metadata, succeeded, _failed = detect_job_questions_report(job_id, user["phone"], force=force)
    except FileNotFoundError as exc:
        if reserved:
            credits.refund_credits(user["phone"], reserved, "题目识别退款")
        raise HTTPException(status_code=404, detail="job not found") from exc
    except credits.InsufficientCreditsError as exc:
        raise HTTPException(status_code=402, detail=str(exc)) from exc
    except storage.CorruptDataError:
        raise
    except Exception as exc:
        if reserved:
            credits.refund_credits(user["phone"], reserved, "题目识别失败退款")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if reserved:
        successes = len(succeeded)
        credits.settle_credits(user["phone"], reserved, successes, f"识别失败退款（{reserved - successes} 页）")
    return hydrate_metadata_urls(metadata)


@app.post("/api/jobs/{job_id}/cleaning/retry")
def cleaning_retry(job_id: str, request: PageRetryRequest, user: dict = Depends(require_user)) -> dict:
    reserved = 0
    try:
        reserved = credits.reserve_credits(user["phone"], 1, f"重新清痕第 {request.page} 页")
        metadata = retry_clean_page(job_id, user["phone"], request.page)
    except FileNotFoundError as exc:
        if reserved:
            credits.refund_credits(user["phone"], reserved, "重新清痕退款")
        raise HTTPException(status_code=404, detail="job not found") from exc
    except credits.InsufficientCreditsError as exc:
        raise HTTPException(status_code=402, detail=str(exc)) from exc
    except storage.CorruptDataError:
        raise
    except Exception as exc:
        if reserved:
            credits.refund_credits(user["phone"], reserved, "重新清痕失败退款")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return hydrate_metadata_urls(metadata)


@app.post("/api/jobs/{job_id}/questions/retry")
def question_retry(job_id: str, request: PageRetryRequest, user: dict = Depends(require_user)) -> dict:
    reserved = 0
    try:
        reserved = credits.reserve_credits(user["phone"], 1, f"重试识别第 {request.page} 页")
        metadata = retry_question_page(job_id, user["phone"], request.page)
    except FileNotFoundError as exc:
        if reserved:
            credits.refund_credits(user["phone"], reserved, "重试识别退款")
        raise HTTPException(status_code=404, detail="job not found") from exc
    except credits.InsufficientCreditsError as exc:
        raise HTTPException(status_code=402, detail=str(exc)) from exc
    except storage.CorruptDataError:
        raise
    except Exception as exc:
        if reserved:
            credits.refund_credits(user["phone"], reserved, "重试识别失败退款")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return hydrate_metadata_urls(metadata)


@app.post("/api/jobs/{job_id}/questions/manual")
def question_manual(job_id: str, request: ManualQuestionRequest, user: dict = Depends(require_user)) -> dict:
    try:
        metadata = add_manual_question(job_id, user["phone"], request.page, request.bbox, request.label)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="job not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return hydrate_metadata_urls(metadata)


@app.post("/api/jobs/{job_id}/questions/delete")
def question_delete(job_id: str, request: QuestionIdsRequest, user: dict = Depends(require_user)) -> dict:
    try:
        metadata = delete_questions(job_id, user["phone"], request.question_ids)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="job not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return hydrate_metadata_urls(metadata)


@app.post("/api/jobs/{job_id}/questions/merge")
def question_merge(job_id: str, request: QuestionIdsRequest, user: dict = Depends(require_user)) -> dict:
    try:
        metadata = merge_questions(job_id, user["phone"], request.question_ids)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="job not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return hydrate_metadata_urls(metadata)


@app.post("/api/jobs/{job_id}/manual-erase")
def manual_erase(job_id: str, request: ManualEraseRequest, user: dict = Depends(require_user)) -> dict:
    try:
        metadata = manual_erase_page(job_id, user["phone"], request.page, request.mask)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="job not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return hydrate_metadata_urls(metadata)


@app.post("/api/jobs/{job_id}/manual-erase/restore")
def manual_erase_restore(job_id: str, request: ManualEraseRestoreRequest, user: dict = Depends(require_user)) -> dict:
    try:
        metadata = restore_auto_clean(job_id, user["phone"], request.page)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="job not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return hydrate_metadata_urls(metadata)


@app.get("/api/jobs/{job_id}/pages/{page}")
def original_page_image(job_id: str, page: int, user: dict = Depends(require_user)):
    image_path = _job_dir_or_404(user["phone"], job_id) / "pages" / f"page-{page:03d}.png"
    if not image_path.exists():
        raise HTTPException(status_code=404, detail="page not found")
    return FileResponse(image_path, media_type="image/png")


@app.get("/api/jobs/{job_id}/cleaned-pages/{page}")
def cleaned_page_image(job_id: str, page: int, user: dict = Depends(require_user)):
    image_path = _job_dir_or_404(user["phone"], job_id) / "cleaned_pages" / f"page-{page:03d}.png"
    if not image_path.exists():
        raise HTTPException(status_code=404, detail="cleaned page not found")
    return FileResponse(image_path, media_type="image/png")


@app.post("/api/jobs/{job_id}/export")
def export(job_id: str, request: ExportRequest, user: dict = Depends(require_user)) -> dict:
    regions = [region.model_dump() for region in request.regions]
    try:
        output = export_pdf(job_id, user["phone"], request.question_ids, regions)
        images = export_images(job_id, user["phone"], request.question_ids, regions)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="job not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    access_token = create_job_access_token(user["phone"], job_id)
    return {
        "preview_pdf_url": f"/api/jobs/{job_id}/preview.pdf?access_token={access_token}",
        "download_pdf_url": f"/api/jobs/{job_id}/export.pdf?access_token={access_token}",
        "images": [
            {
                "page": image["page"],
                "width": image["width"],
                "height": image["height"],
                "download_url": f"/api/jobs/{job_id}/images/{image['page']}?access_token={access_token}",
            }
            for image in images
        ],
        "path": str(output),
    }


@app.get("/api/jobs/{job_id}/images/{page}")
def exported_image(job_id: str, page: int, request: Request, access_token: str | None = None):
    phone = resolve_job_file_phone(request, job_id, access_token)
    image_path = _job_dir_or_404(phone, job_id) / "images" / f"page-{page:03d}.png"
    if not image_path.exists():
        raise HTTPException(status_code=404, detail="export image not found")
    return FileResponse(
        image_path,
        media_type="image/png",
        filename=f"deink-{job_id}-page-{page:03d}.png",
        content_disposition_type="attachment",
    )


@app.get("/api/jobs/{job_id}/question-pages/{page}")
def question_page_image(job_id: str, page: int, user: dict = Depends(require_user)):
    image_path = _job_dir_or_404(user["phone"], job_id) / "question_pages" / f"page-{page:03d}.png"
    if not image_path.exists():
        raise HTTPException(status_code=404, detail="question page not found")
    return FileResponse(image_path, media_type="image/png")


@app.get("/api/jobs/{job_id}/preview.pdf")
def preview_file(job_id: str, request: Request, access_token: str | None = None):
    phone = resolve_job_file_phone(request, job_id, access_token)
    output = _job_dir_or_404(phone, job_id) / "output.pdf"
    if not output.exists():
        raise HTTPException(status_code=404, detail="export not found")
    return FileResponse(
        output,
        media_type="application/pdf",
        filename=f"deink-{job_id}.pdf",
        content_disposition_type="inline",
    )


@app.get("/api/jobs/{job_id}/export.pdf")
def export_file(job_id: str, request: Request, access_token: str | None = None):
    phone = resolve_job_file_phone(request, job_id, access_token)
    output = _job_dir_or_404(phone, job_id) / "output.pdf"
    if not output.exists():
        raise HTTPException(status_code=404, detail="export not found")
    return FileResponse(
        output,
        media_type="application/pdf",
        filename=f"deink-{job_id}.pdf",
        content_disposition_type="attachment",
    )


def _job_dir_or_404(phone: str, job_id: str) -> Path:
    try:
        return job_dir_for(phone, job_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="job not found") from exc


def resolve_job_file_phone(request: Request, job_id: str, access_token: str | None) -> str:
    token_phone = verify_job_access_token(access_token, job_id)
    if token_phone:
        return token_phone

    user = get_request_user(request)
    if user:
        return user["phone"]

    raise HTTPException(status_code=401, detail="not authenticated")


def hydrate_metadata_urls(metadata: dict) -> dict:
    job_id = metadata["job_id"]
    for page in metadata["pages"]:
        page["image_url"] = page["image_url"].replace("{job_id}", job_id)
        page["cleaned_image_url"] = page["cleaned_image_url"].replace("{job_id}", job_id)
        if page.get("question_image_url"):
            page["question_image_url"] = page["question_image_url"].replace("{job_id}", job_id)
    metadata["ocr_usage"] = ocr_usage_summary(metadata)
    return metadata
