# Task tuần: Error analysis C2, C4, C6 và các điều kiện suy giảm

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-03_analyze-c2-c4-c6-and-degradation-errors` |
| Tuần | `week-21_2026-12-20_to_2026-12-26` |
| Trạng thái | Đã giao |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 24/12/2026 |
| Nhánh thực hiện | `docs/week-21/task-03-analyze-c2-c4-c6-and-degradation-errors` |

## Yêu cầu và phạm vi

### Cần thực hiện

Giải thích các lần trượt và điểm còn mở ngoài C3, bằng giá trị trung gian từ script task-01 và cửa sổ detector:

1. **`test-c4-normal-mixed-r2` không có incident matched ở `rq4-trace-keep10`, `rq4-drop-t`, `rq4-drop-l`** (mọi phương pháp miss; báo cáo robustness và ablation mục 3.1). Ở `rq4-full` và các điều kiện còn lại, run này có incident.
   - Cửa sổ nào của `fused` mất khi bớt trace hoặc log, và vì sao run này nhạy hơn ba run C4 kia.
   - Dùng `anomalies-fused.parquet` và incident record của từng điều kiện.
2. **`rq4-drop-m`:**
   - detector chỉ ra incident matched ở 5/16 fault run; mô tả cơ chế mức detector, không cần từng run;
   - engine trượt 2/4 run C6 (`test-c6-normal-mixed-r2` và `test-c6-healthy-spike-r5`, hạng 2), còn `base-manual-auto` đúng: kiểm việc mất `telemetry_silent:identity` có phải lý do không (báo cáo robustness mục 6, case study C6 mục 6).
3. **SimpleRCA và BARO trượt C6 ở cả 4 run; ở C4, SimpleRCA đúng 2/4, BARO 1/4** (báo cáo RCA mục 2.3, 4): service nào được xếp trên service gốc và từ tín hiệu nào. Mô tả, không đổi config hay kết luận.
4. **P của C6 ở validation** (case study C6 mục 3.3): case study dựng lại từ code rằng mũi tên auth `identity → gateway` (dung sai 90 s) cũng có ở run validation. Nếu đúng, P = 1 ở validation không phụ thuộc biên 15 s như rca-engine-validation-report-v1 mục 4.1 và bản đăng ký mục 7 điểm 2 đã ghi.
   - Kiểm bằng phát lại trên run validation C6 nếu artifact phân tích của run đó còn trên máy.
   - Nếu không còn, kiểm trên một run C6 test có triệu chứng `gateway` không quy được, bằng cách đọc đường giải thích từng mũi tên.
   - Đồng thời kiểm các giá trị case study đã dựng lại (task-01 đã đối chiếu `rq4-full`); case study sai chỗ nào thì sửa nó trong task này.
5. **C2:** cả 4 run đúng ở mọi phương pháp chính. Chỉ ghi ngắn các điểm khác thường nếu có (độ trễ, evidence), không phân tích sâu.

Mỗi điểm trả lời theo dạng:
- cơ chế quan sát được, kèm dẫn chứng;
- chỗ chưa kiểm được;
- nhãn "phân tích khám phá".

Không sửa tài liệu đã freeze (validation report, bản đăng ký). Kết luận về điểm 4 ghi ở báo cáo này và chuyển sang findings (task-04).

### Không thực hiện

- Không phân tích C3 (task-02).
- Không đổi engine, config, giả thuyết hay kết luận đăng ký; không chạy lại thủ tục; không kiểm định mới.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 đã merge; báo cáo tuần 20; `~/DATN/final-analysis-v1/work`, worktree freeze.
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - **Artifact phân tích của run validation C6** (telemetry, feature, anomaly) có thể không còn trên máy. Khi đó điểm 4 dùng cách thay thế đã ghi ở trên và nói rõ.
  - **SimpleRCA và BARO không có giá trị trung gian chuẩn** như engine. Nếu task-01 không lấy được, dùng `ranking` và `evidence` trong prediction.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Error analysis C2, C4, C6 và suy giảm | Docs | `docs/processed/architecture/final-test-error-analysis-c2-c4-c6-v1.md` |
| Giá trị trung gian dùng trong báo cáo | Data | `aiops-platform/training/evaluations/final-test-v1/error-analysis/out/` |
| Sửa case study C6 nếu phát lại cho thấy sai | Docs | `docs/processed/architecture/final-test-case-study-c6-v1.md` |

## Definition of Done

- [ ] Năm điểm trên mỗi điểm có câu trả lời kèm dẫn chứng, hoặc ghi rõ chưa kiểm được và vì sao.
- [ ] Điểm 4 có kết luận: xác nhận hay bác nhận định của case study, bằng phát lại hay bằng cách thay thế; case study khớp kết quả phát lại.
- [ ] Mọi giá trị trung gian trích trong báo cáo có trong `error-analysis/out/` và đến từ phát lại đã kiểm trùng prediction.
- [ ] Kết luận có nhãn khám phá; không câu nào đổi kết luận của giả thuyết đăng ký.
- [ ] `freeze.mjs check --allow-test-runs` không lỗi trên nhánh.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — lập card.
- Ghi chú/tồn đọng: Chưa có.
