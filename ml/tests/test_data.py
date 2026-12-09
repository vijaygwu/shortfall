import pandas as pd
import pytest

from shortfall_ml.data import SchemaError, daily_balances, validate_accounts, validate_transactions
from shortfall_ml.data.synth import SynthConfig, generate


def test_validate_rejects_missing_columns():
    with pytest.raises(SchemaError):
        validate_transactions(pd.DataFrame({"account_id": ["a"], "date": ["2026-06-01"]}))


def test_validate_rejects_duplicate_accounts():
    with pytest.raises(SchemaError):
        validate_accounts(pd.DataFrame({"account_id": ["a", "a"], "opening_balance": [1, 2]}))


def test_daily_balances_fill_quiet_days_and_carry_forward():
    txns = validate_transactions(pd.DataFrame({
        "account_id": ["a", "a"], "date": ["2026-06-01", "2026-06-04"],
        "amount": [-50.0, 200.0], "description": ["X", "Y"]}))
    accts = validate_accounts(pd.DataFrame({"account_id": ["a"], "opening_balance": [100.0]}))
    bal = daily_balances(txns, accts)
    assert list(bal["a"]) == [50.0, 50.0, 50.0, 250.0]


def test_generation_is_deterministic(small_cfg, small_tables):
    again = generate(small_cfg)
    pd.testing.assert_frame_equal(small_tables["transactions"], again["transactions"])


def test_different_seed_changes_data(small_tables):
    other = generate(SynthConfig(seed=8, n_accounts=40, days=120))
    assert not small_tables["transactions"]["amount"].equals(other["transactions"]["amount"])


def test_labels_are_consistent(small_tables):
    labels = small_tables["labels_transactions"]
    streams = small_tables["labels_recurring"]
    used = set(labels.loc[labels["recurring_id"] != "", "recurring_id"])
    assert used == set(streams["recurring_id"])
    txns = small_tables["transactions"].merge(labels, on="txn_id")
    merged = txns[txns["recurring_id"] != ""].merge(streams[["recurring_id", "kind"]], on="recurring_id")
    assert (merged.loc[merged["kind"] == "income", "amount"] > 0).all()
    assert (merged.loc[merged["kind"] == "bill", "amount"] < 0).all()


def test_modelling_tables_carry_no_labels(small_tables):
    assert "recurring_id" not in small_tables["transactions"].columns
    assert "persona" in small_tables["accounts"].columns  # self-reported job type, allowed


def test_every_account_has_income_and_rent(small_tables):
    streams = small_tables["labels_recurring"]
    txns = small_tables["transactions"]
    assert (txns.groupby("account_id")["amount"].max() > 0).all()
    assert streams[streams["name"] == "RENT"]["account_id"].nunique() == txns["account_id"].nunique()


def test_config_rejects_bad_mix(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text("persona_mix: {gig: 0.5, hourly: 0.2}\n")
    with pytest.raises(ValueError):
        SynthConfig.from_yaml(p)
