"""Turn a forecast into a shortfall alert."""
from __future__ import annotations

import pandas as pd

from ..forecast import ForecastResult

# The one alert threshold: run.py, the demo and the reports all use it. 0.10 was chosen
# on synthetic data (docs/plans/ml-forecast-followup.md): 93% of shortfalls caught at 0.38
# false alarms per user per month, worst income type 0.51.
DEFAULT_THRESHOLD = 0.10


def alerts(result: ForecastResult, threshold: float = DEFAULT_THRESHOLD, window: int = 7) -> pd.DataFrame:
    """One row per account: whether to alert, and the numbers a message needs.

    Columns:
        alert          chance of going below $0 within ``window`` days >= threshold
        prob_short     that chance
        alert_14       chance of going below $0 within the full horizon >= threshold
        prob_short_14  that chance
        low_point_p50  lowest likely (P50) balance over the horizon
        low_point_p10  lowest balance in a bad case (P10) over the horizon
        low_date       date of the P10 low point
        first_short    first date the bad-case (P10) balance is below $0, if any
    """
    prob = result.prob_short_7 if window == 7 else result.prob_short_14
    p10 = result.p10
    below = p10.lt(0)
    first = below.idxmax(axis=1).where(below.any(axis=1))
    return pd.DataFrame({
        "alert": prob >= threshold,
        "prob_short": prob.round(3),
        "alert_14": result.prob_short_14 >= threshold,
        "prob_short_14": result.prob_short_14.round(3),
        "low_point_p50": result.p50.min(axis=1).round(2),
        "low_point_p10": p10.min(axis=1).round(2),
        "low_date": p10.idxmin(axis=1),
        "first_short": first,
    })
