"""End-to-end RAG pipeline.

python -m projects.rag_application.pipeline "How do I prevent data leakage?"
"""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

from projects.rag_application.generation import (
    INSUFFICIENT,
    Answer,
    Citation,
    ExtractiveGenerator,
    Generator,
)
from projects.rag_application.ingest import chunk_documents, load_documents
from projects.rag_application.retrieval import HybridRetriever

logger = logging.getLogger(__name__)
DEFAULT_CORPUS = Path(__file__).resolve().parent / "corpus"


class RAGPipeline:
    def __init__(
        self,
        retriever: HybridRetriever,
        generator: Generator | None = None,
        min_coverage: float = 0.5,
        top_k: int = 4,
    ) -> None:
        if not 0.0 <= min_coverage <= 1.0:
            raise ValueError("min_coverage must be in [0, 1]")
        self.retriever = retriever
        self.generator = generator or ExtractiveGenerator()
        self.min_coverage, self.top_k = min_coverage, top_k

    @classmethod
    def from_directory(cls, corpus: str | Path = DEFAULT_CORPUS, **kwargs) -> RAGPipeline:
        chunks = chunk_documents(load_documents(corpus))
        logger.info("Indexed %d chunks", len(chunks))
        return cls(HybridRetriever(chunks), **kwargs)

    def answer(self, question: str, source_filter: str | None = None) -> Answer:
        question = question.strip()
        if not question or len(question) > 1000:
            raise ValueError("Question must be 1-1000 characters.")
        start = time.perf_counter()
        retrieved = self.retriever.retrieve(question, k=self.top_k, source_filter=source_filter)
        evidence = [r for r in retrieved if r.score >= self.min_coverage]
        if not evidence:
            text, cited = INSUFFICIENT, []
        else:
            text, cited = self.generator.generate(question, evidence)
        citations = [
            Citation(
                n + 1,
                evidence[i].chunk.source,
                evidence[i].chunk.section,
                evidence[i].chunk.chunk_id,
            )
            for n, i in enumerate(cited)
        ]
        return Answer(
            question,
            text,
            abstained=not citations,
            citations=citations,
            retrieved=retrieved,
            latency_ms=round((time.perf_counter() - start) * 1000, 2),
            generator=self.generator.name,
        )


def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    question = " ".join(sys.argv[1:]) or "What is data leakage?"
    ans = RAGPipeline.from_directory().answer(question)
    print(ans.text)
    for c in ans.citations:
        print(f"  [{c.number}] {c.source} § {c.section}")


if __name__ == "__main__":
    main()
