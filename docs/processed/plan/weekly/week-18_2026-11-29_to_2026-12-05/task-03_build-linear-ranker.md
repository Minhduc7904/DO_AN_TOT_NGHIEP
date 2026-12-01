# Task tuần: Ranker "Hướng 1", verdict và lệnh `rca-engine`

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-03_build-linear-ranker` |
| Tuần | `week-18_2026-11-29_to_2026-12-05` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 03/12/2026 (mốc bù tiến độ) |
| Nhánh thực hiện | `feat/week-18/task-03-build-linear-ranker` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo [analysis-anomaly-rca-blueprint-v1](../../../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 12.4 (Hướng 1), 12.7, 12.8, 14, 17.6 và [evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 3.2, 16, 18:

- **Điểm tổng** `R(s) = w1·A + w2·T + w3·P + w4·E + w5·V` từ thành phần của task-01 và task-02; trọng số mặc định là giá trị tham chiếu của blueprint (0,30 / 0,20 / 0,20 / 0,20 / 0,10), ghi trong config `rca_config_version` của engine.
- **Tie-break** cố định (mục 18.1), deterministic (blueprint mục 12.7).
- **`verdict`:** `ranked` hoặc `insufficient_evidence` với `ranking` rỗng theo luật của blueprint mục 12.8; tham số ngưỡng (`min_score`, `min_gap_top1_top2` hoặc luật tương đương) đặt trong config với mặc định có lý do. Giá trị cuối là luật cố định khai báo ở task-04 (deterministic baseline, protocol mục 9.2), không chọn theo Top-1.
- **Xuất `RcaIncidentResult`** hợp lệ theo harness `rca-evaluation.v1`: đủ 10 candidate khi `ranked`, `score`, `mechanism`, `propagation_path`, `evidence[]`, `telemetry_quality`, `model` (`name`, `version`, `graph_ref`, `config_ref`). Ghi bằng `write_result` của `rca/results.py` (bất biến, `manifest.json`, bố cục `results/<analysis_variant_id>/<run_id>/<incident_id>.json` như baseline). `analyst_kind` `rca_engine` là trường của evaluation instance (protocol mục 3.2), khai ở phía harness, không nằm trong kết quả.
- **Lệnh `rca-engine`** cùng dạng với lệnh baseline (đầu vào incident record, anomalies, telemetry; `--out-root`), để runner chấm validation của task-05 gọi lại được như `select-rca-baselines` gọi các baseline.
- **Công tắc cho ablation tuần 20**, qua config, không sửa code; mỗi công tắc ghi rõ tắt những phần nào:
  - RQ2 "không graph": P = 0 và `propagation_path` không dùng graph; E vẫn đọc dependency của chính service (không qua graph);
  - RQ3 "không temporal": T = 0 và `temporal_consistency` trong P tắt (task-01 tách riêng);
  - RQ1: giới hạn modality M, M+T, M+T+L.

  Chỉ còn A (mọi thành phần khác tắt, không có `insufficient_evidence` chen vào) phải cho ranking trùng Max anomaly trên cùng đầu vào (kiểm bằng test), để so sánh severity-only của protocol mục 11 chỉ khác phần graph/temporal.
- Phát triển và chạy thử chỉ trên bản sao run pilot; ghi kết quả chạy thử vào PR làm kiểm code, không làm số đánh giá.

### Không thực hiện

- Không chọn trọng số, ngưỡng trên validation (task-04, task-05).
- Không làm Hướng 2 (ranker học, Stretch).
- Không làm pipeline một lệnh từ `run_id` (task-07).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01, task-02; schema và harness RCA (task-02 tuần 17).
- Người hoặc phần việc cần phối hợp: task-04 khai báo không gian chọn dựa trên tham số thật của task này; task-07 gọi engine trong pipeline.
- Rủi ro/giả định:
  - Thành phần khác thang đo; chuẩn hóa sai làm một thành phần áp đảo dù trọng số nhỏ. Test kiểm từng thành phần đổi thứ tự được khi trọng số của nó lớn.
  - Luật `insufficient_evidence` quá chặt làm engine "tránh" case khó; phải báo tỷ lệ từ chối cùng độ đúng khi `ranked`.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Ranker, verdict, lệnh `rca-engine`, test | Code | `aiops-platform/training/src/aiops_training/rca/engine/`, `rca/cli.py` |
| Config engine mặc định (`rca-engine` dev) | Config | `aiops-platform/training/configs/` |
| README mục RCA engine | Docs | `aiops-platform/training/README.md` |

## Definition of Done

- [x] Kết quả hợp lệ theo harness (`schema_errors`, `ranking_violations` rỗng) ở cả `ranked` và `insufficient_evidence`.
- [x] Test: tie-break, determinism, `insufficient_evidence` cho ranking rỗng, từng công tắc ablation tắt đúng phần đã định nghĩa, chỉ còn A cho ranking trùng Max anomaly.
- [x] Test kiểm import của gói `rca` (không đọc ground truth) phủ cả mô-đun engine.
- [x] Chạy end-to-end trên run pilot cho 4 case; test, lint đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#127](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/127).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Đã review bằng agent riêng; 2 must-fix (feature sai/thiếu vẫn ghi kết quả bất biến; công tắc RQ1 không tắt trace trong graph) và 6 should-fix đã sửa trong PR (xem mô tả PR). CI GitHub đạt trước khi merge. PR #127 được Bách (người phụ trách) merge ngày 01/12/2026 (merge commit `e32e1ea`) trước khi finalization; card chuyển `Hoàn thành` bằng commit ghi nhận hậu kiểm trên nhánh task-04.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 01/12/2026 — đã merge PR #127 (`e32e1ea`); ghi nhận hậu kiểm, chuyển Hoàn thành. Trước đó cùng ngày — cài xong `rca/engine/ranker.py`, lệnh `rca-engine` (`rca/engine/cli.py`), mục `ranker`, `verdict`, `ablation.modalities` của config `rca-engine-dev.v1`, README mục "RCA engine":
  - Bằng chứng DoD: 16 ca test trong `tests/test_rca_engine_ranker.py`; chạy `rca-engine` trên 4 run fault pilot (hạng 1 là `course`, `ai`, `media`, `identity`; kết quả hợp lệ theo `schema_errors`, `ranking_violations`).
  - Cờ ghi đè (`--weights`, `--max-path-length`, `--edge-type-prior`, `--min-score`, `--min-gap`, `--require-supporting-evidence`) để task-05 chạy tổ hợp như baseline.
- Ghi chú/tồn đọng (chuyển task-04 và tuần 20):
  - Luật từ chối xét evidence của mọi candidate (đổi sau review: luật theo hạng 1 làm biến thể tắt graph ở pilot C3 bị từ chối); bảng ablation báo số `insufficient_evidence` theo biến thể.
  - Công tắc `modalities` chỉ hợp lệ khi đi cùng anomalies của detector chạy trên cùng tập modality (tuần 20).
