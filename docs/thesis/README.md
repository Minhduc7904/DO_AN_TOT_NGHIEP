# Báo cáo đồ án (LaTeX)

Thư mục chứa nguồn LaTeX, BibTeX và công cụ của báo cáo đồ án. Đăng ký ở [naming-rules](../processed/rules/naming-rules.md) mục Tài liệu.

> **Trạng thái (09/12/2026):** chưa có nguồn LaTeX. Báo cáo viết từ đầu bằng LaTeX khi Bách đưa mẫu và yêu cầu của trường (quyết định 08/12/2026). Hiện có: BibTeX nháp, macro số liệu sinh từ gói và công cụ sinh, kiểm nguồn. Đề cương ở [`thesis-outline-v1`](../processed/plan/thesis-outline-v1.md).

## Cấu trúc

| Đường dẫn | Nội dung | Trạng thái |
| --- | --- | --- |
| `references.bib` | Danh mục trích dẫn; mỗi mục có `note` ghi nguồn đã kiểm hoặc `chưa kiểm` kèm lý do | Nháp (task-05 tuần 22) |
| `tools/references/` | Script lấy metadata từ Crossref, DataCite, arXiv và sinh `references.bib`; bản lưu metadata đã lấy | Có |
| `tools/thesis_sources.py` | Sinh macro số liệu (`build`) và kiểm nguồn của báo cáo (`check`), task-06 tuần 22 | Có |
| `tools/tests/` | Test của `thesis_sources.py` | Có |
| `tools/tex-allowlist.json` | Số được gõ tay trong `.tex`, mỗi mục kèm lý do (mục Số gõ tay) | Rỗng |
| `generated/numbers.tex` | Macro số liệu sinh từ gói `final-results-v1`; không sửa tay | Có (73 macro) |
| Nguồn LaTeX (`main.tex`, chương, hình) | Theo mẫu của trường | Chờ mẫu |

Bố cục nguồn LaTeX đặt khi có mẫu; không tự chọn mẫu.

## Luật số liệu

- Mọi số, bảng và hình về kết quả final test **chỉ lấy từ gói [`final-results-v1`](../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md)**. Không tính số mới ngoài gói.
- Số trong văn bản lấy qua macro của `generated/numbers.tex`, không gõ tay. Danh sách macro và trường JSON nguồn ở đề cương mục 5 (danh sách canonical); `check` báo số gõ tay trong `.tex`.
- Bảng và hình lấy từ file trong gói (danh mục ở đề cương, mục 4). Đổi định dạng (SVG sang PDF, Markdown sang LaTeX) không được đổi số.
- Câu chữ theo [findings](../processed/architecture/final-test-findings-v1.md): kết quả đăng ký, mô tả và khám phá viết tách nhau; phép kiểm không đạt viết "không đủ bằng chứng để kết luận khác biệt", không viết "tốt hơn", "ngang", "tương đương".
- Thư mục nằm dưới `docs/` nên được phép sửa sau freeze. File của gói kết quả thì không: muốn đổi phải ra `final-results-v2` kèm changelog.

## Trích dẫn

Sinh lại `references.bib` (cần mạng; mỗi truy vấn chỉ gửi DOI, mã arXiv hoặc tên bài):

```bash
cd docs/thesis/tools/references
python3 -I fetch_metadata.py fetched-metadata.json   # Crossref, DataCite, arXiv; truy vấn lỗi (ví dụ arXiv 429) giữ bản đã lấy lần trước, còn lỗi thì thoát 1
python3 -I search_titles.py                          # tìm DOI theo đúng tiêu đề cho bài chưa có DOI trong repo; ghi title-search-metadata.json
python3 -I generate_bib.py ../../references.bib      # thiếu metadata, metadata lỗi hoặc loại bản ghi lạ thì thoát 1, không ghi file
```

Thêm mục mới: thêm DOI hoặc mã arXiv vào `fetch_metadata.py` **và** thêm khóa vào `LKEY` của `generate_bib.py` (bài không có metadata chính thức thì thêm vào danh sách thủ công của `generate_bib.py`, kèm nguồn đã mở), rồi chạy lại. Phần không kiểm được ghi `note = {chưa kiểm …}` ở đầu note, không điền trường theo trí nhớ. Khóa của [literature-matrix-v1](../processed/plan/literature-matrix-v1.md) ghi ở dòng chú thích `% literature-matrix: …` trên mỗi mục.

## Số liệu

Mọi lệnh chạy được từ thư mục bất kỳ, chỉ cần Python 3.12 (thư viện chuẩn):

```bash
python3 -I docs/thesis/tools/thesis_sources.py build   # sinh generated/numbers.tex từ đề cương mục 5; có lỗi thì không ghi
python3 -I docs/thesis/tools/thesis_sources.py check   # thoát 1 khi có lệch, in file:dòng
```

Thêm số: thêm dòng vào bảng ở đề cương mục 5 (cú pháp ở đó), chạy `build`, commit cả đề cương và `numbers.tex`. Dùng trong LaTeX: `\input{generated/numbers.tex}` ở preamble, rồi viết `\ETwoSimpleTopOneHits/\ETwoFaultRuns`.

**Quy tắc định dạng số.** `build` gọi chính `report/ftreport/fmt.py` của gói, hàm sinh các bảng trong `report/out/tables/`, nên số trong văn bản in giống ô của các bảng đó. Bảng runtime (`runtime/summary/tables/`) dùng hàm riêng của `runtime/summarize.py` có tách nghìn bằng khoảng trắng ("3 074"); macro không tách nghìn, nên số runtime từ 1000 trở lên sẽ in khác bảng runtime. Quy tắc:
- dấu phẩy thập phân, số chữ số theo cột công thức; trong `numbers.tex` dấu phẩy viết `{,}` (0{,}0156) để math mode không chèn khoảng sau dấu phẩy;
- làm tròn bằng f-string Python: giá trị nằm đúng giữa làm tròn về số chẵn (0,0625 in 0,062);
- số âm dùng dấu trừ của `fmt.py` (U+2212), trong `numbers.tex` viết `\ensuremath{-}`; `có dấu` in cả `+` cho số dương (+0,442), số làm tròn về 0 không có dấu;
- `p` in 4 chữ số; dưới 0,0001 in `\ensuremath{<}0{,}0001`; làm tròn ra đúng 0,0500 mà p khác 0,05 thì in 6 chữ số;
- số nguyên in nguyên; giá trị không nguyên mà cột công thức không ghi số chữ số thì `build` báo lỗi.

Nhờ `{,}` và `\ensuremath{…}`, macro dùng được cả trong văn bản lẫn trong `$…$`, với mọi trình biên dịch (chưa biên dịch thử: máy chưa có TeX).

`numbers.tex` ghi tên manifest và sha256 của nó ở đầu file. **Gói đổi thì ra `final-results-v2`** (luật của gói), chạy `build` (đọc manifest có số phiên bản lớn nhất), xem diff của `numbers.tex`, rồi `check`.

## Kiểm

`check` chỉ đọc, không ghi file. Thoát 1 khi có một trong các lỗi sau:

1. **Macro khác gói:** sinh lại `numbers.tex` trong bộ nhớ và so từng dòng với file đã commit. Bắt được cả giá trị nguồn đổi lẫn macro sửa tay.
2. **Gói khác manifest:** chạy `freeze_results.py check --hashes-only` của gói.
3. **Số gõ tay** trong `docs/thesis/**/*.tex` (trừ đúng file `generated/numbers.tex`), và **định nghĩa lại macro sinh từ gói** (`\renewcommand`, `\DeclareRobustCommand`, `\RenewDocumentCommand`, `\def`, `\let`, … với tên trùng macro trong đề cương mục 5), mục dưới.
4. **BibTeX hỏng:** parser riêng bằng thư viện chuẩn đọc `references.bib` như BibTeX: mục `@type{key, field = value}` hoặc `@type(...)`; giá trị `{…}`, `"…"`, số hoặc tên `@string`, nối bằng `#`; `@comment`, `@preamble`, `@string`. Báo:
   - ngoặc không cân, mục không đóng;
   - khóa trùng (không phân biệt hoa thường), trường lặp trong một mục;
   - loại mục ngoài BibTeX chuẩn, thiếu trường bắt buộc theo loại mục (btxdoc: `@article` cần author, title, journal, year, …), mục nào cũng cần `title` (luật của đồ án);
   - `& % #` chưa escape, trừ trường `url`, `doi`, `eprint`, `file`.
5. **Độ phủ trích dẫn:** đủ khóa của literature-matrix; khóa BibTeX đề cương trích có trong `references.bib`.
6. **Danh mục bảng và hình** ở đề cương mục 4.1 có trong manifest của gói.

Chưa kiểm bằng công cụ LaTeX/BibTeX thật (máy chưa có TeX). Parser theo cú pháp của BibTeX nên một lỗi ngoặc trong mục có thể được báo ở mục kế tiếp, như BibTeX.

### Số gõ tay

Quét sau khi bỏ: môi trường `verbatim`, `lstlisting`, `minted`, `\verb`, URL trong `\url`, `\nolinkurl`, `\href` (bỏ trước comment, vì `%` trong đó không mở comment); comment; preamble (trước `\begin{document}`) **trừ thân của lệnh định nghĩa macro**; tên và đối số tùy chọn của `\newcommand`, `\renewcommand`, `\providecommand`, `\DeclareRobustCommand`, `\NewDocumentCommand` và họ xparse (cả đặc tả đối số), `\def` (thân vẫn quét, ở preamble lẫn trong chương; riêng thân của `\baselinestretch`, `\arraystretch` là hệ số dàn trang nên bỏ); đối số của lệnh không phải văn bản (`\label`, `\ref`, `\cite…`, `\includegraphics`, `\url`, `\vspace`, `\setstretch`, `\definecolor`, đặc tả màu của `\color`, `\textcolor`, đối số đầu của `\multicolumn`, `\multirow`, đối số đặc tả của `tabular`, `minipage`, …; danh sách ở `NON_PROSE`, `ENV_ARGS` trong script). Số còn lại là lỗi, trừ:
- **định danh:** chữ số dính sau chữ cái, chữ số hoặc `_`; sau `-`, `.` mà trước đó là chữ cái hoặc chữ số; sau `/` mà trước đó là chữ cái. Ví dụ `RQ1`, `C6`, `Top-1`, `e1/fused.json`, `v1.0`, mã run `test-c2-…-s3001-20261202t…`. Không tính khi chữ cái đứng trước là đuôi tên lệnh: `\ETwoFaultRuns/16`, `\EOneDelayCThreeMin-454,5` vẫn bị báo; `16/16` cũng bị báo cả hai số;
- **tham số macro** `#1` (`\#16` là chữ `#16`, vẫn bị báo);
- **độ dài TeX:** số dính đơn vị (`3cm`, `2pt`, `1.5em`) hoặc hệ số của độ dài (`0.8\textwidth`);
- **năm:** đúng 4 chữ số 1900–2099 đứng ngay sau chữ "năm" ("Năm 2026", "năm~2008"); năm ở chỗ khác đưa vào allowlist;
- **allowlist** `tools/tex-allowlist.json`: danh sách `{"text": "0,05", "context": "mức ý nghĩa 0,05", "reason": "α của bản đăng ký", "file": "docs/thesis/…"}`.
  - `text` là nguyên số như viết trong `.tex` (`0{,}05` thì ghi đúng như vậy); `context` là đoạn chữ quanh số, phải chứa `text` và có chữ cái (không được chỉ là số). Số chỉ được bỏ qua khi nằm đúng chỗ của `text` trong một lần xuất hiện của `context`, nên cùng số ở câu khác vẫn bị báo.
  - `reason` bắt buộc; `file` tùy chọn để giới hạn một file.
  - Mục không còn khớp chỗ nào thì `check` báo lỗi, để allowlist không giữ mục cũ.
  - Chỉ đưa hằng số thiết kế ngoài gói (α, số lần lặp, ngưỡng) vào đây; số kết quả luôn qua macro.

Quét là heuristic: số viết bằng chữ ("mười sáu"), số nằm trong đối số của lệnh bị bỏ, hay số dính đơn vị TeX (`16mm`, `3cm`) thì không bắt được. Review chương vẫn đối chiếu số với macro.

Lỗi cấu trúc (file thiếu, tiêu đề đề cương đổi, JSON hỏng, `.tex` không phải UTF-8) in thành dòng `LỖI: <bước>: …` và các bước kiểm khác vẫn chạy.

### Test

Từ gốc repo, bằng môi trường của `training/` (cần pytest, ruff; CI không chạy thư mục này vì `.github/` không sửa sau freeze):

```bash
uv run --frozen --project aiops-platform/training python -m pytest -p no:cacheprovider docs/thesis/tools/tests
uv run --frozen --project aiops-platform/training ruff check --config aiops-platform/training/pyproject.toml docs/thesis/tools/thesis_sources.py docs/thesis/tools/tests
uv run --frozen --project aiops-platform/training ruff format --check --config aiops-platform/training/pyproject.toml docs/thesis/tools/thesis_sources.py docs/thesis/tools/tests
```

Test sửa đổi chỉ làm trên bản chép tạm (`tmp_path`, `--root`) với `freeze_results.py` giả; một test chạy `check` thật trên repo (chỉ đọc). Cache Python bị bỏ qua bởi `.gitignore` của thư mục này.

## Biên dịch

Chưa quyết: chờ mẫu của trường (trình biên dịch, biblatex hay BibTeX, kiểu trích dẫn). Máy hiện chưa có TeX Live.
