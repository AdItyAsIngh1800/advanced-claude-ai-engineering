---
name: literature-review
description: Run a structured, source-verified literature review on an AI/ML topic and produce a comparison table and synthesis. Use when asked to survey papers, review the literature, or find the state of the art on a topic.
---

# Literature review

## Purpose
Produce a reliable overview of the research on a question, where every paper and number can be traced to a source that was actually opened.

## When to activate
"Review the literature on…", "what's the state of the art for…", "find papers about…", or before choosing an approach for a new project.

## Required inputs
- Research question (one sentence) and scope (years, task, data modality).
- Optional: seed papers, must-include venues, max number of papers (default 8).

## Procedure
1. Restate the question and define inclusion/exclusion criteria.
2. Search arXiv, OpenReview, Papers with Code, Hugging Face Papers, Google Scholar with 3–5 different queries (synonyms, task names, dataset names).
3. Shortlist by relevance; open each paper's abstract page. Record title, authors, year, venue, URL **only from the page you opened**.
4. For each paper extract: problem, method, datasets, reported metrics (quote exactly, with table/figure number), stated limitations.
5. Mark each source `verified` (opened and checked) or `unverified`.
6. Synthesise: group by approach, note trends, contradictions and gaps.
7. Write the input YAML for `projects/research_report` so the report is reproducible, then run
   `python -m projects.research_report.report <file>.yaml`.

## Expected output
1. Question, scope and criteria
2. Table: Paper | Year | Method | Dataset | Metrics (as reported) | Limitations | Verified
3. Synthesis by approach (≤ 1 paragraph each)
4. Gaps and open questions
5. References, verified and unverified listed separately

## Validation checklist
- [ ] Every row has a URL that was opened in this session
- [ ] Every metric names its dataset/split and source table
- [ ] No paper, author or number comes from memory alone
- [ ] Unverified items are clearly separated
- [ ] AI-written summaries are labelled

## Known limitations
- Search results are not exhaustive; recent preprints may be missed and preprints may change between versions.
- Reported metrics are often not comparable across papers (different splits, preprocessing, compute).
- Paywalled papers can only be assessed from their abstract.

## Example
**Input:** "Review dense vs sparse retrieval for open-domain QA, 2019–2024, max 5 papers."
**Output (excerpt):**
| Paper | Year | Method | Dataset | Metrics (as reported) | Limitations | Verified |
|---|---|---|---|---|---|---|
| Dense Passage Retrieval for Open-Domain QA | 2020 | Dual-encoder retriever | see paper tables | beats Lucene-BM25 by 9–19% absolute top-20 accuracy (abstract) | needs labelled pairs | ✅ arXiv 2004.04906 |
