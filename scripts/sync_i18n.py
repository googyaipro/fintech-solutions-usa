#!/usr/bin/env python3
"""Automated synchronization utility for multilingual translation dictionaries.

Recursively synchronizes translation dictionaries across all supported locales
based on the reference default locale (English / en):
- Detects missing translation keys across target locales.
- Automatically inserts missing keys populated with `[UNTRANSLATED] <english_text>`.
- Preserves JSON indentation (2 spaces) and non-ASCII character integrity.
- Optionally removes extraneous keys not present in the default locale (--prune-extra).
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def find_policy_file() -> Path:
    candidates = [
        ROOT / "config" / "i18n-policy.json",
        ROOT / "i18n-policy.json",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        f"i18n policy file not found in candidates: {[str(c) for c in candidates]}"
    )


def load_policy(policy_path: Path) -> dict[str, Any]:
    with policy_path.open(encoding="utf-8") as file:
        return json.load(file)


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: Root element must be a JSON object")
    return data


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
        file.write("\n")


def mark_untranslated(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: mark_untranslated(v) for k, v in value.items()}
    if isinstance(value, str):
        return f"[UNTRANSLATED] {value}"
    if isinstance(value, list):
        return [mark_untranslated(item) for item in value]
    return value


def sync_nested_dict(
    reference: dict[str, Any],
    target: dict[str, Any],
    prune_extra: bool = False,
    prefix: str = "",
) -> tuple[dict[str, Any], list[str], list[str]]:
    """Synchronize target dictionary to mirror reference structure.

    Returns (synced_dict, added_keys, removed_keys).
    """
    synced: dict[str, Any] = {}
    added_keys: list[str] = []
    removed_keys: list[str] = []

    # 1. Populate keys matching reference ordering
    for key, ref_val in reference.items():
        curr_path = f"{prefix}.{key}" if prefix else key
        if key not in target:
            synced[key] = mark_untranslated(ref_val)
            added_keys.append(curr_path)
        else:
            tar_val = target[key]
            if isinstance(ref_val, dict) and isinstance(tar_val, dict):
                sub_synced, sub_added, sub_removed = sync_nested_dict(
                    ref_val, tar_val, prune_extra=prune_extra, prefix=curr_path
                )
                synced[key] = sub_synced
                added_keys.extend(sub_added)
                removed_keys.extend(sub_removed)
            elif isinstance(ref_val, dict) and not isinstance(tar_val, dict):
                # Type mismatch: replace with dictionary
                synced[key] = mark_untranslated(ref_val)
                added_keys.append(curr_path)
            else:
                synced[key] = tar_val

    # 2. Check for extraneous keys in target
    for key, tar_val in target.items():
        curr_path = f"{prefix}.{key}" if prefix else key
        if key not in reference:
            if prune_extra:
                removed_keys.append(curr_path)
            else:
                synced[key] = tar_val

    return synced, added_keys, removed_keys


def sync_locales_directory(
    locales_dir: Path,
    supported_locales: list[str],
    default_locale: str = "en",
    prune_extra: bool = False,
    dry_run: bool = False,
) -> bool:
    """Synchronize all locales in given directory against default_locale."""
    default_dir = locales_dir / default_locale
    if not default_dir.is_dir():
        print(f"Warning: Default locale directory not found: {default_dir}", file=sys.stderr)
        return False

    ref_files = sorted(default_dir.rglob("*.json"))
    if not ref_files:
        print(f"Warning: No JSON files found in {default_dir}", file=sys.stderr)
        return False

    print(f"\n📂 Synchronizing directory: {locales_dir.resolve()}")
    print(f"   Reference default: '{default_locale}' ({len(ref_files)} files)")
    total_added = 0
    total_removed = 0

    for ref_file in ref_files:
        rel_path = ref_file.relative_to(default_dir)
        try:
            ref_data = load_json(ref_file)
        except Exception as exc:
            print(f"Error reading reference {ref_file}: {exc}", file=sys.stderr)
            continue

        for locale in supported_locales:
            if locale == default_locale:
                continue

            target_file = locales_dir / locale / rel_path
            target_data: dict[str, Any] = {}
            if target_file.is_file():
                try:
                    target_data = load_json(target_file)
                except Exception as exc:
                    print(f"Error reading {target_file}: {exc}", file=sys.stderr)

            synced_data, added, removed = sync_nested_dict(
                ref_data, target_data, prune_extra=prune_extra
            )

            if added or removed or not target_file.is_file():
                action = "[DRY-RUN] Would update" if dry_run else "Updated"
                print(f"  • {action} [{locale}] {rel_path}: +{len(added)} added, -{len(removed)} removed")
                if added:
                    for k in added:
                        print(f"      + {k}")
                if removed:
                    for k in removed:
                        print(f"      - {k}")
                total_added += len(added)
                total_removed += len(removed)

                if not dry_run:
                    save_json(target_file, synced_data)

    if total_added == 0 and total_removed == 0:
        print("  ✓ All locale dictionaries are already 100% in sync.")
    else:
        status_word = "Simulated sync" if dry_run else "Successfully synchronized"
        print(f"  ✓ {status_word}: +{total_added} keys added, -{total_removed} keys removed.")

    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Synchronize i18n translation dictionaries across supported locales."
    )
    parser.add_argument(
        "--locales-dir",
        type=Path,
        default=None,
        help="Path to specific locales directory to sync (default: scans framework & known blueprints)",
    )
    parser.add_argument(
        "--prune-extra",
        action="store_true",
        help="Prune extraneous keys not present in default locale",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show proposed changes without writing files",
    )
    args = parser.parse_args()

    policy = load_policy(find_policy_file())
    supported_locales: list[str] = policy.get("supportedLocales", [])
    default_locale: str = policy.get("defaultLocale", "en")

    targets: list[Path] = []
    if args.locales_dir:
        targets.append(args.locales_dir)
    else:
        # Default: scan framework root and telegram-rag-bot blueprint
        targets.append(ROOT / policy.get("localesDir", "locales"))
        bot_locales = ROOT / "templates" / "telegram-rag-bot" / "locales"
        if bot_locales.is_dir():
            targets.append(bot_locales)

    for target in targets:
        sync_locales_directory(
            locales_dir=target,
            supported_locales=supported_locales,
            default_locale=default_locale,
            prune_extra=args.prune_extra,
            dry_run=args.dry_run,
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
