"""Main Stage A model: known schedule + simulated irregular flows.

For each account at ``as_of``:

1. Detect recurring bills and paychecks from the history (recurring.detect_recurring).
2. Place them on their expected dates over the horizon, with amount noise from each
   stream's own history (pay varies, rent does not).
3. Everything else (irregular income, everyday spending, shocks, fees) is the residual.
   Future residual flows are drawn as whole weeks from the last ``lookback_days``,
   aligned by weekday, so weekend spending and heavy or light weeks carry forward.
4. Repeat ``n_sims`` times and summarize the balance paths as P10/P50/P90 plus the
   chance of going below $0 within 7 and 14 days.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..recurring import detect_recurring, scheduled_flows
from .core import ForecastResult, forecast_dates, from_paths, history


def residual_net(txns: pd.DataFrame, streams: pd.DataFrame, accounts: pd.Index,
                 start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    """Daily net flow (date x account) of transactions that are not in a detected stream."""
    t = txns[(txns["date"] >= start) & (txns["date"] <= end)]
    keys = streams.assign(_rec=True)[["account_id", "merchant", "kind", "_rec"]]
    t = t.assign(kind=np.where(t["amount"] > 0, "income", "bill"))
    t = t.merge(keys, on=["account_id", "merchant", "kind"], how="left")
    t = t[t["_rec"].isna()]
    days = pd.date_range(start, end, freq="D")
    wide = t.groupby(["date", "account_id"])["amount"].sum().unstack("account_id")
    return wide.reindex(index=days, columns=accounts).fillna(0.0)


def _block_draws(resid: pd.DataFrame, dates: pd.DatetimeIndex, n_sims: int,
                 rng: np.random.Generator, block: int = 7) -> np.ndarray:
    """Fill the horizon with blocks of consecutive past residual days.

    Each block starts on a past day with the same weekday as the forecast day it fills,
    so weekday patterns line up. ``block=1`` gives independent weekday-matched days.
    """
    r = resid.to_numpy()
    weekdays = resid.index.weekday.to_numpy()
    n_days, horizon = len(r), len(dates)
    idx = np.empty((n_sims, horizon), dtype=int)
    for h0 in range(0, horizon, block):
        length = min(block, horizon - h0)
        starts = np.flatnonzero((weekdays == dates[h0].weekday()) & (np.arange(n_days) + length <= n_days))
        if starts.size == 0:
            starts = np.arange(max(n_days - length + 1, 1))
        chosen = rng.choice(starts, size=n_sims)
        idx[:, h0:h0 + length] = np.minimum(chosen[:, None] + np.arange(length), n_days - 1)
    return r[idx]


def simulate_forecast(txns: pd.DataFrame, balances: pd.DataFrame, as_of: pd.Timestamp,
                      horizon: int = 14, n_sims: int = 500, lookback_days: int = 56,
                      seed: int = 0, streams: pd.DataFrame | None = None,
                      block_days: int = 7) -> ForecastResult:
    """``txns`` needs a ``merchant`` column; ``balances`` is date x account end-of-day balance."""
    as_of = pd.Timestamp(as_of)
    rng = np.random.default_rng(seed)
    accounts = balances.columns
    a_index = {a: j for j, a in enumerate(accounts)}
    hist_txns = txns[txns["date"] <= as_of]
    if streams is None:
        streams = detect_recurring(hist_txns)
    dates = forecast_dates(as_of, horizon)

    # 1-2. Scheduled recurring flows with per-stream amount noise.
    flows = scheduled_flows(streams, dates[0], horizon)
    sched = np.zeros((n_sims, horizon, len(accounts)))
    if not flows.empty:
        sd_map = streams.set_index(["account_id", "merchant", "kind"])["amount_sd"]
        sd = flows.set_index(["account_id", "merchant", "kind"]).index.map(sd_map).to_numpy(dtype=float)
        amt = flows["amount"].to_numpy()
        draws = amt + rng.standard_normal((n_sims, len(flows))) * np.nan_to_num(sd)
        draws = np.where(amt > 0, np.maximum(draws, 0), np.minimum(draws, 0))  # keep the sign
        day_idx = (flows["date"] - dates[0]).dt.days.to_numpy()
        acct_idx = flows["account_id"].map(a_index).to_numpy()
        np.add.at(sched, (slice(None), day_idx, acct_idx), draws)

    # 3. Residual flows drawn as whole past weeks (block bootstrap), weekday-aligned, so a
    #    heavy or light week carries through instead of averaging out day by day.
    lb_start = max(as_of - pd.Timedelta(days=lookback_days - 1), txns["date"].min())
    resid = residual_net(hist_txns, streams, accounts, lb_start, as_of)
    irregular = _block_draws(resid, dates, n_sims, rng, block=block_days)  # [sims, horizon, accounts]

    # 4. Balance paths.
    start = history(balances, as_of).iloc[-1].to_numpy()
    paths = start + np.cumsum(sched + irregular, axis=1)
    return from_paths("simulation", as_of, accounts, paths)
