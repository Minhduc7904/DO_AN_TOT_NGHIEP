# Task tuần: Slide bảo vệ và bộ câu hỏi Q&A

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-07_prepare-defense-slides-and-qa` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 08/01/2027 |
| Nhánh thực hiện | `feat/week-23/task-07-prepare-defense-slides-and-qa` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 23 ghi "slide, rehearsal, Q&A". Theo quyết định của Bách ngày 09/12/2026, slide làm bằng PowerPoint (`.pptx`).

- **Slide bảo vệ:**
  - mạch trình bày: vấn đề, mục tiêu và RQ, testbed và dữ liệu, phương pháp, thiết kế đánh giá, kết quả theo RQ (ba tầng, rút gọn), demo, hạn chế, kết luận;
  - thời lượng theo yêu cầu của trường (Bách cho biết). Chưa có thì giả định phần slide 15–20 phút, riêng với demo 13 phút của [kịch bản demo](../../../guides/demo-script-v1.md); ghi giả định và tổng thời lượng dự kiến của buổi bảo vệ;
  - hình kết quả là PNG đổi từ SVG của gói ở task-01 (kèm sha256 SVG nguồn), không vẽ lại số. Chưa có công cụ đổi thì Bách chèn SVG trực tiếp bằng PowerPoint, ghi trong PR;
  - ghi chú người nói (speaker notes) cho mỗi slide;
  - câu chữ kết quả theo findings, như báo cáo (không "tốt hơn", "ngang", "tương đương" cho giả thuyết không đạt).
- **Trọng tâm theo [ADR-008](../../../adr/adr-008-refocus-on-diagnosis-support-v1.md) (đề xuất):** kiểm trạng thái ADR trước khi viết. Được chấp nhận thì slide vấn đề và kết luận theo RQ6. Slide vẫn nêu giả thuyết chính E3 không đạt.
- **Cách tạo slide:** script sinh `.pptx` từ nguồn có thể review (ví dụ dàn ý Markdown hoặc Python), để sửa số hay câu chữ thì sinh lại. Thư viện tạo slide không thêm vào `pyproject.toml`: dùng `uv run --no-project --with python-pptx …` (không chạm `aiops-platform/training/uv.lock`) hoặc script có khai báo phụ thuộc riêng, ghi lệnh trong README. Bách vẫn sửa tay được file `.pptx`; sửa tay thì chạy lại script kiểm số.
- **Script kiểm số trên slide:** đọc chữ trong `.pptx` (định dạng zip và XML, thư viện chuẩn), tìm mọi số, đối chiếu với giá trị macro sinh từ gói (`numbers.tex`) hoặc danh sách cho phép kèm lý do (như `tex-allowlist.json`); thoát 1 khi có số không có nguồn. Có test.
- **Bộ câu hỏi Q&A:** các câu hội đồng dễ hỏi (vì sao testbed tự dựng, dữ liệu bán thực có thực không, vì sao không đủ bằng chứng, C6 dễ, engine so với cách thủ công, hệ thống giúp gì khi thủ công vẫn tìm ra, vì sao không để LLM tự chẩn đoán, giới hạn lớn nhất, tái lập thế nào, đóng góp riêng của từng thành viên…). Mỗi câu có câu trả lời ngắn và nguồn (mục báo cáo, findings, gói). Nền là [explanations-v2/18](../../../explanations-v2/18-progress-summary-to-week-19.md) mục 11, 12 và [22](../../../explanations-v2/22-week-22-release-and-thesis-preparation.md).

### Không thực hiện

- Không tập dượt (task-08) và không demo (task-09).
- Không thêm phụ thuộc vào `pyproject.toml` hay `uv.lock`.
- Không đưa số không có trong gói lên slide.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 (hình đổi từ gói); task-05 (câu chữ kết quả); [findings](../../../architecture/final-test-findings-v1.md); [`numbers.tex`](../../../../thesis/generated/numbers.tex); kịch bản demo.
- Người hoặc phần việc cần phối hợp: Bách cho biết thời lượng và mẫu slide của trường (nếu có); Bách xem bản nháp.
- Rủi ro/giả định:
  - Số trên slide định dạng khác macro (làm tròn, tách nghìn, phần trăm); script phải nêu rõ quy tắc so khớp, không so lỏng tới mức bỏ lọt.
  - Tạo `.pptx` cần thư viện ngoài thư viện chuẩn; cần mạng lần đầu để tải.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Slide bảo vệ `.pptx` và nguồn sinh slide | Khác, Code | `docs/thesis/slides/` |
| Script kiểm số trên slide và test | Code | `docs/thesis/tools/` |
| Bộ câu hỏi Q&A | Docs | `docs/processed/guides/defense-qa-v1.md` |
| README cập nhật (lệnh sinh và kiểm slide) | Docs | `docs/thesis/README.md` |

## Definition of Done

- [ ] Slide đủ mạch trình bày, có speaker notes; thời lượng ước tính trong khoảng mục tiêu (ghi giả định).
- [ ] Script kiểm số chạy trên slide không báo lệch; test đạt, có test cho số không có nguồn.
- [ ] Mọi hình kết quả trên slide lấy từ gói; câu chữ kết quả không vi phạm luật của findings.
- [ ] Q&A có câu trả lời và nguồn cho mỗi câu; mọi số trong Q&A trỏ đúng macro hoặc bảng của gói; review độc lập không còn must-fix.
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
