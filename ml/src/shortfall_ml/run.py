"""Forecast one participant from their imported history and print the weekly message.

    python -m shortfall_ml.run --participant p01 [--as-of 2026-12-08] [--threshold 0.5]

Reads data/participants/<id>/{transactions,accounts}.csv (written by
shortfall_ml.data.importers). Prints what was detected, the 14-day range and the
message; ``--save`` also writes them to data/participants/<id>/forecasts/<date>.txt.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
from pathlib import Path

import pandas as pd

from .clean import add_merchant
from .data import daily_balances, load_accounts, load_transactions
from .data.synth import SynthConfig, generate
from .forecast import fit_range_scale, simulate_forecast
from .income import income_profile
from .messages import weekly_message
from .recurring import detect_recurring
from .risk import DEFAULT_THRESHOLD, alerts

REFERENCE_ACCOUNTS = 300  # synthetic population for pooled shocks, income drops and calibration


@lru_cache(maxsize=8)
def reference_population(as_of: pd.Timestamp, n_accounts: int = REFERENCE_ACCOUNTS, seed: int = 42):
    """Synthetic accounts ending at ``as_of``: one account alone is too few to pool over.

    Cached per date, so a weekly run over many participants builds it once.
    """
    days = 180
    cfg = SynthConfig(seed=seed, n_accounts=n_accounts, days=days, spend_ratio_low=0.75, spend_ratio_high=1.02,
                      start_date=(as_of - pd.Timedelta(days=days - 1)).date().isoformat())
    t = generate(cfg)
    tx = add_merchant(t["transactions"])
    return tx, daily_balances(tx, t["accounts"], end=as_of)


@lru_cache(maxsize=8)
def _reference_scale(as_of: pd.Timestamp, seed: int):
    ref_tx, ref_bal = reference_population(as_of)
    return fit_range_scale(ref_tx, ref_bal, as_of, seed=seed)


def forecast_participant(folder: str | Path, as_of: str | None = None, threshold: float = DEFAULT_THRESHOLD,
                         n_sims: int = 1000, seed: int = 0) -> dict:
    folder = Path(folder)
    txns = add_merchant(load_transactions(folder / "transactions.csv"))
    accounts = load_accounts(folder / "accounts.csv")
    acct = accounts["account_id"].iloc[0]
    as_of = pd.Timestamp(as_of) if as_of else txns["date"].max()
    txns = txns[txns["date"] <= as_of]
    balances = daily_balances(txns, accounts, end=as_of)
    streams = detect_recurring(txns)
    ref_tx, ref_bal = reference_population(as_of)
    scale = _reference_scale(as_of, seed)
    result = simulate_forecast(txns, balances, as_of, n_sims=n_sims, seed=seed, streams=streams,
                               pool_txns=ref_tx, spread_scale=scale)
    table = alerts(result, threshold=threshold)
    return {
        "account_id": acct, "as_of": as_of, "history_days": len(balances),
        "balance_today": float(balances[acct].iloc[-1]),
        "streams": streams[streams["account_id"] == acct],
        "income": income_profile(txns, streams, as_of, weeks=min(8, max(2, len(balances) // 7))).loc[acct],
        "result": result, "alert": table.loc[acct],
        "message": weekly_message(acct, result, table.loc[acct], streams),
    }


def render(f: dict) -> str:
    acct, r = f["account_id"], f["result"]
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
    out = render(forecast_participant(folder, args.as_of, args.threshold))
    print(out)
    if args.save:
        dest = folder / "forecasts"
        dest.mkdir(exist_ok=True)
        path = dest / f"{pd.Timestamp(args.as_of).date() if args.as_of else 'latest'}.txt"
        path.write_text(out + "\n")
        print(f"\nsaved to {path}")


if __name__ == "__main__":
    main()
