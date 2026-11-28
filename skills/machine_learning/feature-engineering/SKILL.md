---
name: feature-engineering
description: Design, implement and validate leakage-safe features for tabular ML using scikit-learn Pipelines and ColumnTransformers. Use when asked to create features, encode categoricals, handle missing values, or improve a model through better inputs.
---

# Feature engineering

## Purpose
Improve model inputs while guaranteeing that every fitted transformation sees only training data.

## When to activate
"Engineer features", "encode these columns", "handle missing values", "improve the model" after a baseline exists.

## Required inputs
- Dataset audit (or run `dataset-quality-audit` first), target, prediction time, current baseline score.

## Procedure
1. List candidate features with a hypothesis each ("spend per month of tenure captures engagement").
2. Reject any feature not available at prediction time.
3. Implement inside `ColumnTransformer`: numeric (impute → scale), categorical (impute → one-hot/ordinal with `handle_unknown="ignore"`), custom (`FunctionTransformer`).
4. Add features one group at a time; evaluate each with the same CV as the baseline.
5. Keep a feature log: feature | hypothesis | CV Δ (mean ± std) | kept?
6. Test: transformer fit only on train (assert fitted stats equal train stats), output shape, no NaNs.

## Expected output
Feature log table, the final Pipeline code, CV comparison vs baseline, tests added.

## Validation checklist
- [ ] All fitted steps inside the Pipeline
- [ ] Each feature has a hypothesis and a measured effect
- [ ] Improvements larger than CV std, or marked as noise
- [ ] Tests for leakage and shape pass

## Known limitations
- Many small gains can be noise; repeated CV helps but costs time.
- Target encoding needs out-of-fold fitting to avoid leakage.

## Example
**Input:** baseline logistic regression on churn data, CV F1 0.61 ± 0.03.
**Output (illustrative numbers — run your own):** `plan` one-hot (+0.02 ± 0.03 → noise, kept for interpretability); `spend_per_age` (+0.00, dropped); `customer_id` rejected (identifier). Final CV F1 0.63 ± 0.03 — within noise of baseline; recommend collecting more data before further feature work.
