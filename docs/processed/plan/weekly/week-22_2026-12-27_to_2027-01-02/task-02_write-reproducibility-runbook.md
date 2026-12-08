# Task tuần: Viết runbook tái lập

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-02_write-reproducibility-runbook` |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 30/12/2026 |
| Nhánh thực hiện | `docs/week-22/task-02-write-reproducibility-runbook` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 22 (A) ghi "clean-machine setup", và Gate M6 (tuần 23) đòi một người fresh setup và demo theo tài liệu. Hướng dẫn dựng hiện rải ở `docker-compose/README.md`, `load/README.md`, `training/README.md`, `freeze/README.md` và checklist M4. Task này viết một runbook đi từ clone tới kết quả, chia ba mức. Đây cũng là tài liệu Bách dùng cho Gate R điều kiện 5 và Gate M6.

- **Mức 1 — kiểm kết quả** (mọi checkout, không cần Docker):
  - `freeze_results.py check --hashes-only`;
  - môi trường Python (`uv sync --frozen`) và các lệnh kiểm bảng chạy được không cần thư mục làm việc (`render.py check` trên các báo cáo, `render.py verify`, `c3_tables.py --check`, `c246_tables.py --check`; kiểm trước lệnh nào cần prediction);
  - ghi lệnh nào cần thư mục làm việc ngoài Git và vì sao.
- **Mức 2 — dựng hệ thống và chạy một run:**
  - yêu cầu máy: RAM, đĩa, cổng, phiên bản công cụ lấy từ mốc của task-01;
  - clone ở commit mốc; `.env`;
  - lấy file ngoài Git theo task-01: tải Moodle log và kiểm sha256, sinh kế hoạch phiên, model Isolation Forest, mỗi file kèm sha256 kỳ vọng;
  - dựng stack và smoke check (11 runtime có trace, metric, log);
  - chạy một run demo bằng runner, rồi `analyze` tới incident và RCA;
  - đọc kết quả: incident, Top-k, evidence, đối chiếu ground truth;
  - dọn dẹp (`down --volumes`).
- **Mức 3 — chạy lại thủ tục phân tích final test:** chỉ mô tả, không thử.
  - Checkout commit freeze `599f9a0`, chép dataset và ledger, rồi `final-analysis.sh`, theo `freeze/README.md` mục "Phân tích".
  - Chạy lại campaign là việc nhiều giờ và cần đúng file ngoài Git; chỉ mô tả.
  - Thư mục làm việc 1,3 GB không có trong Git; prediction kiểm bằng `predictions-sha256.json`.
- **Thử trên clone sạch:**
  - agent chạy mức 1 và mức 2 theo đúng chữ của runbook, trong một clone mới ở thư mục riêng (không dùng worktree, `runs/` hay artifact có sẵn);
  - ghi thời gian từng bước, phiên bản công cụ, chỗ phải đoán hay sửa;
  - sửa runbook tới khi chạy được không cần đoán;
  - lần thử của agent không tính là bằng chứng Gate R điều kiện 5 hay Gate M6.
- **Xử lý sự cố:** lỗi đã gặp ở tuần 13–21 và lúc thử (cổng bận, RAM, export Tempo, volume cũ), mỗi lỗi kèm cách nhận biết và cách xử lý.
- **Chưa kiểm:** chạy trên Windows; máy khác máy của Bách.

### Không thực hiện

- Không sửa code, Compose, script hay config. Lỗi chặn thì ghi lại, báo Bách và dừng phần bị ảnh hưởng (overview, mục rủi ro).
- Không chạy lại campaign hay thủ tục phân tích final test.
- Không commit `runs/`, `results/`, output của run thử.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 (commit mốc, danh sách image, file ngoài Git, phiên bản công cụ).
- Người hoặc phần việc cần phối hợp: Bách nếu cần dừng dịch vụ không thuộc đồ án để giải phóng cổng hoặc RAM.
- Rủi ro/giả định:
  - Mức 2 nặng: kiểm `free -h` (`available` ≥ 4 GB) và `df -h` trước. Một run mỗi lúc, chạy bằng `systemd-run --user`.
  - Run thử dùng `run_id` không bắt đầu bằng `test-` (ví dụ `runbook-…`). Dòng ledger mới được phép; không commit dòng đó nếu không cần làm bằng chứng.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Runbook tái lập | Docs | `docs/processed/guides/reproducibility-runbook-v1.md` |
| Nhật ký lần thử trên clone sạch | Docs | Mục cuối của runbook (ngày, commit, thời gian từng bước, chỗ đã sửa) |

## Definition of Done

- [ ] Runbook có ba mức; mỗi bước có lệnh, kết quả kỳ vọng và cách nhận biết lỗi.
- [ ] Mức 1 chạy trên clone sạch theo đúng runbook, mọi lệnh thoát 0; lệnh cần thư mục làm việc được ghi rõ.
- [ ] Mức 2 chạy trên clone sạch theo đúng runbook: stack lên, smoke check đạt, một run demo ra incident và RCA đọc được. Nếu không chạy được thì có lỗi chặn kèm quyết định của Bách.
- [ ] Nhật ký lần thử ghi commit, ngày, thời gian, phiên bản công cụ và các chỗ đã sửa trong runbook.
- [ ] `freeze.mjs check --allow-test-runs` và `freeze_results.py check --hashes-only` không lỗi sau lần thử.
- [ ] Working tree của repo chính sạch: không có `runs/`, `results/` hay output nào được commit.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 08/12/2026 — lập card.
- Ghi chú/tồn đọng: không.
