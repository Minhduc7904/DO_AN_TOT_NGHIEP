# Task tuần: Runner tự kiểm trace sau export và export lại

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-07_add-runner-trace-export-recheck` |
| Tuần | `week-19_2026-12-06_to_2026-12-12` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 03/12/2026 |
| Nhánh thực hiện | `feat/week-19/task-07-add-runner-trace-export-recheck` |

> Task thêm ngày 02/12/2026 sau khi task-03 merge, theo quyết định của Bách (chọn phương án "sửa runner trước freeze"). Làm trước task-04 vì là thay đổi code: `analysis_code_commit` của task-04 lấy HEAD của `main` sau khi task này merge.

## Yêu cầu và phạm vi

### Cần thực hiện

Task-03 cho thấy export trace ở cao điểm `healthy-spike` có thể hỏng vì lỗi export có hệ thống. Export v2 đã sửa, nhưng bằng chứng của v2 lấy từ export chạy 1,5 giờ sau run, còn campaign export ngay sau run ([dataset-v1](../../../architecture/dataset-v1.md) mục 4). Luật "export lại trong 24 giờ" không dùng được khi campaign chạy liền 22 run: run sau reset stack, xóa dữ liệu Tempo. Cần:

- Runner tự kiểm export ngay sau bước `quality`, chỉ dựa trên thống kê export (không đọc kết quả phát hiện hay RCA), xếp bậc theo hậu quả với luật nhận run: metric/log `error`/`empty` (3); trace không dùng được: `error`/`partial`/`empty`, `aborted`, lỗi tải, độ phủ ứng viên < 0,98 (2); chỉ còn lát tìm kiếm bị cắt (1); sạch (0). Bỏ trace vì ngân sách không tính.
- Có vấn đề thì chờ một khoảng, export lại một lần trước khi run sau reset stack. Chọn bản theo luật khai báo trước: bậc thấp hơn thắng; cùng bậc thì độ phủ cao hơn; hòa hoặc bản export lại hỏng thì bản đầu. Ghi kết quả kiểm cho mọi run, ghi cả hai bản (sha256, bậc, vấn đề, độ phủ) khi export lại, giữ bản không dùng; lỗi của lần export lại không làm hỏng run.
- Feature và `check-leakage` không báo sai khi run có hai nguồn mốc truy vấn (runner gọi export trước khi export ghi `query_started_at`), và run có bản export lại cắt đuôi như mọi run khác: feature lấy mốc sớm nhất.
- Tài liệu: experiments README, dataset-v1 mục 4, protocol mục 6.1.1 bảng F.

### Không thực hiện

- Không đổi export (v2), eligibility hay ngưỡng độ phủ; không chạy run nào.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-03 đã merge (export v2, `dataset-v1`).
- Người hoặc phần việc cần phối hợp: task-04 ghim `analysis_code_commit` sau khi task này merge; task-05 dùng runner này.
- Rủi ro/giả định: export lại ở cao điểm tốn thêm khoảng 10 phút chờ cộng 50–75 phút export, chỉ khi export đầu có vấn đề.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Bước `trace-recheck` của runner và test | Code | `aiops-platform/experiments/run-experiment.mjs`, `lib/eligibility.mjs` |
| Mốc truy vấn của bản export được giữ | Code | `training/.../features/pipeline.py` |
| Cập nhật tài liệu | Docs | experiments README, dataset-v1, protocol |

## Definition of Done

- [x] Runner export lại một lần khi export đầu có vấn đề do lỗi export có hệ thống, chọn bản theo bậc khai báo trước; có test cho bản sau thắng, bản đầu thắng (bậc cao hơn, độ phủ thấp hơn), export lại hỏng hoặc không có manifest, không có vấn đề, chỉ bỏ vì ngân sách, tắt bằng cờ, thiếu `workload-manifest.json`, bị ngắt.
- [x] Feature lấy mốc truy vấn sớm nhất; `check-leakage` đạt với run có hai nguồn mốc; run chỉ có một nguồn (train/validation) không đổi hành vi; có test.
- [x] Test của `aiops-platform` (Node) và gói training đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#138](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/138).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Đã review hai lượt bằng agent riêng: lượt đầu 2 must-fix, 9 should-fix và các nit (`81bdeda`); lượt hai xác nhận must-fix đã hết, 2 should-fix và nit đã sửa (`fc465e1`). CI GitHub đạt trước khi merge. PR #138 được Bách (người phụ trách) merge ngày 02/12/2026 (merge commit `7bf5194`); card chuyển `Hoàn thành` trên nhánh task-04.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 02/12/2026 — đã merge PR #138 (`7bf5194`), chuyển Hoàn thành. Trước đó cùng ngày — cài xong, chờ review:
  - Bước `trace-recheck` của runner (`run-experiment.mjs`), `traceExportIssues` và `chooseTraceExport` (`lib/eligibility.mjs`): xếp bậc theo hậu quả với luật nhận run (metric/log hỏng 3; trace không dùng được 2; chỉ còn lát bị cắt 1; bỏ trace vì ngân sách vào bậc nhưng không là lý do export lại), chờ 600 s, export lại một lần, chọn bậc thấp hơn rồi độ phủ cao hơn, hòa giữ bản đầu. Lỗi của lần export lại không làm hỏng run. `artifacts.trace_check` ghi ở mọi run, ledger `run.finished` có `trace_recheck`.
  - Review lượt đầu bắt được lỗi có từ trước: runner ghi `steps.export.started_at` trước khi export ghi `query_started_at`, nên `check-leakage` sẽ báo lỗi ở mọi run test (hai nguồn mốc). Sửa: feature lấy mốc sớm nhất (`resolve_query_start`), artifact suy giảm ghi cùng mốc; run có bản export lại cắt đuôi như mọi run khác. 10 run train/validation chỉ có một nguồn mốc nên không đổi.
  - Bằng chứng DoD: test Node (139) gồm bản sau thắng, bản đầu thắng (bậc, ngân sách), export lại hỏng/không có manifest/manifest hỏng, lỗi sau khi đổi chỗ, sạch, chỉ bỏ vì ngân sách, tắt bằng cờ, thiếu `workload-manifest.json`, ngắt lúc export và lúc chờ, `sleep` thật; test Python cho mốc sớm nhất (`test_features.py`) và `check-leakage` với hai nguồn mốc (`test_baseline_leakage.py`); toàn bộ test gói training đạt, ruff sạch.
- Ghi chú/tồn đọng:
  - Ngắt (SIGINT) khi đang export lại thì runner chờ lệnh export hiện tại xong mới dừng (hành vi có từ trước của bước export).
  - Task-04 ghim `analysis_code_commit` = HEAD của `main` sau khi PR này merge.
