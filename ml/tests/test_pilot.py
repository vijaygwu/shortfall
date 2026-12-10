"""Stage A step 10: the pilot replay, checks T5a-T5e and the reading pack.

A small replay (7 synthetic participants, one per income type and one per layout, from a
120-account set of the hard config, on 2 forecast dates) must pass every check and write
the pack. A second test runs the two command lines themselves, the importer and run.py
as ``python -m`` subprocesses, for the same 7 participants, and gets the same saved
files. Everything is written under pytest's temp folders. All data is synthetic.
"""
import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest

from shortfall_ml.data.exporters import LAYOUTS, NEEDS_CURRENT_BALANCE
from shortfall_ml.data.synth import ALL_PERSONAS, SynthConfig
from shortfall_ml.eval import pilot

CFG = replace(SynthConfig.from_yaml("ml/configs/synth_hard.yaml"), seed=1207, n_accounts=120)
SRC = str(Path(pilot.__file__).resolve().parents[2])


@pytest.fixture(scope="module")
def replayed(tmp_path_factory):
    out = tmp_path_factory.mktemp("pilot")
    s = pilot.run_pilot(CFG, out, panel_size=7, jobs=1, n_dates=2, progress=lambda m: None)
    return s, out / s["dataset_id"]


def test_every_check_passes_on_a_small_replay(replayed):
    s, _ = replayed
    for row in s["checks"]:
        assert row["result"] == "PASS", row
        assert row["total"] > 0, row
    t5a = [r for r in s["checks"] if r["test"] == "T5a"][0]
    assert t5a["total"] == 7 * len(LAYOUTS)
    assert {r["test"] for r in s["checks"]} == {"T5a", "T5b", "T5c", "T5d", "T5e"}
    assert s["participant_weeks"] >= 7


def test_the_panel_is_one_per_income_type_and_one_per_layout(replayed):
    s, root = replayed
    panel = pd.read_csv(root / "truth" / "panel.csv")
    assert sorted(panel["persona"]) == sorted(ALL_PERSONAS)
    assert sorted(panel["layout"]) == list(LAYOUTS)
    assert panel["participant_id"].str.fullmatch(r"acct_\d{4}").all()   # generated ids, never names


def test_the_outputs_and_the_reading_pack_are_written(replayed):
    s, root = replayed
    assert (root / "manifest.json").exists() and (root / "t5.md").exists()
    assert json.loads((root / "t5.json").read_text())["dataset_id"] == s["dataset_id"]
    pack = (root / "pack" / "reading_pack.md").read_text()
    assert len(s["reading_pack"]) == 7                       # min(4, 1) of each of 7 types
    for pid in s["reading_pack"]:
        assert f"## {pid} (" in pack
    assert s["dataset_id"] in pack and "says nothing about real people" in pack
    assert "**First message" in pack and "**Last message" in pack and "| Date | Description |" in pack


def test_truth_stays_out_of_participant_folders(replayed):
    _, root = replayed
    for folder in (root / "participants").iterdir():
        assert sorted(p.name for p in folder.iterdir()) == ["accounts.csv", "dataset.json", "forecasts",
                                                            "transactions.csv"]
    assert (root / "truth" / "balances.csv").exists()


def test_results_do_not_depend_on_jobs(replayed, tmp_path):
    s1, root1 = replayed
    s2 = pilot.run_pilot(CFG, tmp_path, panel_size=7, jobs=2, n_dates=1, progress=lambda m: None)
    root2 = tmp_path / s2["dataset_id"]
    d = s2["forecast_dates"][0]
    saved2 = sorted(root2.glob(f"participants/*/forecasts/{d}.*"))
    assert saved2
    for p in saved2:
        assert p.read_text() == (root1 / p.relative_to(root2)).read_text()
    assert all(r["result"] == "PASS" for r in s2["checks"])


def test_a_wrong_figure_or_a_wrong_heads_up_is_caught(replayed):
    _, root = replayed
    rec_path = sorted(root.glob("participants/*/forecasts/*.json"))[0]
    rec = json.loads(rec_path.read_text())
    msg = pilot.message_of(rec_path.with_suffix(".txt").read_text())
    assert pilot.check_message(msg, rec)["problems"] == []
    lines = msg.split("\n")
    assert lines[0].startswith("Your money forecast for ")
    wrong = "\n".join(["Your money forecast for Mon Jan 1 to Tue Jan 2:"] + lines[1:])
    assert pilot.check_message(wrong, rec)["problems"]
    dollars = next(ln for ln in lines if "$" in ln and not ln.startswith("- Chance"))
    off = "\n".join(ln if ln != dollars else ln.replace("$", "$9", 1) for ln in lines)
    assert pilot.check_message(off, rec)["problems"]
    flipped = dict(rec, warned=not rec["warned"])
    assert pilot.check_message(msg, flipped)["rule"]
    short = dict(rec, history_days=10)
    assert pilot.check_message(msg + "\nYou look on track for the next two weeks.", short)["track"]


def test_a_low_point_rounded_twice_may_differ_by_one_cent():
    """The message rounds the lowest P50 with numpy, the record each day with Python: at a
    half cent they can part by one cent (seed 11 at gate size). A dollar off is still caught."""
    assert pilot._money_ok("-$3,718", -3718.51, cents_only=True)       # -3718.50 prints $3,718
    assert pilot._money_ok("-$3,719", -3718.51, cents_only=True)
    assert not pilot._money_ok("-$3,717", -3718.51, cents_only=True)
    assert not pilot._money_ok("-$3,720", -3718.51, cents_only=True)
    assert not pilot._money_ok("-$3,718", -3718.62, cents_only=True)


def _until_case(until: str | None, warned: bool = True, pay_after: bool = True):
    """A hand-made record and message: short on Sun Aug 2, pay on Fri Jul 31 (before it,
    the pay quoted) and, if ``pay_after``, on Fri Aug 14 (after the 14 days, in the 35)."""
    dates = pd.date_range("2026-07-30", periods=14)
    p10 = [50.0, 50.0, 50.0, -200.0] + [-100.0] * 10
    pays = [{"merchant": "payroll", "amount": 1000.0, "date": "2026-07-31"}]
    if pay_after:
        pays.append({"merchant": "payroll", "amount": 1000.0, "date": "2026-08-14"})
    rec = {"participant_id": "acct_0001", "forecast_date": "2026-07-29", "history_days": 100,
           "balance_today": 80.0,
           "days": [{"date": str(d.date()), "p10": v, "p50": 100.0, "p90": 300.0} for d, v in zip(dates, p10)],
           "chance_short_7": 0.5 if warned else 0.02, "chance_short_14": 0.6 if warned else 0.05,
           "rule": {"threshold": 0.1, "on": "chance_short_7"}, "warned": warned,
           "bills_quoted": [], "pay_quoted": pays[:1], "pay_window_days": 35, "pay_expected": pays}
    chances = ("50%", "60%") if warned else ("2%", "5%")
    lines = ["Your money forecast for Thu Jul 30 to Wed Aug 12:", "",
             "- Likely lowest balance: $100; in a bad case: -$200 around Sun Aug 2.",
             f"- Chance of going below $0 in the next 7 days: {chances[0]}.",
             f"- Chance of going below $0 in the next 14 days: {chances[1]}.",
             "- Next expected pay: about $1,000 from Payroll on Fri Jul 31.", ""]
    if warned:
        lines.append("Heads up: you may be up to $200 short if the next days go badly around Sun Aug 2. "
                     f"Moving a bill or holding back spending{f' until {until}' if until else ''} would help.")
    else:
        lines.append("You look on track for the next two weeks.")
    return "\n".join(lines), rec


def test_an_until_date_is_checked_exactly_against_the_record():
    """The first pay (Jul 31) falls before the short day, so before pay_expected the
    check could only ask that "until" came after Aug 2. Now Aug 14 is the only right day."""
    msg, rec = _until_case("Fri Aug 14")
    c = pilot.check_message(msg, rec)
    assert c["problems"] == [] and c["rule"] == []
    assert (c["until_exact"], c["until_bad"], c["order_only"]) == (1, 0, 0)
    for off in ("Sat Aug 15", "Thu Aug 13"):                     # one day late, one day early
        msg, rec = _until_case(off)
        c = pilot.check_message(msg, rec)
        assert any(p.startswith(f"until {off}") for p in c["problems"]), c
        assert c["until_bad"] == 1
    msg, rec = _until_case(None)                                 # a pay comes after, but no "until"
    assert pilot.check_message(msg, rec)["problems"]


def test_a_message_with_no_until_is_unaffected():
    msg, rec = _until_case(None, pay_after=False)                # a warning with no pay after the short day
    c = pilot.check_message(msg, rec)
    assert c["problems"] == [] and (c["until_exact"], c["until_bad"]) == (0, 0)
    msg, rec = _until_case(None, warned=False)                   # no warning at all
    c = pilot.check_message(msg, rec)
    assert c["problems"] == [] and c["rule"] == [] and (c["until_exact"], c["until_bad"]) == (0, 0)


def test_a_record_saved_before_pay_expected_is_still_read():
    msg, rec = _until_case("Fri Aug 14")
    old = {k: v for k, v in rec.items() if k not in ("pay_expected", "pay_window_days")}
    c = pilot.check_message(msg, old)
    assert c["problems"] == [] and (c["until_exact"], c["order_only"]) == (0, 1)


def test_too_few_accounts_of_a_type_is_said_plainly():
    accounts = pd.DataFrame({"account_id": [f"acct_{i:04d}" for i in range(1, 15)],
                             "persona": ["gig"] * 8 + ["hourly"] * 6})
    with pytest.raises(pilot.PanelError, match="hourly 6"):
        pilot.draw_panel(accounts, ["gig", "hourly"], 14, seed=1207)
    with pytest.raises(pilot.PanelError, match="multiple of 2"):
        pilot.draw_panel(accounts, ["gig", "hourly"], 5, seed=1207)


def test_a_full_panel_is_70_per_income_type_and_70_per_layout():
    accounts = pd.DataFrame({"account_id": [f"acct_{i:04d}" for i in range(1, 1401)],
                             "persona": [ALL_PERSONAS[i % 7] for i in range(1400)]})
    panel = pilot.draw_panel(accounts, ALL_PERSONAS, 490, seed=1207)
    assert panel["participant_id"].is_unique and len(panel) == 490
    assert set(panel["persona"].value_counts()) == {70}
    assert set(panel["layout"].value_counts()) == {70}
    assert set(panel.groupby(["persona", "layout"]).size()) == {10}
    assert panel.equals(pilot.draw_panel(accounts, ALL_PERSONAS, 490, seed=1207))       # the same draw
    assert not panel.equals(pilot.draw_panel(accounts, ALL_PERSONAS, 490, seed=11))
    ids = pilot.reading_pack_ids(panel, ALL_PERSONAS)
    assert len(ids) == 28
    gig = sorted(panel.loc[panel["persona"] == "gig", "participant_id"])[:4]
    assert ids[:4] == gig


def _parallel(cmds, env):
    procs = [subprocess.Popen(c, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for c in cmds]
    outs = [p.communicate() for p in procs]
    for c, p, (out, err) in zip(cmds, procs, outs):
        assert p.returncode == 0, (c, out[-500:], err[-2000:])
    return [o for o, _ in outs]


def test_the_two_command_lines_for_7_participants_one_per_layout(replayed, tmp_path):
    """The importer and run.py as the plan's section 4 runs them, as subprocesses."""
    _, root = replayed
    ps = pilot.prepare(CFG, 7, n_dates=2)
    assert sorted(a.layout for a in ps.accounts.values()) == list(LAYOUTS)
    env = {**os.environ, "PYTHONPATH": SRC + os.pathsep + os.environ.get("PYTHONPATH", "")}
    parts = tmp_path / "participants"
    last = {}
    for k, d in enumerate(ps.dates):
        imports, runs = [], []
        for pid, acc in ps.accounts.items():
            if pd.Timestamp(acc.txns["date"].min()) > d:
                continue
            k_acc = 0 if pid not in last else 1
            e = pilot.weekly_export(acc, d, k_acc, last.get(pid), tmp_path / "exports" / pid, ps.manifest)
            last[pid] = e.end
            cmd = [sys.executable, "-m", "shortfall_ml.data.importers", str(e.path), "--participant", pid,
                   "--out", str(parts)]
            if acc.layout in NEEDS_CURRENT_BALANCE:
                cmd += ["--current-balance", f"{e.current_balance:.2f}"]
            imports.append(cmd)
            runs.append([sys.executable, "-m", "shortfall_ml.run", "--participant", pid, "--data", str(parts),
                         "--as-of", str(d.date()), "--save"])
        _parallel(imports, env)
        for out in _parallel(runs, env):
            assert "saved to" in out and "----- message -----" in out
    saved = sorted(parts.glob("*/forecasts/*"))
    assert len(saved) >= 14
    for p in saved:   # the same files as the in-process replay
        assert p.read_text() == (root / "participants" / p.relative_to(parts)).read_text(), p
