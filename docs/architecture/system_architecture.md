# System Architecture — CivicSpend AI (V1.0)

## Architectural Principles

1. **Strict Separation of Concerns**: Presentation (`frontend/`), API & business orchestration (`backend/app/`), and persistence (`backend/app/database/` & `alembic/`) are decoupled.
2. **Configuration Validation**: All runtime settings are validated at startup via Pydantic Settings (`app/core/config.py`).
3. **Honest Observability**: Health endpoints verify actual PostgreSQL connectivity (`SELECT 1`) and report `degraded` if the database is unreachable.
4. **Secret Hygiene**: Credentials are injected via environment variables and never returned in API payloads or logs.

## Architecture Diagram

```mermaid
flowchart LR
    User["Analyst / Stakeholder"] -->|"HTTP :8501"| UI["Streamlit Frontend\n(frontend/app.py)"]
    UI -->|"GET /health\nGET /api/v1/health\nGET /api/v1/system/info"| API["FastAPI Backend\n(Uvicorn :8000)"]

    subgraph Backend["backend/app/"]
        API --> Routes["API Routes\n(api/routes/)"]
        Routes --> Services["Service Layer\n(services/)"]
        Services --> DB["SQLAlchemy 2.x Engine\n& Session Pool"]
        API -.-> Core["Core Config, Logging,\nException Handlers"]
    end

    DB -->|"TCP :5432\n(Internal Bridge Network)"| PG[("PostgreSQL 16\nPersistent Volume")]
    Alembic["Alembic Migrations\n(backend/alembic/)"] -.->|"Schema Versioning"| PG
```

## Request Lifecycle

1. Incoming HTTP requests enter FastAPI via Uvicorn.
2. Global exception handlers (`app/core/exceptions.py`) guarantee consistent JSON error envelopes.
3. Thin route handlers delegate to service functions (`app/services/`).
4. Database checks use SQLAlchemy's pooled engine (`app/database/session.py`) with conservative timeouts.
