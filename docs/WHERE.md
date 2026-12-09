# Where to change what

> Placement map for agents. Prefer **extending an existing module**.
> A new top-level module needs the vibe-coder's OK, a FEATURES row, and an update here.

## Decision tree

1. **UI pages / templates / CSS / static JS** → `app/templates/`, `app/static/css/`, `app/static/js/`
2. **HTTP routes, probes, lifespan, router order** → `app/main.py` and `app/routers/`
3. **Database schema and queries** → `app/db.py`
4. **Environment configuration helpers** → `app/config.py`
5. **Redis client lifecycle** → `app/redis_client.py`
6. **Dependencies** → `requirements.in` + pinned `requirements.txt` (runtime), `requirements-dev.txt` (tests)
7. **Container image** → `Dockerfile` + `.dockerignore`
8. **Tests** → `tests/`
9. **Product / business rule text** → `PRODUCT.md` (then the code that enforces it)

## Path map

| Area | Path | Notes |
|------|------|--------|
| App entry & lifespan | `app/main.py` | Registers `health.router` first, mounts `/static`, `POST /set-role`, `POST /set-lang`, `init_db()` on startup, closes clients on shutdown |
| Config helpers | `app/config.py` | Reads `PORT`, `DATABASE_URL`, `REDIS_URL` |
| PostgreSQL access | `app/db.py` | `psycopg` queries, idempotent `SCHEMA_SQL` (projects, requirements, epics, sprints, test_cases, test_steps, test_results), `init_db()`, `check_db_status()` |
| Redis client | `app/redis_client.py` | Lazy singleton + `close_redis_client()` |
| Templating | `app/templating.py` | Shared `Jinja2Templates` instance exposing `get_lang`, `t`, `t_value` globals |
| Translations (TR/EN) | `app/i18n.py` | Centralized `TRANSLATIONS` (`tr`/`en`), `VALUE_TRANSLATIONS`, and `normalize_lang()` |
| Health & status routes | `app/routers/health.py` | `/healthz`, `/readyz`, `/status` |
| Dashboard route | `app/routers/dashboard.py` | `/` landing page |
| Projects routes | `app/routers/projects.py` | `GET`/`POST /projects` |
| Requirements routes | `app/routers/requirements.py` | `GET`/`POST /requirements` (optional `epic_id`, `sprint_id`) |
| Epics routes | `app/routers/epics.py` | `GET`/`POST /epics` |
| Sprints routes | `app/routers/sprints.py` | `GET`/`POST /sprints` |
| Test cases & steps routes | `app/routers/test_cases.py` | `GET`/`POST /test-cases`, `POST /test-cases/steps`; pytest collects this file too, so no function name may start with `test` |
| Test result history & creation | `app/routers/test_results.py` | `GET`/`POST /test-results`; functions in this module must not start with `test` because pytest may collect the module |
| Traceability view | `app/routers/traceability.py` | `GET /traceability`; latest result per test case |
| Role & language bars | `app/main.py`, `app/templates/base.html` | Left vertical sidebar (`aside.app-sidebar`) + top bar (`header.app-topbar`) with `POST /set-role` and `POST /set-lang` |
| POBS brand & opening video | `app/templates/base.html`, `app/static/js/site-intro.js`, `app/static/css/main.css`, `app/static/media/`, `app/templating.py` | Sidebar mascot has a bounded intrinsic size; full-screen intro plays once per browser session without controls, covers the viewport with centered cropping, retries muted if audible autoplay is blocked, and dismisses safely if media playback fails; asset URLs are fingerprinted |
| HTML templates | `app/templates/*.html` | Server-rendered Turkish dark SaaS UI extending `base.html` (no external CDNs) |
| Static frontend assets | `app/static/css/`, `app/static/js/`, `app/static/media/` | Shared styles, WebGL2 background, intro behavior, mascot image and local video |
| Config / secrets | environment only | Key names in `docs/ARCHITECTURE.md`; values live in VibeHub service settings, never in git |
| Tests | `tests/test_app.py`, `tests/test_epics_sprints.py`, `tests/test_test_cases.py`, `tests/test_test_results.py`, `tests/test_i18n_layout.py` | `pytest` + `TestClient` checks |
| Platform samples | `.vibehub/samples/` | Reference only — not the deployable app |
| Agent maps | `AGENTS.md`, `PRODUCT.md`, `docs/` | Thin indexes — same change-set as code |

## Do not put here

| Temptation | Put it instead in |
|------------|-------------------|
| Uploads, sessions or job state on local disk | a linked component (object storage, Redis, Postgres) |
| Secrets or URLs as constants | environment variables / platform-mounted config |
