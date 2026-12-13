#!/usr/bin/env python3
"""Workflow F — runs BEFORE every Bash command: all changes go through pull requests.

Blocks `git commit` while the project is on main/master, and `git push` that targets
main/master or forces (--force, -f, --force-with-lease, +refspec). Merging happens on
GitHub after CI is green, by the human.
"""

from __future__ import annotations

import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooklib import block, git, project_dir, read_event  # noqa: E402

PROTECTED = {"main", "master"}
SEGMENTS = re.compile(r"&&|\|\||[;|\n]")


def git_args(segment: str) -> list[str] | None:
    """Return the arguments after `git` (skipping -C/-c options), or None if not git."""
    try:
        words = shlex.split(segment)
    except ValueError:
        words = segment.split()
    if "git" not in words:
        return None
    rest = words[words.index("git") + 1 :]
    while rest and rest[0] in ("-C", "-c"):
        rest = rest[2:]
    return rest or None


def violation(command: str, branch: str) -> str | None:
    """Explain why the command breaks the PR workflow, or None if it is fine."""
    for segment in SEGMENTS.split(command):
        args = git_args(segment)
        if not args:
            continue
        sub, opts = args[0], args[1:]
        if sub == "commit" and branch in PROTECTED:
            return (
                f"commits directly on {branch}. Switch to the branch of the open PR for this "
                "topic, or create one with `git switch -c <type>/<topic>`, then commit."
            )
        if sub != "push":
            continue
        if any(o in ("-f", "--force") or o.startswith(("--force", "+")) for o in opts):
            return "force-pushes. Shared history is never rewritten; push new commits instead."
        targets = [o for o in opts if not o.startswith("-")][1:]  # first one is the remote
        names = {t.split(":")[-1].removeprefix("refs/heads/") for t in targets}
        names = {branch if n == "HEAD" else n for n in names}
        if names & PROTECTED or (not targets and branch in PROTECTED):
            return "pushes to main. Push the topic branch and open or update its PR (/pr)."
    return None


def main() -> None:
    event = read_event()
    command = event.get("tool_input", {}).get("command", "")
    if "git" not in command:
        return
    branch = git(["branch", "--show-current"], project_dir(event)).strip()
    why = violation(command, branch)
    if why:
        block(f"Blocked: this command {why} All changes go through pull requests.")


if __name__ == "__main__":
    main()
