import pytest

from shortfall_demo.db import create_all, get_engine


@pytest.fixture
def engine(tmp_path):
    e = get_engine(f"sqlite:///{tmp_path}/demo.db")
    create_all(e)
    return e
