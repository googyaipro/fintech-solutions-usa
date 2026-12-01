"""Multi-jurisdiction privacy (GDPR / CCPA Sec-GPC / 152-FZ) DSAR and CSP routes."""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, Depends, Header, Query, Request
from pydantic import BaseModel

from fintech_core.config import get_settings
from fintech_core.security.auth import require_ui_session
from fintech_core.storage.database import DatabaseManager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["privacy"])


class ConsentPayload(BaseModel):
    """Explicit opt-in user privacy consent payload."""

    subject_id: str = "browser-session"
    analytics_opt_in: bool = False


@router.get("/privacy/policy")
async def get_privacy_policy(
    sec_gpc: str | None = Header(default=None),
) -> dict[str, Any]:
    """Return active multi-jurisdiction privacy configuration and GPC status."""
    settings = get_settings()
    policy: dict[str, Any] = {}
    if settings.privacy_policy_path.is_file():
        policy = json.loads(settings.privacy_policy_path.read_text(encoding="utf-8"))
    return {
        "policy": policy,
        "gpc_signal_detected": sec_gpc == "1",
    }


@router.post("/privacy/consent")
async def record_privacy_consent(
    payload: ConsentPayload,
    request: Request,
    sec_gpc: str | None = Header(default=None),
) -> dict[str, Any]:
    """Record explicit opt-in consent while automatically honoring Sec-GPC: 1."""
    db: DatabaseManager = request.app.state.db
    gpc_active = sec_gpc == "1"
    effective_opt_in = False if gpc_active else payload.analytics_opt_in
    return await db.record_consent(
        subject_id=payload.subject_id,
        analytics_opt_in=effective_opt_in,
        gpc_honored=gpc_active,
    )


@router.get("/privacy/export")
async def dsar_export(
    request: Request,
    _: str = Depends(require_ui_session),
    subject_id: str | None = Query(default=None),
) -> dict[str, Any]:
    """GDPR Art. 15 / 20 machine-readable JSON portability export."""
    db: DatabaseManager = request.app.state.db
    return await db.export_all_user_data(subject_id=subject_id)


@router.delete("/privacy/me")
async def dsar_erase(
    request: Request,
    username: str = Depends(require_ui_session),
    subject_id: str | None = Query(default=None),
    confirm_full_wipe: bool = Query(default=False),
) -> dict[str, Any]:
    """GDPR Art. 17 / 152-FZ hard erasure of stored snapshots and consent logs."""
    db: DatabaseManager = request.app.state.db
    effective_subject_id: str | None
    if confirm_full_wipe:
        effective_subject_id = None
    elif subject_id is not None:
        effective_subject_id = subject_id
    else:
        effective_subject_id = f"user:{username}"
    deleted = await db.erase_user_data(subject_id=effective_subject_id)
    return {"status": "erased", "deleted": deleted}


@router.post("/csp-report")
async def receive_csp_report(request: Request) -> dict[str, str]:
    """Receive browser CSP/Trusted-Types violation telemetry safely without PII."""
    try:
        report_data = await request.json()
        logger.warning("CSP violation report received: %s", str(report_data)[:300])
    except Exception:
        logger.warning("Malformed CSP report payload ignored")
    return {"status": "recorded"}
