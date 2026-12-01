"""Signed HttpOnly cookie authentication and brute-force defense for the CFO dashboard."""

from __future__ import annotations

import base64
import hmac
import json
import secrets
import time
from collections import defaultdict
from hashlib import sha256

from fastapi import Header, HTTPException, Query, Request, status

from fintech_core.config import get_settings
from fintech_core.i18n import normalize_locale, translate

SESSION_COOKIE_NAME = "fintech_session"
_PROCESS_FALLBACK_SECRET = secrets.token_bytes(32)
_FAILED_ATTEMPTS: dict[str, list[float]] = defaultdict(list)
_MAX_FAILURES_PER_WINDOW = 10
_WINDOW_SECONDS = 60.0


def clear_login_rate_limiter() -> None:
    """Clear in-memory failed login counters (used by test suites)."""
    _FAILED_ATTEMPTS.clear()


def _get_signing_key() -> bytes:
    settings = get_settings()
    if settings.auth_session_secret:
        return settings.auth_session_secret.encode("utf-8")
    if settings.fintech_api_key:
        return settings.fintech_api_key.encode("utf-8")
    return _PROCESS_FALLBACK_SECRET


def is_demo_credentials_enabled() -> bool:
    """Return True when default demo:demo credentials remain active."""
    settings = get_settings()
    return hmac.compare_digest(settings.auth_username, "demo") and hmac.compare_digest(
        settings.auth_password, "demo"
    )


def verify_login_credentials(username: str, password: str) -> bool:
    """Validate username and password using constant-time HMAC comparison."""
    settings = get_settings()
    expected_user = settings.auth_username.encode("utf-8")
    expected_pass = settings.auth_password.encode("utf-8")
    user_ok = hmac.compare_digest(username.strip().encode("utf-8"), expected_user)
    pass_ok = hmac.compare_digest(password.encode("utf-8"), expected_pass)
    return user_ok and pass_ok


def check_login_rate_limit(client_ip: str, *, locale: str) -> None:
    """Reject repeated failed login attempts within a sliding 60-second window."""
    now = time.monotonic()
    if len(_FAILED_ATTEMPTS) > 1000:
        stale_ips = [
            ip
            for ip, timestamps in _FAILED_ATTEMPTS.items()
            if not any(now - ts < _WINDOW_SECONDS for ts in timestamps)
        ]
        for ip in stale_ips:
            _FAILED_ATTEMPTS.pop(ip, None)

    recent = [ts for ts in _FAILED_ATTEMPTS.get(client_ip, []) if now - ts < _WINDOW_SECONDS]
    if recent:
        _FAILED_ATTEMPTS[client_ip] = recent
    else:
        _FAILED_ATTEMPTS.pop(client_ip, None)

    if len(recent) >= _MAX_FAILURES_PER_WINDOW:
        norm_locale = normalize_locale(locale)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=translate("errors.auth.tooManyAttempts", locale=norm_locale),
        )


def record_failed_login(client_ip: str) -> None:
    """Record a failed login timestamp for throttling."""
    _FAILED_ATTEMPTS[client_ip].append(time.monotonic())


def clear_failed_logins(client_ip: str) -> None:
    """Clear failure counter for client IP after successful login."""
    _FAILED_ATTEMPTS.pop(client_ip, None)


def create_session_token(username: str) -> str:
    """Issue an HMAC-SHA256 signed stateless session token."""
    settings = get_settings()
    exp = int(time.time()) + settings.auth_session_ttl_seconds
    payload = {"sub": username, "exp": exp}
    payload_b64 = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    sig = hmac.new(_get_signing_key(), payload_b64.encode("ascii"), sha256).hexdigest()
    return f"{payload_b64}.{sig}"


def verify_session_token(token: str | None) -> str | None:
    """Validate signature and expiry of a session cookie; return username or None."""
    if not token or "." not in token:
        return None
    payload_b64, sig = token.rsplit(".", 1)
    expected_sig = hmac.new(_get_signing_key(), payload_b64.encode("ascii"), sha256).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return None
    try:
        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        if not isinstance(data, dict):
            return None
        exp = int(data.get("exp", 0))
        sub = data.get("sub")
        if exp < int(time.time()) or not isinstance(sub, str) or not sub:
            return None
        return sub
    except (ValueError, json.JSONDecodeError):
        return None


async def require_ui_session(
    request: Request,
    lang: str | None = Query(default=None),
    accept_language: str | None = Header(default=None),
) -> str:
    """Require valid signed HttpOnly session cookie for interactive dashboard endpoints."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    username = verify_session_token(token)
    if username is None:
        locale = normalize_locale(lang or accept_language)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=translate("errors.auth.sessionRequired", locale=locale),
        )
    return username
