"""Tests that /test-cases degrades gracefully when DATABASE_URL is unset."""

from fastapi.testclient import TestClient

from app.main import app


def test_test_cases_page_renders_without_db(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        resp = client.get("/test-cases")
        assert resp.status_code == 200
        assert "<h1>Test Senaryoları</h1>" in resp.text
        assert "DATABASE_URL" in resp.text


def test_test_case_post_returns_503_without_db(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        resp = client.post(
            "/test-cases",
            data={
                "requirement_id": "1",
                "title": "Geçerli bilgilerle giriş",
                "description": "Kullanıcı giriş yapabilmeli",
                "priority": "Yüksek",
            },
        )
        assert resp.status_code == 503
        assert "test senaryosu kaydedilemiyor" in resp.text


def test_test_step_post_returns_503_without_db(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        resp = client.post(
            "/test-cases/steps",
            data={
                "test_case_id": "1",
                "step_order": "1",
                "action": "Giriş butonuna tıkla",
                "expected_result": "Ana sayfa açılır",
            },
        )
        assert resp.status_code == 503
        assert "test adımı kaydedilemiyor" in resp.text


def test_nav_contains_test_cases_link(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        resp = client.get("/requirements")
        assert resp.status_code == 200
        assert 'href="/test-cases"' in resp.text
        assert "Test Senaryoları" in resp.text
