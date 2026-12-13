#!/usr/bin/env python3
"""Workflow E — runs BEFORE every Bash command.

Edit/Write hooks never see files changed by shell commands, so this closes that gap
for the dangerous cases only: it blocks a Bash command that writes to a protected
file (.env, keys, .git/, secrets/) or to a path outside the project, via
>, >>, tee, sed -i, cp/mv or a Python open(..., "w") / write_text call.
Ordinary writes inside the project (e.g. `pytest > out.txt`) are allowed.

This is a heuristic on the command text, not a sandbox: it catches the common
patterns, and the CLAUDE.md rule "change files only with Edit/Write" does the rest.
"""

from __future__ import annotations

import os
import re
import shlex
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooklib import block, is_protected, project_dir, read_event  # noqa: E402

REDIRECT = re.compile(r"(?<![0-9&<>])(?:[0-9]?>>?|&>>?)\s*(?!&)([^\s;&|()<>]+)")
PY_OPEN = re.compile(r"""open\(\s*['"]([^'"]+)['"]\s*,\s*['"][^'"]*[wax+]""")
PY_WRITE = re.compile(r"""Path\(\s*['"]([^'"]+)['"]\s*\)\.write_(?:text|bytes)""")
SEGMENT_SPLIT = re.compile(r"\|\||&&|[;|\n]")
SAFE_DIRS = ("/dev/", tempfile.gettempdir().rstrip("/") + "/", "/tmp/", "/private/tmp/")


def _tokens(segment: str) -> list[str]:
    try:
        return shlex.split(segment)
    except ValueError:
        return segment.split()


def write_targets(command: str) -> list[str]:
    """Paths a shell command would write to (best effort)."""
    targets = REDIRECT.findall(command)
    targets += PY_OPEN.findall(command) + PY_WRITE.findall(command)
    for segment in SEGMENT_SPLIT.split(command):
        words = _tokens(segment)
        if not words:
            continue
        cmd, args = words[0], [w for w in words[1:] if not w.startswith("-")]
        if cmd == "tee":
            targets += args
        elif cmd in {"cp", "mv", "install"} and len(args) >= 2:
            targets.append(args[-1])
        elif cmd == "sed" and any(w.startswith("-i") for w in words[1:]) and len(args) >= 2:
            targets += args[1:]
    return targets


def reason(target: str, root: Path, cwd: Path) -> str | None:
    """Why writing to target is not allowed, or None if it is fine."""
    if "$" in target or "`" in target:
        return None  # unresolvable at hook time
    path = Path(os.path.expanduser(target))
    path = (path if path.is_absolute() else cwd / path).resolve()
    try:
        rel = path.relative_to(root)
    except ValueError:
        # Outside the project: only scratch locations are fine. Checked after the
        # project test so a project that itself lives under /tmp stays protected.
        if str(path).startswith(SAFE_DIRS) or str(path) in {"/dev/null", "/tmp"}:
            return None
        return f"{path} is outside the project ({root})"
    if is_protected(rel):
        return f"{rel} is a protected file (secrets/keys/.git)"
    return None


def main() -> None:
    event = read_event()
    command = event.get("tool_input", {}).get("command", "")
    if not command:
        return
    root = project_dir(event)
    cwd = Path(event.get("cwd") or root).resolve()
    for target in write_targets(command):
        why = reason(target, root, cwd)
        if why:
            block(
                f"Blocked: this shell command writes to {why}. "
                "Change project files with the Edit/Write tools instead; "
                "protected files must be edited manually by the human."
            )


if __name__ == "__main__":
    main()
