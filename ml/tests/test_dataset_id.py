"""Dataset ids, manifests, and the guard: generated data never changes without a version bump.

If this fails after a generator change, the data changed. Bump GENERATOR_VERSION in
data/synth.py under the rule in cross-ml-platform.md (ML-S13), then add the new
checksums printed by the failure to data_checksums.json. Never edit an existing entry.
"""
import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pytest

from shortfall_ml.data import synth
from shortfall_ml.data.synth import GENERATOR_VERSION, SynthConfig, config_hash, dataset_id, generate

HERE = Path(__file__).resolve().parent
CONFIGS = HERE.parents[0] / "configs"
CHECKSUMS = json.loads((HERE / "data_checksums.json").read_text())
GUARD_SETS = {"standard": "synth.yaml", "hard": "synth_hard.yaml"}


def _checksum(cfg: SynthConfig) -> str:
    h = hashlib.sha256()
    for name, df in sorted(generate(cfg).items()):
        h.update(name.encode())
        h.update(df.to_csv(index=False, date_format="%Y-%m-%d").encode())
    return h.hexdigest()


@pytest.mark.parametrize("key", sorted(GUARD_SETS))
def test_generated_data_matches_the_version(key):
    cfg = replace(SynthConfig.from_yaml(CONFIGS / GUARD_SETS[key]), n_accounts=30)
    got = _checksum(cfg)
    known = CHECKSUMS.get(GENERATOR_VERSION, {})
    assert known.get(key) == got, (
        f"generated data ({key}, 30 accounts) changed under version {GENERATOR_VERSION}: checksum {got}. "
        "Bump GENERATOR_VERSION and add the new checksums (see this file's docstring).")


def test_each_version_has_one_set_of_checksums():
    assert len(set(json.dumps(v, sort_keys=True) for v in CHECKSUMS.values())) == len(CHECKSUMS)


def test_dataset_id_format_and_sensitivity():
    cfg = SynthConfig(seed=7, n_accounts=40)
    assert dataset_id(cfg) == f"gen{GENERATOR_VERSION}-{config_hash(cfg)}-s7"
    assert len(config_hash(cfg)) == 8
    assert config_hash(cfg) == config_hash(SynthConfig(seed=7, n_accounts=40))
    for change in ({"n_accounts": 41}, {"seed": 8}, {"scenarios": {"cold_start": 0.1}}, {"days": 179}):
        assert config_hash(replace(cfg, **change)) != config_hash(cfg)


def test_manifest_is_written_beside_the_data(tmp_path):
    cfg = SynthConfig(seed=7, n_accounts=5, days=30)
    tables = generate(cfg)
    synth.write(tables, tmp_path, cfg)
    m = json.loads((tmp_path / "manifest.json").read_text())
    assert m["dataset_id"] == dataset_id(cfg) and m["generator_version"] == GENERATOR_VERSION
    assert m["seed"] == 7 and m["config"]["n_accounts"] == 5
    assert m["rows"]["transactions"] == len(tables["transactions"])
    assert SynthConfig(**m["config"]) == cfg  # enough to regenerate


# The first word of every merchant key the generator can produce. Every company and brand
# name in it is invented (CO-A6, finding 1); the rest are plain words. A new name in the
# generator fails here until it is added, so each one is checked before it ships.
KNOWN_FIRST_WORDS = {
    "ACME", "ATM", "BASKETRUN", "BAZAARLY", "BEANLOFT", "BOARDWALK", "BRIGHT", "BRIGHTLANE", "CEDARLINK",
    "CITY", "CONTOSO", "CORNER", "DENTAL", "ER", "FOURFOLD", "FRESHMART", "GEARHOUSE", "GLOBEX", "GRANARY",
    "GREENSCAPE", "HARBOR", "HARBORSHIELD", "HARVEST", "HEARTWOOD", "HOLLOWAY", "INITECH", "IRONPINE",
    "KESTREL", "KETTLE", "LABMARK", "LAKESIDE", "LANTERN", "LARKSPUR", "LOOP", "LUNA", "MAPLE", "METRO",
    "MILEPOST", "MOBILE", "NICKEL", "NIGHTOWL", "NIMBUSVAULT", "NORTHWIND", "OAK", "OVERDRAFT", "PARKVIEW",
    "PATTY", "PEBBLEPAY", "PEBBLETON", "PEERWIRE", "PINE", "PLATEDROP", "QUILLPAY", "REELHAVEN",
    "REELHAVEN.COM", "RENT",
    "RIDEHOP", "RIVERSIDE", "STONEBRIDGE", "SUMMITVALE", "SUNRISE", "TALLGRASS", "TALLYLATER", "THE",
    "THRIFTLEAF", "TIDEWAVE", "TOWING", "TRUEWIND", "TUNEMEADOW", "UNION", "URGENT", "VALLEY", "VALLEYGRID",
    "VET", "WHEELMATE", "WRENCHWORKS",
}


@pytest.mark.parametrize("key, n_merchants", [("standard", 69), ("hard", 90)])
def test_generated_descriptions_clean_to_known_invented_merchants(key, n_merchants):
    """1.3.0 renamed every real name; cleaning still gives one key per merchant, as many as before."""
    from shortfall_ml.clean import add_merchant
    t = generate(replace(SynthConfig.from_yaml(CONFIGS / GUARD_SETS[key]), n_accounts=200))
    tx = add_merchant(t["transactions"]).merge(t["labels_transactions"], on="txn_id")
    merchants = set(tx["merchant"])
    assert len(merchants) == n_merchants and "UNKNOWN" not in merchants
    assert not any(ch.isdigit() for m in merchants for ch in m)   # store numbers and references are gone
    assert {m.split()[0] for m in merchants} <= KNOWN_FIRST_WORDS
    assert {n.split()[0] for n in t["labels_recurring"]["name"]} <= KNOWN_FIRST_WORDS
    assert (tx[tx["recurring_id"] != ""].groupby("recurring_id")["merchant"].nunique() == 1).all()
