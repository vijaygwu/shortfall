"""The transaction schema shared by the generator's tables and the exports imported from them.

Every source (the synthetic generator, a bank-style CSV export the export writer made
from it, a simulated or sandbox aggregator in later stages) is converted to this
shape before any modelling code sees it:

    account_id   str        stable id for one synthetic account
    date         datetime64 posting date (day resolution)
    amount       float      signed dollars: + money in, - money out
    description  str        raw bank description, e.g. "REELHAVEN.COM 866-579"

Accounts carry an opening balance so the daily balance can be rebuilt:

    account_id       str
    opening_balance  float  balance at the start of the first day
"""
from __future__ import annotations

import pandas as pd

TXN_COLUMNS = ["account_id", "date", "amount", "description"]
ACCOUNT_COLUMNS = ["account_id", "opening_balance"]


class SchemaError(ValueError):
    """Raised when a table does not match the schema."""


def validate_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Check columns and types; return a clean copy sorted by account and date."""
    missing = [c for c in TXN_COLUMNS if c not in df.columns]
    if missing:
        raise SchemaError(f"transactions missing columns: {missing}")
    out = df.copy()
    out["account_id"] = out["account_id"].astype(str)
    out["date"] = pd.to_datetime(out["date"]).dt.normalize()
    out["amount"] = pd.to_numeric(out["amount"], errors="raise").astype(float)
    out["description"] = out["description"].fillna("").astype(str)
    if out["amount"].isna().any():
        raise SchemaError("transactions contain missing amounts")
    return out.sort_values(["account_id", "date"], kind="stable").reset_index(drop=True)


def validate_accounts(df: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in ACCOUNT_COLUMNS if c not in df.columns]
    if missing:
        raise SchemaError(f"accounts missing columns: {missing}")
    out = df.copy()
    out["account_id"] = out["account_id"].astype(str)
    out["opening_balance"] = pd.to_numeric(out["opening_balance"], errors="raise").astype(float)
    if out["account_id"].duplicated().any():
        raise SchemaError("duplicate account_id in accounts")
    return out.reset_index(drop=True)
