"""Convert a bank-style CSV export into the project schema (transactions + opening balance).

Every bank lays out its export differently. Instead of one rigid parser per bank, the
importer finds the header row and maps columns by name, which covers the usual US
checking-account exports and small variations of them:

    Chase            Details, Posting Date, Description, Amount, Type, Balance, Check or Slip #
    Bank of America  summary lines, then Date, Description, Amount, Running Bal.
                     (first row: "Beginning balance as of ...")
    Wells Fargo      no header: date, amount, *, (blank), description
    Capital One      Account Number, Transaction Description, Transaction Date,
                     Transaction Type, Transaction Amount, Balance
    Citi             Status, Date, Description, Debit, Credit
    Cash App         Date, Transaction Type, Amount, Net Amount, Notes, Name of sender/receiver
    anything else    a date column, a description column, and either a signed amount
                     or separate debit/credit columns

The export writer (``data.exporters``) writes generated data in each of these layouts,
as ``L1``-``L7``, so every one is tested end to end; no real export is ever imported. Use
``--flip-sign`` if money in shows as negative.

Opening balance, in order of preference:
    1. a "Beginning balance" row (Bank of America)
    2. a running-balance column (Chase, Capital One, Bank of America)
    3. ``current_balance`` given on the command line: opening = current - sum of amounts

Account and card number columns are dropped and never written out.

Only exports the export writer made from generated data are imported (Stage A, step 4;
decision 12; CO-A4). Each export needs the generator's ``manifest.json`` beside it, and
the importer copies its dataset id into the participant folder as ``dataset.json``. With
no manifest, or a participant folder already holding another dataset, it stops.

All data is synthetic (docs/decisions/0003-synthetic-users-only.md). "Participant" in the
flag, the ``data/participants`` folder and the function names is the first plan's word for
one imported synthetic account; they are renamed only when Stage B reuses the code (CO-A3).

CLI:
    python -m shortfall_ml.data.importers EXPORT.csv --participant p01 [--current-balance 523.10]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .schema import validate_accounts, validate_transactions

DATE_COLS = ["posting date", "post date", "posted date", "transaction date", "trans. date", "date"]
DESC_COLS = ["description", "transaction description", "payee", "merchant", "name"]
EXTRA_DESC_COLS = ["name of sender/receiver", "notes", "memo"]
AMOUNT_COLS = ["net amount", "amount", "transaction amount"]
DEBIT_COLS = ["debit", "debits", "withdrawal", "withdrawals", "debit amount", "money out"]
CREDIT_COLS = ["credit", "credits", "deposit", "deposits", "credit amount", "money in"]
TYPE_COLS = ["transaction type", "type", "details"]
BALANCE_COLS = ["balance", "running bal.", "running balance", "available balance"]
STATUS_COLS = ["status"]
SENSITIVE_COLS = ["account number", "card no.", "card number", "account #", "acct number"]

_DEBIT_WORDS = {"debit", "withdrawal", "dr", "payment", "purchase", "sent"}
_CREDIT_WORDS = {"credit", "deposit", "cr", "received"}
_DATE_RE = re.compile(r"^\s*(\d{1,2}/\d{1,2}/\d{2,4}|\d{4}-\d{2}-\d{2})")


DATASET_FILE = "dataset.json"   # in the participant folder: the dataset id, copied from the manifest
MANIFEST_FILE = "manifest.json"  # beside the exports: written by data.exporters.copy_manifest
DATASET_ID_RE = re.compile(r"gen\d+\.\d+\.\d+-[0-9a-f]{8}-s\d+")


class BankImportError(ValueError):
    """The export could not be understood; the message says what to do."""


class MissingDatasetId(BankImportError):
    """No dataset id where one must be: data the generator did not write is not used."""


def _read_id(path: Path) -> str:
    try:
        value = json.loads(path.read_text()).get("dataset_id")
    except (json.JSONDecodeError, AttributeError):
        value = None
    if not isinstance(value, str) or not DATASET_ID_RE.fullmatch(value):
        raise MissingDatasetId(f"no dataset id: {path} holds no valid dataset id (got {value!r})")
    return value


def export_dataset_id(path: str | Path) -> str:
    """The dataset id of an export: from the ``manifest.json`` beside it, or stop."""
    m = Path(path).parent / MANIFEST_FILE
    if not m.exists():
        raise MissingDatasetId(
            f"no dataset id: there is no {MANIFEST_FILE} beside {path}. Only exports written by "
            f"shortfall_ml.data.exporters from generated data can be imported (all data is synthetic)")
    return _read_id(m)


def participant_dataset_id(folder: str | Path) -> str:
    """The dataset id the importer copied into a participant folder, or stop."""
    path = Path(folder) / DATASET_FILE
    if not path.exists():
        raise MissingDatasetId(
            f"no dataset id: {path} is missing, so this data was not imported from a generated "
            f"export. Import it with: python -m shortfall_ml.data.importers EXPORT.csv --participant ID")
    return _read_id(path)


def write_dataset_id(folder: str | Path, dataset_id: str) -> Path:
    """Record the dataset id in a participant folder. A folder holds one dataset."""
    folder = Path(folder)
    path = folder / DATASET_FILE
    if not isinstance(dataset_id, str) or not DATASET_ID_RE.fullmatch(dataset_id):
        raise MissingDatasetId(f"no dataset id: {dataset_id!r} is not one; nothing written to {folder}")
    if path.exists():
        there = participant_dataset_id(folder)
        if there != dataset_id:
            raise BankImportError(f"{folder} holds dataset {there}; this export is from {dataset_id}. "
                                  f"Import it under another participant id")
        return path
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"dataset_id": dataset_id}, indent=2) + "\n")
    return path


@dataclass
class ImportResult:
    transactions: pd.DataFrame          # account_id, date, amount, description
    opening_balance: float
    opening_source: str                 # beginning_row | balance_column | current_balance
    report: dict = field(default_factory=dict)


# --------------------------------------------------------------------------- parsing helpers

def _norm(h: str) -> str:
    return re.sub(r"\s+", " ", (h or "").strip().strip('"').lower())


def _pick(headers: list[str], candidates: list[str]) -> int | None:
    for c in candidates:
        if c in headers:
            return headers.index(c)
    return None


def parse_amount(value) -> float:
    """'$1,234.56' -> 1234.56; '(45.00)' or '-$45' -> -45.0; '' -> nan."""
    s = str(value).strip().replace("$", "").replace(",", "").replace(" ", "")
    if s in {"", "nan", "None", "-"}:
        return float("nan")
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    try:
        x = float(s)
    except ValueError:
        return float("nan")
    return -abs(x) if neg else x


def parse_dates(values: pd.Series) -> pd.Series:
    """Accepts MM/DD/YYYY, MM/DD/YY, YYYY-MM-DD, and timestamps with a trailing zone (Cash App)."""
    s = values.astype(str).str.strip().str.replace(r"\s+[A-Z]{2,4}$", "", regex=True)
    out = pd.to_datetime(s, format="%m/%d/%Y", errors="coerce")
    for fmt in ("%m/%d/%y", "%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        missing = out.isna()
        if not missing.any():
            break
        out[missing] = pd.to_datetime(s[missing], format=fmt, errors="coerce")
    return out.dt.normalize()


def _read_rows(path: str | Path) -> list[list[str]]:
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    return [row for row in csv.reader(io.StringIO(text))]


def _find_header(rows: list[list[str]]) -> int | None:
    """Index of the header row: has a date column and an amount-like column."""
    money = set(AMOUNT_COLS + DEBIT_COLS + CREDIT_COLS)
    for i, row in enumerate(rows[:40]):
        names = {_norm(c) for c in row}
        if names & set(DATE_COLS) and names & money:
            return i
    return None


# --------------------------------------------------------------------------- core

def read_export(path: str | Path, account_id: str, current_balance: float | None = None,
                flip_sign: bool = False, include_pending: bool = False) -> ImportResult:
    rows = _read_rows(path)
    if not rows:
        raise BankImportError(f"{path} is empty")
    h = _find_header(rows)
    if h is None:
        frame, layout = _headerless(rows), "headerless (Wells Fargo style)"
    else:
        frame, layout = _with_header(rows, h)

    report = {"file": Path(path).name, "layout": layout, "rows_read": len(frame)}
    if not include_pending and "status" in frame:
        pending = frame["status"].str.lower().str.contains("pending", na=False)
        report["pending_skipped"] = int(pending.sum())
        frame = frame[~pending]

    beginning = frame["description"].str.lower().str.startswith("beginning balance", na=False)
    begin_balance = frame.loc[beginning, "balance"].iloc[0] if beginning.any() and "balance" in frame else None
    frame = frame[~beginning]

    frame = frame.assign(date=parse_dates(frame["date"]))
    bad = frame["date"].isna() | frame["amount"].isna()
    report["rows_skipped_unreadable"] = int(bad.sum())
    frame = frame[~bad].copy()
    if frame.empty:
        raise BankImportError(f"no readable transactions in {path}: check that it is a checking-account CSV export")
    if flip_sign:
        frame["amount"] = -frame["amount"]

    # Put rows in time order, keeping the bank's order within a day. A file whose rows all
    # fall on one day shows no order by date; a running balance, if there is one, shows it.
    first, last = frame["date"].iloc[0], frame["date"].iloc[-1]
    if first > last or (first == last and _newest_first_by_balance(frame)):
        frame = frame.iloc[::-1]
    frame = frame.reset_index(drop=True)

    opening, source = _opening_balance(frame, begin_balance, current_balance, report)
    txns = pd.DataFrame({
        "account_id": account_id,
        "date": frame["date"],
        "amount": frame["amount"].round(2),
        "description": frame["description"].fillna("").str.strip(),
    })
    txns = validate_transactions(txns)
    report.update({
        "transactions": len(txns),
        "first_date": str(txns["date"].min().date()),
        "last_date": str(txns["date"].max().date()),
        "days_covered": int((txns["date"].max() - txns["date"].min()).days) + 1,
        "money_in": round(float(txns.loc[txns["amount"] > 0, "amount"].sum()), 2),
        "money_out": round(float(-txns.loc[txns["amount"] < 0, "amount"].sum()), 2),
        "opening_balance": round(opening, 2),
        "opening_source": source,
        "ending_balance": round(opening + float(txns["amount"].sum()), 2),
    })
    return ImportResult(txns, round(opening, 2), source, report)


def _with_header(rows: list[list[str]], h: int) -> tuple[pd.DataFrame, str]:
    headers = [_norm(c) for c in rows[h]]
    width = len(headers)
    body = [(r + [""] * width)[:width] for r in rows[h + 1:] if any(c.strip() for c in r)]
    col = lambda cands: _pick(headers, cands)  # noqa: E731
    i_date, i_desc, i_amt = col(DATE_COLS), col(DESC_COLS), col(AMOUNT_COLS)
    i_debit, i_credit, i_type = col(DEBIT_COLS), col(CREDIT_COLS), col(TYPE_COLS)
    i_bal, i_status = col(BALANCE_COLS), col(STATUS_COLS)
    extra = [i for i in (col([c]) for c in EXTRA_DESC_COLS) if i is not None]
    if i_date is None:
        raise BankImportError(f"no date column found in headers {rows[h]}")
    if i_amt is None and i_debit is None and i_credit is None:
        raise BankImportError(f"no amount, debit or credit column found in headers {rows[h]}")

    get = lambda i: [r[i] if i is not None else "" for r in body]  # noqa: E731
    frame = pd.DataFrame({"date": get(i_date)})
    desc = pd.Series(get(i_desc) if i_desc is not None else [""] * len(body))
    if i_type is not None and headers[i_type] == "transaction type" and i_desc is None:
        desc = pd.Series(get(i_type))  # Cash App: "Cash Card Debit", "P2P Received", ...
    for i in extra:
        part = pd.Series(get(i)).str.strip()
        desc = (desc.str.strip() + " " + part).where(part != "", desc)
    frame["description"] = desc.str.strip()

    if i_amt is not None:
        amount = pd.Series([parse_amount(v) for v in get(i_amt)])
        if i_type is not None and (amount.dropna() >= 0).all():
            kinds = pd.Series(get(i_type)).str.strip().str.lower()
            debit = kinds.apply(lambda k: any(w in k.split() for w in _DEBIT_WORDS))
            amount = amount.where(~debit, -amount.abs())
        frame["amount"] = amount
        layout = "signed amount"
    else:
        money = lambda i: pd.Series([parse_amount(v) for v in get(i)], dtype=float)  # noqa: E731
        debit = money(i_debit) if i_debit is not None else pd.Series(np.nan, index=frame.index)
        credit = money(i_credit) if i_credit is not None else pd.Series(np.nan, index=frame.index)
        amount = credit.fillna(0.0).abs() - debit.fillna(0.0).abs()
        frame["amount"] = amount.where(debit.notna() | credit.notna())  # neither filled = unreadable
        layout = "debit/credit columns"
    if i_bal is not None:
        frame["balance"] = [parse_amount(v) for v in get(i_bal)]
    if i_status is not None:
        frame["status"] = get(i_status)
    dropped = [rows[h][i] for i, name in enumerate(headers) if name in SENSITIVE_COLS]
    return frame, layout + (f" (dropped: {', '.join(dropped)})" if dropped else "")


def _headerless(rows: list[list[str]]) -> pd.DataFrame:
    """Wells Fargo style: date, amount, *, (blank), description."""
    body = [r for r in rows if r and _DATE_RE.match(r[0] or "")]
    if not body:
        raise BankImportError("could not find a header row or date-first rows; is this a bank CSV export?")
    return pd.DataFrame({
        "date": [r[0] for r in body],
        "amount": [parse_amount(r[1]) if len(r) > 1 else np.nan for r in body],
        "description": [r[-1] for r in body],
    })


def _balance_steps_ok(bal: np.ndarray, amt: np.ndarray) -> int:
    """How many rows' running balance equals the row before plus this row's amount."""
    return int(np.isclose(bal[1:], bal[:-1] + amt[1:], atol=0.015).sum())


def _newest_first_by_balance(frame: pd.DataFrame) -> bool:
    """For a file on one day: True when its running balance only adds up read bottom to top."""
    if "balance" not in frame or len(frame) < 2 or frame["balance"].isna().any():
        return False
    bal, amt = frame["balance"].to_numpy(float), frame["amount"].to_numpy(float)
    return _balance_steps_ok(bal[::-1], amt[::-1]) > _balance_steps_ok(bal, amt)


def _opening_balance(frame: pd.DataFrame, begin_balance, current_balance, report) -> tuple[float, str]:
    if begin_balance is not None and not np.isnan(begin_balance):
        return float(begin_balance), "beginning_row"
    if "balance" in frame and frame["balance"].notna().mean() > 0.9:
        bal, amt = frame["balance"].to_numpy(), frame["amount"].to_numpy()
        ok = np.isclose(bal[1:], bal[:-1] + amt[1:], atol=0.015)
        report["balance_column_consistency"] = round(float(ok.mean()), 3) if len(ok) else 1.0
        if not len(ok) or ok.mean() >= 0.9:
            return float(bal[0] - amt[0]), "balance_column"
    if current_balance is not None:
        return float(current_balance) - float(frame["amount"].sum()), "current_balance"
    raise BankImportError("this export has no running balance; rerun with --current-balance "
                       "(your balance today, after the last transaction in the file)")


# --------------------------------------------------------------------------- writing

MATCH_DAYS = 3  # a transaction may change date between exports (pending -> posted)


def merge_into(existing: pd.DataFrame | None, new: pd.DataFrame) -> pd.DataFrame:
    """Add a new export to an account's imported history without double-counting overlap.

    Rows dated outside the existing history are added. Rows inside it are added only if
    the history has no unmatched row with the same amount and description within
    ``MATCH_DAYS`` days (exact date tried first). So a transaction that posted late is
    kept, one that changed date between exports is not counted twice, and two identical
    purchases on one day stay two rows.
    """
    if existing is None or existing.empty:
        return new
    lo, hi = existing["date"].min(), existing["date"].max()
    pool: dict[tuple, list[pd.Timestamp]] = {}
    for r in existing.itertuples(index=False):
        pool.setdefault((round(float(r.amount), 2), r.description), []).append(r.date)
    keep = []
    for i, r in enumerate(new.itertuples(index=False)):
        if r.date < lo or r.date > hi:
            keep.append(i)
            continue
        dates = pool.get((round(float(r.amount), 2), r.description), [])
        near = [d for d in dates if abs((d - r.date).days) <= MATCH_DAYS]
        if not near:
            keep.append(i)
            continue
        dates.remove(min(near, key=lambda d: abs((d - r.date).days)))  # exact date first
    add = new.iloc[keep]
    return validate_transactions(pd.concat([existing, add], ignore_index=True))


def write_participant(result: ImportResult, out_dir: str | Path, dataset_id: str) -> dict:
    """Write or extend data/participants/<id>/{transactions,accounts}.csv and its dataset.json.

    ``dataset_id`` is the export's (``export_dataset_id``). Nothing is written when it is
    missing or differs from the one the folder already holds.
    """
    out = Path(out_dir)
    write_dataset_id(out, dataset_id)
    tx_path, ac_path = out / "transactions.csv", out / "accounts.csv"
    existing = validate_transactions(pd.read_csv(tx_path).drop(columns="txn_id")) if tx_path.exists() else None
    old_open = pd.read_csv(ac_path)["opening_balance"].iloc[0] if ac_path.exists() else None
    merged = merge_into(existing, result.transactions)

    # The opening balance belongs to whichever history starts first.
    if existing is not None and existing["date"].min() <= result.transactions["date"].min():
        opening = float(old_open)
    else:
        opening = result.opening_balance
    acct = result.transactions["account_id"].iloc[0]
    merged = merged.reset_index(drop=True)
    merged.insert(0, "txn_id", [f"{acct}-{i:06d}" for i in range(len(merged))])
    merged.to_csv(tx_path, index=False, date_format="%Y-%m-%d")
    validate_accounts(pd.DataFrame({"account_id": [acct], "opening_balance": [opening]})) \
        .to_csv(ac_path, index=False)
    return {"path": str(out), "dataset_id": dataset_id, "transactions": len(merged),
            "opening_balance": round(opening, 2),
            "first_date": str(merged["date"].min().date()), "last_date": str(merged["date"].max().date())}


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Import a bank CSV export for one participant.")
    p.add_argument("export", nargs="+", help="one or more CSV exports from the same account")
    p.add_argument("--participant", required=True, help="participant id, e.g. p01 (never a name)")
    p.add_argument("--out", default="data/participants", help="participants folder (never committed)")
    p.add_argument("--current-balance", type=float, default=None,
                   help="balance after the last transaction, if the export has no balance column")
    p.add_argument("--flip-sign", action="store_true", help="use if money in shows as negative")
    p.add_argument("--include-pending", action="store_true")
    args = p.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", args.participant):
        p.error("--participant must be a short id like p01, not a name")
    for path in args.export:
        try:
            dataset = export_dataset_id(path)
            res = read_export(path, args.participant, args.current_balance, args.flip_sign, args.include_pending)
            summary = write_participant(res, Path(args.out) / args.participant, dataset)
        except BankImportError as e:
            raise SystemExit(f"{path}: {e}")
        print("\n".join(f"  {k}: {v}" for k, v in res.report.items()))
        print(f"  dataset: {dataset}")
        print(f"-> {summary['path']}: {summary['transactions']} transactions, "
              f"{summary['first_date']} to {summary['last_date']}, opening balance {summary['opening_balance']}")
        if res.report["days_covered"] < 60:
            print("  warning: under 60 days of history; forecasts need about 90 days to be reliable")


if __name__ == "__main__":
    main()
