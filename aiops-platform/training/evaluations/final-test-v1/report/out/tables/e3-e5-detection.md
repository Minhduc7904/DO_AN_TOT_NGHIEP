<!-- table:e3-e5-detection -->
**Phát hiện theo điều kiện trên tập run RCA (fused; e5-detector-robust-z: robust z)**

| Điều kiện | Fault run | TP | FN | Recall (Δ) | Precision (Δ) | F1 (Δ) | Độ trễ trung vị, giây (Δ) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-full | 16 | 16 | 0 | 1,000 (0,000) | 0,889 (0,000) | 0,941 (0,000) | 81,8 (0,0) |
| rq4-trace-keep50 | 16 | 16 | 0 | 1,000 (0,000) | 0,889 (0,000) | 0,941 (0,000) | 81,8 (0,0) |
| rq4-trace-keep10 | 16 | 15 | 1 | 0,938 (-0,062) | 0,750 (-0,139) | 0,833 (-0,108) | 81,6 (-0,3) |
| rq4-log-no-trace-id | 16 | 16 | 0 | 1,000 (0,000) | 0,889 (0,000) | 0,941 (0,000) | 81,8 (0,0) |
| rq4-drop-m | 16 | 5 | 11 | 0,312 (-0,688) | 1,000 (+0,111) | 0,476 (-0,465) | 67,4 (-14,4) |
| rq4-drop-t | 16 | 15 | 1 | 0,938 (-0,062) | 0,682 (-0,207) | 0,789 (-0,152) | 81,6 (-0,3) |
| rq4-drop-l | 16 | 15 | 1 | 0,938 (-0,062) | 0,682 (-0,207) | 0,789 (-0,152) | 81,6 (-0,3) |
| e5-detector-robust-z | 16 | 16 | 0 | 1,000 (0,000) | 0,889 (0,000) | 0,941 (0,000) | 81,8 (0,0) |

- Mô tả (bản đăng ký mục 2.3 dòng Kèm, mục 2.5 dòng Chỉ mô tả).
- Nguồn: rca/<điều kiện>/detection.json: `summary.pooled`, `summary.detection_delay`; Δ = điều kiện − rq4-full
<!-- /table:e3-e5-detection -->
