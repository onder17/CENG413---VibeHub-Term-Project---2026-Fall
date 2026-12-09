"""Tests for left sidebar + topbar shell layout and TR/EN bilingual support."""

from fastapi.testclient import TestClient

from app.main import app


def test_shell_renders_sidebar_topbar_and_defaults_to_turkish(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        resp = client.get("/")

    assert resp.status_code == 200
    assert '<html lang="tr">' in resp.text
    assert 'class="app-sidebar"' in resp.text
    assert 'class="app-topbar"' in resp.text
    assert 'action="/set-role"' in resp.text
    assert 'action="/set-lang"' in resp.text
    assert "Gereksinim, Sprint ve Test Takip Sistemi" in resp.text
    assert "Ana Sayfa" in resp.text


def test_set_lang_switches_to_english_across_all_pages(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    expected_headings = (
        ("/", "Requirement, Sprint, and Test Tracking System"),
        ("/projects", "<h1>Projects</h1>"),
        ("/epics", "<h1>Epics</h1>"),
        ("/sprints", "<h1>Sprints</h1>"),
        ("/requirements", "<h1>Requirements</h1>"),
        ("/test-cases", "<h1>Test Cases</h1>"),
        ("/test-results", "<h1>Test Results</h1>"),
        ("/traceability", "<h1>End-to-End Traceability</h1>"),
        ("/status", "<h1>System Status</h1>"),
    )
    with TestClient(app, follow_redirects=False) as client:
        post_resp = client.post(
            "/set-lang",
            data={"lang": "en", "return_to": "/projects"},
        )
        assert post_resp.status_code == 303
        assert post_resp.headers["location"] == "/projects"
        cookie = post_resp.headers["set-cookie"]
        assert "lang=en" in cookie
        assert "samesite=lax" in cookie.lower()

        for path, heading in expected_headings:
            page = client.get(path)
            assert page.status_code == 200
            assert '<html lang="en">' in page.text
            assert heading in page.text
            assert "Dashboard" in page.text
            assert "Apply role" in page.text

        # Role guidance and POST error messages also follow English cookie
        client.post("/set-role", data={"role": "QA", "return_to": "/test-results"})
        qa_page = client.get("/test-results")
        assert "Active: QA" in qa_page.text
        assert "QA focus:" in qa_page.text

        err_page = client.post("/projects", data={"code": "CENG-1", "name": "Demo"})
        assert err_page.status_code == 503
        assert "DATABASE_URL is not configured" in err_page.text


def test_set_lang_rejects_open_redirects_and_handles_invalid_values(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app, follow_redirects=False) as client:
        ext = client.post(
            "/set-lang",
            data={"lang": "en", "return_to": "https://evil.example/phish"},
        )
        assert ext.status_code == 303
        assert ext.headers["location"] == "/"

        proto_rel = client.post(
            "/set-lang",
            data={"lang": "en", "return_to": "//evil.example/phish"},
        )
        assert proto_rel.status_code == 303
        assert proto_rel.headers["location"] == "/"

        invalid = client.post(
            "/set-lang",
            data={"lang": "fr", "return_to": "/epics"},
        )
        assert invalid.status_code == 303
        assert invalid.headers["location"] == "/epics"
        assert "lang=tr" in invalid.headers["set-cookie"]

        page = client.get("/epics")
        assert page.status_code == 200
        assert '<html lang="tr">' in page.text
        assert "<h1>Epikler</h1>" in page.text
