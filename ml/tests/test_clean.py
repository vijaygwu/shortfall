import pytest

from shortfall_ml.clean import add_merchant, normalize


@pytest.mark.parametrize("raw, expected", [
    ("POS DEBIT BAZAARLY MKTPL*C6833L", "BAZAARLY MKTPL"),
    ("BAZAARLY MKTPL*ZZ99QQ", "BAZAARLY MKTPL"),
    ("RIDEHOP *DRIVER PAYOUT X1Y2Z3", "RIDEHOP DRIVER PAYOUT"),
    ("ACME STAFFING PAYROLL PPD ID: 4821937", "ACME STAFFING PAYROLL"),
    ("REELHAVEN.COM 866-579", "REELHAVEN.COM"),
    ("QD *CORNER TACO TRUCK", "CORNER TACO TRUCK"),
    ("POS DEBIT QD *CORNER TACO TRUCK", "CORNER TACO TRUCK"),
    ("GRANARY SUPERCENTER #4821", "GRANARY"),
    ("DEBIT CARD PURCHASE HEARTWOOD/PHARMACY #89008", "HEARTWOOD"),
    ("MILEPOST FUEL 57442113", "MILEPOST FUEL"),
    ("PATTY PALACE F12345", "PATTY PALACE"),
    ("LANTERN GOODS T-1234", "LANTERN GOODS"),
    ("LOOP STOP # 40213", "LOOP STOP"),
    ("QUILLPAY TRANSFER ST-AB12CD34", "QUILLPAY TRANSFER"),
    ("PLATEDROP*AB12C", "PLATEDROP"),
    ("PEERWIRE FROM R CHEN", "PEERWIRE FROM R CHEN"),
    ("", "UNKNOWN"),
])
def test_normalize(raw, expected):
    assert normalize(raw) == expected


def test_same_merchant_collapses_across_store_numbers():
    assert normalize("HOLLOWAY FOODS #754") == normalize("HOLLOWAY FOODS #120") == "HOLLOWAY FOODS"


def test_synthetic_recurring_streams_get_one_key_each(small_tables):
    txns = add_merchant(small_tables["transactions"]).merge(small_tables["labels_transactions"], on="txn_id")
    keys_per_stream = txns[txns["recurring_id"] != ""].groupby("recurring_id")["merchant"].nunique()
    assert (keys_per_stream == 1).all()
