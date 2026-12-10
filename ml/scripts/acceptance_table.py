"""Table A: the gate report on the eight development seeds, by the recipe in the Stage A plan (7.3).

Synthetic data only. The hard config with seeds 1207 and 11-17, 500 accounts each; the
shared alert threshold; pooled statistics and range calibration from the one reference
population (ml/configs/synth_reference.yaml), as in run.py; the simulation at run.py's
1,000 paths; intervals from 2,000 resamples of accounts.

Run from the repo root:
    python ml/scripts/acceptance_table.py --jobs 8 --out table_a.md
    python ml/scripts/acceptance_table.py --jobs 8 --held-out    # adds Table B (7.5: only after a step is accepted)

Any other argument is passed to ``shortfall_ml.eval.scenarios``.
"""
from __future__ import annotations

import sys

from shortfall_ml.eval.scenarios import main as scenarios_main
from shortfall_ml.risk import DEFAULT_THRESHOLD

CONFIG = "ml/configs/synth_hard.yaml"
DEVELOPMENT_SEEDS = (1207, 11, 12, 13, 14, 15, 16, 17)


def args_for(extra: list[str]) -> list[str]:
    seeds = [a for s in DEVELOPMENT_SEEDS for a in ("--seed", str(s))]
    return ["--config", CONFIG, *seeds, "--threshold", str(DEFAULT_THRESHOLD), *extra]


def main(argv: list[str] | None = None) -> str:
    return scenarios_main(args_for(sys.argv[1:] if argv is None else argv))


if __name__ == "__main__":
    main()
