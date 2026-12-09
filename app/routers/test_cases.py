"""Test case and test step list and creation routes.

pytest also collects this file because its name matches ``test_*.py``, so no
function name here may start with ``test``.
"""

from typing import Any

import psycopg
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.config import get_database_url
from app.db import (
    create_test_case,
    create_test_step,
    list_requirements,
    list_test_cases,
    list_test_steps,
)
from app.i18n import get_lang, translate
from app.templating import templates

router = APIRouter(prefix="/test-cases", tags=["test-cases"])

PRIORITIES = ("Düşük", "Orta", "Yüksek", "Kritik")
MAX_STEP_ORDER = 9999


def _render_test_cases(
    request: Request,
    *,
    error: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    db_configured = get_database_url() is not None
    requirements = []
    test_cases = []
    steps_by_case: dict[int, list[dict[str, Any]]] = {}
    db_error = None
    if db_configured:
        try:
            requirements = list_requirements()
            test_cases = list_test_cases()
            for step in list_test_steps():
                steps_by_case.setdefault(step["test_case_id"], []).append(step)
        except Exception as exc:
            db_error = translate("common.db_connect_err", get_lang(request), exc=type(exc).__name__)
    return templates.TemplateResponse(
        request=request,
        name="test_cases.html",
        context={
            "active_page": "test_cases",
            "db_configured": db_configured,
            "db_error": db_error,
            "error": error,
            "requirements": requirements,
            "test_cases": test_cases,
            "steps_by_case": steps_by_case,
            "priorities": PRIORITIES,
            "max_step_order": MAX_STEP_ORDER,
        },
        status_code=status_code,
    )


@router.get("", response_class=HTMLResponse)
async def list_test_cases_page(request: Request) -> HTMLResponse:
    """List test cases with their ordered steps and render both creation forms."""
    return _render_test_cases(request)


# Numeric fields arrive as str so that a missing or malformed value renders the page
# with a Turkish error (or 503 without a database) instead of FastAPI's 422 JSON.
@router.post("", response_model=None)
async def create_test_case_submit(
    request: Request,
    requirement_id: str = Form(""),
    title: str = Form(""),
    description: str = Form(""),
    priority: str = Form("Orta"),
):
    """Create a new test case linked to a requirement in PostgreSQL."""
    lang = get_lang(request)
    if not get_database_url():
        return _render_test_cases(
            request,
            error=translate("test_cases.err.case_no_db", lang),
            status_code=503,
        )
    if not title.strip():
        return _render_test_cases(
            request, error=translate("test_cases.err.case_required", lang), status_code=400
        )
    try:
        safe_requirement_id = int(requirement_id)
    except ValueError:
        return _render_test_cases(
            request, error=translate("test_cases.err.req_invalid", lang), status_code=400
        )
    safe_priority = priority if priority in PRIORITIES else "Orta"
    try:
        create_test_case(
            requirement_id=safe_requirement_id,
            title=title,
            description=description,
            priority=safe_priority,
        )
    except (ValueError, psycopg.errors.ForeignKeyViolation):
        return _render_test_cases(
            request, error=translate("test_cases.err.req_missing", lang), status_code=400
        )
    except Exception as exc:
        return _render_test_cases(
            request,
            error=translate("test_cases.err.case_db", lang, exc=type(exc).__name__),
            status_code=503,
        )
    return RedirectResponse(url="/test-cases", status_code=303)


@router.post("/steps", response_model=None)
async def create_test_step_submit(
    request: Request,
    test_case_id: str = Form(""),
    step_order: str = Form(""),
    action: str = Form(""),
    expected_result: str = Form(""),
):
    """Add an ordered step to an existing test case in PostgreSQL."""
    lang = get_lang(request)
    if not get_database_url():
        return _render_test_cases(
            request,
            error=translate("test_cases.err.step_no_db", lang),
            status_code=503,
        )
    if not action.strip():
        return _render_test_cases(
            request, error=translate("test_cases.err.step_required", lang), status_code=400
        )
    try:
        safe_test_case_id = int(test_case_id)
    except ValueError:
        return _render_test_cases(
            request, error=translate("test_cases.err.case_invalid", lang), status_code=400
        )
    try:
        safe_step_order = int(step_order)
    except ValueError:
        safe_step_order = 0
    if not 1 <= safe_step_order <= MAX_STEP_ORDER:
        return _render_test_cases(
            request,
            error=translate("test_cases.err.step_order_range", lang, max_order=MAX_STEP_ORDER),
            status_code=400,
        )
    try:
        create_test_step(
            test_case_id=safe_test_case_id,
            step_order=safe_step_order,
            action=action,
            expected_result=expected_result,
        )
    except (ValueError, psycopg.errors.ForeignKeyViolation):
        return _render_test_cases(
            request, error=translate("test_cases.err.case_missing", lang), status_code=400
        )
    except psycopg.errors.UniqueViolation:
        return _render_test_cases(
            request,
            error=translate("test_cases.err.step_duplicate", lang),
            status_code=409,
        )
    except Exception as exc:
        return _render_test_cases(
            request,
            error=translate("test_cases.err.step_db", lang, exc=type(exc).__name__),
            status_code=503,
        )
    return RedirectResponse(url="/test-cases", status_code=303)
