"""Manual-trigger Gemini 4 Neon CFO Audit API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from fintech_core.models import AiAuditRequest, AiAuditResponse
from fintech_core.security.auth import require_ui_session
from fintech_core.security.pii import verify_api_key
from fintech_core.services.ai_auditor import run_gemini_cfo_audit
from fintech_core.storage.database import DatabaseManager

router = APIRouter(prefix="/api/v1", tags=["audit"])


@router.post("/audit/ai", response_model=AiAuditResponse)
async def external_ai_audit(
    payload: AiAuditRequest,
    request: Request,
    _: str = Depends(verify_api_key),
) -> AiAuditResponse:
    """Zero-Trust API endpoint for triggering Gemini 4 Neon CFO audit."""
    return await _execute_audit(payload, request.app.state.db)


@router.post("/ui/audit/ai", response_model=AiAuditResponse)
async def ui_manual_ai_audit(
    payload: AiAuditRequest,
    request: Request,
    _: str = Depends(require_ui_session),
) -> AiAuditResponse:
    """Manual browser trigger endpoint invoked strictly when the user clicks Audit."""
    return await _execute_audit(payload, request.app.state.db)


async def _execute_audit(payload: AiAuditRequest, db: DatabaseManager) -> AiAuditResponse:
    result = await run_gemini_cfo_audit(payload)
    if result.status == "success":
        await db.save_audit_snapshot(
            snapshot_id=f"AI-{payload.company_name[:12]}-{payload.locale}".replace(" ", "_"),
            company_name=payload.company_name,
            period=payload.period,
            locale=payload.locale,
            summary_payload=payload.financial_summary.model_dump(mode="json"),
            ai_report_text=result.ai_audit_report,
        )
    return result
