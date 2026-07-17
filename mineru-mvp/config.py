"""MinerU MVP 配置，从 .env 加载环境变量。"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

MINERU_API_TOKEN = os.getenv("MINERU_API_TOKEN", "").strip()
MINERU_BASE_URL = os.getenv("MINERU_BASE_URL", "https://mineru.net").rstrip("/")
MINERU_MODEL_VERSION = os.getenv("MINERU_MODEL_VERSION", "vlm")
MINERU_DEFAULT_LANGUAGE = os.getenv("MINERU_DEFAULT_LANGUAGE", "ch")
MINERU_POLL_INTERVAL_SEC = int(os.getenv("MINERU_POLL_INTERVAL_SEC", "3"))
MINERU_POLL_TIMEOUT_SEC = int(os.getenv("MINERU_POLL_TIMEOUT_SEC", "300"))

DEFAULT_INPUT_PDF = BASE_DIR / "samples" / "sample.pdf"
DEFAULT_OUTPUT_DIR = BASE_DIR / "output"


def validate_config() -> None:
    if not MINERU_API_TOKEN:
        raise ValueError("MINERU_API_TOKEN 未配置，请在 .env 中填写 API Token。")
