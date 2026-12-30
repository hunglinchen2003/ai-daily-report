"""系統設定載入模組。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_ROOT / "docs"
DATA_DIR = DOCS_DIR / "data"
LOGS_DIR = PROJECT_ROOT / "logs"

load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    ollama_base_url: str
    ollama_model: str
    ollama_timeout: int
    telegram_bot_token: str
    telegram_chat_id: str
    github_token: str
    git_branch: str
    github_pages_url: str
    github_lookback_days: int
    github_top_n: int
    news_top_n: int


def get_settings() -> Settings:
    return Settings(
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "qwen3:30b").strip(),
        ollama_timeout=int(os.getenv("OLLAMA_TIMEOUT", "300")),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", "").strip(),
        github_token=os.getenv("GITHUB_TOKEN", "").strip(),
        git_branch=os.getenv("GIT_BRANCH", "main").strip() or "main",
        github_pages_url=os.getenv("GITHUB_PAGES_URL", "").strip().rstrip("/"),
        github_lookback_days=int(os.getenv("GITHUB_LOOKBACK_DAYS", "7")),
        github_top_n=int(os.getenv("GITHUB_TOP_N", "8")),
        news_top_n=int(os.getenv("NEWS_TOP_N", "12")),
    )
