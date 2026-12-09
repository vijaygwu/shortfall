import os

import pytest

from shortfall_demo.db import create_all, drop_all, get_engine
from shortfall_demo.settings import _normalize_db_url


@pytest.fixture
def engine(tmp_path):
    """SQLite by default; set TEST_DATABASE_URL to run the same tests on Postgres.

    The Postgres database is wiped before and after each test, so point it at a
    throwaway database only (CI's service container, or compose's local one).
    """
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        e = get_engine(_normalize_db_url(url))
        drop_all(e)
    else:
        e = get_engine(f"sqlite:///{tmp_path}/demo.db")
    create_all(e)
    yield e
    if url:
        drop_all(e)
    e.dispose()
