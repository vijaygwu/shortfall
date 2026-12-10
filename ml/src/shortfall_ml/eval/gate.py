"""The Stage A gate command (stage-a-concierge-forecasts.md, section 2 and step 11).

    python -m shortfall_ml.eval.gate --seed N [--rehearsal] [--jobs N] [--out DIR]

One command runs the whole gate on one seed and writes one table:

1. **The report** (T1-T4): ``eval.scenarios`` scores the gate set,
   ``ml/configs/synth_gate.yaml`` (12,000 accounts) with the seed given, at the one alert
   rule, ``risk.DEFAULT_THRESHOLD``, pooled over the one reference population. T4b also
   scores the standard set, ``synth.yaml`` on seed 42, for freelance mean error.
2. **The replay** (T5a-T5e): ``eval.pilot`` replays the 490-participant panel of the same
   gate set through export files, the importer and ``run.py``.

The table covers the 15 gated groups (all forecasts, control, the 7 income types with the
two held out, tipped and seasonal, and the 6 scenarios) and the two that are reported but
not gated (``cold_start``, ``shock_cluster``). A gated rate needs at least 400 shortfalls
(ML-S18): a group under 400 does not pass. Every rate is printed with its count, its 95%
interval (accounts resampled) and the dataset ids. On a rehearsal and on the gate run
every group is printed, held-out ones included (the plan's 7.5).

**A test that was not run counts as failed** (section 2, item 10): if the report or the
replay stops with an error, its tests are written as failed, "not run", and the command
exits 1 after writing the table.

The outcome follows the plan's table of four results: KILL if T1 fails on all forecasts
or on the control group; ONE RETRY if T1 fails in another group, if T2, T3 or T4 fails,
or if repeat-last-week catches 60% or more (item 9, "a set that can fail"); HOLD if only
T5 fails, or if T1-T4 were not run (no complete gate run); CONTINUE if every test passes,
and only once step 12 and the model-risk row are in, which this command cannot see. The
review on 2026-12-22 records the decision.

Seeds 42, 4242, 1207 and 11-17 are refused unless ``--rehearsal`` is given. A rehearsal
marks every output it writes as a rehearsal and decides nothing. ``--n-accounts``,
``--panel`` and ``--dates`` shrink a rehearsal for tests; a gate run refuses them.

Outputs go to ``--out`` (a new temporary folder by default), never under the repo:
``gate.md`` (the table), ``gate.json``, ``report.md`` (the full gate report, every
group) and ``pilot/<dataset id>/`` (the replay's files and its reading pack).

**Where to run it: the laptop**, in ``ml/.venv`` installed from ``requirements/dev.lock``
(FR-A3), as the rehearsals did. From the repo root, with a new, empty folder outside the
repo for the outputs::

    mkdir -p ~/shortfall-gate/seed-N
    PYTHONPATH=ml/src ml/.venv/bin/python -m shortfall_ml.eval.gate --seed N --jobs 8 --out ~/shortfall-gate/seed-N

A run peaks at about 28 GB across 8 jobs. The ``gate`` compose service runs the same
command in the Docker ``test`` image (``GATE_OUT`` mounted at ``/out``), but only after
Docker's memory is raised to 32 GB or more. Its numpy uses a different BLAS, so an ETS
figure can differ in the last digit between the two (docs/plans/infra-lock-file.md).

Synthetic data only (docs/decisions/0003-synthetic-users-only.md).
"""
from __future__ import annotations

import argparse
import json
import tempfile
import time
import traceback
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

import pandas as pd

from ..data.synth import SynthConfig, code_commit, dataset_id
from ..forecast.reference import FORECAST_SIMS, REFERENCE_SEED, reference_id
from ..risk import DEFAULT_THRESHOLD
from . import pilot, scenarios
from .metrics import WEEKS_PER_MONTH
from .scenarios import (NOT_GATED, SCENARIO_ROWS, control_by_type, gate_report, gate_table, reliability,
                        report_markdown, score_seeds)

REPO = Path(__file__).resolve().parents[4]
CONFIGS = REPO / "ml" / "configs"
GATE_CONFIG = CONFIGS / "synth_gate.yaml"
STANDARD_CONFIG = CONFIGS / "synth.yaml"
STANDARD_SEED = 42
DEVELOPMENT_SEEDS = (1207, 11, 12, 13, 14, 15, 16, 17)
BARRED_SEEDS = frozenset({STANDARD_SEED, REFERENCE_SEED, *DEVELOPMENT_SEEDS})

INCOME_TYPES = ("gig", "hourly", "freelance", "two_jobs", "salaried", "tipped", "seasonal")
GATED = ("ALL", "control", *INCOME_TYPES, *SCENARIO_ROWS)       # the 15 groups of T1 and T2
REPORTED = (*GATED, *NOT_GATED)                                  # and the two reported, not gated
HELD_OUT = ("tipped", "seasonal")

MIN_CAUGHT = 0.60             # T1
MAX_FALSE_ALARMS = 1.0        # T1, per user per month
MIN_SHORTFALLS = 400          # ML-S18: a gated rate needs this many behind it
COVERAGE_BAND = (0.75, 0.85)  # T3 and T4a
FREELANCE_MAE_GUARD = 814.0   # T4b: the tag's freelance mean error on the standard set (decision 7)
NAIVE_MAX = 0.60              # item 9: repeat last week must stay under this

LIMITATION = ("Measured on synthetic data (datasets {ids}). It shows the model handles our generator. "
              "It says nothing about real people.")
REHEARSAL_MARK = "REHEARSAL: not the gate run. It decides nothing (Stage A plan, section 2)."


class GateRefused(SystemExit):
    """The command refuses to run: a barred seed, a test-only flag on a gate run, a bad folder."""


# --------------------------------------------------------------------------- the seed and the set

def check_seed(seed: int, rehearsal: bool) -> None:
    """Refuse the standard, reference and development seeds unless this is a rehearsal."""
    if seed in BARRED_SEEDS and not rehearsal:
        raise GateRefused(
            f"seed {seed} is barred as a gate seed: 42 (standard set), 4242 (reference population), 1207 and "
            "11-17 (development seeds). The founder picks the gate seed after the tag. Use --rehearsal to "
            "run it as a rehearsal, which decides nothing.")
    if seed < 0:
        raise GateRefused(f"seed {seed}: a seed is a non-negative integer")


def gate_config(seed: int, n_accounts: int | None = None, path: Path = GATE_CONFIG) -> SynthConfig:
    """The gate set with ``seed``. The config leaves its seed empty: the command must give one."""
    cfg = SynthConfig.from_yaml(path)
    if cfg.seed is not None:
        raise ValueError(f"{path} must leave its seed empty (the founder picks it); it has {cfg.seed}")
    cfg = replace(cfg, seed=seed)
    return replace(cfg, n_accounts=n_accounts) if n_accounts else cfg


def standard_config() -> SynthConfig:
    cfg = SynthConfig.from_yaml(STANDARD_CONFIG)
    assert cfg.seed == STANDARD_SEED, f"{STANDARD_CONFIG} is the seed-{STANDARD_SEED} standard set"
    return cfg


# --------------------------------------------------------------------------- the tests

@dataclass
class Row:
    """One line of the gate table."""
    test: str
    group: str
    line: str
    numbers: str
    interval: str
    result: str                  # PASS, FAIL or "reported" (not gated)
    gated: bool = True
    values: dict = field(default_factory=dict)


def _pct(v) -> str:
    return "n/a" if pd.isna(v) else f"{100 * v:.1f}%"


def _money(v) -> str:
    return "n/a" if pd.isna(v) else f"${v:,.0f}"


def _name(g: str) -> str:
    if g == "ALL":
        return "All forecasts"
    if g in SCENARIO_ROWS or g in NOT_GATED:
        return f"`{g}`" + (" (not gated)" if g in NOT_GATED else "")
    return g.replace("_", " ").capitalize() + (" (held out)" if g in HELD_OUT else "")


def _verdict(ok: bool, gated: bool) -> str:
    if not gated:
        return "reported"
    return "PASS" if ok else "FAIL"


_COUNTS = ("accounts", "forecasts", "shortfalls", "caught", "false_alarms")


def _values(r: pd.Series) -> dict:
    """A table row as plain JSON values."""
    out = {}
    for k, v in r.items():
        if k == "too_few":
            out[k] = bool(v)
        elif pd.isna(v):
            out[k] = None
        else:
            out[k] = int(v) if k in _COUNTS else float(v)
    return out


def t1_t2_rows(table: pd.DataFrame) -> list[Row]:
    """T1 and T2 for every reported group, from ``gate_table`` over all accounts."""
    out = []
    for test in ("T1", "T2"):
        for g in REPORTED:
            gated = g in GATED
            if g not in table.index:
                out.append(Row(test, _name(g), "", "no forecasts in this group", "—",
                               "FAIL" if gated else "reported", gated))
                continue
            r = table.loc[g]
            n, enough = int(r["shortfalls"]), int(r["shortfalls"]) >= MIN_SHORTFALLS
            count_note = "" if enough or not gated else f"; under {MIN_SHORTFALLS} shortfalls, so not passed"
            if test == "T1":
                ok = enough and r["caught_rate"] >= MIN_CAUGHT and r["fa_per_user_month"] <= MAX_FALSE_ALARMS
                numbers = (f"{int(r['accounts']):,} accounts, {int(r['forecasts']):,} forecasts. Caught "
                           f"{int(r['caught']):,} of {n:,} shortfalls ({_pct(r['caught_rate'])}); "
                           f"{int(r['false_alarms']):,} false alarms, {r['fa_per_user_month']:.2f} per user per month"
                           + count_note)
                interval = (f"caught {100 * r['caught_lo']:.1f}–{100 * r['caught_hi']:.1f}%; "
                            f"false alarms {r['fa_lo']:.2f}–{r['fa_hi']:.2f}")
                line = f"caught ≥ {MIN_CAUGHT:.0%} and ≤ {MAX_FALSE_ALARMS:.1f} false alarms/user/month"
            else:
                a = r["ets_caught_same_fa"] < r["caught_rate"]
                b = r["mae"] < r["ets_mae"] and r["mae"] < r["rlw_mae"]
                ok = enough and bool(a) and bool(b)
                numbers = (f"(a) ETS at the same false-alarm rate catches {_pct(r['ets_caught_same_fa'])} against "
                           f"{_pct(r['caught_rate'])}: {'fewer' if a else '**not fewer**'}. (b) Mean error over 14 days "
                           f"{_money(r['mae'])} against ETS {_money(r['ets_mae'])} and repeat last week "
                           f"{_money(r['rlw_mae'])}: {'lower than both' if b else '**not lower than both**'}"
                           + count_note)
                interval = "—"
                line = "(a) ETS catches fewer at the same false-alarm rate; (b) lower mean error than ETS and repeat last week"
            out.append(Row(test, _name(g), line, numbers, interval, _verdict(ok, gated), gated, _values(r)))
    return out


def t3_t4a_rows(control: pd.DataFrame) -> list[Row]:
    lo_b, hi_b = COVERAGE_BAND
    out = []
    for test, key, label in (("T3", "All control", "Control"), ("T4a", "freelance", "Freelance control")):
        if key not in control.index:
            out.append(Row(test, label, "", "no control forecasts", "—", "FAIL"))
            continue
        r = control.loc[key]
        ok = lo_b <= r["coverage"] <= hi_b
        out.append(Row(test, label, f"P10–P90 coverage between {lo_b:.2f} and {hi_b:.2f}",
                       f"{int(r['accounts']):,} accounts, {int(r['forecasts']):,} forecasts. Coverage {r['coverage']:.3f}",
                       f"{r['coverage_lo']:.3f}–{r['coverage_hi']:.3f}", _verdict(ok, True), True,
                       {k: float(v) for k, v in r.items()}))
    return out


def t4b_row(standard: pd.DataFrame, did: str) -> Row:
    if "freelance" not in standard.index:
        return Row("T4b", "Freelance, standard set", "", "no freelance forecasts", "—", "FAIL")
    r = standard.loc["freelance"]
    ok = r["mae"] <= FREELANCE_MAE_GUARD
    return Row("T4b", f"Freelance, standard set (`{did}`)",
               f"mean error over 14 days ≤ ${FREELANCE_MAE_GUARD:,.0f} (the tag's)",
               f"{int(r['accounts']):,} accounts, {int(r['forecasts']):,} forecasts. Mean error {_money(r['mae'])}",
               "—", _verdict(ok, True), True, _values(r))


def naive_rate(bt: pd.DataFrame, threshold: float) -> dict:
    """Repeat last week at the one rule, over all forecasts: share caught and false alarms."""
    d = bt[(bt["method"] == "repeat_last_week") & bt["eligible"]]
    y = d["actual_short_7"].astype(bool).to_numpy()
    a = (d["prob_short_7"] >= threshold).to_numpy()
    n = int(y.sum())
    return {"shortfalls": n, "caught": int((a & y).sum()), "caught_rate": (a & y).sum() / n if n else float("nan"),
            "fa_per_user_month": float((a & ~y).sum() / len(d) * WEEKS_PER_MONTH) if len(d) else float("nan")}


def naive_row(bt: pd.DataFrame, threshold: float) -> Row:
    v = naive_rate(bt, threshold)
    ok = bool(v["shortfalls"]) and v["caught_rate"] < NAIVE_MAX
    return Row("Set can fail", "All forecasts, repeat last week",
               f"repeat last week catches under {NAIVE_MAX:.0%} (item 9, ML-S16)",
               f"Caught {v['caught']:,} of {v['shortfalls']:,} ({_pct(v['caught_rate'])}); "
               f"{v['fa_per_user_month']:.2f} false alarms per user per month", "—", _verdict(ok, True), True, v)


def reliability_row(bt: pd.DataFrame) -> Row:
    t = reliability(bt)
    above = t[t["stated"] > 0.10]
    worst = above["gap_points"].abs().idxmax() if len(above) else None
    text = ("no stated chance above 10%" if worst is None else
            f"{int((above['gap_points'].abs() > 10).sum())} of {len(above)} bins above 10% off by more than 10 "
            f"points; worst {worst}: stated {_pct(above.loc[worst, 'stated'])}, happened "
            f"{_pct(above.loc[worst, 'happened'])}")
    return Row("Known failure", "The stated 7-day chance (all forecasts)", "reported, not gated (decision 2)",
               text + ". The reliability table is in report.md", "—", "reported", False)


def t5_rows(summary: dict) -> list[Row]:
    out = []
    for c in summary["checks"]:
        out.append(Row(c["test"], "Pilot panel", c["what"],
                       f"{c['passed']:,} of {c['total']:,} ({c['line']})" + (f"; {c['note']}" if c["note"] else ""),
                       "—", "PASS" if c["result"] == "PASS" else "FAIL", True, dict(c)))
    return out


def not_run(tests: list[str], why: str) -> list[Row]:
    return [Row(t, "—", "", f"not run: {why}", "—", "FAIL") for t in tests]


# --------------------------------------------------------------------------- the outcome

T5_TESTS = ("T5a", "T5b", "T5c", "T5d", "T5e")
TEST_ORDER = ("T1", "T2", "T3", "T4a", "T4b", *T5_TESTS, "Set can fail", "Known failure")


def summarize(rows: list[Row]) -> dict[str, str]:
    """PASS or FAIL per test. A test passes only if every gated row of it passed; a test with
    no row at all was not run, and counts as failed."""
    out = {}
    for t in ("T1", "T2", "T3", "T4a", "T4b", *T5_TESTS, "Set can fail"):
        mine = [r for r in rows if r.test == t and r.gated]
        out[t] = "PASS" if mine and all(r.result == "PASS" for r in mine) else "FAIL"
    out["T4"] = "PASS" if out["T4a"] == out["T4b"] == "PASS" else "FAIL"
    out["T5"] = "PASS" if all(out[t] == "PASS" for t in T5_TESTS) else "FAIL"
    return out


def outcome(rows: list[Row], report_ran: bool) -> tuple[str, str]:
    """(result, reason) by the plan's table of results (section 2)."""
    s = summarize(rows)
    if not report_ran:
        return "HOLD", "T1–T4 did not all run, so there is no complete gate run (section 2, item 10)"
    t1 = {r.group: r.result for r in rows if r.test == "T1" and r.gated}
    if t1.get(_name("ALL")) != "PASS" or t1.get(_name("control")) != "PASS":
        return "KILL", "T1 fails on all forecasts or on the control group"
    retry = [t for t in ("T1", "T2", "T3", "T4") if s[t] != "PASS"]
    if s["Set can fail"] != "PASS":
        retry.append("the set is too easy (repeat last week catches 60% or more)")
    if retry:
        return "ONE RETRY", "fails: " + ", ".join(retry)
    if s["T5"] != "PASS":
        return "HOLD", "only T5 fails: " + ", ".join(t for t in T5_TESTS if s[t] != "PASS")
    return "CONTINUE", "T1–T5 all pass. CONTINUE also needs step 12 and the model-risk row (section 2)"


# --------------------------------------------------------------------------- the run

@dataclass
class GateResult:
    seed: int
    rehearsal: bool
    rows: list[Row]
    summary: dict
    outcome: str
    reason: str
    dataset_ids: dict
    out: Path
    errors: dict
    timings_s: dict

    @property
    def table(self) -> str:
        return (self.out / "gate.md").read_text()


def _inside_repo(p: Path) -> bool:
    try:
        p.resolve().relative_to(REPO)
        return True
    except ValueError:
        return False


def _prepare_out(out: str | Path | None) -> Path:
    root = Path(out) if out else Path(tempfile.mkdtemp(prefix="shortfall-gate-"))
    if _inside_repo(root):
        raise GateRefused(f"{root} is inside the repo ({REPO}); gate outputs are data and never committed. "
                          "Give a folder outside it")
    if root.exists() and any(root.iterdir()):
        raise GateRefused(f"{root} is not empty: the gate set is scored once and nothing is overwritten. "
                          "Give a new --out")
    root.mkdir(parents=True, exist_ok=True)
    return root


def run_gate(seed: int, rehearsal: bool = False, jobs: int = 1, out: str | Path | None = None,
             n_accounts: int | None = None, panel: int = pilot.PANEL_SIZE, dates: int | None = None,
             threshold: float = DEFAULT_THRESHOLD, progress=print) -> GateResult:
    """Run the report and the replay on the gate set with ``seed`` and write the table."""
    check_seed(seed, rehearsal)
    if not rehearsal and (n_accounts or dates is not None or panel != pilot.PANEL_SIZE):
        raise GateRefused("--n-accounts, --panel and --dates are for tests: a gate run uses the gate set as "
                          "configured. Add --rehearsal to use them")
    cfg = gate_config(seed, n_accounts)
    root = _prepare_out(out)
    if rehearsal:
        (root / "REHEARSAL").write_text(REHEARSAL_MARK + "\n")
    t0 = time.perf_counter()
    timings, errors = {}, {}
    did, std_cfg = dataset_id(cfg), standard_config()
    ids = {"gate set": did, "reference population": reference_id(), "standard set (T4b)": dataset_id(std_cfg)}
    mark = (f"> **{REHEARSAL_MARK}**\n\n" if rehearsal else "")
    rows: list[Row] = []

    # 1. The report: T1-T4 on the gate set, every group printed (7.5).
    report_ran = False
    t = time.perf_counter()
    try:
        progress(f"report: scoring {did} ({cfg.n_accounts:,} accounts), jobs {jobs}")
        scored = score_seeds(cfg, [seed], FORECAST_SIMS, jobs)
        rep = gate_report(scored, threshold, held_out=True)
        (root / "report.md").write_text(mark + report_markdown(rep, scored, [seed], FORECAST_SIMS))
        table = gate_table(scored.bt, scored.windows, threshold, REPORTED, five_types_only=False)
        rows += t1_t2_rows(table)
        rows += t3_t4a_rows(control_by_type(scored.bt, scored.windows))
        rows.append(naive_row(scored.bt, threshold))
        rows.append(reliability_row(scored.bt))
        report_ran = True
        del scored, rep
        scenarios._GENERATED.clear()   # the replay generates the set again; free this copy first
    except Exception as e:  # noqa: BLE001 - a test that was not run counts as failed
        errors["report"] = traceback.format_exc()
        rows += not_run(["T1", "T2", "T3", "T4a", "Set can fail"], f"the report stopped ({type(e).__name__}: {e})")
    timings["report (T1-T4a)"] = round(time.perf_counter() - t, 1)

    # T4b: freelance mean error on the standard set, seed 42.
    t = time.perf_counter()
    try:
        progress(f"T4b: scoring the standard set {ids['standard set (T4b)']}")
        std = score_seeds(std_cfg, [STANDARD_SEED], FORECAST_SIMS, jobs)
        std_table = gate_table(std.bt, std.windows, threshold, ("ALL", "freelance"), five_types_only=True)
        rows.append(t4b_row(std_table, ids["standard set (T4b)"]))
        standard_rows = std_table
        del std
    except Exception as e:  # noqa: BLE001
        errors["standard set"] = traceback.format_exc()
        rows += not_run(["T4b"], f"the standard set stopped ({type(e).__name__}: {e})")
        standard_rows = None
    timings["standard set (T4b)"] = round(time.perf_counter() - t, 1)

    # 2. The replay: T5a-T5e on the same gate set's panel.
    t = time.perf_counter()
    try:
        progress(f"replay: {panel} participants of {did}")
        summary = pilot.run_pilot(cfg, root / "pilot", panel, jobs, dates, progress=lambda s: None)
        rows += t5_rows(summary)
        _mark_pilot(root / "pilot" / did, rehearsal)
        pilot_peak = summary.get("peak_rss_gb")
    except BaseException as e:  # noqa: BLE001 - the replay's own refusals are SystemExit
        if isinstance(e, KeyboardInterrupt):
            raise
        errors["replay"] = traceback.format_exc()
        rows += not_run(list(T5_TESTS), f"the replay stopped ({type(e).__name__}: {e})")
        pilot_peak = None
    timings["replay (T5)"] = round(time.perf_counter() - t, 1)
    timings["total"] = round(time.perf_counter() - t0, 1)

    order = {t: k for k, t in enumerate(TEST_ORDER)}
    rows.sort(key=lambda r: order.get(r.test, len(order)))   # stable: groups keep their order
    result, reason = outcome(rows, report_ran and "standard set" not in errors)
    res = GateResult(seed, rehearsal, rows, summarize(rows), result, reason, ids, root, errors, timings)
    (root / "gate.md").write_text(gate_markdown(res, cfg, jobs, threshold, standard_rows))
    (root / "gate.json").write_text(json.dumps({
        "rehearsal": rehearsal, "mark": REHEARSAL_MARK if rehearsal else None, "seed": seed,
        "dataset_ids": ids, "config": asdict(cfg), "threshold": threshold, "paths": FORECAST_SIMS,
        "commit": code_commit(), "jobs": jobs, "summary": res.summary, "outcome": result, "reason": reason,
        "rows": [asdict(r) for r in rows], "errors": errors, "timings_s": timings,
        "replay_peak_rss_gb": pilot_peak,
        "standard_set_rows": None if standard_rows is None else
        {g: _values(r) for g, r in standard_rows.iterrows()},
    }, indent=2, default=str) + "\n")
    progress((root / "gate.md").read_text())
    return res


def _mark_pilot(folder: Path, rehearsal: bool) -> None:
    """The replay writes its own t5.md and t5.json; a rehearsal marks them too."""
    if not rehearsal:
        return
    md = folder / "t5.md"
    if md.exists():
        md.write_text(f"> **{REHEARSAL_MARK}**\n\n" + md.read_text())
    js = folder / "t5.json"
    if js.exists():
        d = json.loads(js.read_text())
        js.write_text(json.dumps({"rehearsal": True, "mark": REHEARSAL_MARK, **d}, indent=2, default=str) + "\n")
    pack = folder / "pack" / "reading_pack.md"
    if pack.exists():
        pack.write_text(f"> **{REHEARSAL_MARK}**\n\n" + pack.read_text())


def standard_markdown(t: pd.DataFrame) -> list[str]:
    """The seed-42 rows: the standard set's headline and its freelance row (T4b). Pinned by
    tests/test_gate.py (FR-A9): a moved digit fails the build."""
    lines = ["| Standard set, seed 42 | Accounts | Forecasts | Shortfalls | Caught | Share caught (95%) "
             "| False alarms / user / month (95%) | P10–P90 coverage (95%) | Mean error | ETS: mean error |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for g, r in t.iterrows():
        share = ("too few to judge" if r["too_few"] else
                 f"{_pct(r['caught_rate'])} ({100 * r['caught_lo']:.1f}–{100 * r['caught_hi']:.1f}%)")
        lines.append(f"| {'All forecasts' if g == 'ALL' else g.capitalize()} | {int(r['accounts']):,} "
                     f"| {int(r['forecasts']):,} | {int(r['shortfalls']):,} | {int(r['caught']):,} | {share} "
                     f"| {r['fa_per_user_month']:.2f} ({r['fa_lo']:.2f}–{r['fa_hi']:.2f}) "
                     f"| {r['coverage']:.3f} ({r['coverage_lo']:.3f}–{r['coverage_hi']:.3f}) | {_money(r['mae'])} "
                     f"| {_money(r['ets_mae'])} |")
    return lines


def gate_markdown(res: GateResult, cfg: SynthConfig, jobs: int, threshold: float,
                  standard_rows: pd.DataFrame | None) -> str:
    ids = ", ".join(f"`{v}`" for v in res.dataset_ids.values())
    s = res.summary
    title = ("# REHEARSAL of the Stage A gate (synthetic data)" if res.rehearsal
             else "# Stage A gate table (synthetic data)")
    L = [title, ""]
    if res.rehearsal:
        L += [f"> **{REHEARSAL_MARK}**", ""]
    L += [LIMITATION.format(ids=ids), "",
          f"- Seed {res.seed}{' (rehearsal)' if res.rehearsal else ''}. Gate set `{res.dataset_ids['gate set']}`: "
          f"{cfg.n_accounts:,} accounts, {cfg.days} days from {cfg.start_date}.",
          f"- Reference population `{res.dataset_ids['reference population']}`; standard set for T4b "
          f"`{res.dataset_ids['standard set (T4b)']}`.",
          f"- Alert: {threshold:.2f} on the 7-day chance, applied unchanged"
          + (" (the one alert rule, `risk.DEFAULT_THRESHOLD`)." if threshold == DEFAULT_THRESHOLD else
             " (**not** the one alert rule)."),
          f"- Simulation at {FORECAST_SIMS:,} paths. Code `{code_commit()}`. `--jobs {jobs}`; results do not "
          "depend on it.",
          f"- A gated rate needs at least {MIN_SHORTFALLS} shortfalls (ML-S18); a group under that does not pass. "
          "Intervals: 2,000 resamples of accounts, seed 20261208.",
          "- Held out: the tipped and seasonal income types never fit or accepted anything. On a rehearsal "
          "and on the gate run their rows are printed and gated (7.5). Scenarios are not held out.",
          "- A test that was not run counts as failed.", "",
          "## Result", "",
          "| Test | Result |", "|---|---|"]
    t1 = [r for r in res.rows if r.test == "T1" and r.gated]
    t2 = [r for r in res.rows if r.test == "T2" and r.gated]
    L += [f"| T1 | {s['T1']} ({sum(r.result == 'PASS' for r in t1)} of {len(GATED)} groups) |",
          f"| T2 | {s['T2']} ({sum(r.result == 'PASS' for r in t2)} of {len(GATED)} groups) |",
          f"| T3 | {s['T3']} |", f"| T4 | {s['T4']} (T4a {s['T4a']}, T4b {s['T4b']}) |",
          f"| T5 | {s['T5']} (" + ", ".join(f"{t} {s[t]}" for t in T5_TESTS) + ") |",
          f"| The set can fail | {s['Set can fail']} |", ""]
    verdict = f"**{res.outcome}**: {res.reason}."
    L += [("Outcome by the plan's rule, if this were the gate run (a rehearsal decides nothing): "
           if res.rehearsal else "Outcome by the plan's rule (section 2), for the review to record: ") + verdict, ""]
    L += ["## The gate table", "",
          "| Test | Group | Line | Numbers | 95% interval | Result |", "|---|---|---|---|---|---|"]
    for r in res.rows:
        res_txt = r.result if r.result != "FAIL" else "**FAIL**"
        L.append(f"| {r.test} | {r.group} | {r.line} | {r.numbers} | {r.interval} | {res_txt} |")
    if standard_rows is not None:
        L += ["", "## The seed-42 row (synthetic data, standard set; pinned in CI, FR-A9)", "",
              *standard_markdown(standard_rows)]
    if res.errors:
        L += ["", "## Errors", ""]
        for k, v in res.errors.items():
            L += [f"### {k}", "", "```", v.rstrip(), "```", ""]
    L += ["", "Timings (seconds): " + ", ".join(f"{k} {v}" for k, v in res.timings_s.items()) + "."]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> GateResult:
    p = argparse.ArgumentParser(description="Run the Stage A gate on one seed: the report (T1-T4) and the "
                                            "replay (T5), and write one table.")
    p.add_argument("--seed", type=int, required=True, help="the gate seed, picked by the founder after the tag")
    p.add_argument("--rehearsal", action="store_true",
                   help="allow a barred seed and the test-only flags; marks every output as a rehearsal")
    p.add_argument("--jobs", type=int, default=1, help="processes; results do not depend on it")
    p.add_argument("--out", help="output folder outside the repo, new or empty (default: a new temp folder)")
    p.add_argument("--n-accounts", type=int, help="rehearsal only, for tests: a smaller gate set")
    p.add_argument("--panel", type=int, default=pilot.PANEL_SIZE, help="rehearsal only, for tests: a smaller panel")
    p.add_argument("--dates", type=int, help="rehearsal only, for tests: replay the first N forecast dates")
    a = p.parse_args(argv)
    res = run_gate(a.seed, a.rehearsal, a.jobs, a.out, a.n_accounts, a.panel, a.dates)
    print(f"Wrote {res.out / 'gate.md'}")
    if res.errors:
        raise SystemExit(1)
    return res


if __name__ == "__main__":
    main()
