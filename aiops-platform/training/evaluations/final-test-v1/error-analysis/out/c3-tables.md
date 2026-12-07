<!-- c3-table:engine-full -->
**Engine ở `rq4-full`: cửa sổ vượt ngưỡng và thành phần điểm của `ai`, `ai-worker`**

| Run | Cửa sổ vượt ngưỡng hoặc im lặng: service, `top_key` → candidate nhận | `ai`: A, T, P, E, V | Điểm `ai` | `ai-worker`: A, T, P, E, V | Điểm `ai-worker` | Hạng `ai` |
| --- | --- | --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | 4 ở `ai-worker`, `edge.duration_p95@ai-worker\|ai-llm-provider` → `ai-worker` | A 0,00, T 1,00, P 0,80, E 1,00, V 0,40 | 0,600 | A 1,00, T 0,77, P 0,00, E 0,00, V 0,00 | 0,454 | 1 |
| test-c3-normal-mixed-r3 | 4 ở `ai-worker`, `edge.duration_p95@ai-worker\|ai-llm-provider` → `ai-worker` | A 0,00, T 1,00, P 0,80, E 1,00, V 0,47 | 0,607 | A 1,00, T 1,00, P 0,00, E 0,00, V 0,00 | 0,500 | 1 |
| test-c3-normal-mixed-r4 | 4 ở `ai-worker`, `edge.duration_p95@ai-worker\|ai-llm-provider` → `ai-worker` | A 0,00, T 1,00, P 0,80, E 1,00, V 0,53 | 0,614 | A 1,00, T 1,00, P 0,00, E 0,00, V 0,00 | 0,500 | 1 |
| test-c3-healthy-spike-r5 | 4 ở `ai-worker`, `edge.duration_p95@ai-worker\|ai-llm-provider` → `ai-worker` | A 0,00, T 1,00, P 0,80, E 1,00, V 0,47 | 0,607 | A 1,00, T 1,00, P 0,00, E 0,00, V 0,00 | 0,500 | 1 |
| validation C3 | 4 ở `ai-worker`, `edge.duration_p95@ai-worker\|ai-llm-provider` → `ai-worker` | A 0,00, T 1,00, P 0,80, E 1,00, V 0,40 | 0,600 | A 1,00, T 1,00, P 0,00, E 0,00, V 0,00 | 0,500 | 1 |

- Điểm = 0,3·A + 0,2·T + 0,2·P + 0,2·E + 0,1·V (cờ của `rca-engine.v1`); thành phần làm tròn 2 chữ số, điểm 3 chữ số.
- Nguồn: `error-analysis/out/<đích>/<run>/rca-engine/<incident>.json` (`windows`, `components`, `combined_scores`, `order`); validation: run `validation-c3-normal-mixed-s2001-20261123t193231z`.
<!-- /c3-table:engine-full -->

<!-- c3-table:ai-evidence -->
**Evidence của `ai` ở `rq4-full` (kho evidence trước khi chọn)**

| Slot | Metric vượt ngưỡng quy về `ai` (khóa, bên báo, z) | Nhóm trace quy về `ai` | Support theo modality | Mechanism, dependency |
| --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | `edge.duration_p95@ai-worker\|ai-llm-provider` (bên báo `ai-worker`, z 999,5); `edge.duration_p95@ai-worker\|ai-postgres` (bên báo `ai-worker`, z 3,5) | span client của `ai-worker` tới `ai-llm-provider`: 1 trace | metrics 1,00, traces 0,20, logs 0,00 | `dependency_latency`, `ai-llm-provider` |
| test-c3-normal-mixed-r3 | `edge.duration_p95@ai-worker\|ai-llm-provider` (bên báo `ai-worker`, z 999,5) | span client của `ai-worker` tới `ai-llm-provider`: 2 trace | metrics 1,00, traces 0,40, logs 0,00 | `dependency_latency`, `ai-llm-provider` |
| test-c3-normal-mixed-r4 | `edge.duration_p95@ai-worker\|ai-llm-provider` (bên báo `ai-worker`, z 999,5) | span client của `ai-worker` tới `ai-llm-provider`: 3 trace | metrics 1,00, traces 0,60, logs 0,00 | `dependency_latency`, `ai-llm-provider` |
| test-c3-healthy-spike-r5 | `edge.duration_p95@ai-worker\|ai-llm-provider` (bên báo `ai-worker`, z 999,5) | span client của `ai-worker` tới `ai-llm-provider`: 2 trace | metrics 1,00, traces 0,40, logs 0,00 | `dependency_latency`, `ai-llm-provider` |

- Không có nhóm log nào quy về `ai` ở 4 run.
- Nguồn: `evidence_pool`, `evidence` của `error-analysis/out/rq4-full/<run>/rca-engine/<incident>.json`.
<!-- /c3-table:ai-evidence -->

<!-- c3-table:engine-variants -->
**Engine theo đích: P và V của `ai`, điểm `ai` so với `ai-worker`, hạng `ai`**

| Đích | `test-c3-normal-mixed-r2` | `test-c3-normal-mixed-r3` | `test-c3-normal-mixed-r4` | `test-c3-healthy-spike-r5` |
| --- | --- | --- | --- | --- |
| `rq4-full` | P 0,80 (mũi tên async); V 0,40; 0,600 so với 0,454; hạng 1 | P 0,80 (mũi tên async); V 0,47; 0,607 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,53; 0,614 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,47; 0,607 so với 0,500; hạng 1 |
| `e5-no-graph` | P 0,00 (ablation: graph tắt); V 0,40; 0,440 so với 0,454; hạng 2 | P 0,00 (ablation: graph tắt); V 0,47; 0,447 so với 0,500; hạng 2 | P 0,00 (ablation: graph tắt); V 0,53; 0,454 so với 0,500; hạng 2 | P 0,00 (ablation: graph tắt); V 0,47; 0,447 so với 0,500; hạng 2 |
| `e5-evidence-m` | P 0,00 (ablation modality: không có trace để dựng graph); V 0,33; 0,434 so với 0,454; hạng 2 | P 0,00 (ablation modality: không có trace để dựng graph); V 0,33; 0,434 so với 0,500; hạng 2 | P 0,00 (ablation modality: không có trace để dựng graph); V 0,33; 0,434 so với 0,500; hạng 2 | P 0,00 (ablation modality: không có trace để dựng graph); V 0,33; 0,434 so với 0,500; hạng 2 |
| `e5-evidence-mt` | P 0,80 (mũi tên async); V 0,40; 0,600 so với 0,454; hạng 1 | P 0,80 (mũi tên async); V 0,47; 0,607 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,53; 0,614 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,47; 0,607 so với 0,500; hạng 1 |
| `rq4-trace-keep50` | P 0,30 (mũi tên shared-resource); V 0,33; 0,494 so với 0,454; hạng 1 | P 0,80 (mũi tên async); V 0,33; 0,594 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,40; 0,600 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,40; 0,600 so với 0,500; hạng 1 |
| `rq4-trace-keep10` | P 0,30 (mũi tên shared-resource); V 0,33; 0,494 so với 0,454; hạng 1 | P 0,30 (mũi tên shared-resource); V 0,33; 0,494 so với 0,500; hạng 2 | P 0,30 (mũi tên shared-resource); V 0,33; 0,494 so với 0,500; hạng 2 | P 0,30 (mũi tên shared-resource); V 0,33; 0,494 so với 0,500; hạng 2 |
| `rq4-drop-t` | P không (không có graph); V 0,33; 0,434 so với 0,454; hạng 2 | P không (không có graph); V 0,33; 0,434 so với 0,500; hạng 2 | P không (không có graph); V 0,33; 0,434 so với 0,500; hạng 2 | P không (không có graph); V 0,33; 0,434 so với 0,500; hạng 2 |

- Ở từng run, giữa các đích: A(`ai`) luôn dưới 0,01; T, E của `ai` và A, T, E của `ai-worker` không đổi; P(`ai-worker`) bằng 0 hoặc không tính được (script kiểm; giá trị ở bảng trước). Chỉ ghi phần đổi. P = 0 hoặc không tính được thì góp 0.
- `e5-evidence-mt`: bỏ log khỏi evidence, giữ metric và trace.
- Ở `rq4-trace-keep10` và `rq4-drop-t`, `test-c3-normal-mixed-r4` có incident matched khác `rq4-full` (incident của artifact suy giảm).
- Nguồn: `error-analysis/out/<đích>/<run>/rca-engine/<incident>.json`.
<!-- /c3-table:engine-variants -->

<!-- c3-table:async-edge -->
**Cạnh async `ai → ai-worker` trong graph engine dựng cho incident matched**

| Điều kiện | `test-c3-normal-mixed-r2` | `test-c3-normal-mixed-r3` | `test-c3-normal-mixed-r4` | `test-c3-healthy-spike-r5` |
| --- | --- | --- | --- | --- |
| `rq4-full` | 1 trace | 2 trace | 3 trace | 3 trace |
| `rq4-trace-keep50` | không có | 1 trace | 1 trace | 2 trace |
| `rq4-trace-keep10` | không có | không có | không có | không có |

- Graph dựng từ span trong 600 s trước `detected_at`; `trace_calls` là số trace quan sát được cạnh. `explaining_arcs` chỉ dùng cạnh async đã quan sát; không có cạnh thì đường giải thích dùng cạnh thiết kế shared-resource `ai ↔ ai-worker` (prior 0,3).
- Nguồn: `graph_edges` (`observed`, `trace_calls`) của `error-analysis/out/<điều kiện>/<run>/rca-engine/<incident>.json`.
<!-- /c3-table:async-edge -->

<!-- c3-table:manual -->
**`base-manual-auto` theo điều kiện: trace đã đọc, phiếu và hạng**

| Điều kiện | `test-c3-normal-mixed-r2` | `test-c3-normal-mixed-r3` | `test-c3-normal-mixed-r4` | `test-c3-healthy-spike-r5` |
| --- | --- | --- | --- | --- |
| `rq4-full` | 1 trace lỗi/chậm, đọc 1, phiếu `ai` 1; hạng 1 `ai`; hạng `ai` 1 | 2 trace lỗi/chậm, đọc 2, phiếu `ai` 2; hạng 1 `ai`; hạng `ai` 1 | 3 trace lỗi/chậm, đọc 3, phiếu `ai` 3; hạng 1 `ai`; hạng `ai` 1 | 2 trace lỗi/chậm, đọc 2, phiếu `ai` 2; hạng 1 `ai`; hạng `ai` 1 |
| `rq4-trace-keep50` | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,020); hạng 1 `identity`; hạng `ai` 4 | 1 trace lỗi/chậm, đọc 1, phiếu `ai` 1; hạng 1 `ai`; hạng `ai` 1 | 1 trace lỗi/chậm, đọc 1, phiếu `ai` 1; hạng 1 `ai`; hạng `ai` 1 | 1 trace lỗi/chậm, đọc 1, phiếu `ai` 1; hạng 1 `ai`; hạng `ai` 1 |
| `rq4-trace-keep10` | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,020); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,019); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,019); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,005); hạng 1 `identity`; hạng `ai` 4 |
| `rq4-drop-t` | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,020); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,019); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,019); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,005); hạng 1 `identity`; hạng `ai` 4 |

- Mọi trace đã đọc có span kết luận là span CLIENT của `ai-worker` tới `ai-llm-provider` (dài 32,6–34,8 s), phiếu cho `ai` theo owner-map (script kiểm).
- Nguồn: `examined_traces`, `votes`, `fallback`, `dashboard_metric` của `error-analysis/out/<điều kiện>/<run>/base-manual-auto/<incident>.json`; hạng: `runs[].candidate_ranking`, `.predicted_rank` của `rca/<điều kiện>/base-manual-auto.json`.
<!-- /c3-table:manual -->

<!-- c3-table:delay -->
**Dòng thời gian phát hiện C3 (giây tính từ `fault_start`, tới `detected_at`)**

| Run | Seed; `fault_start` sau `workload_start` | Job AI đầu tiên của run: giây sau `workload_start` (phiên) | Độ trễ | Job AI tạo tới `detected_at` (`POST …/ai-jobs`) | Lời gọi `ai-llm-provider`: bắt đầu–kết thúc (trace) | Cửa sổ `ai-worker` vượt ngưỡng với khóa của incident (bắt đầu) | Cửa sổ đầu của chuỗi mở incident |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | 3001; 1080 | 1121 (instructors-2) | 149,1 | 41, 126 | 41–74 (f22c); 74–107 (f22c); 126–161 (5871) | 64, 79, 94, 109, 139 | 64 |
| test-c3-normal-mixed-r3 | 3002; 1080 | 1233 (instructors-10) | 264,9 | 153, 224 | 154–187 (bf5c); 187–219 (bf5c); 224–259 (229b) | 180, 195, 210, 225, 255 | 180 |
| test-c3-normal-mixed-r4 | 3003; 1080 | 1400 (instructors-11) | 434,4 | 320, 356, 387 | 321–354 (895d); 356–389 (e6e0); 387–422 (8218); 389–422 (e6e0) | 349, 364, 379, 394, 409, 424 | 349 |
| test-c3-healthy-spike-r5 | 3004; 1200 | 1364 (instructors-16) | 454,5 | 164, 341, 382 | 164–197 (094f); 341–374 (7527); 383–417 (0f0f); 417–450 (0f0f) | 189, 204, 354, 369, 399, 414, 444 | 354 |
| validation-c3 | 2001; 1080 | 1512 (instructors-11) | 736,5 | 432, 627 | 432–465 (f00f); 627–660 (69c0); 660–695 (69c0) | 457, 472, 652, 667, 682, 697 | 652 |

- Khóa: `edge.duration_p95@ai-worker|ai-llm-provider`. Incident mở khi chuỗi của khóa có 4 cửa sổ vượt, hai cửa sổ liên tiếp của chuỗi kết thúc cách nhau không quá 120 s (`persistence_windows`, `max_chain_gap_seconds` của `incident-e1-v1`); `detected_at` = cuối cửa sổ thứ 4 + 10 s.
- Lời gọi cùng trace là cùng một job. Độ trễ của 4 run test trùng `detection_delay_seconds` của `rca/rq4-full/detection.json` (script kiểm).
- Nguồn: `error-analysis/out/c3-detection-delay.json` (`c3_delay.py`).
<!-- /c3-table:delay -->

<!-- c3-table:simplerca -->
**SimpleRCA ở `rq4-full`: số cảnh báo theo service**

| Slot | Hạng `ai` | Top-3 (số cảnh báo) | Cảnh báo của `ai` | Tín hiệu cảnh báo của hạng 1 | Số service có cảnh báo |
| --- | --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | 6 | `media` 8, `media-worker` 7, `course` 6 | 4 | call_count, cpu_usage, downstream_latency_p95, duration_mean, duration_p95, duration_p99, memory_usage, request_rate | 10 |
| test-c3-normal-mixed-r3 | 7 | `media` 8, `ai-worker` 7, `course` 5 | 4 | call_count, cpu_usage, duration_p95, duration_p99, latency_p95, latency_p99, memory_usage, request_rate | 10 |
| test-c3-normal-mixed-r4 | 1 | `ai` 10, `course` 8, `ai-worker` 7 | 10 | call_count, cpu_usage, downstream_latency_p95, duration_mean, duration_p95, duration_p99, latency_p50, latency_p95, latency_p99, request_rate | 7 |
| test-c3-healthy-spike-r5 | 9 | `course` 9, `media` 6, `ai-worker` 6 | 2 | call_count, cpu_usage, duration_mean, duration_p95, duration_p99, latency_p95, latency_p99, memory_usage, request_rate | 10 |

- Điểm SimpleRCA của service là số cảnh báo (một cảnh báo mỗi metric của service). Mọi cảnh báo ở 4 run là metric: luật p95 span vào và luật log không cảnh báo service nào. `ai-worker` không có p95 span vào ở cả đoạn tham chiếu lẫn cửa sổ phân tích (cần ít nhất `min_trace_spans` = 5 span SERVER/CONSUMER mỗi đoạn), và không service nào có log khớp từ khóa (script kiểm).
- Nguồn: `alerts`, `entry_span_p95_ms`, `error_log_counts` của `error-analysis/out/rq4-full/<run>/simplerca/<incident>.json`; hạng: `rca/rq4-full/simplerca.json`.
<!-- /c3-table:simplerca -->

<!-- c3-table:baro -->
**BARO ở `rq4-full`: cột metric có điểm cao nhất**

| Slot | Hạng `ai` | 3 cột điểm cao nhất | Cột cao nhất của `ai` | Cột cao nhất của `ai-worker` | Cột có `ai-llm-provider` |
| --- | --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | 1 | `ai_cpu` 66,6; `media-worker_cpu` 55,9; `ai-worker_cpu` 13,0 | `ai_cpu` 66,6 | `ai-worker_cpu` 13,0 | không |
| test-c3-normal-mixed-r3 | 1 | `ai_cpu` 39,7; `ai-worker_cpu` 11,8; `media-worker_cpu` 8,8 | `ai_cpu` 39,7 | `ai-worker_cpu` 11,8 | không |
| test-c3-normal-mixed-r4 | 3 | `ai-worker_cpu` 37,5; `identity_latency` 26,9; `ai_cpu` 16,9 | `ai_cpu` 16,9 | `ai-worker_cpu` 37,5 | không |
| test-c3-healthy-spike-r5 | 5 | `ai-worker_cpu` 10,9; `identity_latency` 5,7; `notification_cpu` 5,2 | `ai_latency` 4,9 | `ai-worker_cpu` 10,9 | `ai-worker_dep-workload@ai-llm-provider` 0,2 |

- Điểm service của BARO là điểm cao nhất trong các cột của service.
- Nguồn: `metric_scores` của `error-analysis/out/rq4-full/<run>/baro/<incident>.json`; hạng: `rca/rq4-full/baro.json`.
<!-- /c3-table:baro -->

