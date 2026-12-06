# Decisions

> Lasting tradeoffs only — newest first. Record one when you choose an auth approach,
> a storage model, a library over the platform default, or anything a later session
> could undo by accident. Supersede old entries instead of stacking essays.

### 2026-12-06 — Server-rendered Jinja2 UI + modular FastAPI routers

- **Context:** A 4-person team needs a clean Slice 1 skeleton with minimal merge conflicts and no external CDN dependencies.
- **Decision:** Use FastAPI with Jinja2 templates (`app/templates/`), inline CSS in `base.html`, `psycopg` v3 for PostgreSQL, and separate router modules under `app/routers/` (`health.py`, `dashboard.py`, `projects.py`, `requirements.py`).
- **Consequences:** Zero frontend build pipeline or external CDN runtime dependencies; team members can own separate routers/templates cleanly in future slices.
- **Status:** accepted
