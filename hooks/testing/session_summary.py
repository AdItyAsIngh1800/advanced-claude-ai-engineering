#!/usr/bin/env python3
"""Workflow D — runs on Stop (when Claude finishes a response).

Appends a record of files modified and the latest check results to
`logs/session_log.jsonl`, and shows a one-line summary to the user.
Reminds Claude to update docs when source changed but no docs did.
Never blocks (avoids stop-loops).
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooklib import emit, load_state, project_dir, read_event  # noqa: E402

DOC_SUFFIXES = {".md", ".rst"}


def main() -> None:
    event = read_event()
    if event.get("stop_hook_active"):
        return
    root = project_dir(event)
    state = load_state(root, event.get("session_id", "unknown"))
    edited = state["edited_files"]
    if not edited:
        return

    record = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "session_id": event.get("session_id"),
        "files_modified": edited,
        "last_checks": state["last_checks"],
    }
    log = root / "logs" / "session_log.jsonl"
    log.parent.mkdir(exist_ok=True)
    with log.open("a") as fh:
        fh.write(json.dumps(record) + "\n")

    code_changed = any(Path(f).suffix == ".py" for f in edited)
    docs_changed = any(Path(f).suffix in DOC_SUFFIXES for f in edited)
    checks = (state["last_checks"] or {}).get("checks", {})
    message = f"Session: {len(edited)} file(s) modified; last checks {checks or 'none'}."
    if code_changed and not docs_changed:
        message += " Code changed without doc updates — check if docs need updating."
    emit({"systemMessage": message})


if __name__ == "__main__":
    main()
