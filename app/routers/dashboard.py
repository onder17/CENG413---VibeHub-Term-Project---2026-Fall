"""Landing dashboard route."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.config import get_database_url
from app.db import get_dashboard_summary_counts
from app.templating import templates

router = APIRouter(tags=["dashboard"])


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request) -> HTMLResponse:
    """Render the Turkish landing dashboard with role & traceability overview."""
    db_configured = get_database_url() is not None
    counts = get_dashboard_summary_counts()
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "active_page": "dashboard",
            "db_configured": db_configured,
            "counts": counts,
        },
    )
