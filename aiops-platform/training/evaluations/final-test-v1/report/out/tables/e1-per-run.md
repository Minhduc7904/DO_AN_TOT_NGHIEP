<!-- table:e1-per-run -->
**E1 theo run: fault run ghi ✓/✗ phát hiện kèm độ trễ (giây); run khỏe ghi số báo động giả**

| Slot | Case | Lần lặp | Cao điểm | fused | static | robust_z | iforest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | C2 | 2 | không | ✓ 66,2 | ✓ 81,2 | ✓ 66,2 | ✓ 66,2 |
| test-c2-normal-mixed-r3 | C2 | 3 | không | ✓ 79,2 | ✓ 79,2 | ✓ 79,2 | ✓ 79,2 |
| test-c2-normal-mixed-r4 | C2 | 4 | không | ✓ 75,1 | ✓ 75,1 | ✓ 75,1 | ✓ 75,1 |
| test-c2-healthy-spike-r5 | C2 | 5 | có | ✓ 81,6 | ✓ 81,6 | ✓ 81,6 | ✓ 81,6 |
| test-c3-normal-mixed-r2 | C3 | 2 | không | ✓ 149,1 | ✓ 149,1 | ✓ 149,1 | ✓ 149,1 |
| test-c3-normal-mixed-r3 | C3 | 3 | không | ✓ 264,9 | ✓ 264,9 | ✓ 264,9 | ✓ 264,9 |
| test-c3-normal-mixed-r4 | C3 | 4 | không | ✓ 434,4 | ✓ 434,4 | ✓ 434,4 | ✓ 404,4 |
| test-c3-healthy-spike-r5 | C3 | 5 | có | ✓ 454,5 | ✓ 454,5 | ✓ 454,5 | ✓ 454,5 |
| test-c4-normal-mixed-r2 | C4 | 2 | không | ✓ 88,9 | ✓ 208,9 | ✓ 88,9 | ✓ 88,9 |
| test-c4-normal-mixed-r3 | C4 | 3 | không | ✓ 148,6 | ✓ 148,6 | ✓ 148,6 | ✓ 148,6 |
| test-c4-normal-mixed-r4 | C4 | 4 | không | ✓ 158,6 | ✓ 188,6 | ✓ 158,6 | ✓ 158,6 |
| test-c4-healthy-spike-r5 | C4 | 5 | có | ✓ 82,1 | ✓ 97,1 | ✓ 82,1 | ✓ 97,1 |
| test-c6-normal-mixed-r2 | C6 | 2 | không | ✓ 67,4 | ✓ 82,4 | ✓ 67,4 | ✓ 82,4 |
| test-c6-normal-mixed-r3 | C6 | 3 | không | ✓ 64,6 | ✓ 79,6 | ✓ 64,6 | ✓ 79,6 |
| test-c6-normal-mixed-r4 | C6 | 4 | không | ✓ 67,5 | ✓ 67,5 | ✓ 67,5 | ✓ 82,5 |
| test-c6-healthy-spike-r5 | C6 | 5 | có | ✓ 62,4 | ✓ 77,4 | ✓ 62,4 | ✓ 77,4 |
| test-healthy-healthy-spike-1 | khỏe (healthy-spike) | 0 | không | 0 | 0 | 0 | 0 |
| test-healthy-healthy-spike-2 | khỏe (healthy-spike) | 0 | không | 0 | 0 | 0 | 0 |
| test-healthy-healthy-spike-3 | khỏe (healthy-spike) | 0 | không | 0 | 0 | 0 | 0 |
| test-healthy-normal-mixed-1 | khỏe (normal-mixed) | 0 | không | 0 | 0 | 0 | 0 |
| test-healthy-normal-mixed-2 | khỏe (normal-mixed) | 0 | không | 0 | 0 | 0 | 0 |
| test-healthy-normal-mixed-3 | khỏe (normal-mixed) | 0 | không | 0 | 0 | 0 | 0 |

- Lần lặp 2–4 của normal-mixed cùng kế hoạch phiên và lịch fault, chỉ khác seed; lần lặp 5 ở cao điểm healthy-spike (công bố trước điểm 14). Mô tả theo plan v0.4 tuần 20.
- Run không eligible ghi `bị loại` kèm lý do, không chấm.
- Nguồn: e1/<detector>.json: `runs[].detected`, `.detection_delay_seconds`, `.false_alarms`, `.inclusion_status`, `.exclusion_reasons`
<!-- /table:e1-per-run -->
