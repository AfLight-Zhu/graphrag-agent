"""应用配置（从 backend/.env 加载）。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BACKEND_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_ROOT.parent

load_dotenv(BACKEND_ROOT / ".env")

API_VERSION = "1.0.0"
API_HOST = os.getenv("API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("API_PORT", "8780"))
STORAGE_ROOT = Path(os.getenv("STORAGE_ROOT", str(BACKEND_ROOT / "storage"))).resolve()
UPLOADS_ROOT = STORAGE_ROOT / "uploads"
JOBS_ROOT = STORAGE_ROOT / "jobs"
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(200 * 1024 * 1024)))
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")

ALLOWED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".png", ".jpg", ".jpeg", ".jp2", ".webp", ".gif", ".bmp",
    ".html", ".htm",
}

EXTRACTION_CONFIG = BACKEND_ROOT / "config" / "extraction_config.json"

_PLACEHOLDER_KEY_MARKERS = (
    "your_deepseek_api_key",
    "your_openai_api_key",
    "your-api-key",
    "your_mineru_token",
)


def _is_placeholder_secret(value: str | None) -> bool:
    if not value or not value.strip():
        return True
    normalized = value.strip().lower()
    if normalized.startswith("your_"):
        return True
    return normalized in _PLACEHOLDER_KEY_MARKERS


def resolve_llm_api_key() -> str | None:
    """返回首个有效的 LLM API Key（跳过 .env 占位符）。"""
    for name in ("DEEPSEEK_API_KEY", "OPENAI_API_KEY"):
        value = os.getenv(name)
        if value and not _is_placeholder_secret(value):
            return value.strip()
    return None


def resolve_model_version(filename: str, override: str | None = None) -> str:
    if override:
        return override
    ext = Path(filename).suffix.lower()
    if ext in {".html", ".htm"}:
        return "MinerU-HTML"
    return os.getenv("MINERU_MODEL_VERSION", "vlm")


def _venv_python(venv_dir: Path) -> Path:
    if sys.platform == "win32":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def mineru_python() -> Path:
    custom = os.getenv("MINERU_PYTHON")
    if custom:
        return Path(custom)
    return _venv_python(PROJECT_ROOT / "mineru-mvp" / ".venv")


def langextract_python() -> Path:
    custom = os.getenv("LANGEXTRACT_PYTHON")
    if custom:
        return Path(custom)
    return _venv_python(PROJECT_ROOT / "langextract_src" / ".venv")


def mineru_script_dir() -> Path:
    custom = os.getenv("MINERU_SCRIPT_DIR")
    if custom:
        return Path(custom)
    return PROJECT_ROOT / "mineru-mvp"


def health_checks() -> dict[str, bool]:
    return {
        "mineru_token": bool(os.getenv("MINERU_API_TOKEN")),
        "deepseek_api": bool(resolve_llm_api_key()),
        "storage_writable": _check_storage_writable(),
        "mineru_venv": mineru_python().exists(),
        "langextract_venv": langextract_python().exists(),
    }


def _check_storage_writable() -> bool:
    try:
        STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
        test = STORAGE_ROOT / ".write_test"
        test.write_text("ok", encoding="utf-8")
        test.unlink()
        return True
    except OSError:
        return False
