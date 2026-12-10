"""Application configuration and path resolution."""

from __future__ import annotations

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")


class Settings:
    APP_NAME: str = "Autonomous Real Estate Investment Intelligence"
    APP_VERSION: str = "2.0.0"
    API_PREFIX: str = "/api"

    ROOT_DIR: Path = ROOT_DIR
    DATA_PROCESSED_DIR: Path = Path(os.getenv("DATA_PROCESSED_DIR", str(ROOT_DIR / "data" / "processed")))
    DATA_REPORTS_DIR: Path = Path(os.getenv("DATA_REPORTS_DIR", str(ROOT_DIR / "data" / "reports")))
    AGENT4_DIR: Path = ROOT_DIR / "agent4"
    COMPS_PROJECT_DIR: Path = ROOT_DIR / "comps_agent_project"
    PERSON2_DIR: Path = ROOT_DIR / "agentic_ai_depi_person_two-main"

    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{(ROOT_DIR / 'backend' / 'real_estate_intelligence.db').as_posix()}")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ENABLE_WEB_SEARCH: bool = os.getenv("ENABLE_WEB_SEARCH", "false").lower() in ("1", "true", "yes")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    CORS_ORIGINS: list[str] = [
        o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000").split(",") if o.strip()
    ]


settings = Settings()


def configure_logging() -> logging.Logger:
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    return logging.getLogger("real_estate_ai")
