"""Demo neobank web app: server-rendered pages behind a shared demo password.

Everything here reads through shortfall_demo.repo, so the demo clock decides what is
visible. The engine is created lazily on first use; tests set `app.state.engine`.
"""
from __future__ import annotations

import datetime as dt
import hmac
import os
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import quote

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from .. import repo
from ..db import get_engine as _make_engine
from ..settings import Settings, get_settings
from .chart import chart_summary, forecast_svg
from .text import day, money, persona, shortfall_sentence

HERE = Path(__file__).parent
BANNER = "Demo — fake customers, fake money, not a real bank."

CSP = ("default-src 'none'; style-src 'self'; img-src 'self' data:; form-action 'self'; "
       "frame-ancestors 'none'; base-uri 'none'")

MAX_FAILURES = 5            # failed logins allowed per client ...
FAILURE_WINDOW_S = 300      # ... within this many seconds


class LoginRequired(Exception):
    def __init__(self, next_path: str):
        self.next_path = next_path


class LoginLimiter:
    """In-memory sliding window of failed logins per client key."""

    def __init__(self, max_failures: int = MAX_FAILURES, window_s: float = FAILURE_WINDOW_S):
        self.max_failures, self.window_s = max_failures, window_s
        self._fails: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _trim(self, key: str, now: float) -> deque[float]:
        q = self._fails[key]
        while q and now - q[0] > self.window_s:
            q.popleft()
        return q

    def blocked(self, key: str) -> bool:
        with self._lock:
            return len(self._trim(key, time.monotonic())) >= self.max_failures

    def fail(self, key: str) -> None:
        with self._lock:
            self._trim(key, time.monotonic()).append(time.monotonic())

    def reset(self, key: str) -> None:
        with self._lock:
            self._fails.pop(key, None)


def _https_only() -> bool:
    """Secure cookies on a deployed host; plain HTTP is allowed on localhost.

    SESSION_HTTPS_ONLY=1/0 forces it; otherwise it is on when running on Railway.
    """
    v = os.environ.get("SESSION_HTTPS_ONLY", "").strip().lower()
    if v in ("1", "true", "yes"):
        return True
    if v in ("0", "false", "no"):
        return False
    return bool(os.environ.get("RAILWAY_ENVIRONMENT") or os.environ.get("RAILWAY_ENVIRONMENT_NAME"))


def _templates() -> Jinja2Templates:
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=True)
    env.filters["money"] = money
    env.filters["day"] = day
    env.filters["persona"] = persona
    env.globals["banner"] = BANNER
    return Jinja2Templates(env=env)


def _safe_next(path: str | None) -> str:
    """Only same-site absolute paths; anything else goes home."""
    if not path or not path.startswith("/") or path.startswith("//") or "\\" in path:
        return "/"
    return path


def create_app(settings: Settings | None = None, engine: Engine | None = None,
               https_only: bool | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="Shortfall demo", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = settings
    app.state.engine = engine
    app.state.engine_lock = threading.Lock()
    app.state.limiter = LoginLimiter()
    templates = _templates()

    app.add_middleware(SessionMiddleware, secret_key=settings.session_secret,
                       session_cookie="shortfall_demo", max_age=12 * 3600, same_site="lax",
                       https_only=_https_only() if https_only is None else https_only)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        h = response.headers
        h.setdefault("Content-Security-Policy", CSP)
        h["X-Frame-Options"] = "DENY"
        h["X-Content-Type-Options"] = "nosniff"
        h["Referrer-Policy"] = "no-referrer"
        if not request.url.path.startswith("/static/"):
            h["Cache-Control"] = "no-store"
        return response

    # ---- dependencies -------------------------------------------------------------

    def get_engine(request: Request) -> Engine:
        st = request.app.state
        if st.engine is None:
            with st.engine_lock:
                if st.engine is None:
                    st.engine = _make_engine(st.settings.database_url)
        return st.engine

    def require_login(request: Request) -> None:
        if not request.session.get("auth"):
            nxt = request.url.path + (f"?{request.url.query}" if request.url.query else "")
            raise LoginRequired(nxt)

    def render(request: Request, name: str, status_code: int = 200, **ctx) -> HTMLResponse:
        ctx.setdefault("authed", bool(request.session.get("auth")))
        return templates.TemplateResponse(request, name, ctx, status_code=status_code)

    def clock_or_none(engine: Engine):
        """The demo clock, or None if tables are missing or the demo is not seeded."""
        try:
            return repo.clock_state(engine)
        except SQLAlchemyError:
            return None

    @app.exception_handler(LoginRequired)
    async def _login_redirect(request: Request, exc: LoginRequired):
        target = "/login" if exc.next_path in ("", "/") else f"/login?next={quote(exc.next_path)}"
        return RedirectResponse(target, status_code=303)

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404:
            return render(request, "error.html", status_code=404, title="Not found",
                          detail="We couldn't find that page or customer.")
        return render(request, "error.html", status_code=exc.status_code, title="Something went wrong",
                      detail=str(exc.detail))

    # ---- public routes ------------------------------------------------------------

    @app.get("/healthz")
    def healthz(request: Request):
        try:
            with get_engine(request).connect() as c:
                c.execute(text("SELECT 1"))
            db_ok = True
        except Exception:  # noqa: BLE001 - report, don't crash the health check
            db_ok = False
        return JSONResponse({"status": "ok", "db": "ok" if db_ok else "unreachable"})

    @app.get("/login", response_class=HTMLResponse)
    def login_form(request: Request, next: str = "/"):
        if request.session.get("auth"):
            return RedirectResponse(_safe_next(next), status_code=303)
        return render(request, "login.html", next=_safe_next(next), error=None)

    @app.post("/login")
    def login(request: Request, password: str = Form(""), next: str = Form("/")):
        limiter: LoginLimiter = request.app.state.limiter
        key = request.client.host if request.client else "unknown"
        nxt = _safe_next(next)
        if limiter.blocked(key):
            return render(request, "login.html", status_code=429, next=nxt,
                          error="Too many tries. Please wait a few minutes and try again.")
        expected = request.app.state.settings.demo_password
        if not expected or not hmac.compare_digest(password.encode("utf-8"), expected.encode("utf-8")):
            limiter.fail(key)
            return render(request, "login.html", status_code=401, next=nxt,
                          error="That password didn't work.")
        limiter.reset(key)
        request.session.clear()
        request.session["auth"] = True
        return RedirectResponse(nxt, status_code=303)

    @app.api_route("/logout", methods=["GET", "POST"])
    def logout(request: Request):
        request.session.clear()
        return RedirectResponse("/login", status_code=303)

    # ---- authenticated pages ------------------------------------------------------

    @app.get("/", response_class=HTMLResponse, dependencies=[Depends(require_login)])
    def picker(request: Request, engine: Engine = Depends(get_engine)):
        clock = clock_or_none(engine)
        people = repo.list_customers(engine) if clock else []
        if not clock or not people:
            return render(request, "seeding.html", clock=clock)
        return render(request, "picker.html", clock=clock, customers=people,
                      n_alerts=sum(1 for p in people if p["alert"]))

    @app.get("/c/{customer_id}", response_class=HTMLResponse, dependencies=[Depends(require_login)])
    def customer_home(request: Request, customer_id: str, engine: Engine = Depends(get_engine)):
        clock = clock_or_none(engine)
        if not clock:
            return render(request, "seeding.html", clock=None)
        cust = repo.get_customer(engine, customer_id)
        if cust is None:
            raise StarletteHTTPException(status_code=404)
        today: dt.date = clock["today"]
        history = repo.balance_history(engine, customer_id, days=30)
        forecast = repo.latest_forecast(engine, customer_id)
        forecast = [r for r in forecast if r["date"] > today][:14]
        alert = repo.latest_alert(engine, customer_id)
        odds = None
        if alert:
            odds = [shortfall_sentence(alert["prob_short_7"], 7),
                    shortfall_sentence(alert["prob_short_14"], 14)]
        streams = repo.recurring_streams(engine, customer_id)
        upcoming = sorted((s for s in streams if s["next_date"] is None or s["next_date"] >= today),
                          key=lambda s: (s["next_date"] or dt.date.max, s["merchant"]))
        return render(
            request, "customer.html", clock=clock, customer=cust, alert=alert, odds=odds,
            warn=bool(alert and alert["alert"]),  # the 7-day chance only (decision 3b)
            chart=Markup(forecast_svg(history, forecast, today)),  # noqa: S704 - escaped in forecast_svg
            chart_text=chart_summary(history, forecast, today),
            income=[s for s in upcoming if s["kind"] == "income"],
            bills=[s for s in upcoming if s["kind"] == "bill"],
            transactions=repo.visible_transactions(engine, customer_id, limit=25),
        )

    @app.get("/ops", response_class=HTMLResponse, dependencies=[Depends(require_login)])
    def ops(request: Request, engine: Engine = Depends(get_engine)):
        clock = clock_or_none(engine)
        people = repo.list_customers(engine) if clock else []
        try:
            m = repo.metrics(engine)
        except SQLAlchemyError:
            m = {}
        order = ["simulate", "ets", "baseline"]
        models = [k for k in order if k in m] + sorted(k for k in m if k not in order)
        metric_order = ["mae", "recall_7", "false_alarms_per_user_month", "coverage_p10_p90", "n_shortfalls"]
        keys = {k for v in m.values() for k in v}
        metric_names = [k for k in metric_order if k in keys] + sorted(keys - set(metric_order))
        return render(request, "ops.html", clock=clock, models=models, metric_names=metric_names,
                      metrics=m, fmt=_fmt_metric, label=METRIC_LABELS.get,
                      n_customers=len(people), n_alerts=sum(1 for p in people if p["alert"]))

    return app


METRIC_LABELS = {
    "mae": "Mean absolute error of the balance forecast",
    "recall_7": "Shortfalls caught 7 days ahead",
    "false_alarms_per_user_month": "False alarms per customer per month",
    "coverage_p10_p90": "Actuals inside the P10–P90 band",
    "n_shortfalls": "Shortfalls in the test set",
}


def _fmt_metric(name: str, value: float | None) -> str:
    if value is None:
        return "—"
    if name in ("recall_7", "coverage_p10_p90") or name.startswith(("recall", "coverage")):
        return f"{value:.0%}"
    if name == "mae" or name.startswith("mae"):
        return money(value)
    if name.startswith("n_"):
        return f"{value:,.0f}"
    return f"{value:,.2f}"


app = create_app()
