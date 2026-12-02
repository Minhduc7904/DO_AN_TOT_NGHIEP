# Task tuần: Runner tự kiểm trace sau export và export lại

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-07_add-runner-trace-export-recheck` |
| Tuần | `week-19_2026-12-06_to_2026-12-12` |
| Trạng thái | Đang thực hiện |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 03/12/2026 |
| Nhánh thực hiện | `feat/week-19/task-07-add-runner-trace-export-recheck` |

> Task thêm ngày 02/12/2026 sau khi task-03 merge, theo quyết định của Bách (chọn phương án "sửa runner trước freeze"). Làm trước task-04 vì là thay đổi code: `analysis_code_commit` của task-04 lấy HEAD của `main` sau khi task này merge.

## Yêu cầu và phạm vi

### Cần thực hiện

Task-03 cho thấy export trace ở cao điểm `healthy-spike` có thể hỏng vì lỗi export có hệ thống. Export v2 đã sửa, nhưng bằng chứng của v2 lấy từ export chạy 1,5 giờ sau run, còn campaign export ngay sau run ([dataset-v1](../../../architecture/dataset-v1.md) mục 4). Luật "export lại trong 24 giờ" không dùng được khi campaign chạy liền 22 run: run sau reset stack, xóa dữ liệu Tempo. Cần:

- Runner tự kiểm trace của export ngay sau bước `quality`, chỉ dựa trên thống kê export (không đọc kết quả phát hiện hay RCA). Vấn đề được tính: modality trace `error`/`partial`/`empty`, `aborted`, lỗi tải, còn lát tìm kiếm bị cắt, độ phủ ứng viên < 0,98. Bỏ trace vì ngân sách không tính.
- Có vấn đề thì chờ một khoảng, export lại một lần trước khi run sau reset stack. Chọn bản theo luật khai báo trước: bản không có vấn đề trace thắng; cùng loại thì độ phủ cao hơn; hòa thì bản đầu. Ghi cả hai bản (sha256, vấn đề, độ phủ) vào run manifest và giữ bản không dùng.
- Feature và `check-leakage` dùng mốc truy vấn của đúng lần export tạo ra `telemetry/`.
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

- [ ] Runner export lại một lần khi export đầu có vấn đề trace do lỗi export có hệ thống, chọn bản theo luật khai báo trước; có test cho bản sau thắng, bản đầu thắng, export lại hỏng, không có vấn đề, chỉ bỏ vì ngân sách, tắt bằng cờ.
- [ ] Feature và `check-leakage` nhận artifact export lại (mốc truy vấn của bản giữ); run cũ không đổi hành vi; có test.
- [ ] Test của `aiops-platform` (Node) và gói training đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 02/12/2026 — lập card, bắt đầu làm.
- Ghi chú/tồn đọng: Chưa có.
