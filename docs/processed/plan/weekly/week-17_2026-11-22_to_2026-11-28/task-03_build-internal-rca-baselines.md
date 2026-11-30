# Task tuần: Baseline RCA nội bộ (Max anomaly, Earliest anomaly, Graph-aware simple) và ngưỡng tĩnh

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-03_build-internal-rca-baselines` |
| Tuần | `week-17_2026-11-22_to_2026-11-28` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 30/11/2026 (mốc bù tiến độ) |
| Nhánh thực hiện | `feat/week-17/task-03-build-internal-rca-baselines` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo [analysis-anomaly-rca-blueprint-v1](../../../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 12.6–12.7 và [evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 11, 15.2 (đoạn cuối), 16, 18.1–18.2. Bốn baseline cùng đầu vào là incident record và bảng điểm bất thường của detector đã freeze (`detector-e1.v1`, `incident-e1.v1`), xuất `RcaIncidentResult` đủ 10 candidate:

- **Max anomaly:** xếp service theo điểm bất thường lớn nhất trong cửa sổ incident.
- **Earliest anomaly:** xếp theo thời điểm bất thường sớm nhất (onset ước lượng).
- **Graph-aware simple:** điểm bất thường cộng một luật lan truyền cố định trên graph của task-01, chỉ cạnh sync, giới hạn độ dài đường đi `max_path_length` (blueprint mục 11.1, 17.5; graph có vòng nên không giả định DAG). Đây là phía "graph-aware" trong so sánh RQ2 với "severity-only", nên mọi thứ khác giữ như Max anomaly (protocol mục 11).
- **Ngưỡng tĩnh:** xếp service theo số tín hiệu vượt ngưỡng cố định (bộ ngưỡng của `detector-e1.v1`), có trong bảng chính E2 (protocol mục 15.2).

Áp dụng chung:

- Quy tín hiệu về candidate bằng bảng chủ sở hữu của task-01.
- Tie-break theo mục 18.1; policy cho candidate không có điểm (mục 18.2); deterministic (blueprint mục 12.7).
- `evidence[]` truy ngược được về artifact telemetry; `model.graph_ref`, `model.config_ref` ghi đủ lineage.
- `analyst_kind` theo protocol mục 3.2: ngưỡng tĩnh là `static_threshold_baseline`; ba baseline nội bộ là `rca_engine` (baseline nội bộ của engine, blueprint mục 12.6), phân biệt bằng `model.name`.
- Tham số còn mở (`max_path_length` và hệ số lan truyền của Graph-aware simple) đưa vào tập ứng viên của task-07, không chọn ở task này.

### Không thực hiện

- Không cài proposed ranker "Hướng 1" (tuần 18).
- Không chọn tham số trên validation (task-08) và không chấm test.
- Không dùng ground truth hay `fault_start` trong baseline.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: graph và bảng chủ sở hữu (task-01), schema và harness (task-02), anomalies và incident của tuần 16.
- Người hoặc phần việc cần phối hợp: task-07 khai báo tham số còn mở; task-08 chạy trên validation.
- Rủi ro/giả định:
  - Điểm bất thường của các detector khác thang đo. Baseline dùng đúng detector nuôi RCA mà task-07 khai báo, không trộn.
  - Max/Earliest anomaly dễ chọn `gateway` hoặc service triệu chứng (blueprint mục 12.1); `gateway` không là candidate nên phải quy về service phía sau theo luật đã ghi.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Bốn baseline, lệnh chạy, test | Code | `aiops-platform/training/src/aiops_training/rca/` |
| Config mặc định của từng baseline (`rca_config_version`) | Config | `aiops-platform/training/configs/` |

## Definition of Done

- [x] Bốn baseline xuất `RcaIncidentResult` hợp lệ theo harness của task-02 (đủ 10 candidate, tie-break đúng).
- [x] Test trên incident và điểm dựng tay cho từng baseline, gồm hòa điểm, candidate không có điểm, vòng trên graph.
- [x] Graph-aware simple chỉ khác Max anomaly ở thành phần graph (test kiểm khi tắt graph thì ranking trùng Max anomaly).
- [x] Chạy end-to-end trên run pilot (không phải validation) để kiểm code chạy đúng; test, lint đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#117](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/117).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Code đã review bằng agent riêng có chạy ca biên; should-fix đã sửa trong PR (xem mô tả PR). CI GitHub đạt trước khi merge. PR #117 được Bách (người phụ trách) merge ngày 30/11/2026 (merge commit `8ef3df3`) trước khi finalization; card chuyển `Hoàn thành` bằng commit ghi nhận hậu kiểm trên nhánh task-04 theo yêu cầu của Bách.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 30/11/2026 — đã merge PR #117 (`8ef3df3`); ghi nhận hậu kiểm, chuyển Hoàn thành. Trước đó cùng ngày — cài xong gói `rca/` (README `aiops-platform/training`, mục *Baseline RCA nội bộ và ngưỡng tĩnh*), config `rca-baselines.v1`, lệnh `rca-baselines`:
  - Bốn baseline xuất `RcaIncidentResult` hợp lệ theo harness task-02 (đủ 10 candidate, tie-break đúng); `analyst_kind` `rca_engine` cho ba baseline nội bộ (phân biệt bằng `model.name`), `static_threshold_baseline` cho ngưỡng tĩnh.
  - Test trên incident và điểm dựng tay cho từng baseline: hòa điểm, candidate không điểm, nhiều candidate im lặng, quy tín hiệu `gateway`, cửa sổ phân tích, graph có vòng và giới hạn độ dài đường.
  - Graph-aware simple với `propagation_weight = 0` cho ranking và điểm trùng Max anomaly (test trên điểm dựng tay và `run_baseline`; reviewer kiểm thêm trên 4 incident pilot).
  - Chạy end-to-end trên bản sao 5 run pilot (fused, `detector-e1.v1`, `incident-e1.v1`) rồi chấm bằng `evaluate-rca`: Top-1 0,75 cho cả bốn, 0 run `diagnostic_only`. 288 test và ruff đạt.
  - Schema `RcaIncidentResult`, lưu kết quả và candidate set chuyển từ `evaluation/rca/` sang `rca/` để bên sinh kết quả không import evaluator.
  - Code review bằng agent riêng: không có must-fix; 7 should-fix (chiều `propagation_path`, onset từ episode sau `detected_at`, lineage `config_ref`, evidence của Earliest và ngưỡng tĩnh, kiểm tham số, đếm cửa sổ gateway hai lần) và các nit đã sửa. Chạy end-to-end cũng bắt được lỗi làm tròn điểm làm sai tie-break, đã sửa.
- Ghi chú/tồn đọng:
  - Tham số còn mở (`lookback_seconds`, `max_path_length`, `propagation_weight`, `graph_window_seconds`) đưa vào tập ứng viên của task-07.
  - Lan truyền theo `normalized_call_count` chia điểm triệu chứng của `gateway` theo tỉ lệ lưu lượng (điểm yếu đã biết của luật đơn giản, blueprint mục 12.5); proposed ranker xử lý ở tuần 18.
  - Evidence truy về bảng anomalies; truy về span/log làm cùng evidence aggregation tuần 18.
