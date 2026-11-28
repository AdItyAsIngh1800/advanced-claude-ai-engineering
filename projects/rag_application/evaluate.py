"""Evaluate the RAG pipeline against the regression test set.

Metrics (all computed, none estimated):
- retrieval_recall_at_k: expected source appears in the top-k retrieved chunks
- mrr: mean reciprocal rank of the first chunk from the expected source
- answer_keyword_accuracy: answer contains every `must_contain` keyword
- abstention_accuracy: abstains exactly when `should_abstain` is true
- faithfulness: share of answer sentences supported by a cited chunk
- latency p50/p95 in milliseconds

    python -m projects.rag_application.evaluate
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from statistics import median
from typing import Any

import yaml

from projects.rag_application.generation import INSUFFICIENT, Answer
from projects.rag_application.pipeline import RAGPipeline
from projects.rag_application.retrieval import tokenize

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "evaluation" / "test_cases" / "rag_cases.yaml"


def load_cases(path: Path = CASES) -> list[dict[str, Any]]:
    cases = yaml.safe_load(path.read_text())
    ids = [c["id"] for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate case ids in RAG test set")
    return cases


def faithfulness(answer: Answer) -> float | None:
    """Fraction of answer sentences whose content tokens are >= 80% covered by the cited
    chunks. None when the system abstained (nothing to check)."""
    if answer.abstained:
        return None
    cited_ids = {c.chunk_id for c in answer.citations}
    support = set()
    for r in answer.retrieved:
        if r.chunk.chunk_id in cited_ids:
            support |= set(tokenize(r.chunk.text))
    sentences = [re.sub(r"\[\d+\]", "", s).strip() for s in re.split(r"(?<=\])\s+", answer.text)]
    sentences = [s for s in sentences if s]
    supported = 0
    for s in sentences:
        toks = set(tokenize(s))
        if toks and len(toks & support) / len(toks) >= 0.8:
            supported += 1
    return supported / len(sentences) if sentences else 0.0


def evaluate(pipeline: RAGPipeline, cases: list[dict[str, Any]]) -> dict[str, Any]:
    rows, latencies = [], []
    for case in cases:
        ans = pipeline.answer(case["question"])
        latencies.append(ans.latency_ms)
        sources = [r.chunk.source for r in ans.retrieved]
        expected = case.get("expected_source")
        rank = sources.index(expected) + 1 if expected in sources else None
        keywords = [k.lower() for k in case.get("must_contain", [])]
        rows.append(
            {
                "id": case["id"],
                "abstained": ans.abstained,
                "should_abstain": bool(case.get("should_abstain")),
                "retrieval_hit": None if expected is None else rank is not None,
                "reciprocal_rank": None if expected is None else (1 / rank if rank else 0.0),
                "keywords_ok": None
                if not keywords
                else all(k in ans.text.lower() for k in keywords),
                "faithfulness": faithfulness(ans),
                "answer": ans.text if ans.text != INSUFFICIENT else "<abstained>",
            }
        )

    def mean(key: str) -> float:
        vals = [float(r[key]) for r in rows if r[key] is not None]
        return round(sum(vals) / len(vals), 4) if vals else 0.0

    lat = sorted(latencies)
    summary = {
        "cases": len(rows),
        "retrieval_recall_at_k": mean("retrieval_hit"),
        "mrr": mean("reciprocal_rank"),
        "answer_keyword_accuracy": mean("keywords_ok"),
        "abstention_accuracy": round(
            sum(r["abstained"] == r["should_abstain"] for r in rows) / len(rows), 4
        ),
        "faithfulness": mean("faithfulness"),
        "latency_ms_p50": round(median(lat), 2),
        "latency_ms_p95": round(lat[min(len(lat) - 1, int(0.95 * len(lat)))], 2),
        "top_k": pipeline.top_k,
        "generator": pipeline.generator.name,
    }
    return {"summary": summary, "cases": rows}


def main() -> None:
    result = evaluate(RAGPipeline.from_directory(), load_cases())
    out = ROOT / "evaluation" / "benchmarks" / "rag_latest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2))
    print(json.dumps(result["summary"], indent=2))
    failed = [
        r["id"]
        for r in result["cases"]
        if r["retrieval_hit"] is False
        or r["keywords_ok"] is False
        or r["abstained"] != r["should_abstain"]
    ]
    print("Failing cases:", failed or "none")


if __name__ == "__main__":
    main()
