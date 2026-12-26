import base64
import io
import json
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import requests
from PIL import Image

from .. import runtime_settings
from ..config import Settings
from .tencent_ocr import QuestionDetection


BAIDU_OAUTH_URL = "https://aip.baidubce.com/oauth/2.0/token"
BAIDU_OCR_BASE = "https://aip.baidubce.com/rest/2.0/ocr/v1"
BAIDU_HANDWRITING_PATH = "/remove_handwriting_v2"
BAIDU_PAPER_CUT_PATH = "/paper_cut_edu"

# remove_handwriting_v2: base64+urlencode <= 4M, max edge <= 4096, min edge >= 15
BAIDU_HANDWRITING_LIMIT = 3_950_000
BAIDU_HANDWRITING_MAX_EDGE = 4096
# paper_cut_edu: base64+urlencode <= 10M, max edge <= 8192, min edge >= 15
BAIDU_PAPER_CUT_LIMIT = 9_800_000
BAIDU_PAPER_CUT_MAX_EDGE = 8192

_TOKEN_LOCK = threading.Lock()
_TOKEN_CACHE: dict[tuple[str, str], tuple[str, float]] = {}
_TOKEN_SKEW_SECONDS = 120


def _token_key(api_key: str, secret_key: str) -> tuple[str, str]:
    return (api_key, secret_key)


def clear_token_cache() -> None:
    with _TOKEN_LOCK:
        _TOKEN_CACHE.clear()


def get_access_token(api_key: str, secret_key: str, *, force_refresh: bool = False) -> str:
    key = _token_key(api_key, secret_key)
    now = time.time()
    with _TOKEN_LOCK:
        cached = _TOKEN_CACHE.get(key)
        if cached and not force_refresh and cached[1] > now:
            return cached[0]

    try:
        response = requests.post(
            BAIDU_OAUTH_URL,
            params={
                "grant_type": "client_credentials",
                "client_id": api_key,
                "client_secret": secret_key,
            },
            timeout=30,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"百度智能云鉴权请求失败：{exc}") from exc

    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError(f"百度智能云鉴权返回非 JSON（HTTP {response.status_code}）") from exc

    if not isinstance(data, dict) or not data.get("access_token"):
        detail = ""
        if isinstance(data, dict):
            detail = data.get("error_description") or data.get("error") or ""
        raise RuntimeError(f"百度智能云鉴权失败：{detail or f'HTTP {response.status_code}'}")

    token = str(data["access_token"])
    expires_in = int(data.get("expires_in") or 2592000)
    expires_at = now + max(expires_in - _TOKEN_SKEW_SECONDS, 30)
    with _TOKEN_LOCK:
        _TOKEN_CACHE[key] = (token, expires_at)
    return token


class BaiduOcrClient:
    """Small form-encoded client for Baidu OCR REST endpoints (access_token auth)."""

    def __init__(self, api_key: str, secret_key: str):
        self.api_key = api_key
        self.secret_key = secret_key

    def post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{BAIDU_OCR_BASE}{path}"
        for attempt in range(2):
            token = get_access_token(self.api_key, self.secret_key, force_refresh=attempt > 0)
            try:
                response = requests.post(
                    url,
                    params={"access_token": token},
                    data=payload,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=90,
                )
            except requests.RequestException as exc:
                raise RuntimeError(f"百度智能云请求失败：{exc}") from exc

            try:
                data = response.json()
            except ValueError as exc:
                raise RuntimeError(f"百度智能云返回非 JSON（HTTP {response.status_code}）：{response.text[:200]}") from exc

            if not isinstance(data, dict):
                raise RuntimeError(f"百度智能云返回格式异常（HTTP {response.status_code}）")

            error_code = data.get("error_code")
            has_error = error_code not in (None, 0, "0")
            if has_error:
                code = str(error_code)
                message = str(data.get("error_msg") or "").strip()
                # 110: access token invalid; 111: access token expired
                if code in {"110", "111"} and attempt == 0:
                    with _TOKEN_LOCK:
                        _TOKEN_CACHE.pop(_token_key(self.api_key, self.secret_key), None)
                    continue
                log_id = data.get("log_id")
                suffix = f"（log_id={log_id}）" if log_id else ""
                raise RuntimeError(f"[BaiduOCR] error_code:{code} error_msg:{message}{suffix}")

            if not response.ok:
                raise RuntimeError(f"百度智能云 HTTP {response.status_code}：{response.text[:200]}")
            return data
        raise RuntimeError("百度智能云鉴权失败，请检查 API Key / Secret Key")


def _image_base64_under_limit(
    image_path: Path,
    *,
    max_edge: int,
    limit_chars: int,
) -> tuple[str, bytes]:
    """Encode the page as JPEG base64 so its url-encoded length fits Baidu's body limit.

    Returns (base64 text, JPEG bytes). The JPEG bytes are the exact image whose
    pixel coordinate space the OCR response refers to.
    """
    with Image.open(image_path) as source:
        image = source.convert("RGB")
    if max(image.size) > max_edge:
        ratio = max_edge / max(image.size)
        image = image.resize(
            (max(1, int(image.width * ratio)), max(1, int(image.height * ratio))),
            Image.Resampling.LANCZOS,
        )
    if min(image.size) < 15:
        ratio = 15 / max(1, min(image.size))
        image = image.resize(
            (max(15, int(round(image.width * ratio))), max(15, int(round(image.height * ratio)))),
            Image.Resampling.LANCZOS,
        )

    scale = 1.0
    quality = 90
    while True:
        candidate = image
        if scale < 1.0:
            candidate = image.resize(
                (max(1, int(image.width * scale)), max(1, int(image.height * scale))),
                Image.Resampling.LANCZOS,
            )
        buffer = io.BytesIO()
        candidate.save(buffer, format="JPEG", quality=quality, optimize=True)
        data = buffer.getvalue()
        encoded = base64.b64encode(data).decode("ascii")
        if len(quote_plus(encoded)) <= limit_chars:
            return encoded, data
        if quality > 64:
            quality -= 7
        else:
            scale *= 0.86


def _decode_image_value(value: str) -> bytes:
    if value.startswith("data:") and "," in value:
        value = value.split(",", 1)[1]
    return base64.b64decode(value)


def _save_png(image_bytes: bytes, output_path: Path) -> tuple[int, int]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(io.BytesIO(image_bytes)) as image:
        converted = image.convert("RGB")
        converted.save(output_path, format="PNG")
        size = converted.size
    with Image.open(output_path) as check:
        check.verify()
    return size


class BaiduHandwritingEraser:
    provider = "baidu"

    def __init__(self, cfg: Settings):
        cfg = runtime_settings.apply_baidu_credentials(cfg)
        if not cfg.baidu_api_key or not cfg.baidu_secret_key:
            raise RuntimeError("缺少百度智能云 BAIDU_OCR_API_KEY / BAIDU_OCR_SECRET_KEY")
        self.options = runtime_settings.get_baidu_options(cfg)
        self.client = BaiduOcrClient(cfg.baidu_api_key, cfg.baidu_secret_key)

    def erase(self, image_path: Path, output_path: Path) -> dict[str, Any]:
        encoded, _ = _image_base64_under_limit(
            image_path,
            max_edge=BAIDU_HANDWRITING_MAX_EDGE,
            limit_chars=BAIDU_HANDWRITING_LIMIT,
        )
        payload = {
            "image": encoded,
            "enable_detect": "true" if self.options["enable_detect"] else "false",
            "enable_ori": "1" if self.options["enable_ori"] else "0",
        }
        response = self.client.post(BAIDU_HANDWRITING_PATH, payload)
        image_value = response.get("image_processed") or response.get("image")
        if not isinstance(image_value, str) or not image_value.strip():
            raise RuntimeError(
                f"百度智能云去手写成功但未返回图片字段，返回字段：{','.join(sorted(response.keys()))}"
            )
        image_bytes = _decode_image_value(image_value)
        _save_png(image_bytes, output_path)
        return {"request_id": str(response.get("log_id") or ""), "bytes": output_path.stat().st_size}


def _extract_paper_text(item: dict[str, Any]) -> str:
    parts: list[str] = []
    elem_text = item.get("elem_text")
    if isinstance(elem_text, dict):
        for key in ("stem_text", "subqus_text", "option_text"):
            value = elem_text.get(key)
            if isinstance(value, str) and value.strip():
                parts.append(value.strip())
    if not parts:
        for element in item.get("qus_element") or []:
            if not isinstance(element, dict):
                continue
            for word in element.get("elem_word") or []:
                if isinstance(word, dict):
                    value = word.get("word")
                    if isinstance(value, str) and value.strip():
                        parts.append(value.strip())
    if not parts and isinstance(item.get("qus_words"), str):
        parts.append(item["qus_words"].strip())
    return " ".join(parts).strip()


def _points_to_bbox(points: list[tuple[float, float]], width: int, height: int) -> list[int] | None:
    if not points:
        return None
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    if max(xs + ys) <= 1.5:
        xs = [value * width for value in xs]
        ys = [value * height for value in ys]
    x1 = max(0, min(width, int(round(min(xs)))))
    y1 = max(0, min(height, int(round(min(ys)))))
    x2 = max(0, min(width, int(round(max(xs)))))
    y2 = max(0, min(height, int(round(max(ys)))))
    if x2 - x1 < 2 or y2 - y1 < 2:
        return None
    return [x1, y1, x2, y2]


def bbox_from_qus_location(location: Any, width: int, height: int) -> list[int] | None:
    """Normalize Baidu question locations into [x1, y1, x2, y2] pixel box.

    Baidu docs describe the field as four corner points, but samples also show
    flat [x, y, w, h] lists; accept both shapes defensively.
    """
    if isinstance(location, dict):
        if "x" in location and "y" in location:
            return None
        location = location.get("qus_location") or location.get("location") or location.get("points")
    if not isinstance(location, (list, tuple)) or not location:
        return None

    if all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in location):
        if len(location) == 8:
            points = [
                (float(location[0]), float(location[1])),
                (float(location[2]), float(location[3])),
                (float(location[4]), float(location[5])),
                (float(location[6]), float(location[7])),
            ]
            return _points_to_bbox(points, width, height)
        if len(location) != 4:
            return None
        a, b, c, d = (float(value) for value in location)
        if c > a and d > b and c <= width * 1.05 and d <= height * 1.05:
            points = [(a, b), (c, b), (c, d), (a, d)]
        elif c > 0 and d > 0:
            points = [(a, b), (a + c, b), (a + c, b + d), (a, b + d)]
        else:
            return None
        return _points_to_bbox(points, width, height)

    points: list[tuple[float, float]] = []
    for entry in location:
        if isinstance(entry, dict):
            x = entry.get("x")
            y = entry.get("y")
            if x is not None and y is not None:
                points.append((float(x), float(y)))
        elif isinstance(entry, (list, tuple)) and len(entry) >= 2:
            try:
                points.append((float(entry[0]), float(entry[1])))
            except (TypeError, ValueError):
                continue
    if len(points) < 2:
        return None
    return _points_to_bbox(points, width, height)


def _question_location(item: dict[str, Any]) -> Any:
    location = item.get("qus_location")
    if location is None:
        nested = item.get("location")
        if isinstance(nested, dict):
            location = nested.get("qus_location") or nested
    return location


class BaiduQuestionSplitter:
    provider = "baidu"

    def __init__(self, cfg: Settings):
        cfg = runtime_settings.apply_baidu_credentials(cfg)
        if not cfg.baidu_api_key or not cfg.baidu_secret_key:
            raise RuntimeError("缺少百度智能云 BAIDU_OCR_API_KEY / BAIDU_OCR_SECRET_KEY")
        self.client = BaiduOcrClient(cfg.baidu_api_key, cfg.baidu_secret_key)
        self.options = runtime_settings.get_baidu_question_options(cfg)

    def detect(self, image_path: Path, page: int, output_path: Path) -> QuestionDetection:
        from ..pipeline import Question, parse_question_label

        encoded, image_bytes = _image_base64_under_limit(
            image_path,
            max_edge=BAIDU_PAPER_CUT_MAX_EDGE,
            limit_chars=BAIDU_PAPER_CUT_LIMIT,
        )
        # The question page image is the exact image submitted, so the returned
        # pixel coordinates stay aligned with the saved crop source.
        output_path.parent.mkdir(parents=True, exist_ok=True)
        width, height = _save_png(image_bytes, output_path)
        options = getattr(self, "options", None) or runtime_settings.get_baidu_question_options()
        payload = {
            "image": encoded,
            "language_type": "CHN_ENG",
            "detect_direction": "true" if options["detect_direction"] else "false",
            "enhance": "true" if options["enhance"] else "false",
            "splice_text": "true" if options["splice_text"] else "false",
            "words_type": options["words_type"],
            "only_split": "false",
        }
        response = self.client.post(BAIDU_PAPER_CUT_PATH, payload)
        return self._save_detection(response, output_path, page, width, height, Question, parse_question_label)

    def _save_detection(
        self,
        data: dict[str, Any],
        output_path: Path,
        page: int,
        width: int,
        height: int,
        question_cls: Any,
        label_parser: Any,
    ) -> QuestionDetection:
        container = data.get("result") if isinstance(data.get("result"), dict) else data
        results = container.get("qus_result") or []
        diagnostic = {
            "log_id": data.get("log_id"),
            "qus_result_num": container.get("qus_result_num"),
            "qus_result": [
                {
                    "qus_location": _question_location(item),
                    "qus_type": item.get("qus_type"),
                    "elem_text": item.get("elem_text"),
                }
                for item in results
                if isinstance(item, dict)
            ],
        }
        output_path.with_suffix(".json").write_text(
            json.dumps(diagnostic, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        questions: list[Any] = []
        for idx, item in enumerate(results, start=1):
            if not isinstance(item, dict):
                continue
            bbox = bbox_from_qus_location(_question_location(item), width, height)
            if not bbox:
                continue
            text = _extract_paper_text(item)
            label = label_parser(text, f"第 {page} 页-{idx}")
            questions.append(
                question_cls(
                    id=f"p{page}-q{idx}",
                    page=page,
                    index=idx,
                    label=label,
                    bbox=bbox,
                    text=text[:160],
                    source="baidu",
                )
            )
        if not questions:
            raise RuntimeError(f"第 {page} 页未识别到题目区域")
        return QuestionDetection(
            questions=questions,
            width=width,
            height=height,
            request_id=str(data.get("log_id") or "") or None,
        )
