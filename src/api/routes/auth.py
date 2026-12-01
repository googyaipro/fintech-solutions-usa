"""Dashboard authentication routes using signed HttpOnly cookies."""

from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, Field

from fintech_core.config import get_settings
from fintech_core.i18n import normalize_locale, translate
from fintech_core.security.auth import (
    SESSION_COOKIE_NAME,
    check_login_rate_limit,
    clear_failed_logins,
    create_session_token,
    is_demo_credentials_enabled,
    record_failed_login,
    verify_login_credentials,
    verify_session_token,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class LoginRequest(BaseModel):
    """Credentials submitted from the dashboard sign-in form."""

    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=256)


class AuthStateResponse(BaseModel):
    """Current dashboard session status returned to the SPA."""

    authenticated: bool
    username: str | None = None
    demo_mode: bool = False


@router.get("/me", response_model=AuthStateResponse)
async def get_auth_status(request: Request) -> AuthStateResponse:
    """Return active session username and whether default demo credentials are enabled."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    username = verify_session_token(token)
    return AuthStateResponse(
        authenticated=username is not None,
        username=username,
        demo_mode=is_demo_credentials_enabled(),
    )


def _get_client_ip(request: Request) -> str:
    cf_ip = request.headers.get("cf-connecting-ip", "").strip()
    if cf_ip:
        return cf_ip
    xff = request.headers.get("x-forwarded-for", "")
    if xff:
        first_ip = xff.split(",")[0].strip()
        if first_ip:
            return first_ip
    return request.client.host if request.client else "unknown"


@router.post("/login", response_model=AuthStateResponse)
async def login_dashboard(
    payload: LoginRequest,
    request: Request,
    response: Response,
    lang: str | None = Query(default=None),
    accept_language: str | None = Header(default=None),
) -> AuthStateResponse:
    """Verify credentials in constant time and issue an HttpOnly signed session cookie."""
    locale = normalize_locale(lang or accept_language)
    client_ip = _get_client_ip(request)
    check_login_rate_limit(client_ip, locale=locale)

    if not verify_login_credentials(payload.username, payload.password):
        record_failed_login(client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=translate("errors.auth.invalidCredentials", locale=locale),
        )

    clear_failed_logins(client_ip)
    clean_user = payload.username.strip()
    token = create_session_token(clean_user)
    settings = get_settings()
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.auth_session_ttl_seconds,
        httponly=True,
        samesite="lax",
        secure=True,
        path="/",
    )
    return AuthStateResponse(
        authenticated=True,
        username=clean_user,
        demo_mode=is_demo_credentials_enabled(),
    )


@router.post("/logout", response_model=AuthStateResponse)
async def logout_dashboard(response: Response) -> AuthStateResponse:
    """Revoke dashboard session cookie cleanly."""
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        secure=True,
        samesite="lax",
    )
    return AuthStateResponse(
        authenticated=False,
        username=None,
        demo_mode=is_demo_credentials_enabled(),
    )
