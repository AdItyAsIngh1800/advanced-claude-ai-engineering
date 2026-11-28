"""Integration test: launch the server as a subprocess and talk to it over stdio with the
official MCP client — the same path Claude Code uses."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("mcp")
from mcp.client.session import ClientSession  # noqa: E402
from mcp.client.stdio import StdioServerParameters, stdio_client  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


async def _session_calls() -> dict:
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "mcp_servers.aiml_tools.server"], cwd=str(ROOT)
    )
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        listed = await session.list_tools()
        ok = await session.call_tool(
            "inspect_dataset", {"path": "data/samples/synthetic_customers.csv"}
        )
        bad = await session.call_tool("inspect_dataset", {"path": "../../etc/passwd"})
        return {"names": {t.name for t in listed.tools}, "ok": ok, "bad": bad}


@pytest.mark.integration
def test_stdio_round_trip():
    out = asyncio.run(asyncio.wait_for(_session_calls(), timeout=60))
    assert len(out["names"]) == 5
    assert json.loads(out["ok"].content[0].text)["rows"] == 200
    bad = out["bad"]
    assert getattr(bad, "is_error", getattr(bad, "isError", False)) is True
    assert "Access denied" in bad.content[0].text
