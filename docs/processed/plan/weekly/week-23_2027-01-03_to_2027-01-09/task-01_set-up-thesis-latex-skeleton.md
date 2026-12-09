# Task tuần: Khung LaTeX, bảng và hình sinh từ gói

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-01_set-up-thesis-latex-skeleton` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 04/01/2027 |
| Nhánh thực hiện | `feat/week-23/task-01-set-up-thesis-latex-skeleton` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo quyết định ngày 09/12/2026, báo cáo viết thân chương trước, ghép mẫu của trường sau. Task này dựng phần chung mà các task viết chương dùng, để mỗi chương chỉ còn việc viết chữ.

- **Khung LaTeX trung tính** trong `docs/thesis/`:
  - file gốc và một file chương cho mỗi chương, mở đầu, kết luận, phụ lục, tóm tắt (thứ tự theo [đề cương](../../thesis-outline-v1.md) mục 2);
  - **phần phụ thuộc mẫu tách riêng** trong một file (lớp tài liệu, lề, phông, trang bìa, lời cam đoan, danh mục, style trích dẫn), để khi có mẫu chỉ thay file đó. Chọn engine và gói tiếng Việt theo best practice (ví dụ XeLaTeX + `fontspec`, hoặc pdfLaTeX + `vietnam`), ghi lý do;
  - nạp `generated/numbers.tex` và `references.bib`; chọn BibTeX hay biblatex/biber, ghi lý do; quy ước nhãn (`chap:`, `sec:`, `tab:`, `fig:`) và quy ước đặt file hình, bảng;
  - cập nhật [README](../../../../thesis/README.md): bố cục, cách biên dịch, quyết định 09/12/2026; cập nhật [đề cương](../../thesis-outline-v1.md) mục 4.2 (đang ghi "viết khi có mẫu").
- **Bảng LaTeX sinh từ gói:** script đọc bảng Markdown trong gói `final-results-v1` (danh mục ở đề cương mục 4.1) và sinh `.tex`, không gõ tay. Giữ chú thích "Nguồn: …" thành caption hoặc ghi chú bảng. Bảng rộng (ví dụ `e2-methods` 11 cột) có cách trình bày (xoay trang hoặc tách cột), ghi lựa chọn.
- **Hình đổi từ SVG của gói:** 9 hình, không vẽ lại, không đổi số; bản PDF cho báo cáo và bản PNG cho slide (task-07) đổi bằng cùng công cụ, mỗi file có sha256 của SVG nguồn bên cạnh. Cần `rsvg-convert` hoặc công cụ tương đương (overview, Quyết định cần chốt).
- **Hình vẽ mới (TikZ hoặc SVG có nguồn) của task-03, task-04:** quyết cách để `check` không báo tọa độ và tham số trong hình là số gõ tay (ví dụ hình là file nguồn riêng biên dịch ra PDF kèm sha256, hoặc bỏ qua môi trường `tikzpicture` có lý do), ghi ở README.
- **`references.bib` cho lần biên dịch đầu** (tồn đọng tuần 22, [đề cương](../../thesis-outline-v1.md) mục 6). File này sinh bởi `tools/references/generate_bib.py`, nên sửa trong script rồi sinh lại (không sửa tay, sẽ mất khi sinh lại), ghi ở README: bọc `{}` cho từ viết tắt trong tiêu đề (BARO, RCA, LLM…); ký tự `ı` trong "Atıl" theo engine đã chọn; trường `version`, `url`, `eid` mà BibTeX cổ điển bỏ qua. Trường `note` của 6 mục `chưa kiểm` xử lý ở task-06 theo style của mẫu.
- **Mở rộng `thesis_sources.py check`:**
  - bảng sinh ra khớp với sinh lại từ gói (như cách kiểm `numbers.tex`);
  - sha256 ghi cạnh hình khớp SVG trong gói;
  - bảng sinh ra được miễn quét số gõ tay vì đã kiểm bằng sinh lại; phần miễn chỉ áp cho đúng các file do script sinh, không áp cho file chương;
  - nếu chương cần: sửa hai tồn đọng của bộ quét số gõ tay (số kèm đơn vị độ dài trong văn xuôi) và tách nghìn của macro (đổi output của `build` thì đối chiếu lại bảng runtime).
- **Test** cho phần mới. Script dùng thư viện chuẩn; test chạy bằng pytest như test hiện có ([README](../../../../thesis/README.md) mục Test), chạy tay vì CI không chạy test trong `docs/thesis/`.
- **Biên dịch thử** khung rỗng có một bảng, một hình, một macro, một trích dẫn, nếu Bách đã cài TeX. Nếu Bách chọn Overleaf: ghi cách tải lên và nhờ Bách biên dịch.

### Không thực hiện

- Không viết nội dung chương (task-02 đến task-05, task-10).
- Không tự chọn mẫu của trường; khung chỉ là trung tính.
- Không sửa file của gói `final-results-v1`, không tính số mới.
- Không thêm phụ thuộc vào `pyproject.toml`; script dùng thư viện chuẩn.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: [đề cương](../../thesis-outline-v1.md) mục 4, 5; [README `docs/thesis/`](../../../../thesis/README.md); `tools/thesis_sources.py` và test của task-06 tuần 22; gói [`final-results-v1`](../../../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md).
- Người hoặc phần việc cần phối hợp: Bách quyết cách biên dịch (cài TeX hay Overleaf) và đưa mẫu khi có.
- Rủi ro/giả định:
  - Chưa có TeX thì không biên dịch thử được; DoD ghi rõ.
  - Bảng Markdown trong gói có định dạng khác nhau giữa các nhóm (report, runtime, case study); script phải báo lỗi khi gặp định dạng lạ, không đoán.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Khung LaTeX (file gốc, file chương, file phụ thuộc mẫu) | Code | `docs/thesis/` |
| Bảng LaTeX sinh từ gói | Code | `docs/thesis/generated/` |
| Hình PDF và PNG kèm sha256 SVG nguồn | Khác | `docs/thesis/` (thư mục hình do task đặt) |
| Script sinh bảng, đổi hình, phần mở rộng của `check`, test | Code | `docs/thesis/tools/` |
| README cập nhật | Docs | `docs/thesis/README.md` |

## Definition of Done

- [ ] Khung có đủ file chương theo đề cương; phần phụ thuộc mẫu nằm trong một file; README ghi bố cục, cách biên dịch, cách thay mẫu.
- [ ] Mọi bảng trong danh mục đề cương mục 4.1 có bản `.tex` sinh bằng script; mọi hình SVG có bản PDF và PNG kèm sha256 nguồn (hoặc ghi rõ chưa đổi vì thiếu công cụ, chờ Bách).
- [ ] `thesis_sources.py check` kiểm cả bảng và hình sinh ra, không báo số gõ tay ở file sinh; cách miễn cho hình vẽ mới đã ghi; test mới và cũ đạt; có test cho trường hợp bảng hoặc hình lệch gói.
- [ ] `references.bib` đã xử lý viết hoa, `ı` và các trường bị bỏ qua theo lựa chọn BibTeX hay biblatex.
- [ ] Khung rỗng biên dịch được (nêu engine, lệnh, log không lỗi), hoặc ghi rõ chưa biên dịch và lý do.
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
