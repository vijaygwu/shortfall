"""Plain-language formatting helpers for the web pages (pure functions)."""
from __future__ import annotations

import datetime as dt
import math

PERSONAS = {
    "gig": "Gig worker",
    "hourly": "Hourly worker",
    "freelance": "Freelancer",
    "two_jobs": "Two jobs",
    "salaried": "Salaried",
}

# Odds a person can picture, from rare to near certain.
_ODDS = [(1, 50), (1, 20), (1, 10), (1, 5), (1, 4), (1, 3), (1, 2), (2, 3), (3, 4), (4, 5), (9, 10)]


def money(x: float | None) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    sign = "−" if x < 0 else ""
    return f"{sign}${abs(x):,.2f}"


def money_short(x: float) -> str:
    sign = "−" if x < 0 else ""
    return f"{sign}${abs(x):,.0f}"


def day(d: dt.date | None) -> str:
    if d is None:
        return "—"
    return f"{d:%a} {d:%b} {d.day}"


def persona(p: str) -> str:
    return PERSONAS.get(p, p.replace("_", " ").capitalize())


def _logit(p: float) -> float:
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def nearest_odds(p: float) -> tuple[int, int]:
    """The everyday 'a in b' odds closest to p (on the log-odds scale)."""
    return min(_ODDS, key=lambda o: abs(_logit(o[0] / o[1]) - _logit(p)))


def shortfall_sentence(p: float, days: int) -> str:
    """e.g. 'About a 1 in 3 chance of dropping below $0 in the next 2 weeks (31%).'"""
    window = {7: "next 7 days", 14: "next 2 weeks"}.get(days, f"next {days} days")
    if p < 0.015:
        return f"Very little chance of dropping below $0 in the {window} (under 2%)."
    if p > 0.95:
        return f"Very likely to drop below $0 in the {window} ({p:.0%})."
    a, b = nearest_odds(p)
    article = "an" if a == 8 else "a"
    return f"About {article} {a} in {b} chance of dropping below $0 in the {window} ({p:.0%})."
