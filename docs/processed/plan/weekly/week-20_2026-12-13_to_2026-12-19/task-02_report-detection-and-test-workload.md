# Task tuần: Báo cáo phát hiện (E1) và độ thực workload của run test

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-02_report-detection-and-test-workload` |
| Tuần | `week-20_2026-12-13_to_2026-12-19` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 15/12/2026 |
| Nhánh thực hiện | `docs/week-20/task-02-report-detection-and-test-workload` |

## Yêu cầu và phạm vi

### Cần thực hiện

Viết báo cáo kết quả phát hiện trên test, phần phát hiện của RQ6 (plan v0.4 tuần 20, phần A: "phát hiện (E1): detector ML so với cảnh báo ngưỡng cố định"), theo [bản đăng ký](../../../architecture/final-test-preregistration-v1.md) mục 2.1:

- **E1, kết quả đăng ký:** `fused` cạnh ngưỡng tĩnh `loose`, robust z và Isolation Forest cùng bảng: báo động giả/giờ trên 6 run khỏe (gộp và theo profile), báo động giả trong đoạn cao điểm 600 s của 3 run `healthy-spike`, độ trễ phát hiện theo case và nhóm `align_peak`, recall/precision/F1, healthy-run FPR, kèm CI 95%. **Chỉ mô tả:** không viết `fused` "tốt hơn", "kém hơn" hay "ngang" ngưỡng tĩnh; khác biệt chỉ đọc qua số đo và CI cạnh nhau. Run eligible có trace bị loại hoặc là mẫu ghi tên.
- **Độ ổn định giữa lần lặp (phần phát hiện; mô tả theo plan v0.4 tuần 20, không thuộc giả thuyết đăng ký):** fault run nào được phát hiện, độ trễ theo lần lặp 2–5 của từng case; ghi rằng lần lặp 2–4 cùng kế hoạch phiên và lịch fault, chỉ khác seed, còn lần lặp 5 ở cao điểm `healthy-spike` (công bố trước điểm 14).
- **Độ thực workload của 22 run test** (bản đăng ký mục 4): v1 và v2 từng run và tỉ lệ đạt theo profile, không chọn run để báo; run trượt v2 (`test-c2-healthy-spike-r5`) báo cùng lý do đã đo ở sanity check. Bảng sinh qua renderer của task-01 từ cùng nguồn `sanity/realism/` với sanity check mục 6, để hai tài liệu không thành hai nguồn lệch nhau. Kết luận chỉ cho traffic học viên.
- **Giới hạn bắt buộc nêu** ([sanity check](../../../architecture/final-test-sanity-check-v1.md) mục 6): kế hoạch test nhóm 1 chung ngày 30, 43 với `moodle-normal-mixed-k4-v1` (nền tải của run pilot phát triển engine, chạy thử E3, demo M4), spike test chung ngày 40 với `moodle-healthy-spike-k4-v1`; detector và baseline không fit trên các ngày này; mức ảnh hưởng chưa đo; phần nhóm 1 không có trong công bố trước. Kèm công bố trước điểm 3 (export trace khác nhau giữa split; run có trace là mẫu), điểm 4 (ngoại lệ đỉnh nhóm 3), điểm 5 (3 run khỏe `healthy-spike` cùng kế hoạch, CI theo profile có thể hẹp hơn thực tế) và điểm 6 (validation nhỏ, khi đặt cạnh kết quả validation).
- **Phần khám phá** (nếu có): tách riêng, có nhãn, không dùng để kết luận.
- **Trả lời RQ6 phần phát hiện:** một đoạn dẫn tới bảng và hình.

### Không thực hiện

- Không thêm phép kiểm định cho E1 (bản đăng ký mục 11: thêm phép kiểm là viết code chấm mới sau freeze).
- Không đổi ngưỡng detector, ngưỡng độ thực v1/v2 hay tập run; không chạy lại `evaluate-detection` hay `validate-realism.mjs`.
- Không viết error analysis theo case hay kết luận tổng thể (tuần 21).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 đã merge (bảng, hình, lệnh `check`); `final-test-v1/e1/`, `sanity/realism/`; [detection-validation-report-v1](../../../architecture/detection-validation-report-v1.md) để đặt cạnh validation (đã công bố); [workload-realism-report-v1](../../../architecture/workload-realism-report-v1.md) mục 11–12.
- Người hoặc phần việc cần phối hợp: task-03 dẫn tới báo cáo này cho detector nuôi RCA.
- Rủi ro/giả định: kết quả có thể không phân biệt được `fused` với ngưỡng tĩnh (bản đăng ký mục 2.1, "kết quả sơ bộ đã biết"); khi đó báo đúng như vậy.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Báo cáo phát hiện và độ thực trên test | Docs | `docs/processed/architecture/final-test-detection-report-v1.md` |

## Definition of Done

- [x] Mọi bảng trong báo cáo khớp output của task-01 (lệnh `check` thoát 0).
- [x] E1 báo đủ chỉ số chính, chỉ số kèm và mẫu số của bản đăng ký mục 2.1; không câu nào so sánh có hướng giữa detector.
- [x] Độ thực báo cả v1 lẫn v2 cho đủ 22 run.
- [x] Giới hạn ngày log trùng và công bố trước điểm 3, 4, 5, 6, 14 có trong báo cáo; phần khám phá (nếu có) có nhãn.
- [x] `freeze.mjs check --allow-test-runs` không lỗi trên nhánh.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#146](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/146).
- Kết quả review: Review độc lập bằng agent (opus), 2 vòng: vòng 1 có 1 must-fix (đọc nhanh viết không có sự kiện báo động giả, trong khi Isolation Forest có 2), 6 should-fix (CI recall suy biến chưa giải thích, câu "CI theo profile", giá trị độ trễ từng detector, C3 chậm là giả thuyết, đủ bốn giới hạn độ thực, link PR card task-01) và nit; vòng 2 `APPROVED` trên commit `42a56ac`. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #146 được merge ngày 07/12/2026 theo chỉ thị của Bách (người phụ trách) bằng merge commit `dae6438`; card chuyển `Hoàn thành` trên nhánh task-03.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — đã merge PR #146 (merge commit `dae6438689064e61383c8ea11aff63bf8b9b973b`). Trước đó cùng ngày — chờ review (PR #146): báo cáo [final-test-detection-report-v1](../../../architecture/final-test-detection-report-v1.md); `render.py check` thoát 0; `freeze.mjs check --allow-test-runs` không lỗi; sửa định dạng điểm v2 của renderer (`num3`), test report 68/68.
- Ghi chú/tồn đọng: không có phần khám phá. Số run trùng/chênh độ trễ và vị trí FP trong văn bản đếm từ artifact, không được `check` kiểm (ghi ở mục 8 của báo cáo).
