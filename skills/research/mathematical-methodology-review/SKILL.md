---
name: mathematical-methodology-review
description: Explain and check the mathematics behind an ML method — objective, assumptions, derivations, complexity and implementation correctness. Use when asked to explain equations in a paper, verify a loss function, or check that code matches the maths.
---

# Mathematical methodology review

## Purpose
Make the maths of a method understandable and verify that it is correct and correctly implemented.

## When to activate
"Explain the equations in…", "is this loss right?", "derive…", "does my implementation match the paper?".

## Required inputs
- The equations (paper section or pasted LaTeX) and, optionally, the implementation.

## Procedure
1. Define every symbol, its shape and its domain before using it.
2. State the objective and what is optimised over; list the assumptions (independence, stationarity, differentiability, distributional).
3. Walk through the derivation step by step; flag any step the paper skips.
4. Sanity-check with limits and special cases (e.g. b=0 in BM25 disables length normalisation).
5. Analyse complexity (time and memory) in the relevant sizes.
6. If code is given: map each equation term to a line of code; check shapes, reductions (sum vs mean), numerical stability (log-sum-exp, epsilon), and broadcasting.
7. Write a tiny numerical test that checks code against a hand-computed value.

## Expected output
- Symbol table · objective & assumptions · step-by-step derivation · special-case checks · complexity · equation→code mapping · numerical test

## Validation checklist
- [ ] Every symbol defined with shape
- [ ] At least two special-case checks
- [ ] Numerical test runs and passes
- [ ] Skipped or unclear steps are flagged, not hidden

## Known limitations
- Cannot certify proofs; complex proofs need expert review.
- Numerical tests check specific values, not every input.

## Example
**Input:** "Check our BM25 implementation in projects/rag_application/retrieval.py."
**Output (excerpt):** score(D,Q)=Σ IDF(q)·f(q,D)(k1+1)/(f(q,D)+k1(1−b+b|D|/avgdl)). Code line `norm = k1*(1-b+b*len/avgdl)` matches the denominator term; IDF uses log(1+(N−n+0.5)/(n+0.5)) (non-negative variant). Special cases: f→∞ gives IDF·(k1+1) (saturation ✓ — see `test_bm25_prefers_rare_terms_and_saturates`).
