"""The shared reference population: reserved seed, cached, and equivalent when precomputed."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from shortfall_ml.clean import add_merchant
from shortfall_ml.data import daily_balances, validate_accounts, validate_transactions
from shortfall_ml.forecast import simulate_forecast
from shortfall_ml.forecast import reference as ref
from shortfall_ml.forecast.simulate import pool_stats

CONFIGS = Path(__file__).resolve().parents[1] / "configs"
AS_OF = pd.Timestamp("2026-08-31")


@pytest.mark.parametrize("cfg", sorted(CONFIGS.glob("*.yaml")), ids=lambda p: p.name)
def test_no_scored_config_uses_the_reference_seed(cfg):
    assert yaml.safe_load(cfg.read_text()).get("seed") != ref.REFERENCE_SEED


def test_reference_uses_the_standard_income_mix_and_spending():
    std = yaml.safe_load((CONFIGS / "synth.yaml").read_text())
    base = ref._base_config()
    assert (base.spend_ratio_low, base.spend_ratio_high) == (std["spend_ratio_low"], std["spend_ratio_high"])
    assert dict(base.persona_mix) == std["persona_mix"]


def test_reference_population_ends_on_the_date_and_is_cached():
    tx, bal = ref.reference_population(AS_OF, n_accounts=20)
    assert bal.index[-1] == AS_OF and len(bal) == ref.REFERENCE_DAYS
    assert tx["account_id"].nunique() == 20
    assert ref.reference_population(AS_OF, n_accounts=20)[0] is tx


def test_precomputed_pool_gives_the_same_forecast(small_tables):
    tx = add_merchant(validate_transactions(small_tables["transactions"]))
    bal = daily_balances(tx, validate_accounts(small_tables["accounts"]))
    one = tx["account_id"].iloc[0]
    rtx, _ = ref.reference_population(AS_OF, n_accounts=40)
    a = simulate_forecast(tx[tx["account_id"] == one], bal[[one]], AS_OF, n_sims=200, seed=3, pool_txns=rtx)
    b = simulate_forecast(tx[tx["account_id"] == one], bal[[one]], AS_OF, n_sims=200, seed=3,
                          pool=pool_stats(rtx, AS_OF))
    pd.testing.assert_frame_equal(a.p10, b.p10)
    pd.testing.assert_series_equal(a.prob_short_14, b.prob_short_14)


def test_pool_stats_never_look_past_the_date():
    rtx, _ = ref.reference_population(AS_OF + pd.Timedelta(days=30), n_accounts=40)
    later = rtx.copy()
    future = later["date"] > AS_OF
    later.loc[future, "amount"] = later.loc[future, "amount"] * 5 - 900
    s1, s2 = pool_stats(rtx, AS_OF), pool_stats(later, AS_OF)
    assert s1.shock_rate == s2.shock_rate and s1.drop_share == s2.drop_share
    np.testing.assert_array_equal(s1.shock_sizes, s2.shock_sizes)
