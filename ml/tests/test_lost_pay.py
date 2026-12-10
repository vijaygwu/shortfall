"""Stage A step 8: a pay stream overdue by more than one period plus its tolerance stops."""
import pandas as pd
import pytest

from shortfall_ml.recurring import scheduled_flows
from shortfall_ml.recurring.detect import CADENCES

TOL = {c.name: c.tolerance for c in CADENCES}
START = pd.Timestamp("2026-10-01")


def _stream(kind, cadence, period, next_date):
    return pd.DataFrame([{"account_id": "a", "merchant": "M", "kind": kind, "cadence": cadence,
                          "period_days": period, "typical_amount": 500.0 if kind == "income" else -80.0,
                          "amount_sd": 0.0, "n": 6, "regularity": 1.0,
                          "last_date": pd.Timestamp(next_date) - pd.Timedelta(days=period),
                          "next_date": pd.Timestamp(next_date)}])


@pytest.mark.parametrize("cadence,period", [("weekly", 7), ("biweekly", 14), ("monthly", 30)])
def test_pay_stops_once_overdue_by_more_than_a_period_plus_tolerance(cadence, period):
    limit = period + TOL[cadence]
    at_limit = scheduled_flows(_stream("income", cadence, period, START - pd.Timedelta(days=limit)), START, 14)
    past = scheduled_flows(_stream("income", cadence, period, START - pd.Timedelta(days=limit + 1)), START, 14)
    assert len(at_limit) > 0      # one missed payday: pay may still come
    assert past.empty             # two missed paydays: the pay has stopped


def test_bills_keep_their_schedule_however_late():
    late = scheduled_flows(_stream("bill", "monthly", 30, START - pd.Timedelta(days=60)), START, 40)
    assert len(late) > 0


def test_pay_that_is_on_time_or_slightly_late_is_unchanged():
    on_time = scheduled_flows(_stream("income", "biweekly", 14, START + pd.Timedelta(days=3)), START, 14)
    assert list(on_time["date"]) == [START + pd.Timedelta(days=3)]
    a_bit_late = scheduled_flows(_stream("income", "biweekly", 14, START - pd.Timedelta(days=2)), START, 14)
    assert a_bit_late["date"].iloc[0] == START   # within tolerance: lands on the first day
