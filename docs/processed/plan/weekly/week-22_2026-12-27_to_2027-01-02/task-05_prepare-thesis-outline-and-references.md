# Task tuần: Đề cương báo cáo, danh mục bảng, hình và trích dẫn

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-05_prepare-thesis-outline-and-references` |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Trạng thái | Đang thực hiện |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 01/01/2027 |
| Nhánh thực hiện | `docs/week-22/task-05-prepare-thesis-outline-and-references` |

## Yêu cầu và phạm vi

### Cần thực hiện

Báo cáo đồ án viết bằng LaTeX, viết từ đầu toàn bộ. Bách đưa mẫu của trường và yêu cầu khi tới tuần viết (quyết định 08/12/2026). Plan v0.4 tuần 22 (B) có "kiểm tra citation". Task này chuẩn bị phần nội dung không phụ thuộc mẫu, để khi viết thì mỗi mục đã biết lấy nội dung từ đâu. Công cụ số liệu là task-06.

- **Đăng ký thư mục `docs/thesis/`:**
  - thêm vào `docs/processed/rules/naming-rules.md` một dòng: `docs/thesis/` chứa nguồn LaTeX, BibTeX và công cụ của báo cáo đồ án, kèm lý do (không phải tài liệu Markdown xử lý từ nguồn; nằm dưới `docs/` nên `freeze.mjs check` pha B cho phép);
  - tạo `docs/thesis/README.md`: cấu trúc thư mục dự kiến (nguồn LaTeX đặt sau khi có mẫu), luật số liệu (chỉ lấy từ gói `final-results-v1`, qua macro của task-06), cách biên dịch để trống chờ Bách quyết.
- **Đề cương toàn bộ báo cáo** (bản nháp, chỉnh theo mẫu khi có):
  - các phần: mở đầu, cơ sở lý thuyết và nghiên cứu liên quan, phân tích và thiết kế hệ thống, phương pháp phát hiện và RCA, thực nghiệm, kết quả và thảo luận, kết luận và hướng phát triển, phụ lục;
  - mỗi mục ghi nội dung chính, tài liệu nguồn trong repo (ADR, direction, tài liệu hệ thống của task-04, báo cáo final test, findings, explanations-v2), bảng và hình dùng, giới hạn và sai lệch phải nêu (findings mục 6, 7);
  - chương kết quả theo ba tầng cho mỗi RQ (đăng ký, mô tả, cơ chế), giữ tách kết quả đăng ký, mô tả và khám phá như findings mục 2, 4, 5;
  - mục "độ nhạy của thiết kế" và "hướng phát triển" (quyết định ở overview);
  - quy tắc từ ngữ: không viết "tốt hơn", "ngang", "tương đương" ở phép kiểm không đạt;
  - danh sách số liệu chương kết quả chắc chắn dùng (đầu vào cho macro của task-06), dạng bảng cột: tên macro | file trong gói | trường hoặc đường dẫn JSON | công thức nếu là số suy ra.
- **Danh mục bảng và hình:**
  - mỗi bảng hoặc hình dự kiến dùng trỏ tới file trong gói `final-results-v1` (`report/out/tables/*.md`, `report/out/figures/*.svg`, bảng của runtime, case study, error analysis) và mục của báo cáo nguồn;
  - ghi cách đưa vào LaTeX: SVG cần đổi sang PDF (công cụ chưa có trên máy, overview mục rủi ro), bảng Markdown cần chuyển sang LaTeX;
  - bảng hoặc hình báo cáo cần mà gói chưa có thì ghi là thiếu, kèm cách có (vẽ từ số trong gói, không tính số mới).
- **Danh mục trích dẫn:** gom tài liệu được trích trong repo (SimpleRCA, BARO, RCAEval, bộ log Moodle Unistudium 2022 kèm giấy phép, OpenTelemetry, Prometheus, Tempo, Loki, k6, Isolation Forest, McNemar, Holm, bootstrap, …) thành `docs/thesis/references.bib`.
  - Mỗi mục có nguồn đã kiểm: DOI, URL chính thức, phiên bản phần mềm.
  - Mục chưa kiểm được thì đánh dấu `note = {chưa kiểm}`.
  - Không bịa trường thiếu.
  - Kiểm cú pháp bằng công cụ của task-06. Nếu task-06 chưa xong thì ghi trong PR và kiểm lại ở task-06.

### Không thực hiện

- Không viết nội dung các chương, không chọn mẫu LaTeX, không tạo khung LaTeX của trường.
- Không tính số mới ngoài gói.
- Không viết công cụ số liệu (task-06).
- Không sửa file trong gói kết quả.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước:
  - gói `final-results-v1` và [findings](../../../architecture/final-test-findings-v1.md);
  - task-04 là phụ thuộc mềm: đề cương chương thiết kế trỏ tới tài liệu hệ thống. Nếu task-04 chưa merge thì trỏ tới đường dẫn dự kiến và cập nhật sau.
- Người hoặc phần việc cần phối hợp: Bách đưa mẫu LaTeX ở tuần viết báo cáo (không chặn task này).
- Rủi ro/giả định:
  - Nguồn của trích dẫn phải kiểm trên trang chính thức (DOI, trang dự án). Không ghi chi tiết theo trí nhớ.
  - Gửi truy vấn ra ngoài chỉ chứa tên tài liệu, không chứa thông tin của Bách hay đồ án.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Đề cương báo cáo, danh mục bảng và hình, danh sách số liệu | Docs | `docs/processed/plan/thesis-outline-v1.md` |
| BibTeX nháp | Docs | `docs/thesis/references.bib` |
| README thư mục báo cáo, dòng `naming-rules` | Docs | `docs/thesis/README.md`, `docs/processed/rules/naming-rules.md` |

## Definition of Done

- [x] `naming-rules` có dòng cho `docs/thesis/` kèm lý do; `docs/thesis/README.md` có cấu trúc và luật số liệu.
- [x] Đề cương phủ mọi chương; mỗi mục có nguồn trong repo; mỗi RQ ở chương kết quả có đủ ba tầng và giới hạn liên quan.
- [x] Danh mục bảng và hình: mỗi mục trỏ tới file có thật trong gói, kiểm bằng một lệnh ghi trong PR; mục thiếu được ghi.
- [x] Mỗi mục BibTeX có nguồn đã kiểm hoặc nhãn `chưa kiểm`; cú pháp đã kiểm (task-06) hoặc ghi rõ chờ task-06.
- [x] `freeze_results.py check --hashes-only` không lỗi; `freeze.mjs check --allow-test-runs` không lỗi (hoặc cách kiểm thay thế ở overview tuần 22, mục rủi ro, nếu Bách đã duyệt sửa code).

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 08/12/2026:
  - `naming-rules` thêm dòng `docs/thesis/` kèm lý do; [`docs/thesis/README.md`](../../../../thesis/README.md): cấu trúc, luật số liệu, cách sinh lại trích dẫn, biên dịch chờ mẫu;
  - [`thesis-outline-v1.md`](../../thesis-outline-v1.md): đề cương mở đầu, 6 chương, phụ lục (mỗi mục có nguồn, bảng và hình, giới hạn); chương kết quả theo RQ1–RQ6 và E8, mỗi RQ ba tầng; mục độ nhạy của thiết kế và hướng phát triển;
  - danh mục bảng và hình: 50 file trong gói (41 bảng, 9 hình), 7 mục thiếu kèm cách có; cách đưa vào LaTeX;
  - 37 macro số liệu, mỗi macro có file, trường JSON và công thức;
  - [`references.bib`](../../../../thesis/references.bib): 58 mục sinh từ metadata chính thức (Crossref, DataCite, arXiv, trang dự án); 4 mục ghi `chưa kiểm` kèm lý do; script và metadata đã lấy ở `docs/thesis/tools/references/`.
- Kiểm (chạy trên nhánh):
  - danh mục bảng và hình: script đọc `final-results-v1.json` và kiểm 50 đường dẫn ở mục 4.1 của đề cương: 0 đường dẫn thiếu trong manifest;
  - macro: script đi theo trường JSON của 37 dòng mục 5: cả 37 ra giá trị, khớp số ở findings (ví dụ `\ETwoSimplePHolm` 0,015625, `\EOneDelayCSixMin` 62,412);
  - BibTeX: script Python kiểm 58 khóa không trùng, ngoặc cân, đủ `title`, không có `&`, `%`, `#` chưa escape; phủ đủ 44 khóa của literature-matrix-v1; sinh lại từ metadata đã lưu cho ra file giống hệt. Kiểm bằng công cụ LaTeX/BibTeX chờ task-06 (máy chưa có TeX);
  - `freeze_results.py check --hashes-only` 1.321 file, `errors: []`; `freeze.mjs check --allow-test-runs` `errors: []`, `test_runs: 23`.
- Khác card:
  - số trong mục 5 chưa có macro runtime (RQ5): báo cáo runtime đo theo nhiều ranh giới, chọn khi viết;
  - thêm thư mục `docs/thesis/tools/references/` (script và metadata) để việc kiểm trích dẫn tái lập được; card chỉ đòi `references.bib`.
- Ghi chú/tồn đọng: kiểm cú pháp BibTeX bằng công cụ ở task-06.
