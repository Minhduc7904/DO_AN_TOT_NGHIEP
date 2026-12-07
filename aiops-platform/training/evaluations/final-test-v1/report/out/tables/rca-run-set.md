<!-- table:rca-run-set -->
**RCA: tập run và mẫu số phía phát hiện theo điều kiện (detection artifact của tập run RCA)**

| Điều kiện | Slot | Run eligible | Loại theo lý do | Run bị thay | K | R theo case |
| --- | --- | --- | --- | --- | --- | --- |
| rq4-full | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-trace-keep50 | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-trace-keep10 | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-log-no-trace-id | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-drop-m | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-drop-t | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-drop-l | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| e5-detector-robust-z | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |

- Nguồn: Tập run: sanity/rca-runs.txt (16 run, phải trùng `runs[].run_id` của rca-engine.json mọi điều kiện và của detection.json); rca/<điều kiện>/detection.json: `summary.n_slots`, `summary.eligible_run_ids`, `summary.excluded_by_reason`, `summary.replaced_runs`, `summary.K`, `summary.R`
<!-- /table:rca-run-set -->
