"""Shared forecast types and helpers.

Every forecaster takes data up to ``as_of`` (inclusive) and forecasts end-of-day
balances for the next ``horizon`` days (``as_of + 1`` ... ``as_of + horizon``).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class ForecastResult:
    method: str
    as_of: pd.Timestamp
    dates: pd.DatetimeIndex
    p10: pd.DataFrame   # index = account_id, columns = forecast dates
    p50: pd.DataFrame
    p90: pd.DataFrame
    prob_short_7: pd.Series   # chance the balance goes below $0 within 7 days
    prob_short_14: pd.Series  # ... within 14 days

    @property
    def horizon(self) -> int:
        return len(self.dates)


def forecast_dates(as_of: pd.Timestamp, horizon: int) -> pd.DatetimeIndex:
    return pd.date_range(pd.Timestamp(as_of) + pd.Timedelta(days=1), periods=horizon, freq="D")


def history(wide: pd.DataFrame, as_of: pd.Timestamp, days: int | None = None) -> pd.DataFrame:
    """Rows of a date-indexed wide frame up to as_of (inclusive), optionally the last ``days``."""
    h = wide.loc[: pd.Timestamp(as_of)]
    return h.iloc[-days:] if days else h


def from_paths(method: str, as_of: pd.Timestamp, accounts: pd.Index, paths: np.ndarray) -> ForecastResult:
    """Summarize simulated balance paths shaped [sims, horizon, accounts]."""
    dates = forecast_dates(as_of, paths.shape[1])
    q10, q50, q90 = np.quantile(paths, [0.1, 0.5, 0.9], axis=0)
    mk = lambda q: pd.DataFrame(q.T, index=accounts, columns=dates)  # noqa: E731
    p7 = (paths[:, :7, :].min(axis=1) < 0).mean(axis=0)
    p14 = (paths.min(axis=1) < 0).mean(axis=0)
    return ForecastResult(method, pd.Timestamp(as_of), dates, mk(q10), mk(q50), mk(q90),
                          pd.Series(p7, index=accounts), pd.Series(p14, index=accounts))


def from_normal(method: str, as_of: pd.Timestamp, accounts: pd.Index,
                mean: np.ndarray, sd: np.ndarray, n_sims: int = 400, seed: int = 0) -> ForecastResult:
    """Range and shortfall chance for a forecast given as per-day mean and sd [horizon, accounts].

    Paths are drawn as mean + sd * z with one z per path (fully correlated across days),
    which matches how cumulative errors behave for a balance.
    """
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n_sims, 1, mean.shape[1]))
    return from_paths(method, as_of, accounts, mean[None, :, :] + sd[None, :, :] * z)
