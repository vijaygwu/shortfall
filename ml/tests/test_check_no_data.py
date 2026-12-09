import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("check_no_data", ROOT / "scripts" / "check_no_data.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


def test_blocks_csv_and_data_folder(tmp_path):
    assert guard.problems_for("data/synthetic/transactions.csv")
    assert guard.problems_for("notes/export.csv")


def test_blocks_account_like_numbers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("leak.md").write_text("acct 4111111111111111 balance\n")
    assert guard.problems_for("leak.md")


def test_allows_normal_code(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("ok.py").write_text("PAYROLL_ID = 1234567  # short ids are fine\n")
    assert guard.problems_for("ok.py") == []
