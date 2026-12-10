"""Score forecasts separately on each harder scenario and held-out persona: the gate report.

A scenario row covers the forecasts made from a week before it starts until it ends,
on the accounts it was applied to: those are the forecasts it can make wrong. Cold
start covers forecasts made after the account opened. Held-out personas cover all of
their forecasts. The control group is accounts with no scenario and a default persona.

``scenario_report`` is the older one-method table. With no threshold it picks one on the
control group (most shortfalls caught with at most 1 false alarm per user per month).

``gate_report`` is the Stage A report (stage-a-concierge-forecasts.md, 7.3 and 7.5). It
scores one or more seeds together with all three methods. It always prints Table A: the
five default income types, 13 rows, with counts, 95% intervals resampled by account,
ETS at the simulation's false-alarm rate, control coverage by income type, the
reliability table and recurring-detection scores. Table B, the held-out income types and
the rows that are not gated, prints only with ``--held-out``.

Run:  python -m shortfall_ml.eval.scenarios --seed 1207      # at the one alert rule, DEFAULT_THRESHOLD
      python ml/scripts/acceptance_table.py      # Table A on the eight development seeds
"""
from __future__ import annotations

import argparse
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from ..clean.merchants import add_merchant
from ..data.loaders import daily_balances, daily_net_flow
from ..data.synth import HELD_OUT_PERSONAS, PERSONAS, SynthConfig, dataset_id, generate
from ..recurring.detect import detect_recurring, score_detection
from ..forecast.reference import FORECAST_SIMS, reference_id
from ..risk import DEFAULT_THRESHOLD
from .backtest import METHODS, origins, run_backtest
from .metrics import WEEKS_PER_MONTH, alert_metrics, choose_threshold, threshold_curve

LEAD_DAYS = 7  # forecasts made this many days before a scenario starts still count toward it


def scenario_windows(labels: pd.DataFrame, accounts: pd.DataFrame) -> pd.DataFrame:
    """One row per (group, account, first as_of, last as_of) that a group's metrics cover."""
    rows = []
    for r in labels.itertuples(index=False):
        lo = r.start_date if r.scenario == "cold_start" else r.start_date - pd.Timedelta(days=LEAD_DAYS)
        rows.append((r.scenario, r.account_id, lo, r.end_date))
    far_lo, far_hi = pd.Timestamp.min, pd.Timestamp.max
    for r in accounts[accounts["persona"].isin(HELD_OUT_PERSONAS)].itertuples(index=False):
        rows.append((f"persona:{r.persona}", r.account_id, far_lo, far_hi))
    touched = set(labels["account_id"])
    for r in accounts.itertuples(index=False):
        if r.account_id not in touched and r.persona not in HELD_OUT_PERSONAS:
            rows.append(("control", r.account_id, far_lo, far_hi))
    return pd.DataFrame(rows, columns=["group", "account_id", "lo", "hi"])


def _rows_for(bt: pd.DataFrame, windows: pd.DataFrame) -> pd.DataFrame:
    m = bt.merge(windows, on="account_id")
    return m[(m["as_of"] >= m["lo"]) & (m["as_of"] <= m["hi"])]


def scenario_report(bt: pd.DataFrame, labels: pd.DataFrame, accounts: pd.DataFrame,
                    method: str = "simulation", threshold: float | None = None,
                    min_recall: float = 0.60, max_false_alarms: float = 1.0) -> tuple[pd.DataFrame, float]:
    """Metrics per group for one method. Returns (table, threshold used)."""
    d = bt[bt["method"] == method]
    win = scenario_windows(labels, accounts)
    scored = _rows_for(d, win)
    if threshold is None:
        control = scored[scored["group"] == "control"]
        threshold = float(choose_threshold(threshold_curve(control, method), max_false_alarms)["threshold"])
    order = ["control"] + [g for g in sorted(win["group"].unique()) if g != "control"]
    out = []
    for g in order:
        part = scored[scored["group"] == g]
        if part.empty:
            continue
        m = alert_metrics(part, threshold, 7)
        ok = (m["recall"] >= min_recall) and (m["false_alarms_per_user_month"] <= max_false_alarms)
        out.append({"group": g, "accounts": part["account_id"].nunique(), "forecasts": len(part),
                    "shortfalls": m["shortfalls"], "recall_7d": m["recall"],
                    "false_alarms_per_user_month": m["false_alarms_per_user_month"],
                    "p10_p90_coverage": part["coverage"].mean(), "mae_$": part["mae"].mean(),
                    "meets_bar": bool(ok) if m["shortfalls"] else None})
    return pd.DataFrame(out).set_index("group"), threshold


def to_markdown(table: pd.DataFrame, threshold: float, method: str) -> str:
    fmt = table.copy()
    fmt["recall_7d"] = fmt["recall_7d"].map(lambda v: "n/a" if pd.isna(v) else f"{v:.0%}")
    fmt["false_alarms_per_user_month"] = fmt["false_alarms_per_user_month"].map("{:.2f}".format)
    fmt["p10_p90_coverage"] = fmt["p10_p90_coverage"].map("{:.2f}".format)
    fmt["mae_$"] = fmt["mae_$"].map("${:,.0f}".format)
    fmt["meets_bar"] = fmt["meets_bar"].map({True: "yes", False: "**no**", None: "n/a"})
    head = (f"Method `{method}`, alert threshold {threshold:.2f} (chosen on the control group). "
            "Bar: at least 60% of shortfalls caught 7 days ahead, at most 1 false alarm per user per month.\n\n")
    cols = ["accounts", "forecasts", "shortfalls", "recall_7d", "false_alarms_per_user_month",
            "p10_p90_coverage", "mae_$", "meets_bar"]
    lines = ["| Group | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for g, r in fmt[cols].iterrows():
        lines.append(f"| {g} | " + " | ".join(str(r[c]) for c in cols) + " |")
    return head + "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------------------------
# The gate report (Stage A plan, step 1a)

SCENARIO_ROWS = ("income_drop", "job_loss", "pay_delay", "rent_increase", "new_bill", "bnpl")
NOT_GATED = ("cold_start", "shock_cluster")
TABLE_A = ("ALL", "control", "gig", "hourly", "freelance", "two_jobs", "salaried", *SCENARIO_ROWS)
TABLE_B = ("ALL", "tipped", "seasonal", *NOT_GATED)
LABELS = {"ALL": "All five types", "two_jobs": "Two jobs"}
LABELS_B = {"ALL": "All forecasts", "tipped": "Tipped (held out)", "seasonal": "Seasonal (held out)",
            "cold_start": "`cold_start` (not gated)", "shock_cluster": "`shock_cluster` (not gated)"}
N_BOOT, BOOT_SEED = 2000, 20261208
TOO_FEW = 100  # a rate behind fewer shortfalls prints "too few to judge" (ML-A3)
LIMITATION = ("Measured on synthetic data (dataset {ids}). It shows the model handles our generator. "
              "It says nothing about real people.")


@dataclass
class Scored:
    """Every method's backtest rows for one or more seeds, keyed by ``key`` = "<seed>/<account>"."""
    bt: pd.DataFrame          # run_backtest rows plus key, seed, persona
    windows: pd.DataFrame     # scenario_windows rows plus key
    detection: pd.DataFrame   # recurring-detection scores, one row per seed and account set
    dataset_ids: list[str]


def _generated(cfg: SynthConfig):
    """One seed's synthetic set: (tables, transactions, balances, net flow). Cached per process."""
    key = dataset_id(cfg) + f"/{cfg.n_accounts}"
    if key not in _GENERATED:
        _GENERATED.clear()  # one set at a time: a gate-size set is several GB
        tables = generate(cfg)
        txns = add_merchant(tables["transactions"])
        balances = daily_balances(txns, tables["accounts"], start=txns["date"].min(), end=txns["date"].max())
        net = daily_net_flow(txns, balances.index[0], balances.index[-1])[balances.columns]
        _GENERATED[key] = (tables, txns, balances, net)
    return _GENERATED[key]


_GENERATED: dict = {}
CHUNK = 1000  # accounts per simulation batch: peak memory, not results


def score_seed(cfg: SynthConfig, n_sims: int = FORECAST_SIMS, part: tuple[int, int] | None = None,
               extras: bool = True, chunk: int = CHUNK) -> Scored:
    """Generate one seed, backtest all three methods and keep what the report needs.

    Pooled shocks, income drops and range calibration come from the one reference
    population (``forecast.reference``), never from the accounts scored. ``part`` scores
    a share of the forecast dates (``run_backtest``); ``extras`` adds the windows and detection scores.
    """
    tables, txns, balances, net = _generated(cfg)
    accounts = tables["accounts"]
    bt = run_backtest(txns, balances, net, n_sims=n_sims, reference="shared", part=part, chunk=chunk)
    if not bt.empty:
        bt = bt.merge(accounts[["account_id", "persona"]], on="account_id")
        tag = str(cfg.seed)
        bt.insert(0, "key", tag + "/" + bt["account_id"])
        bt.insert(1, "seed", cfg.seed)
    win = det = None
    if extras:
        win = scenario_windows(tables["labels_scenarios"], accounts)
        win.insert(0, "key", str(cfg.seed) + "/" + win["account_id"])
        det = _detection(cfg.seed, balances, txns, accounts, tables)
    return Scored(bt, win, det, [dataset_id(cfg)])


def _detection(seed, balances, txns, accounts, tables) -> pd.DataFrame:
    """Recurring detection against the true streams at the first forecast date (day 60)."""
    as_of = origins(balances)[0]
    rows = []
    for name, ids in (("five default types", accounts.loc[accounts["persona"].isin(PERSONAS), "account_id"]),
                      ("all accounts", accounts["account_id"])):
        tx = txns[txns["account_id"].isin(set(ids))]
        lab_tx = tables["labels_transactions"][tables["labels_transactions"]["txn_id"].isin(set(tx["txn_id"]))]
        lab_rec = tables["labels_recurring"][tables["labels_recurring"]["account_id"].isin(set(ids))]
        sc = score_detection(detect_recurring(tx[tx["date"] <= as_of]), tx, lab_tx, lab_rec, as_of=as_of)
        rows.append({"seed": seed, "accounts": name, "as_of": as_of.date(), "detected": sc["detected"],
                     "true_findable": sc["true_findable"], "precision": sc["precision"], "recall": sc["recall"],
                     "cadence_accuracy": sc["cadence_accuracy"]})
    return pd.DataFrame(rows)


def _score_part(args):
    cfg, n_sims, part, extras, chunk = args
    return score_seed(cfg, n_sims, part, extras, chunk)


def _preload(items):
    from ..forecast.reference import preload
    preload(items)


def _forecast_dates(cfg: SynthConfig) -> list[pd.Timestamp]:
    days = pd.date_range(cfg.start_date, periods=cfg.days, freq="D")
    return origins(pd.DataFrame(index=days))


def score_seeds(cfg: SynthConfig, seeds: list[int], n_sims: int = FORECAST_SIMS, jobs: int = 1,
                chunk: int = CHUNK) -> Scored:
    """``score_seed`` for each seed, combined. Results do not depend on ``jobs`` or ``chunk``.

    With ``jobs`` > 1 the reference pool and calibration are worked out once per forecast
    date, in parallel, and handed to every worker. Then each seed is scored in one
    process, or, with fewer seeds than jobs, its forecast dates are split across
    processes (each generates the seed itself).
    """
    from ..forecast.reference import cached_dates, preload, reference_for
    dates = _forecast_dates(cfg)
    ref = []
    if jobs > 1:
        # Work out only the dates this process has not; hand every date to the workers.
        have = cached_dates()
        missing = [d for d in dates if d not in have]
        if missing:
            with ProcessPoolExecutor(max_workers=min(jobs, len(missing))) as ex:
                preload(ex.map(reference_for, missing))
        ref = [reference_for(d) for d in dates]
    groups = max(1, -(-jobs // len(seeds))) if jobs > 1 else 1
    groups = min(groups, len(dates))
    work = []
    for s in seeds:
        c = replace(cfg, seed=s)
        if groups == 1:
            work.append((c, n_sims, None, True, chunk))
        else:
            work += [(c, n_sims, (g, groups), g == 0, chunk) for g in range(groups)]
    if jobs > 1 and len(work) > 1:
        with ProcessPoolExecutor(max_workers=min(jobs, len(work)), initializer=_preload, initargs=(ref,)) as ex:
            parts = list(ex.map(_score_part, work))
    else:
        parts = [_score_part(w) for w in work]
    order = {s: k for k, s in enumerate(seeds)}
    bt = pd.concat([p.bt for p in parts if not p.bt.empty], ignore_index=True)
    method = {m: k for k, m in enumerate(METHODS)}
    bt = (bt.assign(_s=bt["seed"].map(order), _m=bt["method"].map(method))
            .sort_values(["_s", "as_of", "_m", "account_id"], kind="stable")
            .drop(columns=["_s", "_m"]).reset_index(drop=True))
    full = [p for p in parts if p.windows is not None]
    return Scored(bt, pd.concat([p.windows for p in full], ignore_index=True),
                  pd.concat([p.detection for p in full], ignore_index=True),
                  [i for p in full for i in p.dataset_ids])


def boot_ratio(num, den, key, n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> tuple[float, float, int]:
    """95% interval of sum(num) / sum(den) when accounts (``key``) are resampled with replacement.

    Every call starts its own generator at ``seed``, so a row's interval does not depend on
    which rows were printed before it. Returns (low, high, number of accounts).
    """
    g = pd.DataFrame({"n": np.asarray(num, float), "d": np.asarray(den, float), "k": np.asarray(key)}).groupby("k").sum()
    if g.empty:
        return float("nan"), float("nan"), 0
    n, d = g["n"].to_numpy(), g["d"].to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(g), size=(n_boot, len(g)))
    r = n[idx].sum(axis=1) / np.maximum(d[idx].sum(axis=1), 1e-12)
    return float(np.quantile(r, 0.025)), float(np.quantile(r, 0.975)), len(g)


def caught_at_false_alarm_rate(rows: pd.DataFrame, cap: float) -> float:
    """Share of shortfalls caught at the threshold that catches the most while its false-alarm
    rate (per user per month) is no higher than ``cap``. Used to put ETS at the simulation's rate."""
    e = rows[rows["eligible"]]
    p, y = e["prob_short_7"].to_numpy(), e["actual_short_7"].to_numpy().astype(bool)
    if not y.sum():
        return float("nan")
    o = np.argsort(-p, kind="stable")
    ps, ys = p[o], y[o]
    tp, fp = np.cumsum(ys), np.cumsum(~ys)
    last = np.r_[ps[1:] != ps[:-1], True]        # only cut between distinct stated chances
    ok = last & (fp / len(e) * WEEKS_PER_MONTH <= cap + 1e-12)
    return float(tp[ok].max() / ys.sum()) if ok.any() else 0.0


def _groups(bt: pd.DataFrame, windows: pd.DataFrame, five_types_only: bool):
    al = bt[bt["persona"].isin(PERSONAS)] if five_types_only else bt
    sc = al.merge(windows[["key", "group", "lo", "hi"]], on="key")
    sc = sc[(sc["as_of"] >= sc["lo"]) & (sc["as_of"] <= sc["hi"])]

    def rows(g):
        if g == "ALL":
            return al
        if g in PERSONAS or g in HELD_OUT_PERSONAS:
            return al[al["persona"] == g]
        return sc[sc["group"] == g]
    return al, sc, rows


def gate_table(bt: pd.DataFrame, windows: pd.DataFrame, threshold: float, groups=TABLE_A,
               five_types_only: bool = True) -> pd.DataFrame:
    """One row per group: counts, rates and their account-resampled intervals, and both baselines."""
    _, _, rows = _groups(bt, windows, five_types_only)
    out = []
    for g in groups:
        d = rows(g)
        s, ets, rlw = (d[d["method"] == m] for m in ("simulation", "ets", "repeat_last_week"))
        if s.empty:
            continue
        es = s[s["eligible"]]
        y = es["actual_short_7"].astype(bool).to_numpy()
        a = (es["prob_short_7"] >= threshold).to_numpy()
        tp, n, fp = int((a & y).sum()), int(y.sum()), int((a & ~y).sum())
        fa = fp / len(es) * WEEKS_PER_MONTH if len(es) else float("nan")
        clo, chi, _ = boot_ratio(a & y, y, es["key"])
        flo, fhi, _ = boot_ratio((a & ~y) * WEEKS_PER_MONTH, np.ones(len(es)), es["key"])
        vlo, vhi, n_acc = boot_ratio(s["coverage"], np.ones(len(s)), s["key"])
        out.append({"group": g, "accounts": n_acc, "forecasts": len(s), "shortfalls": n, "caught": tp,
                    "caught_rate": tp / n if n else float("nan"), "caught_lo": clo, "caught_hi": chi,
                    "false_alarms": fp, "fa_per_user_month": fa, "fa_lo": flo, "fa_hi": fhi,
                    "coverage": s["coverage"].mean(), "coverage_lo": vlo, "coverage_hi": vhi,
                    "mae": s["mae"].mean(),
                    "ets_caught_same_fa": caught_at_false_alarm_rate(ets, fa) if len(ets) else float("nan"),
                    "ets_mae": ets["mae"].mean() if len(ets) else float("nan"),
                    "rlw_mae": rlw["mae"].mean() if len(rlw) else float("nan"),
                    "too_few": n < TOO_FEW})
    return pd.DataFrame(out).set_index("group")


def control_by_type(bt: pd.DataFrame, windows: pd.DataFrame) -> pd.DataFrame:
    """Simulation P10-P90 coverage of the control group, by income type (T3 and T4a)."""
    _, sc, _ = _groups(bt, windows, five_types_only=True)
    c = sc[(sc["group"] == "control") & (sc["method"] == "simulation")]
    out = []
    for name, d in [*((p, c[c["persona"] == p]) for p in PERSONAS), ("All control", c)]:
        if d.empty:
            continue
        lo, hi, n = boot_ratio(d["coverage"], np.ones(len(d)), d["key"])
        out.append({"type": name, "accounts": n, "forecasts": len(d),
                    "shortfalls": int(d.loc[d["eligible"], "actual_short_7"].sum()),
                    "coverage": d["coverage"].mean(), "coverage_lo": lo, "coverage_hi": hi})
    return pd.DataFrame(out).set_index("type")


def reliability(bt: pd.DataFrame, bins: int = 10) -> pd.DataFrame:
    """Stated 7-day chance against what happened, in ``bins`` equal bins (ML-A5)."""
    e = bt[(bt["method"] == "simulation") & bt["eligible"]]
    b = np.minimum((e["prob_short_7"] * bins).astype(int), bins - 1)
    t = e.groupby(b).agg(forecasts=("prob_short_7", "size"), stated=("prob_short_7", "mean"),
                         happened=("actual_short_7", "mean"))
    t.index = [f"{i / bins:.1f}–{(i + 1) / bins:.1f}" for i in t.index]
    t.index.name = "stated chance"
    t["gap_points"] = 100 * (t["stated"] - t["happened"])
    return t


@dataclass
class GateReport:
    threshold: float
    control_choice: float | None   # what the control group would pick (decision 3a's rule): a check only
    table_a: pd.DataFrame
    control: pd.DataFrame
    reliability_a: pd.DataFrame
    table_b: pd.DataFrame | None
    reliability_all: pd.DataFrame | None


CHECK_MAX_FALSE_ALARMS = 0.5  # decision 3(a): the lowest 0.05 step with at most this many on control


def control_choice(scored: Scored) -> float | None:
    """The threshold the control group would pick by decision 3(a)'s rule: the lowest value on
    the 0.05 grid with at most 0.5 false alarms per user per month. Printed as a check; the
    report always scores ``DEFAULT_THRESHOLD`` (Stage A, step 3)."""
    _, sc, _ = _groups(scored.bt, scored.windows, five_types_only=True)
    control = sc[(sc["group"] == "control") & (sc["method"] == "simulation")]
    if control.empty:
        return None
    curve = threshold_curve(control, "simulation")
    ok = curve[curve["false_alarms_per_user_month"] <= CHECK_MAX_FALSE_ALARMS]
    return float(ok["threshold"].min()) if not ok.empty else None


def gate_report(scored: Scored, threshold: float = DEFAULT_THRESHOLD, held_out: bool = False) -> GateReport:
    """The gate report at ``threshold``, the one alert rule by default. It never picks its own."""
    al, _, _ = _groups(scored.bt, scored.windows, five_types_only=True)
    return GateReport(
        threshold, control_choice(scored),
        gate_table(scored.bt, scored.windows, threshold, TABLE_A, five_types_only=True),
        control_by_type(scored.bt, scored.windows),
        reliability(al),
        gate_table(scored.bt, scored.windows, threshold, TABLE_B, five_types_only=False) if held_out else None,
        reliability(scored.bt) if held_out else None)


def _pct(v, digits=1):
    return "n/a" if pd.isna(v) else f"{100 * v:.{digits}f}%"


def _gate_md(t: pd.DataFrame, labels: dict) -> list[str]:
    head = ("| Group | Accounts | Forecasts | Shortfalls | Caught | Share caught | 95% interval | False alarms "
            "| False alarms / user / month (95%) | P10–P90 coverage (95%) | Mean error "
            "| ETS: caught at the same false-alarm rate | ETS: mean error | Repeat last week: mean error |")
    lines = [head, "|" + "---|" * head.count(" | ") + "---|"]
    for g, r in t.iterrows():
        name = labels.get(g, f"`{g}`" if g in SCENARIO_ROWS + NOT_GATED else g.replace("_", " ").capitalize())
        if r["too_few"]:
            share, ci, ets = "too few to judge", "—", "too few to judge"
        else:
            share = _pct(r["caught_rate"])
            ci = f"{100 * r['caught_lo']:.0f}–{100 * r['caught_hi']:.0f}%"
            ets = _pct(r["ets_caught_same_fa"])
        lines.append(
            f"| {name} | {int(r['accounts']):,} | {int(r['forecasts']):,} | {int(r['shortfalls']):,} | {int(r['caught']):,} | {share} | {ci} "
            f"| {int(r['false_alarms']):,} | {r['fa_per_user_month']:.2f} ({r['fa_lo']:.2f}–{r['fa_hi']:.2f}) "
            f"| {r['coverage']:.3f} ({r['coverage_lo']:.3f}–{r['coverage_hi']:.3f}) | ${r['mae']:,.0f} | {ets} "
            f"| ${r['ets_mae']:,.0f} | ${r['rlw_mae']:,.0f} |")
    return lines


def _reliability_md(t: pd.DataFrame) -> list[str]:
    lines = ["| Stated chance | Forecasts | Mean stated | Happened | Gap (points) |", "|---|---|---|---|---|"]
    for b, r in t.iterrows():
        lines.append(f"| {b} | {int(r['forecasts']):,} | {_pct(r['stated'])} | {_pct(r['happened'])} | {r['gap_points']:+.1f} |")
    return lines


def report_markdown(rep: GateReport, scored: Scored, seeds: list[int], n_sims: int) -> str:
    ids = ", ".join(f"`{i}`" for i in scored.dataset_ids)
    check = (f"{rep.control_choice:.2f}" if rep.control_choice is not None else "none on the grid")
    thr = (f"{rep.threshold:.2f} on the 7-day chance, applied unchanged to every row"
           + (" (the one alert rule)" if rep.threshold == DEFAULT_THRESHOLD else " (**not** the one alert rule)")
           + f". Check: this run's control group would pick {check} (at most "
           f"{CHECK_MAX_FALSE_ALARMS} false alarms per user per month, 0.05 steps)")
    pool = (f"the reference population `{reference_id()}` (ml/configs/synth_reference.yaml), "
            "read up to each forecast date, as in `run.py`")
    held = ("Table B, the held-out income types (tipped, seasonal) and the rows that are not gated, is printed "
            "because `--held-out` was given. It decides nothing." if rep.table_b is not None else
            "Held out: the tipped and seasonal income types are not in Table A, and Table B is printed only "
            "with `--held-out` (Stage A plan, 7.5). Scenarios are not held out.")
    L = ["# Gate report (synthetic data)", "", LIMITATION.format(ids=ids), "",
         f"- Seeds: {', '.join(map(str, seeds))}. Methods: simulation ({n_sims} paths, seed 0), ETS, repeat last week.",
         f"- Alert: {thr}.",
         f"- Pooled shocks, income drops and range calibration: {pool}.",
         f"- Intervals: {N_BOOT:,} resamples of accounts, seed {BOOT_SEED}. "
         f"A share behind fewer than {TOO_FEW} shortfalls prints \"too few to judge\".",
         "- ETS is put at the simulation's false-alarm rate in each row: the most ETS catches at any threshold "
         "whose false-alarm rate is no higher.",
         f"- {held}", "",
         "## Table A: the acceptance set (synthetic data)", "",
         "Accounts with one of the five default income types.", "", *_gate_md(rep.table_a, LABELS), "",
         "## Control coverage by income type (synthetic data)", "",
         "| Income type | Accounts | Forecasts | Shortfalls | P10–P90 coverage | 95% interval |", "|---|---|---|---|---|---|"]
    for name, r in rep.control.iterrows():
        label = name if name == "All control" else name.replace("_", " ").capitalize()
        L.append(f"| {label} | {int(r['accounts']):,} | {int(r['forecasts']):,} | {int(r['shortfalls']):,} | {r['coverage']:.3f} "
                 f"| {r['coverage_lo']:.3f}–{r['coverage_hi']:.3f} |")
    L += ["", "## Reliability of the stated 7-day chance, Table A accounts (synthetic data)", "",
          *_reliability_md(rep.reliability_a), ""]
    det = scored.detection
    det = det if rep.table_b is not None else det[det["accounts"] == "five default types"]
    L += ["## Recurring detection at the first forecast date (synthetic data)", "",
          "| Seed | Accounts | Date | Detected | True and findable | Precision | Recall | Cadence right |",
          "|---|---|---|---|---|---|---|---|"]
    for r in det.itertuples(index=False):
        L.append(f"| {r.seed} | {r.accounts} | {r.as_of} | {r.detected:,} | {r.true_findable:,} | {r.precision:.3f} "
                 f"| {r.recall:.3f} | {r.cadence_accuracy:.3f} |")
    if rep.table_b is not None:
        L += ["", "## Table B: held-out and ungated rows (synthetic data)", "", "All accounts.", "",
              *_gate_md(rep.table_b, LABELS_B), "",
              "## Reliability of the stated 7-day chance, all accounts (synthetic data)", "",
              *_reliability_md(rep.reliability_all)]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> str:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--config", default="ml/configs/synth_hard.yaml")
    p.add_argument("--seed", type=int, action="append", help="score this seed (repeat for several); default: the config's")
    p.add_argument("--n-accounts", type=int, help="override the config's account count")
    p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD,
                   help="alert at this 7-day chance; default: the one alert rule, risk.DEFAULT_THRESHOLD")
    p.add_argument("--n-sims", type=int, default=FORECAST_SIMS, help="paths per forecast (run.py's number by default)")
    p.add_argument("--held-out", action="store_true", help="also print Table B: held-out and ungated rows")
    p.add_argument("--jobs", type=int, default=1, help="score in parallel; results do not change")
    p.add_argument("--out", help="also write the markdown report to this file")
    args = p.parse_args(argv)

    t0 = time.perf_counter()
    cfg = SynthConfig.from_yaml(args.config)
    if args.n_accounts:
        cfg = replace(cfg, n_accounts=args.n_accounts)
    seeds = args.seed or [cfg.seed]
    scored = score_seeds(cfg, seeds, args.n_sims, args.jobs)
    rep = gate_report(scored, args.threshold, args.held_out)
    md = report_markdown(rep, scored, seeds, args.n_sims)
    print(md)
    n_fc = int((scored.bt["method"] == "simulation").sum())
    print(f"({len(seeds)} seed(s) x {cfg.n_accounts} accounts, {n_fc:,} forecasts per method, "
          f"{time.perf_counter() - t0:.0f}s)")
    if args.out:
        Path(args.out).write_text(md)
    return md


if __name__ == "__main__":
    main()
