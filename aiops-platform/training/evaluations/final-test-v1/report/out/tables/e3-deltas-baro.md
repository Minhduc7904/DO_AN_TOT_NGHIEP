<!-- table:e3-deltas-baro -->
**E3 (mô tả): BARO, biến thể − rq4-full (Top-1/Top-3/MRR end-to-end, CI 95% bootstrap ghép cặp)**

| Điều kiện | Cặp | Top-1 (mốc → biến thể) | ΔTop-1 | ΔTop-3 | ΔMRR | b (mốc đúng, biến thể sai) | c (biến thể đúng, mốc sai) | p (mô tả) | p Holm (mô tả) | Trạng thái biến thể |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-trace-keep50 | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-trace-keep10 | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | +0,003 [-0,014; +0,024] | 0 | 0 | 1,0000 | 1,0000 | no_matched_incident 1; ranked 15 |
| rq4-log-no-trace-id | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-drop-m | 16 | 0,438 → 0,000 | -0,438 [-0,625; -0,312] | -0,625 [-0,750; -0,438] | -0,571 [-0,695; -0,455] | 7 | 0 | 0,0156 | 0,0938 | insufficient_evidence 5; no_matched_incident 11 |
| rq4-drop-t | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | -0,007 [-0,031; +0,021] | 0 | 0 | 1,0000 | 1,0000 | no_matched_incident 1; ranked 15 |
| rq4-drop-l | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | -0,008 [-0,032; +0,019] | 0 | 0 | 1,0000 | 1,0000 | no_matched_incident 1; ranked 15 |

- Họ `e3-telemetry` (m = 6) chỉ mô tả: p không dùng cho kết luận (bản đăng ký mục 2.3). Delta âm là giảm khi suy giảm.
- Nguồn: compare/e3-variants-baro.json: `conditions.<điều kiện>` (`reference`, `variant`, `delta_ci`, `reference_only_top1`, `variant_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `variant_status_counts`)
<!-- /table:e3-deltas-baro -->
