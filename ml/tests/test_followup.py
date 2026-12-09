"""Fix 1 follow-up: each bug found after PR #4 gets a test that failed on main."""
import numpy as np
import pandas as pd

from shortfall_ml.clean import add_merchant
from shortfall_ml.data import daily_balances, daily_net_flow
from shortfall_ml.data.importers import merge_into
from shortfall_ml.data.synth import SynthConfig, generate
from shortfall_ml.eval import run_backtest
from shortfall_ml.forecast.simulate import _block_draws
from shortfall_ml.income import income_profile
from shortfall_ml.recurring import detect_recurring


def _late_opener_set():
    """Synthetic set where every account opens 60 days late (cold start for all)."""
    cfg = SynthConfig(seed=5, n_accounts=20, days=150, scenarios={"cold_start": 1.0})
    t = generate(cfg)
    tx = add_merchant(t["transactions"])
    start = pd.Timestamp(cfg.start_date)
    bal = daily_balances(tx, t["accounts"], start=start, end=start + pd.Timedelta(days=cfg.days - 1))
    net = daily_net_flow(tx, bal.index[0], bal.index[-1])[bal.columns]
    return tx, t["accounts"], bal, net


def test_backtest_skips_forecasts_before_an_account_opens():
    tx, _, bal, net = _late_opener_set()
    bt = run_backtest(tx, bal, net, methods=("repeat_last_week",), min_history_days=28)
    opened = tx.groupby("account_id")["date"].min()
    assert (bt["as_of"] >= bt["account_id"].map(opened)).all()
    every = len(bt["as_of"].unique()) * bal.shape[1]
    assert 0 < len(bt) < every  # some forecasts were dropped, the rest kept


def test_block_draws_never_use_days_before_the_account_opened():
    days = pd.date_range("2026-01-05", periods=56)  # a Monday, 8 whole weeks
    resid = np.zeros((56, 3))
    first = np.array([0, 30, 52])                   # the third opened 4 days ago
    for j, f in enumerate(first):
        resid[f:, j] = np.arange(f, 56) + 1          # day number + 1 once open, 0 before
    dates = pd.date_range(days[-1] + pd.Timedelta(days=1), periods=14)
    out = _block_draws(resid, dates, 500, np.random.default_rng(0), index=days, first=first)
    assert out.shape == (500, 14, 3)
    for j, f in enumerate(first):
        assert (out[:, :, j] >= f + 1).all()        # every drawn day is an open day
    # weekday alignment kept for accounts open at least a week
    drawn_day = out[:, :, 1] - 1
    assert (days[drawn_day.astype(int).ravel()].weekday == np.tile(dates.weekday, 500)).all()


def test_income_profile_has_a_row_when_the_window_holds_no_income():
    tx = pd.DataFrame({"account_id": ["a", "a", "b"],
                       "date": pd.to_datetime(["2026-03-01", "2026-03-02", "2026-03-02"]),
                       "amount": [-20.0, -35.0, 500.0], "description": ["x", "y", "PAY"],
                       "merchant": ["x", "y", "pay"]})
    prof = income_profile(tx, detect_recurring(tx), pd.Timestamp("2026-03-03"))
    assert "a" in prof.index and prof.loc["a", "weekly_mean"] == 0


def _rows(*items):
    return pd.DataFrame([{"account_id": "p01", "date": pd.Timestamp(d), "amount": a, "description": s}
                         for d, a, s in items])


def test_merge_keeps_a_transaction_that_posted_late():
    old = _rows(("2026-06-01", -10.0, "COFFEE"), ("2026-06-05", -40.0, "GROCER"))
    new = _rows(("2026-06-03", -32.0, "LATE POST"), ("2026-06-05", -40.0, "GROCER"),
                ("2026-06-09", 800.0, "PAYROLL"))
    merged = merge_into(old, new)
    assert sorted(merged["description"]) == ["COFFEE", "GROCER", "LATE POST", "PAYROLL"]


def test_merge_does_not_double_count_a_transaction_that_changed_date():
    old = _rows(("2026-06-01", -10.0, "COFFEE"), ("2026-06-03", 1200.0, "PAYROLL"), ("2026-06-06", -5.0, "BUS"))
    new = _rows(("2026-06-04", 1200.0, "PAYROLL"), ("2026-06-06", -5.0, "BUS"))  # pending -> posted a day later
    assert len(merge_into(old, new)) == 3


def test_merge_keeps_true_duplicates_and_does_not_double_count():
    old = _rows(("2026-06-02", -4.5, "BUS"), ("2026-06-02", -4.5, "BUS"))
    new = _rows(("2026-06-02", -4.5, "BUS"), ("2026-06-02", -4.5, "BUS"), ("2026-06-02", -4.5, "BUS"))
    assert len(merge_into(old, new)) == 3   # two already held, one more in the new export
    assert len(merge_into(old, old)) == 2   # re-importing the same export adds nothing


def test_backtest_can_pool_over_a_reference_population():
    tx, _, bal, net = _late_opener_set()
    ref = generate(SynthConfig(seed=99, n_accounts=60, days=150))
    ref_tx = add_merchant(ref["transactions"])
    ref_bal = daily_balances(ref_tx, ref["accounts"], start=ref_tx["date"].min(), end=ref_tx["date"].max())
    a = run_backtest(tx, bal, net, methods=("simulation",), n_sims=100, min_history_days=90)
    b = run_backtest(tx, bal, net, methods=("simulation",), n_sims=100, min_history_days=90,
                     reference=(ref_tx, ref_bal))
    assert len(a) == len(b) > 0
    assert not np.allclose(a["prob_short_14"], b["prob_short_14"])


def test_run_builds_the_reference_population_once_per_date():
    from shortfall_ml.forecast.reference import reference_population
    d = pd.Timestamp("2026-09-30")
    s = pd.Timestamp("2026-07-01")
    assert reference_population(s, d, n_accounts=30) is reference_population(s, d, n_accounts=30)
