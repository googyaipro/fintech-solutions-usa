"""Tests for Telegram report dispatch and inline dashboard URL validation."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from fintech_core.config import get_settings
from fintech_core.models import TelegramReportRequest
from fintech_core.services.financial_engine import process_transaction_batch
from fintech_core.services.telegram_service import (
    _is_public_telegram_url,
    dispatch_executive_report,
    render_pnl_chart_png,
)


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://localhost:8000", False),
        ("http://localhost:8000", False),
        ("http://127.0.0.1:8000", False),
        ("http://0.0.0.0:8000", False),
        ("http://192.168.1.50:8000", False),
        ("http://app:8000", False),
        ("http://dashboard.local", False),
        ("ftp://example.com", False),
        ("", False),
        ("https://fintech.example.com", True),
        ("http://app.googyaipro.ru/dashboard", True),
    ],
)
def test_is_public_telegram_url(url: str, expected: bool) -> None:
    """Reject localhost/private/invalid URLs so Telegram Bot API never fails dispatch."""
    assert _is_public_telegram_url(url) is expected


@pytest.mark.asyncio
async def test_dispatch_omits_inline_button_on_localhost(monkeypatch: pytest.MonkeyPatch) -> None:
    """When TELEGRAM_WEBHOOK_BASE_URL points to localhost, omit reply_markup and still send."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456:fake-test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999999")
    monkeypatch.setenv("TELEGRAM_WEBHOOK_BASE_URL", "https://localhost:8000")
    get_settings.cache_clear()

    ingest, _, _ = process_transaction_batch(
        [
            {
                "tx_id": "1",
                "date": "2026-12-01",
                "type": "INCOME",
                "amount": 120000,
                "currency": "USD",
            }
        ],
        live_rates=None,
        locale="en",
    )

    mock_bot = MagicMock()
    mock_bot.send_photo = AsyncMock(return_value=MagicMock())
    mock_bot.session.close = AsyncMock()

    with patch("fintech_core.services.telegram_service.Bot", return_value=mock_bot):
        req = TelegramReportRequest(
            company_name="CyberSphere",
            period="November 2026",
            locale="en",
            financial_summary=ingest.financial_summary,
            ai_audit_report="Executive summary text",
        )
        res = await dispatch_executive_report(req)

    assert res["status"] == "success"
    mock_bot.send_photo.assert_awaited_once()
    assert mock_bot.send_photo.await_args is not None
    assert mock_bot.send_photo.await_args.kwargs["reply_markup"] is None


@pytest.mark.asyncio
async def test_dispatch_attaches_inline_button_on_public_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When TELEGRAM_WEBHOOK_BASE_URL is a public domain, include InlineKeyboardMarkup."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456:fake-test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999999")
    monkeypatch.setenv("TELEGRAM_WEBHOOK_BASE_URL", "https://fintech.example.com")
    get_settings.cache_clear()

    ingest, _, _ = process_transaction_batch(
        [
            {
                "tx_id": "1",
                "date": "2026-12-01",
                "type": "INCOME",
                "amount": 120000,
                "currency": "USD",
            }
        ],
        live_rates=None,
        locale="ru",
    )

    mock_bot = MagicMock()
    mock_bot.send_photo = AsyncMock(return_value=MagicMock())
    mock_bot.session.close = AsyncMock()

    with patch("fintech_core.services.telegram_service.Bot", return_value=mock_bot):
        req = TelegramReportRequest(
            company_name="CyberSphere",
            period="November 2026",
            locale="ru",
            financial_summary=ingest.financial_summary,
            ai_audit_report="Краткое резюме",
        )
        res = await dispatch_executive_report(req)

    assert res["status"] == "success"
    assert mock_bot.send_photo.await_args is not None
    markup = mock_bot.send_photo.await_args.kwargs["reply_markup"]
    assert markup is not None
    assert markup.inline_keyboard[0][0].url == "https://fintech.example.com"


@pytest.mark.parametrize("locale", ["en", "ru", "he"])
def test_render_pnl_chart_png_returns_valid_png(locale: str) -> None:
    """Ensure Pillow chart rendering outputs a valid PNG without numpy/matplotlib."""
    ingest, _, _ = process_transaction_batch(
        [
            {
                "tx_id": "1",
                "date": "2026-12-01",
                "type": "INCOME",
                "amount": 150000,
                "currency": "USD",
            },
            {
                "tx_id": "2",
                "date": "2026-12-01",
                "type": "EXPENSE",
                "amount": 55000,
                "currency": "USD",
            },
        ],
        live_rates=None,
        locale=locale,  # type: ignore[arg-type]
    )
    png_bytes = render_pnl_chart_png(
        company_name="CyberSphere",
        period="November 2026",
        summary=ingest.financial_summary,
        locale=locale,  # type: ignore[arg-type]
    )
    assert png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(png_bytes) > 5000
