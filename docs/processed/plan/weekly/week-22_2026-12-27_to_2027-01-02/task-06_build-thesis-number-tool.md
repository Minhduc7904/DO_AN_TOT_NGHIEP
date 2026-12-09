# Task tuần: Công cụ nguồn số liệu cho báo cáo LaTeX

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-06_build-thesis-number-tool` |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 02/01/2027 |
| Nhánh thực hiện | `feat/week-22/task-06-build-thesis-number-tool` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 22 (B) có "kiểm tra tính nhất quán số liệu". Luật sau đóng băng (README của gói `final-results-v1`) bắt mọi số trong báo cáo lấy từ gói. Task này làm công cụ để luật đó kiểm được tự động khi viết LaTeX: số chỉ đi vào báo cáo qua macro sinh từ gói, và có lệnh kiểm.

Công cụ viết bằng Python, chỉ dùng thư viện chuẩn, đặt ở `docs/thesis/tools/`.

- **`build`:**
  - đọc số trực tiếp từ file của gói: `report/out/index.json`, JSON so sánh, runtime summary, …;
  - sinh `docs/thesis/generated/numbers.tex`: một `\newcommand` cho mỗi số, tên ổn định, comment ghi file nguồn và trường;
  - định dạng số theo một quy tắc ghi trong README, ví dụ dấu thập phân kiểu Việt Nam như trong các báo cáo;
  - số suy ra (ví dụ hiệu hai số) tính từ số trong gói, comment ghi công thức;
  - danh sách số lấy từ task-05 (đề cương, danh sách số liệu); thêm số khi viết.
- **`check`:** thoát khác 0 khi có lệch, báo vị trí:
  - sinh lại macro và so với file đã commit;
  - kiểm gói khớp manifest (`freeze_results.py check --hashes-only`);
  - quét các file `.tex` của báo cáo tìm số gõ tay không qua macro, có allowlist hẹp (năm, số chương, …);
  - kiểm cú pháp `references.bib` bằng parser thư viện chuẩn: cặp ngoặc, khóa trùng, trường bắt buộc theo loại mục.
- **Test** (pytest, chạy bằng môi trường của `training/` như `results-freeze/`, kèm `-p no:cacheprovider`):
  - `check` đạt trên gói hiện tại;
  - `check` thoát khác 0 khi giá trị nguồn đổi, khi macro bị sửa tay, khi `.tex` mẫu có số gõ tay ngoài allowlist, khi BibTeX hỏng;
  - test chỉ làm trên fixture hoặc bản chép tạm (`tmp_path`), **không bao giờ ghi vào `final-test-v1/`**;
  - không để lại `__pycache__` hay `.pytest_cache` chưa track: thêm `.gitignore` trong `docs/thesis/` nếu cần, vì `.gitignore` gốc không phủ ngoài `training/`.
- **README của `docs/thesis/`:** thêm lệnh của công cụ và quy tắc định dạng số. Gói đổi thì ra `final-results-v2`, sinh lại macro và chạy `check`.

### Không thực hiện

- Không viết chương, không chọn mẫu LaTeX.
- Không tính số mới ngoài gói.
- Không sửa file trong gói kết quả hay script kiểm của gói.
- Không thêm dependency vào `pyproject.toml` hay `uv.lock`.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước:
  - task-05 đã merge: dòng `naming-rules` cho `docs/thesis/`, README, danh sách số liệu, `references.bib`;
  - gói `final-results-v1` và [`freeze_results.py`](../../../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/freeze_results.py).
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - Quét số gõ tay trong `.tex` là heuristic: allowlist phải hẹp và có test.
  - CI không chạy test trong `docs/thesis/` (`.github/` không sửa sau freeze). Test chạy tay; lệnh ghi trong README và PR.
  - `ruff` của repo chỉ cấu hình trong `training/`. Chạy `ruff check` và `ruff format --check` với config đó (`--config aiops-platform/training/pyproject.toml`) cho script mới.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Công cụ, test | Code | `docs/thesis/tools/` |
| File macro sinh từ gói | Code | `docs/thesis/generated/numbers.tex` |
| Lệnh và quy tắc số | Docs | `docs/thesis/README.md` |

## Definition of Done

- [x] `build` sinh `numbers.tex` từ gói cho mọi số trong danh sách của task-05; mỗi macro có comment nguồn.
- [x] `check` thoát 0 trên gói và macro hiện tại.
- [x] Test cho thấy `check` thoát khác 0 trong cả 4 trường hợp lệch (giá trị nguồn, macro sửa tay, số gõ tay, BibTeX hỏng). Test chỉ dùng fixture hoặc bản chép tạm.
- [x] `references.bib` của task-05 qua kiểm cú pháp.
- [x] Ruff (config `training/`) sạch. Không có file chưa track sau khi chạy test. `freeze_results.py check --hashes-only` không lỗi; `freeze.mjs check --allow-test-runs` không lỗi (hoặc cách kiểm thay thế ở overview tuần 22, mục rủi ro, nếu Bách đã duyệt sửa code).

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#165](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/165).
- Kết quả review: review độc lập bằng agent (opus, high), 2 vòng. Vòng 1: 1 must-fix, 6 should-fix, 5 nit. Vòng 2: 0 must-fix, 2 should-fix, 6 nit. Đã sửa hết, trừ nit luật độ dài (ghi ở README); chi tiết ở phần tiến độ. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #165 được merge ngày 09/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #165") bằng merge commit `05de2ea`; card chuyển `Hoàn thành` ở nhánh kết thúc tuần 22 (ghi nhận hậu kiểm).

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 09/12/2026 — đã merge PR #165 (merge commit `05de2ea34bc243e7742bddf11bf92c3f2305ceb5`). Trước đó, cùng ngày, làm công cụ [`thesis_sources.py`](../../../../thesis/tools/thesis_sources.py) (thư viện chuẩn), thay `check_thesis_sources.py` của task-05:
  - **`build`** đọc bảng ở [đề cương](../../thesis-outline-v1.md) mục 5 (danh sách canonical), đi theo trường JSON trong file của gói và định dạng bằng chính `report/ftreport/fmt.py` của gói. Kết quả là [`numbers.tex`](../../../../thesis/generated/numbers.tex) với 73 macro; mỗi macro có comment `file : trường : công thức (giá trị gốc)`. Đầu file ghi manifest và sha256.
    - Cú pháp đề cương mục 5 mở rộng: `*` cho mọi giá trị của dict, glob file (`sanity/realism/*.json`), số suy ra `\A − \B`, công thức có ngữ pháp chặt (`min`, `max`, `đếm true`, `số phần tử`, `làm tròn N chữ số`, `có dấu`, `p`). Phần lạ thì báo lỗi.
    - Thêm 18 macro: số artifact và thời gian `T_engine`, `T_base` của E4; thời gian bước RCA của RQ5; độ thực workload; một số suy ra. Các macro p đổi sang định dạng `p` của bảng.
    - Macro viết `{,}` và `\ensuremath{…}` để dùng được trong math mode.
    - Đã đối chiếu từng giá trị với findings, báo cáo phát hiện và bảng của gói; reviewer đối chiếu độc lập cả 73 giá trị.
  - **`check`** chỉ đọc. Nó kiểm: sinh lại macro rồi so từng dòng; `freeze_results.py check --hashes-only`; số gõ tay trong `.tex`; định nghĩa lại macro sinh từ gói; parser BibTeX (ngoặc, khóa trùng, trường lặp, loại mục và trường bắt buộc theo btxdoc, `& % #`); độ phủ literature-matrix; danh mục bảng và hình có trong manifest. Lỗi cấu trúc in `LỖI: <bước>: …`, không ra traceback.
  - **Bộ quét số gõ tay** là heuristic. Luật đầy đủ nằm ở [README](../../../../thesis/README.md):
    - bỏ verbatim, URL, comment, preamble (trừ thân macro), đối số của lệnh dàn trang;
    - bỏ qua định danh (`RQ1`, `Top-1`, mã run), năm sau chữ "năm", độ dài TeX, `#1`;
    - allowlist [`tex-allowlist.json`](../../../../thesis/tools/tex-allowlist.json) (hiện rỗng) chỉ khớp theo `context`; mục không dùng bị báo.
  - **Bằng chứng** (worktree `wt-w22-t06`):
    - `python3 -I docs/thesis/tools/thesis_sources.py check` → `đạt` (73 macro; bib 58 mục, phủ 44/44 khóa literature-matrix; danh mục 50 đường dẫn).
    - pytest 82 test đạt. Test chỉ dùng bản chép tạm với `freeze_results.py` giả, trừ một test chạy `check` thật (chỉ đọc) trên repo. Test phủ 4 trường hợp lệch của DoD, cùng allowlist, định nghĩa lại macro, manifest v2, lỗi cấu trúc, và việc `check` không ghi file.
    - ruff check và ruff format --check (config `training/`) sạch.
    - `git status` sạch sau khi chạy test; `__pycache__` nằm trong `docs/thesis/.gitignore`. `load_fmt` không ghi cache vào gói.
    - `freeze_results.py check --hashes-only` → `errors: []`. `freeze.mjs check --allow-test-runs` → `errors: []`, `test_runs: 23`.
  - **Review** độc lập bằng agent (opus, high), 2 vòng:
    - Vòng 1: 1 must-fix (số dính sau macro, `\A/16`, không bị bắt), 6 should-fix (định nghĩa lại macro, allowlist khớp cả file, dấu phẩy trong math mode, traceback, test thiếu), 5 nit.
    - Vòng 2: 0 must-fix, 2 should-fix (`%` trong `\url`/`\verb` làm bỏ sót đoạn sau; `\DeclareRobustCommand`, `\NewDocumentCommand` chưa kiểm), 6 nit.
    - Đã sửa hết, trừ nit luật độ dài: `16mm`, `3cm` trong văn xuôi vẫn lọt; README đã ghi.
- Ghi chú/tồn đọng:
  - Chưa biên dịch thật bằng LaTeX/BibTeX (máy chưa có TeX); chờ Bách chọn trình biên dịch khi đưa mẫu. Parser BibTeX tự viết theo cú pháp BibTeX nên một lỗi ngoặc có thể được báo ở mục kế tiếp, như BibTeX.
  - Chuyển bảng Markdown sang LaTeX không thuộc task này (đề cương mục 4.2).
  - Macro không tách nghìn; bảng runtime có tách ("3 074"), nên macro runtime từ 1000 trở lên sẽ in khác bảng runtime (README).
  - CI không chạy test trong `docs/thesis/` (`.github/` không sửa sau freeze); lệnh chạy tay ở README.
