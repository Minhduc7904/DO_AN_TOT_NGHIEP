<!-- table:rca-per-run -->
**RCA theo run (rq4-full): ✓/✗ Top-1 end-to-end, kèm hạng của service gốc**

| Slot | Case | Lần lặp | Cao điểm | RCA engine | Ngưỡng tĩnh | Max anomaly | SimpleRCA | BARO | base-manual-auto | Earliest anomaly | Graph-aware simple |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | C2 | 2 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c2-normal-mixed-r3 | C2 | 3 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c2-normal-mixed-r4 | C2 | 4 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c2-healthy-spike-r5 | C2 | 5 | có | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c3-normal-mixed-r2 | C3 | 2 | không | ✓ 1 | ✗ 10 | ✗ 3 | ✗ 6 | ✓ 1 | ✓ 1 | ✗ 10 | ✗ 3 |
| test-c3-normal-mixed-r3 | C3 | 3 | không | ✓ 1 | ✗ 10 | ✗ 3 | ✗ 7 | ✓ 1 | ✓ 1 | ✗ 10 | ✗ 3 |
| test-c3-normal-mixed-r4 | C3 | 4 | không | ✓ 1 | ✗ 10 | ✗ 2 | ✓ 1 | ✗ 3 | ✓ 1 | ✗ 10 | ✗ 3 |
| test-c3-healthy-spike-r5 | C3 | 5 | có | ✓ 1 | ✗ 10 | ✗ 3 | ✗ 9 | ✗ 5 | ✓ 1 | ✗ 10 | ✗ 3 |
| test-c4-normal-mixed-r2 | C4 | 2 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 9 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c4-normal-mixed-r3 | C4 | 3 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 5 | ✗ 2 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c4-normal-mixed-r4 | C4 | 4 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 7 | ✗ 2 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c4-healthy-spike-r5 | C4 | 5 | có | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c6-normal-mixed-r2 | C6 | 2 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 3 | ✗ 8 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c6-normal-mixed-r3 | C6 | 3 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 3 | ✗ 7 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c6-normal-mixed-r4 | C6 | 4 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 3 | ✗ 9 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c6-healthy-spike-r5 | C6 | 5 | có | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 6 | ✗ 9 | ✓ 1 | ✓ 1 | ✓ 1 |

- Hạng `—`: không có ranking đánh giá được (miss end-to-end).
- Lần lặp 2–4 cùng kế hoạch phiên và lịch fault, chỉ khác seed; lần lặp 5 ở cao điểm healthy-spike (công bố trước điểm 14). Mô tả theo plan v0.4 tuần 20.
- Nguồn: rca/rq4-full/<phương pháp>.json: `runs[].end_to_end_top1_hit`, `runs[].predicted_rank`
<!-- /table:rca-per-run -->
