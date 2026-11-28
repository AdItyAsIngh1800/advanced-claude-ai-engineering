---
name: hyperparameter-optimisation
description: Tune model hyperparameters with nested or held-out validation, sensible search spaces and tracked trials, without overfitting to the test set. Use when asked to tune, optimise or grid/random/Bayesian-search a model.
---

# Hyperparameter optimisation

## Purpose
Find better hyperparameters while keeping the performance estimate honest.

## When to activate
"Tune this model", "find the best parameters", "run a grid search / Optuna".

## Required inputs
- A working baseline Pipeline, metric, compute/time budget.

## Procedure
1. Choose search space from documentation and priors (log-scale for C, learning rate, regularisation).
2. Choose strategy: grid (≤ 3 params, small), random (default), Bayesian/Optuna (expensive models).
3. Tune with `GridSearchCV`/`RandomizedSearchCV` on train only. For an unbiased estimate of the tuning procedure itself, use nested CV.
4. Log every trial (params, CV mean ± std) with `evaluation/tracking.py`.
5. Inspect the response surface: is the best value on the edge of the space? extend the range.
6. Prefer the simplest config within one std of the best ("one-standard-error rule").
7. Evaluate the final config once on test; compare to baseline and record in `evaluation/regression/baselines.json` only if it improves beyond tolerance.

## Expected output
Search space, strategy, trials table (top 10), chosen config with justification, test result vs baseline, tracked experiment name.

## Validation checklist
- [ ] Test data never used during search
- [ ] Best value not on the boundary (or range extended)
- [ ] Improvement > CV noise
- [ ] Trials tracked and reproducible (seeded)

## Known limitations
- Large searches overfit the validation folds; nested CV is the remedy but multiplies cost.
- Good hyperparameters can be dataset-specific and not transfer.

## Example
**Input:** tune logistic regression C on breast cancer data.
**Output (illustrative search result; test F1 values are real runs from this repo):** space C ∈ logspace(−3, 2, 12); best CV F1 at C≈0.1–0.3; values within 1 std chosen → C=0.1 (simplest/strongest regularisation). Test F1 0.9793 vs C=1 0.9861 — difference within CV noise; keep C=0.1 as selected by CV.
