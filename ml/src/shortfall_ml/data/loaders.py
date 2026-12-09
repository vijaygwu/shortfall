"""Load transactions and rebuild daily balances."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .schema import validate_accounts, validate_transactions


def load_transactions(path: str | Path) -> pd.DataFrame:
    return validate_transactions(pd.read_csv(path))


def load_accounts(path: str | Path) -> pd.DataFrame:
    return validate_accounts(pd.read_csv(path))


def daily_net_flow(txns: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    """Net dollars per account per calendar day, with zero-flow days filled in.

    Returns a wide frame: index = date (every day from start to end), columns = account_id.
    """
    days = pd.date_range(start, end, freq="D")
    net = txns.groupby(["date", "account_id"])["amount"].sum().unstack("account_id")
    return net.reindex(days).fillna(0.0)


def daily_balances(txns: pd.DataFrame, accounts: pd.DataFrame,
                   start: pd.Timestamp | None = None, end: pd.Timestamp | None = None) -> pd.DataFrame:
    """End-of-day balance per account per day (wide: index = date, columns = account_id)."""
    start = pd.Timestamp(start) if start is not None else txns["date"].min()
    end = pd.Timestamp(end) if end is not None else txns["date"].max()
    net = daily_net_flow(txns, start, end)
    opening = accounts.set_index("account_id")["opening_balance"]
    net = net.reindex(columns=opening.index, fill_value=0.0)
    return net.cumsum() + opening
