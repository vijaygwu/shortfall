import pandas as pd
import pytest

from shortfall_ml.clean import add_merchant
from shortfall_ml.data import daily_balances, daily_net_flow, validate_accounts, validate_transactions
from shortfall_ml.eval import (alert_metrics, by_group, choose_threshold, meets_bar, origins, run_backtest,
                               summarize, threshold_curve)
from shortfall_ml.forecast import simulate_forecast
from shortfall_ml.risk import alerts


def _bt(prob, actual, start=None):
    n = len(prob)
    return pd.DataFrame({"method": "m", "account_id": [f"a{i}" for i in range(n)],
                         "prob_short_7": prob, "actual_short_7": actual,
                         "start_balance": start if start is not None else [100.0] * n,
                         "eligible": [s >= 0 for s in (start if start is not None else [100.0] * n)]})


def test_origins_leave_room_for_a_full_horizon():
    bal = pd.DataFrame({"a": 0.0}, index=pd.date_range("2026-06-01", periods=180))
    o = origins(bal)
    assert o[0] == pd.Timestamp("2026-07-30")
    assert o[-1] + pd.Timedelta(days=14) <= bal.index[-1]
    assert len(o) == 16


def test_alert_metrics_counts():
    bt = _bt([0.9, 0.8, 0.1, 0.7], [True, False, True, False])
    m = alert_metrics(bt, threshold=0.5)
    assert m["recall"] == 0.5 and m["precision"] == pytest.approx(1 / 3)
    assert m["false_alarms_per_user_month"] == pytest.approx(2 / 4 * 30.4 / 7)


def test_already_negative_accounts_are_excluded():
    bt = _bt([0.9, 0.9], [True, True], start=[-50.0, 10.0])
    assert alert_metrics(bt, 0.5)["shortfalls"] == 1


def test_choose_threshold_respects_false_alarm_budget():
    curve = pd.DataFrame({"threshold": [0.1, 0.3, 0.5], "recall": [0.95, 0.9, 0.7],
                          "false_alarms_per_user_month": [2.0, 0.8, 0.2]})
    chosen = choose_threshold(curve, max_false_alarms=1.0)
    assert chosen["threshold"] == 0.3
    assert meets_bar(chosen)


def test_backtest_smoke_and_simulation_beats_baseline(small_tables):
    tx = add_merchant(validate_transactions(small_tables["transactions"]))
    ac = validate_accounts(small_tables["accounts"])
    bal = daily_balances(tx, ac)
    net = daily_net_flow(tx, bal.index[0], bal.index[-1])[bal.columns]
    bt = run_backtest(tx, bal, net, methods=("repeat_last_week", "simulation"), n_sims=200)
    assert set(bt["method"]) == {"repeat_last_week", "simulation"}
    s = summarize(bt)
    assert s.loc["simulation", "mae_$"] < s.loc["repeat_last_week", "mae_$"]
    curve = threshold_curve(bt, "simulation")
    assert curve["recall"].is_monotonic_decreasing
    groups = by_group(bt, ac.set_index("account_id")["persona"], "simulation", 0.5)
    assert groups["accounts"].sum() == ac.shape[0]


def test_alerts_table(small_tables):
    tx = add_merchant(validate_transactions(small_tables["transactions"]))
    bal = daily_balances(tx, validate_accounts(small_tables["accounts"]))
    r = simulate_forecast(tx, bal, pd.Timestamp("2026-08-31"), n_sims=200)
    a = alerts(r, threshold=0.5)
    assert (a["alert"] == (r.prob_short_7 >= 0.5)).all()
    assert (a["low_point_p10"] <= a["low_point_p50"] + 1e-9).all()
    assert a.loc[a["first_short"].notna(), "low_point_p10"].lt(0).all()
