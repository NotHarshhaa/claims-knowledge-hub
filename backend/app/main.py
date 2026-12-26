"""The Claims Knowledge Hub API."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from app.api import analyses, auth, claims, insights, sources, system, users
from app.core.config import get_settings
from app.core.database import get_engine, open_session, upgrade_schema
from app.core.http import configure_requests
from app.core.observability import configure_logging, configure_tracing, get_langfuse
from app.services.embeddings import get_embedder
from app.services.seed import seed_claims, seed_users

logger = logging.getLogger(__name__)


def prepare_database() -> None:
    settings = get_settings()
    upgrade_schema(get_engine())
    if settings.seed_demo_data:
        with open_session() as session:
            seed_users(session, settings)
            if added := seed_claims(session, settings.data_dir, get_embedder()):
                logger.info("Added %d fictional demo claims", len(added))


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await run_in_threadpool(prepare_database)
    yield
    if langfuse := get_langfuse():
        langfuse.flush()


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    app = FastAPI(
        title="Claims Knowledge Hub",
        description="Finds and compares resolved insurance claims to support claims adjusters. "
        "It does not make coverage, liability or settlement decisions.",
        version="0.2.0",
        lifespan=lifespan,
    )
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "PUT"],
            allow_headers=["Authorization", "Content-Type"],
        )
    for module in (auth, users, claims, analyses, sources, insights, system):
        app.include_router(module.router, prefix="/api/v1")
    app.include_router(system.health_router)
    configure_requests(app, settings.max_upload_mb)
    configure_tracing(app)
    return app


app = create_app()
