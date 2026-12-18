# Database Architecture — CivicSpend AI (V1.0)

## Overview

Version 1.0 establishes the PostgreSQL connectivity, connection pooling, session lifecycle, and Alembic migration infrastructure without introducing premature procurement domain tables.

## Engine & Connection Pooling

Configured in `backend/app/database/session.py`:
- **Driver**: `psycopg` (Psycopg 3 binary) via `postgresql+psycopg://`.
- **Pool Pre-Ping**: Enabled (`pool_pre_ping=True`) to detect stale connections before checkout.
- **Conservative Pool Defaults**:
  - `DB_POOL_SIZE = 5`
  - `DB_MAX_OVERFLOW = 5`
  - `DB_POOL_TIMEOUT = 30` seconds
  - `DB_POOL_RECYCLE = 1800` seconds
  - `DB_CONNECT_TIMEOUT = 5` seconds

## Session Lifecycle

`get_db()` yields a SQLAlchemy `Session` per request and guarantees `db.close()` in a `finally` block.

## Migrations (Alembic)

- Configuration: `backend/alembic.ini` and `backend/alembic/env.py`.
- `env.py` resolves `sqlalchemy.url` dynamically from `app.core.config.get_settings().sqlalchemy_database_url` and binds `target_metadata` to `app.models.Base.metadata`.
- No hardcoded database credentials exist in `alembic.ini`.

## Degraded Startup Behavior

When `ALLOW_START_WITHOUT_DB=true` (default for local development), the backend logs a warning if PostgreSQL is unreachable at startup and reports `status: "degraded"` on `/api/v1/health`. When `false`, startup raises `DatabaseConnectionError`.
