<!-- table:e4-engine-evidence -->
**E4: số evidence engine trả sẵn ở hạng 1 (incident matched) theo case, trung vị (min–max)**

| Case | Run eligible | Engine đúng Top-1 | Engine sai Top-1 | Không có ranking | Không có incident matched | Không eligible |
| --- | --- | --- | --- | --- | --- | --- |
| C2 | 4 | 4 run: 5,0 (5–5) | 0 run: — | 0 | 0 | 0 |
| C3 | 4 | 4 run: 2,0 (2–3) | 0 run: — | 0 | 0 | 0 |
| C4 | 4 | 4 run: 5,0 (5–5) | 0 run: — | 0 | 0 | 0 |
| C6 | 4 | 4 run: 5,0 (5–5) | 0 run: — | 0 | 0 | 0 |

- Đếm `ranking[0].evidence`, không dùng `evidence_count` của artifact (bản đăng ký mục 11). Không báo `T_engine_seconds` (đo lúc máy bận).
- Không có ranking: incident matched nhưng engine trả insufficient_evidence hoặc không có output (script E4 ghi 0 evidence); tách riêng, không tính vào đúng/sai.
- Nguồn: compare/e4-engine.json: `runs[].evidence_top1`, `.incident_id`, `not_counted`; kết quả: rca/rq4-full/rca-engine.json `runs[].end_to_end_top1_hit`, `.ranking_produced`, `.verdict`
<!-- /table:e4-engine-evidence -->
