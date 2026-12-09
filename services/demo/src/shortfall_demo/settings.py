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


DEV_DEFAULTS = {"DEMO_PASSWORD": "demo", "SESSION_SECRET": "dev-only-not-secret"}


class UnsafeSettings(RuntimeError):
    """Raised on Railway when a secret is missing or still a local development default."""


def on_railway() -> bool:
    return bool(os.environ.get("RAILWAY_ENVIRONMENT") or os.environ.get("RAILWAY_ENVIRONMENT_NAME"))


def check_deploy_secrets() -> None:
    """Refuse to run on Railway with a missing or default password or session secret."""
    if not on_railway():
        return
    bad = [k for k, dev in DEV_DEFAULTS.items() if os.environ.get(k, "") in ("", dev)]
    secret = os.environ.get("SESSION_SECRET", "")
    if "SESSION_SECRET" not in bad and len(secret) < 32:
        bad.append("SESSION_SECRET (shorter than 32 characters)")
    if bad:
        raise UnsafeSettings("On Railway, set these variables to real values: " + ", ".join(bad))


def get_settings() -> Settings:
    check_deploy_secrets()
    return Settings(
        database_url=_normalize_db_url(os.environ.get("DATABASE_URL", "sqlite:///data/demo.db")),
        demo_password=os.environ.get("DEMO_PASSWORD", DEV_DEFAULTS["DEMO_PASSWORD"]),
        session_secret=os.environ.get("SESSION_SECRET", DEV_DEFAULTS["SESSION_SECRET"]),
        n_customers=int(os.environ.get("DEMO_CUSTOMERS", "40")),
        future_days=int(os.environ.get("DEMO_FUTURE_DAYS", "90")),
        history_days=int(os.environ.get("DEMO_HISTORY_DAYS", "120")),
    )
