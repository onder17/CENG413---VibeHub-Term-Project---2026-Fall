"""Sprint list and creation routes."""

from datetime import date

import psycopg
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.config import get_database_url
from app.db import create_sprint, list_projects, list_sprints
from app.i18n import get_lang, translate
from app.templating import templates

router = APIRouter(prefix="/sprints", tags=["sprints"])

SPRINT_STATUSES = ("Planlandı", "Aktif", "Tamamlandı")


def _parse_date(value: str) -> date | None:
    """Parse an optional YYYY-MM-DD form value; empty means None, invalid raises ValueError."""
    value = value.strip()
    if not value:
        return None
    return date.fromisoformat(value)


def _render_sprints(
    request: Request,
    *,
    error: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    db_configured = get_database_url() is not None
    projects = []
    sprints = []
    db_error = None
    if db_configured:
        try:
            projects = list_projects()
            sprints = list_sprints()
        except Exception as exc:
            db_error = translate("common.db_connect_err", get_lang(request), exc=type(exc).__name__)
    return templates.TemplateResponse(
        request=request,
        name="sprints.html",
        context={
            "active_page": "sprints",
            "db_configured": db_configured,
            "db_error": db_error,
            "error": error,
            "projects": projects,
            "sprints": sprints,
            "statuses": SPRINT_STATUSES,
        },
        status_code=status_code,
    )


@router.get("", response_class=HTMLResponse)
async def sprints_page(request: Request) -> HTMLResponse:
    """List sprints and render the new sprint form."""
    return _render_sprints(request)


@router.post("", response_model=None)
async def create_sprint_submit(
    request: Request,
    project_id: int = Form(...),
    name: str = Form(""),
    goal: str = Form(""),
    start_date: str = Form(""),
    end_date: str = Form(""),
    status: str = Form("Planlandı"),
):
    """Create a new sprint linked to a project in PostgreSQL."""
    lang = get_lang(request)
    if not get_database_url():
        return _render_sprints(
            request,
            error=translate("sprints.err.no_db", lang),
            status_code=503,
        )
    if not name.strip():
        return _render_sprints(request, error=translate("sprints.err.required", lang), status_code=400)
    try:
        start = _parse_date(start_date)
        end = _parse_date(end_date)
    except ValueError:
        return _render_sprints(
            request, error=translate("sprints.err.date_format", lang), status_code=400
        )
    if start and end and end < start:
        return _render_sprints(
            request,
            error=translate("sprints.err.date_order", lang),
            status_code=400,
        )
    safe_status = status if status in SPRINT_STATUSES else "Planlandı"
    try:
        create_sprint(
            project_id=project_id,
            name=name,
            goal=goal,
            start_date=start,
            end_date=end,
            status=safe_status,
        )
    except psycopg.errors.ForeignKeyViolation:
        return _render_sprints(request, error=translate("sprints.err.project_missing", lang), status_code=400)
    except Exception as exc:
        return _render_sprints(
            request,
            error=translate("sprints.err.db", lang, exc=type(exc).__name__),
            status_code=503,
        )
    return RedirectResponse(url="/sprints", status_code=303)
