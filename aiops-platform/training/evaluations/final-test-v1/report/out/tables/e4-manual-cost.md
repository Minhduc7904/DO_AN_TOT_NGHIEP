<!-- table:e4-manual-cost -->
**E4: số artifact base-manual-auto mở tới khi kết luận, theo case — trung vị (min–max)**

| Điều kiện | Case | Run có chi phí | Không có chi phí | Kết luận đúng | Kết luận sai | Artifact tới kết luận (đúng) | Artifact tới kết luận (sai) | Đúng ở artifact thứ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-full | C2 | 4 | 0 | 4 | 0 | 5,0 (5–5) | — | 3,0 (3–3) |
| rq4-full | C3 | 4 | 0 | 4 | 0 | 4,0 (3–5) | — | 3,0 (3–3) |
| rq4-full | C4 | 4 | 0 | 4 | 0 | 4,5 (4–5) | — | 3,0 (3–3) |
| rq4-full | C6 | 4 | 0 | 4 | 0 | 5,0 (5–5) | — | 3,0 (3–3) |
| rq4-trace-keep10 | C2 | 4 | 0 | 4 | 0 | 5,0 (5–5) | — | 3,0 (3–3) |
| rq4-trace-keep10 | C3 | 4 | 0 | 0 | 4 | — | 2,0 (2–2) | — |
| rq4-trace-keep10 | C4 | 3 | 1 | 3 | 0 | 2,0 (2–2) | — | 2,0 (2–2) |
| rq4-trace-keep10 | C6 | 4 | 0 | 4 | 0 | 5,0 (5–5) | — | 3,0 (3–3) |
| rq4-drop-t | C2 | 4 | 0 | 4 | 0 | 2,0 (2–2) | — | 2,0 (2–2) |
| rq4-drop-t | C3 | 4 | 0 | 0 | 4 | — | 2,0 (2–2) | — |
| rq4-drop-t | C4 | 3 | 1 | 3 | 0 | 2,0 (2–2) | — | 2,0 (2–2) |
| rq4-drop-t | C6 | 4 | 0 | 3 | 1 | 2,0 (2–2) | 2,0 (2–2) | 2,0 (2–2) |

- Không báo `t_base_seconds_*`: thời gian trong artifact đo lúc máy bận (README final-test-v1); thời gian E4 lấy từ benchmark task-05 tuần 20.
- Chỉ mô tả, không kiểm định (bản đăng ký mục 2.4).
- Không có chi phí: fault run không bị loại nhưng thiếu output, không có incident matched hoặc diagnostic_only (`summarize_cost` của harness RCA).
- Nguồn: rca/<điều kiện>/base-manual-auto.json: `summary.diagnosis_cost.<case>` (`runs`, `runs_without_cost`, `correct_runs`, `incorrect_runs`, `artifacts_to_conclusion_correct`, `artifacts_to_conclusion_incorrect`, `correct_at_artifact`)
<!-- /table:e4-manual-cost -->
