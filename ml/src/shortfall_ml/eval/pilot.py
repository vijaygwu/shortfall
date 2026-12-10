"""The synthetic pilot replay (Stage A, step 10): checks T5a-T5e and the reading pack.

A panel of participants is drawn from one generated set: 490 by default, the same number
of each income type, the same number in each export layout ``L1``-``L7``. Each keeps its
generated account id (``acct_0457``, never a name), so the replay and the batch report
know it by one id: each account's random draws are keyed by that id
(``forecast.simulate.account_rngs``).

On each of the set's weekly forecast dates (``eval.backtest.origins``: 16 on a 180-day
set, the batch report's dates), date by date, for each participant:

1. **Export.** ``data.exporters.write_export`` writes its history in its layout, with the
   generator's manifest beside it. The first file holds all history up to the day after
   the forecast date; each later file holds the days since the last one plus 7 days of
   overlap. Every second file is cut partway through its last day, as a download taken at
   noon would be. The forecast never reads that day.
2. **Import.** The importer's own ``main()`` merges it into the participant's folder,
   with ``--current-balance`` for layouts that carry no balance.
3. **Forecast.** ``run.py``'s own ``main()`` with ``--as-of <date> --save`` writes
   ``forecasts/<date>.txt`` (the message) and ``<date>.json`` (the record).

A participant whose account opens late joins on the first forecast date on or after its
first transaction, as the batch report does. Both tools run inside this process (or one
worker per share of the panel with ``--jobs``); results do not depend on ``--jobs``.

Scoring reads only the saved ``.json`` and ``.txt`` files, against the generator's truth,
which stays under ``truth/``, never in a participant folder (ML-S14). The checks:

- **T5a** Round trip: each participant's full history, written in all 7 layouts and read
  back, equals the generator's: dates, signed amounts and daily balances to the cent.
- **T5b** Weekly refresh: after every weekly import, the stored balance on the forecast
  date equals the generator's to the cent.
- **T5c** No crashes: every participant-week has a saved forecast and a message.
- **T5d** Same answer by either road: each record equals the batch report's row
  (``run_backtest(reference="shared")`` on the same set) for that account and date: the
  same warn decision, 7- and 14-day chances, and P10, P50 and P90 within 1 cent. And the
  message is the same whatever layout the history came through: each saved message
  equals the one forecast from the generator's own rows, and the 7 full-history imports
  of T5a give one message on the last forecast date.
- **T5e** The message is true to its numbers: every figure in a saved message matches its
  record; "Heads up" appears exactly when the rule fires; no "on track" under 60 days of
  history; every saved file names its dataset.

Outputs go to ``<out>/<dataset id>/``: ``exports/``, ``participants/``, ``truth/``,
``roundtrip/``, ``pack/reading_pack.md`` (the first 4 participants of each income type by
id), ``manifest.json``, ``t5.md`` and ``t5.json``. Never write them under the repo:
they are synthetic, but data is never committed.

    python -m shortfall_ml.eval.pilot --config ml/configs/synth_hard.yaml --seed 1207 \\
        --n-accounts 12000 --out /tmp/pilot --jobs 8

Synthetic data only (docs/decisions/0003-synthetic-users-only.md).
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import math
import re
import resource
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from .. import run
from ..clean import add_merchant
from ..data import daily_balances, daily_net_flow, load_accounts, load_transactions
from ..data.exporters import LAYOUTS, NEEDS_CURRENT_BALANCE, copy_manifest, write_all, write_export
from ..data.importers import main as import_main, write_dataset_id
from ..data.synth import ALL_PERSONAS, SynthConfig, dataset_id, generate, manifest
from ..forecast.reference import FORECAST_SEED, FORECAST_SIMS, reference_id
from ..messages.weekly import SHORT_HISTORY_DAYS
from ..risk import DEFAULT_THRESHOLD
from .backtest import origins, run_backtest
from .metrics import alert_metrics

PANEL_SIZE = 490
PACK_PER_TYPE = 4
OVERLAP_DAYS = 7          # each later export repeats at least this many days
MESSAGE_MARK = "----- message -----"
PANEL_SALT = 10           # the panel's draw: its own stream of the set's seed
SENTENCE = ("Measured on synthetic data (dataset `{id}`). It shows the model handles our generator. "
            "It says nothing about real people.")


class PanelError(ValueError):
    """The set cannot give the panel asked for."""


# --------------------------------------------------------------------------- the panel

def income_types(cfg: SynthConfig) -> list[str]:
    """The set's income types, in the generator's order."""
    return [p for p in ALL_PERSONAS if cfg.persona_mix.get(p, 0) > 0]


def draw_panel(accounts: pd.DataFrame, types: list[str], size: int, seed: int) -> pd.DataFrame:
    """``size`` participants: the same number of each income type, layouts in rotation.

    Drawn without replacement from each type's accounts with a generator seeded by the
    set's seed, so the same config and seed give the same panel. The k-th participant
    drawn of the i-th type gets layout ``L[(i + k) mod 7]``: with 70 per type that is 10
    of each type in each layout, 70 per layout. Too few accounts of a type is an error.
    """
    if size <= 0 or size % len(types):
        raise PanelError(f"the panel size must be a positive multiple of {len(types)} "
                         f"(one share per income type: {', '.join(types)}); got {size}")
    per = size // len(types)
    have = accounts["persona"].value_counts()
    short = {t: int(have.get(t, 0)) for t in types if have.get(t, 0) < per}
    if short:
        detail = ", ".join(f"{t} {n}" for t, n in short.items())
        raise PanelError(f"the set has too few accounts for a panel of {size} ({per} per income type): "
                         f"{detail}. Generate more accounts (--n-accounts) or draw a smaller panel (--panel)")
    rng = np.random.default_rng([seed, PANEL_SALT])
    rows = []
    for i, t in enumerate(types):
        ids = sorted(accounts.loc[accounts["persona"] == t, "account_id"])
        for k, j in enumerate(rng.choice(len(ids), size=per, replace=False)):
            rows.append({"participant_id": ids[j], "persona": t, "layout": LAYOUTS[(i + k) % len(LAYOUTS)]})
    return pd.DataFrame(rows).sort_values("participant_id").reset_index(drop=True)


def reading_pack_ids(panel: pd.DataFrame, types: list[str], per_type: int = PACK_PER_TYPE) -> list[str]:
    """The first ``per_type`` participants of each income type, by id: nobody picks favourites."""
    out = []
    for t in types:
        out += sorted(panel.loc[panel["persona"] == t, "participant_id"])[:per_type]
    return out


# --------------------------------------------------------------------------- one participant's data

@dataclass
class Account:
    """What the replay needs of one participant: its generated rows and truth."""
    pid: str
    persona: str
    layout: str
    txns: pd.DataFrame         # the generator's rows, project schema plus txn_id
    opening: float
    balances: pd.Series        # the generator's end-of-day balances over the set's days


def _cut(t: pd.DataFrame, day: pd.Timestamp) -> pd.DataFrame:
    """Drop the second half of ``day``'s rows: a download taken partway through the day."""
    on = t.index[t["date"] == day]
    keep = len(on) // 2
    return t.drop(on[keep:])


def _join_date(first: pd.Timestamp, dates: list[pd.Timestamp]) -> pd.Timestamp | None:
    later = [d for d in dates if d >= first]
    return later[0] if later else None


def _quiet(fn, argv: list[str]) -> tuple[bool, str]:
    """Run a tool's ``main(argv)`` with its printout captured. (ok, printout or error)."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            fn(argv)
        return True, buf.getvalue()
    except SystemExit as e:
        return False, f"{buf.getvalue()}\nexit: {e}"
    except Exception as e:  # noqa: BLE001 - a crash is what T5c counts
        return False, f"{buf.getvalue()}\n{type(e).__name__}: {e}"


def _import_argv(path: Path, pid: str, root: Path, layout: str, current_balance: float) -> list[str]:
    argv = [str(path), "--participant", pid, "--out", str(root)]
    if layout in NEEDS_CURRENT_BALANCE:
        argv += ["--current-balance", f"{current_balance:.2f}"]
    return argv


def _cents(x) -> np.ndarray:
    return np.round(np.asarray(x, dtype=float) * 100).astype(np.int64)


def stored_balance(folder: Path, day: pd.Timestamp) -> float:
    """The balance on ``day`` from what the importer stored in a participant folder."""
    tx = load_transactions(folder / "transactions.csv")
    ac = load_accounts(folder / "accounts.csv")
    return float(daily_balances(tx, ac, end=day)[ac["account_id"].iloc[0]].loc[day])


def message_of(text: str) -> str | None:
    """The message part of a saved ``.txt``: what follows the message mark."""
    if MESSAGE_MARK not in text:
        return None
    return text.split(MESSAGE_MARK, 1)[1].strip("\n")


def _write_direct(acc: Account, folder: Path, did: str) -> None:
    """A folder of the generator's own rows, read by ``run.forecast_participant`` for the
    layout check. It lives under ``truth/``: no participant folder holds it."""
    folder.mkdir(parents=True, exist_ok=True)
    acc.txns.to_csv(folder / "transactions.csv", index=False, date_format="%Y-%m-%d")
    pd.DataFrame({"account_id": [acc.pid], "opening_balance": [acc.opening]}).to_csv(
        folder / "accounts.csv", index=False)
    write_dataset_id(folder, did)


def round_trip(acc: Account, root: Path, man: dict, last_date: pd.Timestamp | None) -> dict:
    """T5a for one participant: its full history in all 7 layouts, imported back."""
    exports = write_all(acc.txns, acc.opening, root / "exports" / acc.pid, name=acc.pid, manifest=man)
    want = acc.txns.sort_values("date", kind="stable").reset_index(drop=True)
    days = acc.balances.index
    out = {"files": 0, "exact": 0, "failed": [], "messages": {}}
    for lay, e in exports.items():
        out["files"] += 1
        proot = root / lay
        ok, log = _quiet(import_main, _import_argv(e.path, acc.pid, proot, lay, e.current_balance))
        if not ok:
            out["failed"].append(f"{acc.pid} {lay}: import failed: {log.strip()[-200:]}")
            continue
        got = load_transactions(proot / acc.pid / "transactions.csv")
        ac = load_accounts(proot / acc.pid / "accounts.csv")
        same = (len(got) == len(want)
                and (got["date"].to_numpy() == want["date"].to_numpy()).all()
                and (_cents(got["amount"]) == _cents(want["amount"])).all())
        if same:
            bal = daily_balances(got, ac, start=days[0], end=days[-1])[acc.pid]
            same = bool((_cents(bal.to_numpy()) == _cents(acc.balances.to_numpy())).all())
        if same:
            out["exact"] += 1
        else:
            out["failed"].append(f"{acc.pid} {lay}: differs from the generator")
        if last_date is not None:
            f = run.forecast_participant(proot / acc.pid, str(last_date.date()))
            out["messages"][lay] = f["message"]
    return out


def weekly_export(acc: Account, as_of: pd.Timestamp, k: int, last_end: pd.Timestamp | None,
                  out_dir: Path, man: dict):
    """The ``k``-th export (from 0) of a participant, for forecast date ``as_of``.

    It ends the day after ``as_of``. The first holds all history; a later one starts
    ``OVERLAP_DAYS`` before the last one ended. Every second file (k odd) is cut partway
    through its last day.
    """
    end = as_of + pd.Timedelta(days=1)
    start = last_end - pd.Timedelta(days=OVERLAP_DAYS) if last_end is not None else None
    t = acc.txns[acc.txns["date"] <= end]
    if k % 2 == 1:
        t = _cut(t, end)
    return write_export(t, acc.opening, acc.layout, out_dir, start=start, end=end, name=acc.pid, manifest=man)


def replay(accounts: list[Account], out: Path, did: str, man: dict, dates: list[pd.Timestamp]) -> dict:
    """The replay for a share of the panel: date by date, export, import, forecast and save.

    Returns one row per participant-week (what happened, the T5b balance check and the
    layout check) and each participant's T5a round trip.
    """
    parts, exports, truth = out / "participants", out / "exports", out / "truth" / "direct"
    for acc in accounts:
        _write_direct(acc, truth / acc.pid, did)
    joined = {a.pid: _join_date(a.txns["date"].min(), dates) for a in accounts}
    last_end: dict[str, pd.Timestamp] = {}
    files: dict[str, int] = {}
    weeks = []
    for d in dates:
        for acc in accounts:
            if joined[acc.pid] is None or d < joined[acc.pid]:
                continue
            row = {"participant_id": acc.pid, "as_of": d, "layout": acc.layout, "exported": False,
                   "imported": False, "balance_ok": False, "ran": False, "saved": False,
                   "same_as_direct": False, "error": ""}
            weeks.append(row)
            k, prev = files.get(acc.pid, 0), last_end.get(acc.pid)
            try:
                e = weekly_export(acc, d, k, prev, exports / acc.pid, man)
            except ValueError as err:
                row["error"] = f"export: {err}"
                continue
            row["exported"] = True
            files[acc.pid], last_end[acc.pid] = k + 1, e.end
            ok, log = _quiet(import_main, _import_argv(e.path, acc.pid, parts, acc.layout, e.current_balance))
            if not ok:
                row["error"] = f"import: {log.strip()[-300:]}"
                continue
            row["imported"] = True
            stored = stored_balance(parts / acc.pid, d)
            row["stored_balance"], row["true_balance"] = stored, float(acc.balances.loc[d])
            row["balance_ok"] = bool(_cents(stored) == _cents(acc.balances.loc[d]))
            ok, log = _quiet(run.main, ["--participant", acc.pid, "--data", str(parts),
                                        "--as-of", str(d.date()), "--save"])
            row["ran"] = ok
            if not ok:
                row["error"] = f"run: {log.strip()[-300:]}"
                continue
            txt = parts / acc.pid / "forecasts" / f"{d.date()}.txt"
            row["saved"] = txt.exists() and (txt.with_suffix(".json")).exists()
            if row["saved"]:
                direct = run.forecast_participant(truth / acc.pid, str(d.date()))["message"]
                row["same_as_direct"] = message_of(txt.read_text()) == direct
    trips = {}
    for acc in accounts:
        mine = [d for d in dates if joined[acc.pid] is not None and d >= joined[acc.pid]]
        trips[acc.pid] = round_trip(acc, out / "roundtrip", man, mine[-1] if mine else None)
    return {"weeks": weeks, "trips": trips}


# --------------------------------------------------------------------------- the batch road

def batch_road(accounts: list[Account], start: pd.Timestamp, end: pd.Timestamp,
               part: tuple[int, int] | None = None) -> pd.DataFrame:
    """The batch report's rows for the panel's accounts, with each forecast's P10, P50, P90.

    ``run_backtest(reference="shared")`` as the gate report runs it. With a shared pool an
    account's row depends only on its own data, so the panel's rows equal those of the
    whole set's report (``eval.scenarios``; tests/test_gate_report.py checks chunks).
    """
    txns = add_merchant(pd.concat([a.txns for a in accounts], ignore_index=True))
    ac = pd.DataFrame({"account_id": [a.pid for a in accounts], "opening_balance": [a.opening for a in accounts]})
    bal = daily_balances(txns, ac, start=start, end=end)
    net = daily_net_flow(txns, bal.index[0], bal.index[-1])[bal.columns]
    results: list = []
    bt = run_backtest(txns, bal, net, methods=("simulation",), n_sims=FORECAST_SIMS, seed=FORECAST_SEED,
                      reference="shared", part=part, results=results)
    if bt.empty:
        return bt
    q = []
    for r in results:
        cols = {f"{name}_{i}": getattr(r, name).iloc[:, i] for name in ("p10", "p50", "p90")
                for i in range(len(r.dates))}
        q.append(pd.DataFrame(cols).rename_axis("account_id").reset_index().assign(as_of=r.as_of))
    return bt.merge(pd.concat(q, ignore_index=True), on=["account_id", "as_of"], how="left")


# --------------------------------------------------------------------------- reading saved files

def load_saved(parts: Path) -> list[dict]:
    """Every saved forecast: its record (``.json``) and its text (``.txt``)."""
    out = []
    for rec in sorted(parts.glob("*/forecasts/*.json")):
        txt = rec.with_suffix(".txt")
        out.append({"participant_id": rec.parent.parent.name, "file": rec,
                    "record": json.loads(rec.read_text()),
                    "text": txt.read_text() if txt.exists() else None})
    return out


# --------------------------------------------------------------------------- T5e: figures in a message

def _money_text(x: float) -> str:
    sign = "-" if x < 0 else ""
    return f"{sign}${abs(x):,.0f}"


def _money_ok(text: str, value: float, cents_only: bool = False) -> bool:
    """A dollar figure printed to the dollar matches a record value kept to the cent.

    The record is rounded to the cent before the figure is printed from the unrounded
    number, so a value within a cent of half a dollar may print either way.
    """
    if text == _money_text(value):
        return True
    if cents_only:
        # Low points and warning sizes are rounded to the cent twice: ``risk.shortfall_alerts``
        # rounds the lowest P50 with numpy, the record rounds each day with Python's round. At
        # a half cent the two can differ by one cent (seed 11 at gate size: 1 of 6,584 messages).
        return any(text == _money_text(round(value + e, 2)) for e in (-0.01, 0.01))
    return any(text == _money_text(value + e) for e in (-0.006, 0.006))


def _day_text(ts) -> str:
    ts = pd.Timestamp(ts)
    return f"{ts.strftime('%a %b')} {ts.day}"


def _pct(p: float) -> str:
    return f"{round(float(p), 3):.0%}"


_RE = {
    "header": re.compile(r"^Your money forecast for (\w{3} \w{3} \d{1,2}) to (\w{3} \w{3} \d{1,2}):$"),
    "history": re.compile(r"^- I have (\d+) days? of your history\. I need about (\d+) to learn your bills and pay\.$"),
    "balance": re.compile(r"^- Balance today: (-?\$[\d,]+)\.$"),
    "low": re.compile(r"^- Likely lowest balance: (-?\$[\d,]+); in a bad case: (-?\$[\d,]+) around "
                      r"(\w{3} \w{3} \d{1,2})\.$"),
    "chance7": re.compile(r"^- Chance of going below \$0 in the next 7 days: (\d+)%\.$"),
    "chance14": re.compile(r"^- Chance of going below \$0 in the next 14 days: (\d+)%\.$"),
    "bills": re.compile(r"^- Bills coming up: (.*)\.$"),
    "pay": re.compile(r"^- Next expected pay: about (-?\$[\d,]+) from (.+) on (\w{3} \w{3} \d{1,2})\.$"),
    "nopay": re.compile(r"^- No regular paycheck detected; your income here is irregular\.$"),
    "heads_short": re.compile(r"^Heads up: you may be about (-?\$[\d,]+) short \(up to (-?\$[\d,]+) in a bad case\) "
                              r"around (\w{3} \w{3} \d{1,2})\. Moving a bill or holding back spending"
                              r"(?: until (\w{3} \w{3} \d{1,2}))? would help\.$"),
    "heads_bad": re.compile(r"^Heads up: you may be up to (-?\$[\d,]+) short if the next days go badly around "
                            r"(\w{3} \w{3} \d{1,2})\. Moving a bill or holding back spending"
                            r"(?: until (\w{3} \w{3} \d{1,2}))? would help\.$"),
    "heads_tight": re.compile(r"^Heads up: money looks tight this week\. Keep an eye on everyday spending\.$"),
    "track7": re.compile(r"^You look on track for the next 7 days\. The week after is less certain\.$"),
    "track14": re.compile(r"^You look on track for the next two weeks\.$"),
    "unsure": re.compile(r"^I can't yet say whether the next two weeks are safe\.$"),
}
_BILL = re.compile(r"(?:^|, )(.+?) (-?\$[\d,]+) \((\w{3} \w{3} \d{1,2})\)")


def check_message(msg: str, rec: dict) -> dict:
    """Every figure in one message against its record. Returns counts and problems.

    ``figures`` counts the figures checked. A warning's "until <day>" must be exactly the
    first of the record's ``pay_expected`` after the short day the message names, and a
    warning without one must have no such pay; ``until_exact`` counts the "until" dates so
    checked. ``order_only`` counts "until" dates an older record, saved without
    ``pay_expected``, cannot pin down (it keeps the first pay only; the date is then
    checked to fall after the first short day). ``problems`` lists every line or figure that does
    not match, and every line the template does not make; ``rule`` lists a "Heads up"
    that does not follow the rule; ``track`` an "on track" under 60 days of history.
    """
    days = rec["days"]
    p10 = [d["p10"] for d in days]
    p50 = [d["p50"] for d in days]
    low50, low10 = min(p50), min(p10)
    # Kept to the cent, two days can tie for the low point, and a P10 a fraction of a cent
    # below $0 rounds to $0: then any of the tied days is the one the message may name.
    low_days = {_day_text(d["date"]) for d in days if d["p10"] == low10}
    first_short = next((d["date"] for d in days if d["p10"] < 0), None)
    short_days = set()
    for d in days:
        if d["p10"] < 0 or d["p10"] == 0:
            short_days.add(_day_text(d["date"]))
        if d["p10"] < 0:
            break
    short = rec["history_days"] < SHORT_HISTORY_DAYS
    warn = rec["warned"]
    seen = set()
    problems, rule, track = [], [], []
    figures = order_only = until_exact = until_bad = 0
    # Every expected pay in the message's window; records saved before it was added lack it.
    expected = rec.get("pay_expected")
    if expected is not None and rec["pay_quoted"] != expected[:1]:
        problems.append(f"pay_quoted {rec['pay_quoted']} is not the first of pay_expected")

    def want(cond, what):
        nonlocal figures
        figures += 1
        if not cond:
            problems.append(what)

    for line in [ln for ln in msg.split("\n") if ln.strip()]:
        kind = next((k for k, r in _RE.items() if r.match(line)), None)
        if kind is None:
            problems.append(f"a line the template does not make: {line!r}")
            continue
        seen.add(kind)
        m = _RE[kind].match(line)
        if kind == "header":
            want(m.group(1) == _day_text(days[0]["date"]), f"first day {m.group(1)}")
            want(m.group(2) == _day_text(days[-1]["date"]), f"last day {m.group(2)}")
        elif kind == "history":
            want(int(m.group(1)) == rec["history_days"], f"history {m.group(1)} days, record {rec['history_days']}")
            want(int(m.group(2)) == SHORT_HISTORY_DAYS, f"history line {m.group(2)}")
        elif kind == "balance":
            want(_money_ok(m.group(1), rec["balance_today"]), f"balance {m.group(1)}, record {rec['balance_today']}")
        elif kind == "low":
            want(_money_ok(m.group(1), low50, cents_only=True), f"likely low {m.group(1)}, record {low50}")
            want(_money_ok(m.group(2), low10, cents_only=True), f"bad-case low {m.group(2)}, record {low10}")
            want(m.group(3) in low_days, f"low date {m.group(3)}, record {sorted(low_days)}")
        elif kind == "chance7":
            want(f"{m.group(1)}%" == _pct(rec["chance_short_7"]), f"7-day chance {m.group(1)}%")
        elif kind == "chance14":
            want(f"{m.group(1)}%" == _pct(rec["chance_short_14"]), f"14-day chance {m.group(1)}%")
        elif kind == "bills":
            items = _BILL.findall(m.group(1))
            bills = rec["bills_quoted"]
            want(len(items) == len(bills), f"{len(items)} bills quoted, record {len(bills)}")
            for (name, amt, day), b in zip(items, bills):
                want(name == b["merchant"].title(), f"bill {name!r}, record {b['merchant']!r}")
                want(_money_ok(amt, -b["amount"]), f"bill {amt}, record {b['amount']}")
                want(day == _day_text(b["date"]), f"bill date {day}, record {b['date']}")
        elif kind == "pay":
            pay = rec["pay_quoted"]
            want(bool(pay), "a pay line with no pay in the record")
            if pay:
                want(_money_ok(m.group(1), pay[0]["amount"]), f"pay {m.group(1)}, record {pay[0]['amount']}")
                want(m.group(2) == pay[0]["merchant"].title(), f"payer {m.group(2)!r}")
                want(m.group(3) == _day_text(pay[0]["date"]), f"pay date {m.group(3)}")
        elif kind in ("heads_short", "heads_bad"):
            if kind == "heads_short":
                want(low50 < 0, "'about ... short' with a likely low at or above $0")
                want(_money_ok(m.group(1), -low50, cents_only=True), f"short by {m.group(1)}, record {-low50}")
                bad, day, until = m.group(2), m.group(3), m.group(4)
            else:
                want(low50 >= 0, "'if the next days go badly' with a likely low below $0")
                bad, day, until = m.group(1), m.group(2), m.group(3)
            want(_money_ok(bad, -low10, cents_only=True), f"bad case {bad}, record {-low10}")
            want(first_short is not None and day in short_days, f"short day {day}, record {first_short}")
            short_date = next((d["date"] for d in days if _day_text(d["date"]) == day), None)
            if expected is not None and short_date is not None:
                # The message's "until" is the first expected pay after the day it names as
                # short (weekly_message), and none when no pay in the window comes after it.
                after = sorted(p["date"] for p in expected if p["date"] > short_date)
                should = _day_text(after[0]) if after else None
                if until is not None:
                    until_exact += 1
                if until is not None or should is not None:
                    until_bad += until != should
                    want(until == should, f"until {until}, record's first pay after {short_date}: "
                                          f"{after[0] if after else 'none'}")
            elif until is not None:
                pay = rec["pay_quoted"]
                if pay and first_short is not None and pay[0]["date"] > first_short:
                    until_exact += 1
                    until_bad += until != _day_text(pay[0]["date"])
                    want(until == _day_text(pay[0]["date"]), f"until {until}, record pay {pay[0]['date']}")
                else:
                    order_only += 1
                    after = first_short is not None and \
                        pd.Timestamp(f"{until} {pd.Timestamp(first_short).year}") > pd.Timestamp(first_short)
                    want(after, f"until {until} is not after the short day {first_short}")
    heads = bool(seen & {"heads_short", "heads_bad", "heads_tight"})
    if heads != warn:
        rule.append(f"'Heads up' is {'in' if heads else 'not in'} the message; the record says warned={warn}")
    fires = rec["chance_short_7"] >= rec["rule"]["threshold"]
    if warn != fires or rec["rule"]["on"] != "chance_short_7":
        rule.append(f"warned={warn}, but the rule gives {fires} on the 7-day chance {rec['chance_short_7']}")
    if short and "on track" in msg:
        track.append(f"'on track' with {rec['history_days']} days of history")
    if short != ("history" in seen):
        problems.append(f"history line {'present' if 'history' in seen else 'missing'} at {rec['history_days']} days")
    if bool(rec["bills_quoted"]) != ("bills" in seen):
        problems.append("the bills line does not follow the record")
    if bool(rec["pay_quoted"]) != ("pay" in seen) or ("pay" in seen) == ("nopay" in seen):
        problems.append("the pay line does not follow the record")
    quiet_short = short and not warn
    if quiet_short != ("balance" in seen) or quiet_short == ("low" in seen):
        problems.append("the balance and low-point lines do not follow the history and the rule")
    return {"figures": figures, "order_only": order_only, "until_exact": until_exact, "until_bad": until_bad,
            "problems": problems, "rule": rule, "track": track}


def check_text(text: str, rec: dict) -> list[str]:
    """The figures ``run.py`` prints above the message: the header and the daily range."""
    problems = []
    lines = text.split("\n")
    # run.py prints the balance as f"${x:,.2f}", so a negative one reads "$-12.34".
    head = re.match(r"^Participant (\S+) - forecast as of (\S+) \((\d+) days of history, balance \$(-?[\d,]+\.\d\d)\)$",
                    lines[1] if len(lines) > 1 else "")
    if not head:
        problems.append("no forecast header")
    else:
        bal = float(head.group(4).replace(",", ""))
        if (head.group(1), head.group(2), int(head.group(3))) != (rec["participant_id"], rec["forecast_date"],
                                                                  rec["history_days"]):
            problems.append(f"header {lines[1]!r} differs from the record")
        if round(bal, 2) != rec["balance_today"]:
            problems.append(f"header balance {bal} differs from the record's {rec['balance_today']}")
    by_day = {pd.Timestamp(d["date"]).strftime("%a %b %d"): d for d in rec["days"]}
    table = 0
    for ln in lines:
        m = re.match(r"^(\w{3} \w{3} \d\d)\s+(-?[\d,]+)\s+(-?[\d,]+)\s+(-?[\d,]+)$", ln)
        if m and m.group(1) in by_day:
            table += 1
            d = by_day[m.group(1)]
            for txt, v in zip(m.groups()[1:], (d["p10"], d["p50"], d["p90"])):
                got = float(txt.replace(",", ""))
                if not any(f"{v + e:,.0f}" == txt for e in (0, -0.006, 0.006)) and abs(got - v) > 0.51:
                    problems.append(f"table {m.group(1)}: {txt} against the record's {v}")
    if table != len(rec["days"]):
        problems.append(f"{table} table rows, record has {len(rec['days'])} days")
    return problems


# --------------------------------------------------------------------------- the checks

def _row(test, what, passed, total, line, note=""):
    return {"test": test, "what": what, "passed": int(passed), "total": int(total),
            "result": "PASS" if total and passed == total else "FAIL", "line": line, "note": note}


def run_checks(saved: list[dict], weeks: pd.DataFrame, trips: dict, batch: pd.DataFrame, did: str) -> tuple[list[dict], dict]:
    """T5a-T5e from the saved files, the replay's log and the batch rows."""
    examples: dict[str, list[str]] = {k: [] for k in ("T5a", "T5b", "T5c", "T5d", "T5e")}

    def ex(k, s):
        if len(examples[k]) < 10:
            examples[k].append(s)

    rows = []
    files = sum(t["files"] for t in trips.values())
    exact = sum(t["exact"] for t in trips.values())
    for t in trips.values():
        for f in t["failed"]:
            ex("T5a", f)
    rows.append(_row("T5a", "Full history in all 7 layouts round-trips to the cent", exact, files, "every file"))

    imported = weeks[weeks["imported"]]
    ok = int(weeks["balance_ok"].sum())
    for r in weeks[~weeks["balance_ok"]].head(10).itertuples():
        ex("T5b", f"{r.participant_id} {r.as_of.date()} ({r.layout}): {r.error or 'stored balance differs'}")
    rows.append(_row("T5b", "Stored balance on the forecast date equals the generator's after each import",
                     ok, len(weeks), "every participant-week",
                     f"{len(imported)} of {len(weeks)} imports succeeded"))

    by_key = {(s["participant_id"], s["record"]["forecast_date"]): s for s in saved}
    produced = 0
    for r in weeks.itertuples():
        s = by_key.get((r.participant_id, str(r.as_of.date())))
        good = s is not None and s["text"] is not None and bool(message_of(s["text"]))
        produced += good
        if not good:
            ex("T5c", f"{r.participant_id} {r.as_of.date()} ({r.layout}): {r.error or 'no saved forecast or message'}")
    rows.append(_row("T5c", "Every participant-week returns a forecast and a message", produced, len(weeks),
                     "every participant-week"))

    # T5d: each record against the batch row.
    b = {(r.account_id, str(pd.Timestamp(r.as_of).date())): r for r in batch.itertuples(index=False)}
    agree = 0
    keys = set(b) | set(by_key)
    for key in sorted(keys):
        s, r = by_key.get(key), b.get(key)
        if s is None or r is None:
            ex("T5d", f"{key[0]} {key[1]}: {'no saved record' if s is None else 'no batch row'}")
            continue
        rec = s["record"]
        bad = []
        if rec["warned"] != bool(r.prob_short_7 >= DEFAULT_THRESHOLD):
            bad.append(f"warn {rec['warned']} vs batch {r.prob_short_7 >= DEFAULT_THRESHOLD}")
        if rec["chance_short_7"] != float(r.prob_short_7):
            bad.append(f"7-day chance {rec['chance_short_7']} vs {r.prob_short_7}")
        if rec["chance_short_14"] != float(r.prob_short_14):
            bad.append(f"14-day chance {rec['chance_short_14']} vs {r.prob_short_14}")
        rd = r._asdict()
        for i, d in enumerate(rec["days"]):
            for q in ("p10", "p50", "p90"):
                v = rd.get(f"{q}_{i}")
                if v is None or not abs(round(float(v), 2) - d[q]) <= 0.01 + 1e-9:
                    bad.append(f"{q} day {i + 1}: {d[q]} vs batch {v}")
        if bad:
            ex("T5d", f"{key[0]} {key[1]}: " + "; ".join(bad[:3]))
        else:
            agree += 1
    rows.append(_row("T5d", "Saved record equals the batch row: warn, 7/14-day chance, P10/P50/P90 within 1 cent",
                     agree, len(keys), "every forecast of the panel",
                     f"{len(by_key)} saved records, {len(b)} batch rows"))
    same = int(weeks.loc[weeks["saved"], "same_as_direct"].sum())
    n_saved = int(weeks["saved"].sum())
    for r in weeks[weeks["saved"] & ~weeks["same_as_direct"]].head(10).itertuples():
        ex("T5d", f"{r.participant_id} {r.as_of.date()} ({r.layout}): message differs from the generator's own rows")
    rows.append(_row("T5d", "Saved message equals the message from the generator's own rows (layout makes no difference)",
                     same, n_saved, "every participant-week"))
    one = sum(1 for t in trips.values() if t["messages"] and len(set(t["messages"].values())) == 1
              and len(t["messages"]) == len(LAYOUTS))
    with_msgs = sum(1 for t in trips.values() if t["messages"] or t["failed"])
    for pid, t in trips.items():
        if t["messages"] and len(set(t["messages"].values())) != 1:
            ex("T5d", f"{pid}: the 7 full-history layouts give {len(set(t['messages'].values()))} messages")
    rows.append(_row("T5d", "The 7 full-history imports give one message on the last forecast date", one, with_msgs,
                     "every participant"))

    # T5e.
    figs = order_only = until_exact = until_bad = fig_bad = 0
    heads_ok = track_ok = named_ok = 0
    for s in saved:
        rec, text = s["record"], s["text"]
        msg = message_of(text) if text else None
        if msg is None:
            ex("T5e", f"{s['file']}: no message")
            continue
        c = check_message(msg, rec)
        figs += c["figures"]
        order_only += c["order_only"]
        until_exact += c["until_exact"]
        until_bad += c["until_bad"]
        tp = check_text(text, rec)
        if c["problems"] or tp:
            fig_bad += 1
            ex("T5e", f"{s['participant_id']} {rec['forecast_date']}: " + "; ".join((c["problems"] + tp)[:3]))
        heads_ok += not c["rule"]
        track_ok += not c["track"]
        for p in c["rule"] + c["track"]:
            ex("T5e", f"{s['participant_id']} {rec['forecast_date']}: {p}")
        named = (rec.get("dataset_id") == did and rec.get("reference_id") == reference_id()
                 and text.split("\n", 1)[0] == f"Dataset {did}: synthetic data, not a real person's account."
                 and f"Pooled over the reference population {reference_id()}." in text)
        named_ok += named
        if not named:
            ex("T5e", f"{s['file']}: does not name dataset {did}")
    n = len(saved)
    rows.append(_row("T5e", "Every figure in a saved message (and the printout above it) matches its record",
                     n - fig_bad, n, "every saved forecast",
                     f"{figs:,} figures checked; {until_exact:,} 'until' dates checked exactly "
                     f"({until_bad} wrong), {order_only} for order only"))
    rows.append(_row("T5e", "'Heads up' appears exactly when the rule fires", heads_ok, n, "every saved forecast"))
    rows.append(_row("T5e", "No 'on track' under 60 days of history", track_ok, n, "every saved forecast",
                     f"{sum(s['record']['history_days'] < SHORT_HISTORY_DAYS for s in saved)} forecasts under 60 days"))
    rows.append(_row("T5e", "Every saved file names its dataset", named_ok, n, "every saved forecast",
                     "the .txt's first line and the .json's dataset_id and reference_id"))
    return rows, examples


def panel_scores(saved: list[dict], truth: dict[str, pd.Series]) -> dict:
    """Shortfalls caught and false alarms on the panel, from the saved records only."""
    rows = []
    for s in saved:
        rec = s["record"]
        bal = truth[s["participant_id"]]
        d = pd.Timestamp(rec["forecast_date"])
        days = pd.to_datetime([x["date"] for x in rec["days"]])
        if days[-1] > bal.index[-1]:
            continue   # the outcome is not inside the generated history (requirement M3)
        actual = bal.loc[days].to_numpy()
        p10 = np.array([x["p10"] for x in rec["days"]])
        p90 = np.array([x["p90"] for x in rec["days"]])
        rows.append({"start_balance": float(bal.loc[d]), "prob_short_7": rec["chance_short_7"],
                     "actual_short_7": bool(actual[:7].min() < 0),
                     "coverage": float(((actual >= p10) & (actual <= p90)).mean())})
    if not rows:
        return {}
    df = pd.DataFrame(rows)
    df["eligible"] = df["start_balance"] >= 0
    m = alert_metrics(df, DEFAULT_THRESHOLD)
    return {"forecasts": len(df), "user_weeks": m["user_weeks"], "shortfalls": m["shortfalls"],
            "caught": m["recall"], "false_alarms_per_user_month": m["false_alarms_per_user_month"],
            "p10_p90_coverage": float(df["coverage"].mean())}


# --------------------------------------------------------------------------- the reading pack

def reading_pack(ids: list[str], panel: pd.DataFrame, saved: list[dict], accounts: dict[str, Account],
                 did: str) -> str:
    """The pack: for each participant, a statement of its month before it joined and three
    saved messages (the first, the last and the first warning, if there is one)."""
    info = panel.set_index("participant_id")
    by_pid: dict[str, list[dict]] = {}
    for s in saved:
        by_pid.setdefault(s["participant_id"], []).append(s)
    lines = [f"# Reading pack: dataset `{did}`", "",
             SENTENCE.format(id=did), "",
             f"{len(ids)} participants: the first {PACK_PER_TYPE} of each income type, by id. For each: a "
             "statement of the 30 days up to its first forecast, and its saved messages: the first, the "
             "last, and the first warning if there is one. Mark what a real statement would not show, and "
             "any line that is wrong, unclear or unkind.", ""]
    for pid in ids:
        acc, row = accounts[pid], info.loc[pid]
        mine = sorted(by_pid.get(pid, []), key=lambda s: s["record"]["forecast_date"])
        lines += [f"## {pid} ({row['persona']}, layout {row['layout']})", ""]
        if not mine:
            lines += ["No forecast was saved: the account opened after the last forecast date.", ""]
            continue
        first = pd.Timestamp(mine[0]["record"]["forecast_date"])
        lo = first - pd.Timedelta(days=29)
        t = acc.txns.sort_values("date", kind="stable")
        before = float(t.loc[t["date"] < lo, "amount"].sum())
        bal = acc.opening + before
        lines += [f"**Statement, {lo.date()} to {first.date()}.** Opening balance ${bal:,.2f}.", "",
                  "| Date | Description | Amount | Balance |", "|---|---|---:|---:|"]
        for r in t[(t["date"] >= lo) & (t["date"] <= first)].itertuples():
            bal += r.amount
            lines.append(f"| {r.date.date()} | {r.description} | {r.amount:,.2f} | {bal:,.2f} |")
        lines.append("")
        picks = [("First message", mine[0]), ("Last message", mine[-1])]
        warned = next((s for s in mine if s["record"]["warned"]), None)
        if warned is not None:
            picks.insert(1, ("First warning", warned))
        else:
            lines += ["No warning in any week.", ""]
        shown = set()
        for title, s in picks:
            day = s["record"]["forecast_date"]
            if day in shown:
                lines += [f"**{title}, {day}:** the same as above.", ""]
                continue
            shown.add(day)
            lines += [f"**{title}, {day}** ({s['record']['history_days']} days of history):", "", "```",
                      message_of(s["text"]) or "(no message)", "```", ""]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- the whole replay

def _preload(items):
    from ..forecast.reference import preload
    preload(items)


def _replay_task(args):
    accounts, out, did, man, dates = args
    return replay(accounts, Path(out), did, man, dates)


def _batch_task(args):
    accounts, start, end, part = args
    return batch_road(accounts, start, end, part)


def _peak_rss_gb() -> tuple[float, float]:
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    c = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    scale = 1 if sys.platform == "darwin" else 1024    # bytes on macOS, KiB on Linux
    return r * scale / 1e9, c * scale / 1e9


@dataclass
class PanelSet:
    """The generated set as the replay needs it: the panel's accounts and the dates."""
    dataset_id: str
    manifest: dict
    types: list[str]
    panel: pd.DataFrame                # participant_id, persona, layout
    accounts: dict[str, Account]
    days: pd.DatetimeIndex             # the set's days
    dates: list[pd.Timestamp]          # the forecast dates replayed
    labels: pd.DataFrame               # the panel's scenario labels (truth)


def prepare(cfg: SynthConfig, panel_size: int = PANEL_SIZE, n_dates: int | None = None) -> PanelSet:
    """Generate the set, draw the panel and keep only the panel's rows and truth.

    The forecast dates are the batch report's (``origins`` over the set's days); with
    ``n_dates``, only the first N of them.
    """
    tables = generate(cfg)
    man = manifest(cfg, tables)
    types = income_types(cfg)
    panel = draw_panel(tables["accounts"], types, panel_size, cfg.seed)
    days = pd.date_range(cfg.start_date, periods=cfg.days, freq="D")
    keep = set(panel["participant_id"])
    tx = tables["transactions"][tables["transactions"]["account_id"].isin(keep)]
    ac = tables["accounts"][tables["accounts"]["account_id"].isin(keep)]
    bal = daily_balances(tx, ac, start=days[0], end=days[-1])
    opening = ac.set_index("account_id")["opening_balance"]
    by_acct = dict(tuple(tx.groupby("account_id", sort=True)))
    accounts = {r.participant_id: Account(r.participant_id, r.persona, r.layout,
                                          by_acct[r.participant_id].reset_index(drop=True),
                                          float(opening[r.participant_id]), bal[r.participant_id])
                for r in panel.itertuples()}
    labels = tables["labels_scenarios"]
    labels = labels[labels["account_id"].isin(keep)].reset_index(drop=True)
    dates = origins(bal)
    if n_dates is not None:
        dates = dates[:n_dates]
    return PanelSet(dataset_id(cfg), man, types, panel, accounts, days, dates, labels)


def run_pilot(cfg: SynthConfig, out: str | Path, panel_size: int = PANEL_SIZE, jobs: int = 1,
              n_dates: int | None = None, progress=print) -> dict:
    """Generate the set, draw the panel, replay it, score it and write the outputs."""
    t0 = time.perf_counter()
    timings: dict[str, float] = {}

    def lap(name, since):
        timings[name] = round(time.perf_counter() - since, 1)
        progress(f"{name}: {timings[name]:.1f} s")
        return time.perf_counter()

    did = dataset_id(cfg)
    root = Path(out) / did
    if root.exists() and any(root.iterdir()):
        raise SystemExit(f"{root} is not empty: a saved forecast is never overwritten, so give a new --out")
    t = time.perf_counter()
    ps = prepare(cfg, panel_size, n_dates)
    man, types, panel, accounts, days, dates = ps.manifest, ps.types, ps.panel, ps.accounts, ps.days, ps.dates
    root.mkdir(parents=True, exist_ok=True)
    copy_manifest(man, root)
    (root / "truth").mkdir()
    panel.to_csv(root / "truth" / "panel.csv", index=False)
    pd.DataFrame({p: a.balances for p, a in accounts.items()}).round(2).to_csv(
        root / "truth" / "balances.csv", date_format="%Y-%m-%d")
    ps.labels.to_csv(root / "truth" / "scenarios.csv", index=False, date_format="%Y-%m-%d")
    t = lap("generate the set and draw the panel", t)

    from ..forecast.reference import cached_dates, preload, reference_for
    ref = []
    if jobs > 1:
        missing = [d for d in dates if d not in cached_dates()]
        if missing:
            with ProcessPoolExecutor(max_workers=min(jobs, len(missing))) as ex:
                preload(ex.map(reference_for, missing))
        ref = [reference_for(d) for d in dates]
        t = lap("reference pool and calibration for each date", t)

    pids = list(panel["participant_id"])
    n_tasks = max(1, min(len(pids), jobs * 4)) if jobs > 1 else 1
    shares = [[accounts[p] for p in pids[k::n_tasks]] for k in range(n_tasks)]
    replay_work = [(s, str(root), did, man, dates) for s in shares if s]
    n_parts = min(len(dates), jobs) if jobs > 1 else 1
    plist = list(accounts.values())
    # The batch's last day is the last date's horizon, so it scores exactly the replay's dates.
    last = min(days[-1], dates[-1] + pd.Timedelta(days=14)) if dates else days[-1]
    batch_work = [(plist, days[0], last, (k, n_parts) if n_parts > 1 else None) for k in range(n_parts)]
    if jobs > 1:
        with ProcessPoolExecutor(max_workers=jobs, initializer=_preload, initargs=(ref,)) as ex:
            futs_b = [ex.submit(_batch_task, w) for w in batch_work]
            futs_r = [ex.submit(_replay_task, w) for w in replay_work]
            results = [f.result() for f in futs_r]
            batches = [f.result() for f in futs_b]
    else:
        results = [_replay_task(w) for w in replay_work]
        batches = [_batch_task(w) for w in batch_work]
    t = lap("replay and batch road", t)

    weeks = pd.DataFrame([w for r in results for w in r["weeks"]],
                         columns=["participant_id", "as_of", "layout", "exported", "imported", "balance_ok", "ran",
                                  "saved", "same_as_direct", "error", "stored_balance", "true_balance"])
    weeks = weeks.sort_values(["as_of", "participant_id"]).reset_index(drop=True)
    trips = {pid: tr for r in results for pid, tr in r["trips"].items()}
    trips = dict(sorted(trips.items()))
    batch = pd.concat([b for b in batches if not b.empty], ignore_index=True)
    batch = batch[batch["as_of"].isin(dates)].sort_values(["as_of", "account_id"]).reset_index(drop=True)

    saved = load_saved(root / "participants")
    checks, examples = run_checks(saved, weeks, trips, batch, did)
    scores = panel_scores(saved, {p: a.balances for p, a in accounts.items()})
    ids = reading_pack_ids(panel, types)
    (root / "pack").mkdir()
    (root / "pack" / "reading_pack.md").write_text(reading_pack(ids, panel, saved, accounts, did))
    t = lap("score from saved records and build the pack", t)

    total = round(time.perf_counter() - t0, 1)
    me, kids = _peak_rss_gb()
    summary = {
        "dataset_id": did, "reference_id": reference_id(), "config": asdict(cfg), "jobs": jobs,
        "panel": len(panel), "per_income_type": panel["persona"].value_counts().sort_index().to_dict(),
        "per_layout": panel["layout"].value_counts().sort_index().to_dict(),
        "forecast_dates": [str(d.date()) for d in dates], "participant_weeks": len(weeks),
        "checks": checks, "examples": examples, "panel_scores": scores, "reading_pack": ids,
        "timings_s": timings, "total_s": total, "peak_rss_gb": {"main": round(me, 2), "largest_worker": round(kids, 2)},
    }
    (root / "t5.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
    (root / "t5.md").write_text(t5_markdown(summary))
    progress(t5_markdown(summary))
    return summary


def t5_markdown(s: dict) -> str:
    lines = [f"# Pilot replay: T5a-T5e on dataset `{s['dataset_id']}`", "",
             SENTENCE.format(id=s["dataset_id"]), "",
             f"- Panel: {s['panel']} participants; per income type {s['per_income_type']}; per layout "
             f"{s['per_layout']}.",
             f"- Forecast dates: {len(s['forecast_dates'])} ({s['forecast_dates'][0]} to {s['forecast_dates'][-1]})"
             if s["forecast_dates"] else "- Forecast dates: none",
             f"- Participant-weeks: {s['participant_weeks']:,}. Reference population `{s['reference_id']}`.",
             f"- Time: {s['total_s']:.0f} s with --jobs {s['jobs']}; peak memory {s['peak_rss_gb']['main']} GB "
             f"(main process), {s['peak_rss_gb']['largest_worker']} GB (largest worker).", "",
             "| Test | Check | Passed | Of | Result | Note |", "|---|---|---:|---:|---|---|"]
    for r in s["checks"]:
        lines.append(f"| {r['test']} | {r['what']} | {r['passed']:,} | {r['total']:,} | {r['result']} | {r['note']} |")
    if s["panel_scores"]:
        p = s["panel_scores"]
        lines += ["", f"Panel scored from saved records at the one rule ({DEFAULT_THRESHOLD}): "
                      + (f"{p['caught']:.1%} of {p['shortfalls']} shortfalls caught 7 days ahead, "
                         if p["shortfalls"] else "no shortfalls within 7 days, ") +
                      f"{p['false_alarms_per_user_month']:.2f} false alarms per user per month over "
                      f"{p['user_weeks']:,} user-weeks, P10-P90 coverage {p['p10_p90_coverage']:.3f}. "
                      "Not gated: T1-T4 are scored on the whole set."]
    bad = {k: v for k, v in s["examples"].items() if v}
    if bad:
        lines += ["", "## Examples of failures", ""]
        for k, v in bad.items():
            lines += [f"- {k}: {x}" for x in v]
    lines += ["", "Timings (seconds): " + ", ".join(f"{k} {v}" for k, v in s["timings_s"].items()) + "."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> dict:
    p = argparse.ArgumentParser(description="Replay the synthetic pilot panel and run checks T5a-T5e.")
    p.add_argument("--config", default="ml/configs/synth_hard.yaml")
    p.add_argument("--seed", type=int, required=True, help="the set's seed (a development seed for rehearsals)")
    p.add_argument("--n-accounts", type=int, default=12000, help="accounts in the generated set")
    p.add_argument("--panel", type=int, default=PANEL_SIZE, help="participants: a multiple of the income types")
    p.add_argument("--dates", type=int, default=None, help="replay only the first N forecast dates (tests)")
    p.add_argument("--out", required=True, help="output folder, outside the repo")
    p.add_argument("--jobs", type=int, default=1)
    args = p.parse_args(argv)
    cfg = replace(SynthConfig.from_yaml(args.config), seed=args.seed, n_accounts=args.n_accounts)
    try:
        return run_pilot(cfg, args.out, args.panel, args.jobs, args.dates)
    except PanelError as e:
        raise SystemExit(str(e)) from None


if __name__ == "__main__":
    main()
