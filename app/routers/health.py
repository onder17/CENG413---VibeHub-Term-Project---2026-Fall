"""Health probes and runtime environment status routes."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, PlainTextResponse

from app.config import get_redis_url
from app.db import check_db_status
from app.templating import templates

router = APIRouter(tags=["health"])


@router.get("/healthz", response_class=PlainTextResponse)
async def healthz() -> PlainTextResponse:
    """Liveness probe — unauthenticated, registered before any middleware."""
    return PlainTextResponse("ok")


@router.get("/readyz", response_class=PlainTextResponse)
async def readyz() -> PlainTextResponse:
    """Readiness probe — unauthenticated, registered before any middleware."""
    return PlainTextResponse("ok")


@router.get("/status", response_class=HTMLResponse)
async def system_status(request: Request) -> HTMLResponse:
    """Display configuration presence and DB reachability without exposing secrets."""
    db_status = check_db_status()
    redis_configured = get_redis_url() is not None
    return templates.TemplateResponse(
        request=request,
        name="status.html",
        context={
            "active_page": "status",
            "db_status": db_status,
            "redis_configured": redis_configured,
        },
    )
