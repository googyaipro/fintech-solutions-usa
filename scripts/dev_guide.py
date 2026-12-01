#!/usr/bin/env python3
"""Interactive terminal cheatsheet for the Universal AI Development Framework.

Provides instant copy-pasteable recipes for common daily engineering workflows
without needing to search through markdown files.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TOPICS = (
    "all",
    "start",
    "new",
    "dev",
    "i18n",
    "security",
    "release",
    "bot",
    "troubleshoot",
)


def _colors(enabled: bool) -> dict[str, str]:
    if not enabled:
        return {"cyan": "", "green": "", "yellow": "", "bold": "", "dim": "", "reset": ""}
    return {
        "cyan": "\033[36m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "bold": "\033[1m",
        "dim": "\033[2m",
        "reset": "\033[0m",
    }


def load_context() -> tuple[str, str, list[str], list[str]]:
    """Read live project name, VERSION, profiles, and locales from repo config."""
    version_file = ROOT / "VERSION"
    version = version_file.read_text(encoding="utf-8").strip() if version_file.is_file() else "unknown"

    profile_file = ROOT / "config" / "project-profile.json"
    project = ROOT.name
    profiles: list[str] = []
    locales: list[str] = ["en", "de", "fr", "fi", "ru", "ka", "el"]

    if profile_file.is_file():
        try:
            data = json.loads(profile_file.read_text(encoding="utf-8"))
            project = str(data.get("project", project))
            profiles = [str(p) for p in data.get("profiles", [])]
            loc_cfg = data.get("localization", {})
            if isinstance(loc_cfg, dict) and loc_cfg.get("supported"):
                locales = [str(x) for x in loc_cfg["supported"]]
        except Exception:
            pass

    return project, version, profiles, locales


def build_sections(c: dict[str, str], project: str, version: str, profiles: list[str], locales: list[str]) -> dict[str, str]:
    b, cy, gr, ye, dm, rs = c["bold"], c["cyan"], c["green"], c["yellow"], c["dim"], c["reset"]
    if (ROOT / "docs" / "DEVELOPER_MANUAL.md").is_file():
        manuals_line = "docs/DEVELOPER_MANUAL.md | docs/DEVELOPER_MANUAL_RU.md"
    else:
        manuals_line = "DEVELOPER_MANUAL.md | DEVELOPER_MANUAL_RU.md"

    return {
        "start": (
            f"{b}{cy}[START] Project Context & Manuals{rs}\n"
            f"  Project  : {gr}{project}{rs} (v{version})\n"
            f"  Profiles : {', '.join(profiles) or 'none'}\n"
            f"  Locales  : {', '.join(locales)} {dm}(default: en){rs}\n"
            f"  Manuals  : {manuals_line}\n"
            f"  Topics   : {ye}make guide TOPIC=<start|new|dev|i18n|security|release|bot|troubleshoot>{rs}\n"
        ),
        "new": (
            f"{b}{cy}[NEW] Create a New Standardized Project{rs}\n"
            f"  # Blank project with custom stack & .venv:\n"
            f"  {gr}./scripts/create_new_project.sh -n my_app -t /path/to/my_app -p python,docker -v{rs}\n\n"
            f"  # Production Telegram RAG Bot blueprint with .venv:\n"
            f"  {gr}./scripts/create_new_project.sh -n clinic_bot -t /path/to/clinic_bot -m telegram-rag-bot -v{rs}\n"
        ),
        "dev": (
            f"{b}{cy}[DEV] Daily Engineering Cycle{rs}\n"
            f"  1. {ye}/plan{rs}           Align architecture & tests before editing code\n"
            f"  2. Code           Strictly English identifiers, comments, docstrings & docs\n"
            f"  3. Web UI         Use {gr}npx -y modern-web-guidance@latest search <query>{rs} & {gr}make web-audit{rs}\n"
            f"  4. Localize       Edit locales/en/common.json -> run {gr}make sync-i18n{rs}\n"
            f"  5. Verify         Run {gr}make validate && make test && pre-commit run --all-files{rs}\n"
            f"  6. Commit         English Conventional Commit ({ye}feat:{rs} | {ye}fix:{rs} | {ye}docs:{rs} | {ye}security:{rs})\n"
        ),
        "i18n": (
            f"{b}{cy}[I18N] 7-Locale Translation Workflow (Default: en){rs}\n"
            f"  # 1. Add keys to locales/en/common.json (or templates/telegram-rag-bot/locales/en/common.json)\n"
            f"  # 2. Propagate missing keys to de, fr, fi, ru, ka, el:\n"
            f"  {gr}make sync-i18n{rs}               {dm}(or: python3 scripts/sync_i18n.py --dry-run){rs}\n"
            f"  # 3. Replace [UNTRANSLATED] markers, then verify 100% key parity:\n"
            f"  {gr}make validate-i18n{rs}\n"
        ),
        "security": (
            f"{b}{cy}[SECURITY & PRIVACY] Quality & Compliance Gates{rs}\n"
            f"  {gr}make validate{rs}                Master check (SemVer, i18n, security, privacy, Python, SQL RLS)\n"
            f"  {gr}make security{rs}                Secrets, .env block, TLS bypasses, Dockerfile non-root\n"
            f"  {gr}make privacy{rs}                 GDPR / UK GDPR / ePrivacy / CCPA / 152-FZ compliance check\n"
            f"  {gr}make setup{rs}                   Install/repair local pre-commit & commit-msg hooks\n"
            f"  {dm}Rule: Never bypass hooks with --no-verify. Bot rights: /export_data, /forget, /privacy.{rs}\n"
        ),
        "release": (
            f"{b}{cy}[RELEASE] Strict SemVer 2.0.0 Workflow{rs}\n"
            f"  {ye}PATCH (x.y.Z){rs}: fix:, security:, docs:, i18n:, refactor:, test:, chore:\n"
            f"  {ye}MINOR (x.Y.0){rs}: feat: (new template, standard profile, or locale)\n"
            f"  {ye}MAJOR (X.0.0){rs}: <type>!: or BREAKING CHANGE: footer\n\n"
            f"  {gr}make version{rs}                 Show current VERSION and latest Git tag\n"
            f"  {gr}make release-check{rs}           Preview next bump & CHANGELOG entry (dry-run)\n"
            f"  {gr}python3 scripts/bump_version.py --auto --commit --tag{rs}\n"
            f"  {gr}git push origin main --tags{rs}  Trigger GitHub Release workflow\n"
        ),
        "bot": (
            f"{b}{cy}[BOT] Telegram RAG Bot Operations (run in templates/telegram-rag-bot/){rs}\n"
            f"  {gr}make run{rs}                     Build & start in Polling mode\n"
            f"  {gr}make up-tunnel{rs}               Start Webhook mode behind Cloudflare Tunnel\n"
            f"  {gr}make logs{rs} / {gr}make status{rs}      Inspect container health & live output\n"
            f"  {gr}make backup{rs} / {gr}make update{rs}    Archive docs+storage+.env or update VPS deploy\n"
        ),
        "troubleshoot": (
            f"{b}{cy}[TROUBLESHOOT] Common Errors & Fast Fixes{rs}\n"
            f"  - commit-msg rejected   -> Use English Conventional Commit: feat(scope): description\n"
            f"  - i18n parity failed    -> Run {gr}make sync-i18n{rs} and translate [UNTRANSLATED] keys\n"
            f"  - SemVer parity failed  -> Align VERSION, config/project-profile.json, CHANGELOG.md\n"
            f"  - .env blocked on commit-> Unstage .env (only .env.example may be committed)\n"
            f"  - Hooks missing         -> Run {gr}make setup{rs}\n"
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Display interactive developer manual recipes in the terminal."
    )
    parser.add_argument(
        "--topic",
        choices=TOPICS,
        default="all",
        help="Focus on a specific workflow topic (default: all)",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI color escape sequences",
    )
    args = parser.parse_args()

    use_color = sys.stdout.isatty() and not args.no_color
    c = _colors(use_color)
    project, version, profiles, locales = load_context()
    sections = build_sections(c, project, version, profiles, locales)

    print()
    if args.topic == "all":
        for key in ("start", "new", "dev", "i18n", "security", "release", "bot", "troubleshoot"):
            print(sections[key])
    else:
        print(sections[args.topic])

    return 0


if __name__ == "__main__":
    sys.exit(main())
