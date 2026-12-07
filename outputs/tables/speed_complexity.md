| model                            | n_features   |   train_seconds_149k_rows |   inference_seconds_per_1k_flows |   model_size_mb |
|:---------------------------------|:-------------|--------------------------:|---------------------------------:|----------------:|
| Logistic regression              | 108          |                    0.4337 |                        0.0009891 |        0.007345 |
| Random Forest                    | 108          |                   18.52   |                        0.002453  |        2.871    |
| Gradient Boosting                | 108          |                   27.81   |                        0.003109  |        0.8547   |
| XGBoost                          | 108          |                    2.482  |                        0.001181  |        0.2668   |
| Ensemble (hardened OR invariant) | 108 + 23     |                    5.421  |                        0.002074  |        0.6269   |