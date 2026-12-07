# Task tuần: Error analysis C2, C4, C6 và các điều kiện suy giảm

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-03_analyze-c2-c4-c6-and-degradation-errors` |
| Tuần | `week-21_2026-12-20_to_2026-12-26` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 24/12/2026 |
| Nhánh thực hiện | `docs/week-21/task-03-analyze-c2-c4-c6-and-degradation-errors` |

## Yêu cầu và phạm vi

### Cần thực hiện

Giải thích các lần trượt và điểm còn mở ngoài C3, bằng giá trị trung gian từ script task-01 và cửa sổ detector:

1. **`test-c4-normal-mixed-r2` không có incident matched ở `rq4-trace-keep10`, `rq4-drop-t`, `rq4-drop-l`** (mọi phương pháp miss; báo cáo robustness và ablation mục 2, 3.2). Run này có incident ở `rq4-full`, `rq4-trace-keep50`, `rq4-log-no-trace-id`; ở `rq4-drop-m` không run C4 nào có incident (điểm 2).
   - Cửa sổ nào của `fused` mất khi bớt trace hoặc log, và vì sao run này nhạy hơn ba run C4 kia.
   - Dùng `anomalies-fused.parquet` và incident record của từng điều kiện.
2. **`rq4-drop-m`:**
   - detector chỉ ra incident matched ở 5/16 fault run; mô tả cơ chế mức detector, không cần từng run;
   - engine trượt 2/4 run C6 (`test-c6-normal-mixed-r2` và `test-c6-healthy-spike-r5`, hạng 2), còn `base-manual-auto` đúng: kiểm việc mất `telemetry_silent:identity` có phải lý do không (báo cáo robustness mục 6, case study C6 mục 6).
3. **`base-manual-auto` trượt `test-c6-healthy-spike-r5` ở `rq4-drop-t`** (hạng 2; báo cáo robustness mục 2), một trong các cặp bất đồng đứng sau câu trả lời RQ4: vì sao lùi về dashboard không còn ra `identity`.
4. **SimpleRCA và BARO trượt C6 ở cả 4 run; ở C4, SimpleRCA đúng 2/4, BARO 1/4** (báo cáo RCA mục 2.3, 4): service nào được xếp trên service gốc và từ tín hiệu nào. Mô tả, không đổi config hay kết luận.
5. **P của C6 ở validation** (case study C6 mục 3.3): case study dựng lại từ code rằng mũi tên auth `identity → gateway` (dung sai 90 s) cũng có ở run validation. Nếu đúng, P = 1 ở validation không phụ thuộc biên 15 s như rca-engine-validation-report-v1 mục 4.1 và bản đăng ký mục 7 điểm 2 đã ghi.
   - Kiểm bằng phát lại trên run validation C6 (đích so sánh: prediction validation đã commit, sinh tại `2459c5c`; task-01).
   - Nếu artifact của run validation không còn, hoặc phát lại bằng code `599f9a0` không trùng prediction đó, kiểm trên một run C6 test có triệu chứng `gateway` không quy được, bằng cách đọc đường giải thích từng mũi tên. Không sinh lại anomaly validation bằng `prepare`.
   - Đồng thời kiểm các giá trị case study đã dựng lại (task-01 đã đối chiếu `rq4-full`); case study sai chỗ nào thì sửa nó trong task này.
6. **C2:** cả 4 run đúng ở mọi phương pháp chính. Chỉ ghi ngắn các điểm khác thường nếu có (độ trễ, evidence), không phân tích sâu.

Mỗi điểm trả lời theo dạng:
- cơ chế quan sát được, kèm dẫn chứng;
- chỗ chưa kiểm được;
- nhãn "phân tích khám phá".

Không sửa tài liệu đã freeze (validation report, bản đăng ký). Phát hiện có dấu hiệu lỗi cài đặt thì ghi lại, báo Bách và dừng phần bị ảnh hưởng (bản đăng ký mục 12 là thay đổi phạm vi, chặn task-05). Kết luận về điểm 5 ghi ở báo cáo này và chuyển sang findings (task-04).

### Không thực hiện

- Không phân tích C3 (task-02).
- Không đổi engine, config, giả thuyết hay kết luận đăng ký; không chạy lại thủ tục; không kiểm định mới.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 đã merge; báo cáo tuần 20; `~/DATN/final-analysis-v1/work`, worktree freeze.
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định:
  - **Run validation C6:** telemetry còn trên máy (symlink tới `wt-w15-t04`), prediction đã commit nhưng sinh tại `2459c5c`. Phát lại không trùng thì dùng cách thay thế ở điểm 5 và nói rõ.
  - **SimpleRCA và BARO không có giá trị trung gian chuẩn** như engine. Nếu task-01 không lấy được, dùng `ranking` và `evidence` trong prediction.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Error analysis C2, C4, C6 và suy giảm | Docs | `docs/processed/architecture/final-test-error-analysis-c2-c4-c6-v1.md` |
| Giá trị trung gian dùng trong báo cáo | Data | `aiops-platform/training/evaluations/final-test-v1/error-analysis/out/` |
| Sửa case study C6 nếu phát lại cho thấy sai | Docs | `docs/processed/architecture/final-test-case-study-c6-v1.md` |

## Definition of Done

- [x] Sáu điểm trên mỗi điểm có câu trả lời kèm dẫn chứng, hoặc ghi rõ chưa kiểm được và vì sao.
- [x] Điểm 5 có kết luận: xác nhận hay bác nhận định của case study, bằng phát lại hay bằng cách thay thế; case study khớp kết quả phát lại.
- [x] Mọi giá trị trung gian trích trong báo cáo có trong `error-analysis/out/` và đến từ phát lại đã kiểm trùng prediction.
- [x] Kết luận có nhãn khám phá; không câu nào đổi kết luận của giả thuyết đăng ký.
- [x] `freeze.mjs check --allow-test-runs` không lỗi trên nhánh.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#155](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/155).
- Kết quả review: review độc lập bằng agent (opus, high): 2 must-fix (cơ chế SimpleRCA ở C4; câu "đúng ở r3, r4 không dựa vào tín hiệu fault" ở `drop-m`), 5 should-fix, 6 nit; đã sửa ở `c57cb78`. Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #155 được merge ngày 07/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #155") bằng merge commit `3880631`; card chuyển `Hoàn thành` ở commit đầu nhánh task-04.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — đã merge PR #155 (merge commit `3880631d4617a57a88dceac97f697236627624a7`). Trước đó cùng ngày — mở PR #155. Báo cáo [final-test-error-analysis-c2-c4-c6-v1](../../../architecture/final-test-error-analysis-c2-c4-c6-v1.md); script `degradation.py`, `simplerca_noise.py`, `c246_tables.py` và output phát lại ở `aiops-platform/training/evaluations/final-test-v1/error-analysis/`. `c246_tables.py --check` 0 lỗi; test chạy tay đạt; `freeze.mjs check --allow-test-runs` không lỗi.
- Ghi chú/tồn đọng:
  - **Đã quyết — dấu hiệu lỗi cài đặt ở SimpleRCA** (báo cáo mục 5.1): luật 2σ so sánh số thực không dung sai, nên nhiễu dấu phẩy động tạo cảnh báo. 25/628 cảnh báo chỉ do nhiễu; không đổi đúng/sai Top-1 ở run nào (`e2-main` không đổi); đổi hạng root cause ở 3 run C6. Hai hướng: coi là lỗi cài đặt (bản đăng ký mục 12: bump version, chạy lại, `preregistration-v2`, chặn task-05) hoặc ghi là giới hạn ở task-04. Chưa sửa code. Ngày 07/12/2026, sau merge, Bách giao agent chọn hướng tốt nhất: ghi thành sai lệch đã đo ở task-04, không chạy lại, không `final-test-preregistration-v2`. Trước khi chốt, agent kiểm thêm cả sáu điều kiện E3: không đổi đúng/sai Top-1 hay Top-3 ở run nào (số liệu ở task-04).
  - **Điểm 5:** xác nhận bằng phát lại (không cần cách thay thế). Case study C6 đã sửa mục 0, 3.3, 8 (loại mũi tên của đường tới `gateway`).
  - **Lệch so với card:** giá trị mức detector (`degradation-detector.json`) đọc từ incident record và parquet đã freeze, không phải phát lại; mọi parquet được kiểm sha256 với `pipeline-manifest.json` đã commit. Ước lượng ảnh hưởng nhiễu ở SimpleRCA là tính lại luật, đã kiểm khớp từng cảnh báo đã ghi.
