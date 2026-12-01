# Task tuần: Evidence aggregation và thành phần V của RCA engine

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-02_build-evidence-aggregation` |
| Tuần | `week-18_2026-11-29_to_2026-12-05` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 02/12/2026 (mốc bù tiến độ) |
| Nhánh thực hiện | `feat/week-18/task-02-build-evidence-aggregation` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo [analysis-anomaly-rca-blueprint-v1](../../../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 12.3 (V), 13, 14 và [complex-case-catalogue-and-rca-result-v0](../../../architecture/complex-case-catalogue-and-rca-result-v0.md) mục 5.1–5.2. Cho mỗi incident và candidate:

- **Trích evidence theo modality** từ artifact export đã lọc nhiễu (`noise.v1`) và cửa sổ phân tích của incident:
  - metric: tên + nhãn + cửa sổ, baseline median/MAD (từ baseline train đã fit), giá trị incident, `change_ratio`, điểm thống kê, `first_observed_at`;
  - trace: span có duration/error bất thường, `dependency_identity`, `operation_name`, `trace_id`/`span_id`, thời điểm cạnh suy giảm đầu tiên, đường chứa candidate và service triệu chứng (cả PRODUCER → CONSUMER);
  - log: burst `dependency.failure` theo `dependency_identity`/`error_type`, log nối span lỗi qua `trace_id`/`span_id`, access log theo status.
- **Gộp và nén:** chuẩn hóa theo modality (không cộng số bản ghi thô), giới hạn trùng theo template/trace, giới hạn số evidence mỗi candidate (như `evidence.per_candidate` của baseline); evidence ủng hộ hay phản bác được ghi rõ.
- **V(s), evidence strength** trong [0, 1], có chiết khấu khi telemetry của candidate thiếu theo `TelemetryQualityReport` (blueprint mục 5.5, 5.8) và khi modality bị bỏ do suy giảm (`filtered_by_degradation`, protocol mục 13.2). Contract `filtered_by_degradation` do task-06 sở hữu; task này test bằng fixture dựng tay theo contract đó.
- **`mechanism`** và **`propagation_path`** cho từng candidate, theo từ vựng của schema; đường lấy từ phần duyệt đường của task-01 (không cài lại).
- **Truy ngược được:** mỗi evidence có `trace_id`/`span_id` hoặc `metric` + nhãn + cửa sổ tồn tại trong artifact đã dùng (protocol mục 14, checklist explainability). Trace đã bị bỏ do lấy mẫu không được dùng làm tham chiếu mở.
- **Chuỗi từ log/trace là dữ liệu không tin cậy:** giới hạn độ dài `summary`, không diễn giải như chỉ dẫn (blueprint mục 13.5).
- Phát triển và chạy thử chỉ trên bản sao run pilot.

### Không thực hiện

- Không ghép điểm tổng, không `verdict` (task-03).
- Không truy vấn Tempo/Loki/Prometheus trực tiếp: chỉ đọc artifact đã export (protocol mục 14, giới hạn stack).
- Không đổi schema `RcaIncidentResult` trừ khi bắt buộc; nếu đổi thì sửa ở catalogue mục 5.2 và tăng `rca_result_schema_version`.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: contract `filtered_by_degradation` của task-06 (chỉ cần mô tả, không cần code), export telemetry và `TelemetryQualityReport` (tuần 15), baseline train đã fit (tuần 16), graph và owner-map (tuần 17), phần trích evidence của baseline (task-03 đến task-05 tuần 17) để dùng lại.
- Người hoặc phần việc cần phối hợp: task-01 dùng chung đường lan truyền; task-03 ghép V và evidence vào kết quả; task-06 sinh artifact suy giảm mà V phải xử lý.
- Rủi ro/giả định:
  - Log nhiều bản ghi có thể áp đảo; luật chuẩn hóa phải kiểm bằng test có modality lệch số lượng.
  - Trace có thể là mẫu khi run vượt ngân sách export (protocol bảng F, ví dụ slot cao điểm của test); evidence trace có thể thiếu dù run hợp lệ.
  - Contract `filtered_by_degradation` chưa có trong code; nếu task-06 đổi contract thì cập nhật fixture.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Mô-đun evidence, V(s), `mechanism`, `propagation_path` và test | Code | `aiops-platform/training/src/aiops_training/rca/engine/` |
| Config evidence (giới hạn, chuẩn hóa, chiết khấu) | Config | `aiops-platform/training/configs/` |

## Definition of Done

- [x] Mỗi candidate có evidence đã nén, mỗi evidence truy ngược được về artifact (test kiểm `trace_id`/`span_id` hoặc metric + nhãn + cửa sổ có trong artifact).
- [x] Test chuẩn hóa: modality nhiều bản ghi không áp đảo; trùng template/trace bị giới hạn; `summary` bị cắt theo giới hạn.
- [x] Test V(s) giảm khi thiếu modality hoặc telemetry kém, và thiếu được ghi là thiếu, không điền 0.
- [x] Chạy end-to-end trên run pilot; test, lint đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#126](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/126).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Đã review bằng agent riêng; 3 must-fix (component lấy nhầm cạnh HTTP vào, `mechanism` ngoài từ vựng của schema, modality thiếu ghi 0) và 7 should-fix đã sửa trong PR (xem mô tả PR). CI GitHub đạt trước khi merge. PR #126 được Bách (người phụ trách) merge ngày 01/12/2026 (merge commit `902bfe0`) trước khi finalization; card chuyển `Hoàn thành` bằng commit ghi nhận hậu kiểm trên nhánh task-03.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 01/12/2026 — đã merge PR #126 (`902bfe0`); ghi nhận hậu kiểm, chuyển Hoàn thành. Trước đó cùng ngày — cài xong `rca/engine/evidence.py` và mục `evidence` của config `rca-engine-dev.v1`:
  - Bằng chứng DoD: 17 test trong `tests/test_rca_engine_evidence.py`; chạy trên 4 run fault pilot (component C2 `course-postgres`, C3 `ai-llm-provider`, C4 `media-minio`, C6 `identity`) và 1 run pilot khỏe (độ mạnh trace mọi candidate bằng 0).
  - Contract `filtered_by_degradation` mà task-06 phải ghi: `modality_availability` của manifest artifact dẫn xuất.
- Ghi chú/tồn đọng:
  - Span PRODUCER/CONSUMER chưa dùng làm evidence trace (bằng chứng async lấy từ bảng z hàng đợi).
  - Hai luật đặt sau khi chạy thử trên pilot, cần nêu trong bảng truy nguồn của task-04: `slow_expected_fraction` (trừ mức nền của span chậm) và ưu tiên im lặng khi chọn item căn cứ.
