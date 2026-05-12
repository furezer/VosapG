from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent


@dataclass(slots=True)
class Settings:
    bot_token: str
    admin_id: int
    db_path: Path
    spam_limit: int = 5
    spam_window_seconds: int = 30
    spam_mute_seconds: int = 60


def load_settings() -> Settings:
    load_dotenv(BASE_DIR / ".env")

    bot_token = os.getenv("BOT_TOKEN", "").strip()
    admin_id_raw = os.getenv("ADMIN_ID", "").strip()
    db_path_raw = os.getenv("DB_PATH", "database/support_bot.sqlite3").strip()
    spam_limit = int(os.getenv("SPAM_LIMIT", "5"))
    spam_window_seconds = int(os.getenv("SPAM_WINDOW_SECONDS", "30"))
    spam_mute_seconds = int(os.getenv("SPAM_MUTE_SECONDS", "60"))

    if not bot_token:
        raise ValueError("BOT_TOKEN is not configured in .env")

    if not admin_id_raw.isdigit():
        raise ValueError("ADMIN_ID must be a valid integer in .env")

    db_path = Path(db_path_raw)
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path

    return Settings(
        bot_token=bot_token,
        admin_id=int(admin_id_raw),
        db_path=db_path,
        spam_limit=spam_limit,
        spam_window_seconds=spam_window_seconds,
        spam_mute_seconds=spam_mute_seconds,
    )
