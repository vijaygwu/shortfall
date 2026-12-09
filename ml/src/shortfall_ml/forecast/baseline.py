"""Baseline to beat: assume the next two weeks repeat the last week."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .core import ForecastResult, from_paths, history


def repeat_last_week(net: pd.DataFrame, balances: pd.DataFrame, as_of: pd.Timestamp,
                     horizon: int = 14) -> ForecastResult:
    """Point forecast: future daily flows = the same weekday's flow from the last 7 days.

    It has no range, so P10 = P50 = P90 and the shortfall chance is 0 or 1.
    """
    last7 = history(net, as_of, 7).to_numpy()          # [7, accounts]
    reps = int(np.ceil(horizon / 7))
    flows = np.tile(last7, (reps, 1))[:horizon]        # same weekday order continues
    start = history(balances, as_of).iloc[-1].to_numpy()
    path = start + np.cumsum(flows, axis=0)            # [horizon, accounts]
    return from_paths("repeat_last_week", as_of, net.columns, path[None, :, :])
