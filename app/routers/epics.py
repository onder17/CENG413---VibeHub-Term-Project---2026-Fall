"""Epic list and creation routes."""

import psycopg
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.config import get_database_url
from app.db import create_epic, list_epics, list_projects
from app.i18n import get_lang, translate
from app.templating import templates

router = APIRouter(prefix="/epics", tags=["epics"])

EPIC_STATUSES = ("Açık", "Devam Ediyor", "Tamamlandı")


def _render_epics(
    request: Request,
    *,
    error: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    db_configured = get_database_url() is not None
    projects = []
    epics = []
    db_error = None
    if db_configured:
        try:
            projects = list_projects()
            epics = list_epics()
        except Exception as exc:
            db_error = translate("common.db_connect_err", get_lang(request), exc=type(exc).__name__)
    return templates.TemplateResponse(
        request=request,
        name="epics.html",
        context={
            "active_page": "epics",
            "db_configured": db_configured,
            "db_error": db_error,
            "error": error,
            "projects": projects,
            "epics": epics,
            "statuses": EPIC_STATUSES,
        },
        status_code=status_code,
    )


@router.get("", response_class=HTMLResponse)
async def epics_page(request: Request) -> HTMLResponse:
    """List epics and render the new epic form."""
    return _render_epics(request)


@router.post("", response_model=None)
async def create_epic_submit(
    request: Request,
    project_id: int = Form(...),
    title: str = Form(""),
    description: str = Form(""),
    status: str = Form("Açık"),
):
    """Create a new epic linked to a project in PostgreSQL."""
    lang = get_lang(request)
    if not get_database_url():
        return _render_epics(
            request,
            error=translate("epics.err.no_db", lang),
            status_code=503,
        )
    if not title.strip():
        return _render_epics(request, error=translate("epics.err.required", lang), status_code=400)
    safe_status = status if status in EPIC_STATUSES else "Açık"
    try:
        create_epic(
            project_id=project_id,
            title=title,
            description=description,
            status=safe_status,
        )
    except psycopg.errors.ForeignKeyViolation:
        return _render_epics(request, error=translate("epics.err.project_missing", lang), status_code=400)
    except Exception as exc:
        return _render_epics(
            request,
            error=translate("epics.err.db", lang, exc=type(exc).__name__),
            status_code=503,
        )
    return RedirectResponse(url="/epics", status_code=303)
