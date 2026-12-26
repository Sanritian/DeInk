import os
from dataclasses import dataclass
from pathlib import Path


def _bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    data_dir: Path = Path(os.getenv("PAPER_CLEANER_DATA_DIR", "./data"))
    tencent_secret_id: str | None = os.getenv("TENCENTCLOUD_SECRET_ID")
    tencent_secret_key: str | None = os.getenv("TENCENTCLOUD_SECRET_KEY")
    tencent_region: str = os.getenv("TENCENTCLOUD_REGION", "ap-guangzhou")
    tencent_use_new_model: bool = _bool_env("PAPER_CLEANER_TENCENT_USE_NEW_MODEL", True)
    clean_provider: str = (os.getenv("PAPER_CLEANER_CLEAN_PROVIDER", "tencent").strip().lower() or "tencent")
    question_provider: str = (os.getenv("PAPER_CLEANER_QUESTION_PROVIDER", "tencent").strip().lower() or "tencent")
    baidu_api_key: str | None = os.getenv("BAIDU_OCR_API_KEY")
    baidu_secret_key: str | None = os.getenv("BAIDU_OCR_SECRET_KEY")
    baidu_enable_detect: bool = _bool_env("PAPER_CLEANER_BAIDU_ENABLE_DETECT", True)
    baidu_enable_ori: bool = _bool_env("PAPER_CLEANER_BAIDU_ENABLE_ORI", False)
    # 腾讯云清痕参数（EraseHandwrittenImageOCR）
    tencent_erase_crop: bool = _bool_env("PAPER_CLEANER_TENCENT_ERASE_CROP", False)
    tencent_erase_deskew: bool = _bool_env("PAPER_CLEANER_TENCENT_ERASE_DESKEW", False)
    tencent_erase_sharpen: bool = _bool_env("PAPER_CLEANER_TENCENT_ERASE_SHARPEN", False)
    tencent_erase_color: bool = _bool_env("PAPER_CLEANER_TENCENT_ERASE_COLOR", True)
    # 腾讯云切题参数（QuestionSplitOCR）
    tencent_q_enable_image_crop: bool = _bool_env("PAPER_CLEANER_TENCENT_Q_ENABLE_IMAGE_CROP", True)
    tencent_q_only_border: bool = _bool_env("PAPER_CLEANER_TENCENT_Q_ONLY_BORDER", False)
    tencent_q_allow_cross_column: bool = _bool_env("PAPER_CLEANER_TENCENT_Q_ALLOW_CROSS_COLUMN", False)
    # 百度切题参数（paper_cut_edu）
    baidu_q_detect_direction: bool = _bool_env("PAPER_CLEANER_BAIDU_Q_DETECT_DIRECTION", False)
    baidu_q_enhance: bool = _bool_env("PAPER_CLEANER_BAIDU_Q_ENHANCE", False)
    baidu_q_splice_text: bool = _bool_env("PAPER_CLEANER_BAIDU_Q_SPLICE_TEXT", True)
    baidu_q_words_type: str = (os.getenv("PAPER_CLEANER_BAIDU_Q_WORDS_TYPE", "handprint_mix").strip() or "handprint_mix")
    auto_crop_images: bool = _bool_env("PAPER_CLEANER_AUTO_CROP_IMAGES", True)
    enhance_print_background: bool = _bool_env("PAPER_CLEANER_ENHANCE_PRINT_BACKGROUND", False)
    render_dpi: int = int(os.getenv("PAPER_CLEANER_RENDER_DPI", "180"))
    max_pages: int = int(os.getenv("PAPER_CLEANER_MAX_PAGES", "20"))
    job_retention_days: int = int(os.getenv("PAPER_CLEANER_JOB_RETENTION_DAYS", "7"))
    log_retention_days: int = int(os.getenv("PAPER_CLEANER_LOG_RETENTION_DAYS", "7"))
    cleanup_interval_minutes: int = int(os.getenv("PAPER_CLEANER_CLEANUP_INTERVAL_MINUTES", "360"))
    default_admin_phone: str = os.getenv("PAPER_CLEANER_DEFAULT_ADMIN_PHONE", "13800000000")
    cookie_secure: bool = _bool_env("PAPER_CLEANER_COOKIE_SECURE", False)
    signup_credits: int = max(0, int(os.getenv("PAPER_CLEANER_SIGNUP_CREDITS", "10")))
    faka_purchase_url: str = os.getenv("PAPER_CLEANER_FAKA_PURCHASE_URL", "").strip()


settings = Settings()
