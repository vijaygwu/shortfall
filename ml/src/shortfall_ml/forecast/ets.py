"""Exponential smoothing (ETS) of daily net flow with a weekly pattern."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from .core import ForecastResult, from_normal, history


def ets_forecast(net: pd.DataFrame, balances: pd.DataFrame, as_of: pd.Timestamp,
                 horizon: int = 14, train_days: int = 56, seed: int = 0) -> ForecastResult:
    """Fit additive weekly-seasonal ETS per account on the last ``train_days`` of net flow.

    The balance forecast is today's balance plus the cumulative forecast flow; its spread
    grows with the square root of the horizon from the in-sample residual spread.
    """
    hist = history(net, as_of, train_days)
    start = history(balances, as_of).iloc[-1].to_numpy()
    steps = np.arange(1, horizon + 1)
    mean = np.empty((horizon, hist.shape[1]))
    sd = np.empty_like(mean)
    for j, acct in enumerate(hist.columns):
        y = hist[acct].to_numpy()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                fit = ExponentialSmoothing(y, trend=None, seasonal="add", seasonal_periods=7,
                                           initialization_method="estimated").fit()
                fc, resid = fit.forecast(horizon), y - fit.fittedvalues
            except (ValueError, np.linalg.LinAlgError):
                fc, resid = np.full(horizon, y.mean()), y - y.mean()
        mean[:, j] = start[j] + np.cumsum(fc)
        sd[:, j] = np.std(resid) * np.sqrt(steps)
    return from_normal("ets", as_of, hist.columns, mean, sd, seed=seed)
