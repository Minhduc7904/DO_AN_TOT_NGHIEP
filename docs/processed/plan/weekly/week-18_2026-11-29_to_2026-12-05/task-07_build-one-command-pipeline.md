# Task tuần: Pipeline một lệnh từ `run_id` tới Top-3 và evidence

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-07_build-one-command-pipeline` |
| Tuần | `week-18_2026-11-29_to_2026-12-05` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 05/12/2026 (mốc bù tiến độ); bắt đầu ngay sau task-03 |
| Nhánh thực hiện | `feat/week-18/task-07-build-one-command-pipeline` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo [plan v0.4](../../plan-v0.4-24-weeks.md) tuần 18 (phần Integration/Platform) và định nghĩa M4 ("một lệnh từ `run_id` ra incident + Top-3 + evidence, kèm các baseline (gồm SimpleRCA, BARO) và `base-manual-auto`"), [analysis-anomaly-rca-blueprint-v1](../../../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 14, 17.1, 21.1 và [evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 8, 21:

- **Một lệnh** (ví dụ `aiops-training analyze --run-id <id>`) nối các bước đã có: export telemetry từ stack vào thư mục riêng (khi stack còn giữ dữ liệu của run) hoặc đọc artifact đã export → `quality` → feature → robust z theo baseline đã fit → detector fused của `detector-e1.v1` → incident `incident-e1.v1` → graph → RCA engine → in Top-3 cùng evidence tóm tắt cho từng incident.
  - Dùng lại chuỗi export → quality → feature mà runner thí nghiệm (`aiops-platform/experiments/run-experiment.mjs`) đang gọi, không cài chuỗi thứ hai.
  - Config engine: dùng config dev của task-03 khi bắt đầu, đổi sang config đã freeze khi task-05 xong.
- **Kèm baseline đã freeze** (`rca-e2.v1`: `base-manual-auto`, SimpleRCA, BARO và baseline nội bộ) trên cùng incident, bật bằng tùy chọn; in bảng engine cạnh baseline.
- **Lưu artifact:** kết quả từng incident ghi bằng `write_result` đã có (bố cục của harness, bất biến). Task này chỉ thêm **manifest cấp lần chạy pipeline**: lineage của artifact trung gian (export, feature, anomalies, incident, graph), config ref, thời gian từng bước, sha256; lần chạy mới ghi thư mục mới.
- **Xử lý thiếu telemetry:** run không qua data-quality gate hoặc thiếu modality thì dừng có thông báo rõ hoặc chạy tiếp với modality còn lại và để engine trả `insufficient_evidence` theo luật đã freeze; không im lặng điền 0. Lỗi ở bước nào ghi rõ bước đó (exit code riêng theo bước), giữ lỗi gốc.
- **Không đọc ground truth:** lệnh suy luận không nhận tham số ground truth (blueprint mục 21.1). Đối chiếu offline với `RunGroundTruth` là lệnh riêng trong gói `evaluation` (dùng lại harness RCA), không phải cờ của pipeline. Test kiểm import của gói `rca` mở rộng sang gói pipeline.
- **Script demo** chạy pipeline cho một run và in kết quả gọn để trình bày (dùng ở task-08 và tuần 22).
- Ghi thời gian từng bước (đầu vào cho runtime của RQ5, protocol mục 19).

### Không thực hiện

- Không viết lại các bước đã có; chỉ nối và chuẩn hóa đầu vào/đầu ra.
- Không chạy run mới hay demo chính thức (task-08).
- Không làm MCP/agent (thành phần thứ yếu, blueprint mục 16).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-03 (lệnh engine); task-05 (config engine đã freeze) chỉ cần trước khi chốt mặc định; lệnh export, quality, features, anomaly, incident, graph và baseline của tuần 15–17.
- Người hoặc phần việc cần phối hợp: task-08 dùng pipeline cho demo và Gate M4.
- Rủi ro/giả định:
  - Telemetry trên stack chỉ giữ 24 giờ: run cũ chỉ chạy từ artifact đã export; test end-to-end dùng bản sao run pilot.
  - Export trace từ Tempo nặng RAM; pipeline giữ giới hạn ngân sách trace và độ trễ truy vấn của lệnh export hiện có.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Lệnh pipeline, script demo, test | Code | `aiops-platform/training/src/aiops_training/pipeline/`, `aiops-platform/training/scripts/` |
| README mục pipeline một lệnh | Docs | `aiops-platform/training/README.md` |

## Definition of Done

- [x] Một lệnh chạy từ artifact đã export của run pilot cho ra `RcaIncidentResult` hợp lệ của engine và các baseline đã freeze, kèm manifest lần chạy có sha256 khớp file.
- [x] Exit code riêng theo bước; lỗi gốc được giữ trong thông báo.
- [x] Test thiếu telemetry: run fail quality gate và run thiếu một modality cho kết quả đúng luật (dừng có thông báo hoặc `insufficient_evidence`), không điền 0.
- [x] Kết quả trùng với chạy từng lệnh riêng lẻ trên cùng run (test hoặc so sha256).
- [x] Test, lint đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#131](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/131).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Đã review bằng agent riêng; 4 must-fix (exception bị nuốt ở bước nhận mã 1, manifest không ghi ở nhiều nhánh lỗi, test không có incident, nhánh mới của `base-manual-auto` chạy cả trên artifact đầy đủ) và 8 should-fix đã sửa trong `6934db9` (xem mô tả PR). CI GitHub đạt trước khi merge. PR #131 được Bách (người phụ trách) merge ngày 01/12/2026 (merge commit `f87f392`) trước khi finalization; card chuyển `Hoàn thành` bằng commit ghi nhận hậu kiểm trên nhánh task-08.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 01/12/2026 — đã merge PR #131 (`f87f392`); ghi nhận hậu kiểm, chuyển Hoàn thành. Trước đó cùng ngày — lệnh `aiops-training analyze` xong:
  - Bằng chứng DoD: pilot C3 (bản sao) chạy một lệnh kèm 7 baseline đã freeze trong khoảng 70 s, exit 0, `pipeline-manifest.json` có sha256 mọi file; so với chạy từng lệnh riêng lẻ bằng code `main` trước task: feature, bảng z, anomalies, incident và ranking/evidence/verdict của 8 phương pháp giống hệt (chỉ khác sha256 của file có thời điểm sinh). 6 biến thể suy giảm của pilot C3 chạy hết kèm baseline. Test: `tests/test_pipeline.py` (14), `tests/test_missing_modality.py` (12).
  - Phần sửa consumer không đổi kết quả trên artifact đầy đủ: chạy lại 8 tổ hợp đã freeze (`rca-e2.v1` + `rca-engine.v1`) trên 6 run validation bằng code của task, 64/64 prediction trùng từng byte với bản đã commit.
- Ghi chú/tồn đọng:
  - Từ review task-06 (01/12/2026): consumer chưa chịu được artifact suy giảm thiếu một modality (`modality_availability` = `filtered_by_degradation`, file vắng mặt). `rca-engine` và Graph-aware simple dừng vì `graph/build.py` cần `metrics.parquet` và `spans.parquet`. `base-manual-auto` (`rca/manual.py`) và BARO (`load_metric_index`) dừng khi thiếu file. SimpleRCA dừng khi thiếu trace, không ghi `rca_coverage` khi thiếu metric, và cảnh báo log có thể mang `trace_id` của trace đã bỏ. Sửa trong phạm vi "xử lý thiếu telemetry" trước freeze tuần 19: chỉ sửa đường xử lý file vắng mặt, không đổi hành vi trên artifact đầy đủ. Kiểm bằng artifact `rq4-drop-m`/`-t`/`-l` của pilot (`aiops-training degrade`).
