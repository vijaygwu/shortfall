"""Low-cushion warning: no look-ahead, only adds warnings, and scores through the usual reports."""
import numpy as np
import pandas as pd

from shortfall_ml.eval.metrics import alert_metrics
from shortfall_ml.risk.cushion import low_cushion, weekly_outflow, with_cushion


def _tx():
    return pd.DataFrame({"account_id": ["a", "a", "a", "b"],
                         "date": pd.to_datetime(["2026-01-01", "2026-01-10", "2026-01-20", "2026-01-05"]),
                         "amount": [-28.0, -56.0, 100.0, -7.0]})


def test_weekly_outflow_is_the_trailing_mean():
    w = weekly_outflow(_tx(), pd.DatetimeIndex(pd.to_datetime(["2026-01-05", "2026-01-28", "2026-02-10"])))
    assert w.loc["2026-01-05", "a"] == 7.0 and w.loc["2026-01-28", "a"] == 21.0
    assert w.loc["2026-02-10", "a"] == 0.0 and w.loc["2026-01-05", "b"] == 1.75


def test_weekly_outflow_never_looks_ahead():
    tx = _tx()
    later = pd.concat([tx, pd.DataFrame({"account_id": ["a"], "date": [pd.Timestamp("2026-01-29")],
                                         "amount": [-5000.0]})])
    d = pd.DatetimeIndex([pd.Timestamp("2026-01-28")])
    pd.testing.assert_frame_equal(weekly_outflow(tx, d), weekly_outflow(later, d))


def test_low_cushion_rule():
    assert low_cushion(pd.Series([10.0, 50.0]), pd.Series([40.0, 40.0]), 0.5).tolist() == [True, False]


def test_cushion_only_adds_warnings():
    bt = pd.DataFrame({"account_id": ["a", "a", "b"],
                       "as_of": pd.to_datetime(["2026-01-05", "2026-01-28", "2026-01-28"]),
                       "start_balance": [1.0, 500.0, 0.5], "prob_short_7": [0.0, 0.3, 0.02],
                       "actual_short_7": [True, False, False], "eligible": [True, True, True]})
    out = with_cushion(bt, _tx(), weeks=1.0)
    assert out["cushion"].tolist() == [True, False, True]
    assert (out["prob_short_7"] >= bt["prob_short_7"]).all()
    assert out.loc[1, "prob_short_7"] == 0.3
    m0, m1 = alert_metrics(bt, 0.10), alert_metrics(out, 0.10)
    assert m1["recall"] == 1.0 and m0["recall"] == 0.0
    assert np.isclose(m1["false_alarms_per_user_month"] - m0["false_alarms_per_user_month"],
                      1 / 3 * 30.44 / 7, atol=0.2)
