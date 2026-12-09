"""FastAPI application entrypoint with lifespan management."""

from contextlib import asynccontextmanager
import logging
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.db import init_db
from app.i18n import get_lang, normalize_lang, translate
from app.redis_client import close_redis_client
from app.routers import (
    dashboard,
    epics,
    health,
    projects,
    requirements,
    sprints,
    test_cases,
    test_results,
    traceability,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
log = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema on startup and release clients on SIGTERM shutdown."""
    log.info("app: starting up")
    init_db()
    yield
    log.info("app: shutting down")
    close_redis_client()


app = FastAPI(
    title="CENG413 Gereksinim, Sprint ve Test Takip Sistemi",
    lifespan=lifespan,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"

# Register health probes before any middleware or domain routes.
app.include_router(health.router)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(dashboard.router)
app.include_router(projects.router)
app.include_router(requirements.router)
app.include_router(epics.router)
app.include_router(sprints.router)
app.include_router(test_cases.router)
app.include_router(test_results.router)
app.include_router(traceability.router)

ALLOWED_ROLES = frozenset({"PM", "BA", "QA"})


def _safe_return_path(request: Request, candidate: str | None) -> str:
    """Accept only a local path or an absolute URL on this request's host."""
    if not candidate or "\\" in candidate:
        return "/"
    try:
        parsed = urlsplit(candidate.strip())
    except ValueError:
        return "/"
    if parsed.scheme or parsed.netloc:
        if parsed.scheme not in {"http", "https"}:
            return "/"
        if parsed.netloc.casefold() != request.url.netloc.casefold():
            return "/"
    elif not parsed.path.startswith("/"):
        return "/"
    if parsed.path.startswith("//"):
        return "/"
    return (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")


@app.post("/set-role", response_model=None)
async def set_role(
    request: Request,
    role: str = Form(...),
    return_to: str | None = Form(None),
):
    """Store a display role in a protected cookie and return to the current page."""
    if role not in ALLOWED_ROLES:
        return HTMLResponse(translate("role.invalid", get_lang(request)), status_code=400)
    target = _safe_return_path(request, return_to or request.headers.get("referer"))
    response = RedirectResponse(url=target, status_code=303)
    response.set_cookie(
        key="active_role",
        value=role,
        max_age=30 * 24 * 60 * 60,
        path="/",
        secure=request.url.scheme == "https",
        httponly=True,
        samesite="lax",
    )
    return response


@app.post("/set-lang", response_model=None)
async def set_lang(
    request: Request,
    lang: str = Form("tr"),
    return_to: str | None = Form(None),
):
    """Store UI language ('tr' or 'en') in a cookie and redirect safely back."""
    safe_lang = normalize_lang(lang)
    target = _safe_return_path(request, return_to or request.headers.get("referer"))
    response = RedirectResponse(url=target, status_code=303)
    response.set_cookie(
        key="lang",
        value=safe_lang,
        max_age=30 * 24 * 60 * 60,
        path="/",
        secure=request.url.scheme == "https",
        httponly=True,
        samesite="lax",
    )
    return response
