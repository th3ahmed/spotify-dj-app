"""Shared FastAPI dependencies: DB session, session auth, bearer token auth."""
from fastapi import HTTPException, Request, status

from app.auth.session import verify_session_token
from app.auth.tokens import verify_ingest_token
from app.config import get_settings
from app.db import get_db

__all__ = ["get_db"]


def require_session(request: Request) -> str:
    """Require a valid session cookie. Returns the username. Raises 401 if missing/invalid."""
    settings = get_settings()
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    username = verify_session_token(token) if token else None
    if not username:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return username


def require_ingest_token(request: Request) -> None:
    """Require a valid bearer token for ingestion endpoints."""
    auth_header = request.headers.get("Authorization", "")
    token = None
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
    if not verify_ingest_token(token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid ingest token")
