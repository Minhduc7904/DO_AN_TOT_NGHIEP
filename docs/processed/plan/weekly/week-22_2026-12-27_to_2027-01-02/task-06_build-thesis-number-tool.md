# Task tuần: Công cụ nguồn số liệu cho báo cáo LaTeX

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-06_build-thesis-number-tool` |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Trạng thái | Đang thực hiện |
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

- [ ] `build` sinh `numbers.tex` từ gói cho mọi số trong danh sách của task-05; mỗi macro có comment nguồn.
- [ ] `check` thoát 0 trên gói và macro hiện tại.
- [ ] Test cho thấy `check` thoát khác 0 trong cả 4 trường hợp lệch (giá trị nguồn, macro sửa tay, số gõ tay, BibTeX hỏng). Test chỉ dùng fixture hoặc bản chép tạm.
- [ ] `references.bib` của task-05 qua kiểm cú pháp.
- [ ] Ruff (config `training/`) sạch. Không có file chưa track sau khi chạy test. `freeze_results.py check --hashes-only` không lỗi; `freeze.mjs check --allow-test-runs` không lỗi (hoặc cách kiểm thay thế ở overview tuần 22, mục rủi ro, nếu Bách đã duyệt sửa code).

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 08/12/2026 — lập card.
- Ghi chú/tồn đọng: không.
