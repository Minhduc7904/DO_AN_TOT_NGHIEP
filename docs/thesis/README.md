# Báo cáo đồ án (LaTeX)

Thư mục chứa nguồn LaTeX, BibTeX và công cụ của báo cáo đồ án. Đăng ký ở [naming-rules](../processed/rules/naming-rules.md) mục Tài liệu.

> **Trạng thái (08/12/2026):** chưa có nguồn LaTeX. Báo cáo viết từ đầu bằng LaTeX khi Bách đưa mẫu và yêu cầu của trường (quyết định 08/12/2026). Hiện có: BibTeX nháp và công cụ kiểm trích dẫn. Đề cương ở [`thesis-outline-v1`](../processed/plan/thesis-outline-v1.md).

## Cấu trúc

| Đường dẫn | Nội dung | Trạng thái |
| --- | --- | --- |
| `references.bib` | Danh mục trích dẫn; mỗi mục có `note` ghi nguồn đã kiểm hoặc `chưa kiểm` kèm lý do | Nháp (task-05 tuần 22) |
| `tools/references/` | Script lấy metadata từ Crossref, DataCite, arXiv và sinh `references.bib`; bản lưu metadata đã lấy | Có |
| `generated/numbers.tex` | Macro số liệu sinh từ gói `final-results-v1` | Chờ task-06 tuần 22 |
| Nguồn LaTeX (`main.tex`, chương, hình) | Theo mẫu của trường | Chờ mẫu |

Bố cục nguồn LaTeX đặt khi có mẫu; không tự chọn mẫu.

## Luật số liệu

- Mọi số, bảng và hình về kết quả final test **chỉ lấy từ gói [`final-results-v1`](../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md)**. Không tính số mới ngoài gói.
- Số trong văn bản lấy qua macro của `generated/numbers.tex` (task-06), không gõ tay. Macro sinh lại được từ gói và có lệnh kiểm.
- Bảng và hình lấy từ file trong gói (danh mục ở đề cương, mục 4). Đổi định dạng (SVG sang PDF, Markdown sang LaTeX) không được đổi số.
- Câu chữ theo [findings](../processed/architecture/final-test-findings-v1.md): kết quả đăng ký, mô tả và khám phá viết tách nhau; phép kiểm không đạt viết "không đủ bằng chứng để kết luận khác biệt", không viết "tốt hơn", "ngang", "tương đương".
- Thư mục nằm dưới `docs/` nên được phép sửa sau freeze. File của gói kết quả thì không: muốn đổi phải ra `final-results-v2` kèm changelog.

## Trích dẫn

Sinh lại `references.bib` (cần mạng; mỗi truy vấn chỉ gửi DOI, mã arXiv hoặc tên bài):

```bash
cd docs/thesis/tools/references
python3 -I fetch.py meta.json        # Crossref, DataCite, arXiv theo danh sách trong script; arXiv trả 429 thì chạy lại sau
python3 -I search.py                 # tìm DOI theo đúng tiêu đề cho bài chưa có DOI trong repo (ghi meta2.json)
python3 -I gen.py ../../references.bib
```

Thêm mục mới: thêm DOI hoặc mã arXiv vào `fetch.py` (hoặc mục thủ công trong `gen.py`, kèm nguồn đã mở), rồi chạy lại. Mục không kiểm được ghi `note = {chưa kiểm: …}`, không điền trường theo trí nhớ. Khóa trong repo (`L1`–`L12`, `L-…`) ghi ở dòng chú thích trên mỗi mục, đối chiếu với [literature-matrix-v1](../processed/plan/literature-matrix-v1.md).

## Biên dịch

Chưa quyết: chờ mẫu của trường (trình biên dịch, biblatex hay BibTeX, kiểu trích dẫn). Máy hiện chưa có TeX Live.
