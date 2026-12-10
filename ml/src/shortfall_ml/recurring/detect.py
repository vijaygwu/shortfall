"""Find recurring bills and paychecks, and project their next dates.

A stream is one (account, merchant, direction). It is recurring when the gaps between
its transactions match a cadence and its amounts are stable enough:

    cadence    period   gap tolerance   minimum occurrences
    weekly       7 d        +/- 1 d              3
    biweekly    14 d        +/- 2 d              3
    monthly     30 d        +/- 4 d              2

Amount stability is the coefficient of variation of the amounts: bills <= 0.25,
income <= 0.60 (hourly and gig pay varies a lot, but still arrives on schedule).

Only transactions up to ``as_of`` are used, so the detector can run inside a backtest
without seeing the future.
"""
from __future__ import annotations

import calendar
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Cadence:
    name: str
    period: int
    tolerance: int
    min_count: int


CADENCES = (
    Cadence("weekly", 7, 1, 3),
    Cadence("biweekly", 14, 2, 3),
    Cadence("monthly", 30, 4, 2),
)
MIN_REGULARITY = 0.75
MAX_CV = {"bill": 0.25, "income": 0.60}
# Bank fees follow shortfalls rather than a schedule; projecting them would be circular.
EXCLUDED_MERCHANTS = {"OVERDRAFT FEE", "NSF FEE", "RETURNED ITEM FEE", "MONTHLY SERVICE FEE"}

STREAM_COLUMNS = ["account_id", "merchant", "kind", "cadence", "period_days", "typical_amount",
                  "amount_sd", "n", "regularity", "last_date", "next_date"]


def _classify(gaps: np.ndarray, count: int) -> tuple[Cadence, float] | None:
    med = float(np.median(gaps))
    for c in CADENCES:
        if count >= c.min_count and abs(med - c.period) <= c.tolerance + (1 if c.name == "monthly" else 0):
            regular = float(np.mean(np.abs(gaps - c.period) <= c.tolerance))
            if regular >= MIN_REGULARITY:
                return c, regular
    return None


def _add_months(ts: pd.Timestamp, months: int, day: int) -> pd.Timestamp:
    y, m = ts.year + (ts.month - 1 + months) // 12, (ts.month - 1 + months) % 12 + 1
    return pd.Timestamp(y, m, min(day, calendar.monthrange(y, m)[1]))


def _next_after(last: pd.Timestamp, cadence: str, period: int, day_of_month: int) -> pd.Timestamp:
    if cadence == "monthly":
        return _add_months(last, 1, day_of_month)
    return last + pd.Timedelta(days=period)


def detect_recurring(txns: pd.DataFrame, as_of: pd.Timestamp | None = None) -> pd.DataFrame:
    """Detect recurring streams in ``txns`` (needs ``merchant``; see clean.add_merchant)."""
    if as_of is not None:
        txns = txns[txns["date"] <= pd.Timestamp(as_of)]
    if txns.empty:
        return pd.DataFrame(columns=STREAM_COLUMNS)
    txns = txns[~txns["merchant"].isin(EXCLUDED_MERCHANTS)]
    t = txns.assign(direction=np.where(txns["amount"] > 0, "income", "bill"))
    # One entry per stream per day (two same-day charges from one merchant count once).
    daily = t.groupby(["account_id", "merchant", "direction", "date"], sort=True)["amount"].sum().reset_index()

    rows = []
    for (acct, merchant, kind), g in daily.groupby(["account_id", "merchant", "direction"], sort=False):
        if len(g) < 2:
            continue
        dates = g["date"].to_numpy(dtype="datetime64[D]")
        gaps = np.diff(dates).astype(int)
        hit = _classify(gaps, len(g))
        if hit is None:
            continue
        cadence, regularity = hit
        amounts = g["amount"].to_numpy()
        mean_abs = float(np.mean(np.abs(amounts)))
        cv = float(np.std(np.abs(amounts)) / mean_abs) if mean_abs else np.inf
        if cv > MAX_CV[kind]:
            continue
        last = pd.Timestamp(g["date"].iloc[-1])
        day_of_month = int(pd.Series(g["date"]).dt.day.median())
        rows.append({
            "account_id": acct, "merchant": merchant, "kind": kind, "cadence": cadence.name,
            "period_days": cadence.period, "typical_amount": round(float(np.median(amounts)), 2),
            "amount_sd": round(float(np.std(amounts)), 2), "n": len(g), "regularity": round(regularity, 2),
            "last_date": last, "next_date": _next_after(last, cadence.name, cadence.period, day_of_month),
            "_dom": day_of_month,
        })
    out = pd.DataFrame(rows)
    if out.empty:
        return pd.DataFrame(columns=STREAM_COLUMNS)
    return out.sort_values(["account_id", "kind", "merchant"]).reset_index(drop=True)


def scheduled_flows(streams: pd.DataFrame, start: pd.Timestamp, horizon_days: int) -> pd.DataFrame:
    """Expected recurring transactions from ``start`` (inclusive) for ``horizon_days`` days.

    A payment that was due before ``start`` but is at most one tolerance late is assumed
    to still be coming, and lands on ``start``. Older misses are treated as skipped.

    A pay stream (kind ``income``) overdue by more than one period plus its tolerance has
    stopped: two paydays in a row have passed without it, as after a job loss. It is not
    scheduled at all (Stage A, step 8). Bills keep their schedule however late.
    Returns columns: account_id, date, amount, merchant, kind.
    """
    start = pd.Timestamp(start)
    end = start + pd.Timedelta(days=horizon_days - 1)
    tol = {c.name: c.tolerance for c in CADENCES}
    rows = []
    for s in streams.itertuples(index=False):
        dom = getattr(s, "_dom", None) or pd.Timestamp(s.last_date).day
        due = pd.Timestamp(s.next_date)
        if s.kind == "income" and (start - due).days > s.period_days + tol[s.cadence]:
            continue  # lost pay
        while due < start:
            if (start - due).days <= tol[s.cadence]:
                due = start
                break
            due = _next_after(due, s.cadence, s.period_days, dom)
        while due <= end:
            rows.append((s.account_id, due, s.typical_amount, s.merchant, s.kind))
            due = _next_after(due, s.cadence, s.period_days, dom)
    return pd.DataFrame(rows, columns=["account_id", "date", "amount", "merchant", "kind"])


def score_detection(streams: pd.DataFrame, txns_with_merchant: pd.DataFrame,
                    labels_txn: pd.DataFrame, labels_recurring: pd.DataFrame,
                    as_of: pd.Timestamp | None = None) -> dict:
    """Precision/recall of detected streams against the true labels (synthetic data only).

    A true stream counts as findable if it has enough occurrences by ``as_of`` for its
    cadence. A detected stream is correct if its (account, merchant, kind) matches a
    true stream; cadence accuracy is measured on correct matches.
    """
    t = txns_with_merchant.merge(labels_txn, on="txn_id")
    if as_of is not None:
        t = t[t["date"] <= pd.Timestamp(as_of)]
    t = t[t["recurring_id"] != ""]
    truth = (t.groupby("recurring_id")
              .agg(account_id=("account_id", "first"), merchant=("merchant", "first"), n=("date", "nunique"))
              .reset_index()
              .merge(labels_recurring[["recurring_id", "kind", "cadence"]], on="recurring_id"))
    min_count = {c.name: c.min_count for c in CADENCES}
    truth = truth[truth["n"] >= truth["cadence"].map(min_count)]

    key = ["account_id", "merchant", "kind"]
    matched = streams.merge(truth, on=key, how="inner", suffixes=("", "_true"))
    precision = len(matched) / len(streams) if len(streams) else float("nan")
    recall = matched["recurring_id"].nunique() / len(truth) if len(truth) else float("nan")
    cadence_acc = float((matched["cadence"] == matched["cadence_true"]).mean()) if len(matched) else float("nan")
    by_kind = {}
    for kind in ("income", "bill"):
        tk, sk = truth[truth["kind"] == kind], streams[streams["kind"] == kind]
        mk = matched[matched["kind"] == kind]
        by_kind[kind] = {
            "precision": len(mk) / len(sk) if len(sk) else float("nan"),
            "recall": mk["recurring_id"].nunique() / len(tk) if len(tk) else float("nan"),
        }
    return {"detected": len(streams), "true_findable": len(truth), "precision": precision,
            "recall": recall, "cadence_accuracy": cadence_acc, "by_kind": by_kind}
