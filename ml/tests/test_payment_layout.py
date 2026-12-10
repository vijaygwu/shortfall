"""Stage A step 6: the payment-app layout gives the same message as the other six.

One synthetic account is written in all 7 layouts (data/exporters.py), imported, and
forecast by run.py. The streams and the message must be the same for every layout. A
second test pins the merged refresh fix: a row that posts late is kept.
"""
import pandas as pd
import pytest

from shortfall_ml.clean import add_merchant
from shortfall_ml.clean.merchants import normalize
from shortfall_ml.data import validate_accounts, validate_transactions
from shortfall_ml.data.exporters import NEEDS_CURRENT_BALANCE, write_all, write_export
from shortfall_ml.data.importers import main as import_main, read_export, write_participant
from shortfall_ml.data.synth import SynthConfig, dataset_id, generate, manifest
from shortfall_ml.run import forecast_participant


CFG = SynthConfig(seed=29, n_accounts=12, days=150)


@pytest.fixture(scope="module")
def tables():
    t = generate(CFG)
    return validate_transactions(t["transactions"]), validate_accounts(t["accounts"])


def _import(e, root, pid):
    args = [str(e.path), "--participant", pid, "--out", str(root)]
    if e.layout in NEEDS_CURRENT_BALANCE:
        args += ["--current-balance", f"{e.current_balance:.2f}"]
    import_main(args)
    return root / pid


@pytest.mark.parametrize("acct", ["acct_0002", "acct_0005", "acct_0009"])
def test_one_account_gives_one_message_in_all_7_layouts(tables, tmp_path, acct, capsys):
    tx, ac = tables
    t = tx[tx["account_id"] == acct]
    opening = float(ac.set_index("account_id").loc[acct, "opening_balance"])
    exports = write_all(t, opening, tmp_path / "exports", name="p01", manifest=manifest(CFG, {}))
    out = {}
    for lay, e in exports.items():
        f = forecast_participant(_import(e, tmp_path / lay, "p01"))
        s = f["streams"]
        out[lay] = (f["message"], sorted(zip(s["merchant"], s["kind"], s["cadence"])))
    capsys.readouterr()
    first = out["L1"]
    for lay, got in out.items():
        assert got[1] == first[1], f"{lay} detects different streams"
        assert got[0] == first[0], f"{lay} gives a different message"


def test_payment_app_descriptions_clean_to_the_same_merchant(tables, tmp_path):
    tx, ac = tables
    acct = "acct_0003"
    t = tx[tx["account_id"] == acct]
    e = write_export(t, 0.0, "L6", tmp_path)
    got = read_export(e.path, "p01", current_balance=e.current_balance).transactions
    assert (got["description"] != t["description"].to_numpy()).all()   # rebuilt with the type
    assert [normalize(d) for d in got["description"]] == [normalize(d) for d in t["description"]]
    assert normalize("Card Purchase POS DEBIT THRIFTLEAF 29693") == normalize("POS DEBIT THRIFTLEAF 29693") == "THRIFTLEAF"


def test_a_row_that_posts_late_is_kept_on_refresh(tables, tmp_path):
    tx, ac = tables
    acct = "acct_0004"
    t = tx[tx["account_id"] == acct].reset_index(drop=True)
    opening = float(ac.set_index("account_id").loc[acct, "opening_balance"])
    first, cut = t["date"].min(), t["date"].min() + pd.Timedelta(days=60)
    # Week 1's export misses one purchase from inside its window: it had not posted yet.
    inside = t[(t["date"] > cut - pd.Timedelta(days=10)) & (t["date"] <= cut) & (t["amount"] < 0)]
    late = inside.index[0]
    week1 = write_export(t.drop(index=late), opening, "L1", tmp_path / "w1", first, cut)
    week2 = write_export(t, opening, "L1", tmp_path / "w2", first, cut + pd.Timedelta(days=7))
    folder = tmp_path / "p01"
    write_participant(read_export(week1.path, "p01"), folder, dataset_id(CFG))
    write_participant(read_export(week2.path, "p01"), folder, dataset_id(CFG))
    stored = validate_transactions(pd.read_csv(folder / "transactions.csv").drop(columns="txn_id"))
    want = t[t["date"] <= cut + pd.Timedelta(days=7)]
    assert len(stored) == len(want)                       # kept, and nothing counted twice
    row = t.loc[late]
    assert ((stored["date"] == row["date"]) & (stored["amount"].round(2) == round(row["amount"], 2))
            & (stored["description"] == row["description"])).sum() == \
           ((want["date"] == row["date"]) & (want["amount"].round(2) == round(row["amount"], 2))
            & (want["description"] == row["description"])).sum()
    assert stored["amount"].sum() == pytest.approx(want["amount"].sum(), abs=0.01)
