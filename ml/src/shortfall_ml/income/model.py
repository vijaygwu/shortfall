"""Describe each account's income as a range, not a fixed paycheck."""
from __future__ import annotations

import numpy as np
import pandas as pd


def income_profile(txns: pd.DataFrame, streams: pd.DataFrame, as_of: pd.Timestamp,
                   weeks: int = 8) -> pd.DataFrame:
    """Weekly income summary per account over the last ``weeks`` weeks up to ``as_of``.

    Columns:
        weekly_mean, weekly_p10, weekly_p90   income per week ($)
        volatility                            coefficient of variation of income per two
                                              weeks (two-week periods, so a biweekly
                                              paycheck alone does not look volatile)
        recurring_share                       share of income from detected pay streams
        n_pay_streams                         detected recurring income streams
    """
    as_of = pd.Timestamp(as_of)
    start = as_of - pd.Timedelta(weeks=weeks) + pd.Timedelta(days=1)
    inc = txns[(txns["date"] >= start) & (txns["date"] <= as_of) & (txns["amount"] > 0)]
    week = ((inc["date"] - start).dt.days // 7).rename("week")
    # Every account with transactions gets a row, even with no income in the window.
    weekly = (inc.groupby([inc["account_id"], week])["amount"].sum()
                 .unstack("week").reindex(index=pd.Index(txns["account_id"].unique(), name="account_id"),
                                          columns=range(weeks)).fillna(0.0))

    pay = streams[streams["kind"] == "income"][["account_id", "merchant"]].assign(_pay=True)
    tagged = inc.merge(pay, on=["account_id", "merchant"], how="left")
    rec_share = (tagged.assign(rec=tagged["amount"].where(tagged["_pay"].notna(), 0.0))
                       .groupby("account_id")[["rec", "amount"]].sum())

    w = weekly.to_numpy()
    mean = w.mean(axis=1)
    fortnight = w[:, : weeks - weeks % 2].reshape(len(w), -1, 2).sum(axis=2)
    f_mean = fortnight.mean(axis=1)
    out = pd.DataFrame({
        "weekly_mean": mean.round(2),
        "weekly_p10": np.quantile(w, 0.1, axis=1).round(2),
        "weekly_p90": np.quantile(w, 0.9, axis=1).round(2),
        "volatility": np.divide(fortnight.std(axis=1), f_mean, out=np.full_like(f_mean, np.nan),
                                where=f_mean > 0).round(3),
    }, index=weekly.index)
    out["recurring_share"] = (rec_share["rec"] / rec_share["amount"]).reindex(out.index).round(3)
    out["n_pay_streams"] = pay.groupby("account_id").size().reindex(out.index).fillna(0).astype(int)
    return out
