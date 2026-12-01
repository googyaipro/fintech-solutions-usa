"""Telegram report dispatch routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from fintech_core.models import TelegramReportRequest
from fintech_core.security.auth import require_ui_session
from fintech_core.security.pii import verify_api_key
from fintech_core.services.telegram_service import dispatch_executive_report

router = APIRouter(prefix="/api/v1", tags=["reports"])


@router.post("/reports/telegram")
async def external_telegram_report(
    payload: TelegramReportRequest,
    _: str = Depends(verify_api_key),
) -> dict[str, Any]:
    """External API endpoint to generate local PNG chart and dispatch to Telegram."""
    return await dispatch_executive_report(payload)


@router.post("/ui/reports/telegram")
async def ui_telegram_report(
    payload: TelegramReportRequest,
    _: str = Depends(require_ui_session),
) -> dict[str, Any]:
    """First-party dashboard button action dispatching chart and summary to Telegram."""
    return await dispatch_executive_report(payload)
