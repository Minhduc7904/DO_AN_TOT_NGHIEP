# Task tuần: Chương 5 và chương 6 — Kết quả, kết luận

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-05_write-results-and-conclusion-chapters` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 07/01/2027 |
| Nhánh thực hiện | `docs/week-23/task-05-write-results-and-conclusion-chapters` |

## Yêu cầu và phạm vi

### Cần thực hiện

Viết bằng LaTeX phần trả lời câu hỏi nghiên cứu: Chương 5 (Kết quả và thảo luận), Chương 6 (Kết luận và hướng phát triển), theo [đề cương](../../thesis-outline-v1.md) mục 2, 3. Nguồn câu chữ là [findings](../../../architecture/final-test-findings-v1.md); số chỉ qua macro.

- **Chương 5, mỗi RQ ba tầng** (đề cương mục 3):
  - **đăng ký:** chỉ "đạt" hoặc "không đủ bằng chứng để kết luận khác biệt";
  - **mô tả:** theo case, delta, không kết luận;
  - **cơ chế:** finding khám phá kèm mức bằng chứng (findings mục 1.2), đọc kèm L29.
  - Bảng và hình của từng RQ theo cột cuối bảng đề cương mục 3; giới hạn, sai lệch theo cột "Giới hạn, sai lệch".
  - RQ1 trích F6, không phải F4 (lỗi ghi ở findings mục 3, đề cương đã ghi).
  - Câu RQ6 với `base-manual-auto` (b = c = 0) viết đúng như đề cương: không có cặp bất đồng nên không có dữ liệu để phân biệt; không viết "ngang".
  - Mục thảo luận **độ nhạy của thiết kế** (16 fault run, khác biệt chỉ ở 4 run C3; mức tối thiểu cặp bất đồng; C6 dễ với mốc xếp hạng hằng) và chuyển "hướng phát triển" sang chương 6.
- **Chương 6:** kết luận ở mức tầng đăng ký kèm mức bằng chứng; hạn chế theo nhóm (findings §6.1–§6.5); hướng phát triển (đề cương mục 6.3).
- **Trọng tâm theo [ADR-008](../../../adr/adr-008-refocus-on-diagnosis-support-v1.md) (đề xuất):** kiểm trạng thái ADR trước khi viết. Được chấp nhận thì phần thảo luận và kết luận xoay quanh RQ6 (hệ thống hỗ trợ chẩn đoán tới đâu, phần nào chưa đo). E3 không đạt vẫn nêu đầy đủ. E9 chỉ có mục riêng khi đã chạy; chưa chạy thì vào hướng phát triển.
- Thêm số còn thiếu: thêm dòng vào đề cương mục 5, chạy `build`, commit cả đề cương và `numbers.tex` (README `docs/thesis/` mục Số liệu). Không tính số mới ngoài gói.

### Không thực hiện

- Không kết luận vượt tầng đăng ký; không gộp tầng mô tả hay cơ chế thành kết luận.
- Không đổi phép kiểm, không chạy thêm phân tích (quyết định 08/12/2026).
- Không sửa findings hay file của gói; lỗi trong findings thì ghi chỗ khác như đề cương đã làm với F6.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 (bảng, hình); task-04 (mềm: nhãn chương 3, 4); findings mục 0–8; [case study C6](../../../architecture/final-test-case-study-c6-v1.md); [error analysis C3](../../../architecture/final-test-error-analysis-c3-v1.md), [C2, C4, C6](../../../architecture/final-test-error-analysis-c2-c4-c6-v1.md). Phụ lục và tóm tắt ở task-10.
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định: chương nặng nhất về số liệu và câu chữ; review độc lập tập trung vào từng câu kết luận so với findings.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Chương 5, chương 6 | Docs | File chương tương ứng trong `docs/thesis/` |
| Đề cương mục 5 và `numbers.tex` (nếu thêm số) | Docs, Code | `docs/processed/plan/thesis-outline-v1.md`, `docs/thesis/generated/numbers.tex` |

## Definition of Done

- [ ] Mỗi RQ có ba tầng; mỗi câu ở tầng đăng ký khớp findings mục 3 (liệt kê đối chiếu trong PR); có mục "độ nhạy của thiết kế" theo quyết định 08/12/2026; "hướng phát triển" ở chương 6 mục 6.3.
- [ ] Chương 6 đủ mục 6.1–6.3 theo đề cương; mọi bảng, hình được trỏ từ văn bản.
- [ ] Không có câu "tốt hơn", "ngang", "tương đương" cho giả thuyết không đạt (tìm cả bằng lệnh, kết quả trong PR).
- [ ] `thesis_sources.py check` không lỗi (không số gõ tay, macro khớp gói); biên dịch được cùng khung (hoặc ghi rõ chưa biên dịch và lý do).
- [ ] Review độc lập không còn must-fix.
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
