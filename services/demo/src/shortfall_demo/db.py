"""Database schema (SQLAlchemy Core). Postgres on Railway, SQLite locally and in tests.

All demo transactions are generated up front, including future ones. The demo clock
decides which are visible: a transaction is visible when date <= demo_clock.today.
Tables are created with create_all; the demo can be wiped and reseeded at any time.
"""
from __future__ import annotations

from sqlalchemy import (
    Boolean, Column, Date, DateTime, Float, Index, Integer, MetaData, String, Table, Text,
    create_engine, func,
)
from sqlalchemy.engine import Engine

from .settings import get_settings

metadata = MetaData()

customers = Table(
    "customers", metadata,
    Column("id", String(16), primary_key=True),          # "c001"
    Column("display_name", String(80), nullable=False),  # made-up name
    Column("persona", String(32), nullable=False),       # gig, hourly, freelance, two_jobs, salaried
    Column("opening_balance", Float, nullable=False),    # balance before the first transaction
)

transactions = Table(
    "transactions", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("customer_id", String(16), nullable=False, index=True),
    Column("date", Date, nullable=False, index=True),
    Column("amount", Float, nullable=False),             # + money in, - money out
    Column("description", Text, nullable=False),
    Column("merchant", Text, nullable=True),             # normalized merchant name
    # Most reads are "one customer's transactions up to today".
    Index("ix_transactions_customer_date", "customer_id", "date"),
)

demo_clock = Table(
    "demo_clock", metadata,
    Column("id", Integer, primary_key=True),             # always 1
    Column("today", Date, nullable=False),
    Column("first_day", Date, nullable=False),           # first generated date
    Column("last_day", Date, nullable=False),            # last generated date
    Column("updated_at", DateTime, server_default=func.now()),
)

forecasts = Table(
    "forecasts", metadata,
    Column("customer_id", String(16), primary_key=True),
    Column("as_of", Date, primary_key=True),
    Column("date", Date, primary_key=True),
    Column("p10", Float, nullable=False),
    Column("p50", Float, nullable=False),
    Column("p90", Float, nullable=False),
)

alerts = Table(
    "alerts", metadata,
    Column("customer_id", String(16), primary_key=True),
    Column("as_of", Date, primary_key=True),
    Column("prob_short_7", Float, nullable=False),
    Column("prob_short_14", Float, nullable=False),
    Column("alert", Boolean, nullable=False),            # 7-day alert at the threshold
    Column("alert_14", Boolean, nullable=False),
    Column("low_point_p50", Float, nullable=True),
    Column("low_point_p10", Float, nullable=True),
    Column("low_date", Date, nullable=True),
    Column("message", Text, nullable=False),             # weekly_message() text
)

recurring = Table(
    "recurring", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("customer_id", String(16), nullable=False, index=True),
    Column("as_of", Date, nullable=False),
    Column("merchant", Text, nullable=False),
    Column("kind", String(16), nullable=False),          # "income" or "bill"
    Column("cadence", String(16), nullable=False),       # weekly, biweekly, monthly
    Column("typical_amount", Float, nullable=False),
    Column("next_date", Date, nullable=True),
)

model_metrics = Table(
    "model_metrics", metadata,
    Column("model", String(32), primary_key=True),       # simulate, ets, baseline
    Column("metric", String(64), primary_key=True),      # e.g. mae, recall_7, false_alarms_per_user_month, coverage_p10_p90
    Column("value", Float, nullable=False),
    Column("computed_at", DateTime, server_default=func.now()),
)


def get_engine(url: str | None = None) -> Engine:
    url = url or get_settings().database_url
    if url.startswith("sqlite:///") and not url.startswith("sqlite:///:memory:"):
        from pathlib import Path
        Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    return create_engine(url, future=True)


def create_all(engine: Engine) -> None:
    metadata.create_all(engine)


def drop_all(engine: Engine) -> None:
    metadata.drop_all(engine)
