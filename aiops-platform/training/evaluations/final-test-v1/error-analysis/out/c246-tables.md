<!-- c246-table:c4r2-incidents -->
**`test-c4-normal-mixed-r2`: incident `fused` theo điều kiện (giây tính từ `fault_start`)**

| Điều kiện | Incident: nhãn, `detected_at`, khóa đầu; các đợt gộp vào incident |
| --- | --- |
| `rq4-full` | tp: phát hiện 89, khóa đầu `edge.duration_p95@media\|media-minio`; đợt (mở lúc): `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |
| `rq4-trace-keep50` | tp: phát hiện 89, khóa đầu `edge.duration_p95@media\|media-minio`; đợt (mở lúc): `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |
| `rq4-trace-keep10` | fp_before_fault: phát hiện −211, khóa đầu `edge.duration_p95@gateway\|gateway-identity`; đợt (mở lúc): `gateway` −211, `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |
| `rq4-log-no-trace-id` | tp: phát hiện 89, khóa đầu `edge.duration_p95@media\|media-minio`; đợt (mở lúc): `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |
| `rq4-drop-m` | không có incident |
| `rq4-drop-t` | fp_before_fault: phát hiện −226, khóa đầu `edge.duration_p95@gateway\|gateway-identity`; đợt (mở lúc): `gateway` −226, `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |
| `rq4-drop-l` | fp_before_fault: phát hiện −226, khóa đầu `edge.duration_p95@gateway\|gateway-identity`; đợt (mở lúc): `gateway` −226, `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |

- Nhãn của `rca/<điều kiện>/detection.json`: `tp`; `fp_before_fault` là incident có `detected_at` trước `fault_start`.
- Nguồn: `error-analysis/out/degradation-detector.json` (`incidents`).
<!-- /c246-table:c4r2-incidents -->

<!-- c246-table:c4r2-gateway -->
**`test-c4-normal-mixed-r2`: cửa sổ `gateway` trước fault, điểm `fused` (metric/trace/log)**

| Cửa sổ (giây từ `fault_start`) | `rq4-full` | `rq4-trace-keep10` | `rq4-drop-t` | `rq4-drop-l` |
| --- | --- | --- | --- | --- |
| −356 | 0,35 (1,05/0,00/0,00) | 0,35 (1,05/0,00/0,00) | 0,53 (1,05/không/0,00) | 0,53 (1,05/0,00/không) |
| −341 | 0,62 (1,85/0,00/0,00) | 0,93 (1,85/không/0,00) | 0,93 (1,85/không/0,00) | 0,93 (1,85/0,00/không) |
| −326 | 0,64 (1,93/0,00/0,00) | 0,64 (1,93/0,00/0,00) | 0,96 (1,93/không/0,00) | 0,96 (1,93/0,00/không) |
| −311 | 1,42 (4,25/0,00/0,00) | 1,42 (4,25/0,00/0,00) | 2,12 (4,25/không/0,00) **vượt** | 2,12 (4,25/0,00/không) **vượt** |
| −296 | 1,25 (3,75/0,00/0,00) | 1,88 (3,75/không/0,00) **vượt** | 1,88 (3,75/không/0,00) **vượt** | 1,88 (3,75/0,00/không) **vượt** |
| −281 | 1,33 (4,00/0,00/0,00) | 2,00 (4,00/không/0,00) **vượt** | 2,00 (4,00/không/0,00) **vượt** | 2,00 (4,00/0,00/không) **vượt** |
| −266 | 1,62 (4,85/0,00/0,00) | 2,42 (4,85/không/0,00) **vượt** | 2,42 (4,85/không/0,00) **vượt** | 2,42 (4,85/0,00/không) **vượt** |
| −251 | 1,42 (4,25/0,00/0,00) | 2,12 (4,25/không/0,00) **vượt** | 2,12 (4,25/không/0,00) **vượt** | 2,12 (4,25/0,00/không) **vượt** |
| −236 | 0,21 (0,63/0,00/0,00) | 0,31 (0,63/không/0,00) | 0,31 (0,63/không/0,00) | 0,31 (0,63/0,00/không) |
| −221 | 0,25 (0,75/0,00/0,00) | 0,25 (0,75/0,00/0,00) | 0,37 (0,75/không/0,00) | 0,37 (0,75/0,00/không) |
| −206 | 0,49 (1,48/0,00/0,00) | 0,49 (1,48/0,00/0,00) | 0,74 (1,48/không/0,00) | 0,74 (1,48/0,00/không) |
| −191 | 0,49 (1,48/0,00/0,00) | 0,49 (1,48/0,00/0,00) | 0,74 (1,48/không/0,00) | 0,74 (1,48/0,00/không) |

- Ngưỡng `fused` 1,769. Điểm `fused` = trung bình có trọng số bằng nhau của điểm các modality có dữ liệu (`Fused.score`); `không` là modality không có dữ liệu trong cửa sổ.
- Nguồn: `gateway_prefault` của `error-analysis/out/degradation-detector.json`.
<!-- /c246-table:c4r2-gateway -->

<!-- c246-table:prefault-fp -->
**Incident mở trước fault ở các điều kiện suy giảm**

| Run | Điều kiện | Đợt đầu: service, khóa | Điểm `fused` lớn nhất của service trong 150 s tới lúc mở: `rq4-full` → điều kiện | Đợt đầu: mở–kết thúc (giây) | Đợt đầu tiên sau `fault_start` mở lúc | Khoảng cách | Kết quả |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | `rq4-drop-t` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,62 → 2,42 (5 cửa sổ vượt) | −226–−166 | 149 | 315 | tách, fault vẫn TP |
| test-c3-normal-mixed-r2 | `rq4-drop-l` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,62 → 2,42 (5 cửa sổ vượt) | −226–−166 | 149 | 315 | tách, fault vẫn TP |
| test-c4-normal-mixed-r2 | `rq4-trace-keep10` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,62 → 2,42 (4 cửa sổ vượt) | −211–−166 | 89 | 255 | gộp (merge_gap, cửa sổ tương quan), fault thành FN |
| test-c4-normal-mixed-r2 | `rq4-drop-t` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,62 → 2,42 (5 cửa sổ vượt) | −226–−166 | 89 | 255 | gộp (merge_gap), fault thành FN |
| test-c4-normal-mixed-r2 | `rq4-drop-l` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,62 → 2,42 (5 cửa sổ vượt) | −226–−166 | 89 | 255 | gộp (merge_gap), fault thành FN |
| test-c4-normal-mixed-r4 | `rq4-drop-t` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,46 → 2,19 (4 cửa sổ vượt) | −216–−171 | 159 | 330 | tách, fault vẫn TP |
| test-c4-normal-mixed-r4 | `rq4-drop-l` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,46 → 2,19 (4 cửa sổ vượt) | −216–−171 | 159 | 330 | tách, fault vẫn TP |
| test-c3-healthy-spike-r5 | `rq4-trace-keep10` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −611–−566 | 454 | 1020 | tách, fault vẫn TP |
| test-c3-healthy-spike-r5 | `rq4-drop-t` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −611–−566 | 454 | 1020 | tách, fault vẫn TP |
| test-c3-healthy-spike-r5 | `rq4-drop-l` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −611–−566 | 454 | 1020 | tách, fault vẫn TP |
| test-c4-healthy-spike-r5 | `rq4-trace-keep10` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −938–−893 | 82 | 975 | tách, fault vẫn TP |
| test-c4-healthy-spike-r5 | `rq4-drop-t` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −938–−893 | 82 | 975 | tách, fault vẫn TP |
| test-c4-healthy-spike-r5 | `rq4-drop-l` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −938–−893 | 82 | 975 | tách, fault vẫn TP |

- `correlate` gộp một đợt vào incident trước nếu incident còn mở, hoặc đợt mở không quá `merge_gap_seconds` (300 s) sau lúc kết thúc muộn nhất của incident, hoặc không quá `correlation_window_seconds` (300 s) sau `detected_at` của incident. Script kiểm cột Kết quả khớp luật này, kiểm ở `rq4-full` không cửa sổ nào của service đó vượt trong cùng khoảng, và kiểm số incident trước fault của mỗi điều kiện bằng FP tăng so với `rq4-full` (`summary.pooled.fp` của `rca/<điều kiện>/detection.json`).
- Nguồn: `incidents`, `prefault_windows` của `error-analysis/out/degradation-detector.json`.
<!-- /c246-table:prefault-fp -->

<!-- c246-table:dropm-detection -->
**Cửa sổ `fused` trong khoảng fault: `rq4-full` so với `rq4-drop-m`**

| Run | `rq4-full`: cửa sổ vượt, im lặng; điểm lớn nhất; khóa chính thường gặp | `rq4-drop-m`: như cột trước | Incident matched ở `rq4-drop-m` |
| --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | 86 vượt, 0 im lặng; max 77,40; `service.latency_p95@course` 40, `edge.duration_p95@gateway\|gateway-course` 40 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c2-normal-mixed-r3 | 87 vượt, 0 im lặng; max 76,91; `service.latency_p95@course` 40, `edge.duration_p95@gateway\|gateway-course` 40 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c2-normal-mixed-r4 | 88 vượt, 0 im lặng; max 77,66; `service.latency_p95@course` 40, `edge.duration_p95@gateway\|gateway-course` 40 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c2-healthy-spike-r5 | 82 vượt, 0 im lặng; max 927,25; `edge.duration_p95@course\|course-postgres` 38, `service.log_error_rate@gateway` 32 | 81 vượt, 0 im lặng; max 907,42; `service.log_error_rate@course` 40, `service.log_error_rate@gateway` 40 | có |
| test-c3-normal-mixed-r2 | 17 vượt, 0 im lặng; max 499,76; `edge.duration_p95@ai-worker\|ai-llm-provider` 17 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c3-normal-mixed-r3 | 24 vượt, 0 im lặng; max 499,76; `edge.duration_p95@ai-worker\|ai-llm-provider` 24 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c3-normal-mixed-r4 | 17 vượt, 0 im lặng; max 499,76; `edge.duration_p95@ai-worker\|ai-llm-provider` 16, `edge.duration_p95@ai-worker\|ai-postgres` 1 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c3-healthy-spike-r5 | 14 vượt, 0 im lặng; max 499,76; `edge.duration_p95@ai-worker\|ai-llm-provider` 14 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c4-normal-mixed-r2 | 101 vượt, 0 im lặng; max 101,39; `edge.duration_p95@gateway\|gateway-media` 35, `service.latency_p95@media` 34 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c4-normal-mixed-r3 | 66 vượt, 0 im lặng; max 75,10; `edge.duration_p95@gateway\|gateway-media` 21, `service.latency_p95@media` 21 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c4-normal-mixed-r4 | 69 vượt, 0 im lặng; max 112,64; `service.latency_p95@media` 24, `edge.duration_p95@gateway\|gateway-media` 23 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c4-healthy-spike-r5 | 97 vượt, 0 im lặng; max 108,89; `edge.duration_p95@gateway\|gateway-media` 32, `service.latency_p95@media` 30 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c6-normal-mixed-r2 | 42 vượt, 19 im lặng; max 426,69; `telemetry_silent@identity` 19, `service.latency_p95@gateway` 11 | 23 vượt, 0 im lặng; max 155,67; `service.log_error_rate@gateway` 20, `service.log_error_rate@identity` 2 | có |
| test-c6-normal-mixed-r3 | 40 vượt, 19 im lặng; max 422,59; `telemetry_silent@identity` 19, `service.latency_p95@gateway` 12 | 22 vượt, 0 im lặng; max 151,00; `service.log_error_rate@gateway` 20, `service.log_error_rate@identity` 2 | có |
| test-c6-normal-mixed-r4 | 40 vượt, 18 im lặng; max 427,32; `telemetry_silent@identity` 18, `service.latency_p95@gateway` 11 | 22 vượt, 0 im lặng; max 159,33; `service.log_error_rate@gateway` 20, `service.log_error_rate@identity` 2 | có |
| test-c6-healthy-spike-r5 | 43 vượt, 19 im lặng; max 644,15; `telemetry_silent@identity` 19, `service.log_error_rate@gateway` 14 | 24 vượt, 0 im lặng; max 513,00; `service.log_error_rate@gateway` 20, `service.log_error_rate@course` 2 | có |

- Cửa sổ có `window_start` trong `[fault_start, fault_end]`, mọi service, bỏ warmup.
- Nguồn: `fault_windows` của `error-analysis/out/degradation-detector.json`; incident matched: `rca/rq4-drop-m/detection.json`.
<!-- /c246-table:dropm-detection -->

<!-- c246-table:dropm-engine -->
**Engine ở C6: `rq4-full` so với `rq4-drop-m`**

| Slot | Điều kiện | `identity`: A, T, P, E, V; điểm | Hạng `identity` | Hạng 1 (nếu khác) | Cửa sổ vượt hoặc im lặng trong cửa sổ phân tích của engine: số, service, `top_key` → candidate nhận |
| --- | --- | --- | --- | --- | --- |
| `test-c6-normal-mixed-r2` | `rq4-full` | A 1,00, T 1,00, P 1,00, E 1,00, V 1,00; 1,000 | 1 | chính `identity` | 2 `ai-worker` `edge.duration_p95@ai-worker\|ai-worker-identity-token` → `ai-worker`; 1 `ai-worker` `service.trace_error_rate@ai-worker` → `ai-worker`; 3 `gateway` `edge.duration_p95@gateway\|gateway-identity` → `identity`; 1 `gateway` `service.log_error_rate@gateway` → không quy; 2 `identity` `telemetry_silent@identity` → `identity` |
| `test-c6-normal-mixed-r2` | `rq4-drop-m` | A 0,00, T 0,00, P 0,00, E 0,00, V 0,67; 0,067 | 2 | `ai-worker` 0,533 (A 1,00, T 1,00, P 0,00, E 0,00, V 0,33) | 2 `ai-worker` `service.trace_error_rate@ai-worker` → `ai-worker`; 4 `gateway` `service.log_error_rate@gateway` → không quy |
| `test-c6-normal-mixed-r3` | `rq4-full` | A 1,00, T 1,00, P 1,00, E 1,00, V 1,00; 1,000 | 1 | chính `identity` | 3 `gateway` `edge.duration_p95@gateway\|gateway-identity` → `identity`; 1 `gateway` `service.log_error_rate@gateway` → không quy; 2 `identity` `telemetry_silent@identity` → `identity` |
| `test-c6-normal-mixed-r3` | `rq4-drop-m` | A 0,00, T 0,00, P 0,00, E 0,00, V 0,67; 0,067 | 1 | chính `identity` | 4 `gateway` `service.log_error_rate@gateway` → không quy |
| `test-c6-normal-mixed-r4` | `rq4-full` | A 1,00, T 1,00, P 0,00, E 1,00, V 1,00; 0,800 | 1 | chính `identity` | 4 `gateway` `edge.duration_p95@gateway\|gateway-identity` → `identity`; 2 `identity` `telemetry_silent@identity` → `identity` |
| `test-c6-normal-mixed-r4` | `rq4-drop-m` | A 0,00, T 0,00, P 0,00, E 0,00, V 0,67; 0,067 | 1 | chính `identity` | 4 `gateway` `service.log_error_rate@gateway` → không quy |
| `test-c6-healthy-spike-r5` | `rq4-full` | A 1,00, T 1,00, P 1,00, E 1,00, V 1,00; 1,000 | 1 | chính `identity` | 3 `course` `edge.duration_p95@course\|course-identity-token` → `course`; 3 `gateway` `edge.duration_p95@gateway\|gateway-identity` → `identity`; 1 `gateway` `service.log_error_rate@gateway` → không quy; 2 `identity` `telemetry_silent@identity` → `identity` |
| `test-c6-healthy-spike-r5` | `rq4-drop-m` | A 0,00, T 0,00, P 0,00, E 0,00, V 0,67; 0,067 | 2 | `course` 0,767 (A 1,00, T 1,00, P 1,00, E 0,00, V 0,67) | 3 `course` `service.log_error_rate@course` → `course`; 4 `gateway` `service.log_error_rate@gateway` → không quy |

- Cửa sổ phân tích của engine kết thúc ở `detected_at`, nên chỉ gồm vài cửa sổ đầu của khoảng fault (bảng trước đếm cả khoảng fault).
- Nguồn: `components`, `combined_scores`, `order`, `windows` của `error-analysis/out/<điều kiện>/<run>/rca-engine/<incident>.json`.
<!-- /c246-table:dropm-engine -->

<!-- c246-table:dropm-identity -->
**`rq4-drop-m` ở C6: cửa sổ vượt của `identity` so với `detected_at` (giây từ `fault_start`)**

| Slot | `detected_at` của incident matched | Cửa sổ `identity` vượt (bắt đầu) | Cửa sổ `gateway` vượt (3 cửa sổ đầu) |
| --- | --- | --- | --- |
| `test-c6-normal-mixed-r2` | 67 | 282, 297 | 12, 27, 42, … |
| `test-c6-normal-mixed-r3` | 65 | 280, 295 | 10, 25, 40, … |
| `test-c6-normal-mixed-r4` | 68 | 283, 298 | 13, 28, 43, … |
| `test-c6-healthy-spike-r5` | 62 | 277, 292 | 7, 22, 37, … |

- Nguồn: `fault_windows.flagged_by_service`, `incidents` của `error-analysis/out/degradation-detector.json` (`rq4-drop-m`).
<!-- /c246-table:dropm-identity -->

<!-- c246-table:manual-c6 -->
**`base-manual-auto` ở C6 theo điều kiện**

| Điều kiện | `test-c6-normal-mixed-r2` | `test-c6-normal-mixed-r3` | `test-c6-normal-mixed-r4` | `test-c6-healthy-spike-r5` |
| --- | --- | --- | --- | --- |
| `rq4-full` | 272 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 245 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 228 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 658 trace lỗi/chậm; span kết luận `course-identity-token` 3; phiếu `identity` 3; hạng 1 `identity` |
| `rq4-drop-m` | 272 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 245 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 228 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 658 trace lỗi/chậm; span kết luận `course-identity-token` 3; phiếu `identity` 3; hạng 1 `identity` |
| `rq4-drop-t` | 0 trace lỗi/chậm → `p95_seconds`: `identity` 0,0476, `media` 0,0234; hạng 1 `identity` | 0 trace lỗi/chậm → `p95_seconds`: `identity` 0,0482, `course` 0,0209; hạng 1 `identity` | 0 trace lỗi/chậm → `p95_seconds`: `identity` 0,0484, `course` 0,0198; hạng 1 `identity` | 0 trace lỗi/chậm → `error_ratio`: `course` 0,0063, `identity` 0,0000; hạng 1 `course` |

- Panel dashboard: `error_ratio` nếu có candidate có tỉ lệ lỗi > 0, không thì `p95_seconds` (`dashboard_metric` của `rca/manual.py`); chỉ xét candidate.
- Nguồn: `examined_traces`, `votes`, `fallback`, `dashboard`, `dashboard_metric` của `error-analysis/out/<điều kiện>/<run>/base-manual-auto/<incident>.json`; hạng 1: `rca/<điều kiện>/base-manual-auto.json`.
<!-- /c246-table:manual-c6 -->

<!-- c246-table:simplerca -->
**SimpleRCA ở C4, C6 (`rq4-full`): số cảnh báo theo service**

| Slot | Root cause | Hạng root cause | Top-3 (số cảnh báo) | Cảnh báo của root cause | Số log lỗi theo service |
| --- | --- | --- | --- | --- | --- |
| test-c4-normal-mixed-r2 | `media` | 1 | `media` 11, `course` 7, `media-worker` 7 | 11: `call_count@media\|media-minio`, `cpu_usage@media`, `downstream_latency_p95@media`, `duration_mean@media\|media-minio`, `duration_p95@media\|media-minio`, `duration_p99@media\|media-minio`, `entry_span_p95_ms@media`, `latency_p50@media`, `latency_p95@media`, `latency_p99@media`, `request_rate@media` | không |
| test-c4-normal-mixed-r3 | `media` | 5 | `media-worker` 7, `identity` 6, `course` 6 | 4: `call_count@media\|media-identity-jwks`, `cpu_usage@media`, `memory_usage@media`, `request_rate@media` | không |
| test-c4-normal-mixed-r4 | `media` | 7 | `media-worker` 8, `scheduler-worker` 6, `course` 5 | 3: `call_count@media\|media-identity-jwks`, `cpu_usage@media`, `request_rate@media` | không |
| test-c4-healthy-spike-r5 | `media` | 1 | `media` 10, `ai` 9, `course` 6 | 10: `call_count@media\|media-postgres`, `downstream_latency_p95@media`, `duration_mean@media\|media-minio`, `duration_p95@media\|media-minio`, `duration_p99@media\|media-minio`, `entry_span_p95_ms@media`, `latency_p50@media`, `latency_p95@media`, `latency_p99@media`, `memory_usage@media` | không |
| test-c6-normal-mixed-r2 | `identity` | 3 | `course` 10, `media` 10, `identity` 6 | 6: `call_count@identity\|identity-postgres`, `cpu_usage@identity`, `latency_p50@identity`, `memory_usage@identity`, `request_rate@identity`, `telemetry_silent@identity` | `ai-worker` 1, `gateway` 536 |
| test-c6-normal-mixed-r3 | `identity` | 3 | `course` 8, `media-worker` 6, `identity` 5 | 5: `call_count@identity\|identity-postgres`, `cpu_usage@identity`, `memory_usage@identity`, `request_rate@identity`, `telemetry_silent@identity` | `gateway` 476 |
| test-c6-normal-mixed-r4 | `identity` | 3 | `course` 7, `media-worker` 7, `identity` 5 | 5: `call_count@identity\|identity-postgres`, `cpu_usage@identity`, `memory_usage@identity`, `request_rate@identity`, `telemetry_silent@identity` | `gateway` 446 |
| test-c6-healthy-spike-r5 | `identity` | 6 | `course` 13, `media` 7, `notification-worker` 5 | 3: `call_count@identity\|identity-postgres`, `latency_p50@identity`, `telemetry_silent@identity` | `course` 18, `gateway` 1274 |

- Điểm SimpleRCA = số cảnh báo; `gateway` không là candidate.
- Nguồn: `alerts`, `error_log_counts` của `error-analysis/out/rq4-full/<run>/simplerca/<incident>.json`; hạng: `rca/rq4-full/simplerca.json`.
<!-- /c246-table:simplerca -->

<!-- c246-table:simplerca-minio -->
**SimpleRCA ở C4: dữ liệu `duration_p95` của cạnh tới `media-minio` trong hai đoạn**

| Slot | Đoạn tham chiếu (giây từ `fault_start`) | Cửa sổ phân tích | `media → media-minio` | `media-worker → media-minio` |
| --- | --- | --- | --- | --- |
| test-c4-normal-mixed-r2 | −641–−41 | −41–89 | tham chiếu 2/39 cửa sổ có giá trị (0,005 s); phân tích 6/7 (0,005, 0,850, 0,912 s); cảnh báo `duration_p95` kích hoạt ở `0.9124999999999999` s | tham chiếu 2/39 cửa sổ có giá trị (0,005 s); phân tích 3/7 (0,005, 0,950 s); cảnh báo `duration_p95` kích hoạt ở `0.95` s |
| test-c4-normal-mixed-r3 | −626–−26 | −26–149 | tham chiếu 0/39 cửa sổ có giá trị; phân tích 4/10 (0,850, 0,912 s); không có cảnh báo `duration_p95` | tham chiếu 0/39 cửa sổ có giá trị; phân tích 2/10 (0,950 s); không có cảnh báo `duration_p95` |
| test-c4-normal-mixed-r4 | −616–−16 | −16–159 | tham chiếu 0/39 cửa sổ có giá trị; phân tích 4/10 (0,850 s); không có cảnh báo `duration_p95` | tham chiếu 0/39 cửa sổ có giá trị; phân tích 4/10 (0,950 s); không có cảnh báo `duration_p95` |
| test-c4-healthy-spike-r5 | −648–−48 | −48–82 | tham chiếu 19/39 cửa sổ có giá trị (0,005 s); phân tích 7/7 (0,005, 0,487, 0,700, 0,850 s); cảnh báo `duration_p95` kích hoạt ở `0.004749999999999999` s | tham chiếu 19/39 cửa sổ có giá trị (0,005 s); phân tích 5/7 (0,005, 0,950 s); cảnh báo `duration_p95` kích hoạt ở `0.95` s |

- Cửa sổ 30 s nằm trọn trong đoạn; giá trị là `duration_p95` khác nhau của các cửa sổ có lời gọi. Cảnh báo ghi giá trị của cửa sổ phân tích đầu tiên vượt luật, ở thực thể đầu tiên (theo thứ tự) của (owner, bảng, cột) vượt luật. Luật metric của SimpleRCA không cảnh báo chuỗi không có giá trị ở đoạn tham chiếu hoặc ở cửa sổ phân tích (`rules.metric` của `configs/simplerca-v1.json`); script kiểm không có cảnh báo nào khi thiếu dữ liệu.
- Nguồn: `minio_edges` của `error-analysis/out/degradation-detector.json` (bảng `edge_windows` của feature 30 s); đoạn và cảnh báo: `windows`, `alerts` của `error-analysis/out/rq4-full/<run>/simplerca/<incident>.json`.
<!-- /c246-table:simplerca-minio -->

<!-- c246-table:simplerca-noise -->
**SimpleRCA (`rq4-full`): cảnh báo metric chỉ có do nhiễu dấu phẩy động**

| Run | Root cause | Cảnh báo chỉ do nhiễu: service, tín hiệu (giá trị kích hoạt) | Top-3: ghi nhận → bỏ cảnh báo nhiễu | Hạng root cause |
| --- | --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | `course` | `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004749999999999999`); `media-worker` `duration_p99@media-worker\|media-postgres` (`0.0049499999999999995`); `media-worker` `downstream_latency_p95@media-worker` (`0.004750000000000001`) | `course`, `media`, `media-worker` → `course`, `media`, `notification-worker` | 1 → 1 |
| test-c3-normal-mixed-r2 | `ai` | `media` `duration_p95@media\|media-minio` (`0.004749999999999999`); `media` `duration_p99@media\|media-minio` (`0.00495`) | `media`, `media-worker`, `course` → `media-worker`, `course`, `media` | 6 → 6 |
| test-c2-normal-mixed-r3 | `course` | `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004750000000000001`); `media-worker` `duration_p99@media-worker\|media-postgres` (`0.0049499999999999995`); `media-worker` `downstream_latency_p95@media-worker` (`0.004750000000000001`) | `course`, `media-worker`, `identity` → `course`, `identity`, `media` | 1 → 1 |
| test-c4-normal-mixed-r3 | `media` | `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004749999999999999`); `media-worker` `duration_p99@media-worker\|media-postgres` (`0.0049499999999999995`) | `media-worker`, `identity`, `course` → `identity`, `course`, `media-worker` | 5 → 5 |
| test-c6-normal-mixed-r3 | `identity` | `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004750000000000001`); `media-worker` `duration_p99@media-worker\|media-postgres` (`0.0049499999999999995`); `media-worker` `downstream_latency_p95@media-worker` (`0.004750000000000001`) | `course`, `media-worker`, `identity` → `course`, `identity`, `notification` | 3 → 2 |
| test-c3-normal-mixed-r4 | `ai` | `media` `duration_p95@media\|media-minio` (`0.004750000000000001`); `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004750000000000001`) | `ai`, `course`, `ai-worker` → `ai`, `course`, `ai-worker` | 1 → 1 |
| test-c6-normal-mixed-r4 | `identity` | `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004750000000000001`); `media-worker` `duration_p99@media-worker\|media-postgres` (`0.0049499999999999995`); `media-worker` `downstream_latency_p95@media-worker` (`0.004750000000000001`) | `course`, `media-worker`, `identity` → `course`, `identity`, `media-worker` | 3 → 2 |
| test-c3-healthy-spike-r5 | `ai` | `media` `duration_p95@media\|media-minio` (`0.004749999999999999`); `media` `duration_p99@media\|media-minio` (`0.00495`) | `course`, `media`, `ai-worker` → `course`, `ai-worker`, `media-worker` | 9 → 9 |
| test-c6-healthy-spike-r5 | `identity` | `media` `duration_p95@media\|media-minio` (`0.004749999999999999`); `media` `duration_p99@media\|media-minio` (`0.00495`); `scheduler-worker` `duration_p95@scheduler-worker\|scheduler-postgres` (`0.00475`); `scheduler-worker` `duration_p99@scheduler-worker\|scheduler-postgres` (`0.0049499999999999995`); `scheduler-worker` `downstream_latency_p95@scheduler-worker` (`0.00475`) | `course`, `media`, `notification-worker` → `course`, `media`, `notification-worker` | 6 → 5 |

- 16 fault run, 628 cảnh báo metric, 25 cảnh báo chỉ do nhiễu; số run đổi đúng/sai ở Top-1 khi bỏ chúng: 0.
- Tính lại luật metric từ feature 30 s, không phải phát lại; mỗi cảnh báo đã ghi được kiểm khớp phép tính lại (cùng thực thể, cùng giá trị kích hoạt) trước khi so. "Chỉ do nhiễu": không còn vượt khi thêm dung sai tương đối 1e-09.
- Nguồn: `error-analysis/out/simplerca-noise.json` (`simplerca_noise.py`).
<!-- /c246-table:simplerca-noise -->

<!-- c246-table:simplerca-noise-e3 -->
**SimpleRCA: ảnh hưởng của nhiễu dấu phẩy động theo điều kiện E2, E3**

| Điều kiện | Fault run có incident matched | Cảnh báo metric | Chỉ do nhiễu | Run đổi đúng/sai Top-1 | Run đổi đúng/sai Top-3 | Run đổi service hạng 1 | Hạng root cause: trước → sau khi bỏ nhiễu |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `rq4-full` | 16 | 628 | 25 | 0 | 0 | 2 | test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 6 → 5 |
| `rq4-trace-keep50` | 16 | 628 | 25 | 0 | 0 | 1 | test-c4-normal-mixed-r3 5 → 4; test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 6 → 5 |
| `rq4-trace-keep10` | 15 | 584 | 26 | 0 | 0 | 2 | test-c4-normal-mixed-r3 5 → 4; test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 6 → 5 |
| `rq4-log-no-trace-id` | 16 | 628 | 25 | 0 | 0 | 2 | test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 6 → 5 |
| `rq4-drop-m` | 5 | 0 | 0 | 0 | 0 | 0 | không |
| `rq4-drop-t` | 15 | 585 | 26 | 0 | 0 | 1 | test-c4-normal-mixed-r3 5 → 4; test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 6 → 5 |
| `rq4-drop-l` | 15 | 589 | 26 | 0 | 0 | 2 | test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 5 → 4 |

- Cùng phép tính và dung sai với bảng trước. Run không có incident matched là miss ở mọi phương pháp (end-to-end), không có cảnh báo để xét; `rq4-drop-m` không có feature metric nên không có cảnh báo metric.
- Run đổi service hạng 1: service xếp đầu khác đi khi bỏ nhiễu; ở mọi run như vậy cả hai service đều không phải root cause (cột đổi đúng/sai Top-1).
- Nguồn: `runs`, `conditions` của `error-analysis/out/simplerca-noise.json` (`simplerca_noise.py`); cảnh báo đã ghi: `error-analysis/out/<điều kiện>/<run>/simplerca/<incident>.json`.
<!-- /c246-table:simplerca-noise-e3 -->

<!-- c246-table:baro -->
**BARO ở C4, C6 (`rq4-full`): cột metric có điểm cao nhất**

| Slot | Root cause | Hạng root cause | 3 cột điểm cao nhất | 3 cột cao nhất của root cause | Cột của dependency bị fault |
| --- | --- | --- | --- | --- | --- |
| test-c4-normal-mixed-r2 | `media` | 9 | `ai-worker_cpu` 128,6; `ai_cpu` 44,4; `scheduler_cpu` 17,2 | `media_cpu` 4,54; `media_latency` 2,18; `media_dep-workload@media-postgres` 1,40 | `media_dep-workload@media-minio` 1,20; `media_dep-latency-90@media-minio` 0,90; `media-worker_dep-latency-90@media-minio` 0,90; `media-worker_dep-workload@media-minio` 0,40 |
| test-c4-normal-mixed-r3 | `media` | 2 | `ai-worker_cpu` 145,9; `media_cpu` 37,3; `media-worker_cpu` 16,9 | `media_cpu` 37,31; `media_mem` 1,26 | không có |
| test-c4-normal-mixed-r4 | `media` | 2 | `media-worker_cpu` 33,6; `media_cpu` 21,2; `scheduler_cpu` 13,5 | `media_cpu` 21,23; `media_mem` 1,69; `media_dep-workload@media-postgres` 1,00 | không có |
| test-c4-healthy-spike-r5 | `media` | 1 | `media_latency` 438,4; `scheduler-worker_cpu` 17,0; `ai-worker_cpu` 14,6 | `media_latency` 438,40; `media_dep-workload@media-postgres` 7,00; `media_workload` 3,00 | `media_dep-workload@media-minio` 1,20; `media_dep-latency-90@media-minio` 0,75; `media-worker_dep-workload@media-minio` 0,40 |
| test-c6-normal-mixed-r2 | `identity` | 8 | `ai-worker_cpu` 95,0; `course_latency` 11,6; `course_mem` 7,7 | `identity_dep-workload@identity-postgres` 3,75; `identity_workload` 3,33; `identity_mem` 2,76 | (không có dependency) |
| test-c6-normal-mixed-r3 | `identity` | 7 | `ai-worker_cpu` 60,7; `media-worker_cpu` 9,7; `scheduler-worker_cpu` 9,4 | `identity_mem` 3,58; `identity_dep-workload@identity-postgres` 3,29; `identity_workload` 2,77 | (không có dependency) |
| test-c6-normal-mixed-r4 | `identity` | 9 | `course_latency` 11,4; `scheduler-worker_cpu` 9,8; `course_mem` 8,8 | `identity_dep-workload@identity-postgres` 2,59; `identity_cpu` 2,49; `identity_workload` 2,46 | (không có dependency) |
| test-c6-healthy-spike-r5 | `identity` | 9 | `course_dep-latency-90@course-identity-token` 100,0; `course_dep-latency-90@course-postgres` 20,3; `ai-worker_cpu` 9,7 | `identity_latency` 1,00; `identity_dep-latency-90@identity-postgres` 0,37; `identity_workload` −0,10 | (không có dependency) |

- Điểm service của BARO là điểm cao nhất trong các cột của service.
- Nguồn: `metric_scores` của `error-analysis/out/rq4-full/<run>/baro/<incident>.json`; hạng: `rca/rq4-full/baro.json`.
<!-- /c246-table:baro -->

<!-- c246-table:validation-p -->
**P(`identity`) ở C6: run validation so với run test của case study (`rq4-full`)**

| Run | Triệu chứng: a(u), onset | Onset `identity` | Đường tốt nhất từ `identity`: giá trị, loại mũi tên | Cạnh `gateway → identity` trong graph | Mũi tên `identity → gateway`: dung sai | P(`identity`) |
| --- | --- | --- | --- | --- | --- | --- |
| validation C6 | `gateway` a 0,990, onset 21:56:15; `identity` a 1,000, onset 21:56:45 | 21:56:30 | `gateway`: 1,00 qua sync | auth (quan sát), sync (quan sát) | auth 90 s, sync 15 s | 1,00 |
| test-c6-normal-mixed-r2 | `ai-worker` a 0,990, onset 22:20:00; `gateway` a 0,036, onset 22:19:45; `identity` a 1,000, onset 22:20:15 | 22:20:00 | `ai-worker`: 1,00 qua auth; `gateway`: 1,00 qua sync | auth (quan sát), sync (quan sát) | auth 90 s, sync 15 s | 1,00 |

- Validation phát lại bằng code `599f9a0`, trùng prediction sinh tại `2459c5c`.
- Nguồn: `symptoms`, `onsets`, `explanations`, `graph_edges`, `explaining_arcs`, `path_consistency`, `components` của `error-analysis/out/<đích>/<run>/rca-engine/<incident>.json`.
<!-- /c246-table:validation-p -->

<!-- c246-table:c2 -->
**C2 ở `rq4-full`: engine và `base-manual-auto`**

| Slot | Độ trễ (s) | Engine hạng 1 (A, T, P, E, V) | Hạng 2 | Mechanism, component | Triệu chứng | Phiếu `base-manual-auto` |
| --- | --- | --- | --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | 66,2 | `course` 0,967 (A 1,00, T 1,00, P 1,00, E 1,00, V 0,67) | `ai` 0,419 | `dependency_latency`, `course-postgres` | `ai-worker`, `course` | `course` 3 |
| test-c2-normal-mixed-r3 | 79,2 | `course` 0,767 (A 1,00, T 1,00, P 0,00, E 1,00, V 0,67) | `media` 0,000 | `dependency_latency`, `course-postgres` | `course` | `course` 3 |
| test-c2-normal-mixed-r4 | 75,1 | `course` 0,767 (A 1,00, T 1,00, P 0,00, E 1,00, V 0,67) | `media` 0,001 | `dependency_latency`, `course-postgres` | `course` | `course` 3 |
| test-c2-healthy-spike-r5 | 81,6 | `course` 1,000 (A 1,00, T 1,00, P 1,00, E 1,00, V 1,00) | `ai-worker` 0,504 | `dependency_latency`, `course-postgres` | `ai-worker`, `course`, `gateway` | `course` 3 |

- Nguồn: `error-analysis/out/rq4-full/<run>/{rca-engine,base-manual-auto}/<incident>.json`; độ trễ: `detection_delay_s` của `degradation-detector.json`.
<!-- /c246-table:c2 -->

