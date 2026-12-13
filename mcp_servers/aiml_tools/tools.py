"""Pure-Python implementations of the MCP tools. No MCP dependency, so each tool can be
unit-tested on its own before it is exposed to Claude."""

from __future__ import annotations

import csv
import json
import math
import re
from datetime import datetime, timezone
from typing import Any

from mcp_servers.aiml_tools.sandbox import Sandbox, ToolError

MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none", "?"}
METRIC_KEYS = ("accuracy", "precision", "recall", "f1", "f1-score", "roc_auc")
STRUCTURE_PROFILES: dict[str, dict[str, list[str]]] = {
    "python-ml": {
        "dirs": ["tests"],
        "files": ["README.md", "pyproject.toml", ".gitignore"],
        "recommended": ["CLAUDE.md", "requirements.txt", "data", "outputs"],
    },
    "level2-repo": {
        "dirs": [
            "agents",
            "skills",
            "hooks",
            "mcp_servers",
            "evaluation",
            "projects",
            "tests",
            "documentation",
            "claude_configuration",
        ],
        "files": ["README.md", "pyproject.toml", ".gitignore", "CLAUDE.md"],
        "recommended": [".github/workflows/ci.yml", "documentation/architecture"],
    },
}


def _infer_type(values: list[str]) -> str:
    present = [v for v in values if v.strip().lower() not in MISSING_TOKENS]
    if not present:
        return "empty"
    for name, cast in (("int", int), ("float", float)):
        try:
            for v in present:
                cast(v)
            return name
        except ValueError:
            continue
    if all(v.strip().lower() in {"true", "false", "yes", "no"} for v in present):
        return "bool"
    return "string"


def inspect_dataset(sandbox: Sandbox, path: str, max_rows: int = 200_000) -> dict[str, Any]:
    """Columns, inferred types, missing values and dimensions of a permitted CSV file."""
    if not 1 <= max_rows <= 1_000_000:
        raise ToolError("max_rows must be between 1 and 1,000,000.")
    file = sandbox.readable_file(path, {".csv"})
    with file.open(newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        try:
            header = next(reader)
        except StopIteration as exc:
            raise ToolError("CSV file is empty.") from exc
        if len(set(header)) != len(header):
            raise ToolError("CSV header has duplicate column names.")
        columns: dict[str, list[str]] = {h: [] for h in header}
        rows, ragged, truncated = 0, 0, False
        for row in reader:
            if rows >= max_rows:
                truncated = True
                break
            if len(row) != len(header):
                ragged += 1
                continue
            for h, v in zip(header, row, strict=True):
                columns[h].append(v)
            rows += 1

    summary = []
    for name, values in columns.items():
        missing = sum(v.strip().lower() in MISSING_TOKENS for v in values)
        summary.append(
            {
                "column": name,
                "type": _infer_type(values),
                "missing": missing,
                "missing_pct": round(100 * missing / rows, 2) if rows else 0.0,
                "unique": len(set(values)),
            }
        )
    return {
        "path": sandbox.relative(file),
        "rows": rows,
        "columns": len(header),
        "rows_scanned_limit_hit": truncated,
        "malformed_rows_skipped": ragged,
        "total_missing": sum(c["missing"] for c in summary),
        "column_summary": summary,
    }


def _collect_metrics(node: Any, prefix: str, out: dict[str, dict[str, float]]) -> None:
    if isinstance(node, dict):
        found = {}
        for key, value in node.items():
            norm = key.lower().replace("f1-score", "f1")
            if norm in {k.replace("f1-score", "f1") for k in METRIC_KEYS} and isinstance(
                value, int | float
            ):
                if not math.isfinite(value):
                    raise ToolError(f"Non-finite metric value at '{prefix or 'root'}.{key}'.")
                found[norm] = float(value)
        if found:
            out[prefix or "root"] = found
        for key, value in node.items():
            if isinstance(value, dict | list):
                _collect_metrics(value, f"{prefix}.{key}" if prefix else key, out)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            _collect_metrics(item, f"{prefix}[{i}]", out)


def _is_number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _fmt_std(std: float | None) -> str:
    return "n/a" if std is None else f"{std:.4f}"


def _collect_cv(node: Any, prefix: str, out: dict[str, tuple[Any, float, float | None]]) -> None:
    """Find dicts with cv_f1_mean (path -> (node, mean, std or None)), validating the values.

    Candidates must not nest: a candidate containing another one is ambiguous, so it is rejected.
    """
    if isinstance(node, dict):
        if "cv_f1_mean" in node:
            name = prefix or "root"
            mean, std = node["cv_f1_mean"], node.get("cv_f1_std")
            if not _is_number(mean):
                raise ToolError(f"cv_f1_mean at '{name}' must be a number.")
            if std is not None and not _is_number(std):
                raise ToolError(f"cv_f1_std at '{name}' must be a number.")
            try:
                mean_ok = math.isfinite(mean) and 0.0 <= mean <= 1.0
                std_ok = std is None or (math.isfinite(std) and std >= 0.0)
            except OverflowError as exc:
                raise ToolError(f"CV value at '{name}' is too large.") from exc
            if not mean_ok:
                raise ToolError(f"cv_f1_mean at '{name}' is non-finite or outside [0, 1].")
            if not std_ok:
                raise ToolError(f"cv_f1_std at '{name}' must be finite and >= 0.")
            inner: dict[str, tuple[Any, float, float | None]] = {}
            for key, value in node.items():
                if isinstance(value, dict | list):
                    _collect_cv(value, f"{name}.{key}", inner)
            if inner:
                raise ToolError(f"Nested cv_f1_mean found under '{name}': {sorted(inner)}.")
            out[name] = (node, float(mean), None if std is None else float(std))
            return
        for key, value in node.items():
            if isinstance(value, dict | list):
                _collect_cv(value, f"{prefix}.{key}" if prefix else key, out)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            _collect_cv(item, f"{prefix}[{i}]", out)


def analyse_model_metrics(sandbox: Sandbox, path: str) -> dict[str, Any]:
    """Select the best model by CV F1 and report test metrics for that model only.

    Abstains (selected_model None) when the report has no cv_f1_mean; it never ranks by test F1.
    """
    file = sandbox.readable_file(path, {".json"})
    try:
        report = json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ToolError(f"Invalid JSON: {exc.msg} (line {exc.lineno}).") from exc
    candidates: dict[str, tuple[Any, float, float | None]] = {}
    _collect_cv(report, "", candidates)
    selected = None
    if candidates:
        # max() keeps the first of equal keys, so ties fall back to report order.
        selected = max(
            candidates,
            # missing std sorts as worst (inf), not as perfect stability
            key=lambda n: (
                candidates[n][1],
                -(math.inf if candidates[n][2] is None else candidates[n][2]),
            ),
        )
    metrics: dict[str, dict[str, float]] = {}
    if selected is None:
        _collect_metrics(report, "", metrics)
    else:
        _collect_metrics(candidates[selected][0], selected, metrics)
        if not metrics:
            raise ToolError(f"Selected model '{selected}' has no test metrics to report.")
    if not metrics:
        raise ToolError("No accuracy/precision/recall/F1/ROC-AUC values found in the report.")
    for name, values in metrics.items():
        for key, value in values.items():
            if not 0.0 <= value <= 1.0:
                raise ToolError(f"Metric {name}.{key}={value} is outside [0, 1].")
    if selected is None:
        return {
            "path": sandbox.relative(file),
            "selection_metric": None,
            "selected_model": None,
            "cv": {},
            "metrics": metrics,
            "summary": (
                "No cross-validation metrics (cv_f1_mean) found; model selection abstained. "
                "Test metrics are listed for inspection only and must not be used to choose "
                "a model."
            ),
        }
    cv = {n: {"cv_f1_mean": mean, "cv_f1_std": std} for n, (_, mean, std) in candidates.items()}
    return {
        "path": sandbox.relative(file),
        "selection_metric": "cv_f1_mean",
        "selected_model": selected,
        "cv": cv,
        "metrics": metrics,
        "summary": (
            f"Selected by CV F1: {selected} (CV F1={cv[selected]['cv_f1_mean']:.4f} "
            f"\u00b1 {_fmt_std(cv[selected]['cv_f1_std'])}); "
            "test metrics reported for the selected model only."
        ),
    }


def _load_runs(sandbox: Sandbox, runs_file: str) -> list[dict[str, Any]]:
    file = sandbox.readable_file(runs_file, {".jsonl"})
    runs = []
    for i, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            runs.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ToolError(f"Malformed JSON on line {i} of {runs_file}.") from exc
    return runs


def inspect_experiment(
    sandbox: Sandbox,
    experiment: str,
    run_name: str | None = None,
    runs_file: str = "evaluation/experiments/runs.jsonl",
) -> dict[str, Any]:
    """Parameters and metrics for runs of an approved experiment (from the tracking log)."""
    if not re.fullmatch(r"[\w\-. ]{1,100}", experiment):
        raise ToolError("experiment must be 1-100 letters, digits, spaces, '-', '_' or '.'.")
    runs = [r for r in _load_runs(sandbox, runs_file) if r.get("experiment") == experiment]
    if run_name:
        runs = [r for r in runs if r.get("run_name") == run_name]
    if not runs:
        raise ToolError(
            f"No runs found for experiment '{experiment}'"
            + (f" and run '{run_name}'." if run_name else ".")
        )
    return {
        "experiment": experiment,
        "run_count": len(runs),
        "runs": [
            {k: r.get(k) for k in ("run_id", "run_name", "timestamp", "params", "metrics", "tags")}
            for r in runs
        ],
    }


def validate_project_structure(
    sandbox: Sandbox, project: str = ".", profile: str = "python-ml"
) -> dict[str, Any]:
    """Check that the directories and files a project profile expects are present."""
    if profile not in STRUCTURE_PROFILES:
        raise ToolError(f"Unknown profile '{profile}'. Choose from {sorted(STRUCTURE_PROFILES)}.")
    base = sandbox.readable_dir(project)
    spec = STRUCTURE_PROFILES[profile]
    missing_dirs = [d for d in spec["dirs"] if not (base / d).is_dir()]
    missing_files = [f for f in spec["files"] if not (base / f).is_file()]
    missing_recommended = [p for p in spec["recommended"] if not (base / p).exists()]
    return {
        "project": sandbox.relative(base) or ".",
        "profile": profile,
        "valid": not (missing_dirs or missing_files),
        "missing_required_dirs": missing_dirs,
        "missing_required_files": missing_files,
        "missing_recommended": missing_recommended,
    }


def generate_project_report(
    sandbox: Sandbox,
    output_name: str,
    profile: str = "level2-repo",
    metrics_path: str | None = None,
    experiment: str | None = None,
) -> dict[str, Any]:
    """Write a Markdown report to reports/ built only from verified tool outputs."""
    if not re.fullmatch(r"[\w\-]{1,60}", output_name):
        raise ToolError("output_name must be 1-60 letters, digits, '-' or '_' (no extension).")
    out = sandbox.writable_file(f"reports/{output_name}.md", {".md"})
    structure = validate_project_structure(sandbox, ".", profile)
    missing_required = structure["missing_required_dirs"] + structure["missing_required_files"]
    sections = [
        f"# Project report: {output_name}",
        f"_Generated {datetime.now(timezone.utc).isoformat(timespec='seconds')} "
        "from tool outputs only (no AI-written claims)._",
        "## Structure",
        f"- Profile: `{profile}` — {'VALID' if structure['valid'] else 'INCOMPLETE'}",
        f"- Missing required: {missing_required or 'none'}",
        f"- Missing recommended: {structure['missing_recommended'] or 'none'}",
    ]
    if metrics_path:
        m = analyse_model_metrics(sandbox, metrics_path)
        sections += [
            "## Model metrics",
            f"Source: `{m['path']}`",
            "",
        ]
        if m["cv"]:
            sections += ["| Model | CV F1 (mean \u00b1 std) |", "|---|---|"]
            sections += [
                f"| {k} | {c['cv_f1_mean']:.4f} \u00b1 {_fmt_std(c['cv_f1_std'])} |"
                for k, c in m["cv"].items()
            ]
            sections += ["", "Test metrics (selected model only):", ""]
        sections += [
            "| Model | Metrics |",
            "|---|---|",
        ]
        sections += [
            f"| {k} | {', '.join(f'{n}={v:.4f}' for n, v in vals.items())} |"
            for k, vals in m["metrics"].items()
        ]
        sections += ["", m["summary"]]
    if experiment:
        e = inspect_experiment(sandbox, experiment)
        sections += [
            "## Experiment",
            f"`{experiment}` — {e['run_count']} run(s)",
            "",
            "| Run | Params | Metrics |",
            "|---|---|---|",
        ]
        sections += [
            f"| {r['run_name']} | {json.dumps(r['params'])} | {json.dumps(r['metrics'])} |"
            for r in e["runs"]
        ]
    out.write_text("\n".join(sections) + "\n", encoding="utf-8")
    return {"report_path": sandbox.relative(out), "sections": len(sections)}


__all__ = [
    "analyse_model_metrics",
    "generate_project_report",
    "inspect_dataset",
    "inspect_experiment",
    "validate_project_structure",
]
