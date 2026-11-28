---
name: embedding-evaluation
description: Compare embedding models or retrieval settings on a labelled query set using recall@k, MRR and nDCG, plus latency and index size. Use when choosing an embedding model, chunk size or retriever, or when retrieval quality is questioned.
---

# Embedding evaluation

## Purpose
Choose embeddings and retrieval settings from measurements on your own data, not leaderboards alone.

## When to activate
"Which embedding model?", "is retrieval good enough?", "does chunk size matter here?".

## Required inputs
- Corpus, labelled queries with the correct source(s) (e.g. `evaluation/test_cases/rag_cases.yaml`), candidate embedders/settings.

## Procedure
1. Freeze corpus, chunking and query set; change one variable at a time.
2. For each candidate: build the index, retrieve top-k for every query.
3. Compute recall@k (k = 1, 4, 10), MRR, nDCG@10; time encoding and query latency; record index size and dimension.
4. Inspect failures: which queries miss and why (vocabulary mismatch, chunk boundaries, ambiguous query).
5. Check significance: with < 50 queries, report counts, not just percentages.
6. Recommend, including cost (CPU/GPU, memory) and data-handling constraints (local vs API).

## Expected output
Table: embedder | dim | recall@1/4/10 | MRR | nDCG@10 | query ms | index MB, failure analysis, recommendation.

## Validation checklist
- [ ] Same corpus/chunks/queries for all candidates
- [ ] Failures inspected, not just averaged
- [ ] Sample size stated
- [ ] Model names and versions recorded

## Known limitations
- Small query sets give unstable rankings.
- Public benchmarks (e.g. MTEB) may not reflect your domain.

## Example
**Input:** TF-IDF vs `all-MiniLM-L6-v2` on the 13 in-scope cases.
**Output (TF-IDF measured here):** recall@4 1.0, MRR 0.9615. Failure to inspect: "How is precision calculated?" retrieves the right document but coverage is low because "calculated" is absent from the corpus — a dense model is expected to help; measure before adopting.
