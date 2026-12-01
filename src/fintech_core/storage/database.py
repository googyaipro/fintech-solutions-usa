"""SQLite persistence via aiosqlite with Two-Phase Intent idempotency and privacy TTLs."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import aiosqlite


class DatabaseManager:
    """Async SQLite repository storing ledger state, DLQ rows, FX cache, and DSAR consent."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    async def initialize(self) -> None:
        """Create database parent directories, WAL mode, and schema tables."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("PRAGMA journal_mode=WAL;")
            await conn.execute("PRAGMA foreign_keys=ON;")
            await conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS idempotency_ledger (
                    idempotency_key TEXT PRIMARY KEY,
                    status TEXT NOT NULL CHECK (status IN ('IN_FLIGHT', 'COMMITTED')),
                    response_json TEXT,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS dlq_records (
                    id TEXT PRIMARY KEY,
                    batch_key TEXT,
                    payload_json TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_snapshots (
                    snapshot_id TEXT PRIMARY KEY,
                    company_name TEXT NOT NULL,
                    period TEXT NOT NULL,
                    locale TEXT NOT NULL DEFAULT 'en',
                    summary_json TEXT NOT NULL,
                    ai_report_text TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS fx_rates_cache (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    status TEXT NOT NULL,
                    rates_json TEXT,
                    date_fx TEXT,
                    fetched_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS consent_records (
                    subject_id TEXT PRIMARY KEY,
                    analytics_opt_in INTEGER NOT NULL DEFAULT 0,
                    gpc_honored INTEGER NOT NULL DEFAULT 0,
                    recorded_at TEXT NOT NULL
                );
                """
            )
            await conn.commit()

    async def claim_idempotency_key(
        self,
        key: str,
        ttl_seconds: int = 3600,
    ) -> dict[str, Any] | None:
        """Execute atomic Two-Phase Intent claim via BEGIN IMMEDIATE.

        Returns cached response dict when a fresh COMMITTED record exists.
        Returns None after atomically marking IN_FLIGHT (safe for first execution).
        Raises RuntimeError if an active concurrent IN_FLIGHT record already exists.
        """
        now = datetime.now(UTC)
        now_iso = now.isoformat()
        expires_iso = (now + timedelta(seconds=ttl_seconds)).isoformat()

        async with aiosqlite.connect(self.db_path, isolation_level=None) as conn:
            conn.row_factory = aiosqlite.Row
            await conn.execute("PRAGMA busy_timeout=5000;")
            await conn.execute("BEGIN IMMEDIATE;")
            try:
                await conn.execute(
                    "DELETE FROM idempotency_ledger WHERE expires_at < ?",
                    (now_iso,),
                )
                cursor = await conn.execute(
                    """
                    SELECT status, response_json
                    FROM idempotency_ledger
                    WHERE idempotency_key = ?
                    """,
                    (key,),
                )
                row = await cursor.fetchone()
                if row is not None:
                    if row["status"] == "COMMITTED" and row["response_json"]:
                        loaded: dict[str, Any] = json.loads(row["response_json"])
                        await conn.execute("COMMIT;")
                        return loaded
                    if row["status"] == "IN_FLIGHT":
                        await conn.execute("ROLLBACK;")
                        raise RuntimeError(f"Idempotency key '{key}' is currently IN_FLIGHT")

                await conn.execute(
                    """
                    INSERT INTO idempotency_ledger
                        (idempotency_key, status, response_json, created_at, expires_at)
                    VALUES (?, 'IN_FLIGHT', NULL, ?, ?)
                    """,
                    (key, now_iso, expires_iso),
                )
                await conn.execute("COMMIT;")
            except aiosqlite.IntegrityError as exc:
                if conn.in_transaction:
                    await conn.execute("ROLLBACK;")
                raise RuntimeError(f"Idempotency key '{key}' is currently IN_FLIGHT") from exc
            except Exception:
                if conn.in_transaction:
                    await conn.execute("ROLLBACK;")
                raise
        return None

    async def commit_idempotency_key(self, key: str, response_payload: dict[str, Any]) -> None:
        """Mark an IN_FLIGHT idempotency key as COMMITTED with its response snapshot."""
        serialized = json.dumps(response_payload, ensure_ascii=False, default=str)
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                """
                UPDATE idempotency_ledger
                SET status = 'COMMITTED', response_json = ?
                WHERE idempotency_key = ?
                """,
                (serialized, key),
            )
            await conn.commit()

    async def release_idempotency_key(self, key: str) -> None:
        """Rollback an IN_FLIGHT key if processing fails before completion."""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                "DELETE FROM idempotency_ledger WHERE idempotency_key = ? AND status = 'IN_FLIGHT'",
                (key,),
            )
            await conn.commit()

    async def save_dlq_records(self, batch_key: str | None, records: list[dict[str, Any]]) -> None:
        """Persist quarantined records into local SQLite DLQ table."""
        if not records:
            return
        async with aiosqlite.connect(self.db_path) as conn:
            for rec in records:
                await conn.execute(
                    """
                    INSERT OR REPLACE INTO dlq_records
                        (id, batch_key, payload_json, reason, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        str(rec.get("tx_id", "DLQ")),
                        batch_key,
                        json.dumps(rec, ensure_ascii=False, default=str),
                        str(rec.get("quarantine_reason", "Validation error")),
                        str(rec.get("quarantined_at", datetime.now(UTC).isoformat())),
                    ),
                )
            await conn.commit()

    async def save_audit_snapshot(
        self,
        snapshot_id: str,
        company_name: str,
        period: str,
        locale: str,
        summary_payload: dict[str, Any],
        ai_report_text: str | None = None,
    ) -> None:
        """Persist computed financial snapshot and optional AI CFO audit."""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                """
                INSERT OR REPLACE INTO audit_snapshots
                    (snapshot_id, company_name, period, locale, summary_json,
                     ai_report_text, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snapshot_id,
                    company_name,
                    period,
                    locale,
                    json.dumps(summary_payload, ensure_ascii=False, default=str),
                    ai_report_text,
                    datetime.now(UTC).isoformat(),
                ),
            )
            await conn.commit()

    async def get_latest_snapshot(self) -> dict[str, Any] | None:
        """Return the most recent financial audit snapshot if present."""
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            cursor = await conn.execute(
                "SELECT * FROM audit_snapshots ORDER BY created_at DESC LIMIT 1"
            )
            row = await cursor.fetchone()
            if row is None:
                return None
            return {
                "snapshot_id": row["snapshot_id"],
                "company_name": row["company_name"],
                "period": row["period"],
                "locale": row["locale"],
                "summary": json.loads(row["summary_json"]),
                "ai_report_text": row["ai_report_text"],
                "created_at": row["created_at"],
            }

    async def get_fx_state(self) -> dict[str, Any] | None:
        """Return the cached USD FX fetch state if present."""
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            cursor = await conn.execute(
                "SELECT status, rates_json, date_fx, fetched_at FROM fx_rates_cache WHERE id = 1"
            )
            row = await cursor.fetchone()
            if row is None:
                return None
            rates = json.loads(row["rates_json"]) if row["rates_json"] else None
            return {
                "status": row["status"],
                "rates": rates,
                "date_fx": row["date_fx"],
                "fetched_at": row["fetched_at"],
            }

    async def save_fx_state(
        self,
        status: str,
        rates_payload: dict[str, str] | None,
        date_fx: str | None,
        fetched_at: str,
    ) -> None:
        """Persist the latest USD FX fetch state cleanly."""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                """
                INSERT OR REPLACE INTO fx_rates_cache
                    (id, status, rates_json, date_fx, fetched_at)
                VALUES (1, ?, ?, ?, ?)
                """,
                (
                    status,
                    json.dumps(rates_payload) if rates_payload is not None else None,
                    date_fx,
                    fetched_at,
                ),
            )
            await conn.commit()

    async def record_consent(
        self,
        subject_id: str,
        analytics_opt_in: bool,
        gpc_honored: bool,
    ) -> dict[str, Any]:
        """Record US CCPA/CPRA, GLBA & GDPR explicit consent or GPC opt-out proof."""
        now_iso = datetime.now(UTC).isoformat()
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                """
                INSERT OR REPLACE INTO consent_records
                    (subject_id, analytics_opt_in, gpc_honored, recorded_at)
                VALUES (?, ?, ?, ?)
                """,
                (subject_id, int(analytics_opt_in), int(gpc_honored), now_iso),
            )
            await conn.commit()
        return {
            "subject_id": subject_id,
            "analytics_opt_in": analytics_opt_in,
            "gpc_honored": gpc_honored,
            "recorded_at": now_iso,
        }

    async def export_all_user_data(self, subject_id: str | None = None) -> dict[str, Any]:
        """DSAR Art. 15/20 machine-readable JSON export."""
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            snap_cur = await conn.execute(
                "SELECT snapshot_id, company_name, period, locale, created_at FROM audit_snapshots"
            )
            snapshots = [dict(r) for r in await snap_cur.fetchall()]

            if subject_id:
                cons_cur = await conn.execute(
                    "SELECT * FROM consent_records WHERE subject_id = ?",
                    (subject_id,),
                )
            else:
                cons_cur = await conn.execute("SELECT * FROM consent_records")
            consents = [dict(r) for r in await cons_cur.fetchall()]

        return {
            "exported_at": datetime.now(UTC).isoformat(),
            "snapshots": snapshots,
            "consent_records": consents,
        }

    async def erase_user_data(self, subject_id: str | None = None) -> dict[str, int]:
        """DSAR Art. 17 / 152-FZ hard deletion of operational records."""
        async with aiosqlite.connect(self.db_path) as conn:
            if subject_id:
                c1 = await conn.execute(
                    "DELETE FROM consent_records WHERE subject_id = ?",
                    (subject_id,),
                )
                await conn.commit()
                return {"consent_records_deleted": c1.rowcount or 0}

            c_snap = await conn.execute("DELETE FROM audit_snapshots")
            c_dlq = await conn.execute("DELETE FROM dlq_records")
            c_idemp = await conn.execute("DELETE FROM idempotency_ledger")
            c_cons = await conn.execute("DELETE FROM consent_records")
            await conn.commit()
            return {
                "audit_snapshots_deleted": c_snap.rowcount or 0,
                "dlq_records_deleted": c_dlq.rowcount or 0,
                "idempotency_ledger_deleted": c_idemp.rowcount or 0,
                "consent_records_deleted": c_cons.rowcount or 0,
            }

    async def prune_expired(self, audit_retention_days: int = 365) -> None:
        """Delete records exceeding bounded retention TTLs."""
        now_iso = datetime.now(UTC).isoformat()
        cutoff_iso = (datetime.now(UTC) - timedelta(days=audit_retention_days)).isoformat()
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("DELETE FROM idempotency_ledger WHERE expires_at < ?", (now_iso,))
            await conn.execute("DELETE FROM dlq_records WHERE created_at < ?", (cutoff_iso,))
            await conn.execute("DELETE FROM audit_snapshots WHERE created_at < ?", (cutoff_iso,))
            await conn.commit()
