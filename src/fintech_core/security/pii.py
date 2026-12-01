"""Zero-Trust security controls: PII redaction, prompt injection defanging, and auth."""

from __future__ import annotations

import hmac
import logging
import re
from pathlib import PurePosixPath, PureWindowsPath

from fastapi import Header, HTTPException, status

from fintech_core.config import get_settings
from fintech_core.i18n import normalize_locale, translate

_ACCOUNT_RE = re.compile(r"\b(\d{6})\d{10}(\d{4})\b")
_CARD_RE = re.compile(r"\b(\d{4})[-\s]?\d{4}[-\s]?\d{4}[-\s]?(\d{4})\b")
_EMAIL_RE = re.compile(r"\b([a-zA-Z0-9._%+-])[a-zA-Z0-9._%+-]*@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})\b")
_PHONE_RE = re.compile(r"(\+?\d{1,3})[\s-]?\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?(\d{2})")
_INJECTION_RE = re.compile(
    r"(?:\b(?:ignore\s+(?:all\s+)?previous\s+instructions|prompt\s+injection|"
    r"jailbreak|disregard|override|act\s+as|forget\s+instructions|"
    r"забудь\s+инструкции|игнорируй\s+(?:все\s+)?инструкции|переопредели\s+инструкции)\b|"
    r"\b(?:system|assistant|developer|user):|"
    r"\[/?inst\]|<\|/?im_(?:start|end)\|>|###\s*(?:system|instruction))",
    re.IGNORECASE,
)
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_UNSAFE_FILENAME_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]')


def mask_pii(text: str) -> str:
    """Redact bank account numbers, payment cards, emails, and phone numbers in text."""
    redacted = _ACCOUNT_RE.sub(r"\1******\2", text)
    redacted = _CARD_RE.sub(r"\1-****-****-\2", redacted)
    redacted = _EMAIL_RE.sub(r"\1***@\2", redacted)
    return _PHONE_RE.sub(r"\1-***-***-**\2", redacted)


class PIIRedactingFilter(logging.Filter):
    """Logging filter that strips sensitive financial and personal identifiers."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Mask PII patterns inside formatted log messages."""
        if isinstance(record.msg, str):
            record.msg = mask_pii(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    mask_pii(arg) if isinstance(arg, str) else arg for arg in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    key: mask_pii(val) if isinstance(val, str) else val
                    for key, val in record.args.items()
                }
        return True


def defang_prompt_injection(text: str, max_len: int = 400) -> str:
    """Neutralize untrusted ledger directives before passing telemetry into LLM prompts."""
    if not text:
        return ""
    cleaned = _INJECTION_RE.sub("[DEFANGED_DIRECTIVE]", text)
    cleaned = re.sub(r"[<>{}\\]", "", cleaned)
    return _CONTROL_CHARS_RE.sub("", cleaned).strip()[:max_len]


def sanitize_ledger_text(text: str, max_len: int = 255) -> str:
    """Strip control characters and enforce bounded length on transaction strings."""
    return _CONTROL_CHARS_RE.sub("", text).strip()[:max_len]


def sanitize_filename(raw_name: str | None, default: str = "statement") -> str:
    """Strip directory traversal paths, HTML chars, and control characters from filename."""
    if not raw_name:
        return default
    base = PureWindowsPath(PurePosixPath(raw_name).name).name
    cleaned = _UNSAFE_FILENAME_RE.sub("_", base).strip(". ")
    return cleaned[:80] or default


async def verify_api_key(
    x_fintech_api_key: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
    accept_language: str | None = Header(default=None),
) -> str:
    """Verify Zero-Trust API key using constant-time comparison."""
    settings = get_settings()
    locale = normalize_locale(accept_language)

    candidate = x_fintech_api_key
    if not candidate and authorization and authorization.startswith("Bearer "):
        candidate = authorization.removeprefix("Bearer ").strip()

    expected = settings.fintech_api_key
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=translate("errors.serverError", locale=locale),
        )

    if not candidate or not hmac.compare_digest(candidate, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=translate("errors.unauthorized", locale=locale),
        )
    return candidate
