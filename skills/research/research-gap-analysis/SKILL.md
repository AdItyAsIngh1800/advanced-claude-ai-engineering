---
name: research-gap-analysis
description: Identify concrete, testable research gaps from a set of reviewed papers and turn them into experiment proposals. Use after a literature review or when asked "what's missing", "what could I research", or for project/thesis ideas.
---

# Research gap analysis

## Purpose
Move from "what has been done" to specific, feasible questions that are not yet answered.

## When to activate
After `literature-review` or `paper-comparison`, or when asked for research directions, novelty or project ideas.

## Required inputs
- A comparison table or set of verified papers.
- Constraints: compute, data access, time available.

## Procedure
1. List each paper's stated limitations and future work (quote with section).
2. Look for systematic gaps:
   - **Data**: languages, domains, sizes, noise levels never tested
   - **Evaluation**: missing baselines, no variance reported, metrics that miss the real goal
   - **Method**: untested combinations, assumptions that may not hold
   - **Practical**: latency, cost, robustness, fairness, deployment
3. For each gap, check quickly that it is not already solved (one targeted search).
4. Turn each gap into a hypothesis + minimal experiment + success metric.
5. Rank by impact × feasibility under the constraints.

## Expected output
| Gap | Evidence (paper + section) | Hypothesis | Minimal experiment | Metric | Feasibility |
Plus the top 1–2 recommended gaps with a 2-week plan.

## Validation checklist
- [ ] Each gap cites where the evidence comes from
- [ ] Each gap had a quick "already solved?" search
- [ ] Each proposal is testable with available data/compute
- [ ] No claims of novelty stronger than the search supports

## Known limitations
- A gap may be addressed in work the search did not find; novelty claims stay tentative.
- Feasibility estimates are rough until a pilot runs.

## Example
**Input:** the DPR/RAG comparison above, laptop-only compute.
**Output (excerpt):** Gap — abstention behaviour is rarely evaluated in small-corpus RAG. Hypothesis — an IDF-weighted coverage threshold reduces hallucinated answers on out-of-scope questions without lowering recall@4. Experiment — vary the threshold 0.3–0.7 on `evaluation/test_cases/rag_cases.yaml`. Metric — abstention accuracy and false-abstain rate. Feasibility — high (minutes on CPU).
