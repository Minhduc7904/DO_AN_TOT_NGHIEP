# Task tuần: Thành phần điểm A, T, P, E của RCA engine trên graph v2

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-01_build-rca-score-components` |
| Tuần | `week-18_2026-11-29_to_2026-12-05` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 02/12/2026 (mốc bù tiến độ) |
| Nhánh thực hiện | `feat/week-18/task-01-build-rca-score-components` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo [analysis-anomaly-rca-blueprint-v1](../../../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 11, 12.1–12.3, 12.5, 12.7 và [evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 11, 12, 18.1–18.2. Cho mỗi incident và mỗi candidate của `service-candidates.v1`, tính bốn thành phần điểm, mỗi thành phần chuẩn hóa về [0, 1] với luật chuẩn hóa ghi trong config:

- **A(s), anomaly severity:** độ lớn bất thường fused của service trong cửa sổ phân tích (cùng cửa sổ incident với các baseline: onset `estimated_start_time`, kết thúc `detected_at`, lookback như `rca-candidates.v1`). A phải là biến đổi đơn điệu của chính điểm mà Max anomaly dùng (`rca/baselines.py`, cùng cửa sổ, cùng tie-break), để engine chỉ còn A cho ranking trùng Max anomaly (so sánh severity-only của protocol mục 11).
- **T(s), temporal precedence:** service có bất thường sớm hơn triệu chứng liên quan được điểm cao hơn; chịu được cửa sổ chồng nhau và độ trễ nhân quả dài (C4, C6); service im lặng dùng thời điểm im lặng làm mốc.
- **P(s), propagation compatibility:** đường lan ngược từ candidate tới service có triệu chứng trên graph v2 (blueprint mục 11, config `graph.v1`), công thức riêng cho từng loại cạnh (blueprint mục 12.5):
  - `sync`: lỗi ở callee lan ngược tới caller, có `temporal_consistency`;
  - `async`: triệu chứng ở queue của worker tiêu thụ, phân biệt producer với tài nguyên của consumer;
  - `auth`: chấp nhận độ trễ tới TTL token, độ rộng nhiều service cùng lỗi là bằng chứng chính;
  - `shared-resource`: chỉ cộng khi không có đường `sync`/`async` giải thích được triệu chứng, prior yếu.
  - Giới hạn độ dài đường đi `max_path_length`, không đếm một triệu chứng hai lần, chịu được vòng `course → ai → course`. Task này sở hữu phần duyệt đường; task-02 dùng lại để sinh `propagation_path`.
  - Tách `temporal_consistency` thành phần riêng tắt được, để công tắc RQ3 của task-03 tắt cả T lẫn phần thời gian trong P (protocol mục 12).
- **E(s), edge degradation:** dependency đi ra của service **và của worker cùng owner** (bảng chủ sở hữu `owner-map.v1`) có latency/error/timeout tăng, component evidence thuộc service đó (blueprint mục 11.3, 12.3). Cạnh `dependency` tới hạ tầng (PostgreSQL, MinIO, provider LLM, …) được xử lý ở thành phần này, không ở P. Luật "worker cùng owner" có sẵn trong blueprint mục 12.3 từ trước tuần 17; ghi nguồn này trong PR để task-04 truy nguồn.
- Tham số còn mở (`max_path_length`, `edge_type_prior`, luật chuẩn hóa nếu có lựa chọn) đặt trong config có version, giá trị mặc định có lý do; không chọn ở task này.
- Deterministic: sort không phụ thuộc thứ tự dict/graph; NaN/thiếu có fallback rõ (mục 18.2); thành phần nào không tính được vì thiếu modality thì ghi lý do, không điền 0 im lặng.
- Phát triển và chạy thử end-to-end **chỉ trên bản sao run pilot** (split pilot tuần 15); không đọc run validation hay test.

### Không thực hiện

- Không tính V(s) và evidence (task-02); không ghép điểm, không `verdict` (task-03).
- Không chọn tham số trên validation (task-04, task-05).
- Không dùng ground truth, `fault_start`, tên case hay tên fault trong tính điểm.
- Không thêm luật riêng cho một case cụ thể (ví dụ chỉ để sửa C3).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: graph và bảng chủ sở hữu (task-01 tuần 17), incident và anomalies fused (tuần 16), baseline RCA nội bộ (task-03 tuần 17) để dùng lại phần đọc incident/điểm.
- Người hoặc phần việc cần phối hợp: task-03 ghép điểm; task-04 khai báo tham số còn mở.
- Rủi ro/giả định:
  - Công thức async, auth, shared-resource là đề xuất chưa kiểm chứng (blueprint mục 12.5). Bốn case MVP có `dependency`, `auth` (C6) và async (C3 `ai → ai-worker`, C4 thumbnail và bàn giao qua DB); shared-resource chỉ có ở C1 (Target) nên chưa kiểm được trên dữ liệu thật.
  - Thành phần E dễ trùng với Max anomaly nếu chỉ dùng cùng tín hiệu; ghi rõ tín hiệu nào mỗi thành phần đọc để ablation tuần 20 tách được.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Mô-đun thành phần điểm A/T/P/E và test | Code | `aiops-platform/training/src/aiops_training/rca/engine/` |
| Config mặc định của thành phần (tham số mở, luật chuẩn hóa) | Config | `aiops-platform/training/configs/` |

## Definition of Done

- [ ] Bốn thành phần trả giá trị trong [0, 1] cho đủ 10 candidate, có lý do khi không tính được.
- [ ] Test trên incident/graph dựng tay cho từng loại cạnh (sync, async, auth, shared-resource), có vòng, có service im lặng, có worker cùng owner.
- [ ] Test determinism: cùng đầu vào cho cùng điểm và cùng thứ tự khi đổi thứ tự cạnh/dict.
- [ ] Test A đơn điệu theo điểm của Max anomaly trên cùng đầu vào.
- [ ] Chạy end-to-end trên run pilot (không phải validation) để kiểm code chạy đúng; test, lint đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 01/12/2026 — lập card.
- Ghi chú/tồn đọng:
