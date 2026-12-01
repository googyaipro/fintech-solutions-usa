#!/usr/bin/env python3
"""Conventional Commits validator for the Git commit-msg hook.

Enforces English Conventional Commits aligned with Semantic Versioning:
  <type>(<scope>)[!]: <short imperative description>

Allowed types:
  feat, fix, refactor, security, docs, test, chore, i18n, build, ci
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ALLOWED_TYPES = (
    "feat",
    "fix",
    "refactor",
    "security",
    "docs",
    "test",
    "chore",
    "i18n",
    "build",
    "ci",
)

HEADER_PATTERN = re.compile(
    rf"^(?P<type>{'|'.join(ALLOWED_TYPES)})"
    r"(?:\((?P<scope>[a-z0-9_.-]+)\))?"
    r"(?P<breaking>!)?"
    r": (?P<subject>.{3,})$"
)

AUTO_COMMIT_PREFIXES = ("Merge ", "Revert ", "fixup! ", "squash! ")


def validate_commit_message(raw_message: str) -> tuple[bool, str]:
    """Validate commit message text. Returns (is_valid, error_message)."""
    lines = [
        line for line in raw_message.splitlines() if not line.lstrip().startswith("#")
    ]
    cleaned = "\n".join(lines).strip()
    if not cleaned:
        return False, "Commit message cannot be empty."

    header = lines[0].strip()

    if header.startswith(AUTO_COMMIT_PREFIXES):
        return True, ""

    match = HEADER_PATTERN.match(header)
    if not match:
        return (
            False,
            f"Invalid commit header: '{header}'\n"
            "Expected format: <type>(<scope>)[!]: <imperative English description>\n"
            f"Allowed types: {', '.join(ALLOWED_TYPES)}\n"
            "Example: feat(i18n): add Greek locale support",
        )

    subject = match.group("subject")
    if not subject.isascii():
        return (
            False,
            f"Commit subject must use ASCII English characters only: '{subject}'",
        )

    return True, ""


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: check_commit_msg.py <commit_msg_file>", file=sys.stderr)
        return 2

    msg_path = Path(sys.argv[1])
    if not msg_path.is_file():
        print(f"Commit message file not found: {msg_path}", file=sys.stderr)
        return 2

    raw_message = msg_path.read_text(encoding="utf-8", errors="replace")
    is_valid, error = validate_commit_message(raw_message)
    if not is_valid:
        print(f"\n❌ COMMIT MESSAGE REJECTED:\n{error}\n", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
