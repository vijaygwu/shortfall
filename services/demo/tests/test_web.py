import datetime as dt
import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert

from shortfall_demo import db
from shortfall_demo.settings import Settings
from shortfall_demo.web.app import BANNER, create_app
from shortfall_demo.web.chart import chart_summary, forecast_svg
from shortfall_demo.web.text import shortfall_sentence

TODAY = dt.date(2026, 3, 10)
PASSWORD = "correct horse"
MESSAGE = "Heads up: you may be about $42.00 short around Thu Mar 12. <b>not bold</b>"


def _settings():
    return Settings(database_url="sqlite://", demo_password=PASSWORD, session_secret="test-secret",
                    n_customers=2, future_days=30, history_days=60)


def seed(engine):
    with engine.begin() as c:
        c.execute(insert(db.demo_clock).values(id=1, today=TODAY, first_day=TODAY - dt.timedelta(days=60),
                                               last_day=TODAY + dt.timedelta(days=30)))
        c.execute(insert(db.customers), [
            dict(id="c001", display_name="Rowan Example", persona="gig", opening_balance=300.0),
            dict(id="c002", display_name="Avery Sample", persona="salaried", opening_balance=2000.0),
        ])
        tx = []
        for i in range(40):
            d = TODAY - dt.timedelta(days=39 - i)
            tx.append(dict(customer_id="c001", date=d, amount=-12.5, description=f"COFFEE {i}", merchant="corner cafe"))
        tx.append(dict(customer_id="c001", date=TODAY - dt.timedelta(days=3), amount=410.0,
                       description="RIDE APP PAYOUT", merchant="ride app"))
        tx.append(dict(customer_id="c001", date=TODAY + dt.timedelta(days=2), amount=-999.0,
                       description="FUTURE RENT SECRET", merchant="future landlord"))
        tx.append(dict(customer_id="c002", date=TODAY - dt.timedelta(days=1), amount=-50.0,
                       description="GROCERIES", merchant="grocer"))
        c.execute(insert(db.transactions), tx)
        c.execute(insert(db.forecasts), [
            dict(customer_id="c001", as_of=TODAY, date=TODAY + dt.timedelta(days=k),
                 p10=150.0 - 30 * k, p50=220.0 - 15 * k, p90=300.0 - 5 * k)
            for k in range(1, 15)
        ])
        c.execute(insert(db.alerts), [
            # 0.12 over 7 days is above the 0.10 rule: a 7-day alert (decision 3b).
            dict(customer_id="c001", as_of=TODAY, prob_short_7=0.12, prob_short_14=0.34, alert=True,
                 alert_14=True, low_point_p50=10.0, low_point_p10=-270.0,
                 low_date=TODAY + dt.timedelta(days=14), message=MESSAGE),
            dict(customer_id="c002", as_of=TODAY, prob_short_7=0.0, prob_short_14=0.01, alert=False,
                 alert_14=False, low_point_p50=1900.0, low_point_p10=1700.0,
                 low_date=TODAY + dt.timedelta(days=5), message="All good."),
        ])
        c.execute(insert(db.recurring), [
            dict(customer_id="c001", as_of=TODAY, merchant="ride app", kind="income", cadence="weekly",
                 typical_amount=400.0, next_date=TODAY + dt.timedelta(days=4)),
            dict(customer_id="c001", as_of=TODAY, merchant="phone co", kind="bill", cadence="monthly",
                 typical_amount=-65.0, next_date=TODAY + dt.timedelta(days=6)),
        ])
        c.execute(insert(db.model_metrics), [
            dict(model="simulate", metric="mae", value=123.4),
            dict(model="simulate", metric="recall_7", value=0.71),
            dict(model="ets", metric="mae", value=150.0),
            dict(model="baseline", metric="n_shortfalls", value=37),
            dict(model="baseline", metric="custom_thing", value=1.5),
        ])


@pytest.fixture
def make_client(engine):
    def _make(seeded=True):
        if seeded:
            seed(engine)
        app = create_app(settings=_settings(), engine=engine, https_only=False)
        return TestClient(app)
    return _make


@pytest.fixture
def client(make_client):
    return make_client()


def login(client, password=PASSWORD, next="/"):
    return client.post("/login", data={"password": password, "next": next}, follow_redirects=False)


@pytest.fixture
def authed(client):
    assert login(client).status_code == 303
    return client


# ---- auth ---------------------------------------------------------------------------

@pytest.mark.parametrize("path", ["/", "/c/c001", "/ops"])
def test_pages_require_login(client, path):
    r = client.get(path, follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"].startswith("/login")


def test_redirect_keeps_next_and_login_returns_there(client):
    r = client.get("/c/c001", follow_redirects=False)
    assert r.headers["location"] == "/login?next=/c/c001"
    r = login(client, next="/c/c001")
    assert r.status_code == 303 and r.headers["location"] == "/c/c001"


def test_login_page_has_banner(client):
    r = client.get("/login")
    assert r.status_code == 200
    assert BANNER in r.text
    assert 'type="password"' in r.text


def test_wrong_password(client):
    r = login(client, password="nope")
    assert r.status_code == 401
    assert "That password didn" in r.text
    assert client.get("/", follow_redirects=False).status_code == 303


def test_right_password_then_logout(client):
    r = login(client)
    assert r.status_code == 303 and r.headers["location"] == "/"
    assert client.get("/").status_code == 200
    client.post("/logout", follow_redirects=False)
    assert client.get("/", follow_redirects=False).status_code == 303


def test_open_redirect_blocked(client):
    r = login(client, next="//evil.example/x")
    assert r.headers["location"] == "/"


def test_rate_limit_after_failures(client):
    for _ in range(5):
        assert login(client, password="bad").status_code == 401
    r = login(client)  # even the right password is refused while blocked
    assert r.status_code == 429
    assert "Too many tries" in r.text


# ---- pages --------------------------------------------------------------------------

def test_picker_lists_customers(authed):
    r = authed.get("/")
    assert r.status_code == 200
    assert BANNER in r.text
    assert "Rowan Example" in r.text and "Avery Sample" in r.text
    assert "Gig worker" in r.text
    assert "Tue Mar 10" in r.text  # demo today
    # c001 has an active 14-day alert -> exactly one badge
    assert r.text.count('class="badge"') == 1
    # balance excludes the future transaction: 300 - 40*12.5 + 410 = 210
    assert "$210.00" in r.text


def test_customer_page(authed):
    r = authed.get("/c/c001")
    assert r.status_code == 200
    html = r.text
    assert BANNER in html
    assert "$210.00" in html
    # stored message, escaped
    assert "about $42.00 short around Thu Mar 12" in html
    assert "&lt;b&gt;not bold&lt;/b&gt;" in html and "<b>not bold</b>" not in html
    # plain-language odds
    assert "About a 1 in 3 chance of dropping below $0 in the next 2 weeks" in html
    assert "in the next 7 days" in html
    # chart
    assert "<svg" in html and 'role="img"' in html and "<title" in html
    assert 'class="chart-band"' in html and 'class="chart-p50"' in html
    # upcoming streams and recent transactions
    assert "Ride App" in html and "Phone Co" in html and "$65.00" in html
    assert "RIDE APP PAYOUT" in html or "ride app" in html


def test_no_future_transactions(authed):
    html = authed.get("/c/c001").text
    assert "FUTURE RENT SECRET" not in html
    assert "future landlord" not in html.lower()
    assert "999" not in html


def test_unknown_customer_404(authed):
    r = authed.get("/c/nobody")
    assert r.status_code == 404
    assert BANNER in r.text


def test_ops(authed):
    r = authed.get("/ops")
    assert r.status_code == 200
    html = r.text
    assert "synthetic data" in html
    for m in ("simulate", "ets", "baseline"):
        assert m in html
    assert "$123.40" in html and "71%" in html and "custom_thing" in html and "37" in html
    assert "2026-03-10" in html


def test_security_headers(authed):
    r = authed.get("/c/c001")
    csp = r.headers["content-security-policy"]
    assert "script-src" not in csp and "default-src 'none'" in csp and "'unsafe-inline'" not in csp
    assert r.headers["x-frame-options"] == "DENY"
    assert "no-store" in r.headers["cache-control"]
    assert "<script" not in r.text and "style=" not in r.text


def test_static_css_served(client):
    r = client.get("/static/app.css")
    assert r.status_code == 200 and ".chart-band" in r.text


def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "db": "ok"}


def test_healthz_db_down():
    from sqlalchemy import create_engine
    app = create_app(settings=_settings(), engine=create_engine("sqlite:////nonexistent/dir/x.db"),
                     https_only=False)
    r = TestClient(app).get("/healthz")
    assert r.status_code == 200 and r.json()["db"] == "unreachable"


# ---- empty state --------------------------------------------------------------------

def test_empty_state(make_client):
    client = make_client(seeded=False)
    assert login(client).status_code == 303
    for path in ("/", "/c/c001"):
        r = client.get(path)
        assert r.status_code == 200
        assert "being seeded" in r.text and BANNER in r.text
    r = client.get("/ops")
    assert r.status_code == 200 and "No metrics yet" in r.text


def test_empty_state_without_tables():
    from sqlalchemy import create_engine
    app = create_app(settings=_settings(), engine=create_engine("sqlite://"), https_only=False)
    client = TestClient(app)
    assert login(client).status_code == 303
    assert "being seeded" in client.get("/").text


# ---- pure helpers -------------------------------------------------------------------

def _history(n=30, start=500.0):
    return [(TODAY - dt.timedelta(days=n - 1 - i), start - 10 * i) for i in range(n)]


def _forecast():
    return [dict(date=TODAY + dt.timedelta(days=k), p10=200 - 40 * k, p50=210 - 10 * k, p90=230 + 5 * k)
            for k in range(1, 15)]


def test_chart_svg_structure():
    svg = forecast_svg(_history(), _forecast(), TODAY)
    assert svg.startswith("<svg") and svg.endswith("</svg>")
    assert 'role="img"' in svg and 'aria-labelledby="chart-title chart-desc"' in svg
    assert "<title id=\"chart-title\">" in svg and "<desc id=\"chart-desc\">" in svg
    for cls in ("chart-band", "chart-p50", "chart-actual", "chart-zero", "chart-today"):
        assert f'class="{cls}"' in svg
    assert ">Today<" in svg
    assert "style=" not in svg and "<script" not in svg
    # history has 30 points; p50 has today's anchor + 14 points
    actual = re.search(r'class="chart-actual" points="([^"]+)"', svg).group(1)
    p50 = re.search(r'class="chart-p50" points="([^"]+)"', svg).group(1)
    assert len(actual.split()) == 30 and len(p50.split()) == 15
    # all coordinates inside the viewBox
    for pair in (actual + " " + p50).split():
        x, y = map(float, pair.split(","))
        assert 0 <= x <= 360 and 0 <= y <= 210


def test_chart_zero_line_below_positive_data():
    svg = forecast_svg(_history(start=900), [], TODAY)
    zero_y = float(re.search(r'class="chart-zero" x1="[^"]+" x2="[^"]+" y1="([^"]+)"', svg).group(1))
    ys = [float(p.split(",")[1]) for p in re.search(r'class="chart-actual" points="([^"]+)"', svg).group(1).split()]
    assert all(y < zero_y for y in ys)  # every balance is above the $0 line (smaller y)
    assert "chart-band" not in svg


def test_chart_empty_and_escaping():
    svg = forecast_svg([], [], None, title="<x> & y")
    assert "No balance data yet" in svg
    assert "&lt;x&gt; &amp; y" in svg


def test_chart_summary_mentions_bad_case():
    s = chart_summary(_history(), _forecast(), TODAY)
    assert "today" in s and "below $0" in s


@pytest.mark.parametrize("p,days,expected", [
    (0.34, 14, "About a 1 in 3 chance of dropping below $0 in the next 2 weeks (34%)."),
    (0.10, 7, "About a 1 in 10 chance of dropping below $0 in the next 7 days (10%)."),
    (0.5, 14, "About a 1 in 2 chance"),
    (0.0, 7, "Very little chance"),
    (0.99, 7, "Very likely to drop below $0"),
])
def test_shortfall_sentence(p, days, expected):
    assert shortfall_sentence(p, days).startswith(expected)
