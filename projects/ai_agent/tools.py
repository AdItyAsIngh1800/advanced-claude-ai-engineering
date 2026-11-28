"""Tool registry with risk levels and validated inputs. The agent can only call tools
registered here; there is deliberately no shell, network or arbitrary-file tool."""

from __future__ import annotations

import ast
import operator
import re
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError, field_validator


class Risk(str, Enum):
    LOW = "low"  # read-only, local
    MEDIUM = "medium"  # writes inside the agent workspace
    HIGH = "high"  # destructive / irreversible -> needs human approval


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    output: Any = None
    error: str | None = None


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    risk: Risk
    schema: type[BaseModel]
    func: Callable[[BaseModel], Any]
    check: Callable[[Any], bool] = lambda out: out is not None  # result validation

    def run(self, raw_args: dict[str, Any]) -> ToolResult:
        try:
            args = self.schema(**raw_args)
        except ValidationError as exc:
            return ToolResult(False, error=f"Invalid input: {exc.errors()[0]['msg']}")
        try:
            out = self.func(args)
        except (ValueError, FileNotFoundError, PermissionError, ZeroDivisionError) as exc:
            return ToolResult(False, error=f"{type(exc).__name__}: {exc}")
        if not self.check(out):
            return ToolResult(False, output=out, error="Result failed validation")
        return ToolResult(True, output=out)


# ---------- calculator (safe arithmetic, no eval) ----------
_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def safe_arithmetic(expression: str) -> float:
    def ev(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            left, right = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Exponent too large")
            return _OPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        raise ValueError("Only numbers and + - * / % ** ( ) are allowed")

    return ev(ast.parse(expression, mode="eval").body)


class CalcArgs(BaseModel):
    expression: str = Field(min_length=1, max_length=200)


class SearchArgs(BaseModel):
    query: str = Field(min_length=3, max_length=500)


class DatasetArgs(BaseModel):
    path: str = Field(min_length=1, max_length=300)


class NoteArgs(BaseModel):
    name: str
    content: str = Field(default="", max_length=20_000)

    @field_validator("name")
    @classmethod
    def safe_name(cls, v: str) -> str:
        if not re.fullmatch(r"[\w\-]{1,60}", v):
            raise ValueError("name must be 1-60 letters, digits, '-' or '_'")
        return v


def build_registry(
    workspace: Path,
    search_fn: Callable[[str], dict] | None = None,
    dataset_fn: Callable[[str], dict] | None = None,
) -> dict[str, Tool]:
    """Create the default tools. `workspace` is the only directory the agent may write to."""
    workspace.mkdir(parents=True, exist_ok=True)

    def write_note(a: NoteArgs) -> str:
        path = workspace / f"{a.name}.md"
        path.write_text(a.content, encoding="utf-8")
        return str(path.name)

    def delete_note(a: NoteArgs) -> str:
        path = workspace / f"{a.name}.md"
        if not path.exists():
            raise FileNotFoundError(f"No note named {a.name}")
        path.unlink()
        return f"deleted {path.name}"

    tools = [
        Tool(
            "calculator",
            "Evaluate an arithmetic expression",
            Risk.LOW,
            CalcArgs,
            lambda a: safe_arithmetic(a.expression),
            check=lambda x: isinstance(x, int | float),
        ),
        Tool(
            "write_note",
            "Save a Markdown note in the agent workspace",
            Risk.MEDIUM,
            NoteArgs,
            write_note,
            check=lambda x: bool(x),
        ),
        Tool(
            "delete_note",
            "Delete a note from the agent workspace",
            Risk.HIGH,
            NoteArgs,
            delete_note,
        ),
    ]
    if search_fn:
        tools.append(
            Tool(
                "search_docs",
                "Answer from the indexed documents with citations",
                Risk.LOW,
                SearchArgs,
                lambda a: search_fn(a.query),
                check=lambda x: isinstance(x, dict) and "answer" in x,
            )
        )
    if dataset_fn:
        tools.append(
            Tool(
                "inspect_dataset",
                "Summarise a permitted CSV dataset",
                Risk.LOW,
                DatasetArgs,
                lambda a: dataset_fn(a.path),
                check=lambda x: isinstance(x, dict) and x.get("rows", 0) > 0,
            )
        )
    return {t.name: t for t in tools}
