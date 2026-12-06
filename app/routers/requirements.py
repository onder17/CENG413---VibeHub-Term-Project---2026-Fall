"""Requirements list and creation routes."""

import psycopg
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.config import get_database_url
from app.db import create_requirement, list_projects, list_requirements
from app.templating import templates

router = APIRouter(prefix="/requirements", tags=["requirements"])

PRIORITIES = ("Düşük", "Orta", "Yüksek", "Kritik")
STATUSES = ("Taslak", "Onaylandı", "Geliştirmede", "Testte", "Tamamlandı")


def _render_requirements(
    request: Request,
    *,
    error: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    db_configured = get_database_url() is not None
    projects = []
    requirements = []
    db_error = None
    if db_configured:
        try:
            projects = list_projects()
            requirements = list_requirements()
        except Exception as exc:
            db_error = f"Veritabanına bağlanılamadı ({type(exc).__name__})."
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
):
    """Create a new requirement linked to a project in PostgreSQL."""
    if not get_database_url():
        return _render_requirements(
            request,
            error="DATABASE_URL tanımlı olmadığı için gereksinim kaydedilemiyor.",
            status_code=503,
        )
    if not code.strip() or not title.strip():
        return _render_requirements(
            request,
            error="Gereksinim kodu ve başlığı zorunludur.",
            status_code=400,
        )
    safe_priority = priority if priority in PRIORITIES else "Orta"
    safe_status = status if status in STATUSES else "Taslak"
    try:
        create_requirement(
            project_id=project_id,
            code=code,
            title=title,
            description=description,
            priority=safe_priority,
            status=safe_status,
        )
    except psycopg.errors.UniqueViolation:
        return _render_requirements(
            request,
            error="Bu projede aynı kodla bir gereksinim zaten mevcut.",
            status_code=409,
        )
    except psycopg.errors.ForeignKeyViolation:
        return _render_requirements(
            request,
            error="Seçilen proje bulunamadı.",
            status_code=400,
        )
    except Exception as exc:
        return _render_requirements(
            request,
            error=f"Gereksinim kaydedilirken veritabanı hatası oluştu ({type(exc).__name__}).",
            status_code=503,
        )
    return RedirectResponse(url="/requirements", status_code=303)
