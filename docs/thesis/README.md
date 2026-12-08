# Báo cáo đồ án (LaTeX)

Thư mục chứa nguồn LaTeX, BibTeX và công cụ của báo cáo đồ án. Đăng ký ở [naming-rules](../processed/rules/naming-rules.md) mục Tài liệu.

> **Trạng thái (08/12/2026):** chưa có nguồn LaTeX. Báo cáo viết từ đầu bằng LaTeX khi Bách đưa mẫu và yêu cầu của trường (quyết định 08/12/2026). Hiện có: BibTeX nháp và công cụ kiểm trích dẫn. Đề cương ở [`thesis-outline-v1`](../processed/plan/thesis-outline-v1.md).

## Cấu trúc

| Đường dẫn | Nội dung | Trạng thái |
| --- | --- | --- |
| `references.bib` | Danh mục trích dẫn; mỗi mục có `note` ghi nguồn đã kiểm hoặc `chưa kiểm` kèm lý do | Nháp (task-05 tuần 22) |
| `tools/references/` | Script lấy metadata từ Crossref, DataCite, arXiv và sinh `references.bib`; bản lưu metadata đã lấy | Có |
| `tools/check_thesis_sources.py` | Kiểm danh mục bảng, hình, macro và BibTeX (mục Kiểm) | Có |
| `generated/numbers.tex` | Macro số liệu sinh từ gói `final-results-v1` | Chờ task-06 tuần 22 |
| Nguồn LaTeX (`main.tex`, chương, hình) | Theo mẫu của trường | Chờ mẫu |

Bố cục nguồn LaTeX đặt khi có mẫu; không tự chọn mẫu.

## Luật số liệu

- Mọi số, bảng và hình về kết quả final test **chỉ lấy từ gói [`final-results-v1`](../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md)**. Không tính số mới ngoài gói.
- Số trong văn bản lấy qua macro của `generated/numbers.tex` (task-06), không gõ tay. Danh sách macro và trường JSON nguồn ở đề cương mục 5.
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

## Kiểm

```bash
python3 -I docs/thesis/tools/check_thesis_sources.py   # chạy từ gốc repo
```

Kiểm danh mục bảng và hình của đề cương với manifest gói, đi theo trường JSON của mọi macro, kiểm cú pháp cơ bản của `references.bib` và độ phủ khóa. Kiểm bằng công cụ LaTeX/BibTeX thật chờ task-06 (máy chưa có TeX).

## Biên dịch

Chưa quyết: chờ mẫu của trường (trình biên dịch, biblatex hay BibTeX, kiểu trích dẫn). Máy hiện chưa có TeX Live.
