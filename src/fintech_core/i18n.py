"""Centralized EN/RU/HE backend localization loader with English fallback."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from fintech_core.config import get_settings

SupportedLocale = Literal["en", "ru", "he"]
PLACEHOLDER_RE = re.compile(r"\{\{(\w+)\}\}")


def normalize_locale(raw_locale: str | None) -> SupportedLocale:
    """Normalize arbitrary Accept-Language or query parameter to 'en', 'ru', or 'he'."""
    if not raw_locale:
        return "en"
    primary = raw_locale.strip().lower().split(",")[0].split("-")[0]
    if primary == "ru":
        return "ru"
    if primary in {"he", "iw"}:
        return "he"
    return "en"


@lru_cache(maxsize=4)
def _load_locale_bundle(locales_dir: str, locale: SupportedLocale) -> dict[str, Any]:
    bundle: dict[str, Any] = {}
    locale_path = Path(locales_dir) / locale
    if not locale_path.is_dir():
        return bundle
    for json_file in sorted(locale_path.glob("*.json")):
        namespace = json_file.stem
        with json_file.open(encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict):
            bundle[namespace] = data
    return bundle


def _lookup_key(bundle: dict[str, Any], dotted_key: str) -> str | None:
    current: Any = bundle
    for part in dotted_key.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return str(current) if isinstance(current, (str, int, float)) else None


def translate(
    key: str,
    locale: SupportedLocale = "en",
    locales_dir: Path | None = None,
    **params: object,
) -> str:
    """Translate a dotted key using EN fallback and safe {{param}} interpolation."""
    base_dir = str(locales_dir or get_settings().locales_dir)
    target_bundle = _load_locale_bundle(base_dir, locale)
    value = _lookup_key(target_bundle, key)

    if value is None and locale != "en":
        fallback_bundle = _load_locale_bundle(base_dir, "en")
        value = _lookup_key(fallback_bundle, key)

    if value is None:
        return key

    def _replace(match: re.Match[str]) -> str:
        param_name = match.group(1)
        return str(params.get(param_name, match.group(0)))

    return PLACEHOLDER_RE.sub(_replace, value)
