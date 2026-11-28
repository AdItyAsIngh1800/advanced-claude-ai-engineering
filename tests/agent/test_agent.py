"""Tests for the bounded AI agent: planning, permissions, approval, limits, validation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from projects.ai_agent.agent import Agent, default_agent
from projects.ai_agent.planner import RuleBasedPlanner
from projects.ai_agent.tools import build_registry, safe_arithmetic

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def tools(tmp_path):
    return build_registry(tmp_path / "ws", search_fn=lambda q: {"answer": f"about {q}"})


# planner
def test_planner_decomposes_multi_part_task():
    plan = RuleBasedPlanner().plan("explain data leakage then calculate 2 * 21; dance a jig")
    assert [s.tool for s in plan.steps] == ["search_docs", "calculator"]
    assert plan.steps[1].args == {"expression": "2 * 21"}
    assert plan.unplanned == ["dance a jig"]


# safe calculator
def test_safe_arithmetic():
    assert safe_arithmetic("(2 + 3) * 4 / 2") == 10
    for bad in ["__import__('os')", "2 ** 1000", "open('x')", "a + 1"]:
        with pytest.raises((ValueError, SyntaxError)):
            safe_arithmetic(bad)


# execution
def test_agent_completes_and_reports(tools):
    report = Agent(tools).run("calculate 6 * 7 then search what is bm25")
    assert report.success
    assert report.steps[0].output == 42


def test_schema_validation_blocks_path_traversal(tools, tmp_path):
    result = tools["write_note"].run({"name": "../escape", "content": "x"})
    assert not result.ok and result.error.startswith("Invalid input")
    assert not (tmp_path / "escape.md").exists()


def test_unmappable_subtask_is_reported_as_unplanned(tools):
    report = Agent(tools).run("save note bad/name: hi")
    assert not report.success and report.unplanned == ["save note bad/name: hi"]


def test_tool_errors_become_failed_steps(tools):
    report = Agent(tools).run("calculate 1 / 0")
    assert report.steps[0].status == "failed" and "ZeroDivisionError" in report.steps[0].error


# permissions
def test_high_risk_denied_by_default(tools, tmp_path):
    agent = Agent(tools)
    agent.run("save note keep: important")
    report = agent.run("delete note keep")
    assert report.steps[0].status == "denied"
    assert (tmp_path / "ws" / "keep.md").exists()


def test_high_risk_runs_with_human_approval(tools, tmp_path):
    approvals = []
    agent = Agent(tools, approve=lambda step, tool: approvals.append(tool.name) or True)
    agent.run("save note tmp: x")
    report = agent.run("delete note tmp")
    assert report.steps[0].status == "completed" and approvals == ["delete_note"]
    assert not (tmp_path / "ws" / "tmp.md").exists()


def test_medium_risk_can_be_disabled(tools):
    report = Agent(tools, allow_medium=False).run("save note a: b")
    assert report.steps[0].status == "denied"


def test_writes_are_confined_to_workspace(tools, tmp_path):
    Agent(tools).run("save note ok: hello")
    assert [p.name for p in (tmp_path / "ws").iterdir()] == ["ok.md"]


# limits + logging
def test_max_steps_limit(tools):
    task = " then ".join(["calculate 1 + 1"] * 5)
    report = Agent(tools, max_steps=3).run(task)
    assert len(report.steps) == 3 and "max_steps" in report.stopped_reason


def test_trace_is_written(tools, tmp_path):
    trace = tmp_path / "trace.jsonl"
    Agent(tools, trace_path=trace).run("calculate 2 + 2")
    events = [json.loads(line)["event"] for line in trace.read_text().splitlines()]
    assert events == ["plan", "step", "report"]


def test_rejects_empty_task(tools):
    with pytest.raises(ValueError):
        Agent(tools).run("  ")


# integration with the real RAG + dataset tools
def test_default_agent_end_to_end(tmp_path):
    agent = default_agent(ROOT)
    agent.trace_path = tmp_path / "t.jsonl"
    report = agent.run(
        "explain data leakage prevention then inspect data/samples/synthetic_customers.csv"
    )
    assert report.success, report.summary()
    assert report.steps[0].output["sources"]
    assert report.steps[1].output["rows"] == 200
