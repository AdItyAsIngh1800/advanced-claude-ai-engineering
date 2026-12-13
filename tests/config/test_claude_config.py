"""Structural tests for the Claude Code configuration: skills, agents and settings."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SKILLS = sorted(ROOT.glob("skills/*/*/SKILL.md"))
AGENTS = sorted(ROOT.glob("agents/*/*.md"))
COMMANDS = sorted(ROOT.glob("commands/*.md"))
REQUIRED_SECTIONS = [
    "## Purpose",
    "## When to activate",
    "## Required inputs",
    "## Procedure",
    "## Expected output",
    "## Validation checklist",
    "## Known limitations",
    "## Example",
]
HIERARCHY = {
    "principal-ai-architect",
    "research-scientist",
    "data-engineering-specialist",
    "ml-dl-engineer",
    "mlops-engineer",
    "qa-testing-engineer",
    "security-reviewer",
    "independent-code-reviewer",
}
UTILITY_AGENTS = {"quick-fixer"}
READ_ONLY_AGENTS = {
    "principal-ai-architect",
    "research-scientist",
    "security-reviewer",
    "independent-code-reviewer",
}


def frontmatter(path: Path) -> dict:
    match = re.match(r"^---\n(.*?)\n---\n", path.read_text(), flags=re.S)
    assert match, f"{path} has no YAML frontmatter"
    return yaml.safe_load(match.group(1))


def test_twenty_skills_exist():
    assert len(SKILLS) == 20


@pytest.mark.parametrize("path", SKILLS, ids=lambda p: p.parent.name)
def test_skill_is_well_formed(path):
    meta = frontmatter(path)
    assert meta["name"] == path.parent.name
    assert 30 < len(meta["description"]) <= 1024
    text = path.read_text()
    for section in REQUIRED_SECTIONS:
        assert section in text, f"{path.parent.name} missing {section}"
    assert "- [ ]" in text, "validation checklist needs checkbox items"


def test_agent_hierarchy_is_complete():
    assert {frontmatter(p)["name"] for p in AGENTS} == HIERARCHY | UTILITY_AGENTS


def test_quick_fixer_cannot_run_commands_or_create_files():
    meta = frontmatter(ROOT / "agents/utility/quick-fixer.md")
    tools = {t.strip() for t in meta["tools"].split(",")}
    assert not tools & {"Bash", "Write"} and meta["model"] == "haiku"


def test_commit_command_runs_on_sonnet_with_git_only_tools():
    meta = frontmatter(ROOT / "commands/commit.md")
    assert meta["model"] == "sonnet"
    tools = [t.strip() for t in meta["allowed-tools"].split(", ")]
    assert tools and all(t.startswith(("Bash(git ", "Bash(gh pr list ")) for t in tools)
    assert not any("push" in t or "merge" in t for t in tools)


def test_pr_command_pushes_only_the_topic_branch_and_never_merges():
    meta = frontmatter(ROOT / "commands/pr.md")
    assert meta["model"] == "sonnet"
    tools = [t.strip() for t in meta["allowed-tools"].split(", ")]
    pushes = [t for t in tools if "push" in t]
    assert pushes == ["Bash(git push -u origin *)"]
    assert not any(w in t for t in tools for w in ("merge", "--force", "review", "close"))
    body = (ROOT / "commands/pr.md").read_text()
    assert "claude-projects-attribution" in body and "Generated with [Claude Code]" in body


def test_team_command_drives_the_hierarchy():
    assert COMMANDS, "no slash commands found"
    for path in COMMANDS:
        assert frontmatter(path)["description"]
    team = (ROOT / "commands/team.md").read_text()
    for agent in ("principal-ai-architect", "independent-code-reviewer", "qa-testing-engineer"):
        assert agent in team


@pytest.mark.parametrize("path", AGENTS, ids=lambda p: p.stem)
def test_agent_tools_follow_least_privilege(path):
    meta = frontmatter(path)
    tools = {t.strip() for t in meta["tools"].split(",")}
    if meta["name"] in READ_ONLY_AGENTS:
        assert not tools & {"Edit", "Write"}, f"{meta['name']} must be read-only"
    assert meta["model"] in {"opus", "sonnet", "haiku", "inherit"}


def test_settings_risk_tiers_and_hooks():
    settings = json.loads((ROOT / "claude_configuration/settings/settings.json").read_text())
    perms = settings["permissions"]
    assert "Bash(rm -rf *)" in perms["deny"] and "Read(./.env)" in perms["deny"]
    assert "Bash(git push *)" in perms["ask"] and "Bash(rm *)" in perms["ask"]
    assert not set(perms["allow"]) & (set(perms["ask"]) | set(perms["deny"]))
    hooks = settings["hooks"]
    assert {"PreToolUse", "PostToolUse", "Stop"} <= hooks.keys()
    for event in hooks.values():
        for group in event:
            for hook in group["hooks"]:
                script = re.search(r"hooks/[\w/]+\.py", hook["command"]).group(0)
                assert (ROOT / script).is_file(), script


def test_hooks_use_project_venv_and_guard_bash_writes():
    settings = json.loads((ROOT / "claude_configuration/settings/settings.json").read_text())
    commands = [
        hook["command"]
        for event in settings["hooks"].values()
        for group in event
        for hook in group["hooks"]
    ]
    # The system python3 may lack ruff/pytest; hooks must run with the project's venv.
    for command in commands:
        assert command.startswith('"$CLAUDE_PROJECT_DIR/.venv/bin/python" '), command
    bash_hooks = [
        hook
        for group in settings["hooks"]["PreToolUse"]
        if group["matcher"] == "Bash"
        for hook in group["hooks"]
    ]
    guard = [h for h in bash_hooks if "pre_bash_write_guard.py" in h["command"]]
    assert guard and "if" not in guard[0], "Bash write guard must run on every Bash command"
    git_guard = [h for h in bash_hooks if "pre_git_guard.py" in h["command"]]
    assert git_guard and "if" not in git_guard[0], "PR-only git guard must run on every command"
