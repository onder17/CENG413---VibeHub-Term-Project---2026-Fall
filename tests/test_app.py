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


def test_static_assets_and_gradient_ascii_shell_served(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    pages = (
        "/",
        "/projects",
        "/epics",
        "/sprints",
        "/requirements",
        "/test-cases",
        "/test-results",
        "/traceability",
        "/status",
    )
    with TestClient(app) as client:
        for asset_path, expected_snippet in (
            ("/static/css/gradient-ascii.css", ".gradient-ascii-container"),
            ("/static/css/main.css", "backdrop-filter"),
            ("/static/js/gradient-ascii.js", "GradientASCIIBackground"),
        ):
            asset_resp = client.get(asset_path)
            assert asset_resp.status_code == 200
            assert expected_snippet in asset_resp.text

        for page in pages:
            resp = client.get(page)
            assert resp.status_code == 200
            assert 'id="gradient-ascii-bg"' in resp.text
            assert 'aria-hidden="true"' in resp.text
            assert 'href="/static/css/gradient-ascii.css?v=' in resp.text
            assert 'href="/static/css/main.css?v=' in resp.text
            assert 'src="/static/js/gradient-ascii.js?v=' in resp.text
