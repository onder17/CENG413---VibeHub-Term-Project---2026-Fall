"""Tests for Slice 1 endpoints and env-safety guarantees."""

from fastapi.testclient import TestClient

from app.main import app


def test_healthz_and_readyz_return_ok(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("REDIS_URL", raising=False)
    with TestClient(app) as client:
        for path in ("/healthz", "/readyz"):
            resp = client.get(path)
            assert resp.status_code == 200
            assert resp.text == "ok"


def test_dashboard_renders_without_db(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        resp = client.get("/")
        assert resp.status_code == 200
        assert "Gereksinim, Sprint ve Test Takip Sistemi" in resp.text
        assert "Projeler" in resp.text
        assert "Gereksinimler" in resp.text
        assert "Sistem Durumu" in resp.text


def test_status_never_leaks_connection_strings(monkeypatch):
    secret_db = "postgresql://secretuser:supersecretpass@db.internal:5432/appdb"
    secret_redis = "redis://:redispass@redis.internal:6379/0"
    monkeypatch.setenv("DATABASE_URL", secret_db)
    monkeypatch.setenv("REDIS_URL", secret_redis)

    # Avoid real network wait during unit test by mocking check_db_status
    from app.routers import health

    monkeypatch.setattr(
        health,
        "check_db_status",
        lambda: {"configured": True, "reachable": False, "detail": "Erişilemiyor (OperationalError)"},
    )

    with TestClient(app) as client:
        resp = client.get("/status")
        assert resp.status_code == 200
        assert "DATABASE_URL" in resp.text
        assert "REDIS_URL" in resp.text
        assert "Yapılandırıldı" in resp.text
        assert secret_db not in resp.text
        assert secret_redis not in resp.text
        assert "supersecretpass" not in resp.text
        assert "redispass" not in resp.text


def test_projects_and_requirements_graceful_without_db(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        p_resp = client.get("/projects")
        assert p_resp.status_code == 200
        assert "DATABASE_URL" in p_resp.text

        r_resp = client.get("/requirements")
        assert r_resp.status_code == 200
        assert "DATABASE_URL" in r_resp.text

        post_p = client.post("/projects", data={"code": "CENG-1", "name": "Test"})
        assert post_p.status_code == 503
