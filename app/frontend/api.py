"""Server-side HTTP client for the separately hosted FastAPI service."""

import os
from typing import Any

import httpx

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT_SECONDS = float(os.getenv("API_TIMEOUT_SECONDS", "15"))
# Measured cold-start inference (~9.0s for lazy sklearn/pandas/joblib load) requires >= 15s bound.
INFERENCE_TIMEOUT_SECONDS = max(TIMEOUT_SECONDS, 15.0)


async def api_get(path: str, timeout_seconds: float | None = None) -> tuple[dict[str, Any] | None, str | None]:
    effective_timeout = timeout_seconds if timeout_seconds is not None else TIMEOUT_SECONDS
    try:
        async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=effective_timeout) as client:
            response = await client.get(path)
            response.raise_for_status()
            return response.json(), None
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:240] or f"HTTP {exc.response.status_code}"
        return None, detail
    except (httpx.TimeoutException, httpx.RequestError) as exc:
        return None, f"The research API is unavailable ({exc.__class__.__name__})."


async def api_post(
    path: str,
    payload: dict[str, Any],
    timeout_seconds: float | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    effective_timeout = timeout_seconds if timeout_seconds is not None else INFERENCE_TIMEOUT_SECONDS
    try:
        async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=effective_timeout) as client:
            response = await client.post(path, json=payload)
            response.raise_for_status()
            return response.json(), None
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("detail", exc.response.text[:240])
            if isinstance(detail, list):
                msgs = [str(item.get("msg", "")).replace("Value error, ", "") for item in detail if isinstance(item, dict)]
                detail = "; ".join(m for m in msgs if m) or exc.response.text[:240]
        except ValueError:
            detail = exc.response.text[:240]
        return None, str(detail)
    except (httpx.TimeoutException, httpx.RequestError) as exc:
        return None, f"The research API is unavailable ({exc.__class__.__name__})."
