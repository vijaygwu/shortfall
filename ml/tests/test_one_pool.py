"""Stage A step 9a: a saved run.py forecast equals the batch report's row (T5d's line).

60 synthetic accounts from the hard config (scenarios, late openers, held-out types),
each written to its own participant folder, forecast by run.py on 3 dates and compared
with the gate report's road: the same pool, calibration, paths and seed.
"""
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from shortfall_ml.clean import add_merchant
from shortfall_ml.data import daily_balances, daily_net_flow
from shortfall_ml.data.importers import write_dataset_id
from shortfall_ml.data.synth import SynthConfig, dataset_id, generate
from shortfall_ml.eval.backtest import origins, run_backtest
from shortfall_ml.forecast.reference import FORECAST_SEED, FORECAST_SIMS
from shortfall_ml import run

N_ACCOUNTS, SEED = 60, 21
PART = (2, 6)   # every 6th forecast date from the 3rd: 3 dates


@pytest.fixture(scope="module")
def both_roads(tmp_path_factory):
    cfg = replace(SynthConfig.from_yaml("ml/configs/synth_hard.yaml"), seed=SEED, n_accounts=N_ACCOUNTS)
    t = generate(cfg)
    tx = add_merchant(t["transactions"])
    bal = daily_balances(tx, t["accounts"], start=tx["date"].min(), end=tx["date"].max())
    net = daily_net_flow(tx, bal.index[0], bal.index[-1])[bal.columns]
    bt = run_backtest(tx, bal, net, methods=("simulation",), n_sims=FORECAST_SIMS, seed=FORECAST_SEED,
                      reference="shared", part=PART, chunk=25)
    root = tmp_path_factory.mktemp("participants")
    for a in t["accounts"]["account_id"]:
        (root / a).mkdir()
        t["transactions"][t["transactions"]["account_id"] == a].to_csv(root / a / "transactions.csv", index=False)
        t["accounts"][t["accounts"]["account_id"] == a].to_csv(root / a / "accounts.csv", index=False)
        write_dataset_id(root / a, dataset_id(cfg))
    return t, bal, bt, root


def test_the_dates_and_accounts_are_what_the_step_asks(both_roads):
    t, bal, bt, _ = both_roads
    assert bt["as_of"].nunique() == 3
    assert bt["account_id"].nunique() == N_ACCOUNTS
    late = t["labels_scenarios"].query("scenario == 'cold_start'")["account_id"]
    assert late.nunique() >= 5            # late openers are in it
    assert set(bt["as_of"]) <= set(origins(bal))


def test_run_record_equals_the_batch_row(both_roads):
    _, bal, bt, root = both_roads
    checked = 0
    for row in bt.itertuples(index=False):
        f = run.forecast_participant(root / row.account_id, as_of=str(row.as_of.date()))
        r, a = f["result"], row.account_id
        assert r.prob_short_7.loc[a] == row.prob_short_7
        assert r.prob_short_14.loc[a] == row.prob_short_14
        # The batch row keeps the error and coverage of its P10, P50 and P90: the same
        # numbers come out of run.py's range.
        actual = bal.loc[r.dates, a].to_numpy()
        p10, p50, p90 = (q.loc[a].to_numpy() for q in (r.p10, r.p50, r.p90))
        assert np.abs(p50 - actual).mean() == pytest.approx(row.mae, rel=0, abs=1e-9)
        assert ((actual >= p10) & (actual <= p90)).mean() == row.coverage
        checked += 1
    assert checked == len(bt) >= 150


def test_a_record_names_the_reference(both_roads):
    _, _, bt, root = both_roads
    row = bt.iloc[0]
    text = run.render(run.forecast_participant(root / row.account_id, as_of=str(row.as_of.date())))
    from shortfall_ml.forecast.reference import reference_id
    assert f"Pooled over the reference population {reference_id()}." in text
