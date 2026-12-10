"""Stage A step 5: an account's forecast is the same alone, in a batch or in chunks.

60 synthetic accounts, 10 of them late openers, with the same pool, paths and seed.
"""
import numpy as np
import pandas as pd
import pytest

from shortfall_ml.clean import add_merchant
from shortfall_ml.data import daily_balances
from shortfall_ml.data.synth import SynthConfig, generate
from shortfall_ml.forecast.simulate import _block_draws, account_rngs, pool_stats, simulate_forecast
from shortfall_ml.recurring import detect_recurring


@pytest.fixture(scope="module")
def sixty():
    start = pd.Timestamp("2026-06-01")
    steady = generate(SynthConfig(seed=31, n_accounts=50, days=150, scenarios={}))
    late = generate(SynthConfig(seed=32, n_accounts=10, days=150, scenarios={"cold_start": 1.0}))
    late["transactions"] = late["transactions"].assign(account_id=lambda d: "late_" + d["account_id"])
    late["accounts"] = late["accounts"].assign(account_id=lambda d: "late_" + d["account_id"])
    tx = add_merchant(pd.concat([steady["transactions"], late["transactions"]], ignore_index=True))
    accounts = pd.concat([steady["accounts"], late["accounts"]], ignore_index=True)
    bal = daily_balances(tx, accounts, start=start, end=start + pd.Timedelta(days=149))
    opened = tx.groupby("account_id")["date"].min()
    late_ids = [a for a in bal.columns if a.startswith("late_")]
    as_of = opened[late_ids].max() + pd.Timedelta(days=3)               # every late opener open, one for 3 days
    assert len(late_ids) == 10 and (opened[late_ids] > start + pd.Timedelta(days=20)).all()
    assert (opened[late_ids] > as_of - pd.Timedelta(days=56)).all()      # none open for the whole lookback
    pool = pool_stats(tx, as_of)                                         # one pool, passed to every call
    return tx, bal, as_of, pool, late_ids


def _forecast(tx, bal, as_of, pool, ids, scale=None):
    t = tx[tx["account_id"].isin(ids)]
    return simulate_forecast(t[t["date"] <= as_of], bal[ids], as_of, 14, n_sims=200, seed=3,
                             streams=detect_recurring(t[t["date"] <= as_of]), pool=pool, spread_scale=scale)


def _frame(r):
    return {"p10": r.p10, "p50": r.p50, "p90": r.p90, "prob_short_7": r.prob_short_7, "prob_short_14": r.prob_short_14}


@pytest.mark.parametrize("scale", [None, np.linspace(1.0, 1.6, 14)])
def test_batch_equals_chunks_equals_alone(sixty, scale):
    tx, bal, as_of, pool, late_ids = sixty
    ids = list(bal.columns)
    batch = _frame(_forecast(tx, bal, as_of, pool, ids, scale))
    chunks = [_frame(_forecast(tx, bal, as_of, pool, c, scale)) for c in (ids[:17], ids[17:41], ids[41:])]
    for key in batch:
        joined = pd.concat([c[key] for c in chunks])
        pd.testing.assert_series_equal(joined, batch[key]) if isinstance(joined, pd.Series) \
            else pd.testing.assert_frame_equal(joined, batch[key])
    for a in ids[::7] + late_ids:                                       # 9 steady accounts and all 10 late openers
        alone = _frame(_forecast(tx, bal, as_of, pool, [a], scale))
        for key, v in alone.items():
            np.testing.assert_array_equal(np.asarray(v.loc[a]), np.asarray(batch[key].loc[a]), err_msg=f"{a} {key}")


def test_order_of_accounts_does_not_matter(sixty):
    tx, bal, as_of, pool, _ = sixty
    ids = list(bal.columns)
    a = _forecast(tx, bal, as_of, pool, ids)
    b = _forecast(tx, bal, as_of, pool, ids[::-1])
    pd.testing.assert_frame_equal(a.p50, b.p50.loc[ids])
    pd.testing.assert_series_equal(a.prob_short_7, b.prob_short_7.loc[ids])


def test_streams_depend_on_seed_date_and_account():
    d = pd.Timestamp("2026-09-28")
    x = lambda s, day, acct: account_rngs(s, day, [acct])[0][1].random()  # noqa: E731
    base = x(0, d, "acct_0001")
    assert base == x(0, d, "acct_0001")
    assert len({base, x(1, d, "acct_0001"), x(0, d + pd.Timedelta(days=7), "acct_0001"), x(0, d, "acct_0002")}) == 4


def test_a_late_opener_draws_its_open_days_evenly():
    """Finding 11: the old draw moved days before opening forward, so the first open week
    filled 90% of a late opener's simulated days. Now each open week is drawn as often."""
    days = pd.date_range("2026-01-05", periods=56)      # Monday, 8 whole weeks
    first = np.array([0, 28])                            # the second opened 4 weeks ago
    resid = np.tile(np.arange(56.0)[:, None], (1, 2))    # value = row number
    dates = pd.date_range(days[-1] + pd.Timedelta(days=1), periods=14)
    rngs = [g[1] for g in account_rngs(0, days[-1], ["a", "b"])]
    out = _block_draws(resid, dates, 4000, rngs, index=days, first=first)
    week = (out[:, :, 1] - 28) // 7                      # which of its 4 open weeks
    share = np.bincount(week.astype(int).ravel(), minlength=4) / week.size
    assert (out[:, :, 1] >= 28).all()
    assert share.max() < 0.30 and share.min() > 0.20     # about 1 in 4 each
