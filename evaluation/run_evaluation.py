"""Evaluation framework: one command to decide whether a change is acceptable.

Stages
  1. static      ruff format --check, ruff check
  2. deps        pip check (+ pip-audit if installed)
  3. tests       pytest (unit + integration) with a JUnit report
  4. ml          classification regression vs evaluation/regression/baselines.json
  5. rag         RAG regression vs baselines

    python evaluation/run_evaluation.py              # everything
    python evaluation/run_evaluation.py --skip-tests # when CI already ran pytest

Writes evaluation/benchmarks/latest_report.{json,md}. Exit code 1 if any stage fails.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
BENCH = ROOT / "evaluation" / "benchmarks"
BASELINES = json.loads((ROOT / "evaluation" / "regression" / "baselines.json").read_text())

Stage = dict[str, Any]


def _cmd(cmd: list[str], timeout: int = 600) -> tuple[bool, str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    return proc.returncode == 0, (proc.stdout + proc.stderr).strip()[-2000:]


def stage_static() -> Stage:
    if not shutil.which("ruff"):
        return {"status": "skipped", "detail": "ruff not installed"}
    fmt_ok, fmt_out = _cmd(["ruff", "format", "--check", "."])
    lint_ok, lint_out = _cmd(["ruff", "check", "."])
    return {
        "status": "pass" if fmt_ok and lint_ok else "fail",
        "detail": {
            "format": "pass" if fmt_ok else fmt_out,
            "lint": "pass" if lint_ok else lint_out,
        },
    }


def stage_deps() -> Stage:
    ok, out = _cmd([sys.executable, "-m", "pip", "check"])
    detail: dict[str, str] = {"pip_check": out.splitlines()[-1] if out else "ok"}
    audit_ok = True
    if shutil.which("pip-audit"):
        audit_ok, audit_out = _cmd(["pip-audit", "--progress-spinner", "off"])
        detail["pip_audit"] = "no known vulnerabilities" if audit_ok else audit_out
    else:
        detail["pip_audit"] = "skipped (pip install pip-audit to enable)"
    return {"status": "pass" if ok and audit_ok else "fail", "detail": detail}


def stage_tests() -> Stage:
    BENCH.mkdir(parents=True, exist_ok=True)
    ok, out = _cmd([sys.executable, "-m", "pytest", f"--junitxml={BENCH / 'junit.xml'}"], 1200)
    summary = [line for line in out.splitlines() if " passed" in line or " failed" in line]
    return {"status": "pass" if ok else "fail", "detail": summary[-1] if summary else out[-500:]}


def stage_ml() -> Stage:
    from evaluation.experiments.run_classification import run

    base = BASELINES["classification"]
    report = run(track=False, report_path=BENCH / "classification_latest.json")
    sel = report["models"][base["selected_model"]]
    current = {
        "cv_f1_mean": sel["cv_f1_mean"],
        "test_f1": sel["test"]["f1"],
        "test_roc_auc": sel["test"]["roc_auc"],
    }
    tol = base["tolerance"]
    regressions = {k: (current[k], v) for k, v in base["metrics"].items() if current[k] < v - tol}
    beats = sel["test"]["f1"] > report["models"][base["must_beat_baseline"]]["test"]["f1"]
    status = "pass" if not regressions and beats else "fail"
    return {
        "status": status,
        "detail": {
            "current": current,
            "baseline": base["metrics"],
            "regressions": regressions,
            "beats_dummy_baseline": beats,
        },
    }


def stage_rag() -> Stage:
    from projects.rag_application.evaluate import evaluate, load_cases
    from projects.rag_application.pipeline import RAGPipeline

    base = BASELINES["rag"]
    result = evaluate(RAGPipeline.from_directory(), load_cases())
    (BENCH / "rag_latest.json").write_text(json.dumps(result, indent=2))
    summary, tol = result["summary"], base["tolerance"]
    regressions = {k: (summary[k], v) for k, v in base["metrics"].items() if summary[k] < v - tol}
    improvements = {k: (summary[k], v) for k, v in base["metrics"].items() if summary[k] > v}
    return {
        "status": "fail" if regressions else "pass",
        "detail": {
            "current": summary,
            "regressions": regressions,
            "improvements_to_review": improvements,
            "known_failures": list(base.get("known_failures", {})),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args(argv)

    stages: dict[str, Callable[[], Stage]] = {
        "static": stage_static,
        "deps": stage_deps,
        "tests": stage_tests,
        "ml": stage_ml,
        "rag": stage_rag,
    }
    if args.skip_tests:
        stages.pop("tests")
    results: dict[str, Stage] = {}
    for name, fn in stages.items():
        try:
            results[name] = fn()
        except Exception as exc:  # a crashing stage is a failed stage, never a silent pass
            results[name] = {"status": "fail", "detail": f"{type(exc).__name__}: {exc}"}
        print(f"{name:7} {results[name]['status'].upper()}")

    overall = "fail" if any(r["status"] == "fail" for r in results.values()) else "pass"
    report = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "overall": overall,
        "stages": results,
    }
    BENCH.mkdir(parents=True, exist_ok=True)
    (BENCH / "latest_report.json").write_text(json.dumps(report, indent=2, default=str))
    lines = [
        f"# Evaluation report — {overall.upper()}",
        f"_{report['generated']}_",
        "",
        "| Stage | Status |",
        "|---|---|",
    ]
    lines += [f"| {k} | {v['status']} |" for k, v in results.items()]
    (BENCH / "latest_report.md").write_text("\n".join(lines) + "\n")
    print(f"OVERALL {overall.upper()}  ->  {BENCH.relative_to(ROOT)}/latest_report.json")
    return 0 if overall == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
