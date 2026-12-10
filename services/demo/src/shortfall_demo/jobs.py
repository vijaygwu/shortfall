"""Jobs that fill and update the demo database: seed, refresh, advance_day, compute_metrics.

DEMO ONLY: every customer, transaction and dollar here is synthetic.

How the demo works
------------------
``seed`` generates ``history_days + future_days`` days of transactions per customer with
the Stage A synthetic generator, ending ``future_days`` after the real current date. The
demo clock's ``today`` starts at the real date, so ``history_days`` of data (today
included) are visible and the rest is the "future". ``advance_day`` moves the clock one
day forward, which reveals one more day of transactions, then refreshes forecasts.

``refresh`` runs the Stage A pipeline per customer on visible data only (date <= today):
recurring detection, the simulation forecast (14 days), the shortfall alert at 0.5 and
the weekly message, and stores them under ``as_of = today``.

All SQL goes through SQLAlchemy Core so the same code runs on SQLite and Postgres.
"""
from __future__ import annotations

import datetime as dt
import math
import time
import zlib
from typing import Any, Iterable

import pandas as pd
from sqlalchemy import delete, func, select, update
from sqlalchemy.engine import Connection, Engine

from shortfall_ml.clean import add_merchant
from shortfall_ml.data import daily_balances, daily_net_flow
from shortfall_ml.data.synth import SynthConfig, generate
from shortfall_ml.eval import alert_metrics, run_backtest
from shortfall_ml.forecast import fit_range_scale, simulate_forecast
from shortfall_ml.messages import weekly_message
from shortfall_ml.recurring import detect_recurring
from shortfall_ml.risk import DEFAULT_THRESHOLD
from shortfall_ml.risk import alerts as make_alerts

from .db import (
    alerts, create_all, customers, demo_clock, drop_all, forecasts, model_metrics, recurring,
    transactions,
)
from .names import make_names
from .settings import get_settings

SYNTH_SEED = 42           # same customers every time the demo is (re)seeded
HORIZON = 14              # forecast days
N_SIMS = 500              # simulation paths per customer
THRESHOLD = DEFAULT_THRESHOLD  # the one alert threshold, shared with run.py and the reports
WRAP_MARGIN = HORIZON     # reseed once fewer than this many future days remain
KEEP_DAYS = 30            # forecasts/alerts/recurring older than this are pruned

# compute_metrics bounds (the backtest refits ETS per account per origin).
METRICS_MAX_CUSTOMERS = 40
METRICS_MAX_ORIGINS = 8
METRICS_MIN_HISTORY = 60
METRICS_N_SIMS = 300
MODEL_NAMES = {"simulation": "simulate", "ets": "ets", "repeat_last_week": "baseline"}

INSERT_CHUNK = 5000


def _log(msg: str) -> None:
    print(f"[shortfall-demo] {msg}", flush=True)


def _real_today() -> dt.date:
    """The real current date (a function so tests can pin it)."""
    return dt.date.today()


# --------------------------------------------------------------------------- helpers

def _insert(conn: Connection, table, rows: list[dict[str, Any]]) -> None:
    for i in range(0, len(rows), INSERT_CHUNK):
        conn.execute(table.insert(), rows[i:i + INSERT_CHUNK])


def _clock(conn: Connection) -> dict[str, Any] | None:
    r = conn.execute(select(demo_clock).where(demo_clock.c.id == 1)).mappings().first()
    return dict(r) if r else None


def _has_customers(engine: Engine) -> bool:
    with engine.connect() as c:
        return c.execute(select(func.count()).select_from(customers)).scalar() > 0


def _customer_seed(customer_id: str) -> int:
    """Stable per-customer seed (Python's hash() is salted per process; crc32 is not)."""
    return zlib.crc32(customer_id.encode())


def _date(x) -> dt.date | None:
    if x is None or pd.isna(x):
        return None
    return pd.Timestamp(x).date()


def _load_visible(conn: Connection, today: dt.date,
                  customer_ids: Iterable[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Visible transactions (date <= today) and the accounts table, in shortfall_ml's shape."""
    cq = select(customers.c.id, customers.c.persona, customers.c.opening_balance).order_by(customers.c.id)
    tq = (select(transactions.c.customer_id, transactions.c.date, transactions.c.amount,
                 transactions.c.description, transactions.c.merchant)
          .where(transactions.c.date <= today)
          .order_by(transactions.c.customer_id, transactions.c.date, transactions.c.id))
    if customer_ids is not None:
        ids = list(customer_ids)
        cq = cq.where(customers.c.id.in_(ids))
        tq = tq.where(transactions.c.customer_id.in_(ids))
    accounts = pd.DataFrame(conn.execute(cq).all(), columns=["account_id", "persona", "opening_balance"])
    txns = pd.DataFrame(conn.execute(tq).all(),
                        columns=["account_id", "date", "amount", "description", "merchant"])
    txns["date"] = pd.to_datetime(txns["date"])
    txns["amount"] = txns["amount"].astype(float)
    accounts["opening_balance"] = accounts["opening_balance"].astype(float)
    return txns, accounts


# --------------------------------------------------------------------------- seed

def seed(engine: Engine, reset: bool = False, if_empty: bool = False) -> dict[str, Any] | None:
    """Generate the demo customers and their transactions, set the clock, refresh the
    forecasts, and compute the model metrics so the ops view is never empty after a seed.

    reset     drop and recreate every table first
    if_empty  do nothing if customers already exist
    Without reset, existing demo rows are deleted and replaced.
    """
    if reset:
        drop_all(engine)
    create_all(engine)
    if if_empty and _has_customers(engine):
        _log("seed: customers already exist; skipping (--if-empty)")
        return None

    t0 = time.perf_counter()
    s = get_settings()
    today = _real_today()
    n_days = s.history_days + s.future_days
    first_day = today - dt.timedelta(days=s.history_days - 1)
    last_day = first_day + dt.timedelta(days=n_days - 1)       # = today + future_days

    cfg = SynthConfig(seed=SYNTH_SEED, n_accounts=s.n_customers, start_date=first_day.isoformat(),
                      days=n_days, spend_ratio_low=0.75, spend_ratio_high=1.02)  # as ml/configs/synth.yaml
    tables = generate(cfg)
    acct = tables["accounts"]
    ids = {a: f"c{i + 1:03d}" for i, a in enumerate(acct["account_id"])}
    names = make_names(len(acct), seed=SYNTH_SEED)

    cust_rows = [{"id": ids[r.account_id], "display_name": names[i], "persona": str(r.persona),
                  "opening_balance": float(r.opening_balance)}
                 for i, r in enumerate(acct.itertuples(index=False))]
    tx = add_merchant(tables["transactions"])
    txn_rows = [{"customer_id": ids[a], "date": d.date(), "amount": float(amt),
                 "description": desc, "merchant": m}
                for a, d, amt, desc, m in zip(tx["account_id"], tx["date"], tx["amount"],
                                               tx["description"], tx["merchant"])]

    with engine.begin() as c:
        for table in (recurring, alerts, forecasts, transactions, customers, demo_clock):
            c.execute(delete(table))
        _insert(c, customers, cust_rows)
        _insert(c, transactions, txn_rows)
        c.execute(demo_clock.insert().values(id=1, today=today, first_day=first_day, last_day=last_day))
    t_seed = time.perf_counter() - t0
    _log(f"seed: {len(cust_rows)} customers, {len(txn_rows):,} transactions, "
         f"{first_day} .. {last_day}, today {today} ({t_seed:.1f}s)")
    out = refresh(engine)
    compute_metrics(engine)  # about 1.5s for 40 customers
    return {"customers": len(cust_rows), "transactions": len(txn_rows), "today": today,
            "first_day": first_day, "last_day": last_day, "seconds": t_seed, "refresh": out}


# --------------------------------------------------------------------------- refresh

def refresh(engine: Engine) -> dict[str, Any] | None:
    """Forecast, alert, message and recurring streams for every customer as of today.

    Rows for ``as_of = today`` are replaced, so running it twice gives the same result.
    """
    t0 = time.perf_counter()
    with engine.connect() as c:
        clock = _clock(c)
        if clock is None:
            _log("refresh: no demo clock; run seed first")
            return None
        today, first_day = clock["today"], clock["first_day"]
        txns, accounts = _load_visible(c, today)
    as_of = pd.Timestamp(today)

    balances = daily_balances(txns, accounts, start=pd.Timestamp(first_day), end=as_of)
    streams = detect_recurring(txns, as_of=as_of)
    by_acct_txns = dict(tuple(txns.groupby("account_id", sort=False)))
    by_acct_streams = dict(tuple(streams.groupby("account_id", sort=False)))
    empty_streams = streams.iloc[0:0]
    # One range calibration for everyone, fitted on past dates whose outcomes are visible.
    scale = fit_range_scale(txns, balances, as_of)

    f_rows, a_rows, r_rows = [], [], []
    for cid in accounts["account_id"]:
        tx = by_acct_txns.get(cid)
        if tx is None or tx.empty:
            continue
        st = by_acct_streams.get(cid, empty_streams)
        result = simulate_forecast(tx, balances[[cid]], as_of, horizon=HORIZON, n_sims=N_SIMS,
                                   seed=_customer_seed(cid), streams=st, pool_txns=txns,
                                   spread_scale=scale)
        row = make_alerts(result, threshold=THRESHOLD).loc[cid]
        # Days from the customer's first transaction to today, both included, as run.py
        # counts them. Under 60 (DEMO_HISTORY_DAYS can be set that low) the message says so.
        msg = weekly_message(cid, result, row, st, history_days=(as_of - tx["date"].min()).days + 1,
                             balance_today=float(balances[cid].iloc[-1]))
        for d in result.dates:
            f_rows.append({"customer_id": cid, "as_of": today, "date": d.date(),
                           "p10": round(float(result.p10.loc[cid, d]), 2),
                           "p50": round(float(result.p50.loc[cid, d]), 2),
                           "p90": round(float(result.p90.loc[cid, d]), 2)})
        a_rows.append({"customer_id": cid, "as_of": today,
                       "prob_short_7": float(result.prob_short_7[cid]),
                       "prob_short_14": float(result.prob_short_14[cid]),
                       "alert": bool(row["alert"]), "alert_14": bool(row["alert_14"]),
                       "low_point_p50": float(row["low_point_p50"]),
                       "low_point_p10": float(row["low_point_p10"]),
                       "low_date": _date(row["low_date"]), "message": msg})
        for s in st.itertuples(index=False):
            r_rows.append({"customer_id": cid, "as_of": today, "merchant": s.merchant, "kind": s.kind,
                           "cadence": s.cadence, "typical_amount": float(s.typical_amount),
                           "next_date": _date(s.next_date)})

    with engine.begin() as c:
        for table in (forecasts, alerts, recurring):
            c.execute(delete(table).where(table.c.as_of == today))
        _insert(c, forecasts, f_rows)
        _insert(c, alerts, a_rows)
        _insert(c, recurring, r_rows)
    secs = time.perf_counter() - t0
    n_alerts = sum(r["alert"] for r in a_rows)  # 7-day chance only (decision 3b)
    _log(f"refresh: {len(a_rows)} customers as of {today}, {n_alerts} alerts, "
         f"{len(r_rows)} recurring streams ({secs:.1f}s)")
    return {"as_of": today, "customers": len(a_rows), "alerts": n_alerts, "seconds": secs}


# --------------------------------------------------------------------------- advance_day

def advance_day(engine: Engine) -> dict[str, Any] | None:
    """Move the demo clock one day forward and refresh.

    If fewer than ``WRAP_MARGIN`` future days would remain, the demo is reseeded from
    scratch (clock back to the real date) so there is always future data to forecast
    against; model metrics are recomputed after the reseed. Rows older than
    ``KEEP_DAYS`` are pruned.
    """
    create_all(engine)
    with engine.connect() as c:
        clock = _clock(c)
    if clock is None:
        _log("advance_day: no demo clock; seeding")
        return seed(engine)
    new_today = clock["today"] + dt.timedelta(days=1)
    if new_today > clock["last_day"] - dt.timedelta(days=WRAP_MARGIN):
        _log(f"advance_day: {new_today} is within {WRAP_MARGIN} days of the end of the data; reseeding")
        return seed(engine, reset=True)  # seed recomputes model metrics too

    with engine.begin() as c:
        c.execute(update(demo_clock).where(demo_clock.c.id == 1)
                  .values(today=new_today, updated_at=func.now()))
    out = refresh(engine)
    cutoff = new_today - dt.timedelta(days=KEEP_DAYS)
    with engine.begin() as c:
        for table in (forecasts, alerts, recurring):
            c.execute(delete(table).where(table.c.as_of < cutoff))
    _log(f"advance_day: today is now {new_today}")
    return out


# --------------------------------------------------------------------------- compute_metrics

def compute_metrics(engine: Engine) -> dict[str, dict[str, float]]:
    """Backtest the three models on visible history and store the results in model_metrics.

    Bounded for runtime: at most ``METRICS_MAX_CUSTOMERS`` customers (the first by id) and
    ``METRICS_MAX_ORIGINS`` forecast dates spread over the visible history (each needs
    ``METRICS_MIN_HISTORY`` days before it and 14 days of actuals after it), with
    ``METRICS_N_SIMS`` simulation paths. Shortfall metrics use the 7-day window at the
    demo's alert threshold. A metric that is undefined (e.g. recall with no shortfalls)
    is not written.
    """
    t0 = time.perf_counter()
    with engine.connect() as c:
        clock = _clock(c)
        if clock is None:
            _log("compute_metrics: no demo clock; run seed first")
            return {}
        ids = c.execute(select(customers.c.id).order_by(customers.c.id)
                        .limit(METRICS_MAX_CUSTOMERS)).scalars().all()
        txns, accounts = _load_visible(c, clock["today"], ids)
    start, end = pd.Timestamp(clock["first_day"]), pd.Timestamp(clock["today"])
    balances = daily_balances(txns, accounts, start=start, end=end)
    net = daily_net_flow(txns, start, end).reindex(columns=balances.columns, fill_value=0.0)

    span = len(balances) - METRICS_MIN_HISTORY - HORIZON + 1   # days on which an origin can sit
    if span < 1:
        _log(f"compute_metrics: only {len(balances)} days visible; need "
             f"{METRICS_MIN_HISTORY + HORIZON}. Skipping.")
        return {}
    step = max(7, math.ceil(span / METRICS_MAX_ORIGINS))
    bt = run_backtest(txns, balances, net, methods=tuple(MODEL_NAMES), horizon=HORIZON,
                      step_days=step, min_history_days=METRICS_MIN_HISTORY, n_sims=METRICS_N_SIMS)

    out: dict[str, dict[str, float]] = {}
    for method, name in MODEL_NAMES.items():
        sub = bt[bt["method"] == method]
        am = alert_metrics(sub, THRESHOLD, window=7)
        vals = {"mae": float(sub["mae"].mean()),
                "recall_7": float(am["recall"]),
                "false_alarms_per_user_month": float(am["false_alarms_per_user_month"]),
                "coverage_p10_p90": float(sub["coverage"].mean()),
                "n_shortfalls": float(am["shortfalls"])}
        out[name] = {k: round(v, 4) for k, v in vals.items() if not math.isnan(v)}

    rows = [{"model": m, "metric": k, "value": v} for m, d in out.items() for k, v in d.items()]
    with engine.begin() as c:
        c.execute(delete(model_metrics))
        _insert(c, model_metrics, rows)
    secs = time.perf_counter() - t0
    n_origins = bt["as_of"].nunique()
    _log(f"compute_metrics: {len(ids)} customers x {n_origins} forecast dates (every {step} days), "
         f"{len(rows)} metric rows ({secs:.1f}s)")
    return out


__all__ = ["advance_day", "compute_metrics", "refresh", "seed"]
