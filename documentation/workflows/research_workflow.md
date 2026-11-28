# Research intelligence workflow

Run by the `research-scientist` agent with the `literature-review`, `paper-comparison`, `research-gap-analysis` and `mathematical-methodology-review` skills.

| # | Step | Output | Tooling |
|---|---|---|---|
| 1 | Define the research question | one sentence + scope (years, task, data) | — |
| 2 | Identify the technical area | task names, synonyms, benchmark names | — |
| 3 | Discover papers | shortlist from 3–5 queries | arXiv, OpenReview, Papers with Code, HF Papers, Google Scholar |
| 4 | Verify publication information | title/authors/year/venue/URL copied from the opened page | `source.verification` in the YAML |
| 5 | Extract methodologies | method summary per paper | `analysis.method` |
| 6 | Compare architectures | criteria × papers table | `criteria` |
| 7 | Identify benchmark datasets | datasets + splits | `analysis.datasets` |
| 8 | Compare reported metrics | quoted with table/figure; comparability flags | `source.reported_results` |
| 9 | Identify limitations | stated + observed | `analysis.limitations` |
| 10 | Suggest extensions | hypothesis + minimal experiment | `opportunities` |

## Produce the report
```bash
python -m projects.research_report.report projects/research_report/examples/rag_retrieval.yaml
# -> reports/rag_retrieval_report.md
```
The generator separates **verified sources** (bibliographic facts checked against a named page on a date) from **analysis** (labelled human / AI / AI-reviewed). Unverified sources are listed separately with "do not cite until checked".

## Non-negotiables
- Never fabricate papers, authors, numbers or venues; leave a field empty rather than guess.
- Metrics are compared only when dataset, split and metric definition match.
- AI-written summaries are always labelled.
