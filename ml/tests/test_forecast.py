import numpy as np
import pandas as pd
import pytest

from shortfall_ml.clean import add_merchant
from shortfall_ml.data import daily_balances, daily_net_flow, validate_accounts, validate_transactions
from shortfall_ml.forecast import ets_forecast, repeat_last_week, simulate_forecast
from shortfall_ml.income import income_profile
from shortfall_ml.recurring import detect_recurring

AS_OF = pd.Timestamp("2026-08-31")


@pytest.fixture(scope="module")
def prepared(small_tables):
    tx = add_merchant(validate_transactions(small_tables["transactions"]))
    ac = validate_accounts(small_tables["accounts"])
    bal = daily_balances(tx, ac)
    net = daily_net_flow(tx, bal.index[0], bal.index[-1])[bal.columns]
    return tx, ac, bal, net


def _toy():
    """One account: $1,000 opening, rent of $900 on the 1st, nothing else."""
    rows = [("a", f"2026-0{m}-01", -900.0, "RENT PAYMENT") for m in range(6, 10)]
    rows += [("a", f"2026-0{m}-15", 900.0, "ACME PAYROLL") for m in range(6, 10)]
    tx = add_merchant(validate_transactions(pd.DataFrame(rows, columns=["account_id", "date", "amount", "description"])))
    ac = validate_accounts(pd.DataFrame({"account_id": ["a"], "opening_balance": [1000.0]}))
    bal = daily_balances(tx, ac, end="2026-09-20")
    return tx, ac, bal


def test_baseline_repeats_last_week():
    days = pd.date_range("2026-08-01", "2026-08-31")
    net = pd.DataFrame({"a": np.where(days.weekday == 0, -70.0, 0.0)}, index=days)  # -$70 every Monday
    bal = net.cumsum() + 500
    r = repeat_last_week(net, bal, AS_OF, horizon=14)
    assert r.p50.loc["a"].iloc[-1] == pytest.approx(bal["a"].iloc[-1] - 140)


def test_simulation_is_exact_when_everything_is_scheduled():
    tx, _, bal = _toy()
    r = simulate_forecast(tx, bal, pd.Timestamp("2026-08-20"), horizon=14, n_sims=50)
    # Balance on 2026-08-20 is 1000 (rent and pay cancel); rent of $900 lands on 2026-09-01.
    assert r.p50.loc["a", pd.Timestamp("2026-09-01")] == pytest.approx(100.0)
    assert r.p10.loc["a"].equals(r.p90.loc["a"])
    assert r.prob_short_14["a"] == 0.0


def test_simulation_flags_a_certain_shortfall():
    tx, ac, _ = _toy()
    ac = ac.assign(opening_balance=500.0)
    bal = daily_balances(tx, ac, end="2026-09-20")
    r = simulate_forecast(tx, bal, pd.Timestamp("2026-08-20"), horizon=14, n_sims=50)
    assert r.prob_short_14["a"] == 1.0 and r.prob_short_7["a"] == 0.0


def test_forecasts_do_not_see_the_future(prepared):
    tx, _, bal, net = prepared
    future = tx["date"] > AS_OF
    altered = tx.copy()
    altered.loc[future, "amount"] *= 10
    bal2 = bal.copy()
    bal2.loc[bal2.index > AS_OF] *= 3
    a = simulate_forecast(tx, bal, AS_OF, n_sims=100, seed=1)
    b = simulate_forecast(altered, bal2, AS_OF, n_sims=100, seed=1)
    pd.testing.assert_frame_equal(a.p50, b.p50)


def test_all_methods_return_ordered_ranges(prepared):
    tx, _, bal, net = prepared
    for r in (repeat_last_week(net, bal, AS_OF), ets_forecast(net, bal, AS_OF), simulate_forecast(tx, bal, AS_OF)):
        assert r.p10.shape == (bal.shape[1], 14)
        assert (r.p10.values <= r.p50.values + 1e-9).all() and (r.p50.values <= r.p90.values + 1e-9).all()
        assert ((r.prob_short_7 >= 0) & (r.prob_short_7 <= r.prob_short_14 + 1e-9)).all()


def test_simulation_beats_baseline_on_synthetic(prepared):
    tx, _, bal, net = prepared
    actual = bal.loc[AS_OF + pd.Timedelta(days=1): AS_OF + pd.Timedelta(days=14)].T.to_numpy()
    mae = lambda r: np.abs(r.p50.to_numpy() - actual).mean()  # noqa: E731
    assert mae(simulate_forecast(tx, bal, AS_OF)) < mae(repeat_last_week(net, bal, AS_OF))


def test_income_profile_biweekly_pay_is_not_volatile():
    days = pd.date_range("2026-06-05", periods=6, freq="14D")
    tx = add_merchant(validate_transactions(pd.DataFrame({
        "account_id": "a", "date": days, "amount": 1500.0, "description": "ACME PAYROLL"})))
    prof = income_profile(tx, detect_recurring(tx), as_of=pd.Timestamp("2026-08-27"), weeks=8)
    assert prof.loc["a", "volatility"] == pytest.approx(0.0)
    assert prof.loc["a", "recurring_share"] == 1.0
