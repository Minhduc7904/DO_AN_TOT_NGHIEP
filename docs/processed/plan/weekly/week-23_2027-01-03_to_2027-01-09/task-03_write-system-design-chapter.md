# Task tuần: Chương 2 — Phân tích và thiết kế hệ thống

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-03_write-system-design-chapter` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 05/01/2027 |
| Nhánh thực hiện | `docs/week-23/task-03-write-system-design-chapter` |

## Yêu cầu và phạm vi

### Cần thực hiện

Viết bằng LaTeX Chương 2 theo [đề cương](../../thesis-outline-v1.md) mục 2 (2.1 đến 2.6), nguồn chính là [tổng quan hệ thống](../../../architecture/system-overview-v1.md) và các tài liệu canonical ở mục 8 của nó.

- **Nội dung:** yêu cầu và phạm vi testbed (vì sao thu gọn theo ADR-001, 003, 005, 006); kiến trúc (11 runtime, 6 DB, RabbitMQ, MinIO, cạnh gọi, xác thực); observability; workload bán thực và tiêu chí độ thực đăng ký trước; tiêm lỗi và ground truth; chỗ thiết kế khác code ảnh hưởng tới cách đọc kết quả.
- **Hình và bảng còn thiếu trong gói** (đề cương mục 4.3): H-arch, H-flow, H-fault-timeline, T-cases.
  - Vẽ lại từ nguồn đã ghi (sơ đồ Mermaid ở system-overview mục 1, 2.2; tham số `fault-manifest-v2.json`; system-overview mục 5.1), không thêm số kết quả.
  - Nguồn hình (TikZ, hoặc SVG kèm file nguồn) commit cùng, theo cách task-01 đã quyết để `check` không báo số trong hình; chọn công cụ theo khả năng biên dịch, ghi lựa chọn.
- **Bảng và hình có trong gói** (`realism-summary`, `realism-measures`) lấy từ file sinh ở task-01.
- **Giới hạn phải nêu** theo đề cương: L16, L11; ở mục 2.4: L1 và D14, L3, L4, L34.

### Không thực hiện

- Không mô tả lại toàn bộ tài liệu thiết kế; chỉ phần cần để hiểu thực nghiệm. Chi tiết dài đưa phụ lục hoặc trỏ tài liệu trong repo.
- Không viết phương pháp phát hiện và RCA (task-04).
- Không sửa sơ đồ hay tài liệu nguồn trong `docs/processed/`; lệch phát hiện khi viết thì ghi trong PR.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 (khung, bảng sinh); task-02 (mềm: nhãn của Mở đầu, nếu chương này trỏ về); system-overview mục 1–5, 9; [workload-design-v1](../../../architecture/workload-design-v1.md); [workload-realism-report-v1](../../../architecture/workload-realism-report-v1.md); [fault-pilot-report-v1](../../../architecture/fault-pilot-report-v1.md); [findings](../../../architecture/final-test-findings-v1.md) mục 6, 7.
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định: vẽ hình kiến trúc tốn thời gian; giữ hình ở mức khối và cạnh chính, đủ đọc trên trang A4.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Chương 2 | Docs | File chương tương ứng trong `docs/thesis/` |
| Hình H-arch, H-flow, H-fault-timeline và nguồn hình | Khác | Thư mục hình của `docs/thesis/` |
| Bảng T-cases | Docs | Trong chương hoặc file bảng |

## Definition of Done

- [ ] Đủ các mục 2.1–2.6 của đề cương; các giới hạn đề cương yêu cầu đều được nêu, kèm mã của findings.
- [ ] Ba hình (H-arch, H-flow, H-fault-timeline) và bảng T-cases đã có, có nguồn commit cùng; mỗi hình, bảng được trỏ từ văn bản.
- [ ] `thesis_sources.py check` không lỗi; biên dịch được cùng khung (hoặc ghi rõ chưa biên dịch và lý do).
- [ ] Mô tả kiến trúc khớp tổng quan hệ thống (số service, DB, cạnh gọi, tham số lỗi); review độc lập không còn must-fix.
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
