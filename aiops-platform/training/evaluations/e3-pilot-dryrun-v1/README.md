# Chạy thử chuỗi E3 trên một run pilot (task-01 tuần 19)

| Trường | Nội dung |
| --- | --- |
| Mục đích | Kiểm code trước freeze: `degrade` → `analyze` (engine và baseline đã freeze) → `evaluate-detection --quality-reports` → `evaluate-rca` → `compare-variants`, `compare-family`. Không chấm, không chọn gì |
| Run | `pilot-c2-normal-mixed-s23-20261120t075709z` (split `pilot`, dữ liệu phát triển; `dropped_by_budget` = 0, quality `partial` chỉ vì `truncated_modality:traces`) |
| Lệnh | `scripts/e3_dryrun.sh <run> <thư mục làm việc> <load-dir>`; artifact trung gian ở ngoài repo, chỉ commit kết quả so sánh |
| Code | `3f67fc3` (`analysis_code_dirty` = false; lần chạy đầu ở `effba9f`, lần hai ở `6a65a1e`, cùng hạng và cùng delta); config `degradation.v1`, `detector-e1.v1`, `incident-e1.v1`, `rca-engine.v1`, `rca-e2.v1`, `rca-comparison.v1` |
| Ngày | 02/12/2026 |

Đây là **output E3 duy nhất đã được xem trước khi đăng ký giả thuyết E3** (task-04 phải công bố). Không chạy trên biến thể suy giảm của validation hay test.

## Kết quả (một run, chỉ để kiểm code)

| Điều kiện | Quality (artifact được phân tích) | Phát hiện | Engine | `base-manual-auto` (artifact mở) | SimpleRCA | BARO |
| --- | --- | --- | ---: | --- | ---: | ---: |
| `rq4-full` | `partial` | có, 70,6 s | 1 | 1 (3 trace + 2 metric) | 1 | 1 |
| `rq4-trace-keep50` | `partial` | có, 70,6 s | 1 | 1 (3 trace + 2 metric) | 1 | 1 |
| `rq4-trace-keep10` | `partial` | có, 70,6 s | 1 | 1 (3 trace + 2 metric) | 1 | 1 |
| `rq4-log-no-trace-id` | `partial` | có, 70,6 s | 1 | 1 (3 trace + 2 metric) | 1 | 1 |
| `rq4-drop-m` | `partial` | **không** | miss | miss | miss | miss |
| `rq4-drop-t` | `partial` | có, 70,6 s | 1 | 1 (fallback dashboard p95, 2 metric) | 1 | 1 |
| `rq4-drop-l` | `partial` | có, 70,6 s | 1 | 1 (3 trace + 2 metric) | 1 | 1 |

Số trong cột phương pháp là hạng của root cause (`course`). `compare-variants` cho mỗi phương pháp: họ `e3-telemetry` (6 điều kiện), delta Top-1 bằng 0 ở 5 điều kiện và −1 ở `rq4-drop-m` (`variant_status` `no_matched_incident`). `compare-family e3-engine-vs-manual`: 1 cặp mỗi giả thuyết, 0 cặp bất đồng (`counts_only` vì không phải split test).

## Quan sát cho bản đăng ký trước

- **`rq4-drop-m`:** không có metric thì detector `fused` không ra incident nào (`analyze` báo "Không có incident nào"), nên mọi phương pháp miss end-to-end. RCA artifact của điều kiện này không có `model`; lần chạy thử đầu cho thấy `compare-variants` dừng ở trường hợp này, đã sửa để chấp nhận (mọi run là miss) và ghi `method_verified` = false (commit `0cbe6c5`). Phát hiện phụ thuộc metric là hệ quả của `detector-e1.v1`, không sửa.
- **`base-manual-auto` không sụp khi thiếu trace ở C2:** ở `rq4-trace-keep10` vẫn còn đủ 3 trace chậm để mở; ở `rq4-drop-t` nó lùi về dashboard p95 (`fallback_dashboard`) và vẫn đúng `course` sau 2 truy vấn metric. C2 là case dễ (protocol mục 15.1), nên lợi thế của engine ở E3, nếu có, phải đến từ case khác (C3, C4, C6). Bản đăng ký trước ghi quan sát này; không đổi giả thuyết hay config theo nó.
- Ngoài `rq4-drop-m`, mọi phương pháp chạy được trên đủ 6 biến thể, không lỗi khi thiếu modality.
