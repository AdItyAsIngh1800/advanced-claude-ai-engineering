"""MCP server exposing safe AI/ML development tools over stdio.

Run:      python -m mcp_servers.aiml_tools.server
Connect:  claude mcp add aiml-tools -- /path/to/.venv/bin/python -m mcp_servers.aiml_tools.server
          (run from the repository root, or set AIML_MCP_ROOT)

Security model: no shell execution, no arbitrary paths. Reads are limited to
data/, evaluation/, projects/, outputs/, reports/; the only write is a Markdown file in reports/.
"""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable
from typing import Any, TypeVar

from mcp.types import ToolAnnotations

from mcp_servers.aiml_tools import tools
from mcp_servers.aiml_tools.sandbox import Sandbox, ToolError

try:  # MCP Python SDK 2.x
    from mcp.server.mcpserver import MCPServer
    from mcp.server.mcpserver.exceptions import ToolError as SDKToolError
except ImportError:  # MCP Python SDK 1.x
    from mcp.server.fastmcp import FastMCP as MCPServer  # type: ignore[no-redef]
    from mcp.server.fastmcp.exceptions import ToolError as SDKToolError  # type: ignore[no-redef]

F = TypeVar("F", bound=Callable[..., Any])


def client_safe(func: F) -> F:
    """Re-raise validation/access errors as the SDK's ToolError so the client sees the
    reason (the SDK hides messages of unexpected exceptions)."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except ToolError as exc:
            raise SDKToolError(str(exc)) from exc

    return wrapper  # type: ignore[return-value]


logging.basicConfig(level=logging.INFO)  # stderr; stdout is reserved for the protocol
SANDBOX = Sandbox.from_env()
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)

mcp = MCPServer(
    "aiml-tools",
    instructions="AI/ML project inspection tools. Paths are relative to the project root.",
)


@mcp.tool(annotations=READ_ONLY)
@client_safe
def inspect_dataset(path: str, max_rows: int = 200_000) -> dict[str, Any]:
    """Report dimensions, column types and missing values of a CSV file under data/ (or other
    allowed folders). `path` is relative to the project root, e.g. 'data/samples/customers.csv'."""
    return tools.inspect_dataset(SANDBOX, path, max_rows)


@mcp.tool(annotations=READ_ONLY)
@client_safe
def analyse_model_metrics(path: str) -> dict[str, Any]:
    """Extract accuracy, precision, recall, F1 and ROC-AUC from a local JSON evaluation report,
    select the best model by cross-validation F1 and report test metrics for that model only;
    abstains if the report has no CV metrics."""
    return tools.analyse_model_metrics(SANDBOX, path)


@mcp.tool(annotations=READ_ONLY)
@client_safe
def inspect_experiment(experiment: str, run_name: str | None = None) -> dict[str, Any]:
    """Show parameters and metrics of tracked runs for an experiment (optionally one run)."""
    return tools.inspect_experiment(SANDBOX, experiment, run_name)


@mcp.tool(annotations=READ_ONLY)
@client_safe
def validate_project_structure(project: str = ".", profile: str = "python-ml") -> dict[str, Any]:
    """Check required directories/files for a project. Profiles: 'python-ml', 'level2-repo'."""
    return tools.validate_project_structure(SANDBOX, project, profile)


@mcp.tool(
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
)
@client_safe
def generate_project_report(
    output_name: str,
    profile: str = "level2-repo",
    metrics_path: str | None = None,
    experiment: str | None = None,
) -> dict[str, Any]:
    """Write reports/<output_name>.md built only from verified tool outputs (structure check,
    metrics file, experiment runs). Overwrites a report with the same name."""
    return tools.generate_project_report(SANDBOX, output_name, profile, metrics_path, experiment)


if __name__ == "__main__":
    mcp.run()
