import numpy as np
import pandas as pd
import pytest

from shortfall_ml.data import scenarios as sc
from shortfall_ml.data.loaders import daily_balances
from shortfall_ml.data.synth import HELD_OUT_PERSONAS, SynthConfig, generate
from shortfall_ml.eval.scenarios import scenario_report, scenario_windows

BASE = dict(seed=7, n_accounts=30, days=150)


def _gen(**kw):
    return generate(SynthConfig(**{**BASE, **kw}))


@pytest.fixture(scope="module")
def base():
    return _gen()


def _only(name, p=1.0, **kw):
    return _gen(scenarios={name: p}, **kw)


def test_no_scenarios_means_no_labels_and_same_data(base):
    t = _gen(scenarios={})
    assert t["labels_scenarios"].empty
    pd.testing.assert_frame_equal(t["transactions"], base["transactions"])


def test_accounts_without_a_scenario_are_unchanged(base):
    t = _gen(scenarios={s: 0.3 for s in sc.SCENARIOS})
    untouched = set(t["accounts"]["account_id"]) - set(t["labels_scenarios"]["account_id"])
    assert untouched, "expected some accounts with no scenario at p=0.3"
    cols = ["account_id", "date", "amount", "description"]
    a = t["transactions"][t["transactions"]["account_id"].isin(untouched)][cols].reset_index(drop=True)
    b = base["transactions"][base["transactions"]["account_id"].isin(untouched)][cols].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)


def test_scenarios_are_deterministic():
    probs = {s: 0.5 for s in sc.SCENARIOS}
    a, b = _gen(scenarios=probs), _gen(scenarios=probs)
    pd.testing.assert_frame_equal(a["transactions"], b["transactions"])
    pd.testing.assert_frame_equal(a["labels_scenarios"], b["labels_scenarios"])


@pytest.mark.parametrize("name", sc.SCENARIOS)
def test_every_scenario_labels_every_account_in_range(name):
    t = _only(name)
    lab = t["labels_scenarios"]
    assert set(lab["account_id"]) == set(t["accounts"]["account_id"])
    assert (lab["scenario"] == name).all()
    first, last = pd.Timestamp("2026-06-01"), pd.Timestamp("2026-06-01") + pd.Timedelta(days=BASE["days"] - 1)
    assert (lab["start_date"] <= lab["end_date"]).all()
    assert lab["start_date"].between(first, last).all() and lab["end_date"].between(first, last).all()


def test_income_drop_cuts_income_inside_the_window(base):
    t = _only("income_drop")
    for r in t["labels_scenarios"].head(10).itertuples():
        w = lambda tx: tx[(tx.account_id == r.account_id) & tx.date.between(r.start_date, r.end_date)
                          & (tx.amount > 0)]["amount"].sum()
        before = w(base["transactions"])
        if before > 0:
            assert w(t["transactions"]) < before * 0.75


def test_job_loss_stops_main_income_until_replacement():
    t = _only("job_loss")
    rec = t["labels_recurring"]
    tx = t["transactions"].merge(t["labels_transactions"], on="txn_id")
    checked = 0
    for r in t["labels_scenarios"].itertuples():
        inc = rec[(rec.account_id == r.account_id) & (rec.kind == "income") & ~rec.recurring_id.str.endswith("newjob")]
        if inc.empty:
            continue
        mine = tx[(tx.account_id == r.account_id) & tx.recurring_id.isin(inc.recurring_id)]
        main = mine.groupby("recurring_id")["amount"].sum().idxmax()
        during = mine[(mine.recurring_id == main) & mine.date.between(r.start_date, r.end_date)]
        assert during.empty
        checked += 1
    assert checked > 5


def test_cold_start_drops_history_but_keeps_the_ending_balance():
    t = _only("cold_start")
    base = _gen()
    end = pd.Timestamp("2026-06-01") + pd.Timedelta(days=BASE["days"] - 1)
    for r in t["labels_scenarios"].itertuples():
        mine = t["transactions"][t["transactions"].account_id == r.account_id]
        assert mine["date"].min() >= r.start_date
    b1 = daily_balances(t["transactions"], t["accounts"], start=pd.Timestamp("2026-06-01"), end=end).iloc[-1]
    b0 = daily_balances(base["transactions"], base["accounts"], start=pd.Timestamp("2026-06-01"), end=end).iloc[-1]
    np.testing.assert_allclose(b1.sort_index().values, b0.sort_index().values, atol=0.05)


def test_bnpl_adds_four_payments_two_weeks_apart():
    t = _only("bnpl")
    tx = t["transactions"]
    for r in t["labels_scenarios"].head(5).itertuples():
        pays = tx[(tx.account_id == r.account_id) & tx.description.str.match(r"(PEBBLEPAY|TALLYLATER|FOURFOLD) PAYMENT")]
        days = pays["date"].sort_values().diff().dropna().dt.days
        assert len(pays) <= 4 and (days == 14).all()


def test_shock_cluster_adds_large_expenses_within_ten_days(base):
    t = _only("shock_cluster")
    for r in t["labels_scenarios"].head(5).itertuples():
        assert (r.end_date - r.start_date).days <= 9
        sel = lambda tx: tx[(tx.account_id == r.account_id) & tx.date.between(r.start_date, r.end_date)]
        assert sel(t["transactions"])["amount"].sum() < sel(base["transactions"])["amount"].sum() - 300


@pytest.mark.parametrize("persona", HELD_OUT_PERSONAS)
def test_held_out_personas_have_income_and_rent(persona):
    t = _gen(n_accounts=6, persona_mix={persona: 1.0})
    tx = t["transactions"]
    assert (t["accounts"]["persona"] == persona).all()
    for acct, g in tx.groupby("account_id"):
        assert g[g.amount > 0]["amount"].sum() > 3000
        assert g["description"].str.contains("RENT|PROPERTY|LANDLORD").any()


def test_seasonal_income_falls_in_winter():
    t = _gen(n_accounts=6, days=240, persona_mix={"seasonal": 1.0})
    inc = t["transactions"][t["transactions"].amount > 0]
    by_month = inc.groupby(inc.date.dt.month)["amount"].sum()
    assert by_month[7] > 1.5 * by_month[11]


def test_config_rejects_unknown_scenario_and_bad_probability(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("scenarios:\n  alien_invasion: 0.2\n")
    with pytest.raises(ValueError, match="unknown scenarios"):
        SynthConfig.from_yaml(p)
    p.write_text("scenarios:\n  job_loss: 1.5\n")
    with pytest.raises(ValueError, match="between 0 and 1"):
        SynthConfig.from_yaml(p)


def test_hard_config_loads():
    cfg = SynthConfig.from_yaml("ml/configs/synth_hard.yaml")
    assert set(cfg.scenarios) == set(sc.SCENARIOS)
    assert set(HELD_OUT_PERSONAS) <= set(cfg.persona_mix)


def _fake_bt():
    """Two accounts, four weekly forecasts each; acct_b has a scenario in weeks 2-3."""
    rows = []
    for acct in ("acct_a", "acct_b"):
        for i, as_of in enumerate(pd.date_range("2026-08-01", periods=4, freq="7D")):
            short = acct == "acct_b" and i in (1, 2)
            rows.append({"method": "simulation", "as_of": as_of, "account_id": acct, "start_balance": 100.0,
                         "mae": 50.0, "coverage": 0.8, "prob_short_7": 0.9 if short else 0.05,
                         "prob_short_14": 0.9 if short else 0.05, "actual_short_7": short,
                         "actual_short_14": short, "eligible": True})
    return pd.DataFrame(rows)


def test_scenario_report_scores_only_the_affected_forecasts():
    labels = pd.DataFrame([{"account_id": "acct_b", "scenario": "job_loss",
                            "start_date": pd.Timestamp("2026-08-10"), "end_date": pd.Timestamp("2026-08-15"),
                            "detail": ""}])
    accounts = pd.DataFrame({"account_id": ["acct_a", "acct_b"], "persona": ["gig", "gig"]})
    win = scenario_windows(labels, accounts)
    assert set(win["group"]) == {"job_loss", "control"}
    table, thr = scenario_report(_fake_bt(), labels, accounts, threshold=0.5)
    assert table.loc["job_loss", "forecasts"] == 2          # as_of 08-08 (7-day lead) and 08-15
    assert table.loc["job_loss", "recall_7d"] == 1.0
    assert table.loc["control", "shortfalls"] == 0
    assert table.loc["job_loss", "meets_bar"] is True or table.loc["job_loss", "meets_bar"] == True  # noqa: E712
