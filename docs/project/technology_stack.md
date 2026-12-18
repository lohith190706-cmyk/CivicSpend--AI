# Technology Stack — CivicSpend AI (V1.0)

## Backend
- **Python 3.12+**: Core runtime language.
- **FastAPI**: High-performance ASGI web framework with automatic OpenAPI/Swagger generation.
- **Uvicorn**: ASGI server for running FastAPI in development and production containers.
- **SQLAlchemy 2.x**: Modern Python ORM and database toolkit with explicit session management.
- **Pydantic v2 & pydantic-settings**: Schema validation and typed environment configuration.
- **Alembic**: Database schema migration management.
- **Psycopg 3**: Modern PostgreSQL adapter for Python.

## Database
- **PostgreSQL 16**: Primary relational database for structured procurement records (V2+).

## Frontend
- **Streamlit**: Rapid, clean Python web UI for data and intelligence applications.
- **httpx**: Synchronous/asynchronous HTTP client for backend API communication.

## DevOps & Quality
- **Docker & Docker Compose**: Containerized backend and isolated PostgreSQL service.
- **Pytest**: Automated unit and integration testing framework.
- **Git & GitHub**: Version control and collaboration.
