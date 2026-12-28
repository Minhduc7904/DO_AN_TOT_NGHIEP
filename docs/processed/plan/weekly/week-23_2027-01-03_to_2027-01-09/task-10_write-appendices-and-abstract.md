# Task tuần: Phụ lục và tóm tắt

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-10_write-appendices-and-abstract` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Trung bình |
| Hạn dự kiến | 07/01/2027 |
| Nhánh thực hiện | `docs/week-23/task-10-write-appendices-and-abstract` |

## Yêu cầu và phạm vi

### Cần thực hiện

Tách khỏi task-05 để chương kết quả được review riêng. Ưu tiên Trung bình vì phần lớn là bảng sinh sẵn; task-06 cần task này nên không bỏ được. Viết bằng LaTeX phụ lục A–F và tóm tắt theo [đề cương](../../thesis-outline-v1.md) mục Phụ lục.

- **Phụ lục A–F:**
  - A. Kết quả theo run: bảng `e1-per-run`, `rca-per-run`, `e4-per-run`, `realism-per-run` sinh ở task-01;
  - B. Case study C6 (E8): chuỗi evidence của engine so với `base-manual-auto`; `case-study-c6/out/timeline.svg`, `windows.md`;
  - C. Phân tích lỗi C3; C2, C4, C6: `c3-tables.md`, `c246-tables.md`;
  - D. Runtime: thời gian và tài nguyên (`runtime/summary/tables/`; số từ 1000 trở lên theo quy tắc tách nghìn task-01 đã chốt);
  - E. Tái lập và demo: kiểm gói kết quả, dựng hệ thống, kịch bản demo; các giới hạn mới của tuần 22 ([overview tuần 23](weekly-overview.md), mục rủi ro và quyết định). Kết quả buổi tập và Gate M6 do task-09 bổ sung;
  - F. Sai lệch và giới hạn đầy đủ: D1–D16, L1–L36 (findings mục 6, 7), cộng các giới hạn không có mã L: giới hạn mới của tuần 22 và danh sách tồn đọng ở overview tuần 23. Ghi rõ phần nào ngoài findings.
- **Tóm tắt:** bản tiếng Việt nêu vấn đề, cách làm, kết quả ở tầng đăng ký (đúng câu chữ của findings), giới hạn chính. Bản tiếng Anh nếu mẫu yêu cầu; chưa có mẫu thì để chỗ.
- **Trọng tâm theo [ADR-008](../../../adr/adr-008-refocus-on-diagnosis-support-v1.md) (đề xuất):** kiểm trạng thái ADR trước khi viết. Được chấp nhận thì tóm tắt nêu RQ6 trước. Tóm tắt luôn nêu giả thuyết chính E3 không đạt; chỉ nhắc E9 khi đã chạy.
- Mọi số qua macro hoặc bảng sinh từ gói; thêm số thì theo README `docs/thesis/` mục Số liệu.

### Không thực hiện

- Không viết lại nội dung chương 5, 6; phụ lục chỉ đưa chi tiết và trỏ về chương.
- Không đặt mã L mới cho giới hạn ngoài findings (findings thuộc gói, không sửa); ghi bằng mô tả và nguồn.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 (bảng, hình); task-05 (mềm: nhãn chương 5, 6, câu chữ kết quả cho tóm tắt); [findings](../../../architecture/final-test-findings-v1.md) mục 6, 7; [case study C6](../../../architecture/final-test-case-study-c6-v1.md); [error analysis C3](../../../architecture/final-test-error-analysis-c3-v1.md), [C2, C4, C6](../../../architecture/final-test-error-analysis-c2-c4-c6-v1.md); [báo cáo runtime](../../../architecture/final-test-runtime-report-v1.md); [runbook](../../../guides/reproducibility-runbook-v1.md); [kịch bản demo](../../../guides/demo-script-v1.md).
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định: bảng phụ lục dài và rộng; cách trình bày theo lựa chọn của task-01 (xoay trang, tách cột).

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Phụ lục A–F | Docs | File phụ lục trong `docs/thesis/` |
| Tóm tắt | Docs | File tóm tắt trong `docs/thesis/` |

## Definition of Done

- [ ] Đủ phụ lục A–F theo đề cương; mọi bảng, hình được trỏ từ văn bản; phụ lục F có đủ D1–D16, L1–L36 và các giới hạn ngoài findings kèm nguồn.
- [ ] Tóm tắt dùng đúng câu chữ tầng đăng ký của findings; không có "tốt hơn", "ngang", "tương đương" cho giả thuyết không đạt.
- [ ] `thesis_sources.py check` không lỗi; biên dịch được cùng khung (hoặc ghi rõ chưa biên dịch và lý do).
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
