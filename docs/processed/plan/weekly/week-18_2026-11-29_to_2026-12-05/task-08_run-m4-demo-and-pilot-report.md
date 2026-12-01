# Task tuần: Demo end-to-end 4 case, pilot report và Gate M4

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-08_run-m4-demo-and-pilot-report` |
| Tuần | `week-18_2026-11-29_to_2026-12-05` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 06/12/2026 (mốc bù tiến độ) |
| Nhánh thực hiện | `docs/week-18/task-08-run-m4-demo-and-pilot-report` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo [plan v0.4](../../plan-v0.4-24-weeks.md) tuần 18 (bàn giao "AI/RCA Integrated MVP", demo end-to-end 4 case, pilot report; Gate M4 và ngoại lệ giai đoạn tự bắt kịp):

- **Checklist môi trường sạch**, commit trước run demo đầu tiên: clone mới ở commit cố định (không dùng worktree có sẵn), không tái dùng `runs/` hay artifact cũ, build lại image và ghi phiên bản image, dựng stack theo README, reset/seed testbed, `uv sync --frozen`, kiểm phiên bản config đã freeze. Chặt hơn mặc định của runner (runner đã `down --volumes`, `up --build`). Ghi thời gian và lỗi gặp phải. Nếu Bách tự thực hiện checklist, ghi lại để dùng làm một phần bằng chứng Gate R điều kiện 5.
- **4 run demo mới**, mỗi case (C2, C3, C4, C6) một run, theo quyết định ở overview:
  - split `pilot` của runner (`experiments/lib/spec.mjs`: seed 1–999, chọn seed chưa dùng), kế hoạch phiên pilot, `fault-manifest-v2.json` (pilot tuần 15 dùng manifest v1); `run_id` tiền tố `demo-` đặt tường minh trong spec (mặc định runner sinh `pilot-…`); không thuộc dataset, không dùng để chọn hay báo cáo E1–E8;
  - chạy tuần tự bằng runner thí nghiệm hiện có (khoảng 1,3 giờ máy mỗi run), kiểm RAM trước mỗi run.
- **Pipeline một lệnh** (task-07) trên từng run demo ngay khi run xong (còn trong retention của stack): pipeline **tự export từ stack** vào thư mục riêng, không đọc bản export của runner; đối chiếu số trace/series/log với bản export của runner. Chạy engine cùng các baseline đã freeze (`rca-e2.v1`) trên cùng incident.
- **Pilot report** (tài liệu mới trong `docs/processed/architecture/`):
  - kết quả từng case so với `RunGroundTruth` (đối chiếu offline bằng lệnh của gói `evaluation`): hạng của root cause theo engine và từng baseline, evidence chính, `verdict`;
  - ghi cả case thành công lẫn thất bại, nguyên nhân thất bại (phát hiện, graph, thành phần điểm, telemetry);
  - thời gian từng bước của pipeline;
  - giới hạn: 4 run, không phải số đánh giá; case do chính người làm chọn (ngoại lệ Gate M4).
- **Bằng chứng Gate M4** ghi vào overview tuần và card: thay "A chạy case do B chọn, B chạy case do A chọn" bằng chạy lại từ môi trường sạch theo checklist, ghi là ngoại lệ giai đoạn tự bắt kịp.

### Không thực hiện

- Không chạm split test, không dùng kế hoạch phiên hay seed của test.
- Không sửa engine hay config đã freeze theo kết quả demo; lỗi cài đặt rõ ràng thì mở issue/task riêng, ghi lại.
- Không làm E6 (Target; điều kiện "M4 đúng hạn" dự kiến không đạt, xem overview).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-05 (config engine đã freeze), task-07 (pipeline); runner thí nghiệm và fault manifest v2 (tuần 15).
- Người hoặc phần việc cần phối hợp: Bách có thể tự chạy checklist để dùng làm một phần bằng chứng Gate R điều kiện 5.
- Rủi ro/giả định:
  - Stack + workload + export cùng lúc nặng RAM; chạy một run tại một thời điểm.
  - Run demo có thể fail gate (ví dụ C2 cạn pool); run fail được ghi lại như run thất bại, chạy lại có lý do, không bỏ im lặng.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Checklist môi trường sạch | Docs | `docs/processed/guides/` hoặc trong pilot report |
| Kết quả pipeline của 4 run demo (manifest, `RcaIncidentResult`; export lớn ngoài Git) | Data | `aiops-platform/training/evaluations/m4-demo-v1/` |
| Pilot report Gate M4 | Docs | `docs/processed/architecture/rca-mvp-pilot-report-v1.md` |

## Definition of Done

- [ ] Checklist môi trường sạch được commit trước run demo đầu tiên (đối chiếu timestamp) và được thực hiện; lỗi gặp phải được ghi.
- [ ] Đủ 4 run demo (C2, C3, C4, C6) qua pipeline một lệnh từ `run_id`, pipeline tự export từ stack; có `RcaIncidentResult` của engine và baseline, kèm manifest.
- [ ] Bảng engine cạnh baseline cho từng case demo.
- [ ] Pilot report ghi kết quả từng case so với ground truth, cả thành công lẫn thất bại, kèm nguyên nhân.
- [ ] Overview tuần ghi bằng chứng Gate M4 và ngoại lệ.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 01/12/2026 — lập card.
- Ghi chú/tồn đọng:
