#!/usr/bin/env python3
"""Workflow A — runs BEFORE Edit/Write.

- Blocks edits outside the project or to protected files (.env, keys, .git/).
- If the target file already has uncommitted changes that Claude did NOT make in this
  session, asks the human before overwriting (protects unrelated work in progress).
- Otherwise allows, and tells Claude how many other files are dirty.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooklib import block, emit, git, load_state, project_dir, read_event  # noqa: E402

PROTECTED_NAMES = {".env", "id_rsa", "id_ed25519", "credentials.json"}
PROTECTED_SUFFIXES = {".pem", ".key", ".p12"}
PROTECTED_PARTS = {".git", "secrets"}


def is_protected(path: Path) -> bool:
    return (
        path.name in PROTECTED_NAMES
        or path.name.startswith(".env.")
        or path.suffix in PROTECTED_SUFFIXES
        or bool(PROTECTED_PARTS & set(path.parts))
    )


def main() -> None:
    event = read_event()
    file_path = event.get("tool_input", {}).get("file_path")
    if not file_path:
        return
    root = project_dir(event)
    target = Path(file_path)
    target = (target if target.is_absolute() else root / target).resolve()

    try:
        rel = target.relative_to(root)
    except ValueError:
        block(f"Blocked: {target} is outside the project ({root}).")
        return
    if is_protected(rel):
        block(f"Blocked: {rel} is a protected file (secrets/keys/.git). Edit it manually.")

    dirty = [line[3:] for line in git(["status", "--porcelain"], root).splitlines() if line]
    state = load_state(root, event.get("session_id", "unknown"))
    rel_str = rel.as_posix()

    if rel_str in dirty and rel_str not in state["edited_files"]:
        emit(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": (
                        f"{rel_str} has uncommitted changes made outside this session. "
                        "Overwrite them?"
                    ),
                }
            }
        )
        return

    others = [f for f in dirty if f != rel_str]
    if others:
        emit(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "additionalContext": (
                        f"Git: {len(others)} other file(s) have uncommitted changes "
                        f"({', '.join(others[:5])}). Do not modify them unless asked."
                    ),
                }
            }
        )


if __name__ == "__main__":
    main()
