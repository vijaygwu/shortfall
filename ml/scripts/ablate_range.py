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
from shortfall_ml.risk import DEFAULT_THRESHOLD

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


REF_SEED = 4242       # tuning seed for the reference population, never a scored seed
REF_ACCOUNTS = 300


def load(config: str):
    cfg = SynthConfig.from_yaml(config)
    t = generate(cfg)
    tx, ac = add_merchant(t["transactions"]), t["accounts"]
    bal = daily_balances(tx, ac, start=tx["date"].min(), end=tx["date"].max())
    net = daily_net_flow(tx, bal.index[0], bal.index[-1])[bal.columns]
    # Reference population: standard personas, same dates, a seed no report scores.
    r = generate(SynthConfig(seed=REF_SEED, n_accounts=REF_ACCOUNTS, days=cfg.days, start_date=cfg.start_date))
    rtx = add_merchant(r["transactions"])
    rbal = daily_balances(rtx, r["accounts"], start=rtx["date"].min(), end=rtx["date"].max())
    return tx, ac, bal, net, t["labels_scenarios"], (rtx, rbal)


def _by_persona(bt, ac, thr):
    """False alarms per user per month and recall for each income type."""
    m = bt.merge(ac[["account_id", "persona"]], on="account_id")
    return {p: alert_metrics(g, thr) for p, g in m.groupby("persona")}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--n-sims", type=int, default=300)
    p.add_argument("--only", default=",".join(VARIANTS))
    p.add_argument("--pools", default="scored,reference",
                   help="where pooled statistics and calibration come from: the scored accounts, "
                        "a separate reference population, or both")
    p.add_argument("--in-use", type=float, default=DEFAULT_THRESHOLD, help="the threshold run.py and the demo use")
    args = p.parse_args()
    std, hard = load("ml/configs/synth.yaml"), load("ml/configs/synth_hard.yaml")
    rows, groups = [], {}
    for name in args.only.split(","):
        for pool in args.pools.split(","):
            opts = dict(VARIANTS[name])
            cal = opts.pop("_calibrate", False)
            uses_pool = cal or opts.get("pooled_shocks", True) or opts.get("income_disruption", True)
            if pool == "reference" and not uses_pool:
                continue  # nothing is pooled: same as scored
            label = f"{name}/{pool}"
            t0 = time.perf_counter()
            out = {"variant": label}
            for key, data in (("std", std), ("hard", hard)):
                tx, ac, bal, net, lab, ref = data
                bt = run_backtest(tx, bal, net, methods=("simulation",), n_sims=args.n_sims, sim_options=opts,
                                  calibrate_range=cal, reference=ref if pool == "reference" else None)
                if key == "std":
                    chosen = choose_threshold(threshold_curve(bt, "simulation"))
                    used = alert_metrics(bt, args.in_use)
                    worst = max(_by_persona(bt, ac, chosen["threshold"]).items(),
                                key=lambda kv: kv[1]["false_alarms_per_user_month"])
                    out.update({"std_cov": bt["coverage"].mean(), "std_mae": bt["mae"].mean(),
                                "std_thr": chosen["threshold"], "std_rec@thr": chosen["recall"],
                                "std_fa@thr": chosen["false_alarms_per_user_month"],
                                "std_worst_fa@thr": f"{worst[0]} {worst[1]['false_alarms_per_user_month']:.2f}",
                                f"std_rec@{args.in_use}": used["recall"],
                                f"std_fa@{args.in_use}": used["false_alarms_per_user_month"]})
                else:
                    table, thr = scenario_report(bt, lab, ac)
                    t_use, _ = scenario_report(bt, lab, ac, threshold=args.in_use)
                    groups[label] = (table, t_use)
                    out.update({"hard_cov": bt["coverage"].mean(), "hard_mae": bt["mae"].mean(), "hard_thr": thr})
            out["seconds"] = time.perf_counter() - t0
            rows.append(out)
            print(f"{label} done ({out['seconds']:.0f}s)", flush=True)
    pd.set_option("display.width", 250)
    print(pd.DataFrame(rows).set_index("variant").round(3).to_string())
    for title, col, i in (("coverage", "p10_p90_coverage", 0),
                          ("recall_7d, threshold chosen on control", "recall_7d", 0),
                          ("false alarms, threshold chosen on control", "false_alarms_per_user_month", 0),
                          (f"recall_7d at the in-use threshold {args.in_use}", "recall_7d", 1),
                          (f"false alarms at the in-use threshold {args.in_use}", "false_alarms_per_user_month", 1)):
        t = pd.DataFrame({n: g[i].set_index("group")[col] if "group" in g[i].columns else g[i][col]
                          for n, g in groups.items()}).round(2)
        print(f"\nHARD {title}\n", t.to_string())


if __name__ == "__main__":
    main()
