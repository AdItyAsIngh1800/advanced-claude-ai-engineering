"""Tests for experiment tracking and the ML regression gate."""

from __future__ import annotations

import json

import pytest

from evaluation import tracking
from evaluation.experiments.run_classification import run
from evaluation.tracking import start_run


def test_tracking_writes_jsonl_record(tmp_path, monkeypatch):
    monkeypatch.setenv("AIML_USE_MLFLOW", "0")
    log = tmp_path / "runs.jsonl"
    with start_run("exp", "r1", tags={"stage": "test"}, log_path=log) as run_:
        run_.log_params({"C": 1.0})
        run_.log_metrics({"f1": 0.9})
    record = json.loads(log.read_text())
    assert record["experiment"] == "exp" and record["params"] == {"C": 1.0}
    assert record["metrics"] == {"f1": 0.9} and "git_commit" in record["tags"]


def test_failed_run_is_not_recorded(tmp_path, monkeypatch):
    monkeypatch.setenv("AIML_USE_MLFLOW", "0")
    log = tmp_path / "runs.jsonl"
    with pytest.raises(RuntimeError), start_run("exp", "bad", log_path=log):
        raise RuntimeError("training crashed")
    assert not log.exists()


def test_mlflow_failure_keeps_jsonl_and_does_not_raise(tmp_path, monkeypatch, caplog):
    class BrokenMlflow:
        def set_experiment(self, name):
            raise ConnectionError("tracking server unreachable")

    monkeypatch.setattr(tracking, "_mlflow", BrokenMlflow)
    log = tmp_path / "runs.jsonl"
    with start_run("exp", "r1", log_path=log) as run_:
        run_.log_metrics({"f1": 0.9})
    assert json.loads(log.read_text())["metrics"] == {"f1": 0.9}
    assert "MLflow logging failed" in caplog.text


@pytest.fixture(scope="module")
def report(tmp_path_factory):
    return run(track=False, report_path=tmp_path_factory.mktemp("r") / "report.json")


def test_experiment_is_reproducible(report, tmp_path):
    again = run(track=False, report_path=tmp_path / "again.json")
    assert again["models"] == report["models"]


def test_every_model_beats_dummy_baseline(report):
    dummy = report["models"]["dummy-majority"]["test"]["f1"]
    for name, result in report["models"].items():
        if name != "dummy-majority":
            assert result["test"]["f1"] > dummy, name


def test_split_sizes_and_no_test_reuse(report):
    assert report["dataset"]["train_rows"] + report["dataset"]["test_rows"] == 569
    assert report["dataset"]["test_rows"] == 114


def test_ml_regression_gate_passes_on_current_code():
    from evaluation.run_evaluation import stage_ml

    result = stage_ml()
    assert result["status"] == "pass", result["detail"]
