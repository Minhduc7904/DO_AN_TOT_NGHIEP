<!-- table:e1-per-case -->
**E1: phát hiện theo case (fault run)**

| Detector | Case | Fault run | TP | FP | FN | Recall | Precision | F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fused | C2 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| fused | C3 | 4 | 4 | 2 | 0 | 1,000 | 0,667 | 0,800 |
| fused | C4 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| fused | C6 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| static | C2 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| static | C3 | 4 | 4 | 2 | 0 | 1,000 | 0,667 | 0,800 |
| static | C4 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| static | C6 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| robust_z | C2 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| robust_z | C3 | 4 | 4 | 2 | 0 | 1,000 | 0,667 | 0,800 |
| robust_z | C4 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| robust_z | C6 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| iforest | C2 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| iforest | C3 | 4 | 4 | 3 | 0 | 1,000 | 0,571 | 0,727 |
| iforest | C4 | 4 | 4 | 1 | 0 | 1,000 | 0,800 | 0,889 |
| iforest | C6 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |

- Không có CI theo case trong artifact.
- Nguồn: e1/<detector>.json: `summary.per_case.<case>`
<!-- /table:e1-per-case -->
