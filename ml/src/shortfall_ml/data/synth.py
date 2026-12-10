"""Synthetic bank transactions for people with irregular income, with true labels.

Writes four files to the output folder:

    transactions.csv        the schema every real export is converted to
                            (txn_id, account_id, date, amount, description)
    accounts.csv            account_id, persona, opening_balance
    labels_transactions.csv txn_id -> recurring_id ("" when not recurring)
    labels_recurring.csv    one row per true recurring stream: recurring_id, account_id,
                            kind (income/bill), cadence (weekly/biweekly/monthly),
                            name, typical_amount
    labels_scenarios.csv    one row per harder scenario applied to an account:
                            account_id, scenario, start_date, end_date, detail
                            (empty unless the config turns scenarios on)
    manifest.json           generator version, dataset id, commit, config and its hash,
                            seed and row counts: enough to regenerate the data exactly

Every dataset has an id, ``gen<version>-<config hash>-s<seed>`` (``dataset_id``).
``GENERATOR_VERSION`` follows cross-ml-platform.md (ML-S13): major when default data
changes, minor for new personas, scenarios or descriptions with amounts and dates
unchanged, patch when no data changes. ml/tests/test_dataset_id.py fails if generated
data changes without a version bump.

Modelling code reads only transactions.csv and accounts.csv. The label files are used
only to score the detectors, exactly as they would be unavailable for real people.

Run:  python -m shortfall_ml.data.synth --config ml/configs/synth.yaml --out data/synthetic
"""
from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import string
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import scenarios as sc

# 1.0.0: before the harder scenarios. 1.1.0: scenarios and held-out personas.
# 1.2.0: invented names replace two lenders and five brands; amounts and dates unchanged.
# 1.3.0: every remaining real company or brand name becomes an invented one (CO-A6,
# finding 1); amounts, dates and random draws unchanged.
GENERATOR_VERSION = "1.3.0"

PERSONAS = ["gig", "hourly", "freelance", "two_jobs", "salaried"]
# Held-out personas: never in the default mix; used to test forecasts on income
# patterns the defaults never produce.
HELD_OUT_PERSONAS = ["tipped", "seasonal"]
ALL_PERSONAS = PERSONAS + HELD_OUT_PERSONAS


@dataclass
class SynthConfig:
    seed: int = 42
    n_accounts: int = 500
    start_date: str = "2026-06-01"
    days: int = 180
    persona_mix: dict = field(default_factory=lambda: {
        "gig": 0.30, "hourly": 0.30, "freelance": 0.15, "two_jobs": 0.10, "salaried": 0.15})
    spend_ratio_low: float = 0.80
    spend_ratio_high: float = 1.08
    shock_daily_prob: float = 0.004
    shock_min: float = 200.0
    shock_max: float = 1200.0
    overdraft_fee: float = 35.0
    # Harder scenarios: name -> probability that an account gets it. Empty = none, which
    # reproduces the original data exactly. See data/scenarios.py.
    scenarios: dict = field(default_factory=dict)

    @classmethod
    def from_yaml(cls, path: str | Path) -> "SynthConfig":
        raw = yaml.safe_load(Path(path).read_text())
        cfg = cls(**raw)
        total = sum(cfg.persona_mix.values())
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"persona_mix must sum to 1, got {total}")
        unknown = set(cfg.persona_mix) - set(ALL_PERSONAS)
        if unknown:
            raise ValueError(f"unknown personas: {sorted(unknown)}")
        bad = set(cfg.scenarios) - set(sc.SCENARIOS)
        if bad:
            raise ValueError(f"unknown scenarios: {sorted(bad)}")
        if any(not 0 <= p <= 1 for p in cfg.scenarios.values()):
            raise ValueError("scenario probabilities must be between 0 and 1")
        return cfg


# --------------------------------------------------------------------------- helpers

class _Account:
    """Collects one account's events while it is generated."""

    def __init__(self, account_id: str, rng: np.random.Generator, days: pd.DatetimeIndex):
        self.id = account_id
        self.rng = rng
        self.days = days
        self.events: list[tuple[int, float, str, str]] = []  # (day_index, amount, description, recurring_id)
        self.streams: list[dict] = []

    def add(self, day: int, amount: float, description: str, recurring_id: str = "") -> None:
        if 0 <= day < len(self.days):
            self.events.append((day, round(float(amount), 2), description, recurring_id))

    def stream(self, key: str, kind: str, cadence: str, name: str) -> str:
        rid = f"{self.id}-{key}"
        self.streams.append({"recurring_id": rid, "account_id": self.id, "kind": kind,
                             "cadence": cadence, "name": name})
        return rid

    def alnum(self, n: int) -> str:
        """A bank-style reference code: letters and digits, always at least one digit."""
        chars = list(self.rng.choice(list(string.ascii_uppercase + string.digits), size=n))
        chars[int(self.rng.integers(0, n))] = str(self.rng.integers(0, 10))
        return "".join(chars)

    def digits(self, n: int) -> str:
        return "".join(str(d) for d in self.rng.integers(0, 10, size=n))

    def weekday_indices(self, weekday: int, every: int = 1, offset_weeks: int = 0) -> list[int]:
        idx = [i for i, d in enumerate(self.days) if d.weekday() == weekday]
        return idx[offset_weeks::every]

    def monthly_indices(self, day_of_month: int, jitter_probs: tuple[float, ...] = (1.0,)) -> list[int]:
        """Index of the due day in each month, possibly posted 0..k days late."""
        out = []
        start = self.days[0]
        months = pd.period_range(start, self.days[-1], freq="M")
        for m in months:
            last = calendar.monthrange(m.year, m.month)[1]
            late = int(self.rng.choice(len(jitter_probs), p=jitter_probs))
            dom = min(day_of_month + late, last)
            out.append((pd.Timestamp(m.year, m.month, dom) - start).days)
        return out


# --------------------------------------------------------------------------- income

# Every company and brand name below is invented (CO-A6, finding 1).
_GIG = {"RIDEHOP": "RIDEHOP *DRIVER PAYOUT", "PLATEDROP": "PLATEDROP COURIER PAYOUT",
        "WHEELMATE": "WHEELMATE DRIVER PAYOUT", "BASKETRUN": "BASKETRUN SHOPPER PAY"}
_TRANSFER = "PEERWIRE"  # the person-to-person transfer network
_EMPLOYERS = ["ACME STAFFING", "SUNRISE HEALTH", "METRO LOGISTICS", "FRESHMART STORES", "CITY HOSPITALITY"]
_SALARY_EMPLOYERS = ["NORTHWIND CORP", "CONTOSO LLC", "GLOBEX INC", "INITECH"]
_CLIENTS = ["J MARTINEZ", "BRIGHTLINE STUDIO", "K OKAFOR", "OAKTREE EVENTS", "R CHEN", "BLUE DOOR CAFE"]


def _gig_income(a: _Account, weekly_mean: float) -> float:
    rng = a.rng
    platform = str(rng.choice(list(_GIG)))
    rid = a.stream(f"income-{platform.lower()}", "income", "weekly", platform)
    for day in a.weekday_indices(0):  # Monday payouts for the prior week
        factor = rng.uniform(0.2, 0.5) if rng.random() < 0.12 else rng.lognormal(0, 0.25)
        a.add(day, weekly_mean * 0.8 * factor, f"{_GIG[platform]} {a.alnum(6)}", rid)
    # Instant cash-outs: irregular small amounts, about 20% of earnings.
    p = 0.25
    per = weekly_mean * 0.2 / (7 * p)
    for day in range(len(a.days)):
        if rng.random() < p:
            a.add(day, per * rng.lognormal(0, 0.4) / np.exp(0.08), f"{platform} INSTANT PAY")
    return weekly_mean * 52 / 12 * 0.95


def _payroll(a: _Account, net_per_check, employer: str) -> None:
    company_id = a.digits(7)
    rid = a.stream(f"income-{employer.split()[0].lower()}", "income", "biweekly", employer)
    for day in a.weekday_indices(4, every=2, offset_weeks=int(a.rng.integers(0, 2))):  # every other Friday
        a.add(day, net_per_check(), f"{employer} PAYROLL PPD ID: {company_id}", rid)


def _hourly_income(a: _Account, mean_hours: float, sd_hours: float) -> float:
    rng = a.rng
    rate = rng.uniform(15, 26)
    employer = str(rng.choice(_EMPLOYERS))
    _payroll(a, lambda: rate * float(np.clip(rng.normal(mean_hours, sd_hours), 15, 95)) * 0.82, employer)
    return rate * mean_hours * 0.82 * 26 / 12


def _salaried_income(a: _Account) -> float:
    rng = a.rng
    net = rng.uniform(1300, 2600)
    employer = str(rng.choice(_SALARY_EMPLOYERS))
    _payroll(a, lambda: net * rng.normal(1, 0.004), employer)
    return net * 26 / 12


def _freelance_income(a: _Account) -> float:
    rng = a.rng
    monthly = rng.uniform(1800, 4500)
    rate = rng.uniform(1.5, 3.5) / 30.4  # payments per day
    mean_payment = monthly / (rate * 30.4)
    clients = list(rng.choice(_CLIENTS, size=int(rng.integers(2, 5)), replace=False))
    for day in range(len(a.days)):
        if rng.random() < rate:
            amount = mean_payment * rng.lognormal(0, 0.5) / np.exp(0.125)
            if rng.random() < 0.5:
                a.add(day, amount, f"{_TRANSFER} FROM {rng.choice(clients)}")
            else:
                a.add(day, amount, f"QUILLPAY TRANSFER ST-{a.alnum(8)}")
    return monthly


def _tipped_income(a: _Account) -> float:
    """Restaurant server: small payroll every two weeks plus cash tips, heavier on weekends."""
    rng = a.rng
    rate = rng.uniform(3.0, 8.0)  # tipped base wage
    hours = rng.uniform(26, 36)
    employer = str(rng.choice(["HARVEST GRILL", "LUNA BISTRO", "THE CORNER DINER"]))
    _payroll(a, lambda: rate * float(np.clip(rng.normal(hours * 2, 6), 10, 90)) * 0.85, employer)
    tips_per_shift = rng.uniform(60, 140)
    shift_prob = {0: 0.35, 1: 0.35, 2: 0.4, 3: 0.6, 4: 0.9, 5: 0.9, 6: 0.6}  # Mon..Sun
    pending = 0.0
    for day, ts in enumerate(a.days):
        if rng.random() < shift_prob[ts.weekday()]:
            pending += tips_per_shift * rng.lognormal(0, 0.35) * (1.4 if ts.weekday() >= 4 else 1.0)
        if pending > 0 and rng.random() < 0.3:  # cash goes to the bank every few days
            a.add(day, pending, str(rng.choice(["ATM CASH DEPOSIT", "MOBILE DEPOSIT"])))
            pending = 0.0
    shifts_per_month = sum(shift_prob.values()) * 30.4 / 7
    return rate * hours * 2 * 0.85 * 26 / 12 + tips_per_shift * 1.15 * shifts_per_month


_SEASON = {6: 1.0, 7: 1.0, 8: 1.0, 9: 0.75, 10: 0.55, 11: 0.4, 12: 0.45, 1: 0.4, 2: 0.4, 3: 0.6, 4: 0.75, 5: 0.9}


def _seasonal_income(a: _Account) -> float:
    """Tourism or landscaping: hourly pay whose hours follow the calendar."""
    rng = a.rng
    rate = rng.uniform(16, 24)
    peak_hours = rng.uniform(70, 85)
    employer = str(rng.choice(["LAKESIDE RESORT", "GREENSCAPE LANDSCAPING", "BOARDWALK AMUSEMENTS"]))
    company_id = a.digits(7)
    rid = a.stream(f"income-{employer.split()[0].lower()}", "income", "biweekly", employer)
    factors = []
    for day in a.weekday_indices(4, every=2, offset_weeks=int(rng.integers(0, 2))):
        f = _SEASON[a.days[day].month]
        factors.append(f)
        h = float(np.clip(rng.normal(peak_hours * f, 6), 8, 95))
        a.add(day, rate * h * 0.82, f"{employer} PAYROLL PPD ID: {company_id}", rid)
    # People budget on what they usually earn, not on this month's hours.
    return rate * peak_hours * float(np.mean(factors or [1.0])) * 0.82 * 26 / 12


# --------------------------------------------------------------------------- bills

def _monthly_bill(a: _Account, key: str, name: str, desc: str, amount_fn, day: int,
                  jitter=(0.6, 0.25, 0.15)) -> float:
    rid = a.stream(key, "bill", "monthly", name)
    amounts = []
    for d in a.monthly_indices(day, jitter):
        amt = amount_fn()
        amounts.append(amt)
        a.add(d, -amt, desc, rid)
    return float(np.mean(amounts)) if amounts else 0.0


def _bills(a: _Account, monthly_income: float) -> float:
    """Add the account's bills; return expected monthly bill total."""
    rng = a.rng
    total = 0.0
    rent = round(monthly_income * rng.uniform(0.28, 0.42), -1)
    prop = str(rng.choice(["MAPLE COURT", "RIVERSIDE", "PARKVIEW", "OAK HILL"]))
    rent_desc = str(rng.choice([f"ACH DEBIT {prop} PROPERTY MGMT", f"RENT PAYMENT {prop} APTS",
                                f"{_TRANSFER} TO LANDLORD"]))
    total += _monthly_bill(a, "rent", "RENT", rent_desc, lambda: rent, int(rng.integers(1, 4)))

    phone = round(rng.uniform(40, 95), 2)
    carrier = str(rng.choice(["LARKSPUR WIRELESS PAYMENT", "TIDEWAVE AUTOPAY", "CEDARLINK MOBILITY BILL",
                             "PEBBLETON WIRELESS"]))
    total += _monthly_bill(a, "phone", carrier.split()[0], carrier, lambda: phone, int(rng.integers(1, 28)), (1.0,))

    if rng.random() < 0.7:
        base = rng.uniform(60, 160)
        util = str(rng.choice(["CITY POWER & LIGHT", "VALLEYGRID WEB ONLINE", "STONEBRIDGE ENERGY PAYMENT"]))
        total += _monthly_bill(a, "utilities", util.split()[0], util,
                               lambda: round(base * max(0.6, rng.normal(1, 0.12)), 2), int(rng.integers(5, 25)))
    if rng.random() < 0.55:
        ins = round(rng.uniform(90, 190), 2)
        name = str(rng.choice(["HARBORSHIELD", "TRUEWIND"]))
        total += _monthly_bill(a, "car-insurance", name, f"{name} AUTO INS PMT", lambda: ins, int(rng.integers(1, 28)))
    if rng.random() < 0.35:
        loan = round(rng.uniform(220, 420), 2)
        name = str(rng.choice(["BRIGHTLANE AUTO", "SUMMITVALE AUTO"]))
        total += _monthly_bill(a, "car-loan", name, f"{name} LOAN PMT", lambda: loan, int(rng.integers(1, 28)))
    for key, name, desc, price, prob in [
        ("streaming-video", "REELHAVEN", "REELHAVEN.COM 866-579", 15.49, 0.6),
        ("streaming-music", "TUNEMEADOW", "TUNEMEADOW USA", 11.99, 0.5),
        ("cloud-storage", "NIMBUSVAULT", "NIMBUSVAULT STORAGE BILL", 2.99, 0.3),
    ]:
        if rng.random() < prob:
            total += _monthly_bill(a, key, name, desc, lambda p=price: p, int(rng.integers(1, 28)), (1.0,))
    if rng.random() < 0.25:
        gym = round(rng.uniform(15, 45), 2)
        total += _monthly_bill(a, "gym", "IRONPINE FITNESS", "IRONPINE FITNESS CLUB FEES", lambda: gym,
                               int(rng.integers(1, 28)), (1.0,))
    if rng.random() < 0.12:
        care = round(rng.uniform(120, 250), 2)
        rid = a.stream("childcare", "bill", "weekly", "BRIGHT KIDS")
        for d in a.weekday_indices(0):
            a.add(d, -care, "BRIGHT KIDS DAYCARE", rid)
        total += care * 52 / 12
    return total


# --------------------------------------------------------------------------- spending

def _merchant(a: _Account) -> str:
    rng = a.rng
    kind = rng.choice(["grocery", "gas", "food", "online", "pharmacy", "misc"],
                      p=[0.28, 0.16, 0.26, 0.12, 0.06, 0.12])
    if kind == "grocery":
        desc = str(rng.choice([f"GRANARY SUPERCENTER #{a.digits(4)}", f"HOLLOWAY FOODS #{a.digits(3)}",
                               f"THRIFTLEAF {a.digits(5)}"]))
    elif kind == "gas":
        desc = str(rng.choice([f"MILEPOST FUEL {a.digits(8)}", f"KETTLE CREEK GAS {a.digits(6)}",
                               f"LOOP STOP # {a.digits(5)}"]))
    elif kind == "food":
        # QD *: an invented card reader's merchant prefix, which the cleaner strips.
        desc = str(rng.choice([f"PATTY PALACE F{a.digits(5)}", "QD *CORNER TACO TRUCK", f"PLATEDROP*{a.alnum(5)}",
                               f"BEANLOFT STORE {a.digits(5)}"]))
    elif kind == "online":
        desc = f"BAZAARLY MKTPL*{a.alnum(6)}"
    elif kind == "pharmacy":
        desc = f"HEARTWOOD/PHARMACY #{a.digits(5)}"
    else:
        desc = str(rng.choice([f"LANTERN GOODS T-{a.digits(4)}", f"NICKEL DEPOT #{a.digits(5)}",
                               f"NIGHTOWL MART {a.digits(5)}"]))
    prefix = rng.choice(["", "POS DEBIT ", "DEBIT CARD PURCHASE "], p=[0.6, 0.25, 0.15])
    return f"{prefix}{desc}"


def _spending(a: _Account, daily_budget: float, monthly_income: float, opening: float,
              cfg: SynthConfig) -> None:
    """Everyday purchases and shocks, simulated day by day against the running balance."""
    rng = a.rng
    rate = rng.uniform(1.0, 2.5)  # purchases per day
    sigma = 0.9
    flows = np.zeros(len(a.days))  # income and bills already scheduled
    big_income = set()
    for d, amt, _, _ in a.events:
        flows[d] += amt
        if amt >= 0.25 * monthly_income / 4.33:  # a real paycheck/payout, not a small cash-out
            big_income.add(d)
    mult = np.array([1.3 if ts.weekday() >= 5 else 1.0 for ts in a.days])
    for d in big_income:
        mult[d:d + 3] *= 1.5  # spending rises right after money comes in
    mean_per_txn = daily_budget / (rate * mult.mean())
    mu = np.log(max(mean_per_txn, 1.0)) - sigma ** 2 / 2
    low_balance = 0.10 * monthly_income
    balance = opening
    for day in range(len(a.days)):
        balance += flows[day]
        m = mult[day] * (0.5 if balance < low_balance else 1.0)  # people cut back when money is tight
        for _ in range(rng.poisson(rate * m)):
            amt = min(rng.lognormal(mu, sigma), daily_budget * 8)
            a.add(day, -amt, _merchant(a))
            balance -= amt
        if rng.random() < cfg.shock_daily_prob:
            desc = str(rng.choice([f"GEARHOUSE AUTO PARTS #{a.digits(4)}", "WRENCHWORKS AUTO SERVICE",
                                   "URGENT CARE CENTER", "LABMARK DIAGNOSTICS"]))
            shock = rng.uniform(cfg.shock_min, cfg.shock_max)
            a.add(day, -shock, desc)
            balance -= shock


def _overdraft_fees(a: _Account, opening: float, fee: float) -> None:
    by_day = np.zeros(len(a.days))
    for d, amt, _, _ in a.events:
        by_day[d] += amt
    balance = opening
    for d in range(len(a.days)):
        before = balance
        balance += by_day[d]
        if balance < 0 <= before:
            a.add(d, -fee, "OVERDRAFT FEE")
            balance -= fee


# --------------------------------------------------------------------------- main

def _one_account(account_id: str, persona: str, rng: np.random.Generator, days: pd.DatetimeIndex,
                 cfg: SynthConfig, srng: np.random.Generator | None = None
                 ) -> tuple[_Account, float, list[dict]]:
    a = _Account(account_id, rng, days)
    if persona == "gig":
        income = _gig_income(a, rng.uniform(350, 900))
    elif persona == "hourly":
        income = _hourly_income(a, mean_hours=68, sd_hours=14)
    elif persona == "freelance":
        income = _freelance_income(a)
    elif persona == "two_jobs":
        income = _hourly_income(a, mean_hours=45, sd_hours=10) + _gig_income(a, rng.uniform(150, 350))
    elif persona == "tipped":
        income = _tipped_income(a)
    elif persona == "seasonal":
        income = _seasonal_income(a)
    else:
        income = _salaried_income(a)
    bills = _bills(a, income)
    n = len(days)
    chosen = sc.choose(srng, cfg.scenarios) if srng is not None and cfg.scenarios else []
    labels = []
    for name in chosen:
        if name in sc.BEFORE_SPENDING:
            labels.append(getattr(sc, name)(a, srng, n))
    spend_ratio = rng.uniform(cfg.spend_ratio_low, cfg.spend_ratio_high)
    # Starting cushion as a share of monthly income: salaried people usually carry more.
    low, high = (0.5, 1.2) if persona == "salaried" else (0.2, 0.7)
    opening = round(income * rng.uniform(low, high), 2)
    _spending(a, max(income - bills, income * 0.15) * spend_ratio / 30.4, income, opening, cfg)
    if "shock_cluster" in chosen:
        labels.append(sc.shock_cluster(a, srng, n, cfg.shock_min, cfg.shock_max))
    _overdraft_fees(a, opening, cfg.overdraft_fee)
    if "cold_start" in chosen:
        label, opening = sc.cold_start(a, srng, n, opening)
        labels.append(label)
    return a, opening, labels


def generate(cfg: SynthConfig) -> dict[str, pd.DataFrame]:
    days = pd.date_range(cfg.start_date, periods=cfg.days, freq="D")
    root = np.random.SeedSequence(cfg.seed)
    persona_rng = np.random.default_rng(root.spawn(1)[0])
    names = list(cfg.persona_mix)
    personas = persona_rng.choice(names, size=cfg.n_accounts, p=[cfg.persona_mix[n] for n in names])
    child_seeds = root.spawn(cfg.n_accounts + 1)[1:]
    # Spawned after the seeds above, so scenarios never change the base data's randomness.
    scenario_seeds = root.spawn(cfg.n_accounts) if cfg.scenarios else [None] * cfg.n_accounts

    txn_rows, account_rows, streams, scenario_rows = [], [], [], []
    for i, (persona, seed, sseed) in enumerate(zip(personas, child_seeds, scenario_seeds)):
        account_id = f"acct_{i + 1:04d}"
        srng = np.random.default_rng(sseed) if sseed is not None else None
        a, opening, labels = _one_account(account_id, str(persona), np.random.default_rng(seed), days, cfg, srng)
        account_rows.append({"account_id": account_id, "persona": str(persona), "opening_balance": opening})
        streams.extend(a.streams)
        for lab in labels:
            scenario_rows.append({"account_id": account_id, "scenario": lab["scenario"],
                                  "start_date": days[lab["start_day"]], "end_date": days[lab["end_day"]],
                                  "detail": lab["detail"]})
        for d, amt, desc, rid in a.events:
            txn_rows.append((account_id, days[d], amt, desc, rid))

    txns = pd.DataFrame(txn_rows, columns=["account_id", "date", "amount", "description", "recurring_id"])
    txns = txns.sort_values(["account_id", "date"], kind="stable").reset_index(drop=True)
    txns.insert(0, "txn_id", [f"t{i:07d}" for i in range(len(txns))])

    rec = pd.DataFrame(streams)
    typical = txns[txns["recurring_id"] != ""].groupby("recurring_id")["amount"].mean().round(2)
    rec["typical_amount"] = rec["recurring_id"].map(typical)
    rec = rec.dropna(subset=["typical_amount"]).reset_index(drop=True)

    return {
        "transactions": txns[["txn_id", "account_id", "date", "amount", "description"]],
        "accounts": pd.DataFrame(account_rows),
        "labels_transactions": txns[["txn_id", "recurring_id"]],
        "labels_recurring": rec,
        "labels_scenarios": pd.DataFrame(scenario_rows, columns=["account_id", "scenario", "start_date",
                                                                  "end_date", "detail"]),
    }


def config_hash(cfg: SynthConfig) -> str:
    """First 8 hex characters of a hash over every config field (seed included)."""
    blob = json.dumps(asdict(cfg), sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()[:8]


def dataset_id(cfg: SynthConfig) -> str:
    return f"gen{GENERATOR_VERSION}-{config_hash(cfg)}-s{cfg.seed}"


def code_commit() -> str:
    """The checked-out commit (12 characters), or "unknown" outside a git checkout."""
    try:
        return subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], capture_output=True, text=True,
                              cwd=Path(__file__).resolve().parent, timeout=5).stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def manifest(cfg: SynthConfig, tables: dict[str, pd.DataFrame]) -> dict:
    """What ``manifest.json`` holds: enough to regenerate the dataset exactly."""
    return {"dataset_id": dataset_id(cfg), "generator_version": GENERATOR_VERSION, "commit": code_commit(),
            "config_hash": config_hash(cfg), "seed": cfg.seed, "config": asdict(cfg),
            "rows": {name: len(df) for name, df in tables.items()}}


def write(tables: dict[str, pd.DataFrame], out: str | Path, cfg: SynthConfig | None = None) -> None:
    """Write each table as CSV, and ``manifest.json`` when the config is given."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False, date_format="%Y-%m-%d")
    if cfg is not None:
        (out / "manifest.json").write_text(json.dumps(manifest(cfg, tables), indent=2, default=str) + "\n")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--config", default="ml/configs/synth.yaml")
    p.add_argument("--out", default="data/synthetic")
    args = p.parse_args(argv)
    cfg = SynthConfig.from_yaml(args.config)
    tables = generate(cfg)
    write(tables, args.out, cfg)
    t = tables["transactions"]
    print(f"wrote dataset {dataset_id(cfg)}: {len(t):,} transactions for {t['account_id'].nunique()} "
          f"accounts ({cfg.days} days from {cfg.start_date}) to {args.out}/")


if __name__ == "__main__":
    main()
