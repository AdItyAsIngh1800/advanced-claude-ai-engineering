"""FastAPI service for the RAG pipeline.

pip install -e ".[api]"
uvicorn projects.rag_application.api:app --reload
curl -s localhost:8000/ask -H 'content-type: application/json' -d '{"question":"What is BM25?"}'
"""

from __future__ import annotations

from functools import lru_cache

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from projects.rag_application.pipeline import RAGPipeline

app = FastAPI(title="Local RAG", version="0.1.0")


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    source_filter: str | None = Field(default=None, max_length=200)


class CitationOut(BaseModel):
    number: int
    source: str
    section: str


class AskResponse(BaseModel):
    answer: str
    abstained: bool
    citations: list[CitationOut]
    latency_ms: float
    generator: str


@lru_cache(maxsize=1)
def get_pipeline() -> RAGPipeline:
    return RAGPipeline.from_directory()


@app.get("/health")
def health() -> dict[str, str | int]:
    return {"status": "ok", "chunks": len(get_pipeline().retriever.chunks)}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    try:
        ans = get_pipeline().answer(req.question, req.source_filter)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return AskResponse(
        answer=ans.text,
        abstained=ans.abstained,
        citations=[
            CitationOut(number=c.number, source=c.source, section=c.section) for c in ans.citations
        ],
        latency_ms=ans.latency_ms,
        generator=ans.generator,
    )


@app.get("/sources")
def sources() -> list[str]:
    return sorted({c.source for c in get_pipeline().retriever.chunks})
