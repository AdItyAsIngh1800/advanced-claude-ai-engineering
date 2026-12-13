"""Tests for the Claude Code hook scripts. Each hook is run as a subprocess with a JSON
event on stdin, against a throwaway git repository — exactly how Claude Code calls it."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[2] / "hooks"
PRE_EDIT = HOOKS / "security" / "pre_edit_guard.py"
POST_EDIT = HOOKS / "formatting" / "post_edit_quality.py"
PRE_COMMIT = HOOKS / "security" / "pre_commit_guard.py"
STOP = HOOKS / "testing" / "session_summary.py"
PRE_BASH = HOOKS / "security" / "pre_bash_write_guard.py"
PRE_GIT = HOOKS / "security" / "pre_git_guard.py"

FAKE_AWS_KEY = "AKIA" + "ABCDEFGHIJKLMNOP"  # split so this file never trips the guard


def run_hook(script: Path, event: dict, repo: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}
    return subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
    )


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "t@example.com")
    git(tmp_path, "config", "user.name", "Test")
    (tmp_path / "app.py").write_text("x = 1\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "init")
    return tmp_path


def edit_event(path: Path, session: str = "s1") -> dict:
    return {"session_id": session, "tool_name": "Edit", "tool_input": {"file_path": str(path)}}


# ---------- Workflow A: pre-edit guard ----------


def test_pre_edit_blocks_outside_project(repo, tmp_path_factory):
    outside = tmp_path_factory.mktemp("other") / "x.py"
    result = run_hook(PRE_EDIT, edit_event(outside), repo)
    assert result.returncode == 2
    assert "outside the project" in result.stderr


def test_pre_edit_blocks_env_file(repo):
    result = run_hook(PRE_EDIT, edit_event(repo / ".env"), repo)
    assert result.returncode == 2
    assert "protected" in result.stderr


def test_pre_edit_asks_before_overwriting_unrelated_changes(repo):
    (repo / "app.py").write_text("x = 2  # human work in progress\n")
    result = run_hook(PRE_EDIT, edit_event(repo / "app.py"), repo)
    assert result.returncode == 0
    decision = json.loads(result.stdout)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "ask"


def test_pre_edit_allows_clean_file(repo):
    result = run_hook(PRE_EDIT, edit_event(repo / "app.py"), repo)
    assert result.returncode == 0
    assert result.stdout.strip() == ""


# ---------- Workflow B: post-edit quality ----------


@pytest.mark.skipif(shutil.which("ruff") is None, reason="ruff not installed")
def test_post_edit_reports_lint_failure(repo):
    bad = repo / "bad.py"
    bad.write_text("import os\n\nx = 1\n")
    result = run_hook(POST_EDIT, edit_event(bad), repo)
    assert result.returncode == 2
    assert "ruff check failed" in result.stderr


def test_post_edit_runs_related_tests(repo):
    (repo / "calc.py").write_text("def add(a, b):\n    return a - b\n")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_calc.py").write_text(
        "from calc import add\n\n\ndef test_add():\n    assert add(2, 2) == 4\n"
    )
    (repo / "conftest.py").write_text("")
    result = run_hook(POST_EDIT, edit_event(repo / "calc.py"), repo)
    assert result.returncode == 2
    assert "pytest failed" in result.stderr


def test_post_edit_passes_and_records_state(repo):
    good = repo / "good.py"
    good.write_text("x = 1\n")
    result = run_hook(POST_EDIT, edit_event(good, "s2"), repo)
    assert result.returncode == 0, result.stderr
    state = json.loads((repo / ".hook_state" / "s2.json").read_text())
    assert state["edited_files"] == ["good.py"]


def test_session_edits_are_not_treated_as_unrelated(repo):
    (repo / "app.py").write_text("x = 3\n")
    run_hook(POST_EDIT, edit_event(repo / "app.py", "s3"), repo)
    result = run_hook(PRE_EDIT, edit_event(repo / "app.py", "s3"), repo)
    assert '"ask"' not in result.stdout


# ---------- Workflow C: pre-commit guard ----------


def commit_event(command: str = "git commit -m 'msg'") -> dict:
    return {"session_id": "s1", "tool_name": "Bash", "tool_input": {"command": command}}


def test_pre_commit_blocks_secret(repo):
    (repo / "config.py").write_text(f'AWS_KEY = "{FAKE_AWS_KEY}"\n')
    git(repo, "add", "config.py")
    result = run_hook(PRE_COMMIT, commit_event(), repo)
    assert result.returncode == 2
    assert "AWS access key" in result.stderr


def test_pre_commit_blocks_env_file(repo):
    (repo / ".env").write_text("DEBUG=1\n")
    git(repo, "add", "-f", ".env")
    result = run_hook(PRE_COMMIT, commit_event(), repo)
    assert result.returncode == 2
    assert "Secret-like file" in result.stderr


def test_pre_commit_blocks_large_file(repo):
    (repo / "big.bin").write_bytes(b"0" * (6 * 1024 * 1024))
    git(repo, "add", "big.bin")
    result = run_hook(PRE_COMMIT, commit_event(), repo)
    assert result.returncode == 2
    assert "Large file" in result.stderr


def test_pre_commit_allows_clean_change(repo):
    (repo / "app.py").write_text("x = 42\n")
    git(repo, "add", "app.py")
    result = run_hook(PRE_COMMIT, commit_event(), repo)
    assert result.returncode == 0
    assert "passed" in json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]


def test_pre_commit_checks_unstaged_with_dash_a(repo):
    (repo / "app.py").write_text(f'TOKEN = "{FAKE_AWS_KEY}"\n')
    result = run_hook(PRE_COMMIT, commit_event("git commit -am 'msg'"), repo)
    assert result.returncode == 2


# ---------- Workflow D: session summary ----------


def test_stop_writes_session_log(repo):
    run_hook(POST_EDIT, edit_event(repo / "app.py", "s4"), repo)
    result = run_hook(STOP, {"session_id": "s4", "stop_hook_active": False}, repo)
    assert result.returncode == 0
    assert "1 file(s) modified" in json.loads(result.stdout)["systemMessage"]
    record = json.loads((repo / "logs" / "session_log.jsonl").read_text().splitlines()[-1])
    assert record["files_modified"] == ["app.py"]


def test_stop_does_nothing_when_already_active(repo):
    result = run_hook(STOP, {"session_id": "s4", "stop_hook_active": True}, repo)
    assert result.returncode == 0
    assert result.stdout == ""


# ---------- Workflow E: Bash write guard ----------


def bash_event(command: str, repo: Path) -> dict:
    return {
        "session_id": "s5",
        "cwd": str(repo),
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }


@pytest.mark.parametrize(
    "command",
    [
        "echo SECRET=1 > .env",
        "echo x >> .env.local",
        "printf key | tee id_rsa",
        "sed -i '' 's/a/b/' .git/config",
        "cp app.py /opt/outside.py",  # not ../: on Linux CI the project's parent is in /tmp
        "mv app.py ~/stolen.py",
        "echo hi > /etc/hosts",
        "python3 -c \"open('.env', 'w').write('x')\"",
        "python3 - <<'EOF'\nfrom pathlib import Path\nPath('server.pem').write_text('k')\nEOF",
        "ls && cat app.py > secrets/app.py",
    ],
)
def test_bash_guard_blocks_writes_to_protected_or_outside(repo, command):
    result = run_hook(PRE_BASH, bash_event(command, repo), repo)
    assert result.returncode == 2, command
    assert "Edit/Write" in result.stderr


def test_bash_guard_protects_a_project_that_lives_under_tmp():
    # Regression: /tmp is an allowed scratch area, but a project inside /tmp
    # (as on Linux CI runners) must still have its .env and .git protected.
    project = Path(tempfile.mkdtemp(dir="/tmp")).resolve()
    try:
        result = run_hook(PRE_BASH, bash_event("echo x > .env", project), project)
        assert result.returncode == 2
        result = run_hook(PRE_BASH, bash_event("echo x > notes.txt", project), project)
        assert result.returncode == 0
    finally:
        shutil.rmtree(project)


@pytest.mark.parametrize(
    "command",
    [
        "pytest -q > test_output.txt 2>&1",
        "ruff check . >> logs/ruff.log",
        "echo done >&2",
        "cat app.py > /dev/null",
        "python -c 'import sys; print(1)' > /tmp/out.txt",
        "cp app.py app_backup.py",
        "sed -n 1,5p app.py",
        "git commit -m 'compare a > b'",
        "git status",
    ],
)
def test_bash_guard_allows_ordinary_commands(repo, command):
    result = run_hook(PRE_BASH, bash_event(command, repo), repo)
    assert result.returncode == 0, result.stderr


# ---------- Workflow F: PR-only git guard ----------


@pytest.mark.parametrize(
    "command",
    [
        "git commit -m 'x'",
        "git add . && git commit -am 'x'",
        "git -C . commit -m 'x'",
        "git push",
        "git push origin main",
        "git push -u origin HEAD",
    ],
)
def test_git_guard_blocks_commit_and_push_on_main(repo, command):
    git(repo, "branch", "-M", "main")
    result = run_hook(PRE_GIT, bash_event(command, repo), repo)
    assert result.returncode == 2, command
    assert "pull requests" in result.stderr


@pytest.mark.parametrize(
    "command",
    [
        "git push origin feat/x:main",
        "git push origin refs/heads/main",
        "git push --force origin feat/x",
        "git push -f",
        "git push --force-with-lease origin feat/x",
        "git push origin +feat/x",
    ],
)
def test_git_guard_blocks_pushes_to_main_and_force_pushes_from_a_branch(repo, command):
    git(repo, "switch", "-qc", "feat/x")
    result = run_hook(PRE_GIT, bash_event(command, repo), repo)
    assert result.returncode == 2, command


@pytest.mark.parametrize(
    "command",
    [
        "git commit -m 'work on main later'",
        "git push -u origin feat/x",
        "git push",
        "git status && git log --oneline -3",
        "git diff main...HEAD",
        "echo main",
    ],
)
def test_git_guard_allows_topic_branch_work(repo, command):
    git(repo, "switch", "-qc", "feat/x")
    result = run_hook(PRE_GIT, bash_event(command, repo), repo)
    assert result.returncode == 0, result.stderr
