---
name: llm-evaluation
description: Evaluate an LLM application for correctness, faithfulness, hallucination, robustness, latency, token usage and cost using a versioned test set. Use when asked whether an LLM/RAG/agent app works, before releases, or after changing a prompt, model or retriever.
---

# LLM evaluation

## Purpose
Replace "it looks right" with repeatable measurements of an LLM application's behaviour.

## When to activate
After any change to prompt, model, retriever or tools; before a demo/release; when quality is disputed.

## Required inputs
- The application entry point, a test set (inputs + expected behaviour), budget for LLM-judge calls (if permitted).

## Procedure
1. Build/extend the test set: typical, hard, adversarial (prompt injection in documents), out-of-scope (must abstain). Version it in `evaluation/test_cases/`.
2. Choose checks per case: exact/contains, citation present and valid, faithfulness (claims supported by context), refusal/abstention, format/schema.
3. Prefer deterministic checks; use an LLM judge only where necessary, and validate the judge on 10–20 hand-labelled cases first.
4. Measure latency (p50/p95), tokens and cost per query.
5. Run the full set; compare against `evaluation/regression/baselines.json`.
6. Read failures one by one; classify (retrieval miss, generation error, judge error).
7. Tools: native harness (`projects/rag_application/evaluate.py`), Promptfoo (`evaluation/llm/promptfooconfig.yaml`), Ragas (optional, needs an LLM judge).

## Expected output
Metrics table vs baseline, failure taxonomy with examples, cost/latency, release recommendation.

## Validation checklist
- [ ] Test set includes must-abstain and adversarial cases
- [ ] LLM-judge agreement with humans measured before trusting it
- [ ] Results compared to the stored baseline
- [ ] Failures read individually

## Known limitations
- LLM outputs are stochastic; run multiple samples or temperature 0 for regression.
- Judge models have their own biases; framework scores are not ground truth.

## Example
**Input:** RAG app after adding stemming.
**Output (measured here):** keyword accuracy 0.9167, abstention accuracy 0.9412, faithfulness 1.0, p95 latency 1.3 ms, cost 0 (extractive). Remaining failure: `metric-precision` false abstention (retrieval vocabulary). Recommendation: accept; add dense embeddings next.
