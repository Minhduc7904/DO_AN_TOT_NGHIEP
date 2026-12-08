# Task tuần: Đề cương báo cáo và nguồn số liệu

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-05_prepare-thesis-outline-and-number-sources` |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 02/01/2027 |
| Nhánh thực hiện | `feat/week-22/task-05-prepare-thesis-outline-and-number-sources` |

## Yêu cầu và phạm vi

### Cần thực hiện

Báo cáo đồ án viết bằng LaTeX, viết từ đầu toàn bộ. Bách đưa mẫu của trường và yêu cầu khi tới tuần viết (quyết định 08/12/2026). Plan v0.4 tuần 22 (B) có "kiểm tra citation và tính nhất quán số liệu". Task này chuẩn bị mọi phần không phụ thuộc mẫu, để khi viết thì mỗi mục đã biết lấy nội dung từ đâu và mỗi con số đã có nguồn kiểm được.

- **Đề cương toàn bộ báo cáo** (bản nháp, chỉnh theo mẫu khi có):
  - các phần: mở đầu, cơ sở lý thuyết và nghiên cứu liên quan, phân tích và thiết kế hệ thống, phương pháp phát hiện và RCA, thực nghiệm, kết quả và thảo luận, kết luận và hướng phát triển, phụ lục;
  - mỗi mục ghi nội dung chính, tài liệu nguồn trong repo (ADR, direction, tài liệu hệ thống của task-04, báo cáo final test, findings), bảng và hình dùng, giới hạn và sai lệch phải nêu (findings mục 6, 7);
  - chương kết quả theo ba tầng cho mỗi RQ (đăng ký, mô tả, cơ chế), giữ tách kết quả đăng ký, mô tả và khám phá như findings mục 2, 4, 5;
  - thêm mục "độ nhạy của thiết kế" và "hướng phát triển" (quyết định ở overview);
  - ghi quy tắc từ ngữ: không viết "tốt hơn", "ngang", "tương đương" ở phép kiểm không đạt.
- **Danh mục bảng và hình:**
  - mỗi bảng hoặc hình dự kiến dùng trỏ tới file trong gói `final-results-v1` (`report/out/tables/*.md`, `report/out/figures/*.svg`, bảng của runtime, case study, error analysis) và mục của báo cáo nguồn;
  - ghi cách đưa vào LaTeX: SVG cần đổi sang PDF, bảng Markdown cần chuyển sang LaTeX;
  - bảng hoặc hình báo cáo cần mà gói chưa có thì ghi là thiếu, kèm cách có (vẽ từ số trong gói, không tính số mới).
- **Danh mục trích dẫn:** gom tài liệu được trích trong repo (SimpleRCA, BARO, RCAEval, bộ log Moodle Unistudium 2022 kèm giấy phép, OpenTelemetry, Prometheus, Tempo, Loki, k6, Isolation Forest, McNemar, Holm, bootstrap, …) thành file BibTeX nháp.
  - Mỗi mục có nguồn đã kiểm: DOI, URL chính thức, phiên bản phần mềm.
  - Mục chưa kiểm được thì đánh dấu `note = {chưa kiểm}`.
  - Không bịa trường thiếu.
- **Công cụ nguồn số liệu** (Python, chỉ thư viện chuẩn, ở `docs/thesis/tools/`):
  - `build`: đọc số trực tiếp từ file của gói (`report/out/index.json`, JSON so sánh, runtime summary, …), sinh một file macro LaTeX (`\newcommand` cho từng số, có tên ổn định và comment ghi file nguồn và trường); báo cáo chỉ gõ số qua macro;
  - `check`:
    - kiểm file macro khớp gói (sinh lại và so);
    - kiểm gói khớp manifest (`freeze_results.py check --hashes-only`);
    - quét file `.tex` tìm số gõ tay không qua macro, có allowlist cho năm, số chương, … ;
    - thoát khác 0 khi lệch.
  - Phạm vi macro ban đầu: các số chương kết quả chắc chắn dùng (bảng E1, E2, E3, E5, Top-1 theo phương pháp, runtime trung vị, RQ1–RQ6 mục 3 của findings). Thêm số khi viết.
  - Có test (pytest, chạy bằng môi trường `training/` như `results-freeze/`).
- **README của `docs/thesis/`:** cấu trúc thư mục dự kiến (nguồn LaTeX đặt sau khi có mẫu), lệnh của công cụ, luật số liệu (chỉ lấy từ gói, qua macro; gói đổi thì ra `final-results-v2` và sinh lại macro).

### Không thực hiện

- Không viết nội dung các chương, không chọn mẫu LaTeX, không tạo khung LaTeX của trường.
- Không tính số mới ngoài gói. Số suy ra (ví dụ hiệu hai số) thì công cụ tính từ số trong gói và ghi công thức.
- Không sửa file trong gói kết quả hay script kiểm của nó.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: gói `final-results-v1` và [findings](../../../architecture/final-test-findings-v1.md); task-04 (tài liệu hệ thống, cho đề cương chương thiết kế; làm task-05 sau task-04).
- Người hoặc phần việc cần phối hợp: Bách đưa mẫu LaTeX ở tuần viết báo cáo (không chặn task này).
- Rủi ro/giả định:
  - Quét số gõ tay trong `.tex` là heuristic. Allowlist phải hẹp và có test; công cụ báo cả vị trí để người viết sửa.
  - CI không chạy test trong `docs/thesis/` (`.github/` không sửa sau freeze); test chạy tay, ghi lệnh trong README và PR.
  - `ruff` của repo chỉ cấu hình trong `training/`; chạy `ruff check` và `ruff format --check` với config đó cho script mới.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Đề cương báo cáo, danh mục bảng và hình | Docs | `docs/processed/plan/thesis-outline-v1.md` |
| BibTeX nháp | Docs | `docs/thesis/references.bib` |
| Công cụ nguồn số liệu, test, README | Code / Docs | `docs/thesis/tools/`, `docs/thesis/README.md` |

## Definition of Done

- [ ] Đề cương phủ mọi chương; mỗi mục có nguồn trong repo; mỗi RQ ở chương kết quả có đủ ba tầng và giới hạn liên quan.
- [ ] Danh mục bảng và hình: mỗi mục trỏ tới file có thật trong gói (kiểm bằng script hoặc test), mục thiếu được ghi.
- [ ] BibTeX nháp parse được; mỗi mục có nguồn hoặc nhãn `chưa kiểm`.
- [ ] `build` sinh file macro từ gói; `check` thoát 0 trên gói hiện tại. Test cho thấy `check` thoát khác 0 khi giá trị trong gói đổi, khi macro bị sửa tay và khi `.tex` mẫu có số gõ tay ngoài allowlist.
- [ ] Ruff (theo config `training/`) sạch cho script mới; `freeze.mjs check --allow-test-runs` và `freeze_results.py check --hashes-only` không lỗi.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 08/12/2026 — lập card.
- Ghi chú/tồn đọng: không.
