import pandas as pd

from shortfall_ml.clean import add_merchant
from shortfall_ml.data import daily_balances, validate_accounts, validate_transactions
from shortfall_ml.forecast import simulate_forecast
from shortfall_ml.messages import weekly_message
from shortfall_ml.recurring import detect_recurring
from shortfall_ml.risk import alerts


def _toy(opening, as_of):
    """Rent $900 on the 1st, pay $900 on the 15th; balance dips by $900 each 1st-15th."""
    rows = [("a", f"2026-0{m}-01", -900.0, "RENT PAYMENT") for m in range(6, 10)]
    rows += [("a", f"2026-0{m}-15", 900.0, "ACME PAYROLL") for m in range(6, 10)]
    tx = add_merchant(validate_transactions(pd.DataFrame(rows, columns=["account_id", "date", "amount", "description"])))
    ac = validate_accounts(pd.DataFrame({"account_id": ["a"], "opening_balance": [opening]}))
    bal = daily_balances(tx, ac, end="2026-09-30")
    as_of = pd.Timestamp(as_of)
    r = simulate_forecast(tx, bal, as_of, n_sims=50)
    return r, alerts(r, threshold=0.5).loc["a"], detect_recurring(tx[tx["date"] <= as_of])


def test_message_warns_before_a_shortfall_this_week():
    r, row, streams = _toy(opening=500.0, as_of="2026-08-28")   # rent lands on day 4
    msg = weekly_message("a", r, row, streams)
    assert "Rent Payment $900 (Tue Sep 1)" in msg
    assert "Next expected pay: about $900 from Acme Payroll on Tue Sep 15" in msg
    assert "you may be about $400 short (up to $400 in a bad case) around Tue Sep 1" in msg
    assert "Moving a bill or holding back spending until Tue Sep 15 would help." in msg


def test_next_week_is_a_line_not_a_warning():
    # Decision 3(b): "Heads up" on the 7-day chance only; the 14-day chance is a plain line.
    r, row, streams = _toy(opening=500.0, as_of="2026-08-24")   # rent lands on day 8
    assert not row["alert"] and row["alert_14"]
    msg = weekly_message("a", r, row, streams)
    assert "Heads up" not in msg and "on track for the next two weeks" not in msg
    assert f"Chance of going below $0 in the next 14 days: {row['prob_short_14']:.0%}." in msg
    assert "You look on track for the next 7 days. The week after is less certain." in msg


def test_message_reassures_when_on_track():
    r, row, streams = _toy(opening=3000.0, as_of="2026-08-28")
    msg = weekly_message("a", r, row, streams)
    assert "You look on track for the next two weeks." in msg and "Heads up" not in msg
    assert "Chance of going below $0 in the next 14 days: 0%." in msg
