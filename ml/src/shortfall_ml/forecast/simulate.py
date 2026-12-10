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

Options that make the range honest about what one account's recent history hasn't
shown (see docs/plans/ml-forecast-range.md). Pooled statistics use only data up to
``as_of``, from ``pool_txns`` (a reference population) or, by default, every account
passed in. Forecasting one account alone? Pass a population as ``pool_txns``, or its
precomputed ``pool_stats`` as ``pool`` (see ``forecast.reference``).

- ``pooled_shocks``: large one-off expenses are taken out of the account's own history
  and added back at the rate and sizes seen across all accounts.
- ``income_disruption``: in the share of paths matching how often two weeks of income
  fell below half its usual level across all accounts, that account's income is scaled
  by a factor drawn from those observed drops.
- ``recency_half_life``: residual weeks are drawn with weights that halve every N days,
  so a longer ``lookback_days`` adds variety without letting old weeks dominate.
- ``spread_scale``: one factor per horizon day that stretches every path's distance
  from the median, learned from past forecasts by ``range_scale`` (calibration). The
  median is unchanged; the range and the chance of going below $0 change with it.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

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


SHOCK_MIN_DOLLARS = 150.0
SHOCK_MIN_MULTIPLE = 5.0      # a shock is at least this many times the account's typical purchase
POOL_DAYS = 180               # how far back pooled statistics look
DISRUPTION_RATIO = 0.5        # two weeks of income below half the usual level
MIN_POOL_SAMPLES = 50


def _nonrecurring(txns: pd.DataFrame, streams: pd.DataFrame) -> pd.DataFrame:
    keys = streams.assign(_rec=True)[["account_id", "merchant", "kind", "_rec"]]
    t = txns.assign(kind=np.where(txns["amount"] > 0, "income", "bill"))
    t = t.merge(keys, on=["account_id", "merchant", "kind"], how="left")
    return t[t["_rec"].isna()].drop(columns=["_rec", "kind"])


def _shock_mask(t: pd.DataFrame) -> pd.Series:
    """Large one-off outflows: >= $150 and >= 5x the account's median purchase size."""
    out = t["amount"] < 0
    med = (-t.loc[out, "amount"]).groupby(t.loc[out, "account_id"]).median()
    limit = np.maximum(SHOCK_MIN_DOLLARS, SHOCK_MIN_MULTIPLE * t["account_id"].map(med).fillna(np.inf))
    return out & (-t["amount"] >= limit)


def pooled_shock_stats(nonrec: pd.DataFrame, n_accounts: int, as_of: pd.Timestamp) -> tuple[float, np.ndarray]:
    """Daily chance of a shock per account, and the observed shock sizes (positive dollars)."""
    lo = as_of - pd.Timedelta(days=POOL_DAYS - 1)
    w = nonrec[(nonrec["date"] >= lo) & (nonrec["date"] <= as_of)]
    if w.empty or n_accounts == 0:
        return 0.0, np.array([])
    sizes = -w.loc[_shock_mask(w), "amount"].to_numpy()
    days = (as_of - max(lo, w["date"].min())).days + 1
    return len(sizes) / (n_accounts * days), sizes


def pooled_income_drops(txns: pd.DataFrame, as_of: pd.Timestamp, step: int = 7) -> tuple[float, np.ndarray]:
    """Share of (account, fortnight) windows whose income fell below half the trailing
    8-week level, and the ratios observed in those windows. Uses only data up to as_of."""
    inc = txns[(txns["amount"] > 0) & (txns["date"] <= as_of)]
    if inc.empty:
        return 0.0, np.array([])
    lo = max(inc["date"].min(), as_of - pd.Timedelta(days=POOL_DAYS - 1))
    days = pd.date_range(lo, as_of, freq="D")
    daily = inc.groupby(["date", "account_id"])["amount"].sum().unstack("account_id").reindex(days).fillna(0.0)
    c = np.vstack([np.zeros((1, daily.shape[1])), np.cumsum(daily.to_numpy(), axis=0)])
    ratios = []
    for t in range(56, len(days) - 14 + 1, step):
        trailing = (c[t] - c[t - 56]) / 4.0           # usual two weeks
        nxt = c[t + 14] - c[t]
        ok = trailing > 0
        ratios.append(nxt[ok] / trailing[ok])
    r = np.concatenate(ratios) if ratios else np.array([])
    if r.size < MIN_POOL_SAMPLES:
        return 0.0, np.array([])
    tail = r[r < DISRUPTION_RATIO]
    return tail.size / r.size, tail


@dataclass(frozen=True)
class PoolStats:
    """Pooled statistics for one forecast date: shock rate and sizes, income-drop share
    and ratios. Computing them means running recurring detection on the whole pool, so
    a live forecast computes them once per date and passes them in."""
    shock_rate: float
    shock_sizes: np.ndarray
    drop_share: float
    drop_ratios: np.ndarray


def pool_stats(pool_txns: pd.DataFrame, as_of: pd.Timestamp) -> PoolStats:
    """Pooled statistics from a population's transactions up to ``as_of`` (no look-ahead)."""
    as_of = pd.Timestamp(as_of)
    pool = pool_txns[pool_txns["date"] <= as_of]
    nonrec = _nonrecurring(pool, detect_recurring(pool))
    rate, sizes = pooled_shock_stats(nonrec, pool["account_id"].nunique(), as_of)
    share, drops = pooled_income_drops(pool, as_of)
    return PoolStats(rate, sizes, share, drops)


def account_rngs(seed: int, as_of: pd.Timestamp, accounts) -> list[list[np.random.Generator]]:
    """Each account's own random streams, keyed by (seed, forecast date, account id).

    So an account's forecast is the same whether it is forecast alone, in a batch or in
    any chunk of one, and whatever other accounts are in the batch. Each account gets
    four independent streams, one per kind of draw: bill and pay amounts, past weeks,
    income drops, shocks.
    """
    day = int((pd.Timestamp(as_of).normalize() - pd.Timestamp("1970-01-01")).days)
    out = []
    for a in accounts:
        h = int.from_bytes(hashlib.sha256(str(a).encode()).digest()[:8], "little")
        out.append([np.random.default_rng(c) for c in np.random.SeedSequence([int(seed), day, h]).spawn(4)])
    return out


def _block_draws(resid: pd.DataFrame | np.ndarray, dates: pd.DatetimeIndex, n_sims: int,
                 rng, block: int = 7, index: pd.DatetimeIndex | None = None,
                 half_life: float | None = None, first: np.ndarray | None = None) -> np.ndarray:
    """Fill the horizon with blocks of consecutive past residual days, per account.

    Each block starts on a past day with the same weekday as the forecast day it fills,
    so weekday patterns line up. ``block=1`` gives independent weekday-matched days.
    ``resid`` may carry extra trailing dimensions (e.g. income and outflow parts); they
    are drawn with the same days. ``half_life`` weights recent start days more.

    ``first`` is each account's first open day (a row of ``resid``). Start days are drawn
    evenly from the account's own open days only, so an account that opened late never
    draws the days before it existed and does not lean on its first week. An account
    open less than a block draws any open day and wraps within its open days.

    ``rng`` is one generator per account (``account_rngs``), or a single generator
    used for every account in turn.
    """
    if isinstance(resid, pd.DataFrame):
        index, r = resid.index, resid.to_numpy()
    else:
        r = resid
    weekdays = index.weekday.to_numpy()
    n_days, horizon, n_acc = len(r), len(dates), r.shape[1]
    first = np.zeros(n_acc, dtype=int) if first is None else np.clip(np.asarray(first, dtype=int), 0, n_days - 1)
    rngs = rng if isinstance(rng, (list, tuple)) else [rng] * n_acc
    pos = np.arange(n_days)
    out = np.empty((n_sims, horizon, *r.shape[1:]), dtype=r.dtype)
    for j in range(n_acc):
        f = first[j]
        span = n_days - f
        idx = np.empty((n_sims, horizon), dtype=int)
        for h0 in range(0, horizon, block):
            length = min(block, horizon - h0)
            starts = pos[(pos >= f) & (weekdays == dates[h0].weekday()) & (pos + length <= n_days)]
            wrap = starts.size == 0
            if wrap:
                starts = pos[f:]
            p = None
            if half_life:
                w = 0.5 ** (((n_days - 1) - starts) / half_life)
                p = w / w.sum()
            chosen = rngs[j].choice(starts, size=n_sims, p=p)
            run = chosen[:, None] + np.arange(length)
            idx[:, h0:h0 + length] = f + (run - f) % span if wrap else run
        out[:, :, j] = r[idx, j]
    return out


def simulate_forecast(txns: pd.DataFrame, balances: pd.DataFrame, as_of: pd.Timestamp,
                      horizon: int = 14, n_sims: int = 500, lookback_days: int = 56,
                      seed: int = 0, streams: pd.DataFrame | None = None,
                      block_days: int = 7, pooled_shocks: bool = True,
                      income_disruption: bool = True,
                      recency_half_life: float | None = None,
                      spread_scale: np.ndarray | None = None,
                      pool_txns: pd.DataFrame | None = None,
                      pool: PoolStats | None = None) -> ForecastResult:
    """``txns`` needs a ``merchant`` column; ``balances`` is date x account end-of-day balance."""
    as_of = pd.Timestamp(as_of)
    accounts = balances.columns
    rngs = account_rngs(seed, as_of, accounts)   # every draw for an account comes from its own streams
    n_acc = len(accounts)
    a_index = {a: j for j, a in enumerate(accounts)}
    hist_txns = txns[txns["date"] <= as_of]
    if streams is None:
        streams = detect_recurring(hist_txns)
    dates = forecast_dates(as_of, horizon)

    # 1-2. Scheduled recurring flows with per-stream amount noise.
    flows = scheduled_flows(streams, dates[0], horizon)
    sched = np.zeros((n_sims, horizon, n_acc))
    if not flows.empty:
        sd_map = streams.set_index(["account_id", "merchant", "kind"])["amount_sd"]
        flows = flows.assign(_sd=flows.set_index(["account_id", "merchant", "kind"]).index.map(sd_map).to_numpy(dtype=float))
        # Within an account, flows in date order; the name breaks ties only.
        flows = flows.sort_values(["account_id", "date", "kind", "amount", "merchant"], kind="stable")
        for acct, f in flows.groupby("account_id", sort=False):
            j = a_index[acct]
            amt = f["amount"].to_numpy()
            draws = amt + rngs[j][0].standard_normal((n_sims, len(f))) * np.nan_to_num(f["_sd"].to_numpy())
            draws = np.where(amt > 0, np.maximum(draws, 0), np.minimum(draws, 0))  # keep the sign
            day_idx = (f["date"] - dates[0]).dt.days.to_numpy()
            np.add.at(sched[:, :, j], (slice(None), day_idx), draws)

    # 3. Residual flows drawn as whole past weeks (block bootstrap), weekday-aligned, so a
    #    heavy or light week carries through instead of averaging out day by day.
    lb_start = max(as_of - pd.Timedelta(days=lookback_days - 1), txns["date"].min())
    opened = hist_txns.groupby("account_id")["date"].min().reindex(accounts)
    first = ((opened - lb_start).dt.days.fillna(0).clip(lower=0)).to_numpy(dtype=int)
    if not (pooled_shocks or income_disruption):
        resid = residual_net(hist_txns, streams, accounts, lb_start, as_of)
        irregular = _block_draws(resid, dates, n_sims, [g[1] for g in rngs], block=block_days,
                                 half_life=recency_half_life, first=first)  # [sims, horizon, accounts]
    else:
        nonrec = _nonrecurring(hist_txns, streams)
        if pool is None:
            if pool_txns is not None:
                pool = pool_stats(pool_txns, as_of)
            else:  # pool over the accounts passed in
                rate, sizes = pooled_shock_stats(nonrec, len(accounts), as_of)
                pool = PoolStats(rate, sizes, *pooled_income_drops(hist_txns, as_of))
        own = nonrec[nonrec["date"] >= lb_start]
        if pooled_shocks:
            own = own[~_shock_mask(own)]
        days = pd.date_range(lb_start, as_of, freq="D")
        parts = [own[own["amount"] > 0], own[own["amount"] <= 0]]
        wide = [p.groupby(["date", "account_id"])["amount"].sum().unstack("account_id")
                 .reindex(index=days, columns=accounts).fillna(0.0).to_numpy() for p in parts]
        both = _block_draws(np.stack(wide, axis=-1), dates, n_sims, [g[1] for g in rngs], block=block_days,
                            index=days, half_life=recency_half_life,
                            first=first)  # [sims, horizon, accounts, 2]
        irr_in, irr_out = both[..., 0], both[..., 1]
        if income_disruption:
            p_drop, drops = pool.drop_share, pool.drop_ratios
            if p_drop > 0 and drops.size:
                factor = np.ones((n_sims, n_acc))
                for j in range(n_acc):
                    g = rngs[j][2]
                    hit = g.random(n_sims) < p_drop
                    factor[:, j] = np.where(hit, g.choice(drops, size=n_sims), 1.0)
                irr_in = irr_in * factor[:, None, :]
                sched = np.where(sched > 0, sched * factor[:, None, :], sched)
        if pooled_shocks:
            rate, sizes = pool.shock_rate, pool.shock_sizes
            if rate > 0 and sizes.size:
                shock = np.zeros((n_sims, len(dates), n_acc))
                for j in range(n_acc):
                    g = rngs[j][3]
                    hits = g.random((n_sims, len(dates))) < rate
                    shock[:, :, j] = np.where(hits, g.choice(sizes, size=hits.shape), 0.0)
                irr_out = irr_out - shock
        irregular = irr_in + irr_out

    # 4. Balance paths.
    start = history(balances, as_of).iloc[-1].to_numpy()
    paths = start + np.cumsum(sched + irregular, axis=1)
    if spread_scale is not None:
        med = np.median(paths, axis=0, keepdims=True)
        paths = med + np.asarray(spread_scale, dtype=float)[None, :, None] * (paths - med)
    return from_paths("simulation", as_of, accounts, paths)


def range_scale(past: list[ForecastResult], balances: pd.DataFrame, as_of: pd.Timestamp,
                target: float = 0.80, lo: float = 0.5, hi: float = 4.0) -> np.ndarray | None:
    """Per-horizon-day factor that would have given ``target`` P10-P90 coverage on past
    forecasts whose outcomes are known by ``as_of``. None until any have matured.

    Uses only actual balances on or before ``as_of``, so it never looks ahead.
    """
    if not past:
        return None
    horizon = past[-1].horizon
    known = balances.loc[: pd.Timestamp(as_of)]
    scales = np.ones(horizon)
    any_matured = False
    for h in range(horizon):
        d_lo, d_hi, dev = [], [], []
        for r in past:
            day = r.dates[h]
            if day > as_of or day not in known.index:
                continue
            accts = r.p50.index
            act = known.loc[day, accts].to_numpy()
            p50 = r.p50.iloc[:, h].to_numpy()
            d_lo.append(np.maximum(p50 - r.p10.iloc[:, h].to_numpy(), 1e-6))
            d_hi.append(np.maximum(r.p90.iloc[:, h].to_numpy() - p50, 1e-6))
            dev.append(act - p50)
        if not dev:
            continue
        any_matured = True
        d_lo, d_hi, dev = map(np.concatenate, (d_lo, d_hi, dev))
        # Each outcome is covered once the band is stretched by at least `need`; the target
        # quantile of those is the smallest stretch that covers that share of outcomes.
        need = np.where(dev < 0, -dev / d_lo, dev / d_hi)
        scales[h] = float(np.clip(np.quantile(need, target), lo, hi))
    return scales if any_matured else None


def fit_range_scale(txns: pd.DataFrame, balances: pd.DataFrame, as_of: pd.Timestamp,
                    n_past: int = 4, step_days: int = 7, horizon: int = 14, n_sims: int = 300,
                    seed: int = 0, target: float = 0.80, pools=None, **sim_kwargs) -> np.ndarray | None:
    """Calibration for a live forecast: forecast the population at ``n_past`` earlier dates
    whose outcomes are known by ``as_of``, then fit ``range_scale`` on them.

    ``txns`` and ``balances`` should cover a population (all demo customers, or a
    synthetic reference set), not one account: one account gives too few outcomes.
    ``pools`` maps a date to that population's ``PoolStats`` (e.g. cached ones); without
    it, each past forecast pools over the population itself, which gives the same numbers.
    """
    as_of = pd.Timestamp(as_of)
    first = balances.index[0] + pd.Timedelta(days=28)
    origins = [as_of - pd.Timedelta(days=horizon + step_days * k) for k in range(n_past)]
    origins = [o for o in origins if o >= first]
    past = [simulate_forecast(txns[txns["date"] <= o], balances, o, horizon, n_sims=n_sims,
                              seed=seed + k, **({"pool": pools(o)} if pools else {}), **sim_kwargs)
            for k, o in enumerate(origins)]
    return range_scale(past, balances, as_of, target)


def unscaled(r: ForecastResult, scale: np.ndarray | None) -> ForecastResult:
    """Undo ``spread_scale`` on a result's range (exact: scaling stretches about the median)."""
    if scale is None:
        return r
    k = np.asarray(scale, dtype=float)[None, :]
    return ForecastResult(r.method, r.as_of, r.dates, r.p50 - (r.p50 - r.p10) / k, r.p50,
                          r.p50 + (r.p90 - r.p50) / k, r.prob_short_7, r.prob_short_14)
