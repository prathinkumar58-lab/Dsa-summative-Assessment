"""Configuration for CampusFind loaded from environment variables."""

from __future__ import annotations

import os
import secrets

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    REVIEWER_PASSWORD = os.environ.get("REVIEWER_PASSWORD", "")
    DB_PATH = os.environ.get(
        "DB_PATH",
        os.path.join(BASE_DIR, "instance", "campusfind.db"),
    )
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    MAX_CONTENT_LENGTH = 1024 * 1024  # 1 MB safety limit
