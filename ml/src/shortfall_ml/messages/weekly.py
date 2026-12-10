"""The plain-text weekly forecast sent to a Stage A participant.

Template-based on purpose: every number comes straight from the forecast, so nothing
in the message can be invented. (An LLM can rephrase it in a later stage, working only
from these computed numbers.)
"""
from __future__ import annotations

import pandas as pd

from ..forecast import ForecastResult
from ..recurring import scheduled_flows


def _money(x: float) -> str:
    sign = "-" if x < 0 else ""
    return f"{sign}${abs(x):,.0f}"


def _day(ts: pd.Timestamp) -> str:
    return f"{ts.strftime('%a %b')} {ts.day}"


def weekly_message(account_id: str, result: ForecastResult, alert_row: pd.Series,
                   streams: pd.DataFrame, min_bill: float = 50.0, pay_lookahead_days: int = 35) -> str:
    """Build the message for one account from its forecast, alert row and detected streams."""
    dates = result.dates
    mine = streams[streams["account_id"] == account_id]
    upcoming = scheduled_flows(mine, dates[0], len(dates))
    bills = upcoming[(upcoming["kind"] == "bill") & (upcoming["amount"] <= -min_bill)]
    later = scheduled_flows(mine, dates[0], pay_lookahead_days)  # next pay may fall after the horizon
    pay = later[later["kind"] == "income"]

    lines = [f"Your money forecast for {_day(dates[0])} to {_day(dates[-1])}:", ""]
    low50, low10 = alert_row["low_point_p50"], alert_row["low_point_p10"]
    lines.append(f"- Likely lowest balance: {_money(low50)}; in a bad case: {_money(low10)} "
                 f"around {_day(alert_row['low_date'])}.")
    lines.append(f"- Chance of going below $0 in the next 7 days: {alert_row['prob_short']:.0%}.")
    if "prob_short_14" in alert_row:
        lines.append(f"- Chance of going below $0 in the next 14 days: {alert_row['prob_short_14']:.0%}.")

    if not bills.empty:
        items = ", ".join(f"{r.merchant.title()} {_money(-r.amount)} ({_day(r.date)})"
                          for r in bills.sort_values("date").itertuples())
        lines.append(f"- Bills coming up: {items}.")
    if not pay.empty:
        nxt = pay.sort_values("date").iloc[0]
        lines.append(f"- Next expected pay: about {_money(nxt.amount)} from {nxt.merchant.title()} "
                     f"on {_day(nxt.date)}.")
    else:
        lines.append("- No regular paycheck detected; your income here is irregular.")

    lines.append("")
    # One rule (Stage A, decision 3b): "Heads up" on the 7-day chance only. The 14-day
    # chance is the plain line above; when it is high, "on track" covers 7 days, not 14.
    warn = bool(alert_row["alert"])
    if warn and pd.notna(alert_row["first_short"]):
        after = pay[pay["date"] > alert_row["first_short"]]
        until = f" until {_day(after.sort_values('date').iloc[0].date)}" if not after.empty else ""
        if low50 < 0:  # short even in the likely case: lead with that gap, not the worst case
            size = f"about {_money(-low50)} short (up to {_money(-low10)} in a bad case)"
        else:
            size = f"up to {_money(-low10)} short if the next days go badly"
        lines.append(f"Heads up: you may be {size} around {_day(alert_row['first_short'])}. "
                     f"Moving a bill or holding back spending{until} would help.")
    elif warn:
        lines.append("Heads up: money looks tight this week. Keep an eye on everyday spending.")
    elif alert_row.get("alert_14", False):
        lines.append("You look on track for the next 7 days. The week after is less certain.")
    else:
        lines.append("You look on track for the next two weeks.")
    return "\n".join(lines)
