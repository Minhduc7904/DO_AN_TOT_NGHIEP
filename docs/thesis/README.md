# Báo cáo đồ án (LaTeX)

Thư mục chứa nguồn LaTeX, BibTeX và công cụ của báo cáo đồ án. Đăng ký ở [naming-rules](../processed/rules/naming-rules.md) mục Tài liệu.

> **Trạng thái (09/12/2026):** có khung LaTeX trung tính, bảng và hình sinh từ gói (task-01 tuần 23); các chương chưa viết. Theo quyết định của Bách ngày 09/12/2026 (thay quyết định 08/12/2026 "chương viết khi có mẫu"): **viết thân chương trước bằng LaTeX trung tính, ghép mẫu của trường sau**. Mọi phần phụ thuộc mẫu nằm trong `template.tex` (mục Thay mẫu). Đề cương ở [`thesis-outline-v1`](../processed/plan/thesis-outline-v1.md).

## Cấu trúc

| Đường dẫn | Nội dung | Trạng thái |
| --- | --- | --- |
| `references.bib` | Danh mục trích dẫn; mỗi mục có `note` ghi nguồn đã kiểm hoặc `chưa kiểm` kèm lý do | Nháp (task-05 tuần 22) |
| `tools/references/` | Script lấy metadata từ Crossref, DataCite, arXiv và sinh `references.bib`; bản lưu metadata đã lấy | Có |
| `main.tex` | File gốc của báo cáo: gọi `template.tex`, `common.tex`, rồi các chương, danh mục tham khảo, phụ lục | Có |
| `template.tex` | **Phần phụ thuộc mẫu của trường**: lớp tài liệu, cỡ chữ, lề, phông, ngôn ngữ, cấu hình trích dẫn, bìa, mục lục; bản hiện tại là mẫu trung tính | Trung tính, chờ mẫu |
| `common.tex` | Gói và lệnh không phụ thuộc mẫu: hình, bảng sinh từ gói, `numbers.tex`, hyperref | Có |
| `chapters/`, `appendices/`, `frontmatter/` | Mở đầu (`00-introduction.tex`), chương 1–6, phụ lục A–F, tóm tắt; mỗi file ghi task viết nó | Khung (task-02 đến task-05, task-10) |
| `figures/` | Hình vẽ tay bằng TikZ (đề cương mục 4.3); luật ở `figures/README.md` | Rỗng |
| `catalog.tex` | Tài liệu xem trước mọi bảng, hình sinh từ gói và toàn bộ `references.bib`; không thuộc báo cáo | Có |
| `latexmkrc` | Cấu hình `latexmk`: XeLaTeX, biber, file ra ở `build/` (không commit) | Có |
| `tools/thesis_sources.py` | Sinh macro số liệu và bảng (`build`), đổi hình (`figures`), kiểm nguồn của báo cáo (`check`); task-06 tuần 22, mở rộng ở task-01 tuần 23 | Có |
| `tools/pack_assets.py` | Phần bảng và hình của `thesis_sources.py` (Markdown sang LaTeX, SVG sang PDF, PNG) | Có |
| `tools/tests/` | Test của `thesis_sources.py`, `pack_assets.py` | Có |
| `tools/tex-allowlist.json` | Số được gõ tay trong `.tex`, mỗi mục kèm lý do (mục Số gõ tay) | Rỗng |
| `generated/numbers.tex` | Macro số liệu sinh từ gói `final-results-v1`; không sửa tay | Có (73 macro) |
| `generated/tables/` | 61 bảng LaTeX sinh từ 41 file Markdown của danh mục (đề cương mục 4.1), nhãn `tab:<tên file>`; không sửa tay | Có |
| `generated/pack-catalog.tex` | Danh sách bảng, hình cho `catalog.tex`; sinh cùng bảng | Có |
| `generated/figures/` | 9 hình của danh mục: `<tên>.pdf` (báo cáo), `<tên>.png` (slide), `figures.json` (sha256 nguồn và file ra); không sửa tay | Có |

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

`generate_bib.py` bọc `{}` quanh từ viết tắt, từ có chữ hoa giữa từ (`{BARO}`, `{MicroRCA}`, `{A/B}`) và tên riêng trong danh sách `PROPER` của tiêu đề, để style BibTeX hạ chữ thường không làm hỏng chúng. Không sửa tay `references.bib`: sửa script rồi sinh lại (test kiểm sinh lại ra đúng file đã commit).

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

Nhờ `{,}` và `\ensuremath{…}`, macro dùng được cả trong văn bản lẫn trong `$…$`, với mọi trình biên dịch (đã biên dịch thử bằng XeLaTeX trong `catalog.tex`).

`numbers.tex` ghi tên manifest và sha256 của nó ở đầu file. **Gói đổi thì ra `final-results-v2`** (luật của gói), chạy `build` (đọc manifest có số phiên bản lớn nhất), xem diff của `numbers.tex`, rồi `check`.

## Kiểm

`check` chỉ đọc, không ghi file. Thoát 1 khi có một trong các lỗi sau:

1. **Macro khác gói:** sinh lại `numbers.tex` trong bộ nhớ và so từng dòng với file đã commit. Bắt được cả giá trị nguồn đổi lẫn macro sửa tay.
2. **Gói khác manifest:** chạy `freeze_results.py check --hashes-only` của gói.
3. **Số gõ tay** trong `docs/thesis/**/*.tex` (trừ file do `build` sinh: `generated/numbers.tex`, `generated/pack-catalog.tex`, `generated/tables/*.tex`; các file này đã kiểm bằng sinh lại ở bước 1 và 7), và **định nghĩa lại macro sinh từ gói** (`\renewcommand`, `\DeclareRobustCommand`, `\RenewDocumentCommand`, `\def`, `\let`, … với tên trùng macro trong đề cương mục 5), mục dưới.
4. **BibTeX hỏng:** parser riêng bằng thư viện chuẩn đọc `references.bib` như BibTeX: mục `@type{key, field = value}` hoặc `@type(...)`; giá trị `{…}`, `"…"`, số hoặc tên `@string`, nối bằng `#`; `@comment`, `@preamble`, `@string`. Báo:
   - ngoặc không cân, mục không đóng;
   - khóa trùng (không phân biệt hoa thường), trường lặp trong một mục;
   - loại mục ngoài BibTeX chuẩn, thiếu trường bắt buộc theo loại mục (btxdoc: `@article` cần author, title, journal, year, …), mục nào cũng cần `title` (luật của đồ án);
   - `& % #` chưa escape, trừ trường `url`, `doi`, `eprint`, `file`.
5. **Độ phủ trích dẫn:** đủ khóa của literature-matrix; khóa BibTeX đề cương trích có trong `references.bib`.
6. **Danh mục bảng và hình** ở đề cương mục 4.1 có trong manifest của gói.
7. **Bảng sinh khác gói:** sinh lại mọi bảng trong bộ nhớ và so từng dòng với `generated/tables/` và `generated/pack-catalog.tex`; báo cả file thiếu và file lạ trong `generated/tables/`.
8. **Hình khác bản ghi:** sha256 của SVG trong gói, của PDF và PNG đã commit phải trùng `generated/figures/figures.json`; báo hình thiếu và file lạ trong thư mục. `check` không cần `rsvg-convert`.

Parser theo cú pháp của BibTeX nên một lỗi ngoặc trong mục có thể được báo ở mục kế tiếp, như BibTeX. Kiểm bằng biber thật: biên dịch `catalog.tex` (`\nocite{*}` đưa mọi mục qua biber), mục Biên dịch.

### Số gõ tay

Quét sau khi bỏ: môi trường `verbatim`, `lstlisting`, `minted`, `tikzpicture` **chỉ trong `figures/`** (hình vẽ tay, luật ở `figures/README.md`; bỏ sau comment, nên `\begin{tikzpicture}` trong comment không làm mất đoạn văn), `\verb`, URL trong `\url`, `\nolinkurl`, `\href` (bỏ trước comment, vì `%` trong đó không mở comment); comment; preamble (trước `\begin{document}`) **trừ thân của lệnh định nghĩa macro**; tên và đối số tùy chọn của `\newcommand`, `\renewcommand`, `\providecommand`, `\DeclareRobustCommand`, `\NewDocumentCommand` và họ xparse (cả đặc tả đối số), `\def` (thân vẫn quét, ở preamble lẫn trong chương; riêng thân của `\baselinestretch`, `\arraystretch` là hệ số dàn trang nên bỏ); đối số của lệnh không phải văn bản (`\label`, `\ref`, `\cite…`, `\includegraphics`, `\url`, `\vspace`, `\setstretch`, `\definecolor`, `\ding`, tên và số đối số của `\newenvironment`, đặc tả màu của `\color`, `\textcolor`, đối số đầu của `\multicolumn`, `\multirow`, đối số đặc tả của `tabular`, `minipage`, …; danh sách ở `NON_PROSE`, `ENV_ARGS` trong script). Số còn lại là lỗi, trừ:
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
uv run --frozen --project aiops-platform/training ruff check --config aiops-platform/training/pyproject.toml docs/thesis/tools/thesis_sources.py docs/thesis/tools/pack_assets.py docs/thesis/tools/tests
uv run --frozen --project aiops-platform/training ruff format --check --config aiops-platform/training/pyproject.toml docs/thesis/tools/thesis_sources.py docs/thesis/tools/pack_assets.py docs/thesis/tools/tests
```

Test sửa đổi chỉ làm trên bản chép tạm (`tmp_path`, `--root`, fixture `root` ở `tests/conftest.py`) với `freeze_results.py` giả; một test chạy `check` thật trên repo (chỉ đọc). Test đổi lại hình chỉ chạy khi máy có `rsvg-convert` cùng phiên bản và cùng phông với `figures.json`. Cache Python bị bỏ qua bởi `.gitignore` của thư mục này.

## Bảng và hình sinh từ gói

```bash
python3 -I docs/thesis/tools/thesis_sources.py build     # numbers.tex và generated/tables/ (thư viện chuẩn)
python3 -I docs/thesis/tools/thesis_sources.py figures   # generated/figures/ (cần rsvg-convert, gói librsvg2-bin)
```

- **Bảng:** mỗi file Markdown trong đề cương mục 4.1 gồm một hay nhiều khối (marker `<!-- loại:tên -->`), mỗi khối có đúng một dòng tiêu đề `**…**`, một bảng và các dòng ghi chú `- …`. Dòng khác thì `build` dừng, không đoán. Mỗi khối thành `generated/tables/<tên>.tex`: tên là mã danh mục bỏ `T-` (`e2-main`); file nhiều khối thêm tên trong marker (`c3-engine-full`, `c246-c4r2-incidents`). Tiêu đề thành caption, nhãn `tab:<tên>`; ghi chú thành danh sách dưới bảng. Chữ và số trong ô giữ nguyên; chỉ đổi cú pháp (`code` thành `\texttt` có chỗ ngắt dòng, ký tự đặc biệt của LaTeX được escape, ký hiệu như `→`, `Δ`, `✓` in bằng math hoặc pifont để không phụ thuộc phông). Ký tự lạ chưa có cách in thì `build` dừng.
- **Dàn bảng** (môi trường `longtblr` của `tabularray`, ngắt trang được, dòng đầu lặp lại): cột số và cột chữ ngắn rộng theo nội dung, tiêu đề cột tự xuống dòng; cột chữ dài xuống dòng và chia phần bề rộng còn lại. Ô `giá trị [khoảng tin cậy]` in trên hai dòng. Bộ sinh ước tính bề rộng để chọn cỡ chữ (`\small`, `\footnotesize`, `\scriptsize`) và in ngang trang khi không vừa (16/61 bảng). Kiểu trình bày chung (môi trường `PackTable`, `PackTableNotes`) ở `common.tex`; đổi kiểu thì sửa ở đó, không sửa file sinh.
- **Hình:** `rsvg-convert` với `SOURCE_DATE_EPOCH=0`, PNG 192 dpi. Cùng phiên bản công cụ và cùng phông `sans-serif` (ghi trong `figures.json`) thì ra cùng byte; máy khác có thể khác byte, nên `check` chỉ so sha256 với bản ghi, không đổi lại. Chương tự đặt `figure`, `caption`, `label` (`\includegraphics[width=\linewidth]{e2-top1.pdf}`).
- **Gói đổi** (ra `final-results-v2`): chạy `build` và `figures`, xem diff của `generated/`, rồi `check`.

## Biên dịch

Cần TeX Live có XeLaTeX, `latexmk`, biber, gói tiếng Việt của babel và phông TeX Gyre (Ubuntu: `texlive-xetex texlive-lang-other texlive-latex-extra latexmk biber`). Từ `docs/thesis/`:

```bash
latexmk main.tex      # báo cáo: build/main.pdf
latexmk catalog.tex   # xem trước mọi bảng, hình và toàn bộ references.bib: build/catalog.pdf (khoảng 4 phút)
latexmk -c            # dọn file trung gian
```

- **XeLaTeX + biber** (chọn ở `template.tex`, kèm lý do): XeLaTeX đọc thẳng UTF-8 và phông OpenType nên tiếng Việt và ký tự như "ı" trong `references.bib` in đúng; biblatex + biber hiểu `url`, `doi`, `eprint`, `version`, `eid` mà BibTeX cổ điển bỏ qua và không đổi chữ hoa trong tiêu đề.
- **Trường `note`** của `references.bib` (nguồn đã kiểm, dành cho nhóm) bị bỏ khi in (`\DeclareSourcemap` ở `template.tex`). Mẫu của trường dùng style khác thì xử lý lại ở task-06.
- **Overleaf hoặc máy khác:** tải lên cả thư mục `docs/thesis/` (kể cả `generated/`), chọn Compiler: XeLaTeX. Phông TeX Gyre có trong TeX Live nên chữ giống nhau. Không cần `rsvg-convert` vì hình PDF đã commit. **Chưa thử trên Overleaf**; `latexmkrc` đặt thư mục ra `build/` có thể đụng cấu hình của Overleaf, nên bỏ file này khi tải lên.
- Lần biên dịch đầu (09/12/2026, TeX Live 2023, biên dịch sạch từ `build/` rỗng):
  - `main.tex`: 18 trang, không lỗi, không tràn lề; cảnh báo duy nhất là danh mục tham khảo rỗng (chương chưa trích dẫn).
  - `catalog.tex`: 95 trang, không lỗi, 0 ký tự thiếu phông, cả 58 mục `references.bib` qua biber, không cảnh báo của biblatex. Còn 32 chỗ tràn lề nhỏ trong ô bảng (lớn nhất khoảng 25pt, 11 chỗ trên 10pt), do từ dài không ngắt được trong cột hẹp; xử lý khi chương dùng bảng đó nếu thấy xấu.

## Quy ước

- **Nhãn:** `chap:` (chương), `sec:` (mục), `tab:` (bảng), `fig:` (hình), `eq:` (công thức), `app:` (phụ lục); phần sau là `kebab-case`. Bảng sinh từ gói có sẵn nhãn `tab:<tên file>` (ví dụ `tab:e2-main`), không đặt lại. Hình sinh từ gói không có nhãn: chương đặt `figure`, `caption`, `label{fig:<tên>}`.
- **File:** mỗi chương một file trong `chapters/` (`00-introduction.tex` … `06-conclusion.tex`), mỗi phụ lục một file trong `appendices/`, tóm tắt ở `frontmatter/abstract.tex`. `main.tex` gọi chúng bằng `\include`.
- **Số:** chỉ qua macro (mục Luật số liệu); mỗi lần sửa `.tex` chạy `check` và biên dịch `main.tex`.

## Thay mẫu

Khi có mẫu của trường, phần thay chính là `template.tex`; chương, phụ lục, `common.tex`, `main.tex` giữ nguyên. Mẫu mới phải định nghĩa các lệnh mà `main.tex`, `catalog.tex`, `common.tex` gọi (mục "Giao diện" cuối `template.tex`): `\ThesisFrontMatter` (bìa, cam đoan, tóm tắt, mục lục, danh mục), `\ThesisUnnumberedChapter{…}` (Mở đầu), `\ThesisBibliography`, `\ThesisAppendices`, `\ThesisLatePackages` (gói nạp sau cùng; hiện là `hyperref`, mẫu tự nạp thì để rỗng). Ngoài `template.tex`, ba chỗ còn phụ thuộc mẫu:
- **`latexmkrc`:** XeLaTeX (`$pdf_mode = 5`); mẫu dùng pdfLaTeX thì đổi sang `$pdf_mode = 1`.
- **Hằng số dàn bảng của `pack_assets.py`:** `PORTRAIT_PT`, `LANDSCAPE_PT` (bề rộng vùng chữ dọc, ngang theo lề và khổ giấy) và `SIZES` (cỡ chữ của `\small`, `\footnotesize`, `\scriptsize` theo cỡ chữ thân 13pt). Đổi thì chạy `build` rồi biên dịch `catalog.tex` xem lại bảng.
- **Gói tiếng Việt và ký hiệu:** mẫu dùng pdfLaTeX thì thêm gói tiếng Việt của mẫu (ví dụ `vietnam`) và `amssymb` (cho `\checkmark`; không có thì `common.tex` dùng dấu của pifont); `\addbibresource` và `\printbibliography` (trong `\ThesisBibliography`) đổi thành `\bibliographystyle`, `\bibliography`; tiêu đề trong `references.bib` đã bọc `{}` cho từ viết tắt.
