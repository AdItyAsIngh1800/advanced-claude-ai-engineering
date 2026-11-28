"""Unit tests for each MCP tool, run independently of the MCP protocol."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from mcp_servers.aiml_tools import tools
from mcp_servers.aiml_tools.sandbox import Sandbox, ToolError


@pytest.fixture()
def sandbox(tmp_path: Path) -> Sandbox:
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "d.csv").write_text(
        "id,age,city,flag\n1,30,Pune,true\n2,,NA,false\n3,41,Delhi,\n"
    )
    (tmp_path / "outputs").mkdir()
    (tmp_path / "outputs" / "m.json").write_text(
        json.dumps(
            {
                "models": {
                    "a": {"test": {"accuracy": 0.9, "f1": 0.8, "precision": 0.85, "recall": 0.75}},
                    "b": {"test": {"accuracy": 0.92, "f1": 0.88}},
                }
            }
        )
    )
    exp = tmp_path / "evaluation" / "experiments"
    exp.mkdir(parents=True)
    (exp / "runs.jsonl").write_text(
        json.dumps(
            {
                "run_id": "r1",
                "experiment": "e1",
                "run_name": "base",
                "params": {"C": 1},
                "metrics": {"f1": 0.8},
            }
        )
        + "\n"
    )
    (tmp_path / "secret.txt").write_text("top secret")
    return Sandbox(root=tmp_path)


# inspect_dataset
def test_inspect_dataset_reports_types_and_missing(sandbox):
    result = tools.inspect_dataset(sandbox, "data/d.csv")
    assert (result["rows"], result["columns"]) == (3, 4)
    cols = {c["column"]: c for c in result["column_summary"]}
    assert cols["id"]["type"] == "int"
    assert cols["age"]["missing"] == 1 and cols["age"]["type"] == "int"
    assert cols["city"]["missing"] == 1
    assert cols["flag"]["type"] == "bool"
    assert result["total_missing"] == 3


def test_inspect_dataset_respects_max_rows(sandbox):
    assert tools.inspect_dataset(sandbox, "data/d.csv", max_rows=2)["rows_scanned_limit_hit"]


@pytest.mark.parametrize(
    "bad", ["../secret.txt", "secret.txt", "/etc/passwd", "data/../secret.txt"]
)
def test_inspect_dataset_blocks_paths_outside_sandbox(sandbox, bad):
    with pytest.raises(ToolError):
        tools.inspect_dataset(sandbox, bad)


def test_inspect_dataset_blocks_symlink_escape(sandbox, tmp_path):
    os.symlink(tmp_path / "secret.txt", tmp_path / "data" / "link.csv")
    with pytest.raises(ToolError, match="outside"):
        tools.inspect_dataset(sandbox, "data/link.csv")


def test_inspect_dataset_rejects_wrong_type_and_missing_file(sandbox):
    with pytest.raises(ToolError, match="Unsupported"):
        tools.inspect_dataset(sandbox, "outputs/m.json")
    with pytest.raises(ToolError, match="not found"):
        tools.inspect_dataset(sandbox, "data/missing.csv")


# analyse_model_metrics
def test_analyse_model_metrics_extracts_and_ranks(sandbox):
    result = tools.analyse_model_metrics(sandbox, "outputs/m.json")
    assert result["metrics"]["models.a.test"]["precision"] == 0.85
    assert result["summary"].startswith("Best by F1: models.b.test")


def test_analyse_model_metrics_handles_sklearn_report_format(sandbox, tmp_path):
    (tmp_path / "outputs" / "cr.json").write_text(
        json.dumps(
            {"weighted avg": {"precision": 0.9, "recall": 0.8, "f1-score": 0.85}, "accuracy": 0.83}
        )
    )
    result = tools.analyse_model_metrics(sandbox, "outputs/cr.json")
    assert result["metrics"]["weighted avg"]["f1"] == 0.85
    assert result["metrics"]["root"]["accuracy"] == 0.83


def test_analyse_model_metrics_rejects_invalid(sandbox, tmp_path):
    (tmp_path / "outputs" / "bad.json").write_text("{not json")
    (tmp_path / "outputs" / "range.json").write_text(json.dumps({"f1": 1.7}))
    (tmp_path / "outputs" / "none.json").write_text(json.dumps({"loss": 0.2}))
    for name, msg in [("bad", "Invalid JSON"), ("range", "outside"), ("none", "No accuracy")]:
        with pytest.raises(ToolError, match=msg):
            tools.analyse_model_metrics(sandbox, f"outputs/{name}.json")


# inspect_experiment
def test_inspect_experiment(sandbox):
    result = tools.inspect_experiment(sandbox, "e1")
    assert result["run_count"] == 1 and result["runs"][0]["params"] == {"C": 1}
    with pytest.raises(ToolError, match="No runs"):
        tools.inspect_experiment(sandbox, "e1", run_name="nope")
    with pytest.raises(ToolError, match="experiment must be"):
        tools.inspect_experiment(sandbox, "e1; rm -rf /")


# validate_project_structure
def test_validate_project_structure_reports_missing(sandbox):
    result = tools.validate_project_structure(sandbox, ".", "python-ml")
    assert not result["valid"]
    assert "tests" in result["missing_required_dirs"]
    assert "README.md" in result["missing_required_files"]
    with pytest.raises(ToolError, match="Unknown profile"):
        tools.validate_project_structure(sandbox, ".", "nope")


# generate_project_report
def test_generate_project_report_writes_only_to_reports(sandbox, tmp_path):
    result = tools.generate_project_report(sandbox, "weekly", "python-ml", "outputs/m.json", "e1")
    text = (tmp_path / result["report_path"]).read_text()
    assert result["report_path"] == "reports/weekly.md"
    assert "Best by F1" in text and "| base |" in text
    with pytest.raises(ToolError):
        tools.generate_project_report(sandbox, "../../evil")


def test_real_repository_passes_level2_profile():
    repo = Sandbox(root=Path(__file__).resolve().parents[2])
    result = tools.validate_project_structure(repo, ".", "level2-repo")
    assert result["valid"], result
