---
name: dataset-quality-audit
description: Audit a tabular dataset for schema problems, missing values, duplicates, outliers, imbalance, leakage and bias before any modelling. Use when given a new dataset, before training, or when asked whether data is usable.
---

# Dataset quality audit

## Purpose
Find data problems before they become model problems, with every finding backed by a number.

## When to activate
New dataset, "is this data OK", "profile this CSV", or before `baseline-model-development`.

## Required inputs
- Dataset path (CSV/Parquet), target column, prediction time / unit of observation if known.

## Procedure
1. Profile with the MCP tool when connected: `inspect_dataset(path=...)` (dimensions, types, missing). Otherwise pandas.
2. Schema: numeric columns stored as strings, mixed types, unexpected categories.
3. Completeness: missing % per column; columns > 30 % missing; missingness correlated with target.
4. Uniqueness: duplicate rows, duplicate IDs, near-duplicates.
5. Target: distribution and imbalance ratio.
6. Outliers and impossible values (IQR, domain rules).
7. Leakage: ID-like columns, post-outcome fields, |corr(feature, target)| > 0.95, entity overlap between future splits.
8. Representation: counts across key groups.
9. Recommend split strategy (stratified / grouped / time-based) and preprocessing.

## Expected output
Table `check | finding (with number) | severity | action`, then split strategy and preprocessing plan.

## Validation checklist
- [ ] Every finding has a number produced by code run in this session
- [ ] Leakage section explicitly answered (even if "none found")
- [ ] Split strategy justified
- [ ] Raw data not modified

## Known limitations
- Automatic type inference can misread codes (e.g. ZIP codes as integers).
- Leakage via business process (e.g. a field filled in after the outcome) needs domain knowledge.

## Example
**Input:** `inspect_dataset(path="data/samples/synthetic_customers.csv")`, target `churned`.
**Output (excerpt):**
| check | finding | severity | action |
|---|---|---|---|
| missing | `monthly_spend` 'NA' in some rows; `age` blanks | medium | impute in Pipeline (median) |
| ID column | `customer_id` unique per row | high (leak risk) | drop before training |
| target | `churned` ≈ 25 % positive | medium | stratified split, report F1/PR-AUC |
