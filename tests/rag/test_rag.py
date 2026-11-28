"""Tests for the local RAG application."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from projects.rag_application.evaluate import evaluate, faithfulness, load_cases
from projects.rag_application.generation import INSUFFICIENT
from projects.rag_application.ingest import Document, chunk_documents, load_documents
from projects.rag_application.pipeline import RAGPipeline
from projects.rag_application.retrieval import BM25, reciprocal_rank_fusion, stem, tokenize

ROOT = Path(__file__).resolve().parents[2]
BASELINES = json.loads((ROOT / "evaluation" / "regression" / "baselines.json").read_text())


@pytest.fixture(scope="module")
def pipeline() -> RAGPipeline:
    return RAGPipeline.from_directory()


# ---------- ingestion & chunking ----------
def test_load_documents_reads_corpus():
    docs = load_documents(ROOT / "projects" / "rag_application" / "corpus")
    assert len(docs) == 5
    assert {d.title for d in docs} >= {"BM25 Ranking", "Data Leakage in Machine Learning"}


def test_load_documents_missing_dir():
    with pytest.raises(FileNotFoundError):
        load_documents("does/not/exist")


def test_chunking_keeps_sections_and_overlaps():
    words = " ".join(f"w{i}" for i in range(250))
    doc = Document(
        "d1", "x.md", "X", f"# X\n\n## Long\n{words}\n\n## Short\nfour little words here"
    )
    chunks = chunk_documents([doc], max_words=100, overlap=20)
    long_chunks = [c for c in chunks if c.section == "Long"]
    assert len(long_chunks) == 3
    assert long_chunks[1].text.split()[0] == "w80"  # 20-word overlap with chunk 0
    assert any(c.section == "Short" for c in chunks)
    with pytest.raises(ValueError):
        chunk_documents([doc], max_words=10, overlap=10)


# ---------- retrieval building blocks ----------
def test_stemming_matches_word_forms():
    assert stem("prevention") == stem("prevent")
    assert stem("reranking") == stem("reranker")
    assert stem("user") == "user"  # too short to strip
    assert tokenize("The F1-score of the model") == ["f1", "score", "model"]


def test_bm25_prefers_rare_terms_and_saturates():
    bm = BM25([["cat", "dog"], ["dog", "dog", "dog"], ["fish"]])
    s = bm.scores(["cat"])
    assert s[0] > 0 and s[1] == 0
    one = BM25([["dog"], ["x"]]).scores(["dog"])[0]
    many = BM25([["dog"] * 10, ["x"]]).scores(["dog"])[0]
    assert many < 10 * one  # saturation


def test_reciprocal_rank_fusion_rewards_agreement():
    assert reciprocal_rank_fusion([[1, 2, 3], [3, 1, 2]])[0] == 1


def test_source_filter_restricts_results(pipeline):
    hits = pipeline.retriever.retrieve(
        "how are documents and query terms scored", source_filter="bm25.md"
    )
    assert hits and all(h.chunk.source == "bm25.md" for h in hits)


# ---------- pipeline behaviour ----------
def test_answer_is_grounded_with_valid_citations(pipeline):
    ans = pipeline.answer("What is the F1-score?")
    assert not ans.abstained
    assert "harmonic mean" in ans.text
    chunk_ids = {c.chunk_id for c in pipeline.retriever.chunks}
    assert all(c.chunk_id in chunk_ids for c in ans.citations)
    assert faithfulness(ans) == 1.0


@pytest.mark.parametrize("q", ["What is the capital of France?", "Best pizza in Naples?"])
def test_abstains_when_evidence_missing(pipeline, q):
    ans = pipeline.answer(q)
    assert ans.abstained and ans.text == INSUFFICIENT and ans.citations == []


@pytest.mark.parametrize("q", ["", "   ", "x" * 1001])
def test_rejects_invalid_questions(pipeline, q):
    with pytest.raises(ValueError):
        pipeline.answer(q)


def test_results_are_deterministic(pipeline):
    a = pipeline.answer("How do I prevent data leakage?")
    b = pipeline.answer("How do I prevent data leakage?")
    assert a.text == b.text


def test_index_vectors_are_normalised(pipeline):
    norms = np.linalg.norm(pipeline.retriever.index._vectors, axis=1)
    assert np.allclose(norms[norms > 0], 1.0, atol=1e-5)


# ---------- regression gate ----------
def test_rag_metrics_do_not_regress(pipeline):
    summary = evaluate(pipeline, load_cases())["summary"]
    base, tol = BASELINES["rag"]["metrics"], BASELINES["rag"]["tolerance"]
    for metric, expected in base.items():
        assert summary[metric] >= expected - tol, f"{metric}: {summary[metric]} < {expected}"


# ---------- API ----------
def test_api_contract():
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    from projects.rag_application.api import app

    client = TestClient(app)
    assert client.get("/health").json()["status"] == "ok"
    ok = client.post("/ask", json={"question": "What does k1 control in BM25?"}).json()
    assert not ok["abstained"] and ok["citations"][0]["source"] == "bm25.md"
    assert client.post("/ask", json={"question": ""}).status_code == 422
    assert client.post("/ask", json={"question": "Capital of France?"}).json()["abstained"]
