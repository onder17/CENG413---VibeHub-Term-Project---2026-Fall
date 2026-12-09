# Decisions

> Lasting tradeoffs only — newest first. Record one when you choose an auth approach,
> a storage model, a library over the platform default, or anything a later session
> could undo by accident. Supersede old entries instead of stacking essays.

### 2026-12-09 — POBS mascot and session intro

- **Context:** The vibe-coder requested the POBS mascot in the sidebar brand area and a full-screen welcome video on site entry.
- **Decision:** Serve both assets locally from `app/static/media/`; attempt audible playback once per browser session and mark completion only on the media `ended` event. If audible autoplay fails, leave the poster visible with accessible play and skip actions. Fingerprint static asset URLs to prevent stale browser/proxy caches, and bound the sidebar logo using intrinsic dimensions and CSS.
- **Consequences:** Reloads and internal navigation do not replay the intro during the same browser session; users can start playback after a gesture or continue to the app if playback is unavailable. Static assets remain local with no external media/CDN dependency.
- **Status:** accepted

### 2026-12-09 — Vanilla JS WebGL2 GradientASCII background + external static CSS

- **Context:** The team wanted a dark translucent SaaS UI with an animated `#0842a5` `GradientASCII` WebGL2 horizon background across all pages without introducing Node/npm build tools, React, or external CDNs.
- **Decision:** Mount `app/static/` via FastAPI `StaticFiles`, move shared dark SaaS styles to `app/static/css/main.css`, and port the multi-pass React Bits `GradientASCII` shader pipeline to framework-free Vanilla JS (`app/static/js/gradient-ascii.js`) and CSS (`app/static/css/gradient-ascii.css`) with a static `#0842a5` CSS fallback and `prefers-reduced-motion` pause/freeze handling.
- **Consequences:** Supersedes the earlier inline-CSS-in-`base.html` detail from 2026-12-06 while preserving server-rendered Jinja2 templates and zero Node build tooling.
- **Status:** accepted

### 2026-12-06 — Server-rendered Jinja2 UI + modular FastAPI routers

- **Context:** A 4-person team needs a clean Slice 1 skeleton with minimal merge conflicts and no external CDN dependencies.
- **Decision:** Use FastAPI with Jinja2 templates (`app/templates/`), inline CSS in `base.html`, `psycopg` v3 for PostgreSQL, and separate router modules under `app/routers/` (`health.py`, `dashboard.py`, `projects.py`, `requirements.py`).
- **Consequences:** Zero frontend build pipeline or external CDN runtime dependencies; team members can own separate routers/templates cleanly in future slices.
- **Status:** superseded (CSS moved to `app/static/css/` on 2026-12-09; Jinja2 + modular routers remain active)
