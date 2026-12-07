# Case study C6 (E8) trên test v1: `test-c6-normal-mixed-r2`

> **Task:** `task-06_write-c6-case-study` (tuần 20), [card](../plan/weekly/week-20_2026-12-13_to_2026-12-19/task-06_write-c6-case-study.md).
>
> **Trạng thái:** viết ngày 07/12/2026, chỉ mô tả (bản đăng ký mục 8: E8 là MVP, mô tả, trên slot chọn trước). Không chạy lại engine hay baseline. Mọi số đọc từ file prediction đã chép nguyên văn vào [`aiops-platform/training/evaluations/final-test-v1/case-study-c6/`](../../../aiops-platform/training/evaluations/final-test-v1/case-study-c6/README.md); sha256 của mỗi file khớp nguồn đã commit (mục 9).
>
> **Tài liệu liên quan:**
> - [Bản đăng ký trước](final-test-preregistration-v1.md): mục 7 điểm 2 (P của C6), mục 8 (E8).
> - [Báo cáo RCA](final-test-rca-report-v1.md): E2 theo run, E4. [Báo cáo robustness và ablation](final-test-robustness-ablation-report-v1.md): E3, E5. [Báo cáo runtime](final-test-runtime-report-v1.md): thời gian máy.
> - Soát P của C6 trước freeze: [rca-engine-validation-report-v1](rca-engine-validation-report-v1.md) mục 4.1.

## 0. Đọc nhanh

- **Run:** slot chọn trước `test-c6-normal-mixed-r2` có run `test-c6-normal-mixed-s3001-20261202t220113z`, eligible, nên dùng đúng slot này. Không có lựa chọn nào khác.
- **Fault:** `identity` bị `docker pause` 300 s, 22:20:02–22:25:02 UTC.
  - Detector `fused` mở incident `inc-1db6987f07e74c9a` lúc 22:21:10, trễ 67,4 s sau khi fault bắt đầu.
- **Engine:** xếp `identity` hạng 1, điểm 1,0, cả năm thành phần A, T, P, E, V bằng 1; `mechanism` `dependency_unavailable`, khớp loại fault.
  - Hạng 1 có 5 evidence: `identity` im lặng, trace và log lỗi của `gateway` khi gọi `identity`, p95 cạnh `gateway|gateway-identity` tăng (z 968), trace lỗi khi `gateway` lấy token dịch vụ.
  - Đường lan truyền: `identity → ai-worker`.
- **P = 1, không phải 0.** Bản đăng ký mục 7 điểm 2 ghi P của C6 có thể bằng 0. Ở run này có hai triệu chứng mà luật quy cửa sổ không gán cho `identity`:
  - một cửa sổ `gateway` có tín hiệu chính là tỉ lệ log lỗi của chính `gateway`;
  - các cửa sổ của `ai-worker`.

  Cả hai được giải thích với hệ số 1, nên P = 1 (mục 3.3): `ai-worker` qua mũi tên auth `identity → ai-worker` (dung sai 90 s); `gateway` qua mũi tên sync `identity → gateway`, đúng biên dung sai 15 s, hòa với mũi tên auth `identity → gateway` cùng giá trị. Mũi tên auth này cũng có ở run validation. Vì vậy nhận định trước freeze rằng P = 1 ở validation "mong manh vì nằm đúng biên dung sai 15 s" không đứng vững về phần biên. Error analysis tuần 21 đã kiểm điều này bằng phát lại ([error analysis C2, C4, C6](final-test-error-analysis-c2-c4-c6-v1.md) mục 6).
- **`base-manual-auto`:** cũng kết luận `identity`. Nó mở 5 artifact: 2 truy vấn metric dashboard RED, rồi 3 trace. Mỗi trace bỏ phiếu cho `identity`, và kết luận đúng từ artifact thứ 3.
- **Đặt cạnh nhau:** hai cách cùng đúng. `base-manual-auto` mở 5 artifact; engine trả sẵn 5 evidence ở hạng 1, gồm cả metric, trace, log. Khớp bảng `e4-per-run` của báo cáo RCA. Không quy đổi thành thời gian của người.
- **Suy giảm:**
  - Ở `rq4-trace-keep10`, cả hai vẫn đúng: engine giữ 5 evidence với ít span hơn, `base-manual-auto` vẫn 5 artifact.
  - Ở `rq4-drop-t` (mất trace), cả hai vẫn đúng. Engine mất P (không có graph) và V giảm còn 0,67, điểm 0,77. `base-manual-auto` lùi về dashboard p95 sau 2 truy vấn metric.
- **Giới hạn chính** (mục 8):
  - một run, không suy rộng;
  - mốc xếp hạng hằng cũng đúng ở cả 4 run C6;
  - kế hoạch tải của run chung ngày log với kế hoạch pilot dùng để phát triển engine;
  - phần giải thích P dựng lại từ luật và output, engine không ghi bước trung gian.

## 1. Chọn run

- Bản đăng ký mục 8 chốt slot `test-c6-normal-mixed-r2` (run C6 đầu tiên theo lần lặp). Chỉ khi slot đó thiếu mới lấy slot C6 eligible kế tiếp (r3, r4, r5).
- `dataset-v1.json` gắn slot này với run `test-c6-normal-mixed-s3001-20261202t220113z` (seed 3001, kế hoạch `moodle-normal-mixed-k4-test-v1`). Run có trong tập run RCA (`sanity/rca-runs.txt`), `inclusion_status` `eligible`, `ground_truth_run_status` `valid` (`rca/rq4-full/detection.json`).
- Trong artifact RCA, `slot_id` là null; slot được tra theo `run_id`. Không dùng slot thay thế.

## 2. Ground truth và phát hiện

### 2.1. Ground truth (`files/ground-truth.json`)

| Trường | Giá trị |
| --- | --- |
| Fault | `FG`, `dependency_unavailable`, `container pause identity` (injector docker) |
| Cửa sổ fault | 22:20:02,612 – 22:25:02,618 UTC (300 s) |
| Service gốc | `identity` (component `identity`) |
| Triệu chứng kỳ vọng | Đăng nhập lỗi ngay; sau khoảng yên lặng (TTL token dịch vụ 60 s) mọi route qua `gateway` lỗi 504 dù service đích khỏe; `identity` im lặng |
| Đường lan truyền kỳ vọng | `identity` → `gateway-identity-token` → `gateway` → `<worker>-identity-token` |
| Evidence kỳ vọng (bắt buộc) | lỗi metric của `gateway-identity-token` tăng sau khoảng yên lặng; span CLIENT lỗi `gateway-identity-token`; `identity` ngừng tăng `process_cpu_time_seconds_total` (im lặng) |
| Evidence kỳ vọng (không bắt buộc) | log `dependency.failure` của `gateway-identity-token` có `span_id` khớp span lỗi |

### 2.2. Incident của `fused` (`pipeline/<run>/rq4-full/incidents-fused.json`)

- Incident matched `inc-1db6987f07e74c9a`, nhãn `tp`, không có incident báo động giả trong run (`rca/rq4-full/detection.json`).
- Mốc thời gian:
  - `estimated_start_time` 22:20:00;
  - `detected_at` 22:21:10;
  - `resolved_at` 22:26:40.
- Độ trễ phát hiện 67,388 s, tính từ `fault_start`.
- Triệu chứng đầu tiên: cửa sổ 22:19:45–22:20:15 của `gateway`, điểm 8,82. Cửa sổ 30 s này bắt đầu trước `fault_start` 17,6 s nhưng chứa nó.
  - Incident record ghi `first_symptom.evidence_key` của cửa sổ này là `edge.duration_p95@gateway|gateway-course`. Đó là khóa ở mức episode của detector.
  - Tín hiệu chính (`top_key`) của chính cửa sổ đó trong `anomalies-fused.parquet` là `service.log_error_rate@gateway`, cũng là tín hiệu ở mục `SUSPECTED` đầu tiên của `timeline` trong incident record.
  - Luật quy cửa sổ của engine dùng `top_key` này (mục 3.3).
- Incident mở (`OPEN`) khi có 4 cửa sổ vượt liên tiếp ở `gateway`. Có hai episode:
  - `gateway`: từ 22:20:00 đến 22:26:25;
  - `identity` im lặng (`telemetry_silent@identity`): `estimated_start_time` 22:20:30, `resolved_at` 22:26:40. Cửa sổ im lặng đầu tiên trong `anomalies-fused.parquet` và evidence 1 của engine bắt đầu sớm hơn, lúc 22:20:15.

![C6 test-c6-normal-mixed-r2: fault, phát hiện và cửa sổ evidence](../../../aiops-platform/training/evaluations/final-test-v1/case-study-c6/out/timeline.svg)

Hình sinh bằng `case-study-c6/timeline.py` từ các file trên. Cửa sổ phân tích của engine là 22:19:00–22:21:10, kết thúc ở `detected_at`. Graph dựng từ span trong 600 s trước `detected_at`, tức 22:11:10–22:21:10.

## 3. Chuỗi evidence của engine (`rq4-full`)

### 3.1. Thứ hạng và thành phần điểm (`files/rq4-full/rca-engine.json`)

| Hạng | Candidate | Điểm | A | T | P | E | V | `mechanism` | Đường lan truyền |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `identity` | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | `dependency_unavailable` | `identity → ai-worker` |
| 2 | `ai-worker` | 0,590 | 0,990 | 1,000 | 0,300 | 0,000 | 0,333 | `dependency_unavailable` | `ai-worker → identity` |
| 3 | `ai` (component `ai-postgres`) | 0,239 | 0,000 | 0,824 | 0,300 | 0,004 | 0,134 | `dependency_latency` | `ai → identity` |
| 4 | `course` | 0,0002 | 0,0005 | 0,000 | 0,000 | 0,0004 | 0,000 | không | không |

- Điểm = 0,3 A + 0,2 T + 0,2 P + 0,2 E + 0,1 V, trọng số đã freeze (`configs/rca-engine-v1.json`).
- `ai-worker` đứng thứ 2 vì có cửa sổ vượt ngưỡng của chính nó: lỗi trace và p95 cạnh `ai-worker|ai-worker-identity-token`, tức lỗi khi chính nó gọi `identity` lấy token (mục 3.3).
  - A = 0,99 là mức trần: khi có candidate im lặng (`identity`, A = 1), điểm hữu hạn lớn nhất được đặt thành 0,99 (giới hạn đã nêu ở rca-engine-validation-report-v1 mục 5).
  - E = 0 và P chỉ 0,3, nên điểm thấp hơn nhiều so với `identity`.
- Telemetry quality của run là `partial`, lý do `telemetry_silent:identity`: chính fault làm `identity` im lặng.

### 3.2. Evidence của hạng 1

| # | Loại | Service | Tóm tắt (nguyên văn từ output) | Bắt đầu |
| --- | --- | --- | --- | --- |
| 1 | metric | `identity` | identity im lặng (không còn telemetry) từ 2026-12-02T22:20:15Z | 22:20:15 |
| 2 | trace | `gateway` | 155 span CLIENT lỗi của gateway (gateway-identity) trong 155 trace; chậm nhất 5002 ms | 22:20:07 |
| 3 | log | `gateway` | 155 log dependency.failure của gateway: gateway-identity (timeout) | 22:20:07 |
| 4 | metric | `gateway` | edge.duration_p95 tại gateway\|gateway-identity: 9.732 (z 968), bắt đầu 2026-12-02T22:20:00Z | 22:20:00 |
| 5 | trace | `gateway` | 115 span CLIENT lỗi của gateway (gateway-identity-token) trong 115 trace; chậm nhất 3002 ms | 22:20:07 |

- Cả 5 evidence đều có `stance` `supports`. Evidence trace và log kèm `trace_id`, `span_id` để mở lại trace và log gốc; evidence metric kèm cửa sổ thời gian và nhãn (evidence 4 có thêm baseline và z).
- Đối chiếu với evidence kỳ vọng của ground truth (mục 2.1):
  - **`identity` im lặng:** có (evidence 1).
  - **Span CLIENT lỗi `gateway-identity-token`:** có (evidence 5).
  - **Lỗi metric của `gateway-identity-token`:** không có đúng dạng. Engine báo p95 cạnh `gateway|gateway-identity` (evidence 4), không phải bộ đếm lỗi của `gateway-identity-token`.
  - **Log `dependency.failure` (không bắt buộc):** có, nhưng của `gateway-identity` (evidence 3), không phải `gateway-identity-token`.

  Phép đối chiếu này chỉ đọc tên trường. Không có luật chấm evidence nào trong bản đăng ký; Top-1 là chỉ số duy nhất được chấm.

### 3.3. Vì sao P(`identity`) = 1

Bản đăng ký mục 7 điểm 2 công bố trước: ở run demo C6, P(`identity`) = 0. Lý do là luật quy cửa sổ: cửa sổ `gateway` có tín hiệu chính (`top_key`) là cạnh tới một candidate thì thuộc về candidate đó, không thành triệu chứng của `gateway`. Nếu không còn triệu chứng nào của service khác, mẫu số của P bằng 0 và P = 0. Ở run này P = 1. Bảng dưới (chép nguyên văn `case-study-c6/out/windows.md`, sinh bằng `windows.py`) liệt kê mọi cửa sổ `fused` vượt ngưỡng hoặc im lặng mà engine thấy trong cửa sổ phân tích:

<!-- windows.md -->
**Cửa sổ `fused` vượt ngưỡng hoặc im lặng mà engine thấy: bắt đầu từ 2026-12-02T22:19:00Z, kết thúc không muộn hơn `detected_at` 2026-12-02T22:21:10Z (rq4-full)**

| Cửa sổ (UTC) | Service | Điểm | Ngưỡng | Im lặng | `top_key` | Thuộc về |
| --- | --- | --- | --- | --- | --- | --- |
| 22:19:45–22:20:15 | `gateway` | 8,82 | 1,769 | không | `service.log_error_rate@gateway` | gateway (triệu chứng) |
| 22:20:00–22:20:30 | `ai-worker` | 5,78 | 1,769 | không | `service.trace_error_rate@ai-worker` | ai-worker |
| 22:20:00–22:20:30 | `gateway` | 356,77 | 1,769 | không | `edge.duration_p95@gateway\|gateway-identity` | identity |
| 22:20:15–22:20:45 | `ai-worker` | 166,65 | 1,769 | không | `edge.duration_p95@ai-worker\|ai-worker-identity-token` | ai-worker |
| 22:20:15–22:20:45 | `gateway` | 409,96 | 1,769 | không | `edge.duration_p95@gateway\|gateway-identity` | identity |
| 22:20:15–22:20:45 | `identity` | không | 1,769 | có | `telemetry_silent@identity` | identity |
| 22:20:30–22:21:00 | `ai-worker` | 241,31 | 1,769 | không | `edge.duration_p95@ai-worker\|ai-worker-identity-token` | ai-worker |
| 22:20:30–22:21:00 | `gateway` | 415,97 | 1,769 | không | `edge.duration_p95@gateway\|gateway-identity` | identity |
| 22:20:30–22:21:00 | `identity` | không | 1,769 | có | `telemetry_silent@identity` | identity |

- Cửa sổ 30 s, bước 15 s. Nguồn: `files/rq4-full/anomalies-fused.parquet`; cửa sổ phân tích: `window` của `files/rq4-full/rca-engine.json`.
- Cột "Thuộc về" dựng lại bằng luật quy cửa sổ của engine (chép trong `windows.py`); engine không ghi bước này vào output.
<!-- /windows.md -->

Đọc theo luật P đã ghi trong config (`components.propagation` của `configs/rca-engine-dev-v1.json`):

1. **Cửa sổ thuộc `identity`:** 3 cửa sổ `gateway` có `top_key` là cạnh `gateway|gateway-identity`, cùng 2 cửa sổ im lặng của `identity`. Các cửa sổ này nằm trong A của `identity`, không vào P.
   - Engine chỉ thấy cửa sổ kết thúc không muộn hơn `detected_at` (`window_rows` của `rca/baselines.py`). Vì vậy các cửa sổ bắt đầu lúc 22:20:45 và 22:21:00 không có trong bảng.
2. **Triệu chứng của service khác** (mẫu số của P):
   - `gateway`, từ cửa sổ 22:19:45: `top_key` là `service.log_error_rate@gateway`, không phải cạnh, nên không quy được về candidate nào;
   - `ai-worker`, từ cửa sổ 22:20:00: cửa sổ của chính nó, kể cả hai cửa sổ có `top_key` là cạnh `ai-worker|ai-worker-identity-token`. Luật chỉ quy cửa sổ của `gateway`; cửa sổ của một candidate luôn thuộc chính candidate đó.
3. **Mũi tên giải thích:** graph của run (`files/rq4-full/rca-engine-graph.json`) có cạnh auth `gateway → identity` và `ai-worker → identity`, cả hai đã quan sát. Luật biến cạnh auth `u → identity` thành mũi tên `identity → u`, prior 1, dung sai thời gian 90 s.
   - `gateway → identity` còn có cạnh sync, dung sai 15 s.
4. **Điều kiện thời gian:** mũi tên chỉ được tính đủ khi onset của `identity` không muộn hơn onset của triệu chứng cộng dung sai.
   - Onset của triệu chứng: `gateway` 22:19:45, `ai-worker` 22:20:00.
   - Onset của `identity` là thời điểm sớm nhất trong các cửa sổ vượt đã quy về nó và các cạnh thuộc nó (`_onsets` của `components.py`). Vì vậy onset không muộn hơn 22:20:00, cửa sổ `gateway` đầu tiên quy về `identity`.
   - Mũi tên auth (dung sai 90 s) cho hạn 22:21:15 với `gateway` và 22:21:30 với `ai-worker`, đều sau mọi onset có thể có.
   - Mũi tên sync `identity → gateway` (dung sai 15 s) cũng đạt: 22:20:00 không muộn hơn 22:19:45 + 15 s.
   - **Sửa sau error analysis tuần 21:** đường engine ghi lại cho triệu chứng `gateway` là mũi tên sync này (`edge_types` sync), không phải mũi tên auth. Hai đường cùng giá trị 1 nên hòa, và luật phân xử của `explain` giữ đường gặp trước. P không đổi.
   - Cả hai triệu chứng được giải thích với hệ số 1, nên P = 1. Vì P = phần được giải thích chia tổng a(u), P vẫn bằng 1 nếu bỏ cửa sổ `gateway` 22:19:45 và chỉ còn triệu chứng của `ai-worker`.
5. **Đường lan truyền** ghi ở output là đường đóng góp nhiều nhất vào P: `identity → ai-worker`, vì triệu chứng của `ai-worker` có điểm lớn hơn nhiều (166–241, so với 8,8 của cửa sổ `gateway`).

So với soát trước freeze ([rca-engine-validation-report-v1](rca-engine-validation-report-v1.md) mục 4.1; bản đăng ký mục 7 điểm 2):
- **Điều kiện để P ≠ 0 giống validation:** phải có triệu chứng không quy về `identity`. Ở run demo không có triệu chứng nào như vậy nên P = 0.
- **Khác validation ở loại triệu chứng:** ngoài một cửa sổ `gateway` có tín hiệu chính không phải cạnh (như validation), run này còn có triệu chứng ở `ai-worker`. Triệu chứng này trùng phần `<worker>-identity-token` của đường lan truyền kỳ vọng; việc nó do token dịch vụ của worker hết hạn là suy luận từ ground truth, không phải số đo.
- **Phần biên 15 s:** báo cáo validation tính P = 1 qua mũi tên sync nằm đúng biên dung sai 15 s và gọi đó là mong manh.
  - Theo code đã freeze, mọi cạnh auth `u → identity`, quan sát được hay chỉ có trong thiết kế, đều thành mũi tên `identity → u` (`explaining_arcs` của `paths.py`), và hệ số thời gian lấy dung sai lớn nhất của đường.
  - Báo cáo validation cũng ghi graph của run validation có cạnh auth `gateway → identity`. Vì vậy ở validation, mũi tên auth dung sai 90 s cũng giải thích được triệu chứng `gateway` với giá trị 1, và P = 1 không phụ thuộc biên 15 s.
  - **Kiểm sau error analysis tuần 21:** phát lại run validation (trùng prediction) xác nhận cạnh auth có trong graph, đường được ghi là sync đúng biên 15 s, và mũi tên auth hòa ([error analysis C2, C4, C6](final-test-error-analysis-c2-c4-c6-v1.md) mục 6). Không sửa tài liệu đã freeze.
- **Giới hạn của phần giải thích này:** a(u), onset và đường giải thích của từng triệu chứng là giá trị trung gian, engine không ghi vào output. Các bước trên dựng lại từ luật đã ghi, bảng cửa sổ và graph của run. P = 1 cuối cùng là giá trị engine đã ghi. Error analysis tuần 21 đã phát lại và đối chiếu các giá trị này: khớp, trừ loại mũi tên của đường tới `gateway` (đã sửa ở trên; README của `error-analysis/`).

Tắt graph (`e5-no-graph`) không đổi Top-1 của run này: A, T, E, V vẫn đủ đưa `identity` lên đầu (báo cáo robustness và ablation mục 4). P = 1 ở đây vì vậy không quyết định thứ hạng.

## 4. Đường truy vết của `base-manual-auto` (`rq4-full`)

`files/rq4-full/base-manual-auto.json`, trường `operation_log`. Mỗi bước là một artifact theo quy ước `manual-artifacts.v1`.

| Bước | Loại | Artifact | Ứng viên dẫn đầu sau bước |
| --- | --- | --- | --- |
| 1 | truy vấn metric | dashboard RED `error_ratio_by_service` | chưa có |
| 2 | truy vấn metric | dashboard RED `latency_p95_by_service` | chưa có |
| 3 | trace | `e6f538b071c99316b62dcc4257a9d320` | `identity` |
| 4 | trace | `862a52fc746d077b995ef8d6d948e468` | `identity` |
| 5 | trace | `5fc1b368f67382eac577a6d930c5ae07` | `identity` |

- Ở cả 3 trace, span CLIENT lỗi sâu nhất trên nhánh lỗi/chậm là `gateway-identity POST`: lỗi, 5 001 ms. Mỗi trace bỏ một phiếu cho `identity`; đủ 3 phiếu (`confirm_votes` 3) thì kết luận.
- Không truy vấn log, không lùi về dashboard (`fallback_dashboard` false).
- `diagnosis_cost` trong `rca/rq4-full/base-manual-auto.json`:
  - `N_trace` 3, `N_metric_query` 2, `N_log_query` 0, `N_total` 5;
  - `conclusion_correct` true, `correct_at_artifact` 3.
- Ranking của `base-manual-auto`: `identity`, `course`, `media`. Chỉ `identity` có phiếu; các service khác xếp theo tie-break.

## 5. Đặt hai cách cạnh nhau

| | RCA engine | `base-manual-auto` |
| --- | --- | --- |
| Kết luận | `identity`, hạng 1 (đúng) | `identity`, hạng 1 (đúng) |
| Cơ chế | `dependency_unavailable` | không có trường này |
| Những gì người đọc nhận được | 5 evidence ở hạng 1 (2 metric, 2 trace, 1 log), mỗi evidence có tóm tắt, evidence trace và log có `trace_id`/`span_id`; thành phần điểm; đường lan truyền | 5 artifact mở theo thứ tự (2 truy vấn metric, 3 trace); 3 span kết luận |
| Kết luận đúng từ | trả sẵn | artifact thứ 3 |
| Modality dùng | metric, trace, log, graph | metric, trace |
| Thời gian máy (task-05; trung vị 3 lần lặp) | 1,042 s | 0,268 s |

- Số artifact và số evidence khớp dòng `test-c6-normal-mixed-r2` của bảng `e4-per-run` trong [báo cáo RCA](final-test-rca-report-v1.md#52-engine-số-evidence-trả-sẵn-ở-hạng-1): N_trace 3, N_metric_query 2, N_log_query 0, N_total 5, đúng ở artifact thứ 3, 5 evidence.
- **Thời gian máy:** là `T_base_seconds` của incident này trong benchmark trên máy rảnh, lấy từ `e4.<phương pháp>.per_incident` của `runtime/summary/summary.json`:
  - engine 1,042 / 1,095 / 1,024 s;
  - `base-manual-auto` 0,290 / 0,264 / 0,268 s.

  Hai số không cùng ranh giới I/O ([báo cáo runtime](final-test-runtime-report-v1.md) mục 3), và đều là thời gian máy, không phải thời gian chẩn đoán của người.
- **Không quy đổi thành thời gian của người** (bản đăng ký mục 2.4, 8). "5 artifact" là số bước một quy trình tự động đã làm, không phải số bước một SRE thật sẽ làm. Thử nghiệm người (E7) không áp dụng.
- **Nguồn của hai kết luận khác nhau:** cả hai output đều chứa span lỗi của `gateway` khi gọi `identity`. Nhưng `base-manual-auto` kết luận từ phiếu của chính các span đó, còn điểm của engine đến từ các thành phần: A từ việc `identity` im lặng, E từ z của cạnh `gateway|gateway-identity`, P từ graph. Span chỉ xuất hiện trong danh sách evidence. Engine còn trả thêm tín hiệu im lặng và trace lỗi khi lấy token dịch vụ.

## 6. Ở `rq4-trace-keep10` và `rq4-drop-t`

| Điều kiện | Engine: hạng 1, điểm (A, T, P, E, V) | Engine: evidence hạng 1 | `base-manual-auto`: kết luận, artifact |
| --- | --- | --- | --- |
| `rq4-full` | `identity`, 1,000 (1; 1; 1; 1; 1) | 5: metric 2, trace 2, log 1; đường `identity → ai-worker` | `identity`; 5 artifact (2 metric, 3 trace), đúng từ artifact 3 |
| `rq4-trace-keep10` | `identity`, 1,000 (1; 1; 1; 1; 1) | 5, cùng loại như `rq4-full`; trace còn 12 span lỗi `gateway-identity` (từ 155) và 11 span lỗi `gateway-identity-token` (từ 115); đường `identity → ai-worker` | `identity`; 5 artifact (2 metric, 3 trace khác), đúng từ artifact 3 |
| `rq4-drop-t` | `identity`, 0,767 (1; 1; không tính; 1; 0,667) | 5: metric 3, log 2 (thêm log `gateway-identity-token` unavailable, p95 cạnh `ai-worker\|ai-worker-identity-token`); không có đường | `identity`; 2 artifact (2 truy vấn metric), lùi về dashboard p95, đúng từ artifact 2 |

- **`rq4-trace-keep10`:** chỉ giữ 10% trace, nhưng thứ hạng và thành phần điểm của `identity` không đổi. `ai-worker` giảm từ 0,590 xuống 0,522 (T 0,824, V 0). `base-manual-auto` vẫn tìm được 3 trace có span lỗi `gateway-identity` để bỏ phiếu.
- **`rq4-drop-t`:** không có trace nên không dựng được graph. Output ghi P là null với ghi chú "không có graph (thiếu telemetry để dựng graph)", và V chiết khấu vì modality trace không dùng được. Điểm tính P như 0: 0,3 + 0,2 + 0,2 + 0,1 × 0,667 = 0,767.
  - Evidence thay trace bằng log và metric.
  - `base-manual-auto` không có trace để bỏ phiếu, nên lùi về dashboard p95 (`fallback_metric` `p95_seconds`). Dashboard xếp `identity` đầu với 0,048, rồi `media` 0,023 và `course` 0,021.
- **Khớp các báo cáo trước:**
  - Khớp báo cáo robustness và ablation mục 3.1: ở `keep10` và `drop-t`, engine và `base-manual-auto` không mất run C6 nào, trừ `test-c6-healthy-spike-r5` của `base-manual-auto` ở `drop-t`.
  - Khớp `diagnosis_cost` trong `rca/<điều kiện>/base-manual-auto.json`: `N_total` 5 ở `keep10`, 2 ở `drop-t`.
- **Ngoài phạm vi card:** ở `rq4-drop-m` (mất metric), engine xếp `identity` hạng 2 ở run này, `base-manual-auto` vẫn đúng (báo cáo robustness và ablation mục 3.1). Báo cáo đó ghi `drop-m` làm mất `telemetry_silent:identity`; chưa kiểm đây có phải lý do không (error analysis tuần 21).
  - Bổ sung sau error analysis tuần 21 ([error analysis C2, C4, C6](final-test-error-analysis-c2-c4-c6-v1.md) mục 3; [findings](final-test-findings-v1.md) F9): một phần lý do; lý do đầy đủ là `identity` mất mọi tín hiệu metric, còn `ai-worker` có cửa sổ lỗi của chính nó.

## 7. Run này so với các run C6 khác

- Trên cả 4 run C6, engine, `base-manual-auto`, ngưỡng tĩnh, Max anomaly, Earliest anomaly và Graph-aware simple đều đúng Top-1. SimpleRCA và BARO trượt cả 4. Ở run này SimpleRCA xếp `identity` hạng 3, BARO hạng 8 (bảng `rca-per-run` của báo cáo RCA).
- Mốc xếp hạng hằng (thứ tự tie-break cố định) cũng đúng cả 4 run C6 (báo cáo RCA mục 2.2). Vì vậy Top-1 đúng ở C6 tự nó không chứng tỏ phương pháp dùng telemetry. Giá trị của case study nằm ở chuỗi evidence và đường truy vết, không ở chuyện đúng hay sai.
- Engine trả 5 evidence ở hạng 1 ở cả 4 run C6; `base-manual-auto` mở 5 artifact và đúng từ artifact thứ 3 ở cả 4 run (bảng `e4-engine-evidence`, `e4-per-run`).

## 8. Giới hạn

- **Một run.** Không suy rộng thành kết luận về engine (bản đăng ký mục 6). Error analysis theo case là việc của tuần 21.
- **C6 dễ với mốc hằng** (mục 7): thứ tự tie-break đặt `identity` đầu, nên một phương pháp xếp sai lệch ít vẫn có thể đúng Top-1.
- **Kế hoạch tải chung ngày log với dữ liệu phát triển:** kế hoạch `normal-mixed` test nhóm 1 (kế hoạch của run này) dùng chung ngày 30 và 43 với kế hoạch pilot `moodle-normal-mixed-k4-v1`, nền tải của pilot dùng để phát triển engine. Ví dụ: phiên đầu tiên của run này và của run pilot C2 cùng là `user195#13@d30` (báo cáo RCA mục 6).
- **Phần giải thích P (mục 3.3) dựng lại từ luật và output,** không từ giá trị trung gian của engine. Sau đó error analysis tuần 21 đã kiểm bằng phát lại (mục 3.3). Cột "Thuộc về" của bảng cửa sổ áp lại luật lọc và quy cửa sổ của engine (`window_rows`, `attribute` của `rca/baselines.py`; `OwnerMap.resolve` của `graph/ownership.py`) bằng bản chép trong `windows.py`, không gọi code của engine.
- **Đối chiếu evidence với ground truth (mục 3.2) chỉ đọc tên trường;** không có luật chấm evidence đã đăng ký.
- **Thời gian máy không cùng ranh giới I/O** (mục 5) và không phải thời gian của người.

## 9. Dữ liệu và tái lập

Từ `aiops-platform/training/evaluations/final-test-v1/case-study-c6/`:

```bash
python3 collect.py --verify       # kiểm sha256 của 10 file đã chép và 3 incident record đã commit
python3 timeline.py               # out/timeline.svg
cd ../../.. && uv run --frozen python evaluations/final-test-v1/case-study-c6/windows.py   # out/windows.md
```

- **10 file chép nguyên văn từ `~/DATN/final-analysis-v1/work`** (ngoài Git) bằng `collect.py`. Danh sách, đường dẫn gốc và sha256 ở `files-sha256.json`.
  - Kết quả của engine và `base-manual-auto` cho incident matched ở 3 điều kiện, cùng graph của engine ở `rq4-full` và `rq4-trace-keep10` (`rq4-drop-t` không có graph): kiểm với `pipeline/predictions-sha256.json`.
  - `ground-truth.json`: kiểm với `lineage.run_ground_truth_ref` của `rca/rq4-full/detection.json`.
  - `anomalies-fused.parquet` của `rq4-full`: kiểm với `model.inputs.anomalies_sha256` của `rca/rq4-full/rca-engine.json`.
- **Incident record `fused` của 3 điều kiện** đã commit sẵn ở `pipeline/<run>/<điều kiện>/incidents-fused.json`, nên không chép lại. `collect.py` kiểm chúng với `lineage.incident_artifact_ref` của `rca/<điều kiện>/detection.json`.
- **Sai lệch nhỏ so với card:** card ghi mọi file chép phải khớp `predictions-sha256.json`. Index đó chỉ băm thư mục `results/` (prediction), nên ground truth và anomaly được kiểm với sha256 trong lineage của artifact đã commit. Thư mục `results/` cũng không giữ nguyên cấu trúc, vì `.gitignore` của project bỏ qua `results/`: file được đặt theo `files/<điều kiện>/<tên ngắn>`.
