"""Tracked classification experiment on the public Breast Cancer Wisconsin dataset.

Compares a dummy baseline and three models with stratified CV on the training split,
evaluates each once on the held-out test split, logs every run, and writes a JSON report.

Usage: python -m evaluation.experiments.run_classification
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from evaluation.tracking import start_run

logger = logging.getLogger(__name__)
EXPERIMENT = "breast-cancer-classification"
SEED = 42
REPORT = Path(__file__).resolve().parents[2] / "outputs" / "metrics" / "classification_report.json"


def candidate_models(seed: int) -> dict[str, tuple[Pipeline, dict[str, Any]]]:
    """Name -> (pipeline, params to log). Scaling inside the pipeline prevents leakage."""
    return {
        "dummy-majority": (
            Pipeline([("model", DummyClassifier(strategy="most_frequent"))]),
            {"model": "DummyClassifier", "strategy": "most_frequent"},
        ),
        "logreg-C1": (
            Pipeline(
                [
                    ("scaler", StandardScaler()),
                    ("model", LogisticRegression(C=1.0, max_iter=2000, random_state=seed)),
                ]
            ),
            {"model": "LogisticRegression", "C": 1.0},
        ),
        "logreg-C0.1": (
            Pipeline(
                [
                    ("scaler", StandardScaler()),
                    ("model", LogisticRegression(C=0.1, max_iter=2000, random_state=seed)),
                ]
            ),
            {"model": "LogisticRegression", "C": 0.1},
        ),
        "random-forest-200": (
            Pipeline([("model", RandomForestClassifier(n_estimators=200, random_state=seed))]),
            {"model": "RandomForestClassifier", "n_estimators": 200},
        ),
    }


def compute_test_metrics(model: Pipeline, x_test: np.ndarray, y_test: np.ndarray) -> dict[str, Any]:
    pred = model.predict(x_test)
    prob = model.predict_proba(x_test)[:, 1]
    return {
        "accuracy": round(float(accuracy_score(y_test, pred)), 4),
        "precision": round(float(precision_score(y_test, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, prob)), 4),
        "confusion_matrix": confusion_matrix(y_test, pred).tolist(),
    }


def run(seed: int = SEED, track: bool = True, report_path: Path = REPORT) -> dict[str, Any]:
    x, y = load_breast_cancer(return_X_y=True)
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, stratify=y, random_state=seed
    )
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    report: dict[str, Any] = {
        "experiment": EXPERIMENT,
        "seed": seed,
        "dataset": {
            "name": "breast_cancer_wisconsin",
            "train_rows": len(x_train),
            "test_rows": len(x_test),
        },
        "models": {},
    }

    for name, (model, params) in candidate_models(seed).items():
        cv_f1 = cross_val_score(model, x_train, y_train, cv=cv, scoring="f1")
        model.fit(x_train, y_train)
        result = {
            "cv_f1_mean": round(float(cv_f1.mean()), 4),
            "cv_f1_std": round(float(cv_f1.std()), 4),
            "test": compute_test_metrics(model, x_test, y_test),
        }
        report["models"][name] = result
        if track:
            with start_run(EXPERIMENT, name, tags={"seed": str(seed)}) as tracked:
                tracked.log_params({**params, "seed": seed, "cv_folds": 5, "test_size": 0.2})
                scalar = {k: v for k, v in result["test"].items() if k != "confusion_matrix"}
                tracked.log_metrics({"cv_f1_mean": result["cv_f1_mean"], **scalar})
        logger.info(
            "%-18s CV F1 %.4f ± %.4f | test F1 %.4f",
            name,
            result["cv_f1_mean"],
            result["cv_f1_std"],
            result["test"]["f1"],
        )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    run()
