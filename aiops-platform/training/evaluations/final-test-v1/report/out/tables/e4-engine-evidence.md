<!-- table:e4-engine-evidence -->
**E4: số evidence engine trả sẵn ở hạng 1 (incident matched) theo case, trung vị (min–max)**

| Case | Run có incident matched | Engine đúng Top-1 | Engine sai Top-1 | Không đếm |
| --- | --- | --- | --- | --- |
| C2 | 4 | 4 run: 5,0 (5–5) | 0 run: — | 0 không matched; 0 không eligible |
| C3 | 4 | 4 run: 2,0 (2–3) | 0 run: — | 0 không matched; 0 không eligible |
| C4 | 4 | 4 run: 5,0 (5–5) | 0 run: — | 0 không matched; 0 không eligible |
| C6 | 4 | 4 run: 5,0 (5–5) | 0 run: — | 0 không matched; 0 không eligible |

- Đếm `ranking[0].evidence`, không dùng `evidence_count` của artifact (bản đăng ký mục 11). Không báo `T_engine_seconds` (đo lúc máy bận).
- Nguồn: compare/e4-engine.json: `runs[].evidence_top1`, `not_counted`; đúng/sai: rca/rq4-full/rca-engine.json `runs[].end_to_end_top1_hit`
<!-- /table:e4-engine-evidence -->
