"""FastAPI application entrypoint with lifespan management."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from app.db import init_db
from app.redis_client import close_redis_client
from app.routers import dashboard, epics, health, projects, requirements, sprints, test_cases

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
log = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema on startup and release clients on SIGTERM shutdown."""
    log.info("app: starting up")
    init_db()
    yield
    log.info("app: shutting down")
    close_redis_client()


app = FastAPI(
    title="CENG413 Gereksinim, Sprint ve Test Takip Sistemi",
    lifespan=lifespan,
)

# Register health probes before any middleware or domain routes.
app.include_router(health.router)
app.include_router(dashboard.router)
app.include_router(projects.router)
app.include_router(requirements.router)
app.include_router(epics.router)
app.include_router(sprints.router)
app.include_router(test_cases.router)
