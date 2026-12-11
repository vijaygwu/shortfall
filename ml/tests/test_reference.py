"""The one reference population: its config, reserved seed, dates, and per-date caches."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from shortfall_ml.clean import add_merchant
from shortfall_ml.data import daily_balances, validate_accounts, validate_transactions
from shortfall_ml.data.importers import write_dataset_id
from shortfall_ml.data.synth import dataset_id
from shortfall_ml.forecast import simulate_forecast
from shortfall_ml.forecast import reference as ref
from shortfall_ml.forecast.simulate import pool_stats

CONFIGS = Path(__file__).resolve().parents[1] / "configs"
AS_OF = pd.Timestamp("2026-08-31")


@pytest.mark.parametrize("cfg", sorted(c for c in CONFIGS.glob("*.yaml") if c.name != "synth_reference.yaml"),
                         ids=lambda p: p.name)
def test_no_scored_config_uses_the_reference_seed(cfg):
    assert yaml.safe_load(cfg.read_text()).get("seed") != ref.REFERENCE_SEED


def test_reference_config_is_the_standard_mix_on_the_scored_dates():
    std = yaml.safe_load((CONFIGS / "synth.yaml").read_text())
    hard = yaml.safe_load((CONFIGS / "synth_hard.yaml").read_text())
    cfg = ref.reference_config()
    assert cfg.seed == ref.REFERENCE_SEED and not cfg.scenarios
    assert (cfg.spend_ratio_low, cfg.spend_ratio_high) == (std["spend_ratio_low"], std["spend_ratio_high"])
    assert dict(cfg.persona_mix) == std["persona_mix"]
    assert (cfg.start_date, cfg.days) == (hard["start_date"], hard["days"])
    # The written-out fallback (installed without the repo's configs) is the same population.
    from shortfall_ml.data.synth import SynthConfig
    fallback = SynthConfig(seed=4242, n_accounts=1200, start_date="2026-06-01", days=180,
                           spend_ratio_low=0.75, spend_ratio_high=1.02)
    assert fallback == cfg


def test_reference_population_is_built_once_and_covers_its_dates():
    tx, bal = ref.reference_population()
    start, end = ref.reference_dates()
    assert bal.index[0] == start and bal.index[-1] == end
    assert tx["account_id"].nunique() == ref.reference_config().n_accounts
    assert ref.reference_population()[0] is tx
    assert ref.reference_id().endswith("-s4242")


def test_larger_reference_keeps_the_first_300_accounts():
    # Step 9b grew the pool from 300 to 1,200 accounts; the first 300 are the old pool's.
    import dataclasses

    from shortfall_ml.data.synth import generate
    cfg = ref.reference_config()
    assert cfg.n_accounts == 1200 and ref.CALIBRATION_PAST == 8
    old = generate(dataclasses.replace(cfg, n_accounts=300))["transactions"]
    tx = generate(cfg)["transactions"]
    new = tx[tx["account_id"].isin(old["account_id"].unique())]
    pd.testing.assert_frame_equal(old.reset_index(drop=True), new.reset_index(drop=True))


def test_dates_outside_the_reference_are_refused():
    start, end = ref.reference_dates()
    with pytest.raises(ValueError, match="covers"):
        ref.reference_pool(end + pd.Timedelta(days=1))
    with pytest.raises(ValueError, match="covers"):
        ref.reference_scale(start - pd.Timedelta(days=1))


def test_pool_and_calibration_are_cached_per_date():
    assert ref.reference_pool(AS_OF) is ref.reference_pool(AS_OF.strftime("%Y-%m-%d"))
    s = ref.reference_scale(AS_OF)
    assert s is ref.reference_scale(AS_OF + pd.Timedelta(hours=5))
    d, pool, scale = ref.reference_for(AS_OF)
    assert pool is ref.reference_pool(AS_OF) and scale is s


def test_cached_pools_give_the_same_calibration():
    from shortfall_ml.forecast.simulate import fit_range_scale
    tx, bal = ref.reference_population()
    own = fit_range_scale(tx, bal, AS_OF, n_past=ref.CALIBRATION_PAST, seed=ref.CALIBRATION_SEED,
                          n_sims=ref.CALIBRATION_SIMS)
    np.testing.assert_array_equal(own, ref.reference_scale(AS_OF))


def test_run_uses_the_reference_at_the_forecast_date(monkeypatch, tmp_path, small_cfg, small_tables):
    from shortfall_ml import run
    tx = small_tables["transactions"]
    one = tx["account_id"].iloc[0]
    tx[tx["account_id"] == one].to_csv(tmp_path / "transactions.csv", index=False)
    small_tables["accounts"].query("account_id == @one").to_csv(tmp_path / "accounts.csv", index=False)
    write_dataset_id(tmp_path, dataset_id(small_cfg))
    seen = []
    real_pool = ref.reference_pool
    monkeypatch.setattr(run, "reference_pool", lambda a: seen.append(a) or real_pool(a))
    mine = tx[tx["account_id"] == one]["date"]
    as_of = pd.Timestamp(mine.max()) - pd.Timedelta(days=20)
    f = run.forecast_participant(tmp_path, as_of=str(as_of.date()), n_sims=100)
    assert seen == [as_of]
    assert f["reference_id"] == ref.reference_id() and ref.reference_id() in run.render(f)


def test_precomputed_pool_gives_the_same_forecast(small_tables):
    tx = add_merchant(validate_transactions(small_tables["transactions"]))
    bal = daily_balances(tx, validate_accounts(small_tables["accounts"]))
    one = tx["account_id"].iloc[0]
    rtx, _ = ref.reference_population()
    a = simulate_forecast(tx[tx["account_id"] == one], bal[[one]], AS_OF, n_sims=200, seed=3, pool_txns=rtx)
    b = simulate_forecast(tx[tx["account_id"] == one], bal[[one]], AS_OF, n_sims=200, seed=3,
                          pool=ref.reference_pool(AS_OF))
    pd.testing.assert_frame_equal(a.p10, b.p10)
    pd.testing.assert_series_equal(a.prob_short_14, b.prob_short_14)


def test_pool_stats_never_look_past_the_date():
    rtx, _ = ref.reference_population()
    later = rtx.copy()
    future = later["date"] > AS_OF
    later.loc[future, "amount"] = later.loc[future, "amount"] * 5 - 900
    s1, s2 = pool_stats(rtx, AS_OF), pool_stats(later, AS_OF)
    assert s1.shock_rate == s2.shock_rate and s1.drop_share == s2.drop_share
    np.testing.assert_array_equal(s1.shock_sizes, s2.shock_sizes)


def _one_participant(tmp_path, small_tables, cfg):
    tx = small_tables["transactions"]
    one = tx["account_id"].iloc[0]
    tx[tx["account_id"] == one].to_csv(tmp_path / "transactions.csv", index=False)
    small_tables["accounts"].query("account_id == @one").to_csv(tmp_path / "accounts.csv", index=False)
    write_dataset_id(tmp_path, dataset_id(cfg))
    return pd.Timestamp(tx[tx["account_id"] == one]["date"].min())


def test_run_before_the_first_transaction_says_so(tmp_path, small_cfg, small_tables):
    from shortfall_ml import run
    first = _one_participant(tmp_path, small_tables, small_cfg)
    f = run.forecast_participant(tmp_path, as_of=str((first - pd.Timedelta(days=5)).date()))
    assert f["result"] is None and f["message"] is None
    assert "no history before this date" in run.render(f)


def test_run_save_writes_nothing_without_history(tmp_path, small_cfg, small_tables, capsys):
    from shortfall_ml import run
    folder = tmp_path / "p01"
    folder.mkdir()
    first = _one_participant(folder, small_tables, small_cfg)
    run.main(["--participant", "p01", "--data", str(tmp_path), "--save",
              "--as-of", str((first - pd.Timedelta(days=1)).date())])
    assert "nothing saved" in capsys.readouterr().out
    assert not (folder / "forecasts").exists()
