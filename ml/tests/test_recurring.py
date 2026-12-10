import pandas as pd

from shortfall_ml.clean import add_merchant
from shortfall_ml.recurring import detect_recurring, scheduled_flows, score_detection


def _txns(rows):
    df = pd.DataFrame(rows, columns=["account_id", "date", "amount", "merchant"])
    df["date"] = pd.to_datetime(df["date"])
    return df


def test_detects_monthly_rent_and_biweekly_pay():
    rows = [("a", f"2026-0{m}-01", -1200.0, "RENT") for m in range(6, 10)]
    rows += [("a", d.strftime("%Y-%m-%d"), 1500.0 + i * 20, "ACME PAYROLL")
             for i, d in enumerate(pd.date_range("2026-06-05", periods=8, freq="14D"))]
    streams = detect_recurring(_txns(rows))
    got = dict(zip(streams["merchant"], streams["cadence"]))
    assert got == {"RENT": "monthly", "ACME PAYROLL": "biweekly"}


def test_ignores_irregular_spending_and_overdraft_fees():
    days = ["2026-06-01", "2026-06-02", "2026-06-09", "2026-06-10", "2026-06-25", "2026-07-02"]
    rows = [("a", d, -20.0, "HOLLOWAY FOODS") for d in days]
    rows += [("a", d, -35.0, "OVERDRAFT FEE") for d in ["2026-06-03", "2026-07-03", "2026-08-03"]]
    assert detect_recurring(_txns(rows)).empty


def test_as_of_hides_the_future():
    rows = [("a", f"2026-0{m}-01", -1200.0, "RENT") for m in range(6, 10)]
    streams = detect_recurring(_txns(rows), as_of="2026-07-15")
    assert streams.iloc[0]["last_date"] == pd.Timestamp("2026-07-01")
    assert streams.iloc[0]["n"] == 2


def test_scheduled_flows_monthly_keeps_day_of_month():
    rows = [("a", f"2026-0{m}-03", -100.0, "PHONE") for m in range(6, 9)]
    streams = detect_recurring(_txns(rows))
    flows = scheduled_flows(streams, pd.Timestamp("2026-09-01"), 45)
    assert list(flows["date"].dt.strftime("%m-%d")) == ["09-03", "10-03"]


def test_scheduled_flows_late_payment_lands_on_start():
    rows = [("a", f"2026-0{m}-01", -1200.0, "RENT") for m in range(6, 9)]
    streams = detect_recurring(_txns(rows))  # next due 2026-09-01
    flows = scheduled_flows(streams, pd.Timestamp("2026-09-03"), 14)
    assert list(flows["date"]) == [pd.Timestamp("2026-09-03")]


def test_synthetic_detection_quality(small_tables):
    tx = add_merchant(small_tables["transactions"])
    tx["date"] = pd.to_datetime(tx["date"])
    streams = detect_recurring(tx, as_of="2026-08-31")
    score = score_detection(streams, tx, small_tables["labels_transactions"],
                            small_tables["labels_recurring"], as_of="2026-08-31")
    assert score["recall"] >= 0.95
    assert score["precision"] >= 0.95
    assert score["cadence_accuracy"] >= 0.95
