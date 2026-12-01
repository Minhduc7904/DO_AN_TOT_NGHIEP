# Pilot report RCA MVP: demo end-to-end 4 case cho Gate M4 (v1)

| Trường | Nội dung |
| --- | --- |
| Trạng thái | Bằng chứng Gate M4, tuần 18 ([task-08](../plan/weekly/week-18_2026-11-29_to_2026-12-05/task-08_run-m4-demo-and-pilot-report.md)) |
| Ngày chạy | 01/12/2026, 11:40–16:52 UTC |
| Môi trường | Clone sạch ở commit `46b4ff2` theo [checklist môi trường sạch](../guides/m4-clean-environment-checklist-v1.md) |
| Dữ liệu | 4 run demo mới, split `pilot` (seed 41), `fault-manifest-v2`, kế hoạch phiên pilot mặc định; không thuộc dataset |
| Kết quả máy đọc | `aiops-platform/training/evaluations/m4-demo-v1/` (manifest lần chạy, quality report, incident record, `RcaIncidentResult` của 8 phương pháp, evaluation artifact phát hiện và RCA) |

## 0. Giới hạn đọc trước

- **Không phải số đánh giá.** 4 run, mỗi case một run; Top-1 chỉ có 5 mức. Bảng ở mục 4 cho thấy pipeline chạy đúng từ đầu tới cuối, không ước lượng độ chính xác. Số đánh giá (E1–E8) đo trên split test ở tuần 20.
- **Case do chính người làm chọn.** Gate M4 của plan v0.4 yêu cầu "A chạy case do B chọn, B chạy case do A chọn". Giai đoạn tự bắt kịp không có người thứ hai, nên thay bằng chạy lại từ môi trường sạch (ngoại lệ ghi ở overview tuần 18). 4 case là 4 case của catalogue có trong testbed (C2, C3, C4, C6), lịch fault mặc định của `fault-manifest-v2`.
- **Không mới với engine.** Engine được phát triển trên run pilot của cùng 4 case và chọn trên validation của cùng 4 case. Run demo là run mới (seed 41 chưa dùng), nhưng cùng kịch bản. Không sửa engine hay config đã freeze theo kết quả demo.

## 1. Cách chạy

Mỗi case một lệnh runner thí nghiệm (reset stack, nạp dữ liệu seed, workload `normal-mixed` 48 phút, lịch fault, export và ground truth của runner), rồi đối chiếu ground truth với dữ liệu thô của backend (`verify-raw-ground-truth`), rồi **pipeline một lệnh** `aiops-training analyze --k6-summary … --with-baselines`:

- pipeline **tự export** telemetry từ stack vào thư mục riêng (không đọc bản export của runner);
- quality → feature 30 s → robust z → detector `fused` (`detector-e1.v1`) → incident (`incident-e1.v1`) → RCA engine (`rca-engine.v1`) → 7 baseline đã freeze (`rca-e2.v1`) trên cùng incident;
- pipeline không đọc ground truth. Đối chiếu với `RunGroundTruth` là bước riêng sau khi chạy (`evaluate-detection`, `evaluate-rca` của gói `evaluation`, script `aiops-platform/experiments/specs/m4-demo/evaluate-demo.sh`).

| Case | `run_id` | Fault bắt đầu (UTC) | Run | Gate thực thi | Ground truth | Quality (runner / pipeline) |
| --- | --- | --- | --- | --- | --- | --- |
| C2 | `demo-c2-normal-mixed-s41-20261201` | 11:58:50 | `completed` | `pass` | `valid` | `partial` / `pass` |
| C3 | `demo-c3-normal-mixed-s41-20261201` | 13:14:15 | `completed` | `pass` | `valid` | `partial` / `pass` |
| C4 | `demo-c4-normal-mixed-s41-20261201` | 14:36:46 | `completed` | `pass` | `valid` | `partial` / `pass` |
| C6 | `demo-c6-normal-mixed-s41-20261201` | 15:54:17 | `completed` | `pass` | `valid` | `partial` / `partial` |

Không run nào hỏng, không phải chạy lại. Quality `partial` của runner đều do trace `truncated` (mục 5); `partial` của pipeline ở C6 là `telemetry_silent:identity`, đúng dấu hiệu của C6 (`docker pause identity`).

## 2. Thời gian

| Bước | C2 | C3 | C4 | C6 |
| --- | ---: | ---: | ---: | ---: |
| Runner: reset + seed | 34 s | 42 s | 43 s | 42 s |
| Runner: workload (gồm fault) | 49,0 phút | 49,0 phút | 49,0 phút | 49,0 phút |
| Runner: export + quality + ground truth + feature | 13,2 phút | 18,4 phút | 13,8 phút | 11,5 phút |
| Pipeline: export từ stack | 11,4 phút | 13,3 phút | 12,9 phút | 14,5 phút |
| Pipeline: quality | 23,8 s | 23,4 s | 23,6 s | 24,0 s |
| Pipeline: feature 30 s | 17,0 s | 17,4 s | 16,7 s | 17,4 s |
| Pipeline: robust z, detector (2), incident | 0,9 s | 0,9 s | 0,9 s | 0,9 s |
| Pipeline: RCA engine (gồm dựng graph) | 1,4 s | 1,4 s | 1,4 s | 1,3 s |
| Pipeline: 7 baseline (BARO ≈ 17 s) | 19,0 s | 19,1 s | 18,7 s | 18,4 s |

Một case từ đầu tới cuối khoảng 1 giờ 15 phút; cả 4 case 5 giờ 12 phút. Phần phân tích sau export khoảng 1 phút mỗi run; export trace từ Tempo chiếm phần lớn thời gian của pipeline.

## 3. Phát hiện

| Case | Phát hiện | Độ trễ phát hiện | Báo động giả | Triệu chứng đầu của incident |
| --- | --- | ---: | ---: | --- |
| C2 | có | 79 s | 0 | `course` |
| C3 | có | 595 s | 0 | `ai-worker` |
| C4 | có | 84 s | 0 | `gateway` |
| C6 | có | 68 s | 0 | `gateway` |

Mỗi run đúng một incident, đều khớp fault (`evaluations/m4-demo-v1/detection.json`). Độ trễ của C3 dài vì triệu chứng chỉ xuất hiện khi job AI đầu tiên gọi LLM sau khi fault bật (giới hạn đã biết của C3, detection-validation-report-v1 mục 8.3).

## 4. RCA: hạng của root cause theo phương pháp

| Phương pháp | C2 (`course`) | C3 (`ai`) | C4 (`media`) | C6 (`identity`) | Top-1 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **RCA engine** | 1 | 1 | 1 | 1 | 4/4 | 1 |
| `base-manual-auto` | 1 | 1 | 1 | 1 | 4/4 | 1 |
| Graph-aware simple | 1 | 4 | 1 | 1 | 3/4 | 0,81 |
| Max anomaly | 1 | 10 | 1 | 1 | 3/4 | 0,78 |
| Earliest anomaly | 1 | 10 | 1 | 1 | 3/4 | 0,78 |
| Ngưỡng tĩnh | 1 | 10 | 1 | 1 | 3/4 | 0,78 |
| SimpleRCA | 1 | 5 | 1 | 2 | 2/4 | 0,68 |
| BARO | 1 | 10 | 8 | 9 | 1/4 | 0,33 |

Mọi phương pháp đều có `verdict` `ranked` ở cả 4 run (không `insufficient_evidence`). Bảng giống mẫu đã thấy ở validation ([rca-engine-validation-report-v1](rca-engine-validation-report-v1.md)): engine ngang `base-manual-auto`, không hơn; bốn baseline dựa trên điểm bất thường chỉ hỏng ở C3.

### 4.1. Evidence chính của engine

| Case | Hạng 1 (điểm, cơ chế) | Evidence đầu |
| --- | --- | --- |
| C2 | `course` (0,767, `dependency_latency`) | `service.latency_p95` của `course` 2,30 s (z 228) từ 11:58:45; 800 span CLIENT chậm `course-postgres` trong 345 trace, chậm nhất 2.451 ms |
| C3 | `ai` (0,600, `dependency_latency`) | `edge.duration_p95` `ai-worker → ai-llm-provider` 10 s (z vượt trần) từ 13:22:30; 2 span CLIENT chậm của `ai-worker` tới `ai-llm-provider` trong 1 trace, chậm nhất 34.845 ms |
| C4 | `media` (0,947, `dependency_latency`) | `service.latency_p95` của `media` 2,23 s (z 220) từ 14:36:45; 7 span CLIENT chậm `gateway-media` trong 7 trace |
| C6 | `identity` (0,800, `dependency_unavailable`) | `identity` im lặng (không còn telemetry) từ 15:54:30; 128 span CLIENT lỗi `gateway-identity` trong 128 trace |

Ở C2, C4, C6 khoảng cách giữa hạng 1 và hạng 2 lớn (0,767/0,003; 0,947/0,489; 0,800/0,297).

### 4.2. Case thất bại và nguyên nhân

- **C3, Max anomaly / Earliest anomaly / ngưỡng tĩnh (hạng 10) và Graph-aware simple (hạng 4):** tín hiệu duy nhất của fault là độ trễ cạnh `ai-worker → ai-llm-provider`, được tính cho phía gọi `ai-worker` (điểm Max anomaly 499,8; các service khác < 0,11). `ai` không có cửa sổ vượt ngưỡng nào. Graph-aware simple lan một phần điểm sang `ai` qua graph nhưng vẫn để `ai-worker`, `media`, `course` đứng trên. Nguyên nhân thuộc **thành phần điểm** (quy tín hiệu về service phía gọi), không phải phát hiện hay telemetry.
- **C3 và C6, SimpleRCA (hạng 5 và 2):** SimpleRCA xếp theo số cảnh báo; `media` có nhiều cảnh báo nhất ở cả hai run (10) từ biến động tải (`call_count`, `duration_mean`, `duration_p95` của cạnh) chứ không từ fault. Ở C6, `identity` có 6 cảnh báo (gồm `telemetry_silent`) nhưng vẫn đứng sau. Nguyên nhân: **luật của baseline** (đếm cảnh báo, không chuẩn hóa theo mức độ).
- **C3, C4, C6, BARO (hạng 10, 8, 9):** BARO chỉ dùng metric; hạng đầu là cột CPU (`scheduler-worker_cpu`, `media-worker_cpu`, `ai_cpu`) dao động theo tải. Nguyên nhân: **telemetry dùng được** (BARO bản gốc chỉ có metric, protocol mục 8.2) và phép chuẩn hóa median/IQR trên đoạn trước ngắn.
- **Engine: không hỏng case nào, nhưng thành công ở C3 mong manh.** Toàn bộ bằng chứng của `ai` là một tín hiệu ở `ai-worker` (cạnh tới `ai-llm-provider`, 2 span trong 1 trace), được quy về `ai` theo owner-map (E = 1, P = 0,8; A của `ai` = 0). `base-manual-auto` đúng ở C3 nhờ cùng luật quy dependency về chủ sở hữu. Đây không phải bằng chứng độc lập từ `ai`, đúng như đã ghi ở báo cáo chọn engine trên validation.

## 5. Export của pipeline so với export của runner

| Case | Metric (runner / pipeline) | Log | Trace (runner / pipeline) | Lần chạm giới hạn tìm kiếm Tempo |
| --- | --- | --- | --- | --- |
| C2 | 1.890.662 / 1.890.662 | 28.522 / 28.522 | 13.981 / 13.987 | 16 / 0 |
| C3 | 1.881.854 / 1.881.854 | 28.893 / 28.893 | 14.094 / 14.103 | 16 / 0 |
| C4 | 1.895.971 / 1.895.971 | 28.446 / 28.446 | 13.950 / 13.956 | 16 / 0 |
| C6 | 1.922.216 / 1.922.216 | 24.105 / 24.105 | 11.789 / 11.798 | 16 / 0 |

Cùng cửa sổ (`time_start`, `time_end` trùng), metric và log trùng số bản ghi. Export của runner chạy ngay khi workload kết thúc và chạm giới hạn kết quả tìm kiếm của Tempo 16 lần, nên modality trace là `truncated` (quality `partial`); export của pipeline chạy sau đó 12–18 phút (sau khi runner xong), không chạm giới hạn, nhiều hơn 6–9 trace (≤ 0,08%). Chênh lệch nằm ở cơ chế tìm kiếm của Tempo, không ở pipeline; ghi lại để biết export ngay sau run có thể thiếu vài trace.

## 6. Kết luận cho Gate M4

- Một lệnh từ `run_id` (qua `k6-summary.json` của run) tới incident, Top-3 và evidence, kèm baseline đã freeze, chạy được trên 4 run mới từ môi trường sạch; mọi bước thoát 0, manifest lần chạy có sha256 mọi file.
- Engine Top-1 4/4 trên run demo, ngang `base-manual-auto`; không đủ để nói engine tốt hơn baseline (mục 0). Giá trị cần chứng minh vẫn ở E3 (quan sát suy giảm) và E4 (chi phí chẩn đoán) trên test.

## 7. Tồn đọng

- Evaluation artifact (`detection.json`, `rca/*.json`) còn đường dẫn tuyệt đối tới config của máy chạy, cùng tồn đọng của harness đã ghi ở task-05 (sửa trước tuần 20).
- Export trace ngay sau run chạm giới hạn tìm kiếm của Tempo (mục 5); không đổi trước freeze tuần 19, ghi là giới hạn đã biết.
- Không làm thử nghiệm với người (E7 đã ra khỏi kế hoạch); ngoại lệ "case do người khác chọn" ghi ở overview.
