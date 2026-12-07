| model_a             | model_b           |   misses_a |   misses_b |   missed_only_by_a |   missed_only_by_b |   discordant |   mcnemar_exact_p | distinguishable_at_0.05   |
|:--------------------|:------------------|-----------:|-----------:|-------------------:|-------------------:|-------------:|------------------:|:--------------------------|
| Logistic regression | Random Forest     |         14 |         19 |                  3 |                  8 |           11 |           0.2266  | False                     |
| Logistic regression | Gradient Boosting |         14 |         22 |                  3 |                 11 |           14 |           0.05737 | False                     |
| Logistic regression | XGBoost           |         14 |         14 |                  7 |                  7 |           14 |           1       | False                     |
| Random Forest       | Gradient Boosting |         19 |         22 |                  3 |                  6 |            9 |           0.5078  | False                     |
| Random Forest       | XGBoost           |         19 |         14 |                  8 |                  3 |           11 |           0.2266  | False                     |
| Gradient Boosting   | XGBoost           |         22 |         14 |                 10 |                  2 |           12 |           0.03857 | True                      |