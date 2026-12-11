"""The gate command (Stage A, step 11): barred seeds, rehearsal marks, the one table, the
outcome rule, and the pinned seed-42 row (FR-A9). Synthetic data only."""
import json
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from shortfall_ml.data.synth import SynthConfig, dataset_id
from shortfall_ml.eval import gate as G
from shortfall_ml.forecast.reference import reference_config

CONFIGS = Path(__file__).resolve().parents[1] / "configs"

# FR-A9: the seed-42 rows as the gate table prints them. Every gate run and rehearsal
# computes them the same way, whatever its seed. A moved digit fails the build; a change
# that moves one on purpose updates these lines in its own pull request, with the reason.
# The last column, ETS's mean error, is printed but not pinned: it reads $957 on the
# laptop and $959 in the test container. Since FR-A3's lock file both install the same
# versions of every library; what differs is numpy's linear algebra (Apple's Accelerate
# on macOS, OpenBLAS on Linux), which moves ETS's fitted parameters in the last digits
# (docs/plans/infra-lock-file.md). Every simulation digit is the same in both.
SEED_42_ID = "gen1.3.0-3bf9e9a2-s42"
# Moved on purpose by step 9b (docs/plans/ml-freelance-coverage.md): a 1,200-account
# reference and 8 past dates in the range calibration widen the range.
SEED_42_ROWS = [
    "| All forecasts | 500 | 8,000 | 418 | 387 | 92.6% (90.2–94.8%) | 0.38 (0.33–0.43) | 0.836 (0.830–0.843) "
    "| $292 |",
    "| Freelance | 74 | 1,184 | 70 | 69 | too few to judge | 0.39 (0.26–0.55) | 0.793 (0.774–0.813) | $802 |",
]
T4B_ROW = (f"| T4b | Freelance, standard set (`{SEED_42_ID}`) | mean error over 14 days ≤ $814 (the tag's) "
           "| 74 accounts, 1,184 forecasts. Mean error $802 | — | PASS |")


@pytest.fixture
def no_work(monkeypatch):
    """Refusals happen before anything is generated or scored."""
    def boom(*a, **k):
        raise AssertionError("the gate started work it should have refused")
    monkeypatch.setattr(G, "score_seeds", boom)
    monkeypatch.setattr(G.pilot, "run_pilot", boom)


@pytest.mark.parametrize("seed", sorted(G.BARRED_SEEDS))
def test_barred_seeds_are_refused_without_rehearsal(seed, tmp_path, no_work):
    assert G.BARRED_SEEDS == {42, 4242, 1207, *range(11, 18)}
    with pytest.raises(G.GateRefused, match=f"seed {seed} is barred"):
        G.main(["--seed", str(seed), "--out", str(tmp_path / "out")])
    assert not (tmp_path / "out").exists()


def test_a_gate_run_refuses_test_flags_and_bad_folders(tmp_path, no_work):
    G.check_seed(20261221, rehearsal=False)        # an unbarred seed passes the check; nothing runs here
    for extra in (["--n-accounts", "50"], ["--panel", "7"], ["--dates", "2"]):
        with pytest.raises(G.GateRefused, match="for tests"):
            G.main(["--seed", "20261221", "--out", str(tmp_path / "o"), *extra])
    with pytest.raises(G.GateRefused, match="inside the repo"):
        G.main(["--seed", "11", "--rehearsal", "--out", str(G.REPO / "data" / "gate")])
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "x").write_text("x")
    with pytest.raises(G.GateRefused, match="not empty"):
        G.main(["--seed", "11", "--rehearsal", "--out", str(tmp_path / "full")])


def test_gate_config_is_the_hard_config_at_12000_with_no_seed():
    raw = yaml.safe_load((CONFIGS / "synth_gate.yaml").read_text())
    hard = yaml.safe_load((CONFIGS / "synth_hard.yaml").read_text())
    assert raw["seed"] is None and raw["n_accounts"] == 12000
    assert {k: v for k, v in raw.items() if k not in ("seed", "n_accounts")} == \
           {k: v for k, v in hard.items() if k not in ("seed", "n_accounts")}
    ref = reference_config()
    assert (raw["start_date"], raw["days"]) == (ref.start_date, ref.days) == ("2026-06-01", 180)
    cfg = G.gate_config(20261221)
    same = replace(SynthConfig.from_yaml(CONFIGS / "synth_hard.yaml"), seed=20261221, n_accounts=12000)
    assert cfg == same and dataset_id(cfg) == dataset_id(same)
    assert len(G.GATED) == 15 and set(G.REPORTED) - set(G.GATED) == {"cold_start", "shock_cluster"}


def _row(test, group, result, gated=True):
    return G.Row(test, group, "", "", "", result, gated)


def _all_pass():
    rows = [_row(t, G._name(g), "PASS") for t in ("T1", "T2") for g in G.GATED]
    rows += [_row(t, G._name(g), "reported", False) for t in ("T1", "T2") for g in G.NOT_GATED]
    rows += [_row(t, "x", "PASS") for t in ("T3", "T4a", "T4b", *G.T5_TESTS, "Set can fail")]
    return rows


def _with(rows, test, group, result):
    return [replace(r, result=result) if (r.test == test and (group is None or r.group == group)) else r
            for r in rows]


def test_outcome_follows_the_plans_table():
    rows = _all_pass()
    assert G.outcome(rows, True)[0] == "CONTINUE" and "step 12" in G.outcome(rows, True)[1]
    assert G.outcome(_with(rows, "T1", "All forecasts", "FAIL"), True)[0] == "KILL"
    assert G.outcome(_with(rows, "T1", "Control", "FAIL"), True)[0] == "KILL"
    assert G.outcome(_with(rows, "T1", "Seasonal (held out)", "FAIL"), True)[0] == "ONE RETRY"
    for t in ("T2", "T3", "T4a", "T4b"):
        assert G.outcome(_with(rows, t, None, "FAIL"), True)[0] == "ONE RETRY"
    assert G.outcome(_with(rows, "Set can fail", None, "FAIL"), True)[0] == "ONE RETRY"
    assert G.outcome(_with(rows, "T5d", None, "FAIL"), True) == ("HOLD", "only T5 fails: T5d")
    # T5 and T2 both fail: ONE RETRY (HOLD is for T5 alone).
    assert G.outcome(_with(_with(rows, "T5d", None, "FAIL"), "T2", None, "FAIL"), True)[0] == "ONE RETRY"
    # The ungated rows decide nothing.
    assert G.outcome(_with(rows, "T1", "`cold_start` (not gated)", "reported"), True)[0] == "CONTINUE"
    # A test with no row was not run: failed.
    assert G.summarize([r for r in rows if r.test != "T5c"])["T5c"] == "FAIL"
    assert G.outcome(rows, report_ran=False)[0] == "HOLD"


def test_a_test_that_was_not_run_counts_as_failed(tmp_path, monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("synthetic breakage")
    monkeypatch.setattr(G, "score_seeds", broken)
    monkeypatch.setattr(G.pilot, "run_pilot", broken)
    with pytest.raises(SystemExit) as e:
        G.main(["--seed", "11", "--rehearsal", "--n-accounts", "20", "--out", str(tmp_path / "o")])
    assert e.value.code == 1
    md = (tmp_path / "o" / "gate.md").read_text()
    data = json.loads((tmp_path / "o" / "gate.json").read_text())
    assert all(v == "FAIL" for v in data["summary"].values())
    assert data["outcome"] == "HOLD" and "not run: the report stopped" in md and "not run: the replay stopped" in md
    assert set(data["errors"]) == {"report", "standard set", "replay"}


@pytest.fixture(scope="module")
def tiny(tmp_path_factory):
    """A tiny rehearsal: 120 accounts of the gate config, a 7-person panel on 2 dates.
    The seed-42 standard set is scored in full: it is the row FR-A9 pins."""
    out = tmp_path_factory.mktemp("gate") / "run"
    res = G.main(["--seed", "11", "--rehearsal", "--jobs", "4", "--n-accounts", "120", "--panel", "7",
                  "--dates", "2", "--out", str(out)])
    return res, out


def test_tiny_rehearsal_lists_every_test_and_group(tiny):
    res, out = tiny
    assert not res.errors
    md = (out / "gate.md").read_text()
    lines = md.splitlines()
    for test in ("T1", "T2"):
        for g in G.REPORTED:
            assert any(ln.startswith(f"| {test} | {G._name(g)} |") for ln in lines), (test, g)
    for test in ("T3", "T4a", "T4b", *G.T5_TESTS, "Set can fail", "Known failure"):
        assert any(ln.startswith(f"| {test} |") for ln in lines), test
    assert sum(ln.startswith("| T5") and "| Pilot panel |" in ln for ln in lines) == 10
    assert len(res.rows) == 2 * 17 + 3 + 10 + 2
    did = G.dataset_id(G.gate_config(11, 120))
    assert f"`{did}`" in md and res.dataset_ids["gate set"] == did and f"`{SEED_42_ID}`" in md
    assert "`gen1.3.0-bd64110d-s4242`" in md
    assert "95% interval" in md and "caught " in md
    # The ungated rows are reported, never PASS or FAIL.
    for ln in lines:
        if "(not gated)" in ln and ln.startswith("| T"):
            assert ln.endswith("| reported |")
    # 120 accounts hold under 400 shortfalls in every group: T1 cannot pass, by ML-S18.
    assert res.summary["T1"] == "FAIL" and "under 400 shortfalls, so not passed" in md
    assert res.summary["T5"] == "PASS" and res.outcome == "KILL"
    # Every group is printed in the full report: Table A and Table B (7.5).
    rep = (out / "report.md").read_text()
    assert "## Table A" in rep and "## Table B" in rep and "Seasonal (held out)" in rep


def test_rehearsal_marks_every_output(tiny):
    res, out = tiny
    did = res.dataset_ids["gate set"]
    assert res.rehearsal and (out / "REHEARSAL").read_text().startswith("REHEARSAL")
    md = (out / "gate.md").read_text()
    assert md.startswith("# REHEARSAL of the Stage A gate") and G.REHEARSAL_MARK in md
    assert "if this were the gate run (a rehearsal decides nothing)" in md
    data = json.loads((out / "gate.json").read_text())
    assert data["rehearsal"] is True and data["mark"] == G.REHEARSAL_MARK and data["seed"] == 11
    assert G.REHEARSAL_MARK in (out / "report.md").read_text().splitlines()[0]
    p = out / "pilot" / did
    assert G.REHEARSAL_MARK in (p / "t5.md").read_text().splitlines()[0]
    assert G.REHEARSAL_MARK in (p / "pack" / "reading_pack.md").read_text().splitlines()[0]
    assert json.loads((p / "t5.json").read_text())["rehearsal"] is True
    # Nothing is written under the repo.
    assert not G._inside_repo(out)


def test_the_seed_42_row_is_pinned(tiny):
    """FR-A9: the gate recomputes the seed-42 rows on every run; they must not move."""
    res, out = tiny
    md = (out / "gate.md").read_text()
    assert res.dataset_ids["standard set (T4b)"] == SEED_42_ID
    section = md.split("## The seed-42 row", 1)[1].splitlines()
    rows = [ln for ln in section if ln.startswith("| All forecasts") or ln.startswith("| Freelance")]
    assert [r.rsplit(" | ", 1)[0] + " |" for r in rows] == SEED_42_ROWS   # all but ETS's column
    assert T4B_ROW in md.splitlines()
