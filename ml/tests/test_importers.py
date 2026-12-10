"""Importer tests on small made-up exports in each supported layout (synthetic only, no real data).

Each export describes the same three transactions:
    06/01 rent -900.00, 06/03 pay +1200.00, 06/05 Reelhaven -15.49
with an opening balance of 1200.00 and an ending balance of 1484.51.
"""
import math

import pandas as pd
import pytest

from shortfall_ml.data.exporters import copy_manifest
from shortfall_ml.data.importers import (BankImportError, main, merge_into, parse_amount, parse_dates,
                                         read_export, write_participant)
from shortfall_ml.data.synth import SynthConfig, dataset_id, manifest

DATASET = dataset_id(SynthConfig())

EXPECTED_AMOUNTS = [-900.00, 1200.00, -15.49]

CHASE = """Details,Posting Date,Description,Amount,Type,Balance,Check or Slip #
DEBIT,06/05/2026,"REELHAVEN.COM 866-579",-15.49,ACH_DEBIT,1484.51,,
CREDIT,06/03/2026,"ACME STAFFING PAYROLL PPD ID: 4821937",1200.00,ACH_CREDIT,1500.00,,
DEBIT,06/01/2026,"RENT PAYMENT MAPLE COURT APTS",-900.00,ACH_DEBIT,300.00,,
"""

BOFA = """Description,,Summary Amt.
Beginning balance as of 06/01/2026,,"1,200.00"
Total credits,,"1,200.00"
Total debits,,"-915.49"
Ending balance as of 06/05/2026,,"1,484.51"

Date,Description,Amount,Running Bal.
06/01/2026,Beginning balance as of 06/01/2026,,"1,200.00"
06/01/2026,"RENT PAYMENT MAPLE COURT","-900.00","300.00"
06/03/2026,"ACME STAFFING PAYROLL","1,200.00","1,500.00"
06/05/2026,"REELHAVEN.COM","-15.49","1,484.51"
"""

WELLS = """"06/05/2026","-15.49","*","","REELHAVEN.COM 866-579"
"06/03/2026","1200.00","*","","ACME STAFFING PAYROLL"
"06/01/2026","-900.00","*","","RENT PAYMENT MAPLE COURT"
"""

CAPITAL_ONE = """Account Number,Transaction Description,Transaction Date,Transaction Type,Transaction Amount,Balance
4821,REELHAVEN.COM,06/05/26,Debit,15.49,1484.51
4821,ACME STAFFING PAYROLL,06/03/26,Credit,1200.00,1500.00
4821,RENT PAYMENT MAPLE COURT,06/01/26,Debit,900.00,300.00
"""

CITI = """Status,Date,Description,Debit,Credit
Pending,06/06/2026,"MILEPOST FUEL",40.00,
Cleared,06/05/2026,"REELHAVEN.COM",15.49,
Cleared,06/03/2026,"ACME STAFFING PAYROLL",,1200.00
Cleared,06/01/2026,"RENT PAYMENT MAPLE COURT",900.00,
"""

CASH_APP = """Transaction ID,Date,Transaction Type,Currency,Amount,Fee,Net Amount,Asset Type,Asset Price,Asset Amount,Status,Notes,Name of sender/receiver,Account
k1,2026-06-05 09:12:44 EDT,Cash Card Debit,USD,-$15.49,$0,-$15.49,,,,CARD CHARGED,,Reelhaven,Card Debit
k2,2026-06-03 08:00:00 EDT,Direct Deposit,USD,"$1,200.00",$0,"$1,200.00",,,,DEPOSITED,,Acme Staffing,Card Debit
k3,2026-06-01 10:30:00 EDT,P2P Sent,USD,-$900.00,$0,-$900.00,,,,COMPLETE,June rent,Landlord,Card Debit
"""


def _write(tmp_path, text, name="export.csv"):
    p = tmp_path / name
    p.write_text(text)
    return p


@pytest.mark.parametrize("text, kwargs, source", [
    (CHASE, {}, "balance_column"),
    (BOFA, {}, "beginning_row"),
    (WELLS, {"current_balance": 1484.51}, "current_balance"),
    (CAPITAL_ONE, {}, "balance_column"),
    (CITI, {"current_balance": 1484.51}, "current_balance"),
    (CASH_APP, {"current_balance": 1484.51}, "current_balance"),
], ids=["chase", "bofa", "wells_fargo", "capital_one", "citi", "cash_app"])
def test_each_layout_imports_the_same_history(tmp_path, text, kwargs, source):
    res = read_export(_write(tmp_path, text), "p01", **kwargs)
    t = res.transactions
    assert list(t["amount"]) == EXPECTED_AMOUNTS
    assert list(t["date"].dt.strftime("%m-%d")) == ["06-01", "06-03", "06-05"]
    assert res.opening_balance == pytest.approx(1200.00)
    assert res.opening_source == source
    assert res.report["ending_balance"] == pytest.approx(1484.51)
    assert (t["account_id"] == "p01").all()
    assert t["description"].str.len().gt(0).all()


def test_citi_skips_pending_rows(tmp_path):
    res = read_export(_write(tmp_path, CITI), "p01", current_balance=1484.51)
    assert res.report["pending_skipped"] == 1
    assert "MILEPOST FUEL" not in set(res.transactions["description"])


def test_account_number_column_is_dropped(tmp_path):
    res = read_export(_write(tmp_path, CAPITAL_ONE), "p01")
    assert "dropped: Account Number" in res.report["layout"]
    assert not res.transactions.apply(lambda c: c.astype(str).str.contains("4821")).any().any()


def test_cash_app_description_combines_type_name_and_note(tmp_path):
    res = read_export(_write(tmp_path, CASH_APP), "p01", current_balance=1484.51)
    assert list(res.transactions["description"]) == [
        "P2P Sent Landlord June rent", "Direct Deposit Acme Staffing", "Cash Card Debit Reelhaven"]


def test_missing_balance_asks_for_current_balance(tmp_path):
    with pytest.raises(BankImportError, match="--current-balance"):
        read_export(_write(tmp_path, WELLS), "p01")


def test_flip_sign(tmp_path):
    flipped = WELLS.replace('"-15.49"', '"15.49"').replace('"1200.00"', '"-1200.00"').replace('"-900.00"', '"900.00"')
    res = read_export(_write(tmp_path, flipped), "p01", current_balance=1484.51, flip_sign=True)
    assert list(res.transactions["amount"]) == EXPECTED_AMOUNTS


def test_not_a_bank_export(tmp_path):
    with pytest.raises(BankImportError):
        read_export(_write(tmp_path, "name,score\nann,3\n"), "p01")


@pytest.mark.parametrize("raw, value", [("$1,234.56", 1234.56), ("(45.00)", -45.0), ("-$45", -45.0),
                                        ("1200", 1200.0)])
def test_parse_amount(raw, value):
    assert parse_amount(raw) == value


def test_parse_amount_blank_is_nan():
    assert math.isnan(parse_amount(""))


def test_parse_dates_formats():
    got = parse_dates(pd.Series(["06/01/2026", "06/02/26", "2026-06-03", "2026-06-04 09:12:44 EDT"]))
    assert list(got.dt.strftime("%Y-%m-%d")) == ["2026-06-01", "2026-06-02", "2026-06-03", "2026-06-04"]


def test_merge_keeps_existing_days_and_adds_new_ones(tmp_path):
    old = read_export(_write(tmp_path, CHASE, "a.csv"), "p01").transactions
    later = CHASE.replace("06/05/2026", "06/09/2026").replace("06/03/2026", "06/05/2026")  # overlaps 06/05
    new = read_export(_write(tmp_path, later, "b.csv"), "p01").transactions
    merged = merge_into(old, new)
    assert list(merged["date"].dt.strftime("%m-%d")) == ["06-01", "06-03", "06-05", "06-09"]


def test_write_participant_and_reimport_is_idempotent(tmp_path):
    res = read_export(_write(tmp_path, CHASE), "p01")
    out = tmp_path / "participants" / "p01"
    write_participant(res, out, DATASET)
    summary = write_participant(res, out, DATASET)
    assert summary["transactions"] == 3 and summary["opening_balance"] == pytest.approx(1200.0)
    accounts = pd.read_csv(out / "accounts.csv")
    assert list(accounts.columns) == ["account_id", "opening_balance"]


def test_cli_rejects_names_as_participant_ids(tmp_path, capsys):
    copy_manifest(manifest(SynthConfig(), {}), tmp_path)   # so only the name can stop it
    with pytest.raises(SystemExit):
        main([str(_write(tmp_path, CHASE)), "--participant", "Jane Doe", "--out", str(tmp_path)])
    assert "not a name" in capsys.readouterr().err


@pytest.mark.parametrize("layout", ["L1", "L4"])
def test_a_one_day_newest_first_file_reads_its_order_from_the_balance(tmp_path, layout):
    """A late opener's first weekly file can hold one day only (gate rehearsal, seed 11):
    the dates show no order, so the running balance must."""
    from shortfall_ml.data.exporters import write_export
    day = pd.Timestamp("2026-10-29")
    txns = pd.DataFrame({"account_id": "acct_0001", "date": [day] * 4,
                         "amount": [41.63, -3.00, -6.38, -521.73],
                         "description": ["RIDE APP INSTANT PAY", "FUEL STOP 14", "ONLINE STORE ORDER", "CLINIC COPAY"]})
    exp = write_export(txns, -3084.30, layout, tmp_path)
    res = read_export(exp.path, "acct_0001")
    assert res.opening_source == "balance_column" and res.opening_balance == pytest.approx(-3084.30)
    assert list(res.transactions["amount"]) == [41.63, -3.00, -6.38, -521.73]
