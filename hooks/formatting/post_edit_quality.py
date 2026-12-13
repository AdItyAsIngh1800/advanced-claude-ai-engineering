#!/usr/bin/env python3
"""Workflow B — runs AFTER Edit/Write on Python files.

1. ruff format <file>
2. ruff check <file>
3. pytest on the related test file(s) (tests/test_<module>.py anywhere in the repo)

On failure, exits 2 so the error output is fed back to Claude to fix.
Records the edited file and check results for the session summary (Workflow D).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooklib import block, load_state, project_dir, read_event, run, save_state  # noqa: E402

SKIP_DIRS = {".venv", "venv", "node_modules", ".git", ".hook_state"}


def related_tests(root: Path, target: Path) -> list[Path]:
    if target.name.startswith("test_"):
        return [target]
    name = f"test_{target.stem}.py"
    return [p for p in root.rglob(name) if not SKIP_DIRS & set(p.relative_to(root).parts)]


def main() -> None:
    event = read_event()
    file_path = event.get("tool_input", {}).get("file_path")
    if not file_path:
        return
    root = project_dir(event)
    target = Path(file_path).resolve()
    session_id = event.get("session_id", "unknown")

    state = load_state(root, session_id)
    try:
        rel = target.relative_to(root).as_posix()
    except ValueError:
        return
    if rel not in state["edited_files"]:
        state["edited_files"].append(rel)

    if target.suffix != ".py" or not target.exists():
        save_state(root, session_id, state)
        return

    failures: list[str] = []
    checks: dict[str, str] = {}
    # Prefer the ruff installed next to this interpreter (.venv), even if PATH lacks it.
    ruff = shutil.which("ruff", path=str(Path(sys.executable).parent)) or shutil.which("ruff")
    if ruff:
        run([ruff, "format", str(target)], root)
        lint = run([ruff, "check", str(target)], root)
        checks["ruff"] = "pass" if lint.returncode == 0 else "fail"
        if lint.returncode != 0:
            failures.append(f"ruff check failed:\n{lint.stdout[-3000:]}")
    else:
        checks["ruff"] = "skipped (ruff not installed)"

    tests = related_tests(root, target)
    if tests:
        try:
            result = run([sys.executable, "-m", "pytest", "-q", *map(str, tests)], root, 300)
            checks["pytest"] = "pass" if result.returncode == 0 else "fail"
            if result.returncode != 0:
                failures.append(f"pytest failed:\n{result.stdout[-3000:]}")
        except subprocess.TimeoutExpired:
            checks["pytest"] = "timeout"
            failures.append("pytest timed out after 300s")
    else:
        checks["pytest"] = "no related tests"

    state["last_checks"] = {
        "file": rel,
        "checks": checks,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    save_state(root, session_id, state)

    if failures:
        block(f"Quality checks failed after editing {rel}:\n\n" + "\n\n".join(failures))


if __name__ == "__main__":
    main()
