"""Settings read from environment variables (Railway sets these)."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    demo_password: str
    session_secret: str
    n_customers: int
    future_days: int
    history_days: int


def _normalize_db_url(url: str) -> str:
    # Railway gives postgres:// or postgresql://; SQLAlchemy with psycopg 3 wants this.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def get_settings() -> Settings:
    return Settings(
        database_url=_normalize_db_url(os.environ.get("DATABASE_URL", "sqlite:///data/demo.db")),
        demo_password=os.environ.get("DEMO_PASSWORD", "demo"),
        session_secret=os.environ.get("SESSION_SECRET", "dev-only-not-secret"),
        n_customers=int(os.environ.get("DEMO_CUSTOMERS", "40")),
        future_days=int(os.environ.get("DEMO_FUTURE_DAYS", "90")),
        history_days=int(os.environ.get("DEMO_HISTORY_DAYS", "120")),
    )
