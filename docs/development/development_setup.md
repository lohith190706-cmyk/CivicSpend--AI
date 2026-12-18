# Development Setup Guide — CivicSpend AI

## Prerequisites
- Python 3.12+ (verified on Python 3.13.3)
- Git
- Docker & Docker Compose (optional for containerized PostgreSQL/backend)

## Local Setup

1. **Create virtual environment**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies**:
   ```powershell
   pip install -r backend/requirements.txt
   pip install -r frontend/requirements.txt
   ```

3. **Configure environment**:
   ```powershell
   Copy-Item .env.example .env
   ```

4. **Run automated tests**:
   ```powershell
   cd backend
   pytest
   ```

5. **Run backend & frontend locally**:
   ```powershell
   # Terminal 1 (from backend/)
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

   # Terminal 2 (from frontend/)
   streamlit run app.py
   ```
