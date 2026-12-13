"""Experiment tracking: MLflow when available, always mirrored to an append-only JSONL log.

The JSONL log (evaluation/experiments/runs.jsonl) is what the `inspect_experiment` MCP tool
reads, so tracking works even on machines without MLflow. Set AIML_USE_MLFLOW=0 to skip MLflow.

    with start_run("breast-cancer", "logreg-C1", tags={"stage": "baseline"}) as run:
        run.log_params({"C": 1.0})
        run.log_metrics({"f1": 0.98})
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)
DEFAULT_LOG = Path(__file__).resolve().parent / "experiments" / "runs.jsonl"


def _git_commit() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            cwd=Path(__file__).parent,
        )
        return out.stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired):
        return None


def _mlflow():
    if os.environ.get("AIML_USE_MLFLOW", "1") == "0":
        return None
    try:
        import mlflow
    except ImportError:
        return None
    return mlflow


@dataclass
class Run:
    """In-memory record of one run, persisted when the `start_run` block exits successfully.

    Attributes:
        experiment: Experiment the run belongs to.
        run_name: Name of the run.
        tags: Tags stored with the run.
        params: Logged parameters.
        metrics: Logged metric values.
        artifacts: Paths of logged artifacts.
        run_id: Random 12-character hex identifier.
    """

    experiment: str
    run_name: str
    tags: dict[str, str] = field(default_factory=dict)
    params: dict[str, Any] = field(default_factory=dict)
    metrics: dict[str, float] = field(default_factory=dict)
    artifacts: list[str] = field(default_factory=list)
    run_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    def log_params(self, params: dict[str, Any]) -> None:
        """Merge parameters into the run; later values overwrite earlier ones.

        Args:
            params: Parameter names and values.
        """
        self.params.update(params)

    def log_metrics(self, metrics: dict[str, float]) -> None:
        """Record metrics, casting each value to float.

        Args:
            metrics: Metric names and values.
        """
        for key, value in metrics.items():
            self.metrics[key] = float(value)

    def log_artifact(self, path: str | Path) -> None:
        """Record an artifact path.

        The file is not read here. On successful exit it is uploaded only if MLflow
        is in use and the path exists.

        Args:
            path: Location of the artifact.
        """
        self.artifacts.append(str(path))


@contextmanager
def start_run(
    experiment: str,
    run_name: str,
    tags: dict[str, str] | None = None,
    log_path: Path = DEFAULT_LOG,
) -> Iterator[Run]:
    """Context manager that records a run on exit (only if the body succeeded)."""
    run = Run(experiment, run_name, {**(tags or {}), "git_commit": _git_commit() or "unknown"})
    yield run

    record = {
        "run_id": run.run_id,
        "experiment": experiment,
        "run_name": run_name,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "params": run.params,
        "metrics": run.metrics,
        "tags": run.tags,
        "artifacts": run.artifacts,
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")

    mlflow = _mlflow()
    if mlflow is None:
        return
    # MLflow is an optional mirror: the run is already saved to JSONL, so any MLflow error
    # (unreachable server, deleted experiment, active run) is logged, never raised.
    try:
        mlflow.set_experiment(experiment)
        with mlflow.start_run(run_name=run_name, tags=run.tags):
            mlflow.log_params(run.params)
            mlflow.log_metrics(run.metrics)
            for artifact in run.artifacts:
                if Path(artifact).exists():
                    mlflow.log_artifact(artifact)
    except Exception:
        logger.warning(
            "MLflow logging failed for run %s; JSONL record kept", run_name, exc_info=True
        )
        return
    logger.info("Logged run %s to MLflow experiment '%s'", run_name, experiment)
