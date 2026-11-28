"""Answer generation. The default generator is extractive (offline, cannot hallucinate):
it returns the retrieved sentences that best cover the question, with citations, and
abstains when the evidence is insufficient. An LLM generator can be plugged in with the
same interface for providers permitted by your project."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Protocol

from projects.rag_application.retrieval import Retrieved, tokenize

INSUFFICIENT = "I don't have enough evidence in the indexed documents to answer that."


@dataclass
class Citation:
    number: int
    source: str
    section: str
    chunk_id: str


@dataclass
class Answer:
    question: str
    text: str
    abstained: bool
    citations: list[Citation] = field(default_factory=list)
    retrieved: list[Retrieved] = field(default_factory=list)
    latency_ms: float = 0.0
    generator: str = ""


class Generator(Protocol):
    name: str

    def generate(self, question: str, retrieved: list[Retrieved]) -> tuple[str, list[int]]:
        """Return (answer text with [n] markers, indices into `retrieved` that were cited)."""
        ...


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.split()) >= 4]


class ExtractiveGenerator:
    name = "extractive"

    def __init__(self, max_sentences: int = 2) -> None:
        self.max_sentences = max_sentences

    def generate(self, question: str, retrieved: list[Retrieved]) -> tuple[str, list[int]]:
        q = set(tokenize(question))
        scored = []
        for ci, item in enumerate(retrieved):
            for si, sentence in enumerate(_sentences(item.chunk.text)):
                overlap = len(q & set(tokenize(sentence)))
                if overlap:
                    scored.append((overlap, -ci, -si, sentence, ci))
        if not scored:
            return INSUFFICIENT, []
        best = sorted(scored, reverse=True)[: self.max_sentences]
        cited = list(dict.fromkeys(ci for *_, ci in best))
        parts = [f"{s} [{cited.index(ci) + 1}]" for *_, s, ci in best]
        return " ".join(parts), cited


class AnthropicGenerator:  # pragma: no cover - needs network + API key; not used in tests
    """LLM generator using Claude via the Anthropic SDK. Only for public, non-confidential
    documents and only where this provider is permitted. Reads ANTHROPIC_API_KEY from env."""

    name = "anthropic"

    def __init__(self, model: str = "claude-haiku-5-5") -> None:
        import anthropic

        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise RuntimeError("Set ANTHROPIC_API_KEY in your environment (never in code).")
        self._client, self.model = anthropic.Anthropic(), model

    def generate(self, question: str, retrieved: list[Retrieved]) -> tuple[str, list[int]]:
        context = "\n\n".join(
            f"[{i + 1}] ({r.chunk.source} § {r.chunk.section})\n{r.chunk.text}"
            for i, r in enumerate(retrieved)
        )
        prompt = (
            "Answer the question using ONLY the numbered context. Cite every sentence with [n]. "
            f"If the context does not contain the answer, reply exactly: {INSUFFICIENT}\n\n"
            f"Context:\n{context}\n\nQuestion: {question}"
        )
        msg = self._client.messages.create(
            model=self.model, max_tokens=400, messages=[{"role": "user", "content": prompt}]
        )
        text = "".join(block.text for block in msg.content if block.type == "text").strip()
        cited = sorted(
            {int(n) - 1 for n in re.findall(r"\[(\d+)\]", text) if 0 < int(n) <= len(retrieved)}
        )
        return text, cited
