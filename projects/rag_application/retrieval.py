"""Embeddings, vector index, BM25, hybrid fusion and reranking.

Defaults are fully offline (TF-IDF vectors + NumPy cosine index). If `sentence-transformers`
and `faiss` are installed you can swap in `SentenceTransformerEmbedder` / `FaissIndex` —
the interfaces are identical.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Protocol

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from projects.rag_application.ingest import Chunk

_STOPWORD_TEXT = (
    "a an and are as at be by can does do for from how in is it its of on or that the this to "
    "what when which who why with you your i me my we our should would could about into than "
    "then there these those was were will"
)
STOPWORDS = frozenset(_STOPWORD_TEXT.split(" "))


_SUFFIXES = (
    ("ings", 4),
    ("ing", 4),
    ("ions", 4),
    ("ion", 4),
    ("ers", 5),
    ("er", 5),
    ("ed", 4),
    ("es", 4),
    ("s", 4),
    ("ly", 4),
)


def stem(token: str) -> str:
    """Light suffix stripping so 'prevention'/'prevent' and 'reranker'/'reranking' match.
    A suffix is removed only if at least `min_stem` characters remain."""
    for suffix, min_stem in _SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= min_stem:
            return token[: -len(suffix)]
    return token


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [stem(t) for t in words if t not in STOPWORDS]


# ---------- Embeddings ----------
class Embedder(Protocol):
    name: str

    def fit(self, texts: list[str]) -> None: ...
    def encode(self, texts: list[str]) -> np.ndarray: ...


class TfidfEmbedder:
    """Sparse TF-IDF (unigram + bigram) projected to dense L2-normalised vectors."""

    name = "tfidf-1-2gram"

    def __init__(self) -> None:
        self._vec = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            tokenizer=tokenize,
            token_pattern=None,
            lowercase=False,
        )

    def fit(self, texts: list[str]) -> None:
        self._vec.fit(texts)

    def encode(self, texts: list[str]) -> np.ndarray:
        return self._vec.transform(texts).toarray().astype(np.float32)


class SentenceTransformerEmbedder:  # pragma: no cover - optional heavy dependency
    """Dense semantic embeddings, e.g. 'sentence-transformers/all-MiniLM-L6-v2' (runs locally)."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        from sentence_transformers import SentenceTransformer

        self.name = model_name
        self._model = SentenceTransformer(model_name)

    def fit(self, texts: list[str]) -> None:
        return None

    def encode(self, texts: list[str]) -> np.ndarray:
        return self._model.encode(texts, normalize_embeddings=True).astype(np.float32)


# ---------- Vector index ----------
class NumpyIndex:
    """Exact cosine-similarity index with metadata filtering."""

    def __init__(self, vectors: np.ndarray) -> None:
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        self._vectors = vectors / np.where(norms == 0, 1, norms)

    def search(
        self, query: np.ndarray, k: int, allowed: np.ndarray | None = None
    ) -> list[tuple[int, float]]:
        q = query / (np.linalg.norm(query) or 1.0)
        scores = self._vectors @ q
        if allowed is not None:
            scores = np.where(allowed, scores, -np.inf)
        top = np.argsort(-scores)[:k]
        return [(int(i), float(scores[i])) for i in top if np.isfinite(scores[i]) and scores[i] > 0]


class FaissIndex(NumpyIndex):  # pragma: no cover - optional dependency
    """FAISS inner-product index (cosine on normalised vectors). Same interface as NumpyIndex."""

    def __init__(self, vectors: np.ndarray) -> None:
        import faiss

        super().__init__(vectors)
        self._faiss = faiss.IndexFlatIP(vectors.shape[1])
        self._faiss.add(self._vectors)

    def search(
        self, query: np.ndarray, k: int, allowed: np.ndarray | None = None
    ) -> list[tuple[int, float]]:
        if allowed is not None:
            return super().search(query, k, allowed)
        q = (query / (np.linalg.norm(query) or 1.0)).reshape(1, -1).astype(np.float32)
        scores, ids = self._faiss.search(q, k)
        return [
            (int(i), float(s)) for i, s in zip(ids[0], scores[0], strict=True) if i >= 0 and s > 0
        ]


# ---------- BM25 ----------
class BM25:
    """Okapi BM25 with term-frequency saturation (k1) and length normalisation (b)."""

    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.tfs = [Counter(d) for d in docs]
        self.lengths = np.array([len(d) for d in docs], dtype=float)
        self.avgdl = float(self.lengths.mean()) if len(docs) else 0.0
        df = Counter(term for d in docs for term in set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> np.ndarray:
        out = np.zeros(len(self.tfs))
        for i, tf in enumerate(self.tfs):
            norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / (self.avgdl or 1))
            out[i] = sum(
                self.idf.get(t, 0) * tf[t] * (self.k1 + 1) / (tf[t] + norm)
                for t in query
                if t in tf
            )
        return out


# ---------- Hybrid retrieval + reranking ----------
@dataclass(frozen=True)
class Retrieved:
    chunk: Chunk
    score: float  # reranker score in [0, 1]: idf-weighted query-term coverage
    rank: int


def reciprocal_rank_fusion(rankings: list[list[int]], k: int = 60) -> list[int]:
    fused: Counter[int] = Counter()
    for ranking in rankings:
        for rank, idx in enumerate(ranking):
            fused[idx] += 1.0 / (k + rank + 1)
    return [idx for idx, _ in fused.most_common()]


class HybridRetriever:
    def __init__(
        self,
        chunks: list[Chunk],
        embedder: Embedder | None = None,
        index_cls: type[NumpyIndex] = NumpyIndex,
    ) -> None:
        if not chunks:
            raise ValueError("Cannot build a retriever with no chunks")
        self.chunks = chunks
        self.embedder = embedder or TfidfEmbedder()
        texts = [f"{c.title} {c.section} {c.text}" for c in chunks]
        self.embedder.fit(texts)
        self.index = index_cls(self.embedder.encode(texts))
        self.tokens = [tokenize(t) for t in texts]
        self.bm25 = BM25(self.tokens)

    def _coverage(self, query_terms: list[str], idx: int) -> float:
        """Reranker: share of the query's IDF mass whose terms appear in the chunk."""
        terms = set(query_terms)
        total = sum(self.bm25.idf.get(t, max(self.bm25.idf.values(), default=1.0)) for t in terms)
        present = set(self.tokens[idx])
        hit = sum(self.bm25.idf.get(t, 0) for t in terms if t in present)
        return hit / total if total else 0.0

    def retrieve(
        self, query: str, k: int = 5, candidates: int = 20, source_filter: str | None = None
    ) -> list[Retrieved]:
        terms = tokenize(query)
        if not terms:
            return []
        allowed = None
        if source_filter:
            allowed = np.array([source_filter in c.source for c in self.chunks])
        dense = [
            i for i, _ in self.index.search(self.embedder.encode([query])[0], candidates, allowed)
        ]
        lexical_scores = self.bm25.scores(terms)
        if allowed is not None:
            lexical_scores = np.where(allowed, lexical_scores, 0)
        lexical = [
            int(i) for i in np.argsort(-lexical_scores)[:candidates] if lexical_scores[i] > 0
        ]
        fused = reciprocal_rank_fusion([dense, lexical])[:candidates]
        reranked = sorted(fused, key=lambda i: (-self._coverage(terms, i), fused.index(i)))
        return [
            Retrieved(self.chunks[i], round(self._coverage(terms, i), 4), r + 1)
            for r, i in enumerate(reranked[:k])
        ]
