# Tuần 14–15: gây lỗi theo lịch, đáp án niêm phong, runner, pilot 4 case, dataset v0 và Gate M3

> **File này giải thích gì:** phần **gây lỗi, đáp án, dữ liệu và thí nghiệm** của tuần 14 và tuần 15 trong plan. Tuần 14: fault manifest v1 và bộ chạy lịch `fault-schedule.mjs` (task-05), bản ghi đáp án `RunGroundTruth` (task-06), feature pipeline v0 (task-07). Tuần 15: runner thí nghiệm một lệnh (task-01), pilot 4 case MVP (task-03), dataset v0 (task-04), feature pipeline v1 chống lộ đề (task-05), cập nhật evaluation protocol sau pilot (task-06), Gate M3 (task-08). Phần workload bán thực, độ thực v2 và điểm gãy tải (`λ_knee`) nằm ở [`12-week-13-15-semi-real-workload.md`](12-week-13-15-semi-real-workload.md); file này chỉ dẫn sang.
>
> **Nguồn gốc (canonical):**
>
> - [`../plan/weekly/week-14_2026-11-01_to_2026-11-07/`](../plan/weekly/week-14_2026-11-01_to_2026-11-07/weekly-overview.md) card task-05, task-06, task-07
> - [`../plan/weekly/week-15_2026-11-08_to_2026-11-14/`](../plan/weekly/week-15_2026-11-08_to_2026-11-14/weekly-overview.md) card task-01, 03, 04, 05, 06, 08 và [`gate-m3-checklist.md`](../plan/weekly/week-15_2026-11-08_to_2026-11-14/gate-m3-checklist.md)
> - [`../architecture/fault-pilot-report-v1.md`](../architecture/fault-pilot-report-v1.md), [`../architecture/dataset-v0.md`](../architecture/dataset-v0.md), [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md) mục 6.1.1–6.1.2, 7.3, 8.6, 15.3; [`../architecture/telemetry-data-dictionary-v2.md`](../architecture/telemetry-data-dictionary-v2.md) mục 9; [`../architecture/telemetry-and-ground-truth-schema-v1.md`](../architecture/telemetry-and-ground-truth-schema-v1.md) mục 9.2
> - Code: [`../../../aiops-platform/faults/README.md`](../../../aiops-platform/faults/README.md) (`manifests/fault-manifest-v1.json`, `fault-manifest-v2.json`, `fault-schedule.mjs`), [`../../../aiops-platform/experiments/README.md`](../../../aiops-platform/experiments/README.md) (`run-experiment.mjs`, `ledger.jsonl`, `check-dataset.mjs`, `lib/eligibility.mjs`, `verify-raw-ground-truth.mjs`, `datasets/dataset-v0.json`), `aiops-platform/training/src/aiops_training/ground_truth/` (`build.py`, `cases.py`, `validate.py`), `aiops-platform/training/src/aiops_training/features/` (`pipeline.py`, `baseline.py`)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** 03/12/2026. Tuần 14 (lịch canonical 01/11–07/11) làm thật ngày 18–19/11/2026: PR #84 (task-05), #86 (task-06), #87 (task-07) merge 18/11. Tuần 15 (lịch canonical 08/11–14/11) làm thật 19/11–25/11/2026: PR #93 (task-01) merge 20/11; #95 (task-03), #96 (task-08), #97 (task-04), #99 (task-06), #100 (task-05) merge 25/11. Mọi task `Hoàn thành`; trạng thái cả hai tuần vẫn "Đang thực hiện" chỉ vì Gate R điều kiện 5 còn mở (Bách tự dựng stack và giải thích W1–W7), không liên quan nội dung file này.

Đọc trước: [`07-experiment-concepts.md`](07-experiment-concepts.md) mục 3 (fault injection), 4 (ground truth), 6 (run), 9 (chia dữ liệu), 10 (window, feature); [`09-cases-and-workload.md`](09-cases-and-workload.md) mục 1–2 (bốn case MVP theo thiết kế cũ); [`12-week-13-15-semi-real-workload.md`](12-week-13-15-semi-real-workload.md) (profile `normal-mixed`, `healthy-spike`, giới hạn tải).

---

## 0. Đọc nhanh trong một phút

Đến hết tuần 13, nhóm có "đạo cụ" gây lỗi (toxiproxy, LLM stub, `fault-control.mjs`) và người dùng giả lập. Tuần 14–15 biến các đạo cụ đó thành **một kỳ thi có quy chế**:

| Kỳ thi | Trong đồ án | Task |
| --- | --- | --- |
| Đề thi (gây sự cố gì, lúc nào, bao lâu) | Fault manifest + bộ chạy lịch, ghi giờ UTC thật | Tuần 14 task-05 |
| Đáp án niêm phong | `RunGroundTruth`, có kiểm chứng "lỗi có thật sự gây triệu chứng" | Tuần 14 task-06 |
| Bảng số phát cho thí sinh | Feature v0 (tuần 14), v1 chống lộ đề (tuần 15) | Tuần 14 task-07, tuần 15 task-05 |
| Phòng thi tự động, sổ điểm danh không xé trang | Runner một lệnh, ledger chỉ ghi thêm | Tuần 15 task-01 |
| Thi thử để biết đề có "chạy" không | Pilot 4 case MVP, có run trùng cao điểm | Tuần 15 task-03 |
| Ngân hàng đề luyện và đề chọn tham số | Dataset v0: 10 run train/validation | Tuần 15 task-04 |
| Quy chế ghi sẵn trước khi chấm | Evaluation protocol mục 6.1.1 (bảng A–I), 6.1.2 (tập ứng viên) | Tuần 15 task-06 |
| Thanh tra kiểm đáp án | Gate M3: dựng lại từ đầu, đối chiếu đáp án bằng công cụ khác | Tuần 15 task-08 |

Hai câu hỏi hội đồng chắc chắn hỏi, và file này trả lời ở từng bước: **đáp án có đúng không** (lỗi có thật sự xảy ra đúng lúc ghi?) và **có lộ đề không** (AI có "nhìn trộm" đáp án hay dữ liệu chấm không?).

```text
Tuần 14 (18–19/11)                     Tuần 15 (19–25/11)
manifest v1 ─► fault-schedule ─┐       runner ─► pilot 9 run ─► manifest v2 ─► protocol 6.1.1 chốt (23/11 14:20Z)
RunGroundTruth (đáp án) ───────┼─────►    │                                       │
feature v0 ────────────────────┘          └─► Gate M3 (4 run sạch, 23/11)          ▼
                                                                   dataset v0 (10 run) ─► feature v1 + check-leakage
```

Kết quả gọn: cả 4 case C2, C3, C4, C6 **tái lập được** (`case_verification_status = run`); 10/10 slot dataset v0 có run đạt; Gate M3 đạt theo ngoại lệ một người. Nhưng pilot cũng sửa lại khá nhiều điều thiết kế cũ đã đoán (mục 5.6).

---

## 1. Tuần 14 task-05: fault manifest v1 và bộ chạy lịch (PR #84)

**Ý chính:** viết "đề thi" thành một file có phiên bản (fault manifest), và một chương trình bật/tắt lỗi đúng giây, ghi lại **giờ UTC thật** của từng lệnh. Chính nhật ký này, không phải dấu hiệu bất thường, là nguồn của mốc lỗi bắt đầu/kết thúc trong đáp án.

### 1.1. Fault manifest v1

File `aiops-platform/faults/manifests/fault-manifest-v1.json` (schema `fault-manifest.v1`, `manifest_version` 1.0.0). Mỗi case có nhãn đáp án (`fault_type`, thành phần gốc), lệnh bật, lệnh gỡ, thời lượng, điều kiện tiên quyết.

| Case | Mã lỗi, thành phần gốc | Bật | Gỡ | Thời lượng |
| --- | --- | --- | --- | --- |
| C2 | FC, `course` / `course-postgres` | `latency course-to-postgres 200 --jitter 20` (toxiproxy) | `clear course-to-postgres` | 600 s |
| C3 | FD, `ai` / `ai-llm-provider` | `llm set --latency-ms 30000 --jitter-ms 5000` (LLM stub) | `llm reset` | 600 s |
| C4 | FA, `media` / `media-minio` | trễ 300 ms ± 30 ms trên `media-to-minio` **và** `media-worker-to-minio` | `clear` hai proxy | 600 s |
| C6 | FG, `identity` / `identity` | `container pause identity` | `container unpause identity` | 300 s |

Khung thời gian của một run 48 phút (2.880 s): phút 0–6 làm nóng (warm-up, bỏ không chấm), lỗi mặc định bật ở giây 1.080 (phút 18, tương ứng 09:00 của "ngày nén" 24 giờ dồn vào 48 phút), sau khi gỡ giữ ít nhất 600 s hồi phục.

Hai quyết định cần nhớ:

- **C3 chọn 30 s ± 5 s** vì nhỏ hơn giới hạn `AI_COMPLETION_TIMEOUT_MS` = 240 s: job AI sẽ **chậm** chứ không thất bại. Thiết kế cũ (khi đo ở tuần 13) dùng 2.000 ± 500 ms.
- **C6 cần `IDENTITY_SERVICE_TOKEN_TTL_SECONDS=60`** trong container `identity`. TTL là "hạn dùng" của vé thông hành mà `gateway` xin từ `identity`. Mặc định hạn dài nên khi `identity` chết, `gateway` còn chạy bằng vé cũ rất lâu; rút hạn còn 60 s để triệu chứng lộ trong cửa sổ lỗi.

### 1.2. Bộ chạy lịch `fault-schedule.mjs`

```bash
node fault-schedule.mjs validate                          # kiểm manifest
node fault-schedule.mjs plan --case C2                    # in lịch: giây bật, giây gỡ
node fault-schedule.mjs run --case C6 --run-start <UTC> --log runs/<run_id>/faults.jsonl [--align-peak <kế hoạch phát lại>]
```

Lệnh `run` làm bốn việc: kiểm điều kiện tiên quyết (`docker inspect` biến môi trường thật của container), chờ tới mốc, bật, chờ, gỡ. Mỗi việc ghi một dòng JSON có `ts` là giờ UTC thật: `fault.precheck`, `fault.scheduled`, `fault.activate` (kèm `drift_ms`, độ lệch giữa giờ định bật và giờ bật thật), `fault.deactivate`.

**Vì sao phải là giờ UTC thật mà không phải "giây thứ bao nhiêu của run".** Dữ liệu chấm (metric Prometheus, trace Tempo, log Loki) đều đóng dấu thời gian theo đồng hồ thật. Đáp án phải nằm cùng "trục thời gian" với dữ liệu để ghép được incident với lỗi. Nếu chỉ ghi "giây 1.080" thì còn phải cộng với một mốc bắt đầu, thêm một chỗ có thể lệch. (Giải thích lý do là nhận xét của người viết; quy định "ghi UTC thật" là yêu cầu của card.)

**Luôn gỡ lỗi.** Bật lỗi một phần (ví dụ C4 bật được proxy thứ nhất, hỏng ở proxy thứ hai) thì gỡ ngay. Ctrl-C hay SIGTERM luôn gỡ lỗi trước khi thoát (mã 130); tín hiệu lặp lại lúc đang gỡ không cắt ngang. Lý do: một lỗi "sót" sang run sau sẽ làm run sau có triệu chứng mà đáp án không ghi, tức đáp án sai.

**`--align-peak` (đặt lỗi trùng cao điểm).** Đọc kế hoạch phát lại phiên, quét bước 30 s, chọn cửa sổ lỗi có **nhiều phiên bắt đầu nhất**, vẫn giữ warm-up và recovery. Đây là yêu cầu của ADR-007: mỗi case có ít nhất một run lỗi trùng cao điểm tải. Mục đích là thử xem detector có nhầm "đông người" với "có sự cố" không, và lỗi có đổi tính chất khi đông người không (mục 5.3 cho thấy C2 đổi hẳn).

### 1.3. Chạy thử 18/11/2026

Run `w14-t05-fault-trial`: tải nền k6 mức 1 trong 15 phút, chạy lần lượt cả bốn case với cửa sổ rút ngắn 120–150 s. Mọi lệnh thành công, **lệch mốc 0–1 ms**. Kiểm bằng `RunGroundTruth` (mục 2) trên telemetry đã export:

| Case | Bật → gỡ (UTC) | Kiểm chứng | Số đo |
| --- | --- | --- | --- |
| C2 | 05:08:24 → 05:10:24 | đạt | `course-postgres` trung bình 1,9 ms (32.964 lời gọi trước lỗi) → 373 ms (388 lời gọi) |
| C4 | 05:11:24 → 05:13:24 | đạt | `media-minio` 1,3 ms → 369 ms (234 lời gọi) |
| C3 | 05:14:24 → 05:16:54 | đạt | `ai-llm-provider` 1,2 ms → 31,6 s (**3 lời gọi**) |
| C6 | 05:17:54 → 05:20:24 | đạt cả hai kiểm | CPU `identity` tăng 7,67 s trong 5 phút trước, 0 khi pause; 5xx ở gateway từ 05:19 (yên lặng khoảng 70 s) |

**Giới hạn ghi nhận:**

- TTL 60 s gây khoảng **0,05% lỗi 401 giả** ở run không có C6. Card task-05 ghi "chỉ bật cho run C6", nhưng thực hành cuối cùng (lớp `compose.faults.yaml`, runner) đặt TTL 60 s cho **mọi** run thí nghiệm để run khỏe và run lỗi cùng cấu hình. Hai câu này lệch nhau trên giấy; theo code thì là mọi run.
- Mức 1 không có backoff (chờ trước khi thử lại): khi C6 làm request lỗi nhanh, người dùng ảo lặp liên tục khoảng 1.000–1.700 request 5xx/giây. Đây là giới hạn của mức 1, không của lỗi.
- C3 chỉ có 3 lời gọi trong cửa sổ, vừa đủ ngưỡng 3; run thật cần đủ job AI (đây là lý do C3 được kéo dài ở tuần 15).
- Upload trực tiếp từ client lên MinIO không đi qua proxy; C4 chỉ chạm phía server của `media` và `media-worker`.

---

## 2. Tuần 14 task-06: `RunGroundTruth`, đáp án niêm phong của mỗi run (PR #86)

**Ý chính:** mỗi run có một file `ground-truth.json` ghi run nào, tải gì, lỗi gì bật lúc nào, thủ phạm là ai, triệu chứng và đường lan kỳ vọng, và **run có hợp lệ không**. Mốc lỗi lấy từ nhật ký bộ chạy lịch, không suy từ dữ liệu; và nếu lỗi không gây ra triệu chứng tối thiểu thì run bị loại, không bị tính là "AI trượt".

```bash
uv run aiops-training ground-truth --k6-summary <k6-summary.json> --case C2 \
  --fault-log <faults.jsonl> --fault-manifest <manifest> --artifact <thư mục export> --out ground-truth.json
```

Run khỏe bỏ `--case` và `--fault-log`. Mã thoát 0 khi `valid`.

### 2.1. Mỗi trường lấy từ đâu

| Trường | Nguồn | Vì sao |
| --- | --- | --- |
| Workload (profile, seed, cửa sổ tải) | `workload-manifest.json`, `k6-summary.json` | Ghi đúng tải đã chạy, không phải tải định chạy |
| `fault_type`, `root_cause_*`, lệnh bật/tắt | Fault manifest | Một nguồn duy nhất cho nhãn |
| `fault_start`, `fault_end` | `ts` của `fault.activate` / `fault.deactivate` **thành công** | Giờ thật của lệnh, **không suy từ bất thường** |
| `fault_target`, `expected_symptom`, `expected_propagation_path`, `expected_symptom_services` | `ground_truth/cases.py` | Mô tả triệu chứng là kiến thức về case, viết tay, có test |
| `expected_symptom_lag` của C6 | `{min: 0, max: TTL + 30, basis: IDENTITY_SERVICE_TOKEN_TTL_SECONDS}`, TTL đọc từ container lúc precheck | Đọc cấu hình thật, không tin cấu hình khai báo; biên 30 s là giả định |

**Vì sao "không suy từ bất thường" quan trọng.** Nếu mốc lỗi lấy từ lúc dữ liệu bắt đầu xấu, thì đáp án được làm bằng chính loại tín hiệu mà detector dùng. Detector sẽ "khớp đáp án" một cách vòng vo: giống chấm bài bằng chính bài làm. Lấy giờ của lệnh bật thì đáp án độc lập với mọi thuật toán.

### 2.2. Kiểm chứng: lỗi có thật sự gây triệu chứng không

`verification_checks` chạy trên metric đã export:

- **C2, C3, C4** (`dependency_latency_increased`): độ trễ trung bình của thành phần gốc trong cửa sổ lỗi (bỏ 15 s đầu) **≥ 2 lần** mức của 300 s trước lỗi, và có **≥ 3 lời gọi**.
- **C6** (`root_cause_heartbeat_stopped`): bộ đếm CPU của `identity` có tăng trước lỗi và đứng yên khi lỗi; (`symptom_observed_within_lag_window`): bộ đếm lỗi `lms_dependency_error_count_total{dependency_identity="gateway-identity-token"}` tăng trước `fault_start + max_seconds`.

Dùng **tốc độ tăng của bộ đếm** chứ không dùng "còn có mẫu": khi một runtime dừng, Collector vẫn phát lại giá trị cuối khoảng 5 phút, nên "có số liệu" không có nghĩa "còn sống". Giống nhìn đồng hồ đo điện: đồng hồ vẫn hiện số, nhưng số không nhảy thì nhà đã cúp điện.

### 2.3. Trạng thái run

| `run_status` | Khi nào |
| --- | --- |
| `failed` | Thiếu cửa sổ tải (k6 không chạy được) |
| `invalid` | Precheck hỏng; bật/gỡ không trọn; lỗi bị ngắt giữa chừng (`aborted`); khoảng lỗi nằm ngoài khoảng tải; kiểm chứng không đạt; hoặc run lỗi **chưa chạy kiểm chứng** (`verification_not_run`) |
| `valid` | Còn lại |

**Ý nghĩa cho phép chấm:** run `invalid` bị loại khỏi phép chấm, **không** tính là AI bỏ sót. Nếu không có bước này, một lần bật lỗi hụt (ví dụ C3 không có job AI nào) sẽ thành điểm trừ oan cho mọi phương pháp. Ngược lại, kiểm chứng chỉ đòi triệu chứng **tối thiểu ở thành phần gốc**, không đòi triệu chứng lan rộng, nên không "chọn" run dễ cho AI.

### 2.4. Triệu chứng và đường lan dự kiến (bản tuần 14)

| Case | `fault_target` | Triệu chứng dự kiến | Đường lan dự kiến |
| --- | --- | --- | --- |
| C2 | `course-postgres` (phụ thuộc) | Mọi truy vấn của `course` chậm, không span lỗi; route ghi danh, làm quiz chậm | `course-postgres → course → gateway-course → gateway` |
| C3 | `ai-llm-provider` (phụ thuộc) | Job AI chạy lâu, tài liệu trích lâu; lỗi muộn ở cạnh `ai-worker → course` | `ai-llm-provider → ai-worker → ai → course → gateway` |
| C4 | `media-minio` (phụ thuộc) | Upload, thumbnail, đọc media chậm | `media-minio → media → media-worker → gateway-media → gateway` |
| C6 | `identity` (service) | Đăng nhập lỗi ngay; sau khoảng yên lặng mọi route qua gateway lỗi; `identity` im lặng | `identity → gateway-identity-token → gateway → <worker>-identity-token`; `expected_symptom_services = [gateway]` |

Bảng này là **dự đoán trước pilot**. Pilot tuần 15 thu hẹp C3 và C4 và để nhánh worker của C6 ở trạng thái "chưa xác nhận" (mục 5.6). Bằng chứng tuần 14: chạy trên `w14-t05-fault-trial`, cả 4 case đạt (bảng mục 1.3).

Chưa làm ở tuần 14: reset và kiểm tự động trước run, ghi `service_versions` (để cho runner tuần 15).

---

## 3. Tuần 14 task-07: feature pipeline v0 (PR #87)

**Ý chính:** biến dữ liệu đã export thành bảng số theo ô thời gian, để detector đọc. Ngay từ v0, pipeline **không đọc** ground truth, fault manifest hay nhật ký workload.

Lệnh `uv run aiops-training features artifacts/<RUN_ID>` sinh `service_windows.parquet` (mỗi dòng là một ô 60 s × một service, 11 `service.name`), `edge_windows.parquet` (một ô × một cạnh gọi `caller_service → dependency_identity`) và `features-manifest.json` (`feature_version = feature.v0`). Ô dài 60 s, trượt mỗi 15 s.

Các cột chính: `request_rate`, `error_rate`, `latency_p50/p95/p99`, `cpu_usage`, `memory_usage`, `trace_error_rate`, `log_error_rate`, `telemetry_silent` (bảng service); `call_count`, `error_ratio`, `duration_mean`, `duration_p95/p99` (bảng cạnh). Bảng cạnh lấy từ **metric** (đếm đủ mọi lời gọi) thay vì từ span (bị giới hạn số trace khi export); đây là chỗ khác schema v1 mục 11.2. Cột `first_degradation_time` chưa làm.

**`telemetry_silent` ở mức ô:** runtime đã có nhịp tim trước đó nhưng bộ đếm CPU không tăng **suốt 60 s**. Khi `true`, các cột tốc độ, độ trễ, CPU, bộ nhớ để **trống (null), không phải 0**. Lý do: "không đo được" khác "đo được bằng 0"; ghi 0 sẽ làm detector tưởng service rảnh.

Kết quả trên `w14-t05-fault-trial` (15 phút): 59 ô, 649 dòng service, 2.360 dòng cạnh (40 cạnh), chạy khoảng 47 s, bộ nhớ đỉnh khoảng 1,2 GB.

| Case | Cột | Trước lỗi → trong lỗi (trung vị) |
| --- | --- | --- |
| C2 | `course→course-postgres` `duration_mean` | 1,3 ms → 377 ms |
| C4 | `media→media-minio` `duration_mean` | 1,2 ms → 365 ms |
| C3 | `ai-worker→ai-llm-provider` `duration_mean` | 1,2 ms → 31,7 s |
| C6 | `gateway→gateway-identity-token` `error_ratio` | 0 → 1,0; `identity` có `telemetry_silent = true` ở 6 ô |

v0 có lỗ hổng "nhìn tương lai" (span tính theo lúc bắt đầu) và ghi 0 cho modality thiếu; tuần 15 sửa ở v1 (mục 7).

---

## 4. Tuần 15 task-01: runner một lệnh và dòng thời gian một run (PR #93)

**Ý chính:** một lệnh chạy trọn một run từ một "phiếu đặt hàng" có phiên bản (run spec), ghép các công cụ có sẵn, ghi mọi run vào một sổ chỉ được ghi thêm. Nhờ vậy không có run nào "biến mất" và không có run nào chạy với cấu hình lẫn từ shell.

```bash
node aiops-platform/experiments/run-experiment.mjs <spec.json> \
  --compose-env-file docker-compose/.env --confirm-reset aiops-lms
```

### 4.1. Run spec, `run_id`, ledger

- **Run spec** (`run-spec.v1`): split, `repeat_index`, workload (profile, seed, kế hoạch phiên), fault (case, `align_peak`, giây bắt đầu, thời lượng, manifest), môi trường (`service_token_ttl_s = 60`), dữ liệu seed (`small`, 42), `replacement_for_run_id`. Runner **xóa** các biến shell như `PLAN`, `VUS`, `DURATION` để không lẫn cấu hình.
- **`run_id`** = `<split>-<case|healthy>-<profile>-s<seed>-<UTC>`, ví dụ `validation-c4-normal-mixed-s2001-20261123t203506z`. Không bao giờ dùng lại. Runner từ chối seed ngoài khoảng của split (pilot 1–999, train 1000–1999, validation 2000–2999, test 3000–3999).
- **Ledger** (`ledger.jsonl`): dòng `run.started` lúc bắt đầu, `run.finished` lúc kết thúc. Run chết đột ngột chỉ có `run.started`, vẫn thấy khi soát. Không sửa, không xóa dòng; chạy lại thì `run_id` mới và ghi `replacement_for_run_id`. Như sổ nhật ký phòng thí nghiệm không được xé trang. Trên `main` ở `599f9a0`: 80 dòng = 40 run (31 `completed`, 6 `failed`, 3 `aborted`).
- **Mỗi lúc một run:** khóa `runs/.runner.lock` tạo nguyên tử, từ chối khi có container k6 đang chạy (máy khoảng 15 GB RAM).

### 4.2. Dòng thời gian một run

**Trước khi chạy (preflight; trượt thì không tạo gì):** `--confirm-reset` phải khớp tên project (vì reset xóa volume); `run_id` chưa có; nếu là run thay thế thì run bị thay phải có trong ledger, đã trượt gate, cùng split/case/`repeat_index`/profile; không có container k6 đang chạy; RAM trống ≥ 4.000 MB; đĩa ≥ 5.000 MB; ghi commit và cờ "code có sửa chưa commit" (`code_dirty`). Tạo lock, ghi `run-spec.json` và `run.started`.

| Bước | Làm gì | Thời lượng thật |
| --- | --- | --- |
| 1. Reset | `docker compose down --volumes --remove-orphans` rồi `up --build -d --wait` (compose đầy đủ + lớp fault, TTL 60 s); kiểm 13 service `healthy`, lấy dấu vân tay (tài khoản, khóa, ghi danh, hàng đợi) → `reset.json` | khoảng 29 s khi image có sẵn (runbook ước 2–5 phút) |
| 2. Dữ liệu seed | `seed-data.mjs --profile small --seed 42` → `seed-report.json`; mọi run cùng dữ liệu nền | không ghi riêng |
| 3. Kiểm môi trường | `docker inspect identity` (TTL đúng 60, không bị pause); `clear`, `llm reset` để không còn lỗi sót | vài giây |
| 4. Workload | `run-k6.sh profile`; k6 dựng sẵn người dùng ảo 1–2 phút; runner chờ dòng `workload_start` (tối đa 600 s). **Mốc này là giây 0** | 2.880 s (48 phút) |
| 4b. Lịch lỗi (song song) | `fault-schedule.mjs run --run-start <workload_start>` | theo bảng dưới |
| 5. Gỡ lỗi | `clear`, `llm reset`, `unpause identity`; **luôn chạy**, kể cả khi lỗi hay bị ngắt | vài giây |
| 6. Gate thực thi | `pass` khi reset + seed thành công, môi trường đúng, k6 thoát 0 hoặc 99, `dropped_iterations` = 0, lịch lỗi thoát 0, gỡ thành công | |
| 7. Export ngay | Metric, trace, log ra Parquet, cửa sổ = cửa sổ k6 + 30 s | 9–17 phút (`normal-mixed`, Gate M3); 60–80 phút (`healthy-spike`) |
| 8. Kiểm chất lượng | `quality-report.json`: `pass` / `partial` / `fail` | |
| 9. Đáp án | `RunGroundTruth` + `verification_checks` | |
| 10. Feature | `features telemetry/` | khoảng 1 phút |
| Kết thúc | `run-manifest.json` (commit, cấu hình, mốc từng bước, 3 gate), ledger `run.finished`, gỡ lock | |

Bên trong 48 phút workload (lịch mặc định, fault manifest v2):

```text
giây  0 ────── 360 ──────────── 1.080 ═══ lỗi ═══╗ ─────── hồi phục ─────── 2.880
      warm-up     trước lỗi (khỏe)   C2 600 s → 1.680   recovery C2 1.200 s
      (bỏ)        720 s              C3 900 s → 1.980   recovery C3   900 s
                                     C4 600 s → 1.680   recovery C4 1.200 s
                                     C6 300 s → 1.380   recovery C6 1.500 s
```

Đoạn "trước lỗi" 720 s đủ dài cho mốc 300 s của kiểm chứng đáp án và đoạn tham chiếu 10 phút của các baseline SimpleRCA, BARO. Một giờ thật của ngày nén = 120 s chạy.

**Tổng thời gian một run:** Gate M3 đo được từ 1 giờ 0 phút 44 giây tới 1 giờ 8 phút 38 giây; runbook ước 1,2–1,5 giờ, run `healthy-spike` tới khoảng 2,3 giờ (vì export trace lâu).

**Vì sao export ngay, không để sau:** telemetry chỉ giữ 24 giờ, và bước reset của run sau **xóa sạch** dữ liệu của run trước. Vì cùng lý do, kiểm đối chiếu đáp án của Gate M3 phải chạy trước run kế tiếp (mục 9).

**Khi bị ngắt** (Ctrl-C, SIGTERM, mất terminal): dừng k6 bằng `docker stop -t 90` để k6 kịp ghi tóm tắt, gửi SIGTERM cho lịch lỗi (tự gỡ), chạy bước gỡ lỗi, ghi `aborted`, giữ artifact và `RunGroundTruth`, không export. Chạy trong `tmux`.

### 4.3. Bằng chứng ngày 19/11/2026

| Run | Kết quả | Ý nghĩa |
| --- | --- | --- |
| `pilot-healthy-normal-mixed-s11-…084224z` | Đủ bước, 68 phút; gate thực thi `pass` (1.349 phiên, lỗi 0,08%, p95 38 ms); đáp án `valid`; chất lượng `fail` vì export log Loki hết timeout 15 s khi máy hết swap | Sửa: runner truyền `--export-timeout-s 60` |
| `pilot-c2-normal-mixed-s12-…095053z` | Lỗi bật lệch 31 ms so với `workload_start` + 1.080 s; `course-postgres` 1,1 → 288 ms; gate thực thi `fail` vì k6 bỏ 1 phiên admin (chỉ dựng sẵn 2 người dùng ảo admin) | Đúng luật: run không dùng. Sau đó nâng số người dùng ảo dựng sẵn |
| `pilot-c2-normal-mixed-s13-…110230z` | Gửi SIGINT 60 s sau khi lỗi bật: toxic được gỡ, ledger `aborted`, đáp án `invalid` (`fault_aborted`), không còn lock | Chứng minh "luôn gỡ lỗi" |

Hai run đầu tiên cùng ngày (08:28Z, 08:31Z) `failed` vì chưa nạp dữ liệu seed sau reset; đã sửa ở `f39b4ba`. Cả hai vẫn nằm trong ledger.

**Vì sao `dropped_iterations` = 0 là điều kiện cứng, kể cả ở run lỗi.** Bỏ phiên nghĩa là k6 hết người dùng ảo dựng sẵn, kế hoạch phiên bị lệch: tải thật khác tải ghi trong đáp án.

Lưu ý thời điểm: bước tự export lại khi trace có vấn đề (`trace-recheck`) có trong code hiện tại nhưng thêm ở **tuần 19** (xem [`17`](17-week-19-freeze-and-preregistration.md) mục 4), không thuộc tuần 15.

---

## 5. Tuần 15 task-03: pilot 4 case MVP (PR #95)

**Ý chính:** chạy thật từng case dưới tải bán thực để xem chuỗi nhân quả có xảy ra không, đo độ trễ từ lúc bật lỗi tới khi thấy triệu chứng, rồi chốt cường độ và thời lượng vào fault manifest v2. Kết quả: cả 4 case chạy được, nhưng 3/4 case có triệu chứng khác thiết kế cũ.

### 5.1. Thiết lập

- **9 run pilot.** Đợt 1 (20/11): C6, C2, C3, C4 theo lịch mặc định của manifest v1. Đợt 2 (23/11): 1 run khỏe đối chứng và 4 run trùng cao điểm (C2 trên `healthy-spike`, ba case còn lại trên `normal-mixed`). Seed 21–29. Run pilot **không thuộc dataset**, không vào kết quả cuối.
- **Bộ đo triệu chứng** `aiops-training symptoms`: cửa sổ trượt 15 s trên metric 5 s, so với 300 s trước lỗi. Vượt ngưỡng khi độ trễ ≥ 2 lần trước lỗi **và** tăng ≥ 50 ms; bộ đếm lỗi vượt cả 3 lần tốc độ trước lỗi lẫn ô đông nhất trước lỗi. Phải vượt ở hai ô 15 s không chồng nhau liên tiếp (lọc sự kiện lẻ). Độ trễ ghi là **cận trên**: sai số tới 15 s cộng độ trễ thu thập.
- **Run khỏe đối chứng** `pilot-healthy-normal-mixed-s21-…025936z`: chạy bộ đo của cả 4 case trên 2 cửa sổ lỗi giả → 36/38 tín hiệu `not_observed`, 2 `no_traffic`. Nghĩa là các độ trễ đo ở run lỗi **không phải dao động tự nhiên** của tải.

### 5.2. C6: dừng `identity` (FG)

Cấu hình chốt: pause 300 s; TTL 60 s cho **mọi** run.

**Chuỗi thật (lịch mặc định, `pilot-c6-normal-mixed-s22-…065500z`):**

- Đăng nhập qua gateway bị cắt sau 5 s (timeout của gateway): 88 span lỗi trong lỗi, p50 5.000 ms; span lỗi đầu ở 1,2 s, bộ đo metric thấy ở 15 s.
- Gateway xin vé dịch vụ thất bại: span lỗi đầu ở 10 s, metric thấy ở 20 s (891 span lỗi, lỗi ngay, p50 0,17 ms). Sau đó mọi route qua gateway trả 5xx.
- 889/892 trace lỗi **không tới service đích**: 853 chỉ có span gateway; 36 có span `identity` ghi ngay sau `fault_end` (request nằm chờ trong socket suốt lúc pause); 3 trace sớm tới được `course` bằng vé cũ còn hạn.
- Phía người dùng: 295 phiên `auth_failed`, 13 `too_many_errors`, lỗi request cả run 9,7%.
- Tín hiệu bắt buộc đủ: `lms_dependency_error_count_total{gateway-identity-token}` tăng 166; 892 dòng log `dependency.failure` khớp `span_id` 892/892.

**Cao điểm** (`pilot-c6-normal-mixed-s29-…073605z`, 281 phiên bắt đầu trong cửa sổ): span lỗi vé đầu ở 1,2 s, metric 10 s; gateway 5xx ở 15 s; 1.158/1.163 trace lỗi dừng ở gateway; 305 `auth_failed`, 29 `too_many_errors`, lỗi 12,5%.

**Khoảng yên lặng thật là 10–20 s (mặc định) và 1,2–10 s (cao điểm), không phải 70–74 s.** Con số 70–74 s đến từ smoke ở tuần 13 (và khoảng 70 s ở chạy thử tuần 14). Lý do khác nhau: gateway làm mới vé theo chu kỳ (khi vé qua 50% hạn), nên lúc vé hết hạn sau khi `identity` bị pause rơi vào bất kỳ đâu trong 0–60 s, tùy "pha" của chu kỳ. Smoke trúng pha muộn, pilot trúng pha sớm. Cả hai đều nằm trong cận kỳ vọng [0, TTL + 30] = [0, 90] s của đáp án.

**Đừng nhầm "khoảng yên lặng" với cờ `telemetry_silent`:**

| | Khoảng yên lặng | `telemetry_silent` |
| --- | --- | --- |
| Đo cái gì | Thời gian từ lúc `identity` dừng tới lúc **người dùng** thấy lỗi rộng (vé gateway còn hạn) | `identity` ngừng "thở": bộ đếm CPU không tăng |
| Độ dài ở C6 | 10–20 s (mặc định), 1,2–10 s (cao điểm) | Gần bằng thời gian pause: 305–310 s |
| Là gì | Một đặc điểm của case (khó cho RCA: thủ phạm im lặng trước khi có triệu chứng) | Cờ chất lượng dữ liệu (`quality-report`: không tăng quá 30 s) và cột feature (mức ô) |

Trong 9 run pilot, chỉ hai run C6 bị gắn `telemetry_silent:identity`; 7 run còn lại không gắn nhầm.

**Khác catalogue:** nhánh "worker cũng mất vé dần" (`<worker>-identity-token`) **chưa xác nhận**: chỉ `ai-worker` lỗi đúng 1 lần ở 30 s (run cao điểm), không đủ kéo dài để tính là triệu chứng. Vé của worker chưa hết hạn trong 300 s, hoặc worker không gọi `identity` trong lúc đó.

Phát hiện phụ: bản nháp ghi 892/892 vì script đối chiếu so `span_kind` phân biệt hoa thường (`server` khác `SERVER`); đã sửa và đếm lại thành 889/892.

### 5.3. C2: trễ `course` → PostgreSQL (FC)

Cấu hình chốt: toxic 200 ms ± 20 ms trên `course-to-postgres`, 600 s; không chỉnh theo profile.

**`normal-mixed`** (`pilot-c2-normal-mixed-s23-…075709z`): truy vấn của `course` trung bình 1,3 → 289 ms, span p50 0,74 → 205 ms, **không có span lỗi**; `gateway → course` chậm cùng lúc; 16/16 thao tác tăng ≥ 2 lần. Độ trễ triệu chứng **10 s**. Ngoài đường request: chỉ khi có job AI thì `ai-worker → course` chậm tới 1,6 s/lời gọi, lộ ở 300 s. Người dùng: không phiên bỏ ngang (2 phiên "mất kiên nhẫn").

**Trùng cao điểm `healthy-spike`** (`pilot-c2-healthy-spike-s26-…040552z`, 1.877 phiên bắt đầu trong cửa sổ, đỉnh 685 học viên đồng thời): **lỗi đổi tính chất, thành cạn pool kết nối**.

- Phút đầu 56% request lỗi; từ phút 2 tới hết lỗi 75–81%, chủ yếu **504 `DEPENDENCY_TIMEOUT`** (19.926 lần) khi gateway hết 5 s chờ; 2.054 phiên `too_many_errors`.
- Cơ chế: database có số "đường dây" cố định. Mỗi truy vấn giữ dây thêm khoảng 200 ms; khi đông người, mọi dây bận, truy vấn xếp hàng: span `course → PostgreSQL` p50 0,6 ms → 60,7 s. `course` vẫn chạy truy vấn sau khi gateway bỏ cuộc, nên hàng đợi không giảm.
- Hồi phục: phút đầu sau `fault_end` còn 15% lỗi, từ phút 2 về 0–0,2%.
- Trace mất ≥ 43% (50.923 trace ứng viên, vượt ngân sách 20.000 lúc đó). Đây là mầm của lỗi export trace ở cao điểm, được sửa ở tuần 19 (export v2, xem [`17`](17-week-19-freeze-and-preregistration.md) mục 3.2).

Xử lý: giữ cường độ; manifest v2 ghi triệu chứng kỳ vọng theo profile, gồm cả 504 khi trên `healthy-spike`. Dataset v0 chỉ đặt lỗi trên `normal-mixed`; slot validation trùng cao điểm chọn C2 trên `normal-mixed` (giây 1.260–1.860, 582 phiên). Giới hạn: không có metric pool kết nối, nên dữ liệu không phân biệt được "pool cạn" với "DB chậm".

### 5.4. C3: LLM chậm (FD)

Cấu hình chốt: stub trễ 30.000 ms + ngẫu nhiên 0–5.000 ms, không lỗi; thời lượng **900 s** (v1 là 600 s).

**Triệu chứng (lịch mặc định, `pilot-c3-normal-mixed-s24-…090256z`):** traffic tới nhà cung cấp LLM **thưa và muộn**: 20 phiên giảng viên tạo job AI cả run, 9 job trong cửa sổ lỗi; job đầu tới ở 264 s sau `fault_start`, vì mỗi phiên giảng viên phải tạo khóa, bài, upload, đồng bộ tài liệu mất 3–4 phút trước khi tạo job. Job dồn ở `ai-worker` (message `run-ai-job` chưa xác nhận xong lên 2) từ **275 s**; lời gọi `chat/completions` hoàn tất đầu tiên ở **305 s**; 11 lời gọi, trung bình 32,4 s. Run cao điểm (`…s27…`): **70 s** và **100 s**, 15 lời gọi, trung bình 32,1 s.

**Kết cục: job vẫn hoàn tất.** 30–35 s nhỏ hơn 240 s nên **không** `FAILED`, **không** `WORKER_INTERRUPTED`. Giảng viên chỉ chờ (101 lần đọc trạng thái); request lỗi 0,08%, p95 43 ms. `extract-ai-document` không đổi (42 ms) vì bước trích tài liệu không gọi LLM. `ai-worker → course` không vượt ngưỡng.

**Sửa đáp án:** đường lan kỳ vọng chỉ còn `ai-llm-provider → ai-worker`; `ai`, `course`, `gateway` không có triệu chứng. Câu cũ "`course` lỗi muộn" chỉ đúng khi trễ vượt 240 s.

**Vì sao kéo lên 900 s.** Job AI đầu tiên sau phút 18 ở 8 run pilot đến ở 14, 24, 111, 230, 264, 291, 329, 458 s (458 s là run C6, vì C6 chặn đăng nhập). Với 600 s, job ở 329 s + 30 s LLM + khoảng 40 s phát hiện → khoảng 400 s, chỉ còn khoảng 3 phút. 900 s giữ biên khoảng 8 phút. Không tăng số phiên giảng viên tạo job vì mọi run đã có 3–15 job trong 900 s kể từ phút 18. Điều kiện còn lại: C3 chỉ kịp lộ nếu job đầu đến trước giây 720 của cửa sổ lỗi (900 − 35 − 10 − 135).

Hệ quả phụ: với 900 s, `--align-peak` của C3 chỉ đặt được muộn nhất ở giây 1.380 (quét trong [360, 2.880 − 600 − 900]), nên slot giây 1.620 của run cao điểm pilot **không tái tạo được** với v2; độ trễ 70/100 s không lặp lại đúng.

Sự cố: run mặc định mất span vì **Tempo bị hệ điều hành giết do hết bộ nhớ** giữa export (đỉnh 1.018/1.024 MiB) → nâng Tempo lên 1,5 GiB; tín hiệu bắt buộc của C3 lấy từ run cao điểm (đủ 14.079/14.079 trace).

### 5.5. C4: trễ `media` → MinIO (FA)

Cấu hình chốt: 300 ms ± 30 ms trên **cả** `media-to-minio` và `media-worker-to-minio`, 600 s.

**Triệu chứng (mặc định, `pilot-c4-normal-mixed-s25-…095927z`):** upload thưa: 4 lượt trong 300 s trước lỗi, 27 lượt trong lỗi. Mọi thao tác MinIO khoảng 300 ms (`get-object` 598 ms vì đọc hai lần); `presign-upload` không đổi (ký URL tại chỗ). Span `media → MinIO` p50 1,2 → 302 ms, không lỗi. Độ trễ **100 s** (`media → MinIO`), **110 s** (`gateway → media`), **155 s** (`media-worker` tạo thumbnail). Cao điểm: 25 s, 35 s, 25 s. Độ trễ đến từ **lượt upload đầu tiên đến muộn**, không từ bản thân lỗi. Người dùng: lỗi 0,12%, p95 43 ms.

**Bỏ chuỗi "job dọn media":** chuỗi "media `PENDING` kẹt → job dọn xóa media" **không lộ**, đúng như dự đoán:

- job dọn chạy lúc 02:00 ngày nén = phút 4 của run, trước cửa sổ lỗi;
- media chỉ bị coi là bỏ dở sau `MEDIA_UPLOAD_EXPIRES_SECONDS` 900 s cộng 15 phút ân hạn, dài hơn phần run còn lại;
- trễ 300 ms làm upload chậm chứ không hỏng.

Nên C4 được viết lại là **"upload chậm và worker tạo thumbnail chậm"**; lan ra ngoài đường request là `media-worker`. `RunGroundTruth` của C4 vốn không ghi chuỗi job dọn nên không phải sửa đáp án. Probe `ping` của health check tới MinIO cũng chậm 294–299 ms ngay từ đầu lỗi; không lọc thì C4 có "triệu chứng" không do người dùng, nên tuần 15 thêm bộ lọc nhiễu `noise.v1` (mục 7).

### 5.6. Case theo catalogue → case thật sau pilot

Bảng này đối chiếu với mô tả case trong [`09-cases-and-workload.md`](09-cases-and-workload.md) mục 1.2 và 2 (viết ngày 17/11, trước pilot).

| Case | Theo catalogue / file 09 | Thật sau pilot (manifest v2, protocol 6.1.1 bảng I) |
| --- | --- | --- |
| C2 | "Mọi thao tác học chậm", không lỗi; proxy chèn trễ chưa có | Đúng ở `normal-mixed` (1,3 → 289 ms, độ trễ 10 s). **Trùng cao điểm `healthy-spike` thì cạn pool**: 75–81% request 504. `ai-worker → course` chỉ lộ khi có job AI (300 s). Vai "case đối chứng dễ" giữ nguyên |
| C3 | Job AI treo, tài liệu "đang trích" mãi; kết cục có thể `FAILED` / `WORKER_INTERRUPTED`; `course` thấy lỗi muộn | **Job chậm nhưng vẫn hoàn tất**, người dùng không thấy lỗi; trích tài liệu không đổi. Đường lan chỉ `ai-llm-provider → ai-worker`. Độ trễ 275/305 s do job đến muộn. **Lỗi kéo 900 s** |
| C4 | "Tệp vừa upload biến mất", lỗi lộ muộn qua job dọn media | **Bỏ chuỗi job dọn**. Thành "upload chậm và thumbnail chậm"; độ trễ 100/110/155 s (mặc định), 25/35 s (cao điểm) |
| C6 | Đăng nhập lỗi ngay; sau **70–74 s** mọi trang 504; worker hỏng dần; mới chạy smoke | Khoảng yên lặng **10–20 s** (1,2–10 s ở cao điểm); mọi route qua gateway 5xx; nhánh worker **chưa xác nhận**; đã chạy 2 run pilot, 1 validation, 1 Gate M3, đều `valid` |

Cả 4 case đạt 5 điều kiện vào campaign (injector tái lập được, có triệu chứng ngoài đường request, có tín hiệu bắt buộc, `RunGroundTruth` hợp lệ, tham số đã đóng băng) → `case_verification_status = run`. `K = 4`, `R = 5`. C1, C5, C7 (Target) không vào vì chưa có injector.

**Kiểm thời lượng lỗi đủ dài (quy tắc mục 7.3).** Lỗi phải kéo dài hơn "độ trễ lớn nhất + 10 s thu thập + 135 s (độ trễ báo cho phép lớn nhất của tập ứng viên detector)":

| Case | Cần tối thiểu | Thời lượng lỗi | Kết quả |
| --- | --- | --- | --- |
| C2 | 300 + 10 + 135 = 445 s | 600 s | đạt |
| C3 | 329 + 35 + 10 + 135 = 509 s | 900 s | đạt |
| C4 | 155 + 10 + 135 = 300 s | 600 s | đạt |
| C6 | 20 + 10 + 135 = 165 s | 300 s | đạt |

Mọi 9 run pilot: gate thực thi `pass`, đáp án `valid`, chất lượng `partial` (16/129 truy vấn tìm kiếm Tempo chạm giới hạn ở 8 run `normal-mixed`; cộng `telemetry_silent` ở C6; log trùng ở 3 run). **Không thêm** hai profile khỏe đối chứng (`upload media peak`, `AI job healthy`): run khỏe `normal-mixed` đã có 7–11 lời gọi LLM và 16–31 lượt upload trên cửa sổ lỗi giả mà bộ đo không báo nhầm.

---

## 6. Tuần 15 task-04: dataset v0 (PR #97)

**Ý chính:** gom 10 run thành "ngân hàng đề": train (run khỏe, để học "thế nào là bình thường") và validation (khỏe + lỗi, để chọn ngưỡng, cửa sổ). Ba tập được tách nhau ở **ba tầng**: ngày log Moodle, seed, `run_id`; và có script kiểm tự động.

### 6.1. Luật chia ngày log `day-split-v1`

Chỉ dùng **phần xây** của log Moodle (ngày 0–59); hold-out (ngày 60–90) không vào tập nào (chỉ để kiểm độ thực, xem [`12`](12-week-13-15-semi-real-workload.md)).

- Xếp 60 ngày theo số phiên giảm dần, chia kiểu **rắn bò** theo thứ tự test, validation, train, train, validation, test, … Mỗi tập 20 ngày. Giống chia đội bóng: lần lượt chọn người giỏi nhất, để không đội nào mạnh hẳn.
- **Vì sao không cắt khối liền:** số phiên tăng theo học kỳ (ngày 0–19 cao nhất 832 phiên, ngày 40 có 1.376). Cắt ba khối liền thì ba tập có tải rất khác nhau.
- **Ngày đông nhất (40) vào test**, để báo động giả khi tải cao được đo ở tải thật cao nhất. Train và validation thấy tải thấp hơn một chút: lệch về phía **bất lợi** cho phương pháp.
- Trong mỗi tập: `normal-mixed` = 4 ngày gần trung vị; `healthy-spike` = 4 ngày đông nhất.
- Luật được ghi vào code (`DAY_SPLIT` trong `load/tools/replay-plan.mjs`) **trước** khi sinh kế hoạch.

**Ngoại lệ có điều kiện:** kế hoạch validation `normal-mixed` có đỉnh 2,43 phiên/s, vượt giới hạn 1,96 (vì ngày 6 và 13 cùng thứ trong tuần, cùng đợt đăng nhập khoảng 12:00). Nhóm **không đổi luật chọn ngày sau khi thấy số**, mà giữ kế hoạch với điều kiện run khỏe validation phải đạt tiêu chí "khỏe". Kết quả: đạt (p95 lớn nhất 0,091 s, phản hồi ngoài mong đợi 0,16%, phiên bỏ ngang 0,47%).

### 6.2. Seed và slot

| Tập | Run | Profile | Seed |
| --- | --- | --- | --- |
| train | 2 khỏe | `normal-mixed` | 1001, 1002 |
| train | 2 khỏe | `healthy-spike` | 1003, 1004 |
| validation | 1 khỏe | `normal-mixed` | 2002 |
| validation | 1 khỏe | `healthy-spike` | 2003 |
| validation | lỗi C2, C3, C4, C6 (`repeat_index` 1) | `normal-mixed` (C2 `align_peak`) | **cùng** 2001 |

- **Run lỗi các case cùng lần lặp dùng cùng seed**, để khác biệt giữa các case chỉ đến từ lỗi, không từ tải.
- **Run thay thế giữ seed của slot.** Bản khai báo ban đầu ghi sai "seed mới", trái protocol mục 8.6; sửa ngày 24/11. Run thay thế duy nhất đã chạy cùng seed nên không đổi run nào.
- Train có 2 run mỗi profile (thay vì 1) để thấy được dao động của "bình thường".
- Phần test của dataset v0 chỉ khai báo, đã bị thay bằng `dataset-v1` (22 slot) ở tuần 19.

### 6.3. Kết quả

Hàng đợi chạy 23/11 09:14Z → 24/11 01:48Z, mỗi lúc một run. **10/10 slot có run đạt**: gate thực thi `pass`, `RunGroundTruth` `valid`, chất lượng `partial` (lý do được nhận). Mọi run giữ slot chạy trên commit sạch. Độ phủ trace (trace thu được ÷ request k6 đã gửi) 0,989–0,996, trên mức tối thiểu 0,98. 9/10 giữ đủ trace; run `validation-healthy-healthy-spike-s2003-…123352z` chỉ giữ 52,5% (mẫu đều theo thời gian) vì ngân sách export lúc đó là 20.000 trace; sau run này ngân sách nâng lên 60.000 (`ebbae7f`). C6 validation: khoảng `telemetry_silent:identity` bắt đầu sớm hơn `fault_start` 0,04 s, kết thúc muộn hơn `fault_end` 4,96 s, nằm trong biên −5 s/+30 s được nhận.

### 6.4. Sáu run không giữ slot và các chỗ lệch luật được ghi

| Run | Chuyện gì | Ghi nhận |
| --- | --- | --- |
| 4 run `failed` ở bước dữ liệu seed + 1 run `aborted` ở reset | Worktree mới chưa `pnpm install` trong `lms/`; hỏng **trước** khi có workload | Chạy lại bằng spec cũ, `run_id` mới. Luật "hỏng trước workload thì không tính là run bị thay" được **đặt sau khi chạy**; ghi rõ là đặt sau |
| `train-healthy-healthy-spike-s1003-…134927z` | Bị ngắt **chủ động** lúc 14:04Z (sau khoảng 14 phút) để dùng ngân sách trace mới | Thay bằng run cùng seed `…224223z` (`replacement_for_run_id`). Ghi là **lệch câu chữ protocol mục 8.6** (mục 8.6 chỉ cho chạy lại khi gate trượt, không nói tới ngắt chủ động). Quyết định đưa ra trước khi run có export hay kết quả mô hình nào |

Run s2003 không export lại được với ngân sách mới vì reset của run sau đã xóa Tempo; nó đạt gate nên theo mục 8.6 **không được thay**, giữ slot với trace là mẫu 52,5%. Hệ quả ghi trước: báo động giả của detector dùng trace trên `healthy-spike` validation đo trên mẫu 52,5%.

### 6.5. Kiểm tự động `check-dataset.mjs`

Báo lỗi khi: trùng ngày log, seed (kể cả seed của run bị thay trong ledger) hoặc `run_id` giữa các tập; có ngày thuộc hold-out; seed sai khoảng; run lỗi cùng tập và lần lặp khác seed; sha256 kế hoạch không khớp; run không chạy đúng kế hoạch của tập (`plan_sha256` trong ledger); run của slot không `completed`/`pass`/`valid`/`pass|partial`; chuỗi thay thế không khớp ledger; run lỗi lọt vào train; **test đã chạy**; vi phạm luật nhận run `partial` (`lib/eligibility.mjs`). `--require-complete` thêm kiểm độ phủ.

Giới hạn tự nhận: script **không phát hiện** run chạy lại mà không khai trong manifest; phải soát ledger bằng tay (nhận ra qua cùng tập, profile, seed và trạng thái `failed`/`aborted`).

---

## 7. Tuần 15 task-05: feature v1 chống lộ đề (PR #100)

**Ý chính:** nâng v0 để chạy đúng trên run 48 phút có lỗi, và chặn ba đường lộ đề: dùng dữ liệu "tương lai", học "bình thường" từ tập chấm, và để cột đáp án lọt vào bảng số.

### 7.1. Thay đổi so với v0

| Thay đổi | Lý do (số đo) |
| --- | --- |
| `noise.v1`: bỏ route `/ready`, `/health` khỏi metric HTTP, bỏ thao tác `ping` khỏi metric phụ thuộc | Ở pilot C6, `request_rate` của `scheduler` ở v0 là 0,2 req/s toàn probe (v1 = 0). Ở pilot C4, `ping` tới MinIO chậm 294–299 ms ngay đầu lỗi |
| Span tính vào ô chứa **lúc kết thúc** (`end_time`), không phải lúc bắt đầu | Trạng thái lỗi của span chỉ biết khi span kết thúc; v0 để ô "thấy" lỗi của span còn chạy sau `window_end` |
| **Cắt theo độ trễ thu thập**: chỉ giữ ô có `window_end` ≤ min(`time_end`, mốc bắt đầu truy vấn export − 10 s); độ trễ thu thập (`available_after_s`) metric 10 s, trace 3 s, log 2 s | Một ô chỉ "đủ dữ liệu" sau `window_end` + độ trễ thu thập. Ô chưa đủ dữ liệu sẽ trông như tụt traffic |
| Modality thiếu → null, không phải 0 | v0 ghi 0, số 0 lọt vào bước học như quan sát thật |
| Cột `warmup` (bước học bỏ), `traces_truncated`; bảng mới `queue_windows.parquet` (hàng đợi RabbitMQ: ready, unacked, consumers) | Cạnh bất đồng bộ (C3 job dồn ở hàng đợi) không thấy được ở bảng cạnh |
| Ánh xạ tên lệch `notification-rabbitmq` → `notification-worker-rabbitmq` | Code `notification` chưa sửa |

### 7.2. Học "bình thường" chỉ trên train khỏe

- `fit-baseline --dataset dataset-v0.json`: đọc **chỉ** slot có tập `train` và không có case. Thiếu feature của một run train thì **từ chối**, không âm thầm học trên tập nhỏ hơn. Tính trung vị và độ phân tán bền (MAD) theo từng (bảng, khóa, cột).
- Validation và test chỉ **áp** tham số (`apply-baseline`), không học lại. Robust z = (giá trị − trung vị) / (1,4826 × MAD): đo "lệch bao nhiêu so với bình thường" mà không bị vài điểm lạ kéo lệch.

### 7.3. `check-leakage`: kiểm lộ đề tự động

Báo vi phạm (mã thoát 1) khi:

- một `run_id` nằm ở hai tập;
- baseline học trên run không phải train khỏe, hoặc trên dataset khác;
- metadata baseline không khớp file thật (`fit_inputs_sha256`, sha256 `features-manifest.json` của từng run học, sha256 dataset manifest);
- bảng feature có cột đáp án: `fault_*`, `root_cause_*`, `expected_*`, `scenario_id`, `case_id`, `repeat_index`, `split`;
- phiên bản feature hay lọc nhiễu không đồng nhất;
- có ô có `window_end` vượt mốc cắt.

Mỗi loại có **test cố ý vi phạm** (`tests/test_baseline_leakage.py`). Review độc lập (24/11) bắt hai lỗi: `check-leakage` lúc đầu **tin metadata tự khai** (sửa để đối chiếu sha256 thật); `fit-baseline` phải bỏ run train có lỗi.

### 7.4. Số đo trên dataset v0

- `features` thoát 0 ở 10/10 run. Export bắt đầu sớm hơn `time_end` 28,7–29,5 s nên mỗi run mất 2–3 ô cuối (tổng 28); còn 191 ô, 2.101 dòng service, 4.584 dòng hàng đợi (24 hàng đợi), 7.258 dòng cạnh (38 cạnh; 2 run có 36 cạnh, 6.876 dòng). Chỉ run validation C6 có 16 ô im lặng của `identity`.
- Run 48 phút: 61,0–62,3 s, bộ nhớ đỉnh 1.700–1.732 MB (cần khoảng 2 GB RAM trống). `fit-baseline` 3,4 s, 146 MB, đọc đúng 4 run train khỏe. `check-leakage`: không lỗi.
- Giới hạn: mất 2–3 ô cuối mỗi run vì export bắt đầu trước `time_end`; đề xuất export chờ `time_end` + 10 s (để tuần sau).

Cửa sổ 30 s và luật thang đo khi MAD = 0 được thêm ở tuần 16, xem [`14-week-16-anomaly-detection.md`](14-week-16-anomaly-detection.md).

---

## 8. Tuần 15 task-06: protocol sau pilot, chốt giá trị và loại E7 (PR #99)

**Ý chính:** ghi mọi giá trị rút ra từ pilot vào evaluation protocol **trước** khi chạy bất kỳ detector hay RCA nào trên validation, mỗi giá trị trỏ về `run_id` pilot làm nguồn. Mốc chốt cuối: 23/11/2026 21:20 +07 (14:20Z).

### 8.1. Mục 6.1.1: chín bảng giá trị đã chốt

| Bảng | Chốt gì | Ví dụ giá trị |
| --- | --- | --- |
| A. Phase và lịch lỗi | Độ dài run, warm-up, pre-fault, thời lượng lỗi, recovery, khoảng chấm | 2.880 s; 360 s; 720 s; C2 600, C3 900, C4 600, C6 300 s; chấm giây 360–2.880 |
| B. Workload | Profile, `λ_knee`, giới hạn tải, số run khỏe mỗi tập, không thêm profile đối chứng | `λ_knee` ≥ 5,6 phiên/s (cận dưới); train 2, validation 1, test 3 run khỏe mỗi profile |
| C. Cường độ lỗi | Tham số từng case | 200 ms, 30 s + 0–5 s, 300 ms, pause + TTL 60 s |
| D. Độ trễ triệu chứng, khoảng yên lặng | Số đo pilot và kiểm quy tắc 7.3 | Bảng mục 5.6 |
| E. Timeout | Timeout gateway 5.000 ms, lấy vé 3.000 ms, LLM 240.000 ms; biên so với cường độ lỗi | LMS đóng băng nên không chỉnh timeout theo pilot |
| F. Thu thập và chất lượng | Bước metric 5 s, độ trễ thu thập, ngân sách trace, ngưỡng `telemetry_silent`, **luật nhận run `partial`**, ngưỡng kiểm đáp án | Nhận `partial` khi: trace chỉ bị cắt kết quả tìm kiếm mà không bỏ vì ngân sách; bỏ vì ngân sách **chỉ ở run khỏe**; log trùng ≤ 0,1%; `telemetry_silent:identity` ở C6 trong [`fault_start` − 5 s, `fault_end` + 30 s]. Độ phủ trace < 0,98 thì chỉ loại phần chấm dùng trace |
| G. Lọc nhiễu | `noise.v1` cho mọi run, biến thể, baseline | |
| H. Slot trùng cao điểm | Cách đặt, slot validation, yêu cầu cho test | C2 validation giây 1.260–1.860 |
| I. Case vào campaign | `K = 4`, `R = 5`, giới hạn ghi kèm từng case | Bốn case `run`; C1, C5, C7 không vào |

**Ghi trung thực về thứ tự.** Hai run khỏe validation (09:18Z và 12:33Z ngày 23/11) chạy **trước** mốc chốt. Luật (2) của bảng F (nhận run khỏe bị bỏ trace vì ngân sách) được đặt **sau khi** xem thống kê export của run `healthy-spike` validation, và chính luật này cho run đó được nhận. Protocol ghi rõ điều này, kèm lập luận: đây là luật **chất lượng dữ liệu**, đặt trước mọi feature hay detector trên validation, không chọn theo kết quả phát hiện.

### 8.2. Mục 6.1.2: tập ứng viên cho validation chọn

Khai báo 23/11 (`detection-candidates.v1`), trước khi chấm detector nào:

- Bước cửa sổ **cố định 15 s** (bằng 3 mẫu metric 5 s).
- Độ dài cửa sổ {30, 60} s; persistence (phải bất thường bao nhiêu ô liên tiếp) {3, 4} với cửa sổ 30 s, {5, 6} với cửa sổ 60 s; ngưỡng robust z {3, 4, 5} → **12 tổ hợp**.
- Độ trễ báo cho phép `late_tolerance` = cửa sổ + (persistence − 1) × 15 s ∈ {60, 75, 120, 135} s. Số 135 s này là số đã dùng ở bảng kiểm thời lượng mục 5.6.
- **Luật chọn viết trước:** báo động giả ≤ 1 incident/giờ; trong các tổ hợp đạt, ưu tiên nhiều run lỗi khớp nhất → ít báo động giả hơn → `late_tolerance` nhỏ hơn → ngưỡng lớn hơn.
- **Vì sao tập nhỏ:** validation chỉ có 4 run lỗi + 2 run khỏe, tỉ lệ bắt lỗi chỉ có 5 mức (0/4 tới 4/4). Càng nhiều tổ hợp càng dễ chọn trúng nhiễu.
- Bản nháp dùng persistence {2, 3}; review chỉ ra là không lọc được sự kiện lẻ (một sự kiện đơn lẻ đã nằm trong 2 ô 30 s chồng nhau), nên đổi.

Tập này được mở rộng thành `detection-candidates.v2` ngày 25/11 (tuần 16), xem [`14`](14-week-16-anomaly-detection.md).

### 8.3. E7 ra khỏi kế hoạch

Thử nghiệm người (E7) bị bỏ từ **19/11/2026** (ghi vào protocol mục 15.3, commit `73126e8` ngày 23/11): không có người tham gia ngoài hai thành viên, mà người dựng testbed không hợp lệ vì đã biết case và đáp án. RQ6 (so với cách người truy vết) dựa trên E1, E2, E4 với `base-manual-auto` (chương trình mô phỏng SRE làm đúng quy trình). Tuần 19 xác nhận lại là "không áp dụng" (xem [`17`](17-week-19-freeze-and-preregistration.md) mục 5.5).

---

## 9. Tuần 15 task-08: Gate M3 theo ngoại lệ một người (PR #96)

**Ý chính:** plan đòi hai thành viên đổi case cho nhau, mỗi người tự chạy và xác nhận đáp án của người kia. Giai đoạn này Bách làm một mình, nên Gate được làm theo ngoại lệ: dựng lại từ môi trường sạch **chỉ theo runbook**, và xác nhận đáp án bằng **một công cụ viết khác ngôn ngữ, truy vấn thẳng dữ liệu thô**. Độc lập ở đây là **độc lập về code, không độc lập về người**.

### 9.1. Cách làm

- **Môi trường sạch:** worktree mới `wt-w15-t08` từ nhánh task-03 (`eeeb714`), không có `node_modules`, `.venv`, `.env`, dữ liệu Moodle, kế hoạch phiên. Dữ liệu Moodle tải lại từ nguồn công khai, khớp md5 và sha256; kế hoạch phiên dựng lại có sha256 trùng `plan_sha256` trong ledger.
- **4 run lỗi** C2, C3, C4, C6 (tập pilot, seed 31–34, `normal-mixed`, lịch mặc định manifest v2).
- **Checklist commit ở `909a6ce` trước run đầu tiên**; không sửa tiêu chí sau khi chạy.
- **Công cụ đối chiếu** `verify-raw-ground-truth.mjs` (JavaScript, không gọi code đáp án Python), chạy ngay sau mỗi run, trước khi run sau reset:
  1. `fault_start`/`fault_end` trùng `ts` của `fault.activate`/`fault.deactivate` (≤ 1 ms); thành phần gốc trùng `fault.scheduled` và manifest.
  2. Prometheus: độ trễ trung bình ≥ 2 lần 300 s trước lỗi (bỏ 15 s đầu, bỏ `ping`), lệch đầu tiên nằm trong cửa sổ lỗi; C6: CPU `identity` đứng yên, lỗi vé tăng.
  3. Tempo (TraceQL): span của thành phần gốc chậm hoặc lỗi.
  4. Loki (C6): log `dependency.failure`.

Kết quả ghi vào `raw-verification.json`.

### 9.2. Kết quả (23/11/2026)

| Case | `run_id` | Giờ (UTC) | Thực thi / chất lượng / đáp án | Đối chiếu thô |
| --- | --- | --- | --- | --- |
| C2 | `pilot-c2-normal-mixed-s31-20261123t140747z` | 14:07–15:16 | `pass` / `partial` / `valid` | 6/6: Postgres 1,4 → 293 ms, lệch đầu 5 s sau `fault_start`; span 0,7 → 205,6 ms |
| C3 | `pilot-c3-normal-mixed-s32-20261123t151656z` | 15:16–16:21 | `pass` / `partial` / `valid` | 6/6: 21 lời gọi LLM theo metric, 23 span; trung bình 32,3 s; trước lỗi 0 lời gọi |
| C4 | `pilot-c4-normal-mixed-s33-20261123t162228z` | 16:22–17:25 | `pass` / `partial` / `valid` | 6/6: MinIO 1,4 → 337–338 ms; trước lỗi chỉ 8 lời gọi; lệch đầu 120 s vì lời gọi thưa |
| C6 | `pilot-c6-normal-mixed-s34-20261123t172546z` | 17:25–18:26 | `pass` / `partial` / `valid` | 7/7: CPU `identity` 5,46 s → 0; 873 lỗi vé; 500 span lỗi (giới hạn tìm kiếm 500); 878 log `dependency.failure`; im lặng 310 s |

- Cả 4 run trên commit `e5e67c5`, cây sạch; **không chạy lại run nào**. Lệch mốc đáp án so với nhật ký lỗi: 0 ms.
- **Chi tiết C3:** lời gọi LLM đầu tiên trong lỗi bắt đầu ở +323 s, nhưng Prometheus thấy lệch đầu tiên ở +400 s (lời gọi thứ hai), vì hàm `increase()` không tính giá trị khởi tạo của một chuỗi đếm mới xuất hiện. Đây cũng là lý do metric đếm 21 còn Tempo thấy 23.
- Mục 4 và 12 "đạt kèm ghi chú": tiêu chí mục 4 viết sai định dạng `reset.json` (file không ghi lệnh compose) → dùng bằng chứng thay thế (`runner.log`, `steps.reset`). Mục 14: runbook thiếu bước đối chiếu độc lập → đã thêm vào runbook mục 3.

**Giới hạn ghi trung thực:** một người vừa viết công cụ vừa chạy run. Bằng chứng C3 yếu hơn: cả code đáp án lẫn công cụ đối chiếu đều đạt nhờ nhánh dự phòng "trước lỗi không có lời gọi thì trong lỗi ≥ 0,1 s", vì job AI hiếm. Mốc trước lỗi của C4 mỏng (8 lời gọi, 16 span) nhưng tỉ lệ khoảng 250 lần nên kết luận vững. Artifact run không commit; bằng chứng là dòng ledger và checklist.

---

## 10. Chống lộ đề và giữ đáp án đúng: tổng hợp theo từng bước

**Ý chính:** không có một "chốt chặn" duy nhất; mỗi bước chặn một kiểu sai khác nhau. Đây là bảng nên thuộc khi bảo vệ.

| Bước | Rủi ro nếu không có | Cách chặn | Ai/cái gì kiểm |
| --- | --- | --- | --- |
| Bộ chạy lịch | Đáp án lệch giờ thật; lỗi sót sang run sau | Ghi `ts` UTC thật của lệnh, `drift_ms` 0–1 ms; luôn gỡ lỗi khi ngắt | Nhật ký `faults.jsonl`, test |
| `RunGroundTruth` | Đáp án làm từ chính tín hiệu detector dùng; run bật lỗi hụt thành "AI trượt" oan | Mốc lỗi từ nhật ký lệnh, không từ bất thường; `verification_checks` → run `invalid` bị loại | Code đáp án Python + Gate M3 đối chiếu bằng JavaScript |
| Runner, ledger | Run hỏng bị giấu; chạy lại đến khi đẹp; cấu hình lẫn từ shell | Ledger chỉ ghi thêm; `run_id` không dùng lại; thay run chỉ khi gate trượt, cùng seed; xóa biến shell; ghi commit + `code_dirty` | `check-dataset.mjs`, soát ledger |
| Pilot | Chọn cường độ/thời lượng theo kết quả AI | Mọi giá trị chốt từ bộ đo triệu chứng, **trước khi có detector/RCA nào chạy trên validation**; run pilot không vào dataset | Protocol 6.1.1 ghi `run_id` nguồn và mốc 14:20Z |
| Dataset | Cùng ngày log hoặc cùng seed xuất hiện ở train và test | `day-split-v1`, khoảng seed theo tập, hold-out đứng ngoài; kiểm trùng ngày, seed, `run_id`; test chưa được chạy | `check-dataset.mjs` |
| Feature v1 | Nhìn dữ liệu "tương lai"; cột đáp án lọt vào bảng; học "bình thường" từ tập chấm | Span theo `end_time`; cắt theo độ trễ thu thập; `fit-baseline` chỉ train khỏe; sha256 đối chiếu | `check-leakage` + test cố ý vi phạm |
| Protocol | Đổi luật sau khi thấy kết quả | Tập ứng viên và luật chọn viết trước; ghi rõ chỗ nào đặt sau (luật (2) bảng F, luật run hỏng trước workload) | Lịch sử commit của protocol |
| Gate M3 | Đáp án sai do lỗi trong chính code đáp án | Công cụ khác ngôn ngữ, truy vấn thẳng dữ liệu thô; checklist commit trước | `raw-verification.json` |

Nhận xét của người viết: điểm mạnh nhất để trình bày là **đáp án không bao giờ suy từ dữ liệu**, và **mọi chỗ lệch luật đều được ghi**, kể cả lệch nhỏ (ngắt run s1003, luật đặt sau khi chạy). Điểm yếu thật là mọi kiểm "độc lập" đều do một người làm.

---

## 11. Những gì đã thay đổi so với thiết kế ban đầu

| Thiết kế cũ (07, 08, 09 ngày 17/11) | Thực tế sau tuần 14–15 | Lý do |
| --- | --- | --- |
| [`07`](07-experiment-concepts.md) mục 3: `fault-control.mjs` là nguồn `fault_start` | Nguồn là nhật ký của **`fault-schedule.mjs`** (`fault.activate`/`fault.deactivate`), vốn gọi `fault-control.mjs` | Cần ghi giờ UTC thật và gỡ lỗi khi ngắt |
| 07 mục 6: thời lượng từng pha chưa chốt | Run 2.880 s; warm-up 360 s; pre-fault 720 s; lỗi từ giây 1.080; C2/C4 600 s, C3 900 s, C6 300 s; recovery ≥ 600 s | Pilot đo độ trễ triệu chứng, kiểm quy tắc 7.3 |
| 07 mục 6, 09 mục 2.4: C6 yên lặng 70–74 s; đăng nhập "504 ngay" | Yên lặng 10–20 s (1,2–10 s cao điểm); đăng nhập bị gateway cắt sau 5 s, metric thấy ở 15 s | Vé gateway làm mới theo chu kỳ; 70–74 s chỉ là một pha của smoke |
| 07 mục 7: `run_id` dạng `exp-media-minio-latency-r03` | `<split>-<case\|healthy>-<profile>-s<seed>-<UTC>`; `repeat_index` 0 pilot/khỏe, 1 validation, 2–5 test | Runner cần duy nhất, truy ra seed và tập |
| 07 mục 8: artifact ở `artifacts/<run_id>/`, `RunGroundTruth` "làm tuần 14" | Mỗi run ở `aiops-platform/experiments/runs/<run_id>/` (spec, manifest, reset, seed, workload, `faults.jsonl`, telemetry, feature, đáp án, `raw-verification.json`); ledger commit, `runs/` không commit | Runner tuần 15 |
| 07 mục 9: số run khỏe mỗi tập chưa chốt; pilot "mỗi case một run" | Train 2, validation 1, test 3 run khỏe mỗi profile; pilot 9 run (4 mặc định + 4 cao điểm + 1 khỏe), cộng 4 run Gate M3 | Thấy dao động; ADR-007 đòi run trùng cao điểm |
| 07 mục 9: bốn quy tắc chống lộ đề | Thêm quy tắc chia **ngày log Moodle** (`day-split-v1`) và hai script kiểm tự động | Workload bán thực dùng log thật: cùng ngày log ở hai tập là lộ đề |
| 07 mục 10: cột `http_error_rate`, `dep_error_rate_max`; bảng cạnh có "thời điểm lỗi đầu"; `telemetry_silent` chưa thử với `identity` | Tên thật `error_rate`, `error_ratio`, `duration_mean`…; ba bảng (service, cạnh, hàng đợi); `first_degradation_time` chưa làm; `telemetry_silent` đã thấy ở mọi run C6 | Cài thật ở v0, v1 |
| 07 mục 10, [`08`](08-ai-rca-design.md) mục 2.2: cửa sổ 60 s trượt 15 s "giá trị khởi điểm" | Bước 15 s cố định; độ dài {30, 60} s và persistence, ngưỡng do validation chọn trong 12 tổ hợp | Protocol 6.1.2 |
| 09 mục 2.2: C3 có thể `FAILED`/`WORKER_INTERRUPTED`, `course` lỗi muộn | Job chậm nhưng hoàn tất; đường lan chỉ `ai-llm-provider → ai-worker`; lỗi 900 s | Cường độ 30–35 s < timeout 240 s; job đến muộn |
| 09 mục 2.3: C4 "tệp biến mất" qua job dọn | Bỏ chuỗi job dọn; C4 = upload chậm, thumbnail chậm | Job dọn chạy phút 4, hạn 900 s + 15 phút dài hơn run |
| 09 mục 2.1: C2 chỉ là "DB chậm" | Ở `healthy-spike` thành **cạn pool**, 75–81% request 504 | Pilot trùng cao điểm |
| 09 mục 2.4: worker mất vé dần | Nhánh worker chưa xác nhận | Chỉ 1 lỗi ở `ai-worker`, không đủ kéo dài |
| 07 mục 11.5, 09: E7 "Target", chốt người tham gia trước tuần 15 | E7 ra khỏi kế hoạch (19/11/2026) | Không có người tham gia hợp lệ |
| 09 mục 6: Gate M3 do hai thành viên đổi case | Ngoại lệ một người: dựng lại sạch + công cụ đối chiếu độc lập về code | Giai đoạn Bách tự bắt kịp |

---

## 12. Nối với câu hỏi nghiên cứu và bằng chứng E1–E8

**Phần này đóng góp gì cho báo cáo.** Tuần 14–15 không cho ra kết quả AI nào; nó cho ra **cái nền để mọi kết quả sau có nghĩa**:

| Bằng chứng | Tuần 14–15 cung cấp gì |
| --- | --- |
| E1 (phát hiện, báo động giả) | Run khỏe hai profile, run trùng cao điểm, khoảng chấm (giây 360–2.880), độ trễ báo cho phép, tập ứng viên detector viết trước |
| E2 (khoanh vùng so baseline) | Đáp án thủ phạm của từng run; đoạn trước lỗi 720 s đủ cho đoạn tham chiếu 10 phút của SimpleRCA/BARO |
| E3 (quan sát thiếu, giả thuyết chính ở tuần 19) | Luật nhận trace theo độ phủ ≥ 0,98; phát hiện mất trace ở C2 cao điểm (dẫn tới export v2) |
| E4 (chi phí) | Chuỗi nhân quả thật của từng case, ví dụ C6: 889/892 trace lỗi dừng ở gateway, thủ phạm im lặng |
| E5 (ablation) | Bảng hàng đợi (cạnh bất đồng bộ), `telemetry_silent` là tín hiệu riêng |
| E8 (case study C6) | Khoảng yên lặng thật 10–20 s, nhánh worker chưa xác nhận |
| E7 | Bị loại (mục 8.3) |

Với các câu hỏi nghiên cứu: RQ1 (nhiều nguồn telemetry) cần ba bảng feature và luật null cho modality thiếu; RQ2 (đồ thị) và RQ3 (thời gian) cần đường lan và độ trễ triệu chứng đo thật; RQ6 (so với người) giờ dựa trên `base-manual-auto` thay cho E7.

### Câu hội đồng có thể hỏi

1. **"Làm sao biết đáp án đúng, lỗi có thật sự xảy ra đúng lúc ghi?"**
   Mốc lỗi lấy từ giờ thật của lệnh bật/tắt (lệch 0–1 ms), không suy từ dữ liệu. Mỗi run lỗi còn phải qua `verification_checks` (ví dụ C2: Postgres 1,4 → 293 ms); không đạt thì run bị loại. Gate M3 đối chiếu lại bằng một công cụ JavaScript truy vấn thẳng Prometheus/Tempo/Loki: 4/4 run đạt, lệch mốc 0 ms.

2. **"Gate M3 một người làm thì độc lập ở chỗ nào?"**
   Độc lập về code, không về người: hai bộ code khác ngôn ngữ, cùng ra một kết luận từ dữ liệu thô; môi trường dựng lại từ sạch theo runbook; checklist commit trước run đầu. Đây là ngoại lệ đã ghi, không phải Gate đầy đủ; bằng chứng C3 yếu hơn (dựa vào nhánh "trước lỗi không có lời gọi").

3. **"Kéo C3 lên 900 s có phải để AI dễ đạt không?"**
   Không. Quyết định đưa ra 23/11 trước mốc 14:20Z, khi chưa có detector hay RCA nào chạy trên validation. Căn cứ là thời điểm job AI đầu tiên đến ở 8 run pilot (tới 329 s, hoặc 458 s khi bị chặn đăng nhập) và quy tắc 7.3 (cần ≥ 509 s). Cường độ không đổi.

4. **"Feature có lộ đáp án không?"**
   Pipeline không đọc đáp án hay fault manifest; `check-leakage` báo lỗi nếu có cột `fault_*`, `root_cause_*`, `expected_*`…, nếu baseline học trên run không phải train khỏe, nếu metadata không khớp sha256 thật, hoặc nếu có ô vượt mốc cắt theo độ trễ thu thập. Mỗi luật có test cố ý vi phạm.

5. **"Thiết kế nói C6 yên lặng 70–74 s, sao giờ là 10–20 s?"**
   70–74 s là một lần smoke. Vé của gateway làm mới theo chu kỳ, nên lúc vé hết hạn sau khi `identity` dừng rơi vào 0–60 s tùy pha. Pilot đo 10–20 s (mặc định), 1,2–10 s (cao điểm); tất cả trong cận [0, 90] s của đáp án. Khoảng yên lặng khác cờ `telemetry_silent` (305–310 s).

---

## Tóm tắt

- **Fault manifest + `fault-schedule.mjs`** (tuần 14): 4 case có phiên bản; bật/tắt đúng giây, ghi giờ UTC thật (lệch 0–1 ms), luôn gỡ lỗi khi ngắt; `--align-peak` đặt lỗi vào lúc đông nhất.
- **`RunGroundTruth`**: mốc lỗi từ nhật ký lệnh, không từ bất thường; `verification_checks` loại run bật lỗi hụt (`invalid` ≠ AI trượt).
- **Feature v0** (60 s, bước 15 s) không đọc đáp án; v1 thêm `noise.v1`, span theo `end_time`, cắt theo độ trễ thu thập, null cho modality thiếu, bảng hàng đợi, `fit-baseline` chỉ train khỏe, `check-leakage`.
- **Runner**: một lệnh từ reset → seed → workload 48 phút + lịch lỗi → gỡ → gate → export → chất lượng → đáp án → feature → ledger; khoảng 1 giờ mỗi run `normal-mixed`, tới khoảng 2,3 giờ với `healthy-spike`. Ledger chỉ ghi thêm (40 run trên `main` ở `599f9a0`).
- **Pilot 9 run**: 4 case `run`. C6 yên lặng 10–20 s (không phải 70–74 s); C2 trùng cao điểm `healthy-spike` thành cạn pool, 75–81% request 504; C3 job vẫn hoàn tất, lỗi kéo 900 s; C4 bỏ chuỗi job dọn, thành upload và thumbnail chậm.
- **Dataset v0**: 10 slot (train 4 khỏe, validation 2 khỏe + 4 lỗi cùng seed 2001), `day-split-v1` rắn bò, 10/10 đạt; 6 run không giữ slot và mọi chỗ lệch luật đều được ghi.
- **Protocol 6.1.1–6.1.2**: chín bảng A–I chốt trước mốc 23/11 14:20Z; 12 tổ hợp ứng viên detector với luật chọn viết trước; E7 ra khỏi kế hoạch.
- **Gate M3** đạt theo ngoại lệ một người: 4 run sạch, đối chiếu bằng `verify-raw-ground-truth.mjs`, "độc lập về code chứ không về người".

## Câu hỏi tự kiểm tra

1. Vì sao `fault_start` lấy từ nhật ký `fault.activate` mà không lấy từ lúc metric bắt đầu xấu?
   <details><summary>Đáp án</summary>Nếu đáp án lấy từ tín hiệu bất thường thì nó được làm bằng chính loại dữ liệu detector dùng, chấm bài bằng bài làm. Giờ thật của lệnh bật độc lập với mọi thuật toán, và nằm cùng trục thời gian UTC với metric, trace, log.</details>

2. Run lỗi có `verification_checks` không đạt thì bị xử lý thế nào, và vì sao không tính là AI trượt?
   <details><summary>Đáp án</summary>Run thành <code>invalid</code> và bị loại khỏi phép chấm. Lỗi không gây ra triệu chứng tối thiểu ở thành phần gốc thì không có gì để phát hiện; tính là trượt sẽ trừ điểm oan mọi phương pháp. Kiểm chứng chỉ đòi triệu chứng tối thiểu, không đòi lan rộng, nên không chọn run dễ.</details>

3. Vì sao kiểm C6 dùng tốc độ tăng của bộ đếm CPU thay vì "còn có mẫu hay không"?
   <details><summary>Đáp án</summary>Khi runtime dừng, Collector vẫn phát giá trị cuối khoảng 5 phút, nên vẫn có mẫu. Bộ đếm CPU không tăng mới là dấu hiệu service ngừng chạy.</details>

4. Kể các bước của một run theo thứ tự, và vì sao phải export ngay sau run?
   <details><summary>Đáp án</summary>Preflight → reset (khoảng 29 s) → dữ liệu seed → kiểm môi trường → workload 2.880 s cùng lịch lỗi → gỡ lỗi → gate thực thi → export → kiểm chất lượng → <code>RunGroundTruth</code> → feature → <code>run-manifest.json</code> và ledger. Export ngay vì telemetry chỉ giữ 24 giờ và reset của run sau xóa sạch dữ liệu.</details>

5. Khoảng yên lặng của C6 đo được bao nhiêu, vì sao khác 70–74 s, và nó khác cờ <code>telemetry_silent</code> thế nào?
   <details><summary>Đáp án</summary>10–20 s ở lịch mặc định, 1,2–10 s ở cao điểm. Vé gateway (TTL 60 s) làm mới theo chu kỳ nên lúc hết hạn rơi vào 0–60 s tùy pha; smoke trúng pha muộn. Khoảng yên lặng là thời gian trước khi người dùng thấy lỗi rộng; <code>telemetry_silent</code> là cờ báo <code>identity</code> ngừng "thở", kéo dài gần bằng thời gian pause (305–310 s).</details>

6. Vì sao C2 trùng cao điểm `healthy-spike` cho 504 hàng loạt, trong khi ở `normal-mixed` chỉ chậm?
   <details><summary>Đáp án</summary>Mỗi truy vấn giữ kết nối database lâu thêm khoảng 200 ms; khi đông người mọi kết nối của pool bận, truy vấn xếp hàng (span tới PostgreSQL p50 60,7 s), gateway hết 5 s chờ và trả 504. 75–81% request lỗi. Ở <code>normal-mixed</code> pool còn chỗ nên chỉ chậm (1,3 → 289 ms).</details>

7. Vì sao C3 kéo từ 600 s lên 900 s, và điều kiện nào còn có thể làm C3 không kịp lộ?
   <details><summary>Đáp án</summary>Job AI đầu tiên sau phút 18 đến muộn tới 329 s; với 600 s chỉ còn khoảng 3 phút sau khi có triệu chứng. Quy tắc 7.3 cần 329 + 35 + 10 + 135 = 509 s. Nếu job đầu đến sau giây 720 của cửa sổ lỗi thì triệu chứng vẫn không kịp lộ; trường hợp đó ghi trong ledger, không nới khoảng chấm.</details>

8. Luật `day-split-v1` chia ngày log thế nào và vì sao ngày đông nhất vào test?
   <details><summary>Đáp án</summary>Chỉ dùng ngày 0–59, xếp theo số phiên giảm dần, chia rắn bò test, validation, train, train, validation, test…, mỗi tập 20 ngày, để ba tập có tải tương đương (số phiên tăng theo học kỳ nên cắt khối liền sẽ lệch). Ngày đông nhất (40) vào test để báo động giả được đo ở tải cao nhất, lệch về phía bất lợi cho phương pháp.</details>

9. Vì sao các run lỗi validation của bốn case dùng chung seed 2001?
   <details><summary>Đáp án</summary>Để khác biệt giữa các case chỉ đến từ lỗi, không từ workload. Run thay thế cũng giữ seed của slot để quy tắc này vẫn đúng.</details>

10. Feature v1 chặn "nhìn tương lai" bằng những cách nào?
    <details><summary>Đáp án</summary>Span tính vào ô chứa lúc kết thúc; metric và log chỉ lấy mẫu trong ô; chỉ giữ ô có <code>window_end</code> ≤ min(<code>time_end</code>, mốc bắt đầu truy vấn − 10 s), theo độ trễ thu thập metric 10 s, trace 3 s, log 2 s. <code>check-leakage</code> báo lỗi nếu có ô vượt mốc cắt.</details>

11. Chỗ nào trong dataset v0 lệch luật và được xử lý ra sao?
    <details><summary>Đáp án</summary>Run <code>train-healthy-healthy-spike-s1003-…134927z</code> bị ngắt chủ động để dùng ngân sách trace mới: ghi là lệch câu chữ mục 8.6, thay bằng run cùng seed. Luật "hỏng trước workload thì không tính là run bị thay" được đặt sau khi chạy. Luật (2) bảng F (nhận run khỏe bỏ trace vì ngân sách) đặt sau khi xem thống kê export. Cả ba được ghi rõ.</details>

12. Gate M3 khác Gate M3 theo plan ở đâu, và giới hạn của nó là gì?
    <details><summary>Đáp án</summary>Plan đòi hai thành viên đổi case và xác nhận đáp án của nhau. Thực tế một người dựng lại từ worktree sạch theo runbook, chạy 4 run, đối chiếu bằng <code>verify-raw-ground-truth.mjs</code> (JavaScript, truy vấn thẳng dữ liệu thô). Giới hạn: độc lập về code, không về người; bằng chứng C3 dựa vào nhánh "trước lỗi không có lời gọi"; mốc trước lỗi của C4 mỏng (8 lời gọi).</details>
