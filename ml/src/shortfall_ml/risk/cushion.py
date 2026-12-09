"""Low-cushion warning (fix 3 in docs/plans/ml-hard-scenarios.md). Experimental: off by default.

Some shortfalls nobody can forecast: a tow or an ER bill has no sign in the history. The
only warning that helps is about the cushion: a balance too thin to absorb one. The rule
warns when today's balance is under ``weeks`` of the account's usual spending, measured
as its outflow over the last ``lookback`` days. It adds to the forecast's warning; it never
removes one.

Nothing in ``run.py``, the demo or the batch report uses it yet: whether Stage A gates
expense clusters at all is Stage A's decision 2. ``ml/scripts/cushion_trial.py`` measures
what it costs.
"""
from __future__ import annotations

import pandas as pd

LOOKBACK_DAYS = 28


def weekly_outflow(txns: pd.DataFrame, dates: pd.DatetimeIndex, lookback: int = LOOKBACK_DAYS) -> pd.DataFrame:
    """Mean weekly outflow (dollars, positive) over the ``lookback`` days ending on each date.

    Rows are dates, columns accounts. Uses only transactions on or before each date.
    """
    out = txns[txns["amount"] < 0]
    daily = (-out.pivot_table(index="date", columns="account_id", values="amount", aggfunc="sum"))
    full = pd.date_range(min(daily.index.min(), dates.min()), dates.max(), freq="D")
    daily = daily.reindex(full, fill_value=0.0).reindex(columns=sorted(txns["account_id"].unique()), fill_value=0.0)
    daily = daily.fillna(0.0)
    return (daily.rolling(lookback, min_periods=1).sum() * 7 / lookback).reindex(dates)


def low_cushion(balance: pd.Series, outflow: pd.Series, weeks: float) -> pd.Series:
    """True where ``balance`` is under ``weeks`` of usual weekly spending."""
    return balance < weeks * outflow


def with_cushion(bt: pd.DataFrame, txns: pd.DataFrame, weeks: float,
                 lookback: int = LOOKBACK_DAYS) -> pd.DataFrame:
    """Backtest rows with the cushion rule folded into the warning.

    Where the rule fires, ``prob_short_7`` is set to 1, so any threshold counts it as a
    warning and the usual reports (``alert_metrics``, ``scenario_report``) score the
    combined rule unchanged. ``cushion`` marks the rows the rule fired on.
    """
    dates = pd.DatetimeIndex(sorted(bt["as_of"].unique()))
    wk = weekly_outflow(txns, dates, lookback).stack().rename("weekly_outflow")
    wk.index.names = ["as_of", "account_id"]
    out = bt.merge(wk.reset_index(), on=["as_of", "account_id"], how="left")
    fire = low_cushion(out["start_balance"], out["weekly_outflow"].fillna(0.0), weeks)
    out["cushion"] = fire
    out["prob_short_7"] = out["prob_short_7"].where(~fire, 1.0)
    return out
