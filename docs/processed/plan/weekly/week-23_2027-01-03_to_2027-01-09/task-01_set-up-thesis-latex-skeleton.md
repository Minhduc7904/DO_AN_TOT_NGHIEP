# Task tuần: Khung LaTeX, bảng và hình sinh từ gói

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-01_set-up-thesis-latex-skeleton` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Chờ review |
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

- [x] Khung có đủ file chương theo đề cương; phần phụ thuộc mẫu nằm trong một file; README ghi bố cục, cách biên dịch, cách thay mẫu.
- [x] Mọi bảng trong danh mục đề cương mục 4.1 có bản `.tex` sinh bằng script; mọi hình SVG có bản PDF và PNG kèm sha256 nguồn (hoặc ghi rõ chưa đổi vì thiếu công cụ, chờ Bách).
- [x] `thesis_sources.py check` kiểm cả bảng và hình sinh ra, không báo số gõ tay ở file sinh; cách miễn cho hình vẽ mới đã ghi; test mới và cũ đạt; có test cho trường hợp bảng hoặc hình lệch gói.
- [x] `references.bib` đã xử lý viết hoa, `ı` và các trường bị bỏ qua theo lựa chọn BibTeX hay biblatex.
- [x] Khung rỗng biên dịch được (nêu engine, lệnh, log không lỗi), hoặc ghi rõ chưa biên dịch và lý do.
- [x] `freeze_results.py check --hashes-only` và `freeze.mjs check --allow-test-runs` không lỗi; diff chỉ trong `docs/`.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#168](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/168).
- Kết quả review: review độc lập bằng agent (opus, high): 1 must-fix (`\begin{tikzpicture}` trong comment làm bộ quét bỏ sót đoạn văn), 8 should-fix, khoảng 12 nit; đã sửa hết (`dbee390`). Reviewer đối chiếu độc lập chữ của 61/61 bảng với nguồn: khớp. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp); merge theo chỉ thị của Bách.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 09/12/2026 — làm xong phần việc, sửa theo review độc lập.
  - **Khung** ở `docs/thesis/`: `main.tex`, `template.tex` (mọi phần phụ thuộc mẫu, giao diện năm lệnh `\Thesis…`), `common.tex`, `chapters/` (Mở đầu, chương 1–6), `appendices/` (A–F), `frontmatter/abstract.tex`, `figures/` (hình vẽ tay, chỉ TikZ), `catalog.tex`, `latexmkrc`. XeLaTeX + biblatex/biber, phông TeX Gyre (lý do ở `template.tex` và README mục Biên dịch).
  - **Bảng:** `thesis_sources.py build` sinh 61 bảng LaTeX (`longtblr`) từ 41 file Markdown của danh mục đề cương mục 4.1; 16 bảng in ngang trang. Test đối chiếu toàn bộ chữ và số của cả 61 bảng với khối Markdown nguồn.
  - **Hình:** `thesis_sources.py figures` đổi 9 SVG sang PDF và PNG bằng `rsvg-convert` 2.58.0 (`SOURCE_DATE_EPOCH=0`); `figures.json` ghi sha256 nguồn và file ra; đổi lại trên cùng máy ra đúng byte (test).
  - **`check`** thêm bước 7 (bảng so bản sinh lại, file thiếu, file lạ) và 8 (hình so sha256); file sinh không quét số gõ tay; `tikzpicture` chỉ được miễn trong `figures/`, bỏ sau comment; `\ding`, `\newenvironment` không quét.
  - **`references.bib`:** sinh lại qua `generate_bib.py`, tiêu đề bọc `{}` cho từ viết tắt, `A/B`, tên riêng (`PROPER`, `Open University`); `ı`, `url`, `version`, `eid` do XeLaTeX và biber xử lý; `note` không in (`\DeclareSourcemap`); chuỗi danh mục dùng tiếng Anh.
  - **Biên dịch** (TeX Live 2023, từ `build/` rỗng): `main.tex` 18 trang, không lỗi, không tràn lề. `catalog.tex` 95 trang, 0 ký tự thiếu phông, 58/58 mục qua biber, không cảnh báo biblatex, còn 32 chỗ tràn lề nhỏ trong ô bảng (lớn nhất khoảng 25pt).
  - **Kiểm:** pytest 120 đạt (trước task 30), ruff check và format đạt, `thesis_sources.py check` đạt; `freeze_results.py check --hashes-only` `errors: []`, 1.321 file; `freeze.mjs check --allow-test-runs` `errors: []`, `test_runs: 23`; diff chỉ trong `docs/`.
  - Cập nhật [README `docs/thesis/`](../../../../thesis/README.md) (cấu trúc, bảng và hình, biên dịch, quy ước nhãn, thay mẫu) và [đề cương](../../thesis-outline-v1.md) mục 4.2.
- Ghi chú/tồn đọng:
  - Chưa thử biên dịch trên Overleaf (README ghi bỏ `latexmkrc` khi tải lên).
  - Macro chưa tách nghìn (tồn đọng tuần 22): chưa chương nào cần số runtime từ 1000 trở lên; xử lý khi chương 4 hoặc phụ lục D cần.
  - Bộ quét vẫn lọt số dính đơn vị độ dài trong văn xuôi (`16mm`), tồn đọng tuần 22; giữ nguyên, review chương đối chiếu số với macro.
