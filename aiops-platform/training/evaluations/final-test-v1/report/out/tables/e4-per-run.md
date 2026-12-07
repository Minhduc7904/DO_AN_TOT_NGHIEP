<!-- table:e4-per-run -->
**E4 theo run (rq4-full): artifact base-manual-auto mở và evidence engine trả sẵn**

| Slot | N_trace | N_metric_query | N_log_query | N_total | base-manual-auto đúng | Đúng ở artifact thứ | Evidence engine (hạng 1) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c2-normal-mixed-r3 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c2-normal-mixed-r4 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c2-healthy-spike-r5 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c3-normal-mixed-r2 | 1 | 2 | 0 | 3 | ✓ | 3 | 3 |
| test-c3-normal-mixed-r3 | 2 | 2 | 0 | 4 | ✓ | 3 | 2 |
| test-c3-normal-mixed-r4 | 3 | 2 | 0 | 5 | ✓ | 3 | 2 |
| test-c3-healthy-spike-r5 | 2 | 2 | 0 | 4 | ✓ | 3 | 2 |
| test-c4-normal-mixed-r2 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c4-normal-mixed-r3 | 2 | 2 | 0 | 4 | ✓ | 3 | 5 |
| test-c4-normal-mixed-r4 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c4-healthy-spike-r5 | 2 | 2 | 0 | 4 | ✓ | 3 | 5 |
| test-c6-normal-mixed-r2 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c6-normal-mixed-r3 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c6-normal-mixed-r4 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c6-healthy-spike-r5 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |

- Run engine không trả ranking ghi lý do thay cho số (script E4 ghi 0 evidence cho các run này; bảng `e4-engine-evidence` cũng tách riêng).
- Nguồn: rca/rq4-full/base-manual-auto.json: `runs[].diagnosis_cost`; compare/e4-engine.json: `runs[].evidence_top1`, `.incident_id`; rca/rq4-full/rca-engine.json: `runs[].ranking_produced`, `.verdict`
<!-- /table:e4-per-run -->
