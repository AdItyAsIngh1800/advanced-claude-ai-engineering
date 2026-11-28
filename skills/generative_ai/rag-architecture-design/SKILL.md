---
name: rag-architecture-design
description: Design a Retrieval-Augmented Generation system end to end — ingestion, chunking, embeddings, index, hybrid retrieval, reranking, generation, citations, abstention and evaluation. Use when planning or reviewing any RAG, semantic search or document-QA system.
---

# RAG architecture design

## Purpose
Produce a RAG design whose every component has a reason, a default and a way to measure it.

## When to activate
"Design a RAG system", "build a chatbot over our docs", "semantic search", or reviewing an existing RAG pipeline.

## Required inputs
- Corpus (type, size, update rate, confidentiality), question types, latency/cost budget, permitted model providers.

## Procedure
1. **Constraints first**: confidential data → local embeddings + permitted LLM only.
2. **Ingestion**: parsers per type, metadata (source, section, date), dedupe.
3. **Chunking**: heading-aware, 150–400 words, 10–20 % overlap; plan to test 2–3 sizes.
4. **Embeddings**: start lexical (BM25/TF-IDF) as baseline, add a local dense model; record model + version.
5. **Index**: in-memory/FAISS for < 1M chunks; metadata filtering.
6. **Retrieval**: hybrid via reciprocal rank fusion; top-k 4–10.
7. **Reranking**: cross-encoder or coverage-based reranker on top 20.
8. **Generation**: answer only from context, cite every claim, explicit abstention message.
9. **Evaluation**: regression set with expected sources + must-abstain questions; recall@k, MRR, faithfulness, abstention accuracy, latency, cost.
Reference implementation: `projects/rag_application/` (+ `python -m projects.rag_application.evaluate`).

## Expected output
Architecture diagram (DOCUMENTS → INGESTION → CHUNKING → EMBEDDINGS → INDEX → RETRIEVAL → RERANKING → LLM → ANSWER), component table (choice | reason | metric), evaluation plan, risks.

## Validation checklist
- [ ] Data-handling constraints respected (no confidential data to external APIs)
- [ ] Every component has a measurable metric
- [ ] Abstention path designed and tested
- [ ] Baseline (lexical) measured before adding complexity

## Known limitations
- Lexical retrieval misses paraphrases (see known failure `metric-precision`).
- LLM faithfulness checks are approximate; spot-check manually.

## Example
**Input:** "QA over 5 ML explainer docs, laptop, offline."
**Output (excerpt, implemented here):** TF-IDF + BM25 hybrid (RRF), IDF-weighted coverage reranker, abstain if coverage < 0.5, extractive generator. Measured: recall@4 1.0, MRR 0.96, faithfulness 1.0, abstention accuracy 0.94, p50 latency < 2 ms.
