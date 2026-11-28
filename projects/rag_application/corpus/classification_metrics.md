# Classification Metrics

## Confusion matrix
A confusion matrix counts true positives, false positives, true negatives and false negatives for a classifier. Most classification metrics are computed from these four counts.

## Precision and recall
Precision is the fraction of predicted positives that are actually positive: true positives divided by the sum of true positives and false positives. Recall is the fraction of actual positives that the model finds: true positives divided by the sum of true positives and false negatives. Raising the decision threshold usually increases precision and lowers recall.

## F1-score
The F1-score is the harmonic mean of precision and recall. It is high only when both precision and recall are high, which makes it more informative than accuracy on imbalanced datasets.

## Accuracy and imbalance
Accuracy is the fraction of all predictions that are correct. On an imbalanced dataset a model that always predicts the majority class can reach high accuracy while being useless, so it should always be compared with a majority-class baseline.

## ROC-AUC and PR-AUC
ROC-AUC measures how well predicted scores rank positives above negatives across all thresholds; 0.5 corresponds to random ranking and 1.0 to perfect ranking. When positives are rare, the area under the precision-recall curve is often more informative than ROC-AUC.
