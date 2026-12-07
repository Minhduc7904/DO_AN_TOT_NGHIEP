**Thời gian E4 mỗi incident matched (giây; trung vị 3 lần lặp của mỗi incident)**

| Đại lượng | Nhóm | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- | --- |
| `T_engine` (RCA engine) | mọi incident | 0 | không | không | không | không |
| `T_engine` (RCA engine) | kết luận đúng | 0 | không | không | không | không |
| `T_engine` (RCA engine) | kết luận sai | 0 | không | không | không | không |
| `T_base` (base-manual-auto) | mọi incident | 0 | không | không | không | không |
| `T_base` (base-manual-auto) | kết luận đúng | 0 | không | không | không | không |
| `T_base` (base-manual-auto) | kết luận sai | 0 | không | không | không | không |

- 16 incident matched của tập run RCA (`matched_incident_id` trong `rca/rq4-full/rca-engine.json`), mỗi incident 3 lần lặp.
- Đúng/sai lấy từ artifact đã freeze: `end_to_end_top1_hit` (engine), `diagnosis_cost.conclusion_correct` (base-manual-auto). Cả hai đúng 16/16 nên nhóm sai rỗng.
- Không quy đổi thành thời gian của người (bản đăng ký mục 2.4). Giá trị từng lần lặp ở `e4.<phương pháp>.per_incident` của `summary/summary.json`.
