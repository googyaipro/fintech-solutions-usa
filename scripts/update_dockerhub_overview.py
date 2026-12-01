#!/usr/bin/env python3
"""Update Docker Hub repository short description and full Overview Markdown."""

from __future__ import annotations

import base64
import json
import os
import re
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
REPO = os.environ.get("DOCKER_REPO", "igninum/fintech-solutions-usa")
SHORT_DESC = (
    "FinTech Solutions USA: FastAPI + React 19 US Tax (LLC/S-Corp/C-Corp) & Gemini 4 Neon CFO Platform"
)


def _get_hub_jwt() -> str:
    """Authenticate against Docker Hub API v2 using existing Docker CLI credentials."""
    config_path = Path.home() / ".docker" / "config.json"
    if not config_path.is_file():
        raise RuntimeError("~/.docker/config.json not found; run 'docker login' first.")

    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    raw_b64 = cfg.get("auths", {}).get("https://index.docker.io/v1/", {}).get("auth", "")
    if not raw_b64:
        raise RuntimeError("No index.docker.io credential entry found in ~/.docker/config.json.")

    decoded = base64.b64decode(raw_b64).decode("utf-8", errors="ignore")
    if ":" not in decoded:
        raise RuntimeError("Unsupported credential format in ~/.docker/config.json.")

    username, secret = decoded.split(":", 1)
    resp = httpx.post(
        "https://hub.docker.com/v2/users/login/",
        json={"username": username, "password": secret},
        timeout=20,
    )
    resp.raise_for_status()
    token = resp.json().get("token")
    if not isinstance(token, str) or not token:
        raise RuntimeError("Docker Hub login response did not contain a JWT token.")
    return token


def _build_hub_overview() -> str:
    """Transform README.md into clean Docker Hub Overview Markdown without Mermaid raw blocks."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    cleaned = re.sub(r"^\*\*Language:\*\*.*\n+", "", readme, flags=re.MULTILINE)
    cleaned = re.sub(r"```mermaid\n.*?```\n*", "", cleaned, flags=re.DOTALL)
    cleaned = re.sub(
        r"\[(`?[^\]`]+`?)\]\((?!https?://|#)([^)]+)\)",
        lambda m: m.group(1) if m.group(1).startswith("`") else f"`{m.group(1)}`",
        cleaned,
    )

    return cleaned.strip()


def main() -> int:
    overview = _build_hub_overview()
    if len(SHORT_DESC) > 100:
        raise ValueError(f"Short description exceeds 100 chars ({len(SHORT_DESC)})")
    if len(overview) > 25_000:
        raise ValueError(f"Full description exceeds 25,000 chars ({len(overview)})")

    token = _get_hub_jwt()
    url = f"https://hub.docker.com/v2/repositories/{REPO}/"
    resp = httpx.patch(
        url,
        headers={"Authorization": f"Bearer {token}"},
        json={
            "description": SHORT_DESC,
            "full_description": overview,
        },
        timeout=20,
    )
    resp.raise_for_status()
    result = resp.json()
    print(f"Updated Docker Hub repository overview for {REPO}")
    desc_val = result.get("description") or ""
    print(f"Short description ({len(desc_val)} chars): {desc_val}")
    print(f"Full description length: {len(result.get('full_description') or '')} chars")
    print(f"Visibility is_private={result.get('is_private')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
