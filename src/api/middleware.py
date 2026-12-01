"""Security headers, PII log redaction, and request middleware."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

_ENFORCED_CSP = (
    "default-src 'self'; "
    "script-src 'self' 'report-sample'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "frame-ancestors 'none'; "
    "form-action 'self'; "
    "report-to csp-endpoint"
)

_REPORT_ONLY_TT_CSP = "require-trusted-types-for 'script'; report-to csp-endpoint"


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach hardened security headers aligned with modern-web-guidance."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Apply CSP, Reporting-Endpoints, COOP, CORP, and framing defenses."""
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin-allow-popups"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Reporting-Endpoints"] = (
            'default="/api/v1/csp-report", csp-endpoint="/api/v1/csp-report"'
        )
        response.headers["Content-Security-Policy"] = _ENFORCED_CSP
        response.headers["Content-Security-Policy-Report-Only"] = _REPORT_ONLY_TT_CSP
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store, private")
        forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
        if request.url.scheme == "https" or forwarded_proto == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
