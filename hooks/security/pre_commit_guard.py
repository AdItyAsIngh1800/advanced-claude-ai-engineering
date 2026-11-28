#!/usr/bin/env python3
"""Workflow C — runs BEFORE `git commit` (Bash tool, filtered by `if: Bash(git commit *)`).

Blocks the commit if the staged changes contain likely credentials, secret files,
or unintentionally large files. On success, gives Claude a summary of what is staged.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooklib import block, emit, git, project_dir, read_event  # noqa: E402

MAX_BYTES = 5 * 1024 * 1024
SECRET_PATTERNS = {
    "AWS access key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "Anthropic API key": re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),
    "OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9]{32,}"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}"),
    "Google API key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "Private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "Hard-coded secret": re.compile(
        r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"\s]{16,}['\"]"
    ),
}
SECRET_FILES = re.compile(r"(^|/)(\.env(\..+)?|id_rsa|id_ed25519|.*\.pem|credentials\.json)$")


def scan_diff(diff: str) -> list[str]:
    """Return findings for added lines in a unified diff."""
    findings, current = [], "?"
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            for label, pattern in SECRET_PATTERNS.items():
                if pattern.search(line):
                    findings.append(f"{label} in {current}: {line[:80].strip()}")
    return findings


def main() -> None:
    event = read_event()
    command = event.get("tool_input", {}).get("command", "")
    if "git commit" not in command:
        return
    root = project_dir(event)
    commit_all = bool(re.search(r"\s(-a|--all|-am)\b", command))
    diff_args = ["diff", "HEAD"] if commit_all else ["diff", "--cached"]

    files = [f for f in git([*diff_args, "--name-only"], root).splitlines() if f]
    if not files:
        return

    problems = [f"Secret-like file staged: {f}" for f in files if SECRET_FILES.search(f)]
    for f in files:
        path = root / f
        if path.is_file() and path.stat().st_size > MAX_BYTES:
            problems.append(f"Large file ({path.stat().st_size / 1e6:.1f} MB): {f}")
    problems += scan_diff(git([*diff_args, "--unified=0"], root))

    if problems:
        block("Commit blocked by pre-commit guard:\n- " + "\n- ".join(problems))

    stat = git([*diff_args, "--stat"], root).strip().splitlines()
    emit(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "additionalContext": "Pre-commit guard passed. Staged: "
                + (stat[-1] if stat else f"{len(files)} files"),
            }
        }
    )


if __name__ == "__main__":
    main()
