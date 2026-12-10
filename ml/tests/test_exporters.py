"""Stage A step 2: every export layout round-trips through the importer to the cent.

60 synthetic accounts x 7 layouts, full files and partial (weekly-style) files. Dates,
signed amounts and daily balances must come back equal to the generator's (T5a's line).
"""
import csv
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from shortfall_ml.data import daily_balances, validate_accounts, validate_transactions
from shortfall_ml.data.exporters import LAYOUTS, NEEDS_CURRENT_BALANCE, write_all, write_export
from shortfall_ml.data.importers import read_export
from shortfall_ml.data.synth import SynthConfig, generate

# The header each layout writes: column layouts only, no names.
HEADERS = {
    "L1": ["Details", "Posting Date", "Description", "Amount", "Type", "Balance", "Check or Slip #"],
    "L2": ["Date", "Description", "Amount", "Running Bal."],
    "L3": None,
    "L4": ["Account Number", "Transaction Description", "Transaction Date", "Transaction Type",
           "Transaction Amount", "Balance"],
    "L5": ["Status", "Date", "Description", "Debit", "Credit"],
    "L6": ["Date", "Transaction Type", "Amount", "Net Amount", "Notes", "Name of sender/receiver"],
    "L7": ["Date", "Description", "Withdrawals", "Deposits"],
}


@pytest.fixture(scope="module")
def sixty():
    t = generate(SynthConfig(seed=23, n_accounts=60, days=150, scenarios={"cold_start": 0.2}))
    return validate_transactions(t["transactions"]), validate_accounts(t["accounts"])


def _read_back(e):
    cur = e.current_balance if e.layout in NEEDS_CURRENT_BALANCE else None
    return read_export(e.path, "p01", current_balance=cur)


def _balances(tx, opening, start, end):
    ac = pd.DataFrame({"account_id": ["p01"], "opening_balance": [opening]})
    return daily_balances(tx.assign(account_id="p01"), validate_accounts(ac), start=start, end=end)["p01"]


def _check(original, opening, e, res):
    got = res.transactions.reset_index(drop=True)
    want = original.reset_index(drop=True)
    assert len(got) == len(want), (e.layout, e.path.name)
    assert (got["date"].to_numpy() == want["date"].to_numpy()).all(), e.layout
    np.testing.assert_array_equal(np.round(got["amount"].to_numpy() * 100), np.round(want["amount"].to_numpy() * 100))
    if e.layout == "L6":   # description rebuilt from type + notes (step 6)
        assert all(w in g for g, w in zip(got["description"], want["description"])), e.layout
    else:
        assert got["description"].tolist() == want["description"].tolist(), e.layout
    assert res.opening_balance == pytest.approx(e.opening_balance, abs=0.005), e.layout
    b_got = _balances(got, res.opening_balance, e.start, e.end)
    b_want = _balances(want, e.opening_balance, e.start, e.end)
    np.testing.assert_array_equal(np.round(b_got.to_numpy() * 100), np.round(b_want.to_numpy() * 100))


def test_full_files_round_trip_for_60_accounts_in_7_layouts(sixty, tmp_path):
    tx, ac = sixty
    opening = ac.set_index("account_id")["opening_balance"]
    n = 0
    for acct, t in tx.groupby("account_id", sort=True):
        exports = write_all(t, opening[acct], tmp_path / acct)
        for e in exports.values():
            _check(t, opening[acct], e, _read_back(e))
            n += 1
    assert n == 60 * 7 == 420


def test_partial_files_carry_the_true_balance(sixty, tmp_path):
    tx, ac = sixty
    opening = ac.set_index("account_id")["opening_balance"]
    span = tx.groupby("account_id")["date"].agg(lambda d: (d.max() - d.min()).days)
    for acct in sorted(span[span >= 90].index)[:12]:   # long enough for a window inside it
        t = tx[tx["account_id"] == acct]
        first, last = t["date"].min(), t["date"].max()
        start, end = first + pd.Timedelta(days=40), last - pd.Timedelta(days=10)
        window = t[(t["date"] >= start) & (t["date"] <= end)]
        true_open = opening[acct] + t.loc[t["date"] < start, "amount"].sum()
        for e in write_all(t, opening[acct], tmp_path / acct, start, end).values():
            assert e.opening_balance == pytest.approx(true_open, abs=0.005)
            _check(window, true_open, e, _read_back(e))


def test_files_carry_only_a_layout_id_and_no_account_number(sixty, tmp_path):
    tx, _ = sixty
    acct = tx["account_id"].iloc[0]
    t = tx[tx["account_id"] == acct]
    for lay, e in write_all(t, 100.0, tmp_path, name="p07").items():
        assert re.fullmatch(rf"p07_{lay}_\d{{4}}-\d{{2}}-\d{{2}}_\d{{4}}-\d{{2}}-\d{{2}}\.csv", e.path.name)
        rows = list(csv.reader(e.path.open()))
        if HEADERS[lay] is None:
            assert re.fullmatch(r"\d{2}/\d{2}/\d{4}", rows[0][0])     # L3 has no header
        else:
            assert rows[0 if lay != "L2" else 6] == HEADERS[lay]
        if lay == "L4":
            assert all(r[0] == "" for r in rows[1:]), "the account-number column is written empty"


def test_unknown_layout_and_empty_window_are_refused(sixty, tmp_path):
    tx, _ = sixty
    t = tx[tx["account_id"] == tx["account_id"].iloc[0]]
    with pytest.raises(ValueError, match="unknown layout"):
        write_export(t, 0.0, "L9", tmp_path)
    with pytest.raises(ValueError, match="no transactions"):
        write_export(t, 0.0, "L1", tmp_path, start="2030-01-01", end="2030-02-01")
    with pytest.raises(ValueError, match="one account"):
        write_export(tx, 0.0, "L1", tmp_path)
    assert LAYOUTS == ("L1", "L2", "L3", "L4", "L5", "L6", "L7")
