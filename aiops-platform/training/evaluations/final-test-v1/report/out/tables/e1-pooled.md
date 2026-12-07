<!-- table:e1-pooled -->
**E1: phát hiện gộp trên run test (CI 95% bootstrap)**

| Detector | Fault run | Run khỏe | TP | FP | FN | Recall | Precision | F1 | Báo động giả/giờ (mọi run) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fused | 16 | 6 | 16 | 2 | 0 | 1,000 [1,000; 1,000] | 0,889 [0,800; 1,000] | 0,941 [0,889; 1,000] | 0,000 [0,000; 0,000] |
| static | 16 | 6 | 16 | 2 | 0 | 1,000 [1,000; 1,000] | 0,889 [0,800; 1,000] | 0,941 [0,889; 1,000] | 0,000 [0,000; 0,000] |
| robust_z | 16 | 6 | 16 | 2 | 0 | 1,000 [1,000; 1,000] | 0,889 [0,800; 1,000] | 0,941 [0,889; 1,000] | 0,000 [0,000; 0,000] |
| iforest | 16 | 6 | 16 | 4 | 0 | 1,000 [1,000; 1,000] | 0,800 [0,667; 0,941] | 0,889 [0,800; 0,970] | 0,157 [0,000; 0,315] |

- Chỉ mô tả: không kết luận detector nào tốt hơn (bản đăng ký mục 2.1).
- Báo động giả/giờ (mọi run) là `false_alarms_per_hour`: báo động giả trên tổng giờ giám sát của cả fault run lẫn run khỏe; số trên giờ khỏe ở bảng `e1-healthy`.
- Nguồn: e1/<detector>.json: `summary.pooled`, `bootstrap.statistics.<chỉ số>`
<!-- /table:e1-pooled -->
