"""US reference company dataset loader backed by centralized EN/RU dictionaries."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from fintech_core.config import get_settings
from fintech_core.i18n import SupportedLocale, translate
from fintech_core.models import UsStateCode


@dataclass(frozen=True)
class CompanyMetadata:
    """Dataset key, default US state, and source filename mapping for US reference companies."""

    key: str
    filename: str
    default_state: UsStateCode


COMPANY_CATALOG: dict[str, CompanyMetadata] = {
    "nebula_saas": CompanyMetadata(
        key="nebula_saas",
        filename="company_01_nebula_saas_transactions.json",
        default_state="DE",
    ),
    "brightpath_edtech": CompanyMetadata(
        key="brightpath_edtech",
        filename="company_02_brightpath_edtech_transactions.json",
        default_state="TX",
    ),
    "heartland_freight": CompanyMetadata(
        key="heartland_freight",
        filename="company_03_heartland_freight_transactions.json",
        default_state="NY",
    ),
    "us_sample": CompanyMetadata(
        key="us_sample",
        filename="sample_us_bank_transactions.json",
        default_state="CA",
    ),
}


def get_localized_company_info(key: str, locale: SupportedLocale = "en") -> dict[str, str]:
    """Resolve localized company badge, full name, default state, and reporting period."""
    meta = COMPANY_CATALOG.get(key)
    return {
        "key": key,
        "label": translate(f"dashboard.companies.{key}.badge", locale=locale),
        "name": translate(f"dashboard.companies.{key}.name", locale=locale),
        "period": translate(f"dashboard.companies.{key}.period", locale=locale),
        "default_state": meta.default_state if meta else "DE",
    }


def list_reference_companies(locale: SupportedLocale = "en") -> list[dict[str, str]]:
    """Return catalog options localized for the dashboard company selector."""
    return [get_localized_company_info(key, locale=locale) for key in COMPANY_CATALOG]


def load_reference_dataset(company_key: str) -> tuple[CompanyMetadata, list[dict[str, Any]]] | None:
    """Load transactions list for a known US reference dataset key."""
    meta = COMPANY_CATALOG.get(company_key)
    if meta is None:
        return None
    data_path = get_settings().data_dir / meta.filename
    if not data_path.is_file():
        return None
    with data_path.open(encoding="utf-8") as handle:
        records = json.load(handle)
    if not isinstance(records, list):
        return None
    return meta, records
