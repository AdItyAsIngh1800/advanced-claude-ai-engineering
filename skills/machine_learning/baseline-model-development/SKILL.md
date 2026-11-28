---
name: baseline-model-development
description: Build a reproducible baseline-first model — dummy baseline, simple model, stratified CV, single test evaluation, experiment tracking and tests. Use when starting any new supervised ML task or when asked to "train a model".
---

# Baseline model development

## Purpose
Establish an honest reference score before any complex modelling.

## When to activate
New prediction task, "train a model on…", "how well can we predict…".

## Required inputs
- Clean dataset (after `dataset-quality-audit`), target, metric that matches the business goal.

## Procedure
1. Split once: stratified (or grouped/time-based) train/test, fixed seed. Do not look at test again until the end.
2. Dummy baseline (`most_frequent` / `mean`).
3. Simple model: logistic/linear regression in a Pipeline with scaling; optionally a random forest.
4. 5-fold stratified CV on train; record mean ± std.
5. Select the model by CV (never by test score).
6. Evaluate the selected model once on test: metric set from `model-performance-analysis`.
7. Track every run: `evaluation/tracking.py` (`start_run(...)`) → MLflow + JSONL.
8. Tests: reproducibility, beats dummy, split sizes, no leakage.
Reference implementation: `evaluation/experiments/run_classification.py`.

## Expected output
Results table (model | CV mean ± std | test metrics), selected model with reason, tracked run ids, tests.

## Validation checklist
- [ ] Dummy baseline reported
- [ ] Model chosen by CV, not test
- [ ] Test set used exactly once
- [ ] Seeds fixed; rerun gives identical numbers
- [ ] Runs visible via `inspect_experiment` / `mlflow ui`

## Known limitations
- A single split's test score has variance; small test sets give noisy estimates.
- Baselines say nothing about deployment constraints (latency, drift).

## Example
**Input:** Breast Cancer Wisconsin (public), metric F1.
**Output (real run in this repo):**
| model | CV F1 | test F1 |
|---|---|---|
| dummy-majority | 0.7703 ± 0.0000 | 0.7742 |
| logreg-C1 | 0.9825 ± 0.0078 | 0.9861 |
| logreg-C0.1 | 0.9861 ± 0.0042 | 0.9793 |
| random-forest-200 | 0.9700 ± 0.0146 | 0.9655 |
Selected **logreg-C0.1** (best CV). Note logreg-C1 scores higher on test — choosing it would be tuning on the test set.
