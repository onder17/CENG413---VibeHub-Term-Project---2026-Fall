"""Requirements list and creation routes."""

import psycopg
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.config import get_database_url
from app.db import (
    create_requirement,
    list_epics,
    list_projects,
    list_requirements,
    list_sprints,
)
from app.i18n import get_lang, translate
from app.templating import templates

router = APIRouter(prefix="/requirements", tags=["requirements"])

PRIORITIES = ("Düşük", "Orta", "Yüksek", "Kritik")
STATUSES = ("Taslak", "Onaylandı", "Geliştirmede", "Testte", "Tamamlandı")


def _optional_id(value: str) -> int | None:
    """Parse an optional numeric form id; empty means None, invalid raises ValueError."""
    value = value.strip()
    if not value:
        return None
    return int(value)


def _render_requirements(
    request: Request,
    *,
    error: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    db_configured = get_database_url() is not None
    projects = []
    requirements = []
    epics = []
    sprints = []
    db_error = None
    if db_configured:
        try:
            projects = list_projects()
            requirements = list_requirements()
            epics = list_epics()
            sprints = list_sprints()
        except Exception as exc:
            db_error = translate("common.db_connect_err", get_lang(request), exc=type(exc).__name__)
    return templates.TemplateResponse(
        request=request,
        name="requirements.html",
        context={
            "active_page": "requirements",
            "db_configured": db_configured,
            "db_error": db_error,
            "error": error,
            "projects": projects,
            "requirements": requirements,
            "epics": epics,
            "sprints": sprints,
            "priorities": PRIORITIES,
            "statuses": STATUSES,
        },
        status_code=status_code,
    )


@router.get("", response_class=HTMLResponse)
async def requirements_page(request: Request) -> HTMLResponse:
    """List requirements and render the new requirement form."""
    return _render_requirements(request)


@router.post("", response_model=None)
async def create_requirement_submit(
    request: Request,
    project_id: int = Form(...),
    code: str = Form(""),
    title: str = Form(""),
    description: str = Form(""),
    priority: str = Form("Orta"),
    status: str = Form("Taslak"),
    epic_id: str = Form(""),
    sprint_id: str = Form(""),
):
    """Create a new requirement linked to a project in PostgreSQL."""
    lang = get_lang(request)
    if not get_database_url():
        return _render_requirements(
            request,
            error=translate("requirements.err.no_db", lang),
            status_code=503,
        )
    if not code.strip() or not title.strip():
        return _render_requirements(
            request,
            error=translate("requirements.err.required", lang),
            status_code=400,
        )
    safe_priority = priority if priority in PRIORITIES else "Orta"
    safe_status = status if status in STATUSES else "Taslak"
    try:
        safe_epic_id = _optional_id(epic_id)
        safe_sprint_id = _optional_id(sprint_id)
    except ValueError:
        return _render_requirements(
            request,
            error=translate("requirements.err.invalid_rel", lang),
            status_code=400,
        )
    try:
        create_requirement(
            project_id=project_id,
            code=code,
            title=title,
            description=description,
            priority=safe_priority,
            status=safe_status,
            epic_id=safe_epic_id,
            sprint_id=safe_sprint_id,
        )
    except ValueError:
        return _render_requirements(
            request,
            error=translate("requirements.err.wrong_project", lang),
            status_code=400,
        )
    except psycopg.errors.UniqueViolation:
        return _render_requirements(
            request,
            error=translate("requirements.err.duplicate", lang),
            status_code=409,
        )
    except psycopg.errors.ForeignKeyViolation:
        return _render_requirements(
            request,
            error=translate("requirements.err.project_missing", lang),
            status_code=400,
        )
    except Exception as exc:
        return _render_requirements(
            request,
            error=translate("requirements.err.db", lang, exc=type(exc).__name__),
            status_code=503,
        )
    return RedirectResponse(url="/requirements", status_code=303)
