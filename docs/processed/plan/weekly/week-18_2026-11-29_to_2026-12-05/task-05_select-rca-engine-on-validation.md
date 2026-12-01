# Task tuần: Chọn và freeze cấu hình RCA engine trên validation

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-05_select-rca-engine-on-validation` |
| Tuần | `week-18_2026-11-29_to_2026-12-05` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 04/12/2026 (mốc bù tiến độ) |
| Nhánh thực hiện | `feat/week-18/task-05-select-rca-engine-on-validation` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo [evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 6.2, 9.2, 15.5, 18 và tập ứng viên `rca-candidates.v2` (task-04):

- **Chấm mọi tổ hợp engine** đúng một lần trên 4 fault run validation, mỗi lần một dòng ledger (dùng lại hoặc mở rộng `select-rca-baselines`: setup → prepare → score → select → freeze → report). Ledger chấm validation ghi commit, sha256 tập ứng viên, detection artifact, config_ref, evaluation artifact; lần chấm đầu tiên chạy trên commit chứa merge commit của task-04.
- **Chọn theo luật của task-04**, freeze config engine có version trong **file mới** (ví dụ `rca-engine-v1.json`) kèm lineage. Không sửa `rca-e2-v1.json`; tuần 19 đăng ký trước cả `rca-e2.v1` (baseline) lẫn config engine cho E2 trên test.
- **Báo cáo** (tài liệu mới trong `docs/processed/architecture/`, sinh bảng từ file đã commit):
  - bảng các tổ hợp, tổ hợp chọn và lý do (luật nào quyết định);
  - engine đã chọn đặt cạnh baseline đã freeze trên cùng 4 run (Top-1, Top-3, MRR, Average Rank, owner-level, coverage, tỷ lệ `insufficient_evidence`), ghi rõ là số để chọn, không phải kết luận;
  - error analysis theo case, kể cả case engine thua baseline; đóng góp từng thành phần trên case đó (chỉ mô tả, không chọn lại);
  - giới hạn: validation đã biết kết quả baseline, 4 run, công thức async/auth/shared chưa kiểm chứng.
- **Lượt tái lập** vào thư mục riêng cho prediction giống hệt.
- Cập nhật protocol mục 6.1.5 phần "Kết quả".

### Không thực hiện

- Không chạm split test; không chạy engine trên run test.
- Không đổi công thức hay tập ứng viên sau khi xem kết quả validation. Phát hiện lỗi cài đặt rõ ràng thì sửa, ghi lại và chấm lại toàn bộ có ledger; nếu phải sửa file đã ghim thì ra `rca-candidates.v3` (protocol mục 6.1.4), ghi lý do và thứ tự thời gian.
- Không chọn lại baseline.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 đến task-04 trên `main`; ledger và runner chấm validation của task-08 tuần 17.
- Người hoặc phần việc cần phối hợp: task-07 dùng config đã freeze làm mặc định; tuần 19 đưa config này vào đăng ký trước.
- Rủi ro/giả định:
  - Nhiều tổ hợp hòa; luật hòa quyết định. Báo cáo ghi rõ lựa chọn nào do luật hòa.
  - Engine có thể thua `base-manual-auto` trên validation; báo cáo nguyên trạng, không chỉnh để thắng.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Runner chấm engine (mở rộng `rca_selection`) và test | Code | `aiops-platform/training/src/aiops_training/evaluation/rca_selection/` |
| Ledger, điểm, prediction, lựa chọn, bảng | Data | `aiops-platform/training/evaluations/rca-engine-validation-v1/` |
| Config engine đã freeze | Config | `aiops-platform/training/configs/` |
| Báo cáo chọn engine trên validation | Docs | `docs/processed/architecture/rca-engine-validation-report-v1.md` |

## Definition of Done

- [x] Ledger có đúng một lần chấm cho mỗi tổ hợp khai báo; lần chấm đầu tiên sau merge commit của task-04.
- [x] Config engine đã freeze tái lập được `config_ref` của tổ hợp chọn (test).
- [x] Báo cáo có bảng engine cạnh baseline, tỷ lệ `insufficient_evidence`, error analysis theo case và giới hạn.
- [x] Lượt tái lập cho prediction giống hệt; test, lint đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#129](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/129).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Review runner bằng agent riêng trước khi chấm (2 must-fix sửa trước `setup`); soát số liệu báo cáo sau khi chấm (2 must-fix về cách giải thích C3, C6 đã sửa) (xem mô tả PR). CI GitHub đạt trước khi merge. PR #129 được Bách (người phụ trách) merge ngày 01/12/2026 (merge commit `a453b9d`) trước khi finalization; card chuyển `Hoàn thành` bằng commit ghi nhận hậu kiểm trên nhánh task-06.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 01/12/2026 — đã merge PR #129 (`a453b9d`); ghi nhận hậu kiểm, chuyển Hoàn thành. Trước đó cùng ngày — chấm và chọn xong ([rca-engine-validation-report-v1](../../../architecture/rca-engine-validation-report-v1.md)):
  - Bằng chứng DoD: ledger `evaluations/rca-engine-validation-v1/ledger.jsonl` 12 dòng, `setup` 04:55:31 UTC trên `2459c5c` (sau merge `000a67d` của PR #128), mỗi tổ hợp một lần chấm; bản ghi freeze `configs/rca-engine-v1.json` (test tái lập `config_ref` qua cờ CLI); `tables.md`; `reproduction.json` (prediction giống hệt 4/4 tổ hợp).
  - Kết quả: cả 4 tổ hợp Top-1 4/4, MRR 1, không `insufficient_evidence`; luật hòa chọn config dev. Engine ngang `base-manual-auto`; ở C3 cả hai đúng nhờ luật quy về chủ sở hữu (không có bằng chứng độc lập từ `ai`).
- Ghi chú/tồn đọng:
  - Evaluation artifact (`scores/*.json`) có đường dẫn tuyệt đối của máy chạy (cùng kiểu tuần 17): sửa ở harness trước test tuần 20.
  - Điểm yếu của A khi root cause im lặng (C6: candidate khác nhận A 0,99 do chuẩn hóa) ghi ở giới hạn của báo cáo, không đổi config sau khi đã chấm.
