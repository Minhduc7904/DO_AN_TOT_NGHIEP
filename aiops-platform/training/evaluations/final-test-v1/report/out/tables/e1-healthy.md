<!-- table:e1-healthy -->
**E1: báo động giả trên 6 run khỏe test và đoạn cao điểm healthy-spike**

| Detector | Báo động giả/giờ khỏe (gộp) | Healthy-run FPR (gộp) | normal-mixed: incident FP / giờ | normal-mixed: run có FP | healthy-spike: incident FP / giờ | healthy-spike: run có FP | Cao điểm healthy-spike: báo động giả / giờ |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fused | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |
| static | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |
| robust_z | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |
| iforest | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |

- CI chỉ có ở số gộp; theo profile và cao điểm là số đo thô.
- 3 run khỏe healthy-spike dùng chung một kế hoạch phiên (công bố trước điểm 5).
- Nguồn: e1/<detector>.json: `summary.healthy`, `summary.healthy.by_profile`, `summary.peak`, `bootstrap.statistics.fp_per_healthy_hour`, `bootstrap.statistics.healthy_run_fpr`
<!-- /table:e1-healthy -->
