"""Forecast one participant from their imported history and print the weekly message.

    python -m shortfall_ml.run --participant p01 [--as-of 2026-12-08] [--threshold 0.5]

Reads data/participants/<id>/{transactions,accounts}.csv (written by
shortfall_ml.data.importers). Prints what was detected, the 14-day range and the
message; ``--save`` also writes them to data/participants/<id>/forecasts/<date>.txt.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .clean import add_merchant
from .data import daily_balances, load_accounts, load_transactions
from .forecast import simulate_forecast
from .forecast.reference import reference_pool, reference_scale
from .income import income_profile
from .messages import weekly_message
from .recurring import detect_recurring
from .risk import DEFAULT_THRESHOLD, alerts

def forecast_participant(folder: str | Path, as_of: str | None = None, threshold: float = DEFAULT_THRESHOLD,
                         n_sims: int = 1000, seed: int = 0) -> dict:
    folder = Path(folder)
    txns = add_merchant(load_transactions(folder / "transactions.csv"))
    accounts = load_accounts(folder / "accounts.csv")
    acct = accounts["account_id"].iloc[0]
    # The reference covers this participant's own dates, as the batch report's covers its
    # set's: from the first to the last transaction on file, read only up to ``as_of``.
    first, last = txns["date"].min(), txns["date"].max()
    as_of = pd.Timestamp(as_of) if as_of else last
    if as_of < first:
        # Nothing to forecast from: say so, and write no message (Stage A, step 5).
        return {"account_id": acct, "as_of": as_of, "history_days": 0, "first_date": first,
                "result": None, "message": None}
    txns = txns[txns["date"] <= as_of]
    balances = daily_balances(txns, accounts, end=as_of)
    streams = detect_recurring(txns)
    # One account is too few to pool over: shocks, income drops and range calibration
    # come from the reference population, computed once per window and date.
    ref_end = max(last, as_of)
    result = simulate_forecast(txns, balances, as_of, n_sims=n_sims, seed=seed, streams=streams,
                               pool=reference_pool(first, ref_end, as_of),
                               spread_scale=reference_scale(first, ref_end, as_of))
    table = alerts(result, threshold=threshold)
    return {
        "account_id": acct, "as_of": as_of, "history_days": len(balances),
        "balance_today": float(balances[acct].iloc[-1]),
        "streams": streams[streams["account_id"] == acct],
        "income": income_profile(txns, streams, as_of, weeks=min(8, max(2, len(balances) // 7))).loc[acct],
        "result": result, "alert": table.loc[acct],
        "message": weekly_message(acct, result, table.loc[acct], streams),
    }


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
    if f["history_days"] < 60:
        lines += ["WARNING: under 60 days of history; bills and pay may be missed.", ""]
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
    lines += ["", "----- message -----", f["message"]]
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
    f = forecast_participant(folder, args.as_of, args.threshold)
    out = render(f)
    print(out)
    if args.save and f["result"] is None:
        print("\nnothing saved: no forecast was made")
    elif args.save:
        dest = folder / "forecasts"
        dest.mkdir(exist_ok=True)
        path = dest / f"{pd.Timestamp(args.as_of).date() if args.as_of else 'latest'}.txt"
        path.write_text(out + "\n")
        print(f"\nsaved to {path}")


if __name__ == "__main__":
    main()
