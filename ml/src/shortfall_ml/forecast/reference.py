"""The one synthetic reference population that every forecast pools over (Stage A, step 9a).

One account alone is too few to estimate how often large one-off expenses or income
drops happen, or how wide past forecasts needed to be. So pooled shocks, income drops
(``simulate_forecast``) and range calibration (``fit_range_scale``) come from this
population, on both roads: ``run.py`` and the batch report. Gate numbers never pool over
the accounts they score.

It is defined once, by ``ml/configs/synth_reference.yaml``, built once per process and
read only up to each forecast date. Its statistics and calibration are worked out once
per forecast date and cached. Both roads draw ``FORECAST_SIMS`` paths with seed
``FORECAST_SEED`` from each account's own streams (``simulate.account_rngs``), so the
same account on the same date gets the same forecast alone, in a batch or in any chunk.

``REFERENCE_SEED`` is reserved: no scored config and no gate seed may use it
(tests/test_reference.py checks the configs).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from ..clean import add_merchant
from ..data import daily_balances
from ..data.synth import SynthConfig, dataset_id, generate
from .simulate import PoolStats, fit_range_scale, pool_stats

CONFIG = Path(__file__).resolve().parents[3] / "configs" / "synth_reference.yaml"
REFERENCE_SEED = 4242
FORECAST_SIMS = 1000      # paths per forecast, on both roads
FORECAST_SEED = 0         # every forecast date uses it; the date is in each account's stream key
CALIBRATION_SIMS = 500    # paths per past forecast in the range calibration
CALIBRATION_SEED = 0
CALIBRATION_PAST = 8      # past forecast dates, a week apart, in the range calibration (4 until step 9b)


@lru_cache(maxsize=1)
def reference_config() -> SynthConfig:
    if CONFIG.exists():
        return SynthConfig.from_yaml(str(CONFIG))
    # Installed without the repo's configs: the same values, written out.
    return SynthConfig(seed=REFERENCE_SEED, n_accounts=1200, start_date="2026-06-01", days=180,
                       spend_ratio_low=0.75, spend_ratio_high=1.02)


def reference_id() -> str:
    """The reference population's dataset id: printed by the report, saved with every forecast."""
    return dataset_id(reference_config())


def reference_dates() -> tuple[pd.Timestamp, pd.Timestamp]:
    cfg = reference_config()
    start = pd.Timestamp(cfg.start_date)
    return start, start + pd.Timedelta(days=cfg.days - 1)


def check_date(as_of) -> pd.Timestamp:
    """``as_of`` as a day, or ValueError when the reference population does not cover it."""
    as_of = pd.Timestamp(as_of).normalize()
    start, end = reference_dates()
    if not start <= as_of <= end:
        raise ValueError(f"the reference population ({reference_id()}) covers {start.date()} to {end.date()}; "
                         f"no forecast can pool over it on {as_of.date()}")
    return as_of


@lru_cache(maxsize=1)
def reference_population() -> tuple[pd.DataFrame, pd.DataFrame]:
    """(transactions, daily balances) of the reference population. Built once per process."""
    cfg = reference_config()
    start, end = reference_dates()
    t = generate(cfg)
    tx = add_merchant(t["transactions"])
    return tx, daily_balances(tx, t["accounts"], start=start, end=end)


# Worked out per date, here or in another process (``preload``).
_POOLS: dict[pd.Timestamp, PoolStats] = {}
_SCALES: dict[pd.Timestamp, np.ndarray | None] = {}


def reference_pool(as_of) -> PoolStats:
    """Pooled statistics of the reference population at ``as_of``. Cached per date."""
    d = check_date(as_of)
    if d not in _POOLS:
        tx, _ = reference_population()
        _POOLS[d] = pool_stats(tx, d)
    return _POOLS[d]


def reference_scale(as_of) -> np.ndarray | None:
    """Range calibration fitted on the reference population at ``as_of``. Cached per date.

    Its past forecasts pool over the same population at their own dates.
    """
    d = check_date(as_of)
    if d not in _SCALES:
        tx, bal = reference_population()
        _SCALES[d] = fit_range_scale(tx, bal, d, n_past=CALIBRATION_PAST, seed=CALIBRATION_SEED,
                                     n_sims=CALIBRATION_SIMS, pools=reference_pool)
    return _SCALES[d]


def reference_for(as_of) -> tuple[pd.Timestamp, PoolStats, np.ndarray | None]:
    """(date, pool, calibration) for one date: what ``preload`` takes in another process."""
    d = check_date(as_of)
    return d, reference_pool(d), reference_scale(d)


def cached_dates() -> set[pd.Timestamp]:
    """Dates whose pool and calibration this process already has."""
    return set(_POOLS) & set(_SCALES)


def preload(items) -> None:
    """Fill the per-date caches with ``reference_for`` results worked out elsewhere."""
    for d, pool, scale in items:
        d = check_date(d)
        _POOLS[d], _SCALES[d] = pool, scale
