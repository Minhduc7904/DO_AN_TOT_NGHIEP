# Task tuần: Phép biến đổi quan sát suy giảm E3 (`degradation.v1`)

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-06_build-degradation-transforms` |
| Tuần | `week-18_2026-11-29_to_2026-12-05` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 04/12/2026 (mốc bù tiến độ); muộn nhất trước freeze tuần 19 |
| Nhánh thực hiện | `feat/week-18/task-06-build-degradation-transforms` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo [evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 6.2, 6.3, 9.2, 13.1–13.4. Kéo lên tuần 18 vì cấu hình E3 nằm trong manifest freeze tuần 19 và phải được kiểm implementation correctness, lineage, missingness và feasibility **trước** freeze (lý do ở overview):

- **Phép biến đổi offline trên artifact export đầy đủ của cùng run**, config `degradation.v1` có seed cố định:
  - `trace_keep` `keep_ratio` 0,50 và 0,10, giữ hoặc bỏ cả trace theo `hash(trace_id, seed)`; tập giữ 10% là tập con của tập giữ 50% cùng seed; metric và log không đổi; log trỏ tới trace đã bỏ được đánh dấu để RCA không dùng làm tham chiếu mở;
  - `log_trace_context_drop`: xóa `trace_id`, `span_id` khỏi mọi bản ghi log, giữ nội dung, thời điểm, `service.name`;
  - `modality_drop` M, T, L: modality bị bỏ ghi là missing `filtered_by_degradation`, không điền 0.
- **Contract `filtered_by_degradation`** (task này sở hữu): mở rộng `TelemetryQualityReport` (`telemetry/validation/quality.py`) và schema artifact để ghi modality/bản ghi bị bỏ do suy giảm; chốt mô tả contract sớm để task-02 dựng fixture.
- **Artifact dẫn xuất** có `artifact_id` mới, `source_artifact_id`, `analysis_variant_id` (`rq4-trace-keep50`, …), `TelemetryQualityReport` mới; `RunGroundTruth`, workload, thời điểm fault giữ nguyên.
- **Kiểm khả thi, hai bước** (chỉ implementation, không tune tỉ lệ):
  1. Trên bản sao run pilot trước (protocol mục 13.1 "nếu pilot cho thấy…"): sinh đủ 6 biến thể, chạy feature pipeline và detector trên artifact dẫn xuất.
  2. Trên 6 run validation **sau khi task-04 đã merge**, để kết quả trên validation suy giảm không ảnh hưởng thiết kế engine: sinh đủ 6 biến thể; báo cáo số trace giữ/bỏ, missingness, quality gate `pass | partial | fail` của từng biến thể; feature pipeline chạy được. Không ghép incident với fault, không đối chiếu ground truth, không đọc hay chọn theo Top-1/MRR.
- **Async fallback** (mục 13.4): kiểm span PRODUCER có `messaging.message.id` hay không; ghi kết quả, không tổng hợp liên kết trace giả.
- Nếu một điều kiện không khả thi hoặc không qua quality gate: ghi lý do, bump config và đề xuất cho freeze tuần 19; không đổi tỉ lệ theo metric.

### Không thực hiện

- Không chạy E3 chính thức (tuần 20) và không chấm RCA trên artifact suy giảm để chọn gì.
- Không chạy lại workload hay fault.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: export và quality report của dataset v0 và run pilot (tuần 15), feature pipeline và detector (tuần 15–16); task-04 đã merge trước bước kiểm trên validation.
- Người hoặc phần việc cần phối hợp: task-02 (V chiết khấu khi `filtered_by_degradation`); tuần 19 đưa `degradation.v1` vào đăng ký trước.
- Rủi ro/giả định:
  - Run `healthy-spike` validation có trace là mẫu 52,5%: giữ 10% trên run này còn khoảng 5% trace gốc; ghi rõ.
  - Artifact dẫn xuất nhân 6 lần dung lượng; giữ ngoài Git như export gốc, chỉ commit manifest và báo cáo.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Mô-đun và lệnh `degrade`, config `degradation-v1.json`, test | Code / Config | `aiops-platform/training/src/aiops_training/telemetry/degradation.py`, `configs/` |
| Báo cáo khả thi trên validation (manifest, missingness, quality gate) | Data / Docs | `aiops-platform/training/evaluations/degradation-v1/` |

## Definition of Done

- [x] Test `trace_keep`: tập giữ 10% ⊂ tập giữ 50%; metric/log không đổi; log trỏ tới trace đã bỏ được đánh dấu.
- [x] Test `log_trace_context_drop`: chỉ xóa `trace_id`/`span_id`, giữ nội dung, thời điểm, `service.name`.
- [x] Test `modality_drop`: modality bị bỏ ghi `filtered_by_degradation`, không điền 0.
- [x] Test tái lập: cùng seed cho artifact dẫn xuất cùng sha256; lineage `source_artifact_id` đúng; mỗi biến thể có `TelemetryQualityReport` mới.
- [x] Kiểm khả thi trên pilot xong trước; phần validation chạy sau merge commit của task-04 (đối chiếu timestamp); bảng khả thi có số trace, missingness và quality gate từng biến thể.
- [x] Test, lint đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#130](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/130).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Đã review bằng agent riêng; must-fix (`duplicates` giả ở biến thể mất `trace_id`) và 4 should-fix đã sửa trong `655aaa5`, trước bước kiểm trên validation (xem mô tả PR). CI GitHub đạt trước khi merge. PR #130 được Bách (người phụ trách) merge ngày 01/12/2026 (merge commit `e2b04b5`) trước khi finalization; card chuyển `Hoàn thành` bằng commit ghi nhận hậu kiểm trên nhánh task-07.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 01/12/2026 — đã merge PR #130 (`e2b04b5`); ghi nhận hậu kiểm, chuyển Hoàn thành. Trước đó cùng ngày — cài `degradation.v1`, kiểm khả thi xong:
  - Bằng chứng DoD: `tests/test_degradation.py` (22 test); `evaluations/degradation-v1/pilot-feasibility.md` (pilot C3, trước khi sửa lỗi review); `evaluations/degradation-v1/validation-feasibility.{json,md}` (6 run validation, bắt đầu 07:14:50 UTC sau merge `000a67d` lúc 04:45:29 UTC, code `655aaa5`).
  - Kết quả: 36/36 biến thể chạy được feature, z và detector `fused`; gate đều `partial`, lý do ngoài suy giảm chỉ là lý do đã có ở artifact đầy đủ; tỉ lệ giữ 0,496–0,508 và 0,099–0,104, không span mồ côi; không đổi tỉ lệ, không bump config.
  - Fallback async (mục 13.4) không khả thi: span PRODUCER không có `message_id` ở cả 7 run; ghi là giới hạn của E3 ở protocol.
  - Contract `filtered_by_degradation` ghi ở schema mục 6.1; quality report và feature của artifact đầy đủ không đổi.
- Ghi chú/tồn đọng:
  - Consumer chưa chịu được modality vắng mặt (engine, Graph-aware simple, `base-manual-auto`, BARO, SimpleRCA): giao task-07, xong trước freeze tuần 19.
  - `rq4-drop-m` làm mất `telemetry_silent:identity` của C6: hệ quả đúng của điều kiện, ghi khi diễn giải E3.
  - Artifact dẫn xuất của validation nằm ngoài Git (scratchpad); tái tạo bằng `degradation-feasibility`.
