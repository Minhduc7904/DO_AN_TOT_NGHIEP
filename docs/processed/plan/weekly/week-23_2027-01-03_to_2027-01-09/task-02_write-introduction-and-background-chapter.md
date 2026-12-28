# Task tuần: Mở đầu và chương 1

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-02_write-introduction-and-background-chapter` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 05/01/2027 |
| Nhánh thực hiện | `docs/week-23/task-02-write-introduction-and-background-chapter` |

## Yêu cầu và phạm vi

### Cần thực hiện

Viết bằng LaTeX phần Mở đầu và Chương 1 (Cơ sở lý thuyết và nghiên cứu liên quan) theo [đề cương](../../thesis-outline-v1.md) mục 2, vào khung của task-01.

- **Mở đầu:** bối cảnh và vấn đề, mục tiêu, câu hỏi nghiên cứu (RQ1–RQ6 và ánh xạ sang E1–E8), phạm vi (MVP, Target chọn lọc, Stretch không làm; 4 case; E6 không làm, E7 không áp dụng), đóng góp, cấu trúc báo cáo. Bảng RQ → E nếu đặt ở đây thì chương 4 trỏ về, không lặp.
- **Chương 1:** mục 1.1 đến 1.6 của đề cương (observability, phát hiện bất thường, RCA, AIOps, mô hình hóa workload, thống kê cho so sánh cặp).
  - Mỗi mục trích đúng các khóa BibTeX đề cương ghi; thêm khóa mới thì thêm vào `references.bib` theo cách ở [README](../../../../thesis/README.md) mục Trích dẫn.
  - Viết lại cho người đọc báo cáo, không chép tài liệu kỹ thuật hay literature-matrix.
  - Nghiên cứu liên quan nêu chỗ đồ án khác các công trình (đánh giá có đăng ký trước, testbed có ground truth kiểm độc lập), không tuyên bố vượt hơn.
- **Trọng tâm theo [ADR-008](../../../adr/adr-008-refocus-on-diagnosis-support-v1.md) (đề xuất):** kiểm trạng thái ADR trước khi viết. Được chấp nhận thì mở đầu bằng vấn đề công sức chẩn đoán và nêu RQ6 là câu hỏi trọng tâm; chưa được chấp nhận thì viết theo ADR-006, ADR-007. Trong cả hai trường hợp: nêu bằng chứng truy vết thủ công tốn công (`zhou2021fault`), không viết "giúp người nhanh hơn".
- Câu chữ theo luật của đề cương mục 1. Đóng góp không được nói quá kết quả: các giả thuyết không đạt viết đúng "không đủ bằng chứng để kết luận khác biệt".

### Không thực hiện

- Không viết chương 2 trở đi.
- Chỉ trích khóa đã có trong `references.bib`; thêm khóa mới thì kiểm metadata, chưa kiểm được thì ghi `chưa kiểm` trong `note`.
- Không gõ tay số kết quả; số trong Mở đầu (nếu có) qua macro.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 (khung); đề cương mục 2 (Mở đầu, Chương 1), mục 6; [`references.bib`](../../../../thesis/references.bib); [literature-matrix-v1](../../literature-matrix-v1.md); [research-questions-and-metrics-v2](../../../direction/research-questions-and-metrics-v2.md); [project-scope-v2](../../../direction/project-scope-v2.md).
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định: 6 mục BibTeX `chưa kiểm` (task-05 tuần 22) có trường `note` mà style có thể in ra; xử lý khi có mẫu (task-06), ghi lại mục nào được trích.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Mở đầu | Docs | File chương tương ứng trong `docs/thesis/` |
| Chương 1 | Docs | File chương tương ứng trong `docs/thesis/` |

## Definition of Done

- [ ] Đủ các mục của đề cương cho Mở đầu và Chương 1; mỗi mục của chương 1 có trích dẫn theo đề cương.
- [ ] Mọi khóa `\cite` có trong `references.bib`; `thesis_sources.py check` không lỗi (không có số gõ tay).
- [ ] Biên dịch được cùng khung (hoặc ghi rõ chưa biên dịch và lý do); không có tham chiếu hay trích dẫn chưa giải quyết trong log.
- [ ] Review độc lập không còn must-fix; không có câu "tốt hơn", "ngang", "tương đương" cho giả thuyết không đạt.
- [ ] `freeze_results.py check --hashes-only` và `freeze.mjs check --allow-test-runs` không lỗi; diff chỉ trong `docs/`.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 09/12/2026 — lập card.
- Ghi chú/tồn đọng: không.
