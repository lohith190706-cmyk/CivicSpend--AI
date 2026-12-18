"""SQLAlchemy engine, connection pooling, and session lifecycle management."""

import logging
from collections.abc import Generator
from typing import Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


def create_db_engine(settings: Settings | None = None) -> Engine:
    """Create a SQLAlchemy engine with conservative connection pool settings."""
    cfg = settings or get_settings()
    url = cfg.sqlalchemy_database_url

    engine_kwargs: dict[str, Any] = {
        "pool_pre_ping": True,
        "pool_recycle": cfg.DB_POOL_RECYCLE,
        "echo": False,
    }

    if url.startswith("postgresql"):
        engine_kwargs.update(
            {
                "pool_size": cfg.DB_POOL_SIZE,
                "max_overflow": cfg.DB_MAX_OVERFLOW,
                "pool_timeout": cfg.DB_POOL_TIMEOUT,
                "connect_args": {"connect_timeout": cfg.DB_CONNECT_TIMEOUT},
            }
        )

    return create_engine(url, **engine_kwargs)


engine: Engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure it is closed after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_health(target_engine: Engine | None = None) -> dict[str, Any]:
    """Verify PostgreSQL connectivity without leaking connection credentials."""
    db_engine = target_engine or engine
    try:
        with db_engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {
            "connected": True,
            "status": "connected",
            "detail": "PostgreSQL connection verified.",
        }
    except SQLAlchemyError as exc:
        logger.warning("Database health check failed: %s", type(exc).__name__)
        return {
            "connected": False,
            "status": "disconnected",
            "detail": "PostgreSQL database is unreachable.",
        }
