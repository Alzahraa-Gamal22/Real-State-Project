"""FastAPI Application Entrypoint for Autonomous Real Estate Investment Intelligence."""

from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import get_repo, router
from backend.app.core.config import configure_logging, settings
from backend.app.database.db import init_db

logger = configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing database & preloading cleaned Egyptian real estate dataset...")
    init_db()
    repo = get_repo()
    c = repo.counts()
    logger.info("Loaded %d properties (%d real, %d synthetic).", c["total"], c["real"], c["synthetic"])
    yield
    logger.info("Shutting down FastAPI backend.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Multi-Agent LangGraph Real Estate Investment Intelligence Platform for the Egyptian Market. "
        "Integrates Market Research (Person 2), Vector Comparable Valuation (Person 3), "
        "Financial & Risk Underwriting (Person 4), and Final Investment Decision Synthesis (Person 5)."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
