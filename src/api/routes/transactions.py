"""US Transaction ingestion, dataset loading, and OFX/QFX/QBO/CSV/JSON upload API routes."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import PurePosixPath
from typing import Annotated, Any

from fastapi import (
    APIRouter,
    Depends,
    File,
    Header,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)

from fintech_core.config import get_settings
from fintech_core.i18n import SupportedLocale, normalize_locale, translate
from fintech_core.models import IngestResponse, UsStateCode
from fintech_core.security.auth import require_ui_session
from fintech_core.security.pii import sanitize_filename, verify_api_key
from fintech_core.services.datasets import (
    get_localized_company_info,
    list_reference_companies,
    load_reference_dataset,
)
from fintech_core.services.fed_rates import fetch_live_fx_rates
from fintech_core.services.financial_engine import (
    compute_batch_fingerprint,
    process_transaction_batch,
)
from fintech_core.services.parser_us import (
    decode_statement_bytes,
    extract_raw_transactions,
    parse_csv_statement,
    parse_ofx_statement,
)
from fintech_core.storage.database import DatabaseManager

router = APIRouter(prefix="/api/v1", tags=["transactions"])
_ALLOWED_UPLOAD_EXTENSIONS = frozenset({".ofx", ".qfx", ".qbo", ".csv", ".json"})
_READ_CHUNK_BYTES = 65_536


async def _read_upload_bounded(
    file: UploadFile,
    max_bytes: int,
    locale: SupportedLocale,
) -> bytes:
    """Read uploaded file incrementally and abort immediately if size exceeds max_bytes."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(_READ_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=translate(
                    "errors.batch.fileTooLarge",
                    locale=locale,
                    maxMb=max(1, max_bytes // (1024 * 1024)),
                ),
            )
        chunks.append(chunk)
    return b"".join(chunks)


def _infer_period_label(raw_records: list[Any]) -> str:
    """Infer period label from valid ISO date strings in raw_records."""
    dates: list[str] = []
    for rec in raw_records:
        if not isinstance(rec, dict):
            continue
        raw_date = rec.get("date")
        if not isinstance(raw_date, str):
            continue
        candidate = raw_date.strip()[:10]
        try:
            datetime.fromisoformat(candidate)
            dates.append(candidate)
        except ValueError:
            continue

    if not dates:
        return datetime.now(UTC).strftime("%Y-%m")

    min_date = min(dates)
    max_date = max(dates)
    if min_date[:7] == max_date[:7]:
        return min_date[:7]
    return f"{min_date} .. {max_date}"


async def _ingest_records(
    *,
    db: DatabaseManager,
    raw_records: list[Any],
    locale: SupportedLocale,
    explicit_idempotency_key: str | None,
    company_name: str,
    period: str,
    state_code: UsStateCode = "DE",
) -> IngestResponse:
    settings = get_settings()
    if len(raw_records) > settings.max_batch_records:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=translate(
                "errors.batch.payloadTooLarge",
                locale=locale,
                count=len(raw_records),
                max=settings.max_batch_records,
            ),
        )

    idemp_key = (
        explicit_idempotency_key.strip()
        if explicit_idempotency_key and explicit_idempotency_key.strip()
        else f"{compute_batch_fingerprint(raw_records)}_{state_code}"
    )

    try:
        cached = await db.claim_idempotency_key(
            idemp_key, ttl_seconds=settings.idempotency_ttl_seconds
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    if cached is not None:
        replayed = IngestResponse.model_validate(cached)
        replayed.idempotent_replayed = True
        replayed.message = translate("errors.batch.idempotentReplay", locale=locale)
        return replayed

    try:
        fx_resp = await fetch_live_fx_rates(db=db, locale=locale)
        live_rates = fx_resp.rates if fx_resp.status == "success" else None

        ingest_resp, _, quarantined = process_transaction_batch(
            raw_records=raw_records,
            live_rates=live_rates,
            locale=locale,
            idempotency_key=idemp_key,
            state_code=state_code,
        )

        if quarantined:
            await db.save_dlq_records(
                batch_key=idemp_key,
                records=[q.model_dump() for q in quarantined],
            )
        if ingest_resp.snapshot_id:
            await db.save_audit_snapshot(
                snapshot_id=ingest_resp.snapshot_id,
                company_name=company_name,
                period=period,
                locale=locale,
                summary_payload=ingest_resp.financial_summary.model_dump(mode="json"),
            )

        await db.commit_idempotency_key(idemp_key, ingest_resp.model_dump(mode="json"))
        return ingest_resp
    except Exception:
        await db.release_idempotency_key(idemp_key)
        raise


@router.post("/transactions/ingest", response_model=IngestResponse)
async def ingest_external_transactions(
    request: Request,
    _: str = Depends(verify_api_key),
    x_idempotency_key: str | None = Header(default=None),
    state: Annotated[UsStateCode, Query()] = "DE",
    lang: str | None = Query(default=None),
    accept_language: str | None = Header(default=None),
) -> IngestResponse:
    """Zero-Trust API webhook endpoint requiring X-FinTech-API-Key."""
    settings = get_settings()
    locale = normalize_locale(lang or accept_language)
    body_bytes = await request.body()
    if len(body_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=translate(
                "errors.batch.fileTooLarge",
                locale=locale,
                maxMb=max(1, settings.max_upload_bytes // (1024 * 1024)),
            ),
        )
    try:
        text = decode_statement_bytes(body_bytes)
        try:
            parsed_body: Any = json.loads(text)
        except json.JSONDecodeError:
            parsed_body = text
        raw_records = extract_raw_transactions(parsed_body)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=translate("errors.batch.malformedFile", locale=locale),
        ) from exc

    db: DatabaseManager = request.app.state.db
    return await _ingest_records(
        db=db,
        raw_records=raw_records,
        locale=locale,
        explicit_idempotency_key=x_idempotency_key,
        company_name="API Client",
        period=_infer_period_label(raw_records),
        state_code=state,
    )


@router.post("/ui/upload", response_model=IngestResponse)
async def upload_statement_ui(
    request: Request,
    file: Annotated[UploadFile, File(...)],
    _: str = Depends(require_ui_session),
    state: Annotated[UsStateCode, Query()] = "DE",
    lang: str | None = Query(default=None),
    accept_language: str | None = Header(default=None),
) -> IngestResponse:
    """First-party browser endpoint for OFX/QFX/QBO, CSV, and JSON statement uploads."""
    settings = get_settings()
    locale = normalize_locale(lang or accept_language)
    safe_name = sanitize_filename(file.filename)
    ext = PurePosixPath(safe_name).suffix.lower()
    if ext not in _ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=translate("errors.batch.invalidFileType", locale=locale),
        )

    raw_bytes = await _read_upload_bounded(file, settings.max_upload_bytes, locale)
    try:
        text = decode_statement_bytes(raw_bytes)
        if ext == ".json":
            records = extract_raw_transactions(json.loads(text))
        elif (
            ext in {".ofx", ".qfx", ".qbo"}
            or "<OFX>" in text.upper()
            or "<STMTTRN>" in text.upper()
        ):
            records = parse_ofx_statement(text)
        else:
            records = parse_csv_statement(text)
    except (ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=translate("errors.batch.malformedFile", locale=locale),
        ) from exc

    db: DatabaseManager = request.app.state.db
    return await _ingest_records(
        db=db,
        raw_records=records,
        locale=locale,
        explicit_idempotency_key=None,
        company_name=f"File: {safe_name}",
        period=_infer_period_label(records),
        state_code=state,
    )


@router.get("/datasets")
async def get_datasets_catalog(
    _: str = Depends(require_ui_session),
    lang: str | None = Query(default=None),
    accept_language: str | None = Header(default=None),
) -> dict[str, Any]:
    """Return localized catalog of built-in US reference company datasets."""
    locale = normalize_locale(lang or accept_language)
    return {"companies": list_reference_companies(locale=locale)}


@router.get("/datasets/{company_key}")
async def load_company_dataset(
    company_key: str,
    request: Request,
    _: str = Depends(require_ui_session),
    state: Annotated[UsStateCode, Query()] = "DE",
    lang: str | None = Query(default=None),
    accept_language: str | None = Header(default=None),
) -> dict[str, Any]:
    """Calculate US financial summary for a built-in company without auto-triggering AI."""
    locale = normalize_locale(lang or accept_language)
    loaded = load_reference_dataset(company_key)
    if loaded is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=translate("errors.notFound", locale=locale),
        )
    meta, records = loaded
    info = get_localized_company_info(meta.key, locale=locale)

    db: DatabaseManager = request.app.state.db
    ingest_result = await _ingest_records(
        db=db,
        raw_records=records,
        locale=locale,
        explicit_idempotency_key=f"dataset-{company_key}-{state}-{locale}",
        company_name=info["name"],
        period=info["period"],
        state_code=state,
    )
    return {
        "company_key": meta.key,
        "company_name": info["name"],
        "period": info["period"],
        "state_code": state,
        "ingest": ingest_result.model_dump(mode="json"),
    }
