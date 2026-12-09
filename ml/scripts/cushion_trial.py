"""What a low-cushion warning would cost: extra shortfalls caught against extra false alarms.

One backtest per set (fix 1 defaults, the shared reference population over the set's own
dates, the shared threshold), then each cushion rule folded into its warnings. All data
synthetic.

    python ml/scripts/cushion_trial.py [--seeds 1207,11,12] [--weeks 0,0.25,0.5,0.75,1]
"""
from __future__ import annotations

import argparse
import time
from dataclasses import replace

import pandas as pd

from shortfall_ml.clean import add_merchant
from shortfall_ml.data import daily_balances, daily_net_flow
from shortfall_ml.data.synth import SynthConfig, generate
from shortfall_ml.eval.backtest import run_backtest
from shortfall_ml.eval.metrics import WEEKS_PER_MONTH, alert_metrics
from shortfall_ml.eval.scenarios import scenario_report
from shortfall_ml.forecast.reference import reference_population
from shortfall_ml.risk import DEFAULT_THRESHOLD
from shortfall_ml.risk.cushion import with_cushion

GROUPS = ["control", "shock_cluster", "cold_start"]


def backtest(cfg: SynthConfig, n_sims: int):
    t = generate(cfg)
    tx, ac = add_merchant(t["transactions"]), t["accounts"]
    bal = daily_balances(tx, ac, start=tx["date"].min(), end=tx["date"].max())
    net = daily_net_flow(tx, bal.index[0], bal.index[-1])[bal.columns]
    start = pd.Timestamp(cfg.start_date)
    ref = reference_population(start, start + pd.Timedelta(days=cfg.days - 1))
    bt = run_backtest(tx, bal, net, methods=("simulation",), n_sims=n_sims, reference=ref)
    return tx, ac, t["labels_scenarios"], bt


def score(name, tx, ac, lab, bt, weeks, thr):
    rows = []
    for w in weeks:
        b = with_cushion(bt, tx, w) if w > 0 else bt
        m = alert_metrics(b, thr)
        r = {"set": name, "weeks": w, "all_recall": m["recall"], "all_fa": m["false_alarms_per_user_month"],
             "caught": round(m["recall"] * m["shortfalls"]), "shortfalls": m["shortfalls"],
             "false_alarms": round(m["false_alarms_per_user_month"] * m["user_weeks"] / WEEKS_PER_MONTH)}
        if lab is not None and len(lab):
            table, _ = scenario_report(b, lab, ac, threshold=thr)
            for g in GROUPS:
                if g in table.index:
                    r[f"{g}_recall"] = table.loc[g, "recall_7d"]
                    r[f"{g}_fa"] = table.loc[g, "false_alarms_per_user_month"]
        rows.append(r)
    out = pd.DataFrame(rows)
    base = out.iloc[0]
    extra_caught = out["caught"] - base["caught"]
    out["fa_per_extra_catch"] = (out["false_alarms"] - base["false_alarms"]) / extra_caught.where(extra_caught > 0)
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--seeds", default="1207", help="hard-config seeds")
    p.add_argument("--weeks", default="0,0.25,0.5,0.75,1.0")
    p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    p.add_argument("--n-sims", type=int, default=500)
    p.add_argument("--standard", action="store_true", help="also score the standard set")
    args = p.parse_args()
    weeks = [float(w) for w in args.weeks.split(",")]
    sets = []
    if args.standard:
        sets.append(("standard", SynthConfig.from_yaml("ml/configs/synth.yaml")))
    hard = SynthConfig.from_yaml("ml/configs/synth_hard.yaml")
    sets += [(f"hard:{s}", replace(hard, seed=int(s))) for s in args.seeds.split(",")]
    tables = []
    for name, cfg in sets:
        t0 = time.perf_counter()
        tx, ac, lab, bt = backtest(cfg, args.n_sims)
        tables.append(score(name, tx, ac, lab, bt, weeks, args.threshold))
        print(f"{name} done ({time.perf_counter() - t0:.0f}s)", flush=True)
    pd.set_option("display.width", 250)
    print(pd.concat(tables).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
