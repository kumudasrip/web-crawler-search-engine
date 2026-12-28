import hmac
import os

from fastapi import Header, HTTPException, status


def require_crawl_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    """Protect crawl-management endpoints with a constant-time API-key check."""
    configured_key = os.getenv("CRAWL_API_KEY", "").strip()
    app_env = os.getenv("APP_ENV", "development").lower()
    if not configured_key:
        if app_env in {"production", "prod", "staging"}:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Crawl API authentication is not configured",
            )
        return

    if not x_api_key or not hmac.compare_digest(x_api_key, configured_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing crawl API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
