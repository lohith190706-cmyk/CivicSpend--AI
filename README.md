# CivicSpend AI

**AI-Powered Public Procurement Analytics & Intelligence Platform — Version 3.0 (Exploratory Data Analysis & Statistical Intelligence)**

## 1. Project Introduction

CivicSpend AI is a modular, production-oriented platform designed to analyze authentic public procurement datasets and deliver structured expenditure intelligence.
- **V1.0** established the FastAPI backend, PostgreSQL/Alembic foundation, Streamlit UI shell, Docker configuration, and Pytest suite.
- **V2.0** added the authentic public procurement data acquisition, profiling, validation, and PostgreSQL staging pipeline using **World Bank Procurement Notices (`DS00979`)**.
- **V3.0** delivers reproducible data cleaning, Exploratory Data Analysis (EDA), descriptive & inferential statistical intelligence, 12 publication-grade visualizations, `/api/v1/analytics/*` endpoints, and the interactive **Analytics Dashboard** in Streamlit.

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

Available V1.0 & V2.0 endpoints:
- `GET /health` — Application liveness, name, and version.
- `GET /api/v1/health` — API health and live PostgreSQL connectivity status.
- `GET /api/v1/system/info` — Non-sensitive runtime and capability metadata.
- `GET /api/v1/datasets` — Registered authentic procurement datasets.
- `GET /api/v1/datasets/status` — Local availability, validation summary, and PostgreSQL record counts.
- `GET /api/v1/ingestion/history` — Recent ingestion runs.
- `POST /api/v1/ingestion/run` — Trigger controlled background acquisition & ingestion.

## 12. Data Acquisition & Integration Workflow (V2.0)

**Primary Authentic Dataset**: World Bank Procurement Notices (`DS00979`, Resource `RS00909`) — [Finances One Portal](https://financesone.worldbank.org/procurement-notice/DS00979) (CC BY 4.0).

```powershell
# 1. Download authentic procurement notices (default: 2,000 most recent records)
python scripts/download_data.py --limit 2000 --batch-size 500

# 2. Inspect dataset structure, missingness, and duplicates
python scripts/inspect_data.py

# 3. Validate records and separate valid vs. rejected rows
python scripts/validate_data.py

# 4. Ingest validated records into PostgreSQL (dataset_metadata, ingestion_runs, procurement_staging)
python scripts/ingest_data.py
```

See [docs/dataset_sources.md](docs/dataset_sources.md), [docs/data_dictionary.md](docs/data_dictionary.md), [docs/data_quality_report.md](docs/data_quality_report.md), [docs/ingestion_architecture.md](docs/ingestion_architecture.md), and [docs/ingestion_workflow.md](docs/ingestion_workflow.md) for full details.

## 13. Testing Instructions

Run the automated Pytest suite from `backend/` (and root `tests/` for pipeline tests):

```powershell
cd backend
pytest
cd ..
pytest tests
```

## 14. Version Roadmap

- **V1.0**: Foundation & Architecture Setup (FastAPI, PostgreSQL/Alembic, Streamlit shell, Docker, Pytest, Documentation).
- **V2.0**: Real-World Data Acquisition & Integration (World Bank DS00979 pipeline, validation, PostgreSQL staging, Data Management UI).
- **V3.0 (Current)**: Exploratory Data Analysis & Statistical Intelligence (reproducible cleaning, descriptive & inferential stats, 12 visualizations, `/api/v1/analytics/*` endpoints, Analytics Dashboard, EDA notebook).
- **V4.0+ (Planned)**: Machine Learning Anomaly Detection, Power BI Integration, & RAG Document Intelligence.

## 15. V3.0 EDA & Statistical Intelligence Commands

```powershell
# Run reproducible V3.0 cleaning, statistics, and 12-chart EDA pipeline
python scripts/clean_data.py
python scripts/generate_statistics.py
python scripts/generate_eda.py
```

See [docs/v3_eda_report.md](docs/v3_eda_report.md), [docs/v3_statistical_analysis.md](docs/v3_statistical_analysis.md), [docs/v3_visualization_guide.md](docs/v3_visualization_guide.md), and [docs/v3_key_findings.md](docs/v3_key_findings.md).

## 16. Current Limitations

- `DS00979` tracks procurement notices and does not contain monetary contract award values (notice counts must not be interpreted as government expenditure).
- ML anomaly detection, predictive forecasting, Power BI dashboards, and RAG/LLM features are deferred to V4.0+.
- When PostgreSQL is running (verified on PostgreSQL 17.12, database `civicspend`, user `civicspend_app`), V3.0 analytics endpoints query `procurement_staging` directly (`data_source: "postgresql"`). When PostgreSQL is offline, endpoints fall back to `data/processed/cleaned_procurement_data.csv` and report `database_connected: false`.
