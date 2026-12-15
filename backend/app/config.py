"""Application configuration loaded from backend/.env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BACKEND_DIR / ".env"


def _reload_env() -> None:
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=True)


_reload_env()


@dataclass(frozen=True)
class Settings:
    """Runtime settings for Daily Brew Support Suite."""

    backend_dir: Path
    llm_provider: str
    llm_api_key: str
    small_model: str
    big_model: str
    usd_inr_rate: float
    today_override: str
    db_path: Path
    eval_call_delay_s: float

    @property
    def today_date(self) -> date:
        return date.fromisoformat(self.today_override)


def get_settings() -> Settings:
    """Return current Settings, reloading backend/.env if present."""
    _reload_env()
    raw_db = os.getenv("DB_PATH", "data/dailybrew.db").strip() or "data/dailybrew.db"
    db_file = Path(raw_db)
    if not db_file.is_absolute():
        db_file = BACKEND_DIR / db_file

    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower() or "gemini"
    default_small = "llama-3.1-8b-instant" if provider == "groq" else "gemini-3.5-flash-lite"
    default_big = "llama-3.3-70b-versatile" if provider == "groq" else "gemini-3.5-flash-lite"

    return Settings(
        backend_dir=BACKEND_DIR,
        llm_provider=provider,
        llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
        small_model=os.getenv("SMALL_MODEL", default_small).strip() or default_small,
        big_model=os.getenv("BIG_MODEL", default_big).strip() or default_big,
        usd_inr_rate=float(os.getenv("USD_INR_RATE", "84.0")),
        today_override=os.getenv("TODAY_OVERRIDE", "2026-11-27").strip() or "2026-11-27",
        db_path=db_file,
        eval_call_delay_s=float(os.getenv("EVAL_CALL_DELAY_S", "2.5")),
    )
