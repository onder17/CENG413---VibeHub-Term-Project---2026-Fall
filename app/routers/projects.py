"""Projects list and creation routes."""

import psycopg
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.config import get_database_url
from app.db import create_project, list_projects
from app.templating import templates

router = APIRouter(prefix="/projects", tags=["projects"])


def _render_projects(
    request: Request,
    *,
    error: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    db_configured = get_database_url() is not None
    projects = []
    db_error = None
    if db_configured:
        try:
            projects = list_projects()
        except Exception as exc:
            db_error = f"Veritabanına bağlanılamadı ({type(exc).__name__})."
    return templates.TemplateResponse(
        request=request,
        name="projects.html",
        context={
            "active_page": "projects",
            "db_configured": db_configured,
            "db_error": db_error,
            "error": error,
            "projects": projects,
        },
        status_code=status_code,
    )


@router.get("", response_class=HTMLResponse)
async def projects_page(request: Request) -> HTMLResponse:
    """List projects and render the new project form."""
    return _render_projects(request)


@router.post("", response_model=None)
async def create_project_submit(
    request: Request,
    code: str = Form(""),
    name: str = Form(""),
    description: str = Form(""),
):
    """Create a new project in PostgreSQL."""
    if not get_database_url():
        return _render_projects(
            request,
            error="DATABASE_URL tanımlı olmadığı için proje kaydedilemiyor.",
            status_code=503,
        )
    if not code.strip() or not name.strip():
        return _render_projects(
            request,
            error="Proje kodu ve proje adı zorunludur.",
            status_code=400,
        )
    try:
        create_project(code=code, name=name, description=description)
    except psycopg.errors.UniqueViolation:
        return _render_projects(
            request,
            error="Bu proje kodu zaten kayıtlı.",
            status_code=409,
        )
    except Exception as exc:
        return _render_projects(
            request,
            error=f"Proje kaydedilirken veritabanı hatası oluştu ({type(exc).__name__}).",
            status_code=503,
        )
    return RedirectResponse(url="/projects", status_code=303)
