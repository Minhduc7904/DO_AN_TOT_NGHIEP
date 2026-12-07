<!-- table:e3-remaining -->
**E3 (mô tả): RCA engine so với base-manual-auto ở 4 điều kiện còn lại**

| Điều kiện | Cặp | b (engine đúng, manual sai) | c (manual đúng, engine sai) | Chênh lệch MRR (engine − manual) |
| --- | --- | --- | --- | --- |
| rq4-trace-keep50 | 16 | 1 | 0 | +0,047 [0,000; +0,141] |
| rq4-log-no-trace-id | 16 | 0 | 0 | 0,000 [0,000; 0,000] |
| rq4-drop-m | 16 | 0 | 2 | −0,062 [−0,125; 0,000] |
| rq4-drop-l | 16 | 0 | 0 | 0,000 [0,000; 0,000] |

- Không kiểm định (bản đăng ký mục 2.3). CI lấy từ `compare-rca` của code đã freeze chạy riêng vì `final-analysis.sh` không gọi cho các điều kiện này (sai lệch so với thủ tục; overview tuần 20). Chưa chạy thì ghi `chưa có`.
- Nguồn: Cặp, b, c: đếm từ `runs[].end_to_end_top1_hit` của rca/<điều kiện>/rca-engine.json và base-manual-auto.json; CI: compare/e3-remaining/<điều kiện>.json (`comparisons.<điều kiện>-base-manual-auto.mrr_difference`)
<!-- /table:e3-remaining -->
