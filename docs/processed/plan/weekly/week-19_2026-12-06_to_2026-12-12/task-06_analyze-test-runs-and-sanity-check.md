# Task tuần: Chạy pipeline trên run test và sanity check

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-06_analyze-test-runs-and-sanity-check` |
| Tuần | `week-19_2026-12-06_to_2026-12-12` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 12/12/2026 |
| Nhánh thực hiện | `feat/week-19/task-06-analyze-test-runs-and-sanity-check` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo plan v0.4 tuần 19 phần B ("chạy pipeline trên toàn bộ run; tính metric; sanity check ground truth, data quality và leakage"):

- Chạy pipeline `aiops-training analyze` (đọc artifact runner đã export) từ merge commit freeze, với config đã freeze, trên mọi run giữ slot: quality → feature → detector (`fused` và `static`) → incident → engine và mọi baseline của `rca-e2.v1`, cộng random và xếp hạng hằng; manifest lần chạy có sha256 config khớp freeze manifest.
- Sinh evaluation artifact chính trên **artifact đầy đủ**: phát hiện (`evaluate-detection` cho cả `fused` và `static`, trên mọi run giữ slot, đầu vào E1) và RCA end-to-end cho từng phương pháp (`evaluate-rca`), bằng harness ở commit freeze. Không đọc kết quả để đổi bất cứ thứ gì.
- **Sanity check** (báo cáo ngắn):
  - ground truth: mọi fault run có `RunGroundTruth` `valid`, `verify-raw-ground-truth` đạt; run khỏe không có fault;
  - chất lượng: lý do `partial` từng run thuộc loại được nhận (bảng F mục 6.1.1); trace ở 4 slot cao điểm theo quyết định của task-03;
  - leakage: pipeline không đọc ground truth (test import, manifest lần chạy), baseline z fit trên train, không có config nào chọn sau `frozen_at`; ngày log Moodle không trùng giữa split;
  - độ thực workload của run test theo tiêu chí v2 (chỉ chấm và báo, không đổi ngưỡng).

### Không thực hiện

- Không chạy E3/E5, không viết bảng kết quả hay phân tích RQ (tuần 20).
- Không sửa engine, baseline hay config theo kết quả; bug cài đặt rõ ràng xử lý theo protocol mục 6.4 (ghi bug, bump version, chạy lại toàn bộ phần bị ảnh hưởng).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-05 (run test); task-01 (harness), task-04 (freeze manifest).
- Người hoặc phần việc cần phối hợp: tuần 20 dùng predictions và evaluation artifact của task này.
- Rủi ro/giả định: chạy xen campaign thì chỉ giữa hai run, một lệnh nặng mỗi lúc. Thời gian đo ở task này (máy đang chạy stack) không dùng cho RQ5/E4; benchmark runtime chạy lại trên máy rảnh ở tuần 20.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Kết quả pipeline (manifest lần chạy, incident, `RcaIncidentResult`) | Data | `aiops-platform/training/evaluations/test-v1/` |
| Evaluation artifact phát hiện và RCA trên artifact đầy đủ | Data | `aiops-platform/training/evaluations/test-v1/` |
| Báo cáo sanity check | Docs | `docs/processed/architecture/` |

## Definition of Done

- [ ] Mọi run giữ slot có kết quả pipeline, mọi bước thoát 0 hoặc lỗi được ghi; sha256 config khớp freeze manifest.
- [ ] Có evaluation artifact phát hiện và RCA cho mọi phương pháp của E2 trên artifact đầy đủ.
- [ ] Báo cáo sanity check phủ ground truth, chất lượng, leakage, độ thực; không mục nào bị bỏ ngỏ.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 02/12/2026 — lập card.
- Ghi chú/tồn đọng: Chưa có.
