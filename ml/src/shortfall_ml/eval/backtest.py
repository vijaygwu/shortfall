"""Rolling-origin backtest: forecast as of past dates using only the data before them.

Forecast dates start once ``min_history_days`` of data exist and repeat every
``step_days`` while a full ``horizon`` of actuals remains.
"""
from __future__ import annotations

from typing import Callable

import pandas as pd

from ..forecast import ForecastResult, ets_forecast, repeat_last_week, simulate_forecast
from ..forecast.simulate import fit_range_scale, range_scale, unscaled
from ..recurring import detect_recurring

METHODS = ("repeat_last_week", "ets", "simulation")


def origins(balances: pd.DataFrame, min_history_days: int = 60, step_days: int = 7,
            horizon: int = 14) -> list[pd.Timestamp]:
    first = balances.index[0] + pd.Timedelta(days=min_history_days - 1)
    last = balances.index[-1] - pd.Timedelta(days=horizon)
    return list(pd.date_range(first, last, freq=f"{step_days}D"))


def _rows(result: ForecastResult, balances: pd.DataFrame) -> pd.DataFrame:
    """Per-account forecast vs. actual for one forecast date."""
    as_of, dates = result.as_of, result.dates
    actual = balances.loc[dates].T                       # accounts x horizon
    start = balances.loc[as_of]
    err = (result.p50 - actual).abs()
    inside = (actual >= result.p10) & (actual <= result.p90)
    return pd.DataFrame({
        "method": result.method,
        "as_of": as_of,
        "start_balance": start,
        "mae": err.mean(axis=1),
        "abs_err_day7": err.iloc[:, 6],
        "abs_err_day14": err.iloc[:, -1],
        "coverage": inside.mean(axis=1),
        "prob_short_7": result.prob_short_7,
        "prob_short_14": result.prob_short_14,
        "actual_short_7": actual.iloc[:, :7].min(axis=1) < 0,
        "actual_short_14": actual.min(axis=1) < 0,
    }).rename_axis("account_id").reset_index()


def run_backtest(txns: pd.DataFrame, balances: pd.DataFrame, net: pd.DataFrame,
                 methods: tuple[str, ...] = METHODS, history_days: int | None = None,
                 horizon: int = 14, step_days: int = 7, min_history_days: int = 60,
                 n_sims: int = 500, seed: int = 0,
                 progress: Callable[[str], None] | None = None,
                 sim_options: dict | None = None, calibrate_range: bool = True,
                 target_coverage: float = 0.80, reference: tuple[pd.DataFrame, pd.DataFrame] | None = None
                 ) -> pd.DataFrame:
    """Run every method at every forecast date; one row per (method, date, account).

    ``history_days`` limits the data each forecast may use to the most recent N days.
    None = all data so far. ``sim_options`` are passed to ``simulate_forecast``.
    ``calibrate_range`` widens or narrows each simulation forecast by the factor that
    would have hit ``target_coverage`` on earlier forecasts already matured at that date.

    ``reference`` = (transactions, balances) of a separate synthetic population. When given,
    pooled shocks, income drops and the range calibration come from it, as in ``run.py``,
    instead of from the accounts being scored.

    Forecasts dated before an account's first transaction are left out: the account is
    not open yet, and its flat zero balance would score as a perfect forecast.
    """
    rows = []
    past_sims: list[ForecastResult] = []
    sim_options = dict(sim_options or {})
    if reference is not None:
        ref_tx, ref_bal = reference
        sim_options["pool_txns"] = ref_tx
    for i, as_of in enumerate(origins(balances, min_history_days, step_days, horizon)):
        lo = as_of - pd.Timedelta(days=history_days - 1) if history_days else balances.index[0]
        window = txns[(txns["date"] >= lo) & (txns["date"] <= as_of)]
        streams = detect_recurring(window) if "simulation" in methods else None
        for m in methods:
            if m == "repeat_last_week":
                r = repeat_last_week(net, balances, as_of, horizon)
            elif m == "ets":
                r = ets_forecast(net, balances, as_of, horizon, seed=seed + i)
            elif m == "simulation":
                if not calibrate_range:
                    scale = None
                elif reference is not None:
                    scale = fit_range_scale(ref_tx, ref_bal, as_of, seed=seed + i, n_sims=n_sims, target=target_coverage,
                                            **{k: v for k, v in sim_options.items() if k != "pool_txns"})
                else:
                    scale = range_scale(past_sims, balances, as_of, target_coverage)
                r = simulate_forecast(window, balances, as_of, horizon, n_sims=n_sims,
                                      seed=seed + i, streams=streams, spread_scale=scale,
                                      **sim_options)
                if calibrate_range and reference is None:
                    past_sims.append(unscaled(r, scale))
            else:
                raise ValueError(f"unknown method {m}")
            rows.append(_rows(r, balances))
        if progress:
            progress(f"{as_of.date()} done ({i + 1})")
    out = pd.concat(rows, ignore_index=True)
    opened = txns.groupby("account_id")["date"].min()
    out = out[out["as_of"] >= out["account_id"].map(opened)].reset_index(drop=True)
    out["eligible"] = out["start_balance"] >= 0  # shortfall metrics: only accounts not already negative
    return out


def summarize(bt: pd.DataFrame) -> pd.DataFrame:
    """Accuracy per method: dollar error and range coverage."""
    g = bt.groupby("method")
    return pd.DataFrame({
        "mae_$": g["mae"].mean().round(0),
        "median_abs_err_day7_$": g["abs_err_day7"].median().round(0),
        "median_abs_err_day14_$": g["abs_err_day14"].median().round(0),
        "p10_p90_coverage": g["coverage"].mean().round(3),
    }).reindex([m for m in METHODS if m in bt["method"].unique()])
