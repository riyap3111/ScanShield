| quantity                                                | value                                                    |
|:--------------------------------------------------------|:---------------------------------------------------------|
| Flows scored in one pass                                | 2,356,057                                                |
| Capture days                                            | 7                                                        |
| Wall time, load + clean + engineer + score both members | 49 s                                                     |
| Throughput                                              | 48,207 flows/s                                           |
| Peak resident memory                                    | 4,183 MB                                                 |
| Hardware                                                | Apple Silicon laptop, 4 worker processes, no GPU         |
| Limiting factor                                         | CSV parsing and feature engineering, not model inference |