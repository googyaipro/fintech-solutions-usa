#!/usr/bin/env python3
"""Multi-Jurisdiction Privacy & Data Protection Validator.

Validates:
1. config/privacy-policy.json schema and jurisdiction invariants:
   - EU_GDPR / UK_GDPR / EPRIVACY: opt-in cookies, DSAR export & erasure, <=30d SLA, bounded TTLs.
   - US_CCPA_CPRA: honorGpcSignal (Sec-GPC: 1), Do Not Sell or Share support, DSAR rights.
   - RU_152FZ: explicit primaryStorageResidency, consent proof, erasure support.
2. Codebase scan for high-risk privacy anti-patterns (insecure cookies, raw sensitive PII logging).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SELF_PATH = Path(__file__).resolve()

VALID_JURISDICTIONS = {
    "EU_GDPR",
    "EPRIVACY",
    "UK_GDPR",
    "US_CCPA_CPRA",
    "US_GLBA",
    "RU_152FZ",
    "CH_FADP",
}

SCAN_EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx"}
IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    "dist",
    "build",
}

SENSITIVE_PII_LOG_RE = re.compile(
    r"\blogger\.(?:debug|info|warning|error|critical)\s*\([^)]*\b"
    r"(?:passport_number|ssn|social_security|credit_card|card_number|cvv|iban)\b",
    re.IGNORECASE,
)

SET_COOKIE_RE = re.compile(r"\.set_cookie\s*\((?P<args>[^)]*)\)", re.DOTALL)


def find_policy_file(policy_override: Path | None = None) -> Path:
    if policy_override:
        return policy_override
    candidates = [
        ROOT / "config" / "privacy-policy.json",
        ROOT / "privacy-policy.json",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        f"privacy-policy.json not found in candidates: {[str(c) for c in candidates]}"
    )


def validate_privacy_policy(policy: dict[str, Any]) -> list[str]:
    """Validate privacy policy dictionary against active jurisdiction mandates."""
    errors: list[str] = []
    jurisdictions = policy.get("jurisdictions", [])
    if not isinstance(jurisdictions, list) or not jurisdictions:
        errors.append("privacy-policy.json: 'jurisdictions' must be a non-empty list.")
        return errors

    unknown = [j for j in jurisdictions if j not in VALID_JURISDICTIONS]
    if unknown:
        errors.append(
            f"privacy-policy.json: Unknown jurisdiction(s): {unknown}. Allowed: {sorted(VALID_JURISDICTIONS)}"
        )

    consent = policy.get("consent", {})
    rights = policy.get("dataSubjectRights", {})
    minimization = policy.get("dataMinimization", {})
    retention = policy.get("retention", {})
    residency = policy.get("residencyAndTransfers", {})

    # Common Privacy-by-Design invariants
    if minimization.get("piiRedactionInLogs") is not True:
        errors.append("privacy-policy.json: 'dataMinimization.piiRedactionInLogs' must be true.")

    for ret_key in ("dialogMemoryTtlSeconds", "auditLogRetentionDays", "backupRetentionDays"):
        val = retention.get(ret_key)
        if not isinstance(val, int) or val <= 0:
            errors.append(
                f"privacy-policy.json: 'retention.{ret_key}' must be a positive integer (finite storage limitation)."
            )

    # EU GDPR / UK GDPR / ePrivacy
    if any(j in jurisdictions for j in ("EU_GDPR", "UK_GDPR", "EPRIVACY")):
        if consent.get("cookieMode") != "opt-in":
            errors.append(
                "GDPR/ePrivacy violation: 'consent.cookieMode' must be 'opt-in' (pre-ticked/opt-out forbidden)."
            )
        if consent.get("granularPurposes") is not True:
            errors.append(
                "GDPR/ePrivacy violation: 'consent.granularPurposes' must be true."
            )
        if rights.get("accessExport") is not True or rights.get("erasure") is not True:
            errors.append(
                "GDPR violation: 'dataSubjectRights.accessExport' and 'erasure' must both be true."
            )
        max_days = rights.get("maxResponseDays")
        if not isinstance(max_days, int) or not (1 <= max_days <= 30):
            errors.append(
                "GDPR Art. 12 violation: 'dataSubjectRights.maxResponseDays' must be between 1 and 30."
            )

    # US CCPA / CPRA
    if "US_CCPA_CPRA" in jurisdictions:
        if consent.get("honorGpcSignal") is not True:
            errors.append(
                "CCPA/CPRA violation: 'consent.honorGpcSignal' (Sec-GPC: 1) must be true."
            )
        if consent.get("doNotSellOrShareSupport") is not True:
            errors.append(
                "CCPA/CPRA violation: 'consent.doNotSellOrShareSupport' must be true."
            )
        if rights.get("accessExport") is not True or rights.get("erasure") is not True:
            errors.append(
                "CCPA/CPRA violation: Right to Know (accessExport) and Delete (erasure) must be true."
            )

    # 152-FZ
    if "RU_152FZ" in jurisdictions:
        region = str(residency.get("primaryStorageResidency", "")).strip().lower()
        if not region or region == "unspecified":
            errors.append(
                "152-FZ Art. 18(5) violation: 'residencyAndTransfers.primaryStorageResidency' must be explicitly set."
            )
        if consent.get("recordConsentProof") is not True:
            errors.append(
                "152-FZ violation: 'consent.recordConsentProof' must be true."
            )
        if rights.get("erasure") is not True:
            errors.append(
                "152-FZ Art. 21 violation: 'dataSubjectRights.erasure' must be true."
            )

    return errors


def scan_privacy_antipatterns(scan_root: Path = ROOT) -> list[str]:
    """Scan source files for unmasked PII logging and insecure cookie flags."""
    errors: list[str] = []
    for path in scan_root.rglob("*"):
        if not path.is_file():
            continue
        if path.resolve() == SELF_PATH or any(p in IGNORE_DIRS for p in path.parts):
            continue
        if path.suffix.lower() not in SCAN_EXTENSIONS:
            continue
        if "test" in path.name.lower() or "tests" in path.parts:
            continue

        content = path.read_text(encoding="utf-8", errors="ignore")

        if SENSITIVE_PII_LOG_RE.search(content):
            errors.append(
                f"Privacy violation in {path}: Sensitive PII field logged directly without masking."
            )

        if path.suffix.lower() == ".py":
            for match in SET_COOKIE_RE.finditer(content):
                args = match.group("args").lower()
                if "httponly=true" not in args or "secure=true" not in args:
                    errors.append(
                        f"Privacy/ePrivacy violation in {path}: set_cookie() missing HttpOnly=True and Secure=True."
                    )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate multi-jurisdiction privacy compliance.")
    parser.add_argument(
        "--policy",
        type=Path,
        default=None,
        help="Optional path to privacy-policy.json",
    )
    args = parser.parse_args()

    try:
        policy_path = find_policy_file(args.policy)
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
    except Exception as err:
        print(f"❌ PRIVACY VALIDATION FAILED: {err}", file=sys.stderr)
        return 1

    errors = validate_privacy_policy(policy)
    errors.extend(scan_privacy_antipatterns(ROOT))

    if errors:
        print("\n❌ PRIVACY COMPLIANCE VIOLATIONS DETECTED:\n", file=sys.stderr)
        for err in errors:
            print(f"  • {err}", file=sys.stderr)
        print(f"\nTotal privacy violations: {len(errors)}", file=sys.stderr)
        return 1

    jurisdictions = ", ".join(policy.get("jurisdictions", []))
    print(f"✅ Privacy compliance check passed ({jurisdictions}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
