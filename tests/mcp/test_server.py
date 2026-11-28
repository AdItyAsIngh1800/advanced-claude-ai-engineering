"""Protocol-level tests: the tools are registered on the MCP server and callable through it."""

from __future__ import annotations

import asyncio
import json

import pytest

pytest.importorskip("mcp")

from mcp_servers.aiml_tools import server  # noqa: E402

EXPECTED = {
    "inspect_dataset",
    "analyse_model_metrics",
    "inspect_experiment",
    "validate_project_structure",
    "generate_project_report",
}


def _text(result) -> str:
    content = result.content if hasattr(result, "content") else result
    return "".join(getattr(c, "text", "") for c in content)


def test_server_registers_exactly_the_five_tools():
    names = {t.name for t in asyncio.run(server.mcp.list_tools())}
    assert names == EXPECTED


def test_read_only_annotations():
    tools = {t.name: t for t in asyncio.run(server.mcp.list_tools())}

    def read_only(tool):  # SDK 2.x uses snake_case, 1.x camelCase
        ann = tool.annotations
        return getattr(ann, "read_only_hint", getattr(ann, "readOnlyHint", None))

    assert read_only(tools["inspect_dataset"]) is True
    assert read_only(tools["generate_project_report"]) is False


def test_call_inspect_dataset_through_server():
    result = asyncio.run(
        server.mcp.call_tool("inspect_dataset", {"path": "data/samples/synthetic_customers.csv"})
    )
    payload = json.loads(_text(result))
    assert payload["rows"] == 200 and payload["columns"] == 6


def test_call_with_forbidden_path_returns_error_not_crash():
    try:
        result = asyncio.run(server.mcp.call_tool("inspect_dataset", {"path": "../../etc/passwd"}))
    except Exception as exc:  # the SDK may raise instead of returning an error result
        assert "Access denied" in str(exc), str(exc)
        return
    assert getattr(result, "isError", False) or getattr(result, "is_error", False)
    assert "Access denied" in _text(result) or "outside" in _text(result)
