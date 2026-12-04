<!-- table:e3-deltas-base-manual-auto -->
**E3 (mô tả): base-manual-auto, biến thể − rq4-full (Top-1/Top-3/MRR end-to-end, CI 95% bootstrap ghép cặp)**

| Điều kiện | Cặp | Top-1 (mốc → biến thể) | ΔTop-1 | ΔTop-3 | ΔMRR | b (mốc đúng, biến thể sai) | c (biến thể đúng, mốc sai) | p (mô tả) | p Holm (mô tả) | Trạng thái biến thể |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-trace-keep50 | 16 | 1,000 → 0,938 | -0,062 [-0,188; 0,000] | -0,062 [-0,188; 0,000] | -0,047 [-0,141; 0,000] | 1 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-trace-keep10 | 16 | 1,000 → 0,688 | -0,312 [-0,438; -0,250] | -0,312 [-0,438; -0,250] | -0,250 [-0,375; -0,188] | 5 | 0 | 0,0625 | 0,2500 | no_matched_incident 1; ranked 15 |
| rq4-log-no-trace-id | 16 | 1,000 → 1,000 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-drop-m | 16 | 1,000 → 0,312 | -0,688 [-0,750; -0,562] | -0,688 [-0,750; -0,562] | -0,688 [-0,750; -0,562] | 11 | 0 | 0,0010 | 0,0059 | no_matched_incident 11; ranked 5 |
| rq4-drop-t | 16 | 1,000 → 0,625 | -0,375 [-0,562; -0,250] | -0,312 [-0,438; -0,250] | -0,281 [-0,406; -0,188] | 6 | 0 | 0,0312 | 0,1562 | no_matched_incident 1; ranked 15 |
| rq4-drop-l | 16 | 1,000 → 0,938 | -0,062 [-0,188; 0,000] | -0,062 [-0,188; 0,000] | -0,062 [-0,188; 0,000] | 1 | 0 | 1,0000 | 1,0000 | no_matched_incident 1; ranked 15 |

- Họ `e3-telemetry` (m = 6) chỉ mô tả: p không dùng cho kết luận (bản đăng ký mục 2.3). Delta âm là giảm khi suy giảm.
- Nguồn: compare/e3-variants-base-manual-auto.json: `conditions.<điều kiện>` (`reference`, `variant`, `delta_ci`, `reference_only_top1`, `variant_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `variant_status_counts`)
<!-- /table:e3-deltas-base-manual-auto -->
