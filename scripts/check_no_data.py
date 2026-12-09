#!/usr/bin/env python3
"""Pre-commit guard: refuse to commit data files or things that look like account data.

Blocks:
  * data file extensions (.csv, .parquet, .xlsx, .ofx, .qfx) anywhere
  * anything under data/
  * long digit runs that look like bank account or card numbers (13-19 digits)
  * likely secrets (Plaid/aggregator keys, private keys)

Usage (pre-commit passes staged file names): check_no_data.py FILE [FILE ...]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

BLOCKED_EXTENSIONS = {".csv", ".parquet", ".xlsx", ".ofx", ".qfx"}
ACCOUNT_LIKE = re.compile(r"(?<![\w.])\d{13,19}(?![\w.])")
SECRET_LIKE = re.compile(
    r"(-----BEGIN [A-Z ]*PRIVATE KEY-----|access-(sandbox|development|production)-[0-9a-f-]{20,}"
    r"|PLAID_SECRET\s*=\s*\S+)"
)
# Files allowed to mention the patterns above (this guard and its tests).
ALLOWLIST = {"scripts/check_no_data.py", "ml/tests/test_check_no_data.py"}


def problems_for(path: str) -> list[str]:
    p = Path(path)
    found: list[str] = []
    if p.suffix.lower() in BLOCKED_EXTENSIONS:
        found.append(f"{path}: data file type {p.suffix} is never committed")
    if p.parts and p.parts[0] == "data":
        found.append(f"{path}: files under data/ are never committed")
    if path in ALLOWLIST or not p.is_file():
        return found
    try:
        text = p.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return found
    for lineno, line in enumerate(text.splitlines(), 1):
        if ACCOUNT_LIKE.search(line):
            found.append(f"{path}:{lineno}: looks like an account or card number")
        if SECRET_LIKE.search(line):
            found.append(f"{path}:{lineno}: looks like a secret or private key")
    return found


def main(argv: list[str]) -> int:
    all_problems = [msg for f in argv for msg in problems_for(f)]
    for msg in all_problems:
        print(msg, file=sys.stderr)
    if all_problems:
        print("\nCommit blocked: remove the data/secret above (see README, 'Data rules').", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
