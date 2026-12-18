# CivicSpend AI

**AI-Powered Public Procurement Analytics & Intelligence Platform — Version 1.0 (Foundation Release)**

## 1. Project Introduction

CivicSpend AI is a modular, production-oriented platform designed to analyze authentic public procurement datasets and deliver structured expenditure intelligence. Version 1.0 establishes the clean architectural, backend, database, frontend, containerization, and testing foundation required to support future analytics, business intelligence, machine learning, and document intelligence capabilities.

## 2. Problem Statement

Public procurement data is often fragmented across portals, inconsistent in schema, and difficult for analysts, auditors, and civic stakeholders to inspect systematically. Without a reliable engineering foundation—validated configuration, reproducible database migrations, clean API boundaries, and honest health observability—downstream analytics and AI models become brittle and untrustworthy.

## 3. Project Objectives

CivicSpend AI is designed to progressively support:
- Government expenditure pattern analysis
- Department-wise spending visibility
- Vendor performance and contract distribution tracking
- Procurement trend monitoring
- Unusual expenditure pattern detection
- Procurement document intelligence (RAG & conversational analytics)

Version 1.0 delivers the **core platform foundation only**, intentionally deferring data ingestion, analytics, ML, and LLM integrations to V2.0+.

## 4. Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Backend API** | Python 3.12+, FastAPI, Uvicorn, Pydantic v2, pydantic-settings |
| **Database & ORM** | PostgreSQL 16, SQLAlchemy 2.x, Psycopg 3, Alembic |
| **Frontend UI** | Streamlit, httpx |
| **Testing** | Pytest, FastAPI TestClient |
| **DevOps & Packaging** | Docker, Docker Compose, Git |

## 5. Architecture Overview

CivicSpend AI follows a layered, service-oriented architecture:
- **Streamlit Frontend (`frontend/`)**: Provides the user-facing dashboard shell and queries the FastAPI backend over HTTP.
- **FastAPI Backend (`backend/app/`)**: Exposes versioned REST endpoints (`/api/v1/...`), validates configuration via Pydantic Settings, emits structured JSON logs, and handles errors centrally.
- **PostgreSQL & Alembic (`backend/alembic/`)**: Manages relational persistence with conservative connection pooling and versioned schema migrations.

See [docs/architecture/system_architecture.md](docs/architecture/system_architecture.md) for the full Mermaid architecture diagram.

## 6. Folder Structure

```text
CivicSpend-AI/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   └── router.py
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── tests/
│   ├── alembic/
│   ├── alembic.ini
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── components/
│   ├── pages/
│   ├── utils/
│   ├── app.py
│   └── requirements.txt
├── data/
│   ├── raw/
│   ├── processed/
│   └── documentation/
├── docs/
│   ├── architecture/
│   ├── development/
│   └── project/
├── notebooks/
├── scripts/
├── tests/
├── .env.example
├── .gitignore
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
├── LICENSE
└── README.md
```

## 7. Installation Instructions

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

# 2. Install backend and frontend dependencies
pip install -r backend/requirements.txt
pip install -r frontend/requirements.txt
```

## 8. Environment Configuration

Copy `.env.example` to `.env` and update values for your local or containerized environment:

```bash
cp .env.example .env
```

Key variables:
- `APP_ENV`: `development`, `staging`, or `production`
- `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`
- `ALLOW_START_WITHOUT_DB`: When `true`, the backend starts in degraded mode if PostgreSQL is unreachable and honestly reports `disconnected` in `/api/v1/health`.

Never commit `.env` or real credentials to Git.

## 9. Local Development Commands

**Start the FastAPI backend** (from `backend/`):
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Start the Streamlit frontend** (from `frontend/`):
```bash
streamlit run app.py
```

## 10. Docker Setup

Start PostgreSQL and the FastAPI backend with Docker Compose:

```bash
# Build and start services in detached mode
docker compose up -d --build

# View logs
docker compose logs -f backend

# Stop and remove containers (preserves PostgreSQL volume)
docker compose down
```

PostgreSQL is isolated on the internal `civicspend_net` bridge network and is not exposed publicly on host ports by default.

## 11. API Documentation Instructions

When the FastAPI backend is running, interactive API documentation is available at:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`

Available V1.0 endpoints:
- `GET /health` — Application liveness, name, and version.
- `GET /api/v1/health` — API health and live PostgreSQL connectivity status.
- `GET /api/v1/system/info` — Non-sensitive runtime and capability metadata.

## 12. Testing Instructions

Run the automated Pytest suite from `backend/`:

```bash
pytest
```

## 13. Version Roadmap

- **V1.0 (Current)**: Foundation & Architecture Setup (FastAPI, PostgreSQL/Alembic, Streamlit shell, Docker, Pytest, Documentation).
- **V2.0**: Authentic Procurement Data Ingestion, Normalized Schema, & SQL Analytics / EDA.
- **V3.0**: Interactive Analytics Dashboards, Power BI Integration, & ML Anomaly Detection.
- **V4.0**: RAG Pipeline, Vector Store, & Conversational Procurement Intelligence.

## 14. Current Limitations

- No procurement datasets or analytical tables are loaded in V1.0.
- No ML, RAG, or LLM integrations are implemented yet.
- The Streamlit UI serves as a structural shell and live system status monitor.
- If PostgreSQL is not running locally, the backend operates in `degraded` database status mode when `ALLOW_START_WITHOUT_DB=true`.
