"""End-to-end project-to-test traceability view."""

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.config import get_database_url
from app.db import list_traceability_rows
from app.i18n import get_lang, translate
from app.templating import templates

router = APIRouter(prefix="/traceability", tags=["traceability"])


@router.get("", response_class=HTMLResponse)
async def traceability_page(request: Request) -> HTMLResponse:
    """Render all traceability rows; degrade gracefully when PostgreSQL is absent."""
    db_configured = get_database_url() is not None
    rows: list[dict[str, Any]] = []
    db_error = None
    if db_configured:
        try:
            rows = list_traceability_rows()
        except Exception as exc:
            db_error = translate("common.db_connect_err", get_lang(request), exc=type(exc).__name__)
    return templates.TemplateResponse(
        request=request,
        name="traceability.html",
        context={
            "active_page": "traceability",
            "db_configured": db_configured,
            "db_error": db_error,
            "rows": rows,
        },
    )
