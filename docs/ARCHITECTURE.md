# Architecture

> About 1–2 screens. Fill the snapshot from VibeHub context (`vibehub_get_context` /
> `GET /api/v1/agent/context`) — never guess values. Re-check after platform setting
> changes and note the date you verified.

## Purpose

Server-rendered FastAPI web application for requirement, sprint, and test tracking (`Project -> Epic -> Requirement -> Test Case -> Test Step -> Test Result`) built for PM, BA, and QA Analyst roles, backed by PostgreSQL (and optional Redis).

## Stack snapshot (code is the source of truth)

- Language / framework: Python 3.12 (`python:3.12-slim`) / FastAPI + Jinja2 + `psycopg` + `redis`
- Entry: `app/main.py` (`uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}`)
- Listen port: `8080` (from `PORT` env, fallback `8080`) · probes `GET /healthz`, `GET /readyz`

## VibeHub snapshot (verified: 2026-12-06)

| Field | Value |
|-------|--------|
| Service slug | `ceng413-220212014-web` |
| Source / Dockerfile | `.` / `Dockerfile` |
| Branch | `main` |
| Port / probes | `8080` / `GET /healthz`, `GET /readyz` |
| Public web / sign-in | `expose: false`, `auth_required: false` |
| Linked components | Project components running: `postgres` (`16.6`), `redis` (`7.4.1-alpine`) — wired via `DATABASE_URL`, `REDIS_URL` |
| Mail / AI gateway | Mail disabled (`enabled: false`), AI gateway disabled (`enabled: false`) |

## Env keys (names only — never values)

| Key / prefix | Purpose |
|--------------|---------|
| `PORT` | HTTP listen port (optional, defaults to `8080`) |
| `DATABASE_URL` | PostgreSQL connection DSN injected by VibeHub / local env |
| `REDIS_URL` | Redis connection URL injected by VibeHub / local env |

## Trust boundaries

- Browser → FastAPI app (`app/routers/`): Slice 1 routes are currently unauthenticated; `/healthz` and `/readyz` must always remain unauthenticated before any future auth middleware.
- FastAPI app → PostgreSQL / Redis: connects using env-injected URLs per operation / lazy reconnectable pool; `/status` exposes only boolean availability, never connection strings.

## Deploy model

- Build and deploy are VibeHub platform operations, separate from local or AI Workspace
  file edits. Builds clone the configured branch from the git remote — commit and push
  first, with the vibe-coder's OK.
