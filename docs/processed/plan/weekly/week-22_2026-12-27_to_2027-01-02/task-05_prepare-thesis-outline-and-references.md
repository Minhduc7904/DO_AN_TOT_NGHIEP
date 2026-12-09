# Task tuần: Đề cương báo cáo, danh mục bảng, hình và trích dẫn

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-05_prepare-thesis-outline-and-references` |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Trạng thái | Hoàn thành |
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
- Pull request: [#164](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/164).
- Kết quả review: review độc lập bằng agent (opus, high), 2 vòng. Vòng 1: 2 must-fix, 8 should-fix, 9 nit. Vòng 2: 0 must-fix, 2 should-fix, 4 nit. Đã sửa hết, trừ phần ghi tồn đọng; chi tiết ở phần tiến độ. GitGuardian báo nhầm một tuple tên tác giả trong script sinh BibTeX (commit `8468229`) là secret: code đổi sang chuỗi ở `dc1a058` (BibTeX sinh ra không đổi), Bách đánh dấu báo nhầm trên GitGuardian. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #164 được merge ngày 09/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #164") bằng merge commit `dd388e8`; card chuyển `Hoàn thành` ở nhánh task-06 (ghi nhận hậu kiểm).

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 09/12/2026 — đã merge PR #164 (merge commit `dd388e896703a7a2cb99185e415f17632e547da5`). Trước đó, 08/12/2026:
  - `naming-rules` thêm dòng `docs/thesis/` kèm lý do; [`docs/thesis/README.md`](../../../../thesis/README.md): cấu trúc, luật số liệu, cách sinh lại trích dẫn, lệnh kiểm, biên dịch chờ mẫu;
  - [`thesis-outline-v1.md`](../../thesis-outline-v1.md): đề cương mở đầu, 6 chương, phụ lục (mỗi mục có nguồn, bảng và hình, giới hạn); chương kết quả theo RQ1–RQ6 và E8, mỗi RQ ba tầng kèm mã giới hạn, sai lệch của findings; mục độ nhạy của thiết kế và hướng phát triển;
  - danh mục bảng và hình: 50 file trong gói (41 bảng, 9 hình), 7 mục thiếu kèm cách có; cách đưa vào LaTeX;
  - 56 macro số liệu (danh sách tối thiểu), mỗi macro có file, trường JSON và công thức; các số chưa có macro ghi rõ;
  - [`references.bib`](../../../../thesis/references.bib): 58 mục sinh từ metadata chính thức (Crossref, DataCite, arXiv, trang dự án); 6 mục còn phần `chưa kiểm` kèm lý do; script ở `docs/thesis/tools/references/`.
- Kiểm: `python3 -I docs/thesis/tools/check_thesis_sources.py` (từ gốc repo) cho "đạt":
  - 50 đường dẫn của danh mục đều có trong manifest `final-results-v1.json`;
  - 56 macro đều đi được tới giá trị, khớp số ở findings (ví dụ `\ETwoSimplePHolm` 0,015625, `\EOneDelayCSixMin` 62,412, `\EThreeKeepTenMrrDiff` 0,094);
  - BibTeX: 58 khóa không trùng, ngoặc cân, đủ `title`, không có `&`, `%`, `#` chưa escape; phủ 44/44 khóa literature-matrix-v1; mọi khóa đề cương trích có trong `.bib`; dòng bảng sai khuôn và tên macro có ký tự ngoài chữ cái bị báo lỗi (đã thử các trường hợp âm: khóa trích sai, tên macro có chữ số, dòng danh mục mất backtick);
  - sinh lại `.bib` từ metadata đã lưu cho ra file giống hệt;
  - `freeze_results.py check --hashes-only` 1.321 file, `errors: []`; `freeze.mjs check --allow-test-runs` `errors: []`, `test_runs: 23`.
  
  Kiểm bằng công cụ LaTeX/BibTeX thật chờ task-06 (máy chưa có TeX).
- Review độc lập (agent opus, high), vòng 1: 2 must-fix (note của NASA-TLX, SUS ghi sai nguồn tác giả; giới hạn của RQ5, RQ6 thiếu), 8 should-fix (mã F, L, D của RQ1–RQ4; giới hạn chưa phủ L35, L36 và chương 2.4; `generate_bib.py` bỏ mục mà không báo; luật năm WESSBAS; macro thiếu; `note` sẽ in ra danh mục; lệnh kiểm chưa commit), 9 nit. Vòng 2 (đã thử nhánh lỗi của `generate_bib.py`, `fetch_metadata.py` offline và các trường hợp âm của script kiểm): 0 must-fix, 2 should-fix (script kiểm bỏ qua dòng sai khuôn; chưa ghi cách làm tròn), 4 nit. Đã sửa hết, trừ phần ghi tồn đọng.
- Khác card:
  - thêm `docs/thesis/tools/` (script sinh, kiểm, metadata đã lấy) để việc kiểm tái lập được; card chỉ đòi `references.bib`;
  - card bắt ghi `note = {chưa kiểm}`; các style BibTeX in trường `note`, nên trước khi biên dịch cần đổi trường hoặc lọc (đề cương mục 6, tồn đọng).
- Ghi chú/tồn đọng: kiểm `.bib` bằng công cụ LaTeX ở task-06; xử lý `note`, viết hoa trong tiêu đề, ký tự `ı` khi có mẫu.
