import numpy as np
import pandas as pd
import pytest

from shortfall_ml.clean import add_merchant
from shortfall_ml.data import daily_balances, validate_accounts, validate_transactions
from shortfall_ml.forecast import fit_range_scale, simulate_forecast
from shortfall_ml.forecast.simulate import (_block_draws, _shock_mask, pooled_income_drops,
                                            pooled_shock_stats)

AS_OF = pd.Timestamp("2026-08-31")
ALL = dict(pooled_shocks=True, income_disruption=True, lookback_days=112, recency_half_life=28)
OFF = dict(pooled_shocks=False, income_disruption=False)


@pytest.fixture(scope="module")
def prepared(small_tables):
    tx = add_merchant(validate_transactions(small_tables["transactions"]))
    ac = validate_accounts(small_tables["accounts"])
    return tx, ac, daily_balances(tx, ac)


def _spread(r):
    return float((r.p90 - r.p10).iloc[:, -1].mean())


def test_options_can_be_switched_off(prepared):
    tx, _, bal = prepared
    on = simulate_forecast(tx, bal, AS_OF, n_sims=400, seed=1)
    off = simulate_forecast(tx, bal, AS_OF, n_sims=400, seed=1, **OFF)
    assert _spread(on) > _spread(off)  # the defaults are the wider range


def test_pool_txns_supplies_the_pooled_statistics(prepared):
    tx, _, bal = prepared
    one = tx["account_id"].iloc[0]
    alone = simulate_forecast(tx[tx["account_id"] == one], bal[[one]], AS_OF, n_sims=300, seed=2)
    pooled = simulate_forecast(tx[tx["account_id"] == one], bal[[one]], AS_OF, n_sims=300, seed=2,
                               pool_txns=tx)
    assert not pooled.p10.equals(alone.p10)


def test_spread_scale_stretches_about_the_median(prepared):
    tx, _, bal = prepared
    base = simulate_forecast(tx, bal, AS_OF, n_sims=300, seed=4)
    wide = simulate_forecast(tx, bal, AS_OF, n_sims=300, seed=4, spread_scale=np.full(14, 2.0))
    pd.testing.assert_frame_equal(base.p50, wide.p50)
    assert _spread(wide) == pytest.approx(2 * _spread(base), rel=0.05)


def test_fit_range_scale_never_looks_past_as_of(prepared):
    tx, ac, bal = prepared
    s1 = fit_range_scale(tx, bal, AS_OF, n_past=2, n_sims=100)
    future = tx["date"] > AS_OF
    tx2 = tx.copy()
    tx2.loc[future, "amount"] = tx2.loc[future, "amount"] * 3 - 500
    s2 = fit_range_scale(tx2, daily_balances(tx2, ac), AS_OF, n_past=2, n_sims=100)
    assert s1 is not None and len(s1) == 14
    np.testing.assert_allclose(s1, s2)
    assert ((s1 >= 0.5) & (s1 <= 4.0)).all()


@pytest.mark.parametrize("opts", [dict(pooled_shocks=True), dict(income_disruption=True), ALL])
def test_options_never_look_past_the_forecast_date(prepared, opts):
    tx, ac, bal = prepared
    r1 = simulate_forecast(tx, bal, AS_OF, n_sims=200, seed=3, **opts)
    future = tx["date"] > AS_OF
    tx2 = tx.copy()
    tx2.loc[future, "amount"] = tx2.loc[future, "amount"] * 3 - 500  # wreck everything after as_of
    bal2 = daily_balances(tx2, ac)
    r2 = simulate_forecast(tx2, bal2, AS_OF, n_sims=200, seed=3, **opts)
    pd.testing.assert_frame_equal(r1.p50, r2.p50)
    pd.testing.assert_series_equal(r1.prob_short_14, r2.prob_short_14)


def test_all_options_widen_the_range(prepared):
    tx, _, bal = prepared
    base = simulate_forecast(tx, bal, AS_OF, n_sims=400, seed=5, **OFF)
    wide = simulate_forecast(tx, bal, AS_OF, n_sims=400, seed=5, **ALL)
    assert _spread(wide) > _spread(base)


def test_shock_mask_flags_only_large_one_offs():
    t = pd.DataFrame({"account_id": ["a"] * 6, "amount": [-20.0, -25.0, -30.0, -22.0, -400.0, -120.0]})
    assert _shock_mask(t).tolist() == [False, False, False, False, True, False]  # 120 < $150 floor


def test_pooled_shock_stats_rate_and_sizes():
    days = pd.date_range("2026-06-01", periods=100)
    rows = [("a", d, -20.0) for d in days] + [("b", d, -30.0) for d in days]
    rows += [("a", days[10], -500.0), ("b", days[50], -900.0)]
    t = pd.DataFrame(rows, columns=["account_id", "date", "amount"])
    rate, sizes = pooled_shock_stats(t, n_accounts=2, as_of=days[-1])
    assert sorted(sizes) == [500.0, 900.0]
    assert rate == pytest.approx(2 / (2 * 100))


def test_pooled_income_drops_detects_a_cut():
    days = pd.date_range("2026-01-01", periods=180)
    rows = []
    for j in range(30):
        cut = j < 6  # 6 of 30 accounts lose most of their income for the last 60 days
        for d in days[::7]:
            amt = 100.0 if (cut and d >= days[120]) else 500.0
            rows.append((f"x{j}", d, amt))
    t = pd.DataFrame(rows, columns=["account_id", "date", "amount"])
    share, drops = pooled_income_drops(t, days[-1])
    assert 0 < share < 0.2
    assert (drops < 0.5).all() and drops.min() == pytest.approx(0.2, abs=0.05)


def test_recency_weighting_prefers_recent_weeks():
    idx = pd.date_range("2026-06-01", periods=112)
    resid = np.zeros((112, 1))
    resid[-7:, 0] = -100.0  # only the last week has spending
    dates = pd.date_range(idx[-1] + pd.Timedelta(days=1), periods=7)
    rng = np.random.default_rng(0)
    flat = _block_draws(resid, dates, 4000, rng, index=idx).sum(axis=1).mean()
    rng = np.random.default_rng(0)
    recent = _block_draws(resid, dates, 4000, rng, index=idx, half_life=14).sum(axis=1).mean()
    assert recent < flat  # more paths draw the recent heavy week
