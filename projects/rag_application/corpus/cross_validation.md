# Cross-Validation

## What cross-validation is
Cross-validation estimates how well a model will generalise to unseen data by training and evaluating it several times on different splits of the training data. In k-fold cross-validation the training set is divided into k folds of roughly equal size. The model is trained on k-1 folds and evaluated on the remaining fold, and this is repeated k times so that every fold is used once for evaluation. The k scores are summarised by their mean and standard deviation.

## Stratified and grouped variants
Stratified k-fold keeps the class proportions of the target roughly the same in every fold, which matters for imbalanced classification. Group k-fold keeps all samples from the same group, such as the same patient or the same user, in a single fold. Grouping prevents the model from being evaluated on near-duplicates of examples it was trained on.

## Time series
For time-ordered data, shuffled k-fold leaks future information into training. Time series cross-validation uses expanding or sliding windows so that every validation fold comes after its training data in time.

## How to use the results
Cross-validation is used for model selection and hyperparameter tuning on the training set only. The held-out test set is evaluated once, after the final model has been chosen. If the difference between two models is smaller than about one standard deviation of their cross-validation scores, the difference is likely to be noise.
