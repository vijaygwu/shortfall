"""Write a synthetic account's history as a bank-style CSV export, in one of 7 layouts.

The pilot replay (Stage A, step 10) writes each synthetic participant's history the way
a checking account's CSV export would look, then reads it back with
``data.importers``. So the importer is tested on every layout it reads, end to end.

Each layout copies a column layout only. It is named ``L1``-``L7`` and carries no bank's
name, logo, account number or routing number: the one account-number column (``L4``)
is written empty. ``L1``-``L6`` are the layouts in the order the importer's docstring
lists them; ``L7`` is its "anything else" (Date, Description, Withdrawals, Deposits).
``L6`` is the payment-app layout, whose description the importer rebuilds from three
columns (Stage A, step 6).

| Layout | Columns | Order | Opening balance from |
|---|---|---|---|
| L1 | Details, Posting Date, Description, Amount, Type, Balance, Check or Slip # | newest first | running balance |
| L2 | summary lines, then Date, Description, Amount, Running Bal. | oldest first | "Beginning balance" row |
| L3 | no header: date, amount, *, (blank), description | oldest first | current balance |
| L4 | Account Number, Transaction Description, Transaction Date, Transaction Type, Transaction Amount, Balance | newest first | running balance |
| L5 | Status, Date, Description, Debit, Credit | newest first | current balance |
| L6 | Date, Transaction Type, Amount, Net Amount, Notes, Name of sender/receiver | newest first | current balance |
| L7 | Date, Description, Withdrawals, Deposits | oldest first | current balance |

A file is full (the whole history) or partial (``start`` to ``end``), as a weekly
export would be. Balances in a partial file are the true balances: the opening balance
plus everything before ``start``. ``current_balance`` in the result is what a person
would give the importer for a layout without a balance: the balance after ``end``.

The dataset id travels with the files (Stage A, step 4): given the generator's manifest,
the writer copies it to ``manifest.json`` beside the exports, and the importer refuses an
export with no manifest beside it. One folder holds one dataset's exports.

Synthetic data only (docs/decisions/0003-synthetic-users-only.md).
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

LAYOUTS = ("L1", "L2", "L3", "L4", "L5", "L6", "L7")
# Layouts with no balance on file: the importer needs the current balance.
NEEDS_CURRENT_BALANCE = frozenset({"L3", "L5", "L6", "L7"})
MANIFEST = "manifest.json"


@dataclass(frozen=True)
class Export:
    path: Path
    layout: str
    account_id: str
    start: pd.Timestamp
    end: pd.Timestamp
    rows: int
    opening_balance: float     # true balance at the start of ``start``
    current_balance: float     # true balance after ``end``: give it to the importer if needed


def _money(x: float) -> str:
    return f"{x:.2f}"


def _commas(x: float) -> str:
    return f"{x:,.2f}"


def _mdy(d: pd.Timestamp) -> str:
    return d.strftime("%m/%d/%Y")


def _rows(layout: str, t: pd.DataFrame, opening: float, start: pd.Timestamp, end: pd.Timestamp) -> list[list[str]]:
    """The file's rows, header included. ``t`` is in time order with a ``balance`` column."""
    recs = list(t.itertuples(index=False))
    newest = list(reversed(recs))
    if layout == "L1":
        out = [["Details", "Posting Date", "Description", "Amount", "Type", "Balance", "Check or Slip #"]]
        for r in newest:
            out.append(["CREDIT" if r.amount > 0 else "DEBIT", _mdy(r.date), r.description, _money(r.amount),
                        "ACH_CREDIT" if r.amount > 0 else "DEBIT_CARD", _money(r.balance), ""])
        return out
    if layout == "L2":
        closing = opening + float(t["amount"].sum())
        credits = float(t.loc[t["amount"] > 0, "amount"].sum())
        debits = float(t.loc[t["amount"] < 0, "amount"].sum())
        out = [["Description", "", "Summary Amt."],
               [f"Beginning balance as of {_mdy(start)}", "", _commas(opening)],
               ["Total credits", "", _commas(credits)],
               ["Total debits", "", _commas(debits)],
               [f"Ending balance as of {_mdy(end)}", "", _commas(closing)],
               [],
               ["Date", "Description", "Amount", "Running Bal."],
               [_mdy(start), f"Beginning balance as of {_mdy(start)}", "", _commas(opening)]]
        for r in recs:
            out.append([_mdy(r.date), r.description, _commas(r.amount), _commas(r.balance)])
        return out
    if layout == "L3":
        return [[_mdy(r.date), _money(r.amount), "*", "", r.description] for r in recs]
    if layout == "L4":
        out = [["Account Number", "Transaction Description", "Transaction Date", "Transaction Type",
                "Transaction Amount", "Balance"]]
        for r in newest:
            out.append(["", r.description, r.date.strftime("%Y-%m-%d"), "Credit" if r.amount > 0 else "Debit",
                        _money(abs(r.amount)), _money(r.balance)])
        return out
    if layout == "L5":
        out = [["Status", "Date", "Description", "Debit", "Credit"]]
        for r in newest:
            out.append(["Cleared", _mdy(r.date), r.description,
                        _commas(-r.amount) if r.amount < 0 else "", _commas(r.amount) if r.amount > 0 else ""])
        return out
    if layout == "L6":
        out = [["Date", "Transaction Type", "Amount", "Net Amount", "Notes", "Name of sender/receiver"]]
        for r in newest:
            kind = "Deposit Received" if r.amount > 0 else "Card Purchase"
            signed = f"-${-r.amount:,.2f}" if r.amount < 0 else f"${r.amount:,.2f}"
            out.append([r.date.strftime("%Y-%m-%d 12:00:00") + " EST", kind, signed, signed, r.description, ""])
        return out
    if layout == "L7":
        out = [["Date", "Description", "Withdrawals", "Deposits"]]
        for r in recs:
            out.append([r.date.strftime("%Y-%m-%d"), r.description,
                        _money(-r.amount) if r.amount < 0 else "", _money(r.amount) if r.amount > 0 else ""])
        return out
    raise ValueError(f"unknown layout {layout!r}; expected one of {', '.join(LAYOUTS)}")


def copy_manifest(manifest: dict | str | Path, out_dir: str | Path) -> Path:
    """Put the generator's manifest beside the exports in ``out_dir``, as ``manifest.json``.

    ``manifest`` is ``synth.manifest(cfg, tables)`` or the path of a ``manifest.json`` that
    ``synth.write`` wrote. A folder holds one dataset: a manifest already there with
    another dataset id is an error, and one with the same id is kept as it is.
    """
    m = manifest if isinstance(manifest, dict) else json.loads(Path(manifest).read_text())
    if not m.get("dataset_id"):
        raise ValueError("the manifest has no dataset_id; pass synth.manifest(cfg, tables)")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / MANIFEST
    if path.exists():
        there = json.loads(path.read_text()).get("dataset_id")
        if there != m["dataset_id"]:
            raise ValueError(f"{path} is for dataset {there}, not {m['dataset_id']}: "
                             f"write each dataset's exports to its own folder")
        return path
    path.write_text(json.dumps(m, indent=2, default=str) + "\n")
    return path


def write_export(txns: pd.DataFrame, opening_balance: float, layout: str, out_dir: str | Path,
                 start=None, end=None, name: str | None = None, manifest: dict | str | Path | None = None) -> Export:
    """Write one account's transactions from ``start`` to ``end`` (default: all) as a CSV export.

    ``txns`` is one account in the project schema (account_id, date, amount, description);
    ``opening_balance`` is its balance before its first transaction. The file is named
    ``<name or account id>_<layout>_<start>_<end>.csv``. With ``manifest`` (the generator's,
    see ``copy_manifest``), ``manifest.json`` is written beside it, so it can be imported.
    """
    if layout not in LAYOUTS:
        raise ValueError(f"unknown layout {layout!r}; expected one of {', '.join(LAYOUTS)}")
    t = txns.assign(date=pd.to_datetime(txns["date"]).dt.normalize())
    if t["account_id"].nunique() != 1:
        raise ValueError("write_export takes one account's transactions")
    acct = str(t["account_id"].iloc[0])
    t = t.sort_values("date", kind="stable").reset_index(drop=True)
    start = pd.Timestamp(start).normalize() if start is not None else t["date"].min()
    end = pd.Timestamp(end).normalize() if end is not None else t["date"].max()
    before = float(t.loc[t["date"] < start, "amount"].sum())
    w = t[(t["date"] >= start) & (t["date"] <= end)].reset_index(drop=True)
    if w.empty:
        raise ValueError(f"no transactions for {acct} from {start.date()} to {end.date()}")
    opening = round(float(opening_balance) + before, 2)
    w = w.assign(amount=w["amount"].round(2))
    w = w.assign(balance=(opening + w["amount"].cumsum()).round(2))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{name or acct}_{layout}_{start.date()}_{end.date()}.csv"
    if manifest is not None:
        copy_manifest(manifest, out)
    with path.open("w", newline="") as f:
        csv.writer(f).writerows(_rows(layout, w, opening, start, end))
    return Export(path, layout, acct, start, end, len(w), opening, round(opening + float(w["amount"].sum()), 2))


def write_all(txns: pd.DataFrame, opening_balance: float, out_dir: str | Path, start=None, end=None,
              name: str | None = None, manifest: dict | str | Path | None = None) -> dict[str, Export]:
    """The same history in every layout."""
    return {lay: write_export(txns, opening_balance, lay, out_dir, start, end, name, manifest) for lay in LAYOUTS}
