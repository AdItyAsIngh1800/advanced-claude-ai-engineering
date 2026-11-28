# Data Leakage in Machine Learning

## Definition
Data leakage happens when information that would not be available at prediction time is used while training a model. Leakage makes offline evaluation scores look much better than the performance the model will achieve in production.

## Common causes
Fitting a scaler, imputer or encoder on the full dataset before splitting lets statistics from the test set influence training. Features that are computed from the target, or recorded after the outcome occurred, leak the answer into the inputs. Duplicate or near-duplicate rows that appear in both the training and test sets also inflate scores. Splitting data from the same patient, customer or device across training and test sets is another frequent cause.

## Prevention
Split the data before any fitting. Put every fitted preprocessing step inside a scikit-learn Pipeline so it is fit only on the training folds during cross-validation. Use group-aware or time-aware splits when samples are related. Remove identifier columns and investigate any single feature that is almost perfectly correlated with the target.

## Warning signs
A validation score that is far higher than expected, a model that is suddenly perfect after adding one feature, and a large gap between offline metrics and production performance are all signs of possible leakage.
