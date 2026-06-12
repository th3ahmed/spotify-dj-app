"""Login/logout via signed session cookie, single user from env config."""
from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel

from app.auth.session import create_session_token, verify_password
from app.config import get_settings

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(payload: LoginRequest, response: Response):
    settings = get_settings()

    if payload.username != settings.DASHBOARD_USERNAME or not verify_password(
        payload.password, settings.DASHBOARD_PASSWORD_HASH
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_session_token(payload.username)
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.SESSION_MAX_AGE,
        httponly=True,
        samesite="lax",
    )
    return {"status": "ok"}


@router.post("/logout")
def logout(response: Response):
    settings = get_settings()
    response.delete_cookie(settings.SESSION_COOKIE_NAME)
    return {"status": "ok"}
