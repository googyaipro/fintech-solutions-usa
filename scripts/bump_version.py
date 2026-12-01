#!/usr/bin/env python3
"""Automated Semantic Versioning (SemVer 2.0.0) & CHANGELOG manager.

Supports:
- Strict SemVer parsing and bumping (patch, minor, major).
- Automated bump level inference (--auto) from Conventional Commits since last v* tag.
- Atomic updates to VERSION, config/project-profile.json, and CHANGELOG.md.
- Pre-release quality gate execution via scripts/validate_project.py.
- Optional release commit and annotated Git tag creation (--commit --tag).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

SEMVER_PATTERN = re.compile(
    r"^(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<prerelease>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+(?P<build>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)

COMMIT_HEADER_RE = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<breaking>!)?:\s*(?P<desc>.+)$"
)


def parse_semver(version_str: str) -> tuple[int, int, int]:
    """Parse strict X.Y.Z SemVer string into integer tuple."""
    match = SEMVER_PATTERN.match(version_str.strip())
    if not match:
        raise ValueError(f"Invalid SemVer string: '{version_str}'")
    return (
        int(match.group("major")),
        int(match.group("minor")),
        int(match.group("patch")),
    )


def bump_semver(current: str, level: str) -> str:
    """Compute next SemVer string for 'patch', 'minor', or 'major'."""
    major, minor, patch = parse_semver(current)
    if level == "major":
        return f"{major + 1}.0.0"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    if level == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError(f"Unsupported bump level: '{level}'")


def classify_commits(commits: list[tuple[str, str]]) -> str:
    """Determine highest SemVer bump level from list of (subject, body) tuples."""
    level = "patch"
    for subject, body in commits:
        if "BREAKING CHANGE:" in body or "BREAKING-CHANGE:" in body:
            return "major"
        match = COMMIT_HEADER_RE.match(subject.strip())
        if match:
            if match.group("breaking") == "!":
                return "major"
            if match.group("type") == "feat":
                level = "minor"
    return level


def get_latest_git_tag(repo_root: Path = ROOT) -> str | None:
    """Return latest v*.*.* tag reachable from HEAD, or None."""
    result = subprocess.run(
        ["git", "describe", "--tags", "--match", "v[0-9]*.[0-9]*.[0-9]*", "--abbrev=0"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def get_commits_since_tag(tag: str | None, repo_root: Path = ROOT) -> list[tuple[str, str]]:
    """Fetch (subject, body) tuples from git log since tag (or all history)."""
    rev_range = f"{tag}..HEAD" if tag else "HEAD"
    sep_rec = "\x1e"
    sep_fld = "\x1f"
    result = subprocess.run(
        ["git", "log", rev_range, f"--format=%s{sep_fld}%b{sep_rec}"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return []

    commits: list[tuple[str, str]] = []
    for record in result.stdout.split(sep_rec):
        record = record.strip()
        if not record:
            continue
        parts = record.split(sep_fld, 1)
        subject = parts[0].strip()
        body = parts[1].strip() if len(parts) > 1 else ""
        if subject.startswith("chore(release):"):
            continue
        commits.append((subject, body))
    return commits


def format_changelog_section(
    new_version: str,
    commits: list[tuple[str, str]],
    release_date: str | None = None,
) -> str:
    """Build Keep-a-Changelog formatted markdown section from commits."""
    date_str = release_date or dt.date.today().isoformat()
    buckets: dict[str, list[str]] = {
        "Breaking Changes": [],
        "Added": [],
        "Security": [],
        "Fixed": [],
        "Changed": [],
    }

    for subject, body in commits:
        is_breaking = "BREAKING CHANGE:" in body or "BREAKING-CHANGE:" in body
        match = COMMIT_HEADER_RE.match(subject)
        if match:
            ctype = match.group("type")
            scope = match.group("scope")
            desc = match.group("desc")
            label = f"**{scope}**: {desc}" if scope else desc
            if match.group("breaking") == "!" or is_breaking:
                buckets["Breaking Changes"].append(label)
            elif ctype == "feat":
                buckets["Added"].append(label)
            elif ctype == "security":
                buckets["Security"].append(label)
            elif ctype == "fix":
                buckets["Fixed"].append(label)
            else:
                buckets["Changed"].append(label)
        else:
            if is_breaking:
                buckets["Breaking Changes"].append(subject)
            else:
                buckets["Changed"].append(subject)

    lines = [f"## [{new_version}] - {date_str}", ""]
    has_items = False
    for section, items in buckets.items():
        if items:
            has_items = True
            lines.append(f"### {section}")
            for item in items:
                lines.append(f"- {item}")
            lines.append("")
    if not has_items:
        lines.append("### Changed")
        lines.append("- Maintenance release.")
        lines.append("")

    return "\n".join(lines)


def update_changelog_file(changelog_path: Path, section_text: str) -> None:
    """Insert new release section directly under ## [Unreleased] (or file header)."""
    if not changelog_path.is_file():
        content = (
            "# Changelog\n\n"
            "## [Unreleased]\n\n"
            f"{section_text}"
        )
        changelog_path.write_text(content, encoding="utf-8")
        return

    existing = changelog_path.read_text(encoding="utf-8")
    marker = "## [Unreleased]"
    if marker in existing:
        head, tail = existing.split(marker, 1)
        tail = tail.lstrip("\n")
        updated = f"{head}{marker}\n\n{section_text}\n{tail}"
    else:
        updated = f"{section_text}\n{existing}"
    changelog_path.write_text(updated, encoding="utf-8")


def update_profile_version(profile_path: Path, new_version: str) -> None:
    """Update 'version' field in config/project-profile.json."""
    if not profile_path.is_file():
        return
    data: dict[str, Any] = json.loads(profile_path.read_text(encoding="utf-8"))
    data["version"] = new_version
    profile_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bump project SemVer across VERSION, project-profile.json, and CHANGELOG.md."
    )
    parser.add_argument(
        "level",
        nargs="?",
        choices=["patch", "minor", "major"],
        help="Explicit SemVer bump level",
    )
    parser.add_argument(
        "--auto",
        action="store_true",
        help="Infer SemVer bump level automatically from Conventional Commits since last tag",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview version bump and changelog section without modifying files",
    )
    parser.add_argument(
        "--commit",
        action="store_true",
        help="Create release Git commit (chore(release): vX.Y.Z)",
    )
    parser.add_argument(
        "--tag",
        action="store_true",
        help="Create annotated Git tag (vX.Y.Z)",
    )
    args = parser.parse_args()

    if not args.auto and not args.level:
        parser.error("Specify either an explicit level (patch|minor|major) or --auto.")

    version_file = ROOT / "VERSION"
    profile_file = ROOT / "config" / "project-profile.json"
    changelog_file = ROOT / "CHANGELOG.md"

    if not version_file.is_file():
        print("ERROR: Root VERSION file not found.", file=sys.stderr)
        return 1

    current_version = version_file.read_text(encoding="utf-8").strip()
    latest_tag = get_latest_git_tag()
    commits = get_commits_since_tag(latest_tag)

    bump_level = args.level or classify_commits(commits)
    next_version = bump_semver(current_version, bump_level)
    section_text = format_changelog_section(next_version, commits)

    print(f"Current version : {current_version} (latest tag: {latest_tag or 'none'})")
    print(f"Commits analyzed: {len(commits)}")
    print(f"Inferred/chosen : {bump_level.upper()}")
    print(f"Next version    : {next_version}\n")
    print("--- CHANGELOG PREVIEW ---")
    print(section_text)
    print("-------------------------")

    if args.dry_run:
        print("Dry-run complete. No files were modified.")
        return 0

    version_file.write_text(f"{next_version}\n", encoding="utf-8")
    update_profile_version(profile_file, next_version)
    update_changelog_file(changelog_file, section_text)

    # Run master validation suite before committing/tagging
    validate_script = ROOT / "scripts" / "validate_project.py"
    if validate_script.is_file():
        val_res = subprocess.run([sys.executable, str(validate_script)], cwd=ROOT)
        if val_res.returncode != 0:
            print("❌ Validation failed after version bump.", file=sys.stderr)
            return val_res.returncode

    if args.commit:
        subprocess.run(
            ["git", "add", "VERSION", "config/project-profile.json", "CHANGELOG.md"],
            cwd=ROOT,
            check=True,
        )
        subprocess.run(
            ["git", "commit", "-m", f"chore(release): v{next_version}"],
            cwd=ROOT,
            check=True,
        )

    if args.tag:
        subprocess.run(
            ["git", "tag", "-a", f"v{next_version}", "-m", f"Release v{next_version}"],
            cwd=ROOT,
            check=True,
        )
        print(f"✅ Created annotated Git tag v{next_version}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
