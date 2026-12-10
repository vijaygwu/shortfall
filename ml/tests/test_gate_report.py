"""The gate report (Stage A step 1a): counts, intervals, ETS at the same false-alarm rate,
"too few to judge", the held-out rule and the labels. Synthetic data only."""
import numpy as np
import pandas as pd
import pytest

from shortfall_ml.eval import scenarios as S
from shortfall_ml.eval.metrics import WEEKS_PER_MONTH


def _rows(n_acc, persona, method, prob, short, start="2026-08-01", weeks=4, prefix="a"):
    rows = []
    for a in range(n_acc):
        for w, as_of in enumerate(pd.date_range(start, periods=weeks, freq="7D")):
            rows.append({"key": f"1/{prefix}{a}", "seed": 1, "account_id": f"{prefix}{a}", "method": method,
                         "as_of": as_of, "mae": 100.0 if method == "simulation" else 200.0, "coverage": 0.8,
                         "prob_short_7": prob(a, w), "prob_short_14": prob(a, w), "actual_short_7": short(a, w),
                         "actual_short_14": short(a, w), "eligible": True, "persona": persona})
    return rows


def _fake(n_acc=60, persona="gig"):
    """Every account is short in week 2; the simulation says 0.9 then, ETS says 0.5; a false alarm in week 0 for even accounts."""
    short = lambda a, w: w == 2  # noqa: E731
    sim = lambda a, w: 0.9 if w == 2 else (0.3 if w == 0 and a % 2 == 0 else 0.01)  # noqa: E731
    ets = lambda a, w: 0.5 if w == 2 else 0.6 * (w == 0)  # noqa: E731
    rows = (_rows(n_acc, persona, "simulation", sim, short) + _rows(n_acc, persona, "ets", ets, short)
            + _rows(n_acc, persona, "repeat_last_week", lambda a, w: float(w == 2), short))
    bt = pd.DataFrame(rows)
    far_lo, far_hi = pd.Timestamp.min, pd.Timestamp.max
    win = pd.DataFrame({"key": bt["key"].unique(), "group": "control", "lo": far_lo, "hi": far_hi})
    win["account_id"] = win["key"].str.split("/").str[1]
    return bt, win


def test_counts_rates_and_both_baselines():
    bt, win = _fake(120)
    t = S.gate_table(bt, win, threshold=0.10, groups=("ALL", "control", "gig"))
    r = t.loc["ALL"]
    assert (r["accounts"], r["forecasts"], r["shortfalls"], r["caught"], r["false_alarms"]) == (120, 480, 120, 120, 60)
    assert r["fa_per_user_month"] == pytest.approx(60 / 480 * WEEKS_PER_MONTH)
    assert r["mae"] == 100 and r["ets_mae"] == 200 and r["rlw_mae"] == 200
    assert not r["too_few"]
    # ETS flags week 0 (0.6) above its real warning (0.5): at the simulation's rate it can afford only part of week 0's
    # false alarms, so it can catch nothing without exceeding it.
    assert r["ets_caught_same_fa"] == 0.0
    assert t.loc["control", "shortfalls"] == 120 and t.loc["gig", "shortfalls"] == 120


def test_ets_at_the_same_rate_catches_what_it_can():
    bt, _ = _fake(10)
    ets = bt[bt["method"] == "ets"]
    assert S.caught_at_false_alarm_rate(ets, cap=10.0) == 1.0     # a loose cap: everything at 0.5 and up
    assert S.caught_at_false_alarm_rate(ets, cap=0.0) == 0.0      # no false alarm allowed: 0.6 must not alert


def test_too_few_to_judge_under_100_shortfalls():
    bt, win = _fake(40)
    t = S.gate_table(bt, win, threshold=0.10, groups=("ALL",))
    assert t.loc["ALL", "shortfalls"] == 40 and t.loc["ALL", "too_few"]
    md = "\n".join(S._gate_md(t, S.LABELS))
    assert "too few to judge" in md and "40 |" in md


def test_intervals_resample_accounts_and_repeat():
    rng = np.random.default_rng(0)
    key = np.repeat([f"k{i}" for i in range(50)], 4)
    num = rng.integers(0, 2, size=len(key))
    lo, hi, n = S.boot_ratio(num, np.ones(len(key)), key)
    assert n == 50 and lo <= num.mean() <= hi
    assert (lo, hi, n) == S.boot_ratio(num, np.ones(len(key)), key)     # same seed, same interval
    assert S.boot_ratio(num, np.ones(len(key)), np.arange(len(key)))[2] == len(key)


def test_table_a_leaves_out_held_out_types():
    gig, gw = _fake(5, "gig")
    tip, tw = _fake(5, "tipped")
    tip["key"] = tip["key"].str.replace("1/", "2/")
    tw["key"] = tw["key"].str.replace("1/", "2/")
    bt, win = pd.concat([gig, tip], ignore_index=True), pd.concat([gw, tw], ignore_index=True)
    a = S.gate_table(bt, win, 0.10, ("ALL", "control"), five_types_only=True)
    b = S.gate_table(bt, win, 0.10, ("ALL", "tipped"), five_types_only=False)
    assert a.loc["ALL", "accounts"] == 5 and a.loc["control", "accounts"] == 5
    assert b.loc["ALL", "accounts"] == 10 and b.loc["tipped", "accounts"] == 5


def test_reliability_bins():
    bt, _ = _fake(10)
    t = S.reliability(bt)
    assert t["forecasts"].sum() == 40
    assert t.loc["0.9–1.0", "happened"] == 1.0 and t.loc["0.0–0.1", "happened"] == 0.0


@pytest.fixture(scope="module")
def tiny_report(tmp_path_factory):
    out = tmp_path_factory.mktemp("gate") / "report.md"
    base = ["--seed", "11", "--seed", "12", "--n-accounts", "12", "--n-sims", "30", "--jobs", "4",
            "--out", str(out)]
    return S.main(base), S.main([*base, "--held-out"]), out


def test_report_labels_and_held_out_rule(tiny_report):
    plain, held, out = tiny_report
    for md in (plain, held):
        assert md.startswith("# Gate report (synthetic data)")
        assert "Measured on synthetic data (dataset `gen" in md and "-s11`, `gen" in md and "-s12`)" in md
        assert "It says nothing about real people." in md
        assert "## Table A" in md and "Control coverage by income type" in md and "Recurring detection" in md
        assert "0.10 on the 7-day chance, applied unchanged" in md and "seed 20261208" in md
        assert "(the one alert rule). Check: this run's control group would pick" in md
    assert "## Table B" not in plain and "Tipped" not in plain and "all accounts |" not in plain
    assert "## Table B" in held and "Tipped (held out)" in held and "all accounts |" in held
    assert out.read_text() == held


def test_seed_results_do_not_depend_on_jobs_or_chunks():
    cfg = S.SynthConfig.from_yaml("ml/configs/synth_hard.yaml")
    cfg = S.replace(cfg, n_accounts=6, days=110)   # 6 forecast dates: enough to split three ways
    a = S.score_seeds(cfg, [11, 12], n_sims=20, jobs=1)
    b = S.score_seeds(cfg, [11, 12], n_sims=20, jobs=2, chunk=4)
    pd.testing.assert_frame_equal(a.bt, b.bt)
    assert a.dataset_ids == b.dataset_ids and len(set(a.bt["seed"])) == 2
    # One seed, its forecast dates split across processes: the same rows.
    c = S.score_seeds(cfg, [11], n_sims=20, jobs=3, chunk=4)
    pd.testing.assert_frame_equal(c.bt, a.bt[a.bt["seed"] == 11].reset_index(drop=True))
    pd.testing.assert_frame_equal(c.windows, a.windows[a.windows["key"].str.startswith("11/")].reset_index(drop=True))
