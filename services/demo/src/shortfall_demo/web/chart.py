"""Server-rendered forecast chart: a pure function from data to an inline SVG string.

No JavaScript, no external assets. Colors come from CSS classes in static/app.css,
so the markup carries no inline styles (keeps the Content-Security-Policy strict).
"""
from __future__ import annotations

import datetime as dt
from html import escape
from typing import Any, Sequence

from .text import day, money, money_short

W, H = 360, 210
PAD_L, PAD_R, PAD_T, PAD_B = 46, 12, 14, 26


def chart_summary(history: Sequence[tuple[dt.date, float]], forecast: Sequence[dict[str, Any]],
                  today: dt.date | None) -> str:
    """One or two plain sentences describing what the chart shows (also used as <desc>)."""
    parts = []
    if history:
        lo = min(b for _, b in history)
        parts.append(f"Over the last {len(history)} days the balance ranged from {money(lo)} "
                     f"to {money(max(b for _, b in history))} and is {money(history[-1][1])} today.")
    if forecast:
        low = min(forecast, key=lambda r: r["p50"])
        end = forecast[-1]
        if low["date"] == end["date"]:
            path = f"keeps falling to near {money(end['p50'])} by {day(end['date'])}"
        else:
            path = (f"bottoms out near {money(low['p50'])} around {day(low['date'])} and ends near "
                    f"{money(end['p50'])} on {day(end['date'])}")
        parts.append(f"Over the next {len(forecast)} days the likely balance {path} "
                     f"(likely range then {money(end['p10'])} to {money(end['p90'])}).")
        lows = [r for r in forecast if r["p10"] < 0]
        if lows:
            parts.append(f"In a bad case the balance dips below $0, first around {day(lows[0]['date'])}.")
    if not parts:
        return "No balance data yet."
    return " ".join(parts)


def forecast_svg(history: Sequence[tuple[dt.date, float]], forecast: Sequence[dict[str, Any]],
                 today: dt.date | None, title: str = "Balance: last 30 days and 14-day forecast") -> str:
    """Inline SVG of actual balance (history) plus P50 line and P10-P90 band (forecast).

    history: [(date, end-of-day balance)], ascending, ending at today.
    forecast: [{"date", "p10", "p50", "p90"}], ascending, starting after today.
    Returns markup safe to embed as-is: every piece of text is escaped here.
    """
    history = list(history)
    forecast = list(forecast)
    summary = chart_summary(history, forecast, today)
    head = (f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="chart-title chart-desc" '
            f'xmlns="http://www.w3.org/2000/svg">'
            f'<title id="chart-title">{escape(title)}</title><desc id="chart-desc">{escape(summary)}</desc>')
    dates = [d for d, _ in history] + [r["date"] for r in forecast]
    if not dates:
        return head + (f'<text class="chart-empty" x="{W / 2}" y="{H / 2}" text-anchor="middle">'
                       f'No balance data yet</text></svg>')

    x0, x1 = min(dates), max(dates)
    span = max((x1 - x0).days, 1)
    values = [b for _, b in history] + [v for r in forecast for v in (r["p10"], r["p90"])] + [0.0]
    lo, hi = min(values), max(values)
    pad = (hi - lo) * 0.08 or 50.0
    lo, hi = lo - pad, hi + pad

    def x(d: dt.date) -> float:
        return round(PAD_L + (d - x0).days / span * (W - PAD_L - PAD_R), 1)

    def y(v: float) -> float:
        return round(PAD_T + (hi - v) / (hi - lo) * (H - PAD_T - PAD_B), 1)

    def pts(seq) -> str:
        return " ".join(f"{x(d)},{y(v)}" for d, v in seq)

    out = [head]
    # Horizontal gridlines with labels at low, zero and high.
    ticks = [0.0]
    for v in (round(lo + pad), round(hi - pad)):
        if all(abs(y(v) - y(t)) >= 12 for t in ticks):
            ticks.append(float(v))
    for v in ticks:
        cls = "chart-zero" if v == 0 else "chart-grid"
        out.append(f'<line class="{cls}" x1="{PAD_L}" x2="{W - PAD_R}" y1="{y(v)}" y2="{y(v)}"/>')
        out.append(f'<text class="chart-label" x="{PAD_L - 4}" y="{y(v) + 3}" text-anchor="end">'
                   f'{escape(money_short(v))}</text>')

    # Forecast band and median line, joined to today's actual balance.
    if forecast:
        anchor = [(history[-1][0], history[-1][1])] if history else []
        upper = anchor + [(r["date"], r["p90"]) for r in forecast]
        lower = anchor + [(r["date"], r["p10"]) for r in forecast]
        out.append(f'<polygon class="chart-band" points="{pts(upper + lower[::-1])}"/>')
        out.append(f'<polyline class="chart-p50" points="{pts(anchor + [(r["date"], r["p50"]) for r in forecast])}"/>')
    if history:
        out.append(f'<polyline class="chart-actual" points="{pts(history)}"/>')

    # Today marker.
    if today is not None and x0 <= today <= x1:
        tx = x(today)
        out.append(f'<line class="chart-today" x1="{tx}" x2="{tx}" y1="{PAD_T}" y2="{H - PAD_B}"/>')
        out.append(f'<text class="chart-label chart-today-label" x="{tx}" y="{PAD_T - 3}" '
                   f'text-anchor="middle">Today</text>')

    # Date labels at the ends.
    out.append(f'<text class="chart-label" x="{PAD_L}" y="{H - 8}" text-anchor="start">'
               f'{escape(f"{x0:%b} {x0.day}")}</text>')
    out.append(f'<text class="chart-label" x="{W - PAD_R}" y="{H - 8}" text-anchor="end">'
               f'{escape(f"{x1:%b} {x1.day}")}</text>')
    out.append("</svg>")
    return "".join(out)
