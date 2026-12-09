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
START = pd.Timestamp("2026-03-04")  # 180 days before AS_OF


@pytest.mark.parametrize("cfg", sorted(CONFIGS.glob("*.yaml")), ids=lambda p: p.name)
def test_no_scored_config_uses_the_reference_seed(cfg):
    assert yaml.safe_load(cfg.read_text()).get("seed") != ref.REFERENCE_SEED


def test_reference_uses_the_standard_income_mix_and_spending():
    std = yaml.safe_load((CONFIGS / "synth.yaml").read_text())
    base = ref._base_config()
    assert (base.spend_ratio_low, base.spend_ratio_high) == (std["spend_ratio_low"], std["spend_ratio_high"])
    assert dict(base.persona_mix) == std["persona_mix"]


def test_reference_population_covers_the_set_dates_and_is_cached():
    tx, bal = ref.reference_population(START, AS_OF, n_accounts=20)
    assert bal.index[0] == START and bal.index[-1] == AS_OF
    assert tx["date"].min() >= START and tx["date"].max() <= AS_OF
    assert tx["account_id"].nunique() == 20
    assert ref.reference_population(START, AS_OF, n_accounts=20)[0] is tx


def test_without_a_start_the_window_is_the_default_length():
    start, end = ref.window(None, AS_OF)
    assert end == AS_OF and (end - start).days + 1 == ref.REFERENCE_DAYS
    with pytest.raises(ValueError):
        ref.window(AS_OF, START)


def test_run_uses_the_participant_dates(monkeypatch, tmp_path, small_tables):
    from shortfall_ml import run
    tx = small_tables["transactions"]
    one = tx["account_id"].iloc[0]
    tx[tx["account_id"] == one].to_csv(tmp_path / "transactions.csv", index=False)
    small_tables["accounts"].query("account_id == @one").to_csv(tmp_path / "accounts.csv", index=False)
    seen = []
    real_pool, real_scale = ref.reference_pool, ref.reference_scale
    monkeypatch.setattr(run, "reference_pool", lambda s, e, a: seen.append((s, e, a)) or real_pool(s, e, a))
    monkeypatch.setattr(run, "reference_scale", lambda s, e, a: real_scale(s, e, a))
    mine = tx[tx["account_id"] == one]["date"]
    as_of = pd.Timestamp(mine.max()) - pd.Timedelta(days=20)
    run.forecast_participant(tmp_path, as_of=str(as_of.date()), n_sims=100)
    assert seen == [(pd.Timestamp(mine.min()), pd.Timestamp(mine.max()), as_of)]


def test_precomputed_pool_gives_the_same_forecast(small_tables):
    tx = add_merchant(validate_transactions(small_tables["transactions"]))
    bal = daily_balances(tx, validate_accounts(small_tables["accounts"]))
    one = tx["account_id"].iloc[0]
    rtx, _ = ref.reference_population(START, AS_OF, n_accounts=40)
    a = simulate_forecast(tx[tx["account_id"] == one], bal[[one]], AS_OF, n_sims=200, seed=3, pool_txns=rtx)
    b = simulate_forecast(tx[tx["account_id"] == one], bal[[one]], AS_OF, n_sims=200, seed=3,
                          pool=pool_stats(rtx, AS_OF))
    pd.testing.assert_frame_equal(a.p10, b.p10)
    pd.testing.assert_series_equal(a.prob_short_14, b.prob_short_14)


def test_pool_stats_never_look_past_the_date():
    rtx, _ = ref.reference_population(START, AS_OF + pd.Timedelta(days=30), n_accounts=40)
    later = rtx.copy()
    future = later["date"] > AS_OF
    later.loc[future, "amount"] = later.loc[future, "amount"] * 5 - 900
    s1, s2 = pool_stats(rtx, AS_OF), pool_stats(later, AS_OF)
    assert s1.shock_rate == s2.shock_rate and s1.drop_share == s2.drop_share
    np.testing.assert_array_equal(s1.shock_sizes, s2.shock_sizes)


def _one_participant(tmp_path, small_tables):
    tx = small_tables["transactions"]
    one = tx["account_id"].iloc[0]
    tx[tx["account_id"] == one].to_csv(tmp_path / "transactions.csv", index=False)
    small_tables["accounts"].query("account_id == @one").to_csv(tmp_path / "accounts.csv", index=False)
    return pd.Timestamp(tx[tx["account_id"] == one]["date"].min())


def test_run_before_the_first_transaction_says_so(tmp_path, small_tables):
    from shortfall_ml import run
    first = _one_participant(tmp_path, small_tables)
    f = run.forecast_participant(tmp_path, as_of=str((first - pd.Timedelta(days=5)).date()))
    assert f["result"] is None and f["message"] is None
    assert "no history before this date" in run.render(f)


def test_run_save_writes_nothing_without_history(tmp_path, small_tables, capsys):
    from shortfall_ml import run
    folder = tmp_path / "p01"
    folder.mkdir()
    first = _one_participant(folder, small_tables)
    run.main(["--participant", "p01", "--data", str(tmp_path), "--save",
              "--as-of", str((first - pd.Timedelta(days=1)).date())])
    assert "nothing saved" in capsys.readouterr().out
    assert not (folder / "forecasts").exists()
