import pytest

from shortfall_demo import settings as st


@pytest.fixture
def railway(monkeypatch):
    for k in ("RAILWAY_ENVIRONMENT", "RAILWAY_ENVIRONMENT_NAME", "DEMO_PASSWORD", "SESSION_SECRET"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("RAILWAY_ENVIRONMENT", "production")
    return monkeypatch


def test_local_defaults_allowed_off_railway(monkeypatch):
    for k in ("RAILWAY_ENVIRONMENT", "RAILWAY_ENVIRONMENT_NAME", "DEMO_PASSWORD", "SESSION_SECRET"):
        monkeypatch.delenv(k, raising=False)
    s = st.get_settings()
    assert s.demo_password == "demo"


@pytest.mark.parametrize("pw,secret", [
    (None, None), ("demo", "x" * 40), ("s3cret-pass", "dev-only-not-secret"), ("s3cret-pass", "short"),
])
def test_railway_refuses_missing_or_default_secrets(railway, pw, secret):
    if pw is not None:
        railway.setenv("DEMO_PASSWORD", pw)
    if secret is not None:
        railway.setenv("SESSION_SECRET", secret)
    with pytest.raises(st.UnsafeSettings):
        st.get_settings()


def test_railway_accepts_real_secrets(railway):
    railway.setenv("DEMO_PASSWORD", "s3cret-pass")
    railway.setenv("SESSION_SECRET", "x" * 43)
    assert st.get_settings().demo_password == "s3cret-pass"


def test_postgres_url_normalized():
    assert st._normalize_db_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert st._normalize_db_url("postgresql://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
