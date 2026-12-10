"""Seed, refresh, advance_day and compute_metrics on a small SQLite demo (fake data only)."""
from __future__ import annotations

import datetime as dt

import pytest
from sqlalchemy import func, select

from shortfall_demo import jobs, repo
from shortfall_demo.db import alerts, customers, demo_clock, forecasts, model_metrics, recurring, transactions

REAL_TODAY = dt.date(2026, 12, 8)
N, HISTORY, FUTURE = 6, 90, 30


@pytest.fixture(autouse=True)
def small_demo(monkeypatch):
    monkeypatch.setenv("DEMO_CUSTOMERS", str(N))
    monkeypatch.setenv("DEMO_HISTORY_DAYS", str(HISTORY))
    monkeypatch.setenv("DEMO_FUTURE_DAYS", str(FUTURE))
    monkeypatch.setattr(jobs, "_real_today", lambda: REAL_TODAY)


@pytest.fixture
def seeded(engine):
    jobs.seed(engine)
    return engine


def _count(engine, table, *where):
    with engine.connect() as c:
        return c.execute(select(func.count()).select_from(table).where(*where)).scalar()


def _clock(engine):
    with engine.connect() as c:
        return dict(c.execute(select(demo_clock)).mappings().one())


def _snapshot(engine, as_of):
    with engine.connect() as c:
        f = c.execute(select(forecasts.c.customer_id, forecasts.c.date, forecasts.c.p10, forecasts.c.p50,
                             forecasts.c.p90).where(forecasts.c.as_of == as_of)
                      .order_by(forecasts.c.customer_id, forecasts.c.date)).all()
        a = c.execute(select(alerts.c.customer_id, alerts.c.prob_short_14, alerts.c.message)
                      .where(alerts.c.as_of == as_of).order_by(alerts.c.customer_id)).all()
        r = c.execute(select(recurring.c.customer_id, recurring.c.merchant, recurring.c.kind)
                      .where(recurring.c.as_of == as_of)
                      .order_by(recurring.c.customer_id, recurring.c.merchant, recurring.c.kind)).all()
    return f, a, r


def test_seed_sets_clock_and_customers(seeded):
    clock = _clock(seeded)
    assert clock["today"] == REAL_TODAY
    assert clock["last_day"] == REAL_TODAY + dt.timedelta(days=FUTURE)
    assert (clock["last_day"] - clock["first_day"]).days + 1 == HISTORY + FUTURE
    assert (clock["today"] - clock["first_day"]).days + 1 == HISTORY
    assert repo.today(seeded) == REAL_TODAY

    cs = repo.list_customers(seeded)
    assert [c["id"] for c in cs] == [f"c{i:03d}" for i in range(1, N + 1)]
    names = [c["display_name"] for c in cs]
    assert len(set(names)) == N and all(" " in n for n in names)
    assert {c["persona"] for c in cs} <= {"gig", "hourly", "freelance", "two_jobs", "salaried"}
    # Future transactions exist in the table (they are revealed day by day) ...
    assert _count(seeded, transactions, transactions.c.date > REAL_TODAY) > 0
    assert _count(seeded, transactions, transactions.c.merchant.is_(None)) == 0


def test_seed_is_deterministic(engine, tmp_path):
    from shortfall_demo.db import create_all, get_engine
    jobs.seed(engine)
    other = get_engine(f"sqlite:///{tmp_path}/other.db")
    create_all(other)
    jobs.seed(other)
    q = select(customers).order_by(customers.c.id)
    with engine.connect() as a, other.connect() as b:
        assert a.execute(q).all() == b.execute(q).all()
    assert _snapshot(engine, REAL_TODAY) == _snapshot(other, REAL_TODAY)


def test_no_future_transactions_visible(seeded):
    for c in repo.list_customers(seeded):
        txns = repo.visible_transactions(seeded, c["id"], limit=10_000)
        assert txns and max(t["date"] for t in txns) <= REAL_TODAY
        hist = repo.balance_history(seeded, c["id"], days=30)
        assert hist[-1] == (REAL_TODAY, c["balance"])


def test_forecasts_alerts_recurring_for_today(seeded):
    assert _count(seeded, alerts, alerts.c.as_of == REAL_TODAY) == N
    assert _count(seeded, forecasts, forecasts.c.as_of == REAL_TODAY) == N * jobs.HORIZON
    assert _count(seeded, recurring, recurring.c.as_of == REAL_TODAY) > 0
    for c in repo.list_customers(seeded):
        fc = repo.latest_forecast(seeded, c["id"])
        assert [r["date"] for r in fc] == [REAL_TODAY + dt.timedelta(days=i) for i in range(1, jobs.HORIZON + 1)]
        assert all(r["p10"] <= r["p50"] <= r["p90"] for r in fc)
        a = repo.latest_alert(seeded, c["id"])
        assert a["as_of"] == REAL_TODAY and 0 <= a["prob_short_7"] <= a["prob_short_14"] <= 1
        assert a["message"].startswith("Your money forecast")
        assert a["alert"] == (a["prob_short_7"] >= jobs.THRESHOLD)
        for s in repo.recurring_streams(seeded, c["id"]):
            assert s["kind"] in {"income", "bill"} and s["cadence"] in {"weekly", "biweekly", "monthly"}


def test_refresh_is_idempotent(seeded):
    before = _snapshot(seeded, REAL_TODAY)
    jobs.refresh(seeded)
    jobs.refresh(seeded)
    assert _snapshot(seeded, REAL_TODAY) == before


def test_seed_if_empty_and_reseed(seeded):
    n_txns = _count(seeded, transactions)
    assert jobs.seed(seeded, if_empty=True) is None
    assert _count(seeded, transactions) == n_txns
    jobs.seed(seeded)                     # reseed without reset replaces, does not duplicate
    assert _count(seeded, transactions) == n_txns
    assert _count(seeded, customers) == N
    jobs.seed(seeded, reset=True)
    assert _count(seeded, transactions) == n_txns


def test_advance_day(seeded):
    balance_before = repo.get_customer(seeded, "c001")["balance"]
    jobs.advance_day(seeded)
    tomorrow = REAL_TODAY + dt.timedelta(days=1)
    assert repo.today(seeded) == tomorrow
    assert _count(seeded, alerts, alerts.c.as_of == tomorrow) == N
    assert repo.latest_alert(seeded, "c001")["as_of"] == tomorrow
    txns = repo.visible_transactions(seeded, "c001", limit=10_000)
    assert max(t["date"] for t in txns) <= tomorrow
    day_flow = sum(t["amount"] for t in txns if t["date"] == tomorrow)
    assert repo.get_customer(seeded, "c001")["balance"] == pytest.approx(balance_before + day_flow, abs=0.02)
    # Re-running refresh on the new day leaves one set of rows per as_of.
    jobs.refresh(seeded)
    assert _count(seeded, alerts, alerts.c.as_of == tomorrow) == N
    assert _count(seeded, alerts, alerts.c.as_of == REAL_TODAY) == N


def test_advance_day_prunes_old_rows(seeded):
    old = REAL_TODAY - dt.timedelta(days=jobs.KEEP_DAYS + 5)
    with seeded.begin() as c:
        c.execute(alerts.insert().values(customer_id="c001", as_of=old, prob_short_7=0, prob_short_14=0,
                                         alert=False, alert_14=False, message="old"))
    jobs.advance_day(seeded)
    assert _count(seeded, alerts, alerts.c.as_of == old) == 0
    assert _count(seeded, alerts, alerts.c.as_of == REAL_TODAY) == N


def test_advance_day_wraps_near_end_of_data(seeded, monkeypatch):
    clock = _clock(seeded)
    edge = clock["last_day"] - dt.timedelta(days=jobs.WRAP_MARGIN)
    with seeded.begin() as c:
        c.execute(demo_clock.update().values(today=edge))
    jobs.refresh(seeded)
    later = REAL_TODAY + dt.timedelta(days=20)   # real time has moved on since the seed
    monkeypatch.setattr(jobs, "_real_today", lambda: later)
    jobs.advance_day(seeded)
    clock2 = _clock(seeded)
    assert clock2["today"] == later
    assert clock2["last_day"] == later + dt.timedelta(days=FUTURE)
    assert _count(seeded, customers) == N
    assert _count(seeded, alerts) == N and _count(seeded, alerts, alerts.c.as_of == later) == N
    assert repo.metrics(seeded)                  # recomputed after the reset
    for c in repo.list_customers(seeded):
        assert max(t["date"] for t in repo.visible_transactions(seeded, c["id"])) <= later


def test_advance_day_without_clock_seeds(engine):
    jobs.advance_day(engine)
    assert repo.today(engine) == REAL_TODAY
    assert _count(engine, customers) == N


def test_refresh_without_clock_is_noop(engine):
    assert jobs.refresh(engine) is None
    assert jobs.compute_metrics(engine) == {}


def test_compute_metrics(seeded):
    out = jobs.compute_metrics(seeded)
    assert set(out) == {"simulate", "ets", "baseline"}
    stored = repo.metrics(seeded)
    assert stored == out
    for model, vals in stored.items():
        assert {"mae", "coverage_p10_p90", "false_alarms_per_user_month", "n_shortfalls"} <= set(vals)
        assert vals["mae"] >= 0 and 0 <= vals["coverage_p10_p90"] <= 1
    # Running it again replaces the rows rather than adding to them.
    n = _count(seeded, model_metrics)
    jobs.compute_metrics(seeded)
    assert _count(seeded, model_metrics) == n


def test_compute_metrics_skips_short_history(engine, monkeypatch):
    monkeypatch.setenv("DEMO_HISTORY_DAYS", "40")
    jobs.seed(engine)
    assert jobs.compute_metrics(engine) == {}
    assert repo.metrics(engine) == {}


def test_messages_say_how_much_history_they_have(engine, monkeypatch):
    # Stage A decision 6: under 60 days of history, never "on track".
    monkeypatch.setenv("DEMO_HISTORY_DAYS", "40")
    jobs.seed(engine)
    with engine.connect() as c:
        msgs = [m for (m,) in c.execute(select(alerts.c.message)).all()]
    assert len(msgs) == N
    for m in msgs:
        assert "of your history. I need about 60 to learn your bills and pay." in m
        assert "on track" not in m


def test_long_history_messages_do_not_mention_history(seeded):
    with seeded.connect() as c:
        msgs = [m for (m,) in c.execute(select(alerts.c.message)).all()]
    assert msgs and not any("of your history" in m for m in msgs)


def test_names_are_unique_beyond_the_pair_list():
    from shortfall_demo.names import FIRST_NAMES, LAST_NAMES, make_names
    n = len(FIRST_NAMES) * len(LAST_NAMES) + 50
    names = make_names(n, seed=1)
    assert len(names) == n == len(set(names))
    assert make_names(10, seed=1) == make_names(10, seed=1)


def test_seed_writes_model_metrics(seeded):
    from shortfall_demo import repo
    assert repo.metrics(seeded), "ops view would be empty right after a seed"
