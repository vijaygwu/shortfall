import pytest

from shortfall_ml.clean import add_merchant, normalize


@pytest.mark.parametrize("raw, expected", [
    ("POS DEBIT AMAZON MKTPL*C6833L", "AMAZON MKTPL"),
    ("AMAZON MKTPL*ZZ99QQ", "AMAZON MKTPL"),
    ("UBER *DRIVER PAYOUT X1Y2Z3", "UBER DRIVER PAYOUT"),
    ("ACME STAFFING PAYROLL PPD ID: 4821937", "ACME STAFFING PAYROLL"),
    ("NETFLIX.COM 866-579", "NETFLIX.COM"),
    ("SQ *TACO TRUCK", "TACO TRUCK"),
    ("WALMART SUPERCENTER #4821", "WALMART"),
    ("DEBIT CARD PURCHASE CVS/PHARMACY #89008", "CVS"),
    ("SHELL OIL 57442113", "SHELL OIL"),
    ("MCDONALD'S F12345", "MCDONALD'S"),
    ("TARGET T-1234", "TARGET"),
    ("STRIPE TRANSFER ST-AB12CD34", "STRIPE TRANSFER"),
    ("DOORDASH*AB12C", "DOORDASH"),
    ("ZELLE FROM R CHEN", "ZELLE FROM R CHEN"),
    ("", "UNKNOWN"),
])
def test_normalize(raw, expected):
    assert normalize(raw) == expected


def test_same_merchant_collapses_across_store_numbers():
    assert normalize("KROGER #754") == normalize("KROGER #120") == "KROGER"


def test_synthetic_recurring_streams_get_one_key_each(small_tables):
    txns = add_merchant(small_tables["transactions"]).merge(small_tables["labels_transactions"], on="txn_id")
    keys_per_stream = txns[txns["recurring_id"] != ""].groupby("recurring_id")["merchant"].nunique()
    assert (keys_per_stream == 1).all()
