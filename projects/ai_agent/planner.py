"""Task decomposition. The rule-based planner is deterministic and testable; an LLM planner
can implement the same `Planner` protocol, but its plan still goes through the agent's
validation, permission and limit checks — the planner never executes anything."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class Step:
    tool: str
    args: dict[str, Any]
    rationale: str


@dataclass
class Plan:
    task: str
    steps: list[Step] = field(default_factory=list)
    unplanned: list[str] = field(default_factory=list)  # subtasks no tool could handle


class Planner(Protocol):
    def plan(self, task: str) -> Plan: ...


_SPLIT = re.compile(r"\s*(?:;|\bthen\b|\band then\b|\n)\s*", flags=re.IGNORECASE)


class RuleBasedPlanner:
    """Splits a task on ';' / 'then' and maps each part to one tool by pattern."""

    def plan(self, task: str) -> Plan:
        plan = Plan(task)
        for part in (p.strip(" .") for p in _SPLIT.split(task) if p.strip(" .")):
            step = self._map(part)
            if step:
                plan.steps.append(step)
            else:
                plan.unplanned.append(part)
        return plan

    @staticmethod
    def _map(part: str) -> Step | None:
        low = part.lower()
        if m := re.search(r"(?:calculate|compute|what is)\s+([\d\s.+\-*/%()]+)$", low):
            return Step("calculator", {"expression": m.group(1).strip()}, "arithmetic request")
        if m := re.search(
            r"(?:inspect|profile|summari[sz]e)\s+(?:the\s+)?(?:dataset\s+)?(\S+\.csv)", part, re.I
        ):
            return Step("inspect_dataset", {"path": m.group(1)}, "dataset inspection")
        if m := re.search(
            r"(?:save|write)\s+(?:a\s+)?note\s+([\w\-]+)\s*:\s*(.+)", part, re.I | re.S
        ):
            return Step("write_note", {"name": m.group(1), "content": m.group(2)}, "persist a note")
        if m := re.search(r"delete\s+(?:the\s+)?note\s+([\w\-]+)", part, re.I):
            return Step("delete_note", {"name": m.group(1)}, "remove a note")
        if m := re.search(
            r"(?:explain|search|find|look up|what is|what are|how)\s+(.+)", part, re.I
        ):
            return Step("search_docs", {"query": part}, f"knowledge lookup: {m.group(1)[:40]}")
        return None
