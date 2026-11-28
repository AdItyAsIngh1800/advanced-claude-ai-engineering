"""Bounded agent executor.

Guarantees:
- Only registered tools run; inputs are schema-validated; results are checked.
- Risk policy: LOW runs, MEDIUM runs only if allowed, HIGH needs a human approval callback
  (default: deny).
- Execution limits: max steps and a wall-clock budget.
- Every decision is logged to a JSONL trace; the report lists completed, failed,
  denied and unplanned work.

    python -m projects.ai_agent.agent "explain data leakage then calculate 0.98 * 114"
"""

from __future__ import annotations

import json
import logging
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from projects.ai_agent.planner import Planner, RuleBasedPlanner, Step
from projects.ai_agent.tools import Risk, Tool, build_registry

logger = logging.getLogger(__name__)
ApprovalFn = Callable[[Step, Tool], bool]


def deny_all(step: Step, tool: Tool) -> bool:
    return False


def ask_in_terminal(step: Step, tool: Tool) -> bool:  # pragma: no cover - interactive
    reply = input(f"Approve HIGH-risk '{tool.name}' with {step.args}? [y/N] ")
    return reply.strip().lower() == "y"


@dataclass
class StepRecord:
    tool: str
    args: dict[str, Any]
    status: str  # completed | failed | denied | skipped
    output: Any = None
    error: str | None = None
    duration_ms: float = 0.0


@dataclass
class Report:
    task: str
    steps: list[StepRecord] = field(default_factory=list)
    unplanned: list[str] = field(default_factory=list)
    stopped_reason: str | None = None

    @property
    def success(self) -> bool:
        return (
            bool(self.steps)
            and all(s.status == "completed" for s in self.steps)
            and not self.unplanned
            and self.stopped_reason is None
        )

    def summary(self) -> str:
        counts: dict[str, int] = {}
        for s in self.steps:
            counts[s.status] = counts.get(s.status, 0) + 1
        parts = [f"{k}={v}" for k, v in sorted(counts.items())]
        if self.unplanned:
            parts.append(f"unplanned={len(self.unplanned)}")
        if self.stopped_reason:
            parts.append(f"stopped: {self.stopped_reason}")
        return ("SUCCESS" if self.success else "INCOMPLETE") + " — " + ", ".join(parts)


class Agent:
    def __init__(
        self,
        tools: dict[str, Tool],
        planner: Planner | None = None,
        approve: ApprovalFn = deny_all,
        allow_medium: bool = True,
        max_steps: int = 8,
        time_budget_s: float = 30.0,
        trace_path: Path | None = None,
    ) -> None:
        self.tools, self.planner, self.approve = tools, planner or RuleBasedPlanner(), approve
        self.allow_medium, self.max_steps, self.time_budget_s = (
            allow_medium,
            max_steps,
            time_budget_s,
        )
        self.trace_path = trace_path

    def _trace(self, event: dict[str, Any]) -> None:
        logger.info("%s", event)
        if self.trace_path:
            self.trace_path.parent.mkdir(parents=True, exist_ok=True)
            with self.trace_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(event, default=str) + "\n")

    def run(self, task: str) -> Report:
        if not task.strip() or len(task) > 2000:
            raise ValueError("Task must be 1-2000 characters.")
        plan = self.planner.plan(task)
        report = Report(task, unplanned=plan.unplanned)
        self._trace(
            {
                "event": "plan",
                "task": task,
                "steps": [asdict(s) for s in plan.steps],
                "unplanned": plan.unplanned,
            }
        )
        start = time.perf_counter()

        for i, step in enumerate(plan.steps):
            if i >= self.max_steps:
                report.stopped_reason = f"max_steps={self.max_steps} reached"
                break
            if time.perf_counter() - start > self.time_budget_s:
                report.stopped_reason = f"time budget {self.time_budget_s}s exceeded"
                break
            record = self._execute(step)
            report.steps.append(record)
            self._trace({"event": "step", **asdict(record)})

        self._trace({"event": "report", "summary": report.summary()})
        return report

    def _execute(self, step: Step) -> StepRecord:
        tool = self.tools.get(step.tool)
        if tool is None:
            return StepRecord(step.tool, step.args, "skipped", error="Tool not available")
        if tool.risk is Risk.MEDIUM and not self.allow_medium:
            return StepRecord(step.tool, step.args, "denied", error="Medium-risk tools disabled")
        if tool.risk is Risk.HIGH and not self.approve(step, tool):
            return StepRecord(step.tool, step.args, "denied", error="Human approval not granted")
        t0 = time.perf_counter()
        result = tool.run(step.args)
        return StepRecord(
            step.tool,
            step.args,
            "completed" if result.ok else "failed",
            result.output,
            result.error,
            round((time.perf_counter() - t0) * 1000, 2),
        )


def default_agent(root: Path, approve: ApprovalFn = deny_all) -> Agent:
    """Agent wired to the RAG pipeline and the sandboxed dataset tool."""
    from mcp_servers.aiml_tools.sandbox import Sandbox
    from mcp_servers.aiml_tools.tools import inspect_dataset
    from projects.rag_application.pipeline import RAGPipeline

    rag = RAGPipeline.from_directory()

    def search(query: str) -> dict:
        ans = rag.answer(query)
        return {
            "answer": ans.text,
            "abstained": ans.abstained,
            "sources": [f"{c.source} § {c.section}" for c in ans.citations],
        }

    sandbox = Sandbox(root=root)
    tools = build_registry(
        root / "outputs" / "agent_workspace", search, lambda p: inspect_dataset(sandbox, p)
    )
    return Agent(tools, approve=approve, trace_path=root / "outputs" / "agent_trace.jsonl")


def main() -> None:  # pragma: no cover - CLI
    logging.basicConfig(level=logging.WARNING)
    root = Path(__file__).resolve().parents[2]
    report = default_agent(root, approve=ask_in_terminal).run(" ".join(sys.argv[1:]))
    for s in report.steps:
        print(f"[{s.status:9}] {s.tool}: {s.output if s.status == 'completed' else s.error}")
    for u in report.unplanned:
        print(f"[unplanned] {u}")
    print(report.summary())


if __name__ == "__main__":
    main()
