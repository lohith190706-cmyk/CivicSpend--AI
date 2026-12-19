"""HTTP client for communicating with the CivicSpend AI FastAPI backend."""

import os
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

DEFAULT_API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")


def fetch_backend_endpoint(
    path: str,
    base_url: str = DEFAULT_API_BASE_URL,
    timeout: float = 3.0,
) -> dict[str, Any]:
    """Fetch JSON from a backend GET endpoint and return a structured result."""
    url = f"{base_url}{path}"
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.get(url)
            response.raise_for_status()
            return {"ok": True, "status_code": response.status_code, "data": response.json()}
    except httpx.ConnectError:
        return {
            "ok": False,
            "status_code": None,
            "error": "Backend service is unreachable. Ensure FastAPI is running.",
        }
    except httpx.TimeoutException:
        return {
            "ok": False,
            "status_code": None,
            "error": "Request to backend service timed out.",
        }
    except httpx.HTTPStatusError as exc:
        return {
            "ok": False,
            "status_code": exc.response.status_code,
            "error": f"Backend returned HTTP {exc.response.status_code}.",
        }
    except Exception as exc:
        return {
            "ok": False,
            "status_code": None,
            "error": f"Unexpected client error: {type(exc).__name__}",
        }


def post_backend_endpoint(
    path: str,
    payload: dict[str, Any],
    base_url: str = DEFAULT_API_BASE_URL,
    timeout: float = 5.0,
) -> dict[str, Any]:
    """Send a JSON POST request to a backend endpoint and return a structured result."""
    url = f"{base_url}{path}"
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(url, json=payload)
            data = response.json() if response.content else {}
            if response.is_success:
                return {"ok": True, "status_code": response.status_code, "data": data}
            detail = data.get("detail") or data.get("error", {}).get("message") or f"HTTP {response.status_code}"
            return {"ok": False, "status_code": response.status_code, "error": str(detail), "data": data}
    except httpx.ConnectError:
        return {"ok": False, "status_code": None, "error": "Backend service is unreachable."}
    except httpx.TimeoutException:
        return {"ok": False, "status_code": None, "error": "Request to backend service timed out."}
    except Exception as exc:
        return {"ok": False, "status_code": None, "error": f"Unexpected client error: {type(exc).__name__}"}
