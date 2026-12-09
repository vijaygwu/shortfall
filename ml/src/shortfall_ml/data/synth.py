"""Synthetic bank transactions for people with irregular income, with true labels.

Writes four files to the output folder:

    transactions.csv        the schema every real export is converted to
                            (txn_id, account_id, date, amount, description)
    accounts.csv            account_id, persona, opening_balance
    labels_transactions.csv txn_id -> recurring_id ("" when not recurring)
    labels_recurring.csv    one row per true recurring stream: recurring_id, account_id,
                            kind (income/bill), cadence (weekly/biweekly/monthly),
                            name, typical_amount

Modelling code reads only transactions.csv and accounts.csv. The label files are used
only to score the detectors, exactly as they would be unavailable for real people.

Run:  python -m shortfall_ml.data.synth --config ml/configs/synth.yaml --out data/synthetic
"""
from __future__ import annotations

import argparse
import calendar
import string
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

PERSONAS = ["gig", "hourly", "freelance", "two_jobs", "salaried"]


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

    @classmethod
    def from_yaml(cls, path: str | Path) -> "SynthConfig":
        raw = yaml.safe_load(Path(path).read_text())
        cfg = cls(**raw)
        total = sum(cfg.persona_mix.values())
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"persona_mix must sum to 1, got {total}")
        unknown = set(cfg.persona_mix) - set(PERSONAS)
        if unknown:
            raise ValueError(f"unknown personas: {sorted(unknown)}")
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

_GIG = {"UBER": "UBER *DRIVER PAYOUT", "DOORDASH": "DOORDASH DASHER PAYOUT",
        "LYFT": "LYFT DRIVER PAYOUT", "INSTACART": "INSTACART SHOPPER PAY"}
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
                a.add(day, amount, f"ZELLE FROM {rng.choice(clients)}")
            else:
                a.add(day, amount, f"STRIPE TRANSFER ST-{a.alnum(8)}")
    return monthly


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
    rent_desc = str(rng.choice([f"ACH DEBIT {prop} PROPERTY MGMT", f"RENT PAYMENT {prop} APTS", "ZELLE TO LANDLORD"]))
    total += _monthly_bill(a, "rent", "RENT", rent_desc, lambda: rent, int(rng.integers(1, 4)))

    phone = round(rng.uniform(40, 95), 2)
    carrier = str(rng.choice(["VERIZON WIRELESS PAYMENT", "T-MOBILE AUTOPAY", "AT&T MOBILITY BILL", "CRICKET WIRELESS"]))
    total += _monthly_bill(a, "phone", carrier.split()[0], carrier, lambda: phone, int(rng.integers(1, 28)), (1.0,))

    if rng.random() < 0.7:
        base = rng.uniform(60, 160)
        util = str(rng.choice(["CITY POWER & LIGHT", "PG&E WEB ONLINE", "DUKE ENERGY PAYMENT"]))
        total += _monthly_bill(a, "utilities", util.split()[0], util,
                               lambda: round(base * max(0.6, rng.normal(1, 0.12)), 2), int(rng.integers(5, 25)))
    if rng.random() < 0.55:
        ins = round(rng.uniform(90, 190), 2)
        name = str(rng.choice(["GEICO", "PROGRESSIVE"]))
        total += _monthly_bill(a, "car-insurance", name, f"{name} AUTO INS PMT", lambda: ins, int(rng.integers(1, 28)))
    if rng.random() < 0.35:
        loan = round(rng.uniform(220, 420), 2)
        name = str(rng.choice(["ALLY AUTO", "CAPITAL ONE AUTO"]))
        total += _monthly_bill(a, "car-loan", name, f"{name} LOAN PMT", lambda: loan, int(rng.integers(1, 28)))
    for key, name, desc, price, prob in [
        ("netflix", "NETFLIX", "NETFLIX.COM 866-579", 15.49, 0.6),
        ("spotify", "SPOTIFY", "SPOTIFY USA", 11.99, 0.5),
        ("icloud", "APPLE", "APPLE.COM/BILL", 2.99, 0.3),
    ]:
        if rng.random() < prob:
            total += _monthly_bill(a, key, name, desc, lambda p=price: p, int(rng.integers(1, 28)), (1.0,))
    if rng.random() < 0.25:
        gym = round(rng.uniform(15, 45), 2)
        total += _monthly_bill(a, "gym", "PLANET FITNESS", "PLANET FITNESS CLUB FEES", lambda: gym,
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
    kind = rng.choice(["grocery", "gas", "food", "amazon", "pharmacy", "misc"],
                      p=[0.28, 0.16, 0.26, 0.12, 0.06, 0.12])
    if kind == "grocery":
        desc = str(rng.choice([f"WALMART SUPERCENTER #{a.digits(4)}", f"KROGER #{a.digits(3)}", f"ALDI {a.digits(5)}"]))
    elif kind == "gas":
        desc = str(rng.choice([f"SHELL OIL {a.digits(8)}", f"CHEVRON {a.digits(6)}", f"CIRCLE K # {a.digits(5)}"]))
    elif kind == "food":
        desc = str(rng.choice([f"MCDONALD'S F{a.digits(5)}", "SQ *TACO TRUCK", f"DOORDASH*{a.alnum(5)}",
                               f"STARBUCKS STORE {a.digits(5)}"]))
    elif kind == "amazon":
        desc = f"AMAZON MKTPL*{a.alnum(6)}"
    elif kind == "pharmacy":
        desc = f"CVS/PHARMACY #{a.digits(5)}"
    else:
        desc = str(rng.choice([f"TARGET T-{a.digits(4)}", f"DOLLAR GENERAL #{a.digits(5)}", f"7-ELEVEN {a.digits(5)}"]))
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
            desc = str(rng.choice([f"AUTOZONE #{a.digits(4)}", "MIDAS AUTO SERVICE", "URGENT CARE CENTER",
                                   "QUEST DIAGNOSTICS"]))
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
                 cfg: SynthConfig) -> tuple[_Account, float]:
    a = _Account(account_id, rng, days)
    if persona == "gig":
        income = _gig_income(a, rng.uniform(350, 900))
    elif persona == "hourly":
        income = _hourly_income(a, mean_hours=68, sd_hours=14)
    elif persona == "freelance":
        income = _freelance_income(a)
    elif persona == "two_jobs":
        income = _hourly_income(a, mean_hours=45, sd_hours=10) + _gig_income(a, rng.uniform(150, 350))
    else:
        income = _salaried_income(a)
    bills = _bills(a, income)
    spend_ratio = rng.uniform(cfg.spend_ratio_low, cfg.spend_ratio_high)
    # Starting cushion as a share of monthly income: salaried people usually carry more.
    low, high = (0.5, 1.2) if persona == "salaried" else (0.2, 0.7)
    opening = round(income * rng.uniform(low, high), 2)
    _spending(a, max(income - bills, income * 0.15) * spend_ratio / 30.4, income, opening, cfg)
    _overdraft_fees(a, opening, cfg.overdraft_fee)
    return a, opening


def generate(cfg: SynthConfig) -> dict[str, pd.DataFrame]:
    days = pd.date_range(cfg.start_date, periods=cfg.days, freq="D")
    root = np.random.SeedSequence(cfg.seed)
    persona_rng = np.random.default_rng(root.spawn(1)[0])
    names = list(cfg.persona_mix)
    personas = persona_rng.choice(names, size=cfg.n_accounts, p=[cfg.persona_mix[n] for n in names])
    child_seeds = root.spawn(cfg.n_accounts + 1)[1:]

    txn_rows, account_rows, streams = [], [], []
    for i, (persona, seed) in enumerate(zip(personas, child_seeds)):
        account_id = f"acct_{i + 1:04d}"
        a, opening = _one_account(account_id, str(persona), np.random.default_rng(seed), days, cfg)
        account_rows.append({"account_id": account_id, "persona": str(persona), "opening_balance": opening})
        streams.extend(a.streams)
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
    }


def write(tables: dict[str, pd.DataFrame], out: str | Path) -> None:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False, date_format="%Y-%m-%d")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--config", default="ml/configs/synth.yaml")
    p.add_argument("--out", default="data/synthetic")
    args = p.parse_args(argv)
    cfg = SynthConfig.from_yaml(args.config)
    tables = generate(cfg)
    write(tables, args.out)
    t = tables["transactions"]
    print(f"wrote {len(t):,} transactions for {t['account_id'].nunique()} accounts "
          f"({cfg.days} days from {cfg.start_date}) to {args.out}/")


if __name__ == "__main__":
    main()
