"""The one synthetic reference population that live forecasts pool over.

One account alone is too few to estimate how often large one-off expenses or income
drops happen, or how wide past forecasts needed to be. So pooled shocks, income drops
(``simulate_forecast``) and range calibration (``fit_range_scale``) come from this
population whenever the accounts being forecast are not themselves a population: in
``run.py``, and in gate runs, so gate numbers never pool over the accounts they score.

``REFERENCE_SEED`` is reserved: no scored config and no gate seed may use it
(tests/test_reference.py checks the configs).
"""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from ..clean import add_merchant
from ..data import daily_balances
from ..data.synth import SynthConfig, generate
from .simulate import PoolStats, fit_range_scale, pool_stats

REFERENCE_SEED = 4242
REFERENCE_ACCOUNTS = 300
REFERENCE_DAYS = 180
# Income types and spending range are the standard Stage A set's.
_STANDARD = Path(__file__).resolve().parents[3] / "configs" / "synth.yaml"


def _base_config() -> SynthConfig:
    if _STANDARD.exists():
        return SynthConfig.from_yaml(str(_STANDARD))
    # Installed without the repo's configs: the same values, written out.
    return SynthConfig(spend_ratio_low=0.75, spend_ratio_high=1.02)


def window(start: pd.Timestamp | None, end: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    """The reference window: the scored set's own dates, ``start`` to ``end``.

    With no ``start``, the ``REFERENCE_DAYS`` days ending on ``end``.
    """
    end = pd.Timestamp(end).normalize()
    if start is None:
        return end - pd.Timedelta(days=REFERENCE_DAYS - 1), end
    start = pd.Timestamp(start).normalize()
    if start > end:
        raise ValueError(f"reference window starts {start.date()} after it ends {end.date()}")
    return start, end


@lru_cache(maxsize=8)
def reference_population(start: pd.Timestamp | None, end: pd.Timestamp,
                         n_accounts: int = REFERENCE_ACCOUNTS,
                         seed: int = REFERENCE_SEED) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(transactions, daily balances) over the scored set's own dates. Cached per window.

    The window, not the seed, is what moves the gate numbers (Stage A, finding 12), so a
    live forecast and the batch report pass the same dates: the set's first and last day.
    Readers take only rows up to each forecast date.
    """
    start, end = window(start, end)
    days = int((end - start).days) + 1
    cfg = replace(_base_config(), seed=seed, n_accounts=n_accounts, days=days, scenarios={},
                  start_date=start.date().isoformat())
    t = generate(cfg)
    tx = add_merchant(t["transactions"])
    return tx, daily_balances(tx, t["accounts"], start=start, end=end)


@lru_cache(maxsize=32)
def reference_pool(start: pd.Timestamp | None, end: pd.Timestamp, as_of: pd.Timestamp) -> PoolStats:
    """Pooled statistics of the reference population at ``as_of``. Cached per window and date."""
    tx, _ = reference_population(*window(start, end))
    return pool_stats(tx, pd.Timestamp(as_of))


@lru_cache(maxsize=32)
def reference_scale(start: pd.Timestamp | None, end: pd.Timestamp, as_of: pd.Timestamp,
                    seed: int = 0) -> np.ndarray | None:
    """Range calibration fitted on the reference population at ``as_of``. Cached per window and date."""
    tx, bal = reference_population(*window(start, end))
    return fit_range_scale(tx, bal, pd.Timestamp(as_of), seed=seed)
