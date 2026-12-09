"""Shortfall-alert metrics and threshold choice.

Event: an account at or above $0 on the forecast date goes below $0 within 7 days.
Accounts already below $0 are left out: alerting them is not a prediction.

Each forecast date is one weekly message, so false alarms per user per month =
false alarms / (users x weeks) x (30.4 / 7).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

WEEKS_PER_MONTH = 30.4 / 7


def alert_metrics(bt: pd.DataFrame, threshold: float, window: int = 7) -> dict:
    d = bt[bt["eligible"]]
    prob, actual = d[f"prob_short_{window}"], d[f"actual_short_{window}"]
    alert = prob >= threshold
    tp = int((alert & actual).sum())
    fp = int((alert & ~actual).sum())
    fn = int((~alert & actual).sum())
    user_weeks = len(d)
    return {
        "threshold": threshold,
        "recall": tp / (tp + fn) if tp + fn else float("nan"),
        "precision": tp / (tp + fp) if tp + fp else float("nan"),
        "false_alarms_per_user_month": fp / user_weeks * WEEKS_PER_MONTH if user_weeks else float("nan"),
        "alerts_per_user_month": (tp + fp) / user_weeks * WEEKS_PER_MONTH if user_weeks else float("nan"),
        "shortfalls": tp + fn,
        "user_weeks": user_weeks,
    }


def threshold_curve(bt: pd.DataFrame, method: str, window: int = 7,
                    thresholds=np.round(np.arange(0.05, 0.96, 0.05), 2)) -> pd.DataFrame:
    d = bt[bt["method"] == method]
    return pd.DataFrame([alert_metrics(d, t, window) for t in thresholds])


def choose_threshold(curve: pd.DataFrame, max_false_alarms: float = 1.0) -> pd.Series:
    """Highest recall with at most ``max_false_alarms`` false alarms per user per month."""
    ok = curve[curve["false_alarms_per_user_month"] <= max_false_alarms]
    if ok.empty:
        return curve.loc[curve["false_alarms_per_user_month"].idxmin()]
    best = ok["recall"].max()
    return ok[ok["recall"] == best].sort_values("threshold", ascending=False).iloc[0]


def by_group(bt: pd.DataFrame, groups: pd.Series, method: str, threshold: float, window: int = 7) -> pd.DataFrame:
    """Alert metrics and accuracy per group (e.g. persona), for one method and threshold."""
    d = bt[bt["method"] == method].assign(group=lambda x: x["account_id"].map(groups))
    rows = []
    for g, part in d.groupby("group"):
        m = alert_metrics(part, threshold, window)
        rows.append({"group": g, "accounts": part["account_id"].nunique(),
                     "mae_$": round(part["mae"].mean(), 0), "p10_p90_coverage": round(part["coverage"].mean(), 3),
                     "recall": m["recall"], "precision": m["precision"],
                     "false_alarms_per_user_month": m["false_alarms_per_user_month"],
                     "shortfalls": m["shortfalls"]})
    return pd.DataFrame(rows).set_index("group")


def meets_bar(chosen: pd.Series, min_recall: float = 0.60, max_false_alarms: float = 1.0) -> bool:
    """The memo's Stage A bar: catch >= 60% of shortfalls, <= 1 false alarm per user per month."""
    return bool(chosen["recall"] >= min_recall and chosen["false_alarms_per_user_month"] <= max_false_alarms)
