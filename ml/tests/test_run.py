"""End to end: a synthetic account exported in Chase's layout -> importer -> forecast."""
import pandas as pd
import pytest

from shortfall_ml.data import daily_balances, validate_accounts, validate_transactions
from shortfall_ml.data.exporters import copy_manifest
from shortfall_ml.data.importers import main as import_main
from shortfall_ml.data.synth import manifest
from shortfall_ml.run import forecast_participant, main as run_main, render


def _chase_export(tx: pd.DataFrame, opening: float) -> str:
    """Write one account's history the way Chase does: newest first, running balance."""
    tx = tx.sort_values("date", kind="stable").reset_index(drop=True)
    bal = opening + tx["amount"].cumsum()
    lines = ["Details,Posting Date,Description,Amount,Type,Balance,Check or Slip #"]
    for (_, r), b in list(zip(tx.iterrows(), bal))[::-1]:
        kind = "CREDIT" if r.amount > 0 else "DEBIT"
        desc = r.description.replace('"', "'")
        lines.append(f'{kind},{r.date:%m/%d/%Y},"{desc}",{r.amount:.2f},ACH,{b:.2f},,')
    return "\n".join(lines) + "\n"


@pytest.fixture()
def imported(tmp_path, small_cfg, small_tables):
    acct = "acct_0003"
    t = validate_transactions(small_tables["transactions"])
    t = t[(t["account_id"] == acct) & (t["date"] < t["date"].min() + pd.Timedelta(days=90))]
    opening = float(small_tables["accounts"].set_index("account_id").loc[acct, "opening_balance"])
    export = tmp_path / "chase.csv"
    export.write_text(_chase_export(t, opening))
    copy_manifest(manifest(small_cfg, small_tables), tmp_path)   # the generator's id, beside the export
    import_main([str(export), "--participant", "p01", "--out", str(tmp_path / "participants")])
    return tmp_path / "participants", t, opening


def test_import_reproduces_the_balance_history(imported):
    root, original, opening = imported
    tx = validate_transactions(pd.read_csv(root / "p01" / "transactions.csv"))
    ac = validate_accounts(pd.read_csv(root / "p01" / "accounts.csv"))
    assert ac["opening_balance"].iloc[0] == pytest.approx(opening, abs=0.01)
    assert len(tx) == len(original)
    got = daily_balances(tx, ac)["p01"]
    want = daily_balances(original.assign(account_id="p01"),
                          validate_accounts(pd.DataFrame({"account_id": ["p01"], "opening_balance": [opening]})))["p01"]
    assert got.to_numpy() == pytest.approx(want.to_numpy(), abs=0.05)


def test_forecast_participant_end_to_end(imported, capsys):
    root, _, _ = imported
    f = forecast_participant(root / "p01")
    assert 85 <= f["history_days"] <= 90     # first to last transaction in the export
    assert len(f["streams"]) >= 3            # at least pay, rent and one more bill
    assert "Your money forecast for" in f["message"]
    text = render(f)
    assert "Detected" in text and "----- message -----" in text
    run_main(["--participant", "p01", "--data", str(root), "--save"])
    day = f["as_of"].date()       # no --as-of: named by the forecast date, never "latest"
    assert (root / "p01" / "forecasts" / f"{day}.txt").exists()
    assert (root / "p01" / "forecasts" / f"{day}.json").exists()
    assert not (root / "p01" / "forecasts" / "latest.txt").exists()
    assert "saved to" in capsys.readouterr().out


def test_short_history_reaches_the_message(imported):
    root, original, _ = imported
    as_of = original["date"].min() + pd.Timedelta(days=29)   # day 30, counting the first day
    f = forecast_participant(root / "p01", as_of=str(as_of.date()))
    assert f["history_days"] == 30
    assert "- I have 30 days of your history. I need about 60 to learn your bills and pay." in f["message"]
    assert "on track" not in f["message"]
    assert "WARNING: under 60 days of history" in render(f)


def test_run_explains_missing_import(tmp_path):
    with pytest.raises(SystemExit, match="no imported data"):
        run_main(["--participant", "p09", "--data", str(tmp_path)])
