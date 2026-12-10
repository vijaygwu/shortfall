"""Harder situations applied to synthetic accounts partway through their history.

Each scenario changes an account's events and returns one label row (scenario, start
and end day, detail) so the evaluation can score forecasts on exactly the dates the
event affects. Scenarios draw from their own random stream, so turning them off gives
exactly the data the generator produced before they existed.

Order matters, and ``synth._one_account`` applies them in three phases:

    before spending  income_drop, job_loss, pay_delay, rent_increase, new_bill, bnpl
                     (everyday spending then reacts to the changed balance)
    after spending   shock_cluster
    last             cold_start (drops the early history and rebases the opening balance)
"""
from __future__ import annotations

import numpy as np

SCENARIOS = ("income_drop", "job_loss", "pay_delay", "rent_increase", "new_bill", "bnpl",
             "shock_cluster", "cold_start")
BEFORE_SPENDING = ("income_drop", "job_loss", "pay_delay", "rent_increase", "new_bill", "bnpl")
AFTER_SPENDING = ("shock_cluster",)
LAST = ("cold_start",)


def choose(rng: np.random.Generator, probs: dict[str, float]) -> list[str]:
    """Scenarios for one account: each one independently with its configured probability."""
    return [s for s in SCENARIOS if s in probs and rng.random() < probs[s]]


def onset_day(rng: np.random.Generator, n_days: int) -> int:
    """A start day late enough to have history before it and room to see its effect."""
    lo = min(60, n_days // 3)
    return int(rng.integers(lo, max(lo + 1, n_days - 21)))


def _label(scenario: str, start: int, end: int, detail: str) -> dict:
    return {"scenario": scenario, "start_day": int(start), "end_day": int(end), "detail": detail}


def _income_streams(a) -> dict[str, float]:
    """Recurring income stream id -> total amount, from the account's events so far."""
    totals: dict[str, float] = {}
    for _, amt, _, rid in a.events:
        if rid and amt > 0:
            totals[rid] = totals.get(rid, 0.0) + amt
    return totals


# --------------------------------------------------------------------------- before spending

def income_drop(a, rng, n_days) -> dict:
    start = onset_day(rng, n_days)
    length = int(rng.integers(21, 57))
    factor = float(rng.uniform(0.3, 0.7))
    end = min(start + length, n_days) - 1
    a.events = [(d, round(amt * factor, 2) if amt > 0 and start <= d <= end else amt, desc, rid)
                for d, amt, desc, rid in a.events]
    return _label("income_drop", start, end, f"income x{factor:.2f} for {end - start + 1} days")


def job_loss(a, rng, n_days) -> dict:
    """The main income stops. Usually a new job starts after a gap, on a different schedule."""
    start = onset_day(rng, n_days)
    streams = _income_streams(a)
    if streams:
        main = max(streams, key=streams.get)
        pays = [amt for d, amt, _, rid in a.events if rid == main]
        per_check = float(np.mean(pays))
        platform = main.split("income-", 1)[-1].upper()
        lost = lambda desc, rid: rid == main or (platform and desc.startswith(f"{platform} INSTANT PAY"))
    else:  # freelance: no recurring stream, so clients dry up instead
        main, per_check = "", float(np.mean([amt for _, amt, _, _ in a.events if amt > 0] or [500.0]))
        lost = lambda desc, rid: True
    replaced = rng.random() < 0.6
    gap = int(rng.integers(14, 36))
    stop_until = start + gap if replaced else n_days
    a.events = [e for e in a.events
                if not (e[1] > 0 and start <= e[0] < stop_until and lost(e[2], e[3]))]
    if replaced and stop_until < n_days:
        employer = str(rng.choice(["HARBOR LOGISTICS", "PINE STREET MARKET", "VALLEY CARE", "UNION DELIVERY"]))
        rid = a.stream("income-newjob", "income", "biweekly", employer)
        net = per_check * float(rng.uniform(0.8, 1.1)) * (2.0 if _cadence(a, main) == "weekly" else 1.0)
        company = a.digits(7)
        weekday = int(rng.choice([1, 3]))  # Tuesday or Thursday: different from the old Friday or Monday
        first = next((d for d in range(stop_until, n_days) if a.days[d].weekday() == weekday), None)
        if first is not None:
            for d in range(first, n_days, 14):
                a.add(d, net * rng.normal(1, 0.03), f"{employer} PAYROLL PPD ID: {company}", rid)
        detail = f"main income stopped; new biweekly job after {gap} days"
        return _label("job_loss", start, stop_until - 1, detail)
    return _label("job_loss", start, n_days - 1, "main income stopped; not replaced")


def _cadence(a, rid: str) -> str:
    return next((s["cadence"] for s in a.streams if s["recurring_id"] == rid), "")


def pay_delay(a, rng, n_days) -> dict:
    start = onset_day(rng, n_days)
    streams = set(_income_streams(a))
    idx = [i for i, (d, amt, _, rid) in enumerate(a.events) if rid in streams and d >= start]
    k = min(len(idx), int(rng.integers(2, 5)))
    chosen = sorted(rng.choice(idx, size=k, replace=False)) if k else []
    last = start
    for i in chosen:
        d, amt, desc, rid = a.events[i]
        nd = min(d + int(rng.integers(1, 5)), n_days - 1)
        a.events[i] = (nd, amt, desc, rid)
        last = max(last, nd)
    return _label("pay_delay", start, last, f"{k} paychecks late by 1-4 days")


def rent_increase(a, rng, n_days) -> dict:
    start = onset_day(rng, n_days)
    factor = float(rng.uniform(1.08, 1.15))
    a.events = [(d, round(amt * factor, -0) if rid.endswith("-rent") and d >= start else amt, desc, rid)
                for d, amt, desc, rid in a.events]
    return _label("rent_increase", start, n_days - 1, f"rent x{factor:.2f}")


def new_bill(a, rng, n_days) -> dict:
    start = onset_day(rng, n_days)
    kind = str(rng.choice(["car", "medical"]))
    if kind == "car":
        name, desc, amount = "TALLGRASS AUTO", "TALLGRASS AUTO FIN PMT", round(float(rng.uniform(250, 450)), 2)
    else:
        name, desc, amount = "KESTREL HEALTH", "KESTREL HEALTH PAYMENT PLAN", round(float(rng.uniform(80, 200)), 2)
    rid = a.stream(f"new-bill-{kind}", "bill", "monthly", name)
    dom = a.days[start].day
    for d in a.monthly_indices(dom):
        if d >= start:
            a.add(d, -amount, desc, rid)
    return _label("new_bill", start, n_days - 1, f"new monthly {kind} bill ${amount:.0f}")


def bnpl(a, rng, n_days) -> dict:
    start = onset_day(rng, n_days)
    amount = round(float(rng.uniform(50, 200)), 2)
    provider = str(rng.choice(["PEBBLEPAY", "TALLYLATER", "FOURFOLD"]))  # invented pay-later providers
    rid = a.stream(f"bnpl-{provider.lower()}", "bill", "biweekly", provider)
    days = [start + 14 * i for i in range(4)]
    for d in days:
        a.add(d, -amount, f"{provider} PAYMENT {a.alnum(6)}", rid)
    return _label("bnpl", start, min(days[-1], n_days - 1), f"4 x ${amount:.0f} every 14 days")


# --------------------------------------------------------------------------- after spending, last

def shock_cluster(a, rng, n_days, shock_min: float, shock_max: float) -> dict:
    start = onset_day(rng, n_days)
    k = int(rng.integers(2, 5))
    offs = sorted(rng.choice(10, size=k, replace=False))
    for o in offs:
        desc = str(rng.choice(["ER VISIT COPAY", "TOWING SERVICE", f"GEARHOUSE AUTO PARTS #{a.digits(4)}",
                               "VET EMERGENCY", "DENTAL CARE CENTER"]))
        a.add(start + int(o), -float(rng.uniform(shock_min, shock_max)), desc)
    end = min(start + int(offs[-1]), n_days - 1)
    return _label("shock_cluster", start, end, f"{k} unexpected expenses in {end - start + 1} days")


def cold_start(a, rng, n_days, opening: float) -> tuple[dict, float]:
    """Drop everything before the account 'opened'; rebase the opening balance to that day."""
    open_day = n_days - int(rng.integers(25, 56))
    before = sum(amt for d, amt, _, _ in a.events if d < open_day)
    a.events = [e for e in a.events if e[0] >= open_day]
    new_opening = round(opening + before, 2)
    label = _label("cold_start", open_day, n_days - 1, f"account opened with {n_days - open_day} days of history")
    return label, new_opening
