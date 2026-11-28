---
name: paper-comparison
description: Compare two to five specific ML papers side by side on method, assumptions, data, metrics, compute and limitations. Use when the user names papers and asks which is better, how they differ, or which to implement.
---

# Paper comparison

## Purpose
Turn several papers into a fair, criterion-by-criterion comparison that supports a decision.

## When to activate
"Compare paper A and B", "which of these approaches should I use", "how is X different from Y".

## Required inputs
- The papers (links, arXiv ids or PDFs).
- The decision context: task, data size, latency/compute budget, constraints.

## Procedure
1. Open each paper; record verified metadata (title, authors, year, venue, link).
2. Define criteria from the decision context (default: problem setting, method, assumptions, datasets, metrics, compute, code availability, limitations).
3. Fill each criterion per paper with quotes or table references, not impressions.
4. Check comparability: same dataset and split? same metric definition? same compute? Mark non-comparable cells.
5. Identify which differences actually matter for the user's context.
6. Recommend, with the conditions under which the recommendation would flip.

## Expected output
- Comparison table (criteria × papers), with "not comparable" flags
- 3–5 key differences that matter for this context
- Recommendation + "choose the other if…"
- References

## Validation checklist
- [ ] Each paper was opened; metadata copied from its page
- [ ] Metrics compared only where dataset/split/metric match
- [ ] Recommendation is tied to the stated constraints
- [ ] Interpretation is marked as such

## Known limitations
- Paper results reflect the authors' setup; reproduction can differ.
- Code availability and licence change over time — re-check before implementing.

## Example
**Input:** "Compare DPR (2004.04906) and RAG (2005.11401) for a 2k-document internal QA prototype on a laptop."
**Output (excerpt):** DPR is a retriever, RAG is retriever + generator — they are complementary, not alternatives. For a laptop prototype: start with BM25 + a small dense encoder (DPR-style) for retrieval and an extractive or small generator; full end-to-end RAG training is out of budget. Flip if: a labelled QA set and GPU time are available.
