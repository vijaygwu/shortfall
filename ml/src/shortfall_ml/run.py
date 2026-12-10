"""Forecast one imported synthetic account and print the weekly message.

    python -m shortfall_ml.run --participant p01 [--as-of 2026-12-08] [--threshold 0.5]

Reads data/participants/<id>/{transactions,accounts,dataset}.{csv,json} (written by
shortfall_ml.data.importers). Prints the dataset, what was detected, the 14-day range and
the message. ``--save`` also writes them to data/participants/<id>/forecasts/<date>.txt,
and the numbers to <date>.json (the forecast record), where <date> is the forecast date.
A saved forecast is never overwritten.

A folder with no dataset id (``dataset.json``) is not forecast: only data the generator
wrote is used (Stage A, step 4; decision 12).

All data is synthetic (docs/decisions/0003-synthetic-users-only.md). "Participant" in the
flag, the folder and the function names is the first plan's word for one imported
synthetic account; they are renamed only when Stage B reuses the code (CO-A3).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from .clean import add_merchant
from .data import daily_balances, load_accounts, load_transactions
from .data.importers import participant_dataset_id
from .data.synth import code_commit
from .forecast import simulate_forecast
from .forecast.reference import FORECAST_SEED, FORECAST_SIMS, reference_id, reference_pool, reference_scale
from .income import income_profile
from .messages import weekly_message
from .messages.weekly import SHORT_HISTORY_DAYS
from .recurring import detect_recurring, scheduled_flows
from .risk import DEFAULT_THRESHOLD, alerts

def forecast_participant(folder: str | Path, as_of: str | None = None, threshold: float = DEFAULT_THRESHOLD,
                         n_sims: int = FORECAST_SIMS, seed: int = FORECAST_SEED) -> dict:
    """One imported account's forecast. Given the same account and date, it equals the batch
    report's row: both pool over the one reference population (``forecast.reference``)
    and draw the same paths from the account's own streams."""
    folder = Path(folder)
    dataset = participant_dataset_id(folder)   # stops (ValueError) when it is missing
    txns = add_merchant(load_transactions(folder / "transactions.csv"))
    accounts = load_accounts(folder / "accounts.csv")
    acct = accounts["account_id"].iloc[0]
    first, last = txns["date"].min(), txns["date"].max()
    as_of = pd.Timestamp(as_of) if as_of else last
    if as_of < first:
        # Nothing to forecast from: say so, and write no message (Stage A, step 5).
        return {"account_id": acct, "as_of": as_of, "history_days": 0, "first_date": first,
                "dataset_id": dataset, "result": None, "message": None}
    txns = txns[txns["date"] <= as_of]
    balances = daily_balances(txns, accounts, end=as_of)
    streams = detect_recurring(txns)
    # One account is too few to pool over: shocks, income drops and range calibration
    # come from the reference population, worked out once per date.
    result = simulate_forecast(txns, balances, as_of, n_sims=n_sims, seed=seed, streams=streams,
                               pool=reference_pool(as_of), spread_scale=reference_scale(as_of))
    table = alerts(result, threshold=threshold)
    return {
        "account_id": acct, "as_of": as_of, "history_days": len(balances),
        "balance_today": float(balances[acct].iloc[-1]),
        "streams": streams[streams["account_id"] == acct],
        "income": income_profile(txns, streams, as_of, weeks=min(8, max(2, len(balances) // 7))).loc[acct],
        "result": result, "alert": table.loc[acct], "reference_id": reference_id(),
        "dataset_id": dataset, "threshold": threshold, "n_paths": n_sims,
        # History is counted from the first transaction's day to as_of, both included.
        "message": weekly_message(acct, result, table.loc[acct], streams, history_days=len(balances),
                                  balance_today=float(balances[acct].iloc[-1])),
    }


def dataset_line(f: dict) -> str:
    """The first line of every printed and saved forecast: the label travels with the text."""
    return f"Dataset {f['dataset_id']}: synthetic data, not a real person's account."


# The days from the forecast's first day in which ``weekly_message`` looks for pay (its default).
PAY_WINDOW_DAYS = 35


def quoted_flows(f: dict, min_bill: float = 50.0,
                 pay_lookahead_days: int = PAY_WINDOW_DAYS) -> tuple[list, list, list]:
    """The bills and the next pay the message quotes, chosen as ``weekly_message`` does,
    and every expected pay in the message's pay window, by date. A warning's "until <day>"
    is the first of these after the short day, so the record pins that day down."""
    dates = f["result"].dates   # f["streams"] holds this account's streams only
    upcoming = scheduled_flows(f["streams"], dates[0], len(dates))
    bills = upcoming[(upcoming["kind"] == "bill") & (upcoming["amount"] <= -min_bill)].sort_values("date")
    later = scheduled_flows(f["streams"], dates[0], pay_lookahead_days)
    pay = later[later["kind"] == "income"].sort_values("date")
    row = lambda r: {"merchant": r.merchant, "amount": round(float(r.amount), 2),  # noqa: E731
                     "date": str(pd.Timestamp(r.date).date())}
    every = [row(r) for r in pay.itertuples()]
    return [row(r) for r in bills.itertuples()], every[:1], every


def forecast_record(f: dict) -> dict:
    """What ``<date>.json`` holds: the numbers behind the saved message (Stage A, section 6).

    ``pay_expected`` (every expected pay in the ``pay_window_days`` from the first day,
    by date; ``pay_quoted`` is its first entry) was added after step 10
    (docs/plans/ml-until-dates.md). The record has no version field; keys are only ever
    added, so a reader of an older record treats a missing ``pay_expected`` as unknown."""
    acct, r, a = f["account_id"], f["result"], f["alert"]
    bills, pay, pay_expected = quoted_flows(f)
    return {
        "participant_id": acct,
        "forecast_date": str(f["as_of"].date()),
        "history_days": int(f["history_days"]),
        "balance_today": round(float(f["balance_today"]), 2),
        "days": [{"date": str(d.date()), "p10": round(float(r.p10.loc[acct, d]), 2),
                  "p50": round(float(r.p50.loc[acct, d]), 2), "p90": round(float(r.p90.loc[acct, d]), 2)}
                 for d in r.dates],
        "chance_short_7": float(r.prob_short_7.loc[acct]),
        "chance_short_14": float(r.prob_short_14.loc[acct]),
        "rule": {"threshold": float(f["threshold"]), "on": "chance_short_7"},
        "warned": bool(a["alert"]),
        "bills_quoted": bills,
        "pay_quoted": pay,
        "pay_window_days": PAY_WINDOW_DAYS,
        "pay_expected": pay_expected,
        "n_paths": int(f["n_paths"]),
        "commit": code_commit(),
        "dataset_id": f["dataset_id"],
        "reference_id": f["reference_id"],
    }


def save(f: dict, text: str, folder: Path) -> tuple[Path, Path]:
    """Write ``forecasts/<forecast date>.txt`` and ``.json``. Never overwrites a saved forecast."""
    dest = folder / "forecasts"
    dest.mkdir(exist_ok=True)
    day = f["as_of"].date()
    txt, rec = dest / f"{day}.txt", dest / f"{day}.json"
    there = [p for p in (txt, rec) if p.exists()]
    if there:
        raise FileExistsError(f"not saved: {there[0]} exists, and a saved forecast is never overwritten")
    record = json.dumps(forecast_record(f), indent=2) + "\n"
    with txt.open("x") as out:
        out.write(text + "\n")
    with rec.open("x") as out:
        out.write(record)
    return txt, rec


def no_history_text(f: dict) -> str:
    return (f"Participant {f['account_id']} - no forecast for {f['as_of'].date()}: there is no "
            f"history before this date. The first transaction is on {f['first_date'].date()}.")


def render(f: dict) -> str:
    acct, r = f["account_id"], f["result"]
    if r is None:
        return no_history_text(f)
    s = f["streams"]
    lines = [f"Participant {acct} - forecast as of {f['as_of'].date()} "
             f"({f['history_days']} days of history, balance ${f['balance_today']:,.2f})", ""]
    if f["history_days"] < SHORT_HISTORY_DAYS:
        lines += [f"WARNING: under {SHORT_HISTORY_DAYS} days of history; bills and pay may be missed.", ""]
    lines.append(f"Detected {len(s)} recurring items:")
    for row in s.sort_values(["kind", "typical_amount"]).itertuples():
        lines.append(f"  {row.kind:6s} {row.cadence:8s} {row.typical_amount:>10,.2f}  {row.merchant}  "
                     f"(next {pd.Timestamp(row.next_date).date()})")
    inc = f["income"]
    lines += ["", f"Income per week: about ${inc['weekly_mean']:,.0f} (range ${inc['weekly_p10']:,.0f}"
                  f"-${inc['weekly_p90']:,.0f}); {inc['recurring_share']:.0%} from regular pay.", ""]
    lines.append("Day         low (P10)   likely (P50)   high (P90)")
    for d in r.dates:
        lines.append(f"{d.strftime('%a %b %d')}  {r.p10.loc[acct, d]:>10,.0f}  {r.p50.loc[acct, d]:>12,.0f}"
                     f"  {r.p90.loc[acct, d]:>11,.0f}")
    lines += ["", f"Pooled over the reference population {f['reference_id']}.",
              "", "----- message -----", f["message"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Forecast one participant and print the weekly message.")
    p.add_argument("--participant", required=True)
    p.add_argument("--data", default="data/participants")
    p.add_argument("--as-of", default=None, help="forecast date (default: last transaction date)")
    p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    p.add_argument("--save", action="store_true", help="also write the output under the participant folder")
    args = p.parse_args(argv)
    folder = Path(args.data) / args.participant
    if not (folder / "transactions.csv").exists():
        raise SystemExit(f"no imported data in {folder}; run: python -m shortfall_ml.data.importers EXPORT.csv "
                         f"--participant {args.participant}")
    try:
        f = forecast_participant(folder, args.as_of, args.threshold)
    except ValueError as e:
        raise SystemExit(str(e)) from None
    out = dataset_line(f) + "\n" + render(f)
    print(out)
    if args.save and f["result"] is None:
        print("\nnothing saved: no forecast was made")
    elif args.save:
        try:
            txt, rec = save(f, out, folder)
        except FileExistsError as e:
            raise SystemExit(str(e)) from None
        print(f"\nsaved to {txt} and {rec.name}")


if __name__ == "__main__":
    main()
