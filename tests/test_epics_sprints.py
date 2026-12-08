"""Tests that /epics and /sprints degrade gracefully when DATABASE_URL is unset."""

from fastapi.testclient import TestClient

from app.main import app


def test_epics_page_renders_without_db(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        resp = client.get("/epics")
        assert resp.status_code == 200
        assert "Epikler" in resp.text
        assert "DATABASE_URL" in resp.text


def test_sprints_page_renders_without_db(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        resp = client.get("/sprints")
        assert resp.status_code == 200
        assert "Sprintler" in resp.text
        assert "DATABASE_URL" in resp.text


def test_epic_and_sprint_post_return_503_without_db(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        e_resp = client.post("/epics", data={"project_id": "1", "title": "Epik"})
        assert e_resp.status_code == 503

        s_resp = client.post("/sprints", data={"project_id": "1", "name": "Sprint 1"})
        assert s_resp.status_code == 503


def test_nav_contains_epics_and_sprints_links(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        resp = client.get("/requirements")
        assert resp.status_code == 200
        assert 'href="/epics"' in resp.text
        assert 'href="/sprints"' in resp.text
