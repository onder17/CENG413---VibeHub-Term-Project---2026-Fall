"""Tests for test results, traceability, and the display-role selector."""

from fastapi.testclient import TestClient

from app.main import app


def test_test_results_and_traceability_render_without_database(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        results = client.get("/test-results")
        traceability = client.get("/traceability")

    assert results.status_code == 200
    assert "Test Sonuçları" in results.text
    assert "DATABASE_URL" in results.text
    assert traceability.status_code == 200
    assert "Uçtan Uca İzlenebilirlik" in traceability.text
    assert "DATABASE_URL" in traceability.text


def test_test_result_post_returns_503_without_database(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        response = client.post(
            "/test-results",
            data={
                "test_case_id": "1",
                "status": "Geçti",
                "executed_by": "QA",
                "notes": "Sonuç doğrulandı",
            },
        )

    assert response.status_code == 503
    assert "test sonucu kaydedilemiyor" in response.text


def test_set_role_accepts_pm_ba_qa_sets_protected_cookie_and_returns_to_page(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app, follow_redirects=False) as client:
        for role in ("PM", "BA", "QA"):
            response = client.post(
                "/set-role",
                data={"role": role},
                headers={"referer": "http://testserver/traceability"},
            )

            assert response.status_code == 303
            assert response.headers["location"] == "/traceability"
            cookie = response.headers["set-cookie"]
            assert f"active_role={role}" in cookie
            assert "httponly" in cookie.lower()
            assert "samesite=lax" in cookie.lower()

            page = client.get("/traceability")
            assert f"Aktif: {role}" in page.text
            if role == "PM":
                assert "PM odağı" in page.text
            elif role == "BA":
                assert "BA odağı" in page.text
            else:
                assert "QA odağı" in page.text


def test_set_role_rejects_values_outside_allowed_roles(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app, follow_redirects=False) as client:
        response = client.post("/set-role", data={"role": "Admin"})

    assert response.status_code == 400
    assert "set-cookie" not in response.headers


def test_navigation_contains_test_results_and_traceability_links(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert 'href="/test-results"' in response.text
    assert 'href="/traceability"' in response.text
    assert "Rolü uygula" in response.text
