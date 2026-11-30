# Task tuần: Baseline thủ công tự động (`base-manual-auto`) và nhật ký thao tác cho E4

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-04_build-base-manual-auto` |
| Tuần | `week-17_2026-11-22_to_2026-11-28` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 01/12/2026 (mốc bù tiến độ) |
| Nhánh thực hiện | `feat/week-17/task-04-build-base-manual-auto` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo [ADR-006](../../../adr/adr-006-trim-project-scope-v1.md) mục 3.2, [evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 15.2 và 15.4, [analysis-anomaly-rca-blueprint-v1](../../../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 12.6 (baseline 4). Baseline mô phỏng SRE, chạy offline trên artifact đã export (`spans.parquet`, `metrics.parquet`, `logs.parquet`):

- **Luật:**
  - Bắt đầu từ cùng cửa sổ incident do detector khai báo (`detected_at`/`estimated_start_time`, không dùng `fault_start`).
  - Lấy các trace lỗi/chậm nhất trong cửa sổ.
  - Đi theo span CLIENT lỗi hoặc chậm **sâu nhất**, kể cả qua cạnh async/auth sang service khác.
  - Kết luận service sở hữu span đó (quy về candidate bằng bảng ánh xạ tĩnh identity → candidate của task-01; đây là bảng tra, không phải graph model).
- **Chỉ dùng tín hiệu người thủ công có:** RED metric theo service, trace lỗi/chậm, log theo `trace_id`. Không dùng mô hình đã học, graph model, điểm bất thường học từ train hay ground truth.
- **Nhật ký thao tác cho E4:** mỗi trace mở, mỗi truy vấn PromQL (một panel), mỗi truy vấn LogQL là một artifact. Đếm theo loại tới khi ra kết luận, ghi "kết luận đúng ở artifact thứ mấy" (do evaluator tính). Ghi thời gian chạy `T_base`.
- **Đầu ra:** `RcaIncidentResult`, `analyst_kind = manual_baseline_auto`, ranking đủ 10 candidate; service không chạm trace nào xếp sau theo tie-break.
- **Tham số** (ngưỡng "chậm", số trace xem tối đa, cách chuyển span thành ranking, cách đếm artifact) ghi trong config; không gian ứng viên khai báo ở task-07.

### Không thực hiện

- Không gọi Tempo/Prometheus/Loki thật; mọi "truy vấn" là thao tác trên artifact đã export, đếm theo quy ước đã ghi.
- Không chọn tham số trên validation (task-08), không chấm test.
- Không làm thử nghiệm người (E7, Target).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: schema `RcaIncidentResult` và harness (task-02), bảng chủ sở hữu (task-01), incident record của tuần 16, export telemetry.
- Người hoặc phần việc cần phối hợp: task-07 khai báo không gian tham số; task-08 chạy trên validation.
- Rủi ro/giả định:
  - Đây là baseline mạnh, gần TraceRCA. Ở C2–C4 span lỗi/chậm của nguyên nhân thường nằm ngay trong trace, nên baseline có thể đúng hết; kết quả được báo cáo nguyên trạng (protocol mục 15.1).
  - C6 dừng `identity`: span tới `identity` có thể không có SERVER phía sau; luật phải kết luận theo callee của span CLIENT lỗi.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| `base-manual-auto`, nhật ký thao tác, lệnh chạy, test | Code | `aiops-platform/training/src/aiops_training/rca/` |
| Config mặc định (`rca_config_version`) và quy ước đếm artifact | Config | `aiops-platform/training/configs/` |

## Definition of Done

- [x] Baseline đi theo span CLIENT lỗi/chậm sâu nhất qua cạnh sync, async và auth trên trace dựng tay, có test cho từng loại cạnh và cho callee không có span SERVER (C6).
- [x] Nhật ký thao tác đếm đúng `N_trace`, `N_metric_query`, `N_log_query` theo quy ước đã ghi; có test.
- [x] Không đọc ground truth hay `fault_start` (test kiểm import như harness tuần 16).
- [x] Xuất `RcaIncidentResult` hợp lệ (đủ 10 candidate); chạy được trên run pilot; test, lint đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#118](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/118).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Code đã review bằng agent riêng có chạy trên dữ liệu pilot; must-fix và should-fix đã sửa trong PR (xem mô tả PR). CI GitHub đạt trước khi merge. PR #118 được Bách (người phụ trách) merge ngày 30/11/2026 (merge commit `7b15e2f`) trước khi finalization; ba điểm cần duyệt Bách giao agent quyết theo best practice (ghi ở overview, mục Quyết định đã chốt); card chuyển `Hoàn thành` bằng commit ghi nhận hậu kiểm trên nhánh task-05.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 30/11/2026 — đã merge PR #118 (`7b15e2f`); ghi nhận hậu kiểm, chuyển Hoàn thành. Trước đó cùng ngày — cài xong `rca/manual.py`, config `base-manual-auto.v1`, lệnh `base-manual-auto`, phần E4 ở harness RCA (README `aiops-platform/training`, mục *Baseline thủ công tự động*):
  - Baseline đi theo nhánh lỗi/chậm tới span CLIENT sâu nhất qua cạnh sync, async và auth; test trên trace dựng tay cho từng loại cạnh, callee không có span SERVER (C6), nhánh chiếm ưu thế, trace bị cắt (span mồ côi), vòng cha-con hỏng, log fallback, fallback dashboard.
  - Nhật ký thao tác đếm `N_trace`, `N_metric_query`, `N_log_query` theo quy ước `manual-artifacts.v1`; harness tính `correct_at_artifact` (ổn định tới hết) và tổng hợp E4 theo case, kèm `T_base`; có test.
  - Không đọc ground truth hay `fault_start` (test AST và chuỗi của gói `rca/`); không dùng điểm bất thường, graph model hay mô hình đã học; chỉ dữ liệu trước `detected_at`.
  - Xuất `RcaIncidentResult` hợp lệ đủ 10 candidate; trên bản sao 4 fault run pilot: Top-1 4/4, 4–5 artifact mỗi incident, `T_base` 1,1–1,3 s. 302 test và ruff đạt.
  - Code review bằng agent riêng: 1 must-fix (fallback dashboard hòa tỉ lệ 5xx sắp theo p95 làm harness loại run) và 6 should-fix (`correct_at_artifact` chưa ổn định, telemetry khác run, `timings.jsonl` ghi trùng, "sâu nhất" thành "nông nhất vượt ngưỡng", trace bị cắt, E4 thiếu thời gian) cùng các nit đã sửa.
- Ghi chú/tồn đọng:
  - Không gian chọn của `slow_threshold_ms`, `dominant_fraction`, `max_traces`, `confirm_votes` khai báo ở task-07.
  - Baseline mạnh (gần TraceRCA): ở cả 4 case pilot, span lỗi/chậm của nguyên nhân nằm ngay trong trace; kết quả báo nguyên trạng (protocol mục 15.1).
