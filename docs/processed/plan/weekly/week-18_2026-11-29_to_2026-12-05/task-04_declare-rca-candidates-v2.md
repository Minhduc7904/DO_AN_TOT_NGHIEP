# Task tuần: Khai báo tập ứng viên của RCA engine trước validation (`rca-candidates.v2`)

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-04_declare-rca-candidates-v2` |
| Tuần | `week-18_2026-11-29_to_2026-12-05` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 03/12/2026 (mốc bù tiến độ) |
| Nhánh thực hiện | `docs/week-18/task-04-declare-rca-candidates-v2` |

## Yêu cầu và phạm vi

### Cần thực hiện

[Evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 6.1.2 để mở cho tuần 18 "RCA weight của proposed ranker, `max_path_length` và `edge_type_prior` của graph engine, ngưỡng `insufficient_evidence` của engine (phiên bản sau của `rca-candidates`)"; mục 6.1.4 ghi "đổi bất kỳ giá trị khai báo hay file đã ghim … phải ra `rca-candidates.v2`". Task này làm cho engine việc mà task-07 tuần 17 đã làm cho baseline:

- **File `rca-candidates-v2.json`** giữ nguyên toàn bộ khai báo baseline của v1 (không chọn lại baseline; `rca-e2.v1` vẫn là config baseline của E2) và thêm phần engine:
  - **Đầu vào chung:** như v1 (detector fused của `detector-e1.v1`, `incident-e1.v1`, cửa sổ phân tích, `noise.v1`, feature 30 s, `service-candidates.v1`); engine dùng đúng cửa sổ incident như baseline để E2 so trên cùng đầu vào.
  - **Không gian chọn nhỏ:** trọng số (bộ tham chiếu của blueprint mục 12.4 cộng vài bộ có lý do, ví dụ trọng số bằng nhau), `max_path_length`, `edge_type_prior`. Ghi tổng số tổ hợp và vì sao vừa với 4 fault run.
  - **Luật cố định có lý do:** luật chuẩn hóa thành phần, giới hạn evidence, và ngưỡng `insufficient_evidence` theo deterministic baseline khai báo trước (protocol mục 9.2). Lý do ở overview: mọi run validation có incident đều là fault run nên ngưỡng không chọn được theo Top-1; train gần như không có incident fused, nên giá trị đặt từ pilot và được công bố là dữ liệu phát triển.
  - **Luật chọn và luật hòa:** như v1 (Top-1 end-to-end, rồi tổng reciprocal rank làm tròn 9 chữ số, rồi `tie_rank`); `tie_rank` 1 là bộ tham chiếu của blueprint.
  - **Ghim sha256** của config engine mặc định, config thành phần/evidence và các file v1 đã ghim; test kiểm khớp file và kiểm mọi tham số trong `model.parameters` của engine nằm ở không gian chọn hoặc luật cố định kèm lý do (như test của v1).
- **Công bố trong protocol mục mới (6.1.5):**
  - kết quả baseline trên validation (task-08 tuần 17) và lỗi chung ở C3 đã biết trước khi engine được thiết kế; engine phát triển chỉ trên pilot;
  - **bảng truy nguồn** cho mọi luật của task-01 đến task-03: mục blueprint/protocol (kèm commit hoặc ngày có trước 30/11/2026), hoặc số đo pilot; liệt kê riêng luật nào được thêm sau khi đã thấy kết quả baseline trên validation (ví dụ luật E(s) "worker cùng owner" có sẵn ở blueprint mục 12.3, cần dẫn chứng);
  - **sai lệch** về ngưỡng `insufficient_evidence`: blueprint mục 12.8, 17.6 và protocol mục 6.1.2 ghi "chọn trên validation"; ở đây dùng deterministic baseline của protocol mục 9.2. Thêm chú thích trỏ về mục 6.1.5 ở blueprint mục 12.8, 17.6.
- Merge vào `main` trước lần chấm engine đầu tiên trên validation (task-05).

### Không thực hiện

- Không chạy engine trên validation.
- Không đổi khai báo hay lựa chọn baseline của v1, không đổi `rca-e2.v1`, `detector-e1.v1`, `incident-e1.v1`.
- Không khai báo cấu hình ablation tuần 20 làm ứng viên chọn (ablation là biến thể báo cáo, không phải lựa chọn).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: tham số thật của task-01 đến task-03; protocol mục 6.1.2, 6.1.4, 18; [rca-baseline-validation-report-v1](../../../architecture/rca-baseline-validation-report-v1.md) (chỉ để công bố, không làm căn cứ chọn).
- Người hoặc phần việc cần phối hợp: task-05 chỉ chấm từ commit có tập này trong lịch sử.
- Rủi ro/giả định:
  - Không gian lớn trên 4 run dễ khớp nhiễu; giữ nhỏ và luật hòa về bộ tham chiếu.
  - Đổi sau khi đã chấm validation thì ra `rca-candidates.v3`, ghi lý do và thứ tự thời gian.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| `rca-candidates-v2.json`, loader và test | Config / Code | `aiops-platform/training/configs/`, `src/aiops_training/evaluation/rca/rca_candidates.py`, `tests/` |
| Protocol mục 6.1.2 (cập nhật) và 6.1.5 (mới); chú thích blueprint mục 12.8, 17.6 | Docs | `docs/processed/architecture/evaluation-protocol-v1.md`, `analysis-anomaly-rca-blueprint-v1.md` |

## Definition of Done

- [x] Mọi tham số của engine có không gian chọn hoặc luật cố định có lý do; test kiểm khớp config thật và ghim sha256.
- [x] Lý do của từng ứng viên trích từ tài liệu hoặc số đo train/pilot, không từ validation; phần công bố ghi rõ điều đã biết.
- [x] Bảng truy nguồn phủ mọi luật của task-01 đến task-03 và ghi sai lệch về ngưỡng `insufficient_evidence`.
- [x] Phần baseline của v1 không đổi (test kiểm tổ hợp baseline và `config_ref` như v1).
- [x] PR merge vào `main` trước lần chấm engine đầu tiên của task-05 (đối chiếu bằng ledger và timeline PR): merge commit `000a67d` lúc 04:45:29 UTC, `setup` của ledger engine lúc 04:55:31 UTC ngày 01/12/2026.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#128](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/128).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Đã review bằng agent riêng; must-fix (lý do `max_path_length` = 3 chép từ Graph-aware simple) và 7 should-fix đã sửa trong PR (xem mô tả PR). CI GitHub đạt trước khi merge. PR #128 được Bách (người phụ trách) merge ngày 01/12/2026 (merge commit `000a67d`) trước khi finalization; card chuyển `Hoàn thành` bằng commit ghi nhận hậu kiểm trên nhánh task-05.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 01/12/2026 — đã merge PR #128 (`000a67d`) trước lần chấm engine đầu tiên; ghi nhận hậu kiểm, chuyển Hoàn thành. Trước đó cùng ngày — khai báo xong `rca-candidates.v2` (`aiops-platform/training/configs/rca-candidates-v2.json`, protocol mục 6.1.5):
  - Bằng chứng DoD: 8 test trong `tests/test_rca_candidates_v2.py` (phần baseline giống v1, mọi tham số engine được khai báo và khớp config, tổ hợp áp như cờ CLI, pin, bảng truy nguồn khớp protocol); chưa chạy engine trên validation.
  - Không gian engine: trọng số (tham chiếu, bằng nhau) × `max_path_length` {2, 3}, 4 tổ hợp.
- Ghi chú/tồn đọng:
  - Lệch card: card đặt `edge_type_prior` trong không gian chọn; tập này cố định prior (deterministic baseline, mục 9.2) vì 4 case MVP không phân biệt được, ghi sai lệch ở protocol mục 6.1.5 và blueprint mục 17.5.
  - DoD cuối ("PR merge trước lần chấm engine đầu tiên") kiểm ở task-05 bằng ledger.
