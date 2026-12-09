import pytest

from shortfall_ml.data.synth import SynthConfig, generate


@pytest.fixture(scope="session")
def small_cfg() -> SynthConfig:
    return SynthConfig(seed=7, n_accounts=40, days=120)


@pytest.fixture(scope="session")
def small_tables(small_cfg):
    return generate(small_cfg)
