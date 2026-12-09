"""Test result history and creation routes."""

from typing import Any

import psycopg
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.config import get_database_url
from app.db import (
    TEST_RESULT_STATUSES,
    create_test_result,
    list_test_cases,
    list_test_results,
)
from app.templating import templates

router = APIRouter(prefix="/test-results", tags=["test-results"])


def _render_results_page(
    request: Request,
    *,
    error: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    db_configured = get_database_url() is not None
    test_cases: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    db_error = None
    if db_configured:
        try:
            test_cases = list_test_cases()
            results = list_test_results()
        except Exception as exc:
            db_error = f"Veritabanına bağlanılamadı ({type(exc).__name__})."
    return templates.TemplateResponse(
        request=request,
        name="test_results.html",
        context={
            "active_page": "test_results",
            "db_configured": db_configured,
            "db_error": db_error,
            "error": error,
            "results": results,
            "test_cases": test_cases,
            "statuses": TEST_RESULT_STATUSES,
        },
        status_code=status_code,
    )


@router.get("", response_class=HTMLResponse)
async def results_page(request: Request) -> HTMLResponse:
    """List test execution history and render the result form."""
    return _render_results_page(request)


@router.post("", response_model=None)
async def submit_result(
    request: Request,
    test_case_id: str = Form(""),
    status: str = Form(""),
    executed_by: str = Form(""),
    notes: str = Form(""),
):
    """Save a test result for an existing test case."""
    if not get_database_url():
        return _render_results_page(
            request,
            error="DATABASE_URL tanımlı olmadığı için test sonucu kaydedilemiyor.",
            status_code=503,
        )
    if status not in TEST_RESULT_STATUSES:
        return _render_results_page(
            request, error="Geçerli bir test sonucu durumu seçin.", status_code=400
        )
    if not executed_by.strip():
        return _render_results_page(
            request, error="Yürüten kişi veya rol alanı zorunludur.", status_code=400
        )
    try:
        safe_test_case_id = int(test_case_id)
    except ValueError:
        return _render_results_page(
            request, error="Geçerli bir test senaryosu seçin.", status_code=400
        )
    try:
        create_test_result(
            test_case_id=safe_test_case_id,
            status=status,
            notes=notes,
            executed_by=executed_by,
        )
    except (ValueError, psycopg.errors.ForeignKeyViolation):
        return _render_results_page(
            request,
            error="Seçilen test senaryosu bulunamadı veya sonuç durumu geçersiz.",
            status_code=400,
        )
    except Exception as exc:
        return _render_results_page(
            request,
            error=f"Test sonucu kaydedilirken veritabanı hatası oluştu ({type(exc).__name__}).",
            status_code=503,
        )
    return RedirectResponse(url="/test-results", status_code=303)
