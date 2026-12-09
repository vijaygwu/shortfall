"""Score forecasts separately on each harder scenario and held-out persona.

A scenario row covers the forecasts made from a week before it starts until it ends,
on the accounts it was applied to: those are the forecasts it can make wrong. Cold
start covers forecasts made after the account opened. Held-out personas cover all of
their forecasts. The control group is accounts with no scenario and a default persona.

The alert threshold is chosen on the control group only (most shortfalls caught with at
most 1 false alarm per user per month) and then applied unchanged everywhere else, the
way a threshold tuned on ordinary accounts would meet a harder month.

Run:  python -m shortfall_ml.eval.scenarios --config ml/configs/synth_hard.yaml
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd

from ..clean.merchants import add_merchant
from ..data.loaders import daily_balances, daily_net_flow
from ..data.synth import HELD_OUT_PERSONAS, SynthConfig, generate
from .backtest import run_backtest
from .metrics import alert_metrics, choose_threshold, threshold_curve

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


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--config", default="ml/configs/synth_hard.yaml")
    p.add_argument("--method", default="simulation", choices=["simulation", "ets", "repeat_last_week"])
    p.add_argument("--n-sims", type=int, default=500)
    p.add_argument("--out", help="also write the markdown table to this file")
    args = p.parse_args(argv)

    t0 = time.perf_counter()
    cfg = SynthConfig.from_yaml(args.config)
    tables = generate(cfg)
    txns, accounts = add_merchant(tables["transactions"]), tables["accounts"]
    balances = daily_balances(txns, accounts, start=txns["date"].min(), end=txns["date"].max())
    net = daily_net_flow(txns, balances.index[0], balances.index[-1])[balances.columns]
    bt = run_backtest(txns, balances, net, methods=(args.method,), n_sims=args.n_sims)
    table, thr = scenario_report(bt, tables["labels_scenarios"], accounts, method=args.method)
    md = to_markdown(table, thr, args.method)
    print(md)
    print(f"({cfg.n_accounts} accounts, {len(bt):,} forecasts, {time.perf_counter() - t0:.0f}s)")
    if args.out:
        Path(args.out).write_text(md)


if __name__ == "__main__":
    main()
