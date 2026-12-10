"""Stage A step 4: the forecast record, and the dataset id travelling with the data.

One synthetic account goes generator -> export writer (with the manifest) -> importer ->
``run.py --save``. The id must reach the saved text and the JSON record, a saved forecast
is never overwritten, and data with no dataset id is neither imported nor forecast
(decision 12). All data is synthetic.
"""
import json

import pandas as pd
import pytest

from shortfall_ml import run
from shortfall_ml.data import validate_accounts, validate_transactions
from shortfall_ml.data.exporters import copy_manifest, write_export
from shortfall_ml.data.importers import DATASET_FILE, MissingDatasetId, main as import_main, participant_dataset_id
from shortfall_ml.data.synth import SynthConfig, dataset_id, generate, manifest
from shortfall_ml.forecast.reference import FORECAST_SIMS, reference_id
from shortfall_ml.risk import DEFAULT_THRESHOLD

CFG = SynthConfig(seed=31, n_accounts=6, days=150)
ACCT = "acct_0002"


@pytest.fixture(scope="module")
def tables():
    t = generate(CFG)
    return t, validate_transactions(t["transactions"]), validate_accounts(t["accounts"])


@pytest.fixture(scope="module")
def saved(tables, tmp_path_factory):
    """Export with the manifest, import, and save one forecast on a set date."""
    t, tx, ac = tables
    tmp = tmp_path_factory.mktemp("record")
    mine = tx[tx["account_id"] == ACCT]
    opening = float(ac.set_index("account_id").loc[ACCT, "opening_balance"])
    e = write_export(mine, opening, "L1", tmp / "exports", name="p01", manifest=manifest(CFG, t))
    root = tmp / "participants"
    import_main([str(e.path), "--participant", "p01", "--out", str(root)])
    as_of = str((mine["date"].max() - pd.Timedelta(days=20)).date())
    run.main(["--participant", "p01", "--data", str(root), "--as-of", as_of, "--save"])
    return e, root, as_of


def test_the_id_travels_from_export_through_import_to_the_record(saved):
    e, root, as_of = saved
    want = dataset_id(CFG)
    assert json.loads((e.path.parent / "manifest.json").read_text())["dataset_id"] == want
    assert json.loads((root / "p01" / DATASET_FILE).read_text()) == {"dataset_id": want}
    assert participant_dataset_id(root / "p01") == want
    record = json.loads((root / "p01" / "forecasts" / f"{as_of}.json").read_text())
    assert record["dataset_id"] == want
    assert record["reference_id"] == reference_id()


def test_the_record_holds_the_forecast_numbers(saved):
    _, root, as_of = saved
    record = json.loads((root / "p01" / "forecasts" / f"{as_of}.json").read_text())
    f = run.forecast_participant(root / "p01", as_of)       # the same forecast, made again
    r, acct = f["result"], "p01"
    assert set(record) == {"participant_id", "forecast_date", "history_days", "balance_today", "days",
                           "chance_short_7", "chance_short_14", "rule", "warned", "bills_quoted",
                           "pay_quoted", "pay_window_days", "pay_expected", "n_paths", "commit",
                           "dataset_id", "reference_id"}
    assert record["participant_id"] == acct and record["forecast_date"] == as_of
    assert record["history_days"] == f["history_days"] > 60
    assert record["balance_today"] == pytest.approx(f["balance_today"], abs=0.005)
    assert [d["date"] for d in record["days"]] == [str(d.date()) for d in r.dates] and len(r.dates) == 14
    for day, d in zip(record["days"], r.dates):
        assert day["p10"] == pytest.approx(r.p10.loc[acct, d], abs=0.005)
        assert day["p50"] == pytest.approx(r.p50.loc[acct, d], abs=0.005)
        assert day["p90"] == pytest.approx(r.p90.loc[acct, d], abs=0.005)
        assert day["p10"] <= day["p50"] <= day["p90"]
    assert record["chance_short_7"] == r.prob_short_7.loc[acct]
    assert record["chance_short_14"] == r.prob_short_14.loc[acct]
    assert record["rule"] == {"threshold": DEFAULT_THRESHOLD, "on": "chance_short_7"}
    assert record["warned"] == bool(f["alert"]["alert"])
    assert record["warned"] == (record["chance_short_7"] >= DEFAULT_THRESHOLD)
    assert record["warned"] == ("Heads up" in f["message"])
    assert record["n_paths"] == FORECAST_SIMS
    assert isinstance(record["commit"], str) and record["commit"]


def test_the_bills_and_pay_in_the_record_are_the_ones_the_message_quotes(saved):
    _, root, as_of = saved
    record = json.loads((root / "p01" / "forecasts" / f"{as_of}.json").read_text())
    message = (root / "p01" / "forecasts" / f"{as_of}.txt").read_text().split("----- message -----")[1]
    assert record["pay_quoted"] and record["bills_quoted"]
    for b in record["bills_quoted"]:
        assert b["amount"] < 0
        assert f"{b['merchant'].title()} ${-b['amount']:,.0f}" in message
    assert len(record["pay_quoted"]) == 1
    p = record["pay_quoted"][0]
    assert f"about ${p['amount']:,.0f} from {p['merchant'].title()}" in message


def test_the_record_holds_every_expected_pay_in_the_message_window(saved):
    """The pay a warning's "until <day>" is picked from (ml-until-dates.md)."""
    _, root, as_of = saved
    record = json.loads((root / "p01" / "forecasts" / f"{as_of}.json").read_text())
    f = run.forecast_participant(root / "p01", as_of)
    start = f["result"].dates[0]
    want = run.scheduled_flows(f["streams"], start, run.PAY_WINDOW_DAYS)
    want = want[want["kind"] == "income"].sort_values("date")
    assert record["pay_window_days"] == run.PAY_WINDOW_DAYS == 35
    assert [p["date"] for p in record["pay_expected"]] == [str(d.date()) for d in want["date"]]
    assert len(record["pay_expected"]) >= 2                        # this account's pay recurs in 35 days
    assert record["pay_expected"][:1] == record["pay_quoted"]
    last = start + pd.Timedelta(days=run.PAY_WINDOW_DAYS - 1)
    assert all(str(start.date()) <= p["date"] <= str(last.date()) for p in record["pay_expected"])


def test_the_saved_text_and_the_printout_start_with_the_dataset(saved, capsys):
    _, root, as_of = saved
    line = f"Dataset {dataset_id(CFG)}: synthetic data, not a real person's account."
    text = (root / "p01" / "forecasts" / f"{as_of}.txt").read_text()
    assert text.splitlines()[0] == line
    run.main(["--participant", "p01", "--data", str(root), "--as-of", as_of])     # no --save
    assert capsys.readouterr().out.splitlines()[0] == line


def test_a_saved_forecast_is_never_overwritten(saved, capsys):
    _, root, as_of = saved
    folder = root / "p01" / "forecasts"
    before = {p.name: p.read_bytes() for p in folder.iterdir()}
    with pytest.raises(SystemExit, match="never overwritten"):
        run.main(["--participant", "p01", "--data", str(root), "--as-of", as_of, "--save",
                  "--threshold", "0.5"])
    assert {p.name: p.read_bytes() for p in folder.iterdir()} == before
    # Only the .json left behind still blocks a save on that date.
    (folder / f"{as_of}.txt").rename(folder / "moved.txt")
    with pytest.raises(SystemExit, match="never overwritten"):
        run.main(["--participant", "p01", "--data", str(root), "--as-of", as_of, "--save"])
    assert not (folder / f"{as_of}.txt").exists()
    (folder / "moved.txt").rename(folder / f"{as_of}.txt")
    capsys.readouterr()


def test_the_importer_stops_on_an_export_with_no_dataset_id(tables, tmp_path):
    _, tx, ac = tables
    mine = tx[tx["account_id"] == ACCT]
    e = write_export(mine, 0.0, "L1", tmp_path / "exports")          # no manifest beside it
    with pytest.raises(SystemExit, match="no dataset id"):
        import_main([str(e.path), "--participant", "p02", "--out", str(tmp_path / "participants")])
    assert not (tmp_path / "participants").exists()                  # nothing was written
    # A manifest without a valid id is no better.
    (e.path.parent / "manifest.json").write_text(json.dumps({"dataset_id": ""}))
    with pytest.raises(SystemExit, match="no dataset id"):
        import_main([str(e.path), "--participant", "p02", "--out", str(tmp_path / "participants")])
    assert not (tmp_path / "participants").exists()


def test_run_stops_on_a_folder_with_no_dataset_id(saved, tmp_path):
    _, root, as_of = saved
    folder = tmp_path / "p03"
    folder.mkdir()
    for name in ("transactions.csv", "accounts.csv"):                # the data, without its id
        (folder / name).write_bytes((root / "p01" / name).read_bytes())
    with pytest.raises(SystemExit, match="no dataset id"):
        run.main(["--participant", "p03", "--data", str(tmp_path), "--save"])
    with pytest.raises(MissingDatasetId):
        run.forecast_participant(folder)
    assert not (folder / "forecasts").exists()


def test_one_folder_holds_one_dataset(tables, tmp_path):
    t, tx, ac = tables
    mine = tx[tx["account_id"] == ACCT]
    other = SynthConfig(seed=32, n_accounts=6, days=150)
    with pytest.raises(ValueError, match="its own folder"):
        write_export(mine, 0.0, "L1", tmp_path / "x", manifest=manifest(CFG, t))
        copy_manifest(manifest(other, {}), tmp_path / "x")
    a = write_export(mine, 0.0, "L1", tmp_path / "a", manifest=manifest(CFG, t))
    b = write_export(mine, 0.0, "L2", tmp_path / "b", manifest=manifest(other, {}))
    root = tmp_path / "participants"
    import_main([str(a.path), "--participant", "p04", "--out", str(root)])
    with pytest.raises(SystemExit, match="holds dataset"):
        import_main([str(b.path), "--participant", "p04", "--out", str(root)])
    assert participant_dataset_id(root / "p04") == dataset_id(CFG)


def test_write_export_without_a_manifest_still_writes_only_the_csv(tables, tmp_path):
    _, tx, _ = tables
    e = write_export(tx[tx["account_id"] == ACCT], 0.0, "L7", tmp_path)
    assert [p.name for p in tmp_path.iterdir()] == [e.path.name]
