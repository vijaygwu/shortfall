"""Ablation for fix 1: score each forecast-range option on standard and hard synthetic data.

Run:  ml/.venv/bin/python ml/scripts/ablate_range.py [--n-sims 300] [--only base,all]
"""
from __future__ import annotations

import argparse
import time

import pandas as pd

from shortfall_ml.clean.merchants import add_merchant
from shortfall_ml.data.loaders import daily_balances, daily_net_flow
from shortfall_ml.data.synth import SynthConfig, generate
from shortfall_ml.eval.backtest import run_backtest
from shortfall_ml.eval.metrics import alert_metrics, choose_threshold, threshold_curve
from shortfall_ml.eval.scenarios import scenario_report

_OFF = {"pooled_shocks": False, "income_disruption": False}
VARIANTS = {  # every option is set explicitly, because A, B and D are now the defaults
    "base": dict(_OFF),
    "A_shocks": {**_OFF, "pooled_shocks": True},
    "B_income": {**_OFF, "income_disruption": True},
    "C_history": {**_OFF, "lookback_days": 112, "recency_half_life": 28},
    "A+B": {"pooled_shocks": True, "income_disruption": True},
    "all": {"pooled_shocks": True, "income_disruption": True, "lookback_days": 112, "recency_half_life": 28},
    "D_calibrate": {**_OFF, "_calibrate": True},
    "A+B+D": {"_calibrate": True},  # the defaults
}


def load(config: str):
    t = generate(SynthConfig.from_yaml(config))
    tx, ac = add_merchant(t["transactions"]), t["accounts"]
    bal = daily_balances(tx, ac, start=tx["date"].min(), end=tx["date"].max())
    net = daily_net_flow(tx, bal.index[0], bal.index[-1])[bal.columns]
    return tx, ac, bal, net, t["labels_scenarios"]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--n-sims", type=int, default=300)
    p.add_argument("--only", default=",".join(VARIANTS))
    args = p.parse_args()
    std, hard = load("ml/configs/synth.yaml"), load("ml/configs/synth_hard.yaml")
    rows, groups = [], {}
    for name in args.only.split(","):
        opts = dict(VARIANTS[name])
        cal = opts.pop("_calibrate", False)
        t0 = time.perf_counter()
        tx, ac, bal, net, _ = std
        bt = run_backtest(tx, bal, net, methods=("simulation",), n_sims=args.n_sims, sim_options=opts, calibrate_range=cal)
        chosen = choose_threshold(threshold_curve(bt, "simulation"))
        at05 = alert_metrics(bt, 0.5)
        tx, ac, bal, net, lab = hard
        bth = run_backtest(tx, bal, net, methods=("simulation",), n_sims=args.n_sims, sim_options=opts, calibrate_range=cal)
        table, thr = scenario_report(bth, lab, ac)
        groups[name] = table
        rows.append({"variant": name,
                     "std_coverage": bt["coverage"].mean(), "std_mae": bt["mae"].mean(),
                     "std_recall@chosen": chosen["recall"], "std_fa@chosen": chosen["false_alarms_per_user_month"],
                     "std_thr": chosen["threshold"], "std_recall@0.5": at05["recall"],
                     "std_fa@0.5": at05["false_alarms_per_user_month"],
                     "hard_coverage": bth["coverage"].mean(), "hard_mae": bth["mae"].mean(),
                     "hard_thr": thr, "seconds": time.perf_counter() - t0})
        print(f"{name} done ({rows[-1]['seconds']:.0f}s)", flush=True)
    pd.set_option("display.width", 220)
    print(pd.DataFrame(rows).set_index("variant").round(3).to_string())
    cov = pd.DataFrame({n: t["p10_p90_coverage"] for n, t in groups.items()}).round(2)
    rec = pd.DataFrame({n: t["recall_7d"] for n, t in groups.items()}).round(2)
    fa = pd.DataFrame({n: t["false_alarms_per_user_month"] for n, t in groups.items()}).round(2)
    print("\nHARD coverage by group\n", cov.to_string())
    print("\nHARD recall_7d by group (threshold chosen on control)\n", rec.to_string())
    print("\nHARD false alarms by group\n", fa.to_string())


if __name__ == "__main__":
    main()
