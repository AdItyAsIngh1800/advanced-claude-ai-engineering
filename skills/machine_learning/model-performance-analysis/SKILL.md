---
name: model-performance-analysis
description: Analyse a trained model's performance — appropriate metrics, baseline gap, CV variance, confusion matrix, error analysis, calibration and slices. Use when asked how good a model is, to compare models, or to explain where a model fails.
---

# Model performance analysis

## Purpose
Decide whether a model is genuinely good enough, and understand where and why it fails.

## When to activate
"How good is this model?", "compare these runs", "why is it wrong on…", "pick a threshold".

## Required inputs
- Evaluation report (JSON) or a fitted model with held-out data; the business cost of errors.

## Procedure
1. Read metrics with `analyse_model_metrics(path=...)` (MCP) or the report directly.
2. Check metric fit: imbalanced → precision/recall/F1/PR-AUC; ranking → ROC-AUC; regression → MAE/RMSE.
3. Baseline gap: model vs dummy; CV mean ± std — is the gap bigger than the noise?
4. Confusion matrix: which error type dominates, and what does it cost?
5. Error analysis: inspect the worst errors; look for shared patterns (feature ranges, groups).
6. Slices: metrics per important group.
7. Probabilities: calibration curve; choose threshold from FP/FN cost.
8. Confirm evaluation hygiene: test used once, preprocessing in Pipeline.

## Expected output
Metrics table vs baseline, confusion-matrix interpretation, error patterns, slice table, threshold recommendation, verdict (ship / improve / invalid).

## Validation checklist
- [ ] Every number comes from the report or code run now
- [ ] Baseline and CV variance stated
- [ ] Error type costs discussed
- [ ] Verdict justified

## Known limitations
- Small test sets → wide uncertainty; consider bootstrap confidence intervals.
- Offline metrics may not reflect production distribution.

## Example
**Input:** `analyse_model_metrics(path="outputs/metrics/classification_report.json")`
**Output (excerpt):** selected logreg-C0.1: F1 0.9793, recall 0.9861, precision 0.9726, ROC-AUC 0.9957; confusion [[40, 2], [1, 71]] → 2 false positives, 1 false negative (positive class = benign in this dataset, so the costly error is predicting benign for a malignant case: the 2 FPs). Verdict: strong vs dummy (F1 0.7742); review the 2 FP cases and consider a higher threshold.
