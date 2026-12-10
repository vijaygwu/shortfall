"""Read queries used by the web app. Every query respects the demo clock."""
from __future__ import annotations

import datetime as dt
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.engine import Engine

from .db import alerts, customers, demo_clock, forecasts, model_metrics, recurring, transactions


def today(engine: Engine) -> dt.date | None:
    with engine.connect() as c:
        return c.execute(select(demo_clock.c.today).where(demo_clock.c.id == 1)).scalar()


def clock_state(engine: Engine) -> dict[str, Any] | None:
    """The demo clock row (today, first_day, last_day, updated_at), or None before seeding."""
    with engine.connect() as c:
        r = c.execute(select(demo_clock).where(demo_clock.c.id == 1)).mappings().first()
        return dict(r) if r else None


def list_customers(engine: Engine) -> list[dict[str, Any]]:
    """Customers with current balance and latest alert, for the picker."""
    t = today(engine)
    with engine.connect() as c:
        rows = c.execute(select(customers).order_by(customers.c.id)).mappings().all()
        out = []
        for r in rows:
            d = dict(r)
            d["balance"] = _balance(c, r["id"], r["opening_balance"], t)
            a = _latest_alert(c, r["id"], t)
            d["alert"] = bool(a and a["alert"])  # the one rule: the 7-day chance (Stage A, decision 3b)
            d["prob_short_14"] = a["prob_short_14"] if a else None
            out.append(d)
        return out


def get_customer(engine: Engine, customer_id: str) -> dict[str, Any] | None:
    t = today(engine)
    with engine.connect() as c:
        r = c.execute(select(customers).where(customers.c.id == customer_id)).mappings().first()
        if r is None:
            return None
        d = dict(r)
        d["balance"] = _balance(c, customer_id, r["opening_balance"], t)
        return d


def visible_transactions(engine: Engine, customer_id: str, limit: int = 50) -> list[dict[str, Any]]:
    t = today(engine)
    with engine.connect() as c:
        q = (select(transactions)
             .where(transactions.c.customer_id == customer_id, transactions.c.date <= t)
             .order_by(transactions.c.date.desc(), transactions.c.id.desc())
             .limit(limit))
        return [dict(r) for r in c.execute(q).mappings()]


def balance_history(engine: Engine, customer_id: str, days: int = 60) -> list[tuple[dt.date, float]]:
    """End-of-day balance for the last `days` days up to today."""
    t = today(engine)
    if t is None:
        return []
    start = t - dt.timedelta(days=days - 1)
    with engine.connect() as c:
        opening = c.execute(select(customers.c.opening_balance)
                            .where(customers.c.id == customer_id)).scalar() or 0.0
        before = c.execute(select(func.coalesce(func.sum(transactions.c.amount), 0.0))
                           .where(transactions.c.customer_id == customer_id,
                                  transactions.c.date < start)).scalar()
        daily = dict(c.execute(select(transactions.c.date, func.sum(transactions.c.amount))
                               .where(transactions.c.customer_id == customer_id,
                                      transactions.c.date >= start, transactions.c.date <= t)
                               .group_by(transactions.c.date)).all())
    bal = opening + before
    out = []
    for i in range(days):
        d = start + dt.timedelta(days=i)
        bal += daily.get(d, 0.0)
        out.append((d, round(bal, 2)))
    return out


def latest_forecast(engine: Engine, customer_id: str) -> list[dict[str, Any]]:
    """Forecast rows (date, p10, p50, p90) from the latest as_of <= today."""
    t = today(engine)
    with engine.connect() as c:
        as_of = c.execute(select(func.max(forecasts.c.as_of))
                          .where(forecasts.c.customer_id == customer_id, forecasts.c.as_of <= t)).scalar()
        if as_of is None:
            return []
        q = (select(forecasts.c.date, forecasts.c.p10, forecasts.c.p50, forecasts.c.p90)
             .where(forecasts.c.customer_id == customer_id, forecasts.c.as_of == as_of)
             .order_by(forecasts.c.date))
        return [dict(r) for r in c.execute(q).mappings()]


def latest_alert(engine: Engine, customer_id: str) -> dict[str, Any] | None:
    t = today(engine)
    with engine.connect() as c:
        return _latest_alert(c, customer_id, t)


def recurring_streams(engine: Engine, customer_id: str) -> list[dict[str, Any]]:
    t = today(engine)
    with engine.connect() as c:
        as_of = c.execute(select(func.max(recurring.c.as_of))
                          .where(recurring.c.customer_id == customer_id, recurring.c.as_of <= t)).scalar()
        if as_of is None:
            return []
        q = (select(recurring).where(recurring.c.customer_id == customer_id, recurring.c.as_of == as_of)
             .order_by(recurring.c.kind, recurring.c.next_date))
        return [dict(r) for r in c.execute(q).mappings()]


def metrics(engine: Engine) -> dict[str, dict[str, float]]:
    """{model: {metric: value}} for the ops view."""
    with engine.connect() as c:
        out: dict[str, dict[str, float]] = {}
        for r in c.execute(select(model_metrics)).mappings():
            out.setdefault(r["model"], {})[r["metric"]] = r["value"]
        return out


def _balance(c, customer_id: str, opening: float, t: dt.date | None) -> float:
    if t is None:
        return round(opening, 2)
    s = c.execute(select(func.coalesce(func.sum(transactions.c.amount), 0.0))
                  .where(transactions.c.customer_id == customer_id, transactions.c.date <= t)).scalar()
    return round(opening + s, 2)


def _latest_alert(c, customer_id: str, t: dt.date | None) -> dict[str, Any] | None:
    if t is None:
        return None
    q = (select(alerts).where(alerts.c.customer_id == customer_id, alerts.c.as_of <= t)
         .order_by(alerts.c.as_of.desc()).limit(1))
    r = c.execute(q).mappings().first()
    return dict(r) if r else None
