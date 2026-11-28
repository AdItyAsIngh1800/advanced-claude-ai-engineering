---
name: prompt-evaluation
description: Systematically evaluate and improve a prompt with a test set, variants and measurable assertions instead of trial and error. Use when asked to improve, compare or debug prompts, system prompts or prompt templates.
---

# Prompt evaluation

## Purpose
Improve prompts through controlled comparisons with clear pass/fail criteria.

## When to activate
"Improve this prompt", "which prompt is better", "the model keeps doing X".

## Required inputs
- Current prompt, 10–30 representative inputs, the desired behaviour for each, model + settings.

## Procedure
1. Write assertions per input (contains / not-contains / JSON schema / cites sources / abstains / length).
2. Run the current prompt as baseline (temperature 0 or n samples).
3. Diagnose failures: unclear instruction, missing context, conflicting rules, no examples, wrong format spec.
4. Create 2–3 variants that each change one thing (add examples, restructure with XML tags, specify output format, add refusal rule).
5. Run all variants on the same inputs; compare pass rate, tokens, latency.
6. Keep the best; add the failing inputs to the regression set.
Tooling: `evaluation/llm/promptfooconfig.yaml` (Promptfoo) runs prompts/endpoints against assertions.

## Expected output
Assertions list, results table (variant | pass rate | avg tokens | p95 latency), chosen prompt with the diff, new regression cases.

## Validation checklist
- [ ] Same inputs and settings across variants
- [ ] One change per variant
- [ ] Pass rate reported with sample size
- [ ] No secrets or confidential data in prompts or test inputs

## Known limitations
- Wins on a small set may not generalise; keep growing the set.
- Behaviour can change between model versions — re-run after upgrades.

## Example
**Input:** RAG generation prompt that sometimes answers without citations.
**Output (illustrative numbers — run your own):** V1 (baseline) cites in 14/20; V2 "cite every sentence with [n]" 18/20; V3 = V2 + exact abstention string 20/20 and correct abstention on 4/4 out-of-scope. Chosen V3 (used in `AnthropicGenerator`).
