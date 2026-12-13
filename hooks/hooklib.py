"""Shared helpers for Claude Code hook scripts (stdlib only).

Hooks receive a JSON event on stdin. Exit code 0 = proceed (stdout may hold a JSON
decision), exit code 2 = block / feed stderr back to Claude. See
https://code.claude.com/docs/en/hooks
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

STATE_DIR_NAME = ".hook_state"
PROTECTED_NAMES = {".env", "id_rsa", "id_ed25519", "credentials.json"}
PROTECTED_SUFFIXES = {".pem", ".key", ".p12"}
PROTECTED_PARTS = {".git", "secrets"}


def is_protected(path: Path) -> bool:
    """True for secrets, keys and git internals (path relative to the project root)."""
    return (
        path.name in PROTECTED_NAMES
        or path.name.startswith(".env.")
        or path.suffix in PROTECTED_SUFFIXES
        or bool(PROTECTED_PARTS & set(path.parts))
    )


def read_event() -> dict[str, Any]:
    """Parse the hook event from stdin. Returns {} on empty input."""
    raw = sys.stdin.read()
    return json.loads(raw) if raw.strip() else {}


def project_dir(event: dict[str, Any]) -> Path:
    """Project root: $CLAUDE_PROJECT_DIR if set, else the event's cwd."""
    root = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()
    return Path(root).resolve()


def run(cmd: list[str], cwd: Path, timeout: int = 120) -> subprocess.CompletedProcess[str]:
    """Run a command without a shell and capture output."""
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def git(args: list[str], cwd: Path) -> str:
    """Run git and return stdout ('' if git is unavailable or this is not a repo)."""
    try:
        result = run(["git", *args], cwd)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""
    return result.stdout if result.returncode == 0 else ""


def _state_path(root: Path, session_id: str) -> Path:
    safe = "".join(c for c in session_id if c.isalnum() or c in "-_") or "unknown"
    return root / STATE_DIR_NAME / f"{safe}.json"


def load_state(root: Path, session_id: str) -> dict[str, Any]:
    path = _state_path(root, session_id)
    if path.exists():
        return json.loads(path.read_text())
    return {"edited_files": [], "last_checks": None}


def save_state(root: Path, session_id: str, state: dict[str, Any]) -> None:
    path = _state_path(root, session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2))


def emit(payload: dict[str, Any]) -> None:
    """Print a JSON decision for Claude Code (only meaningful with exit 0)."""
    print(json.dumps(payload))


def block(message: str) -> None:
    """Block the action (exit 2) and send the reason to Claude."""
    print(message, file=sys.stderr)
    sys.exit(2)
