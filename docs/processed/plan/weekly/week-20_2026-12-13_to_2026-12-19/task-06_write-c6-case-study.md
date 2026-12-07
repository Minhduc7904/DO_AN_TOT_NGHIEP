# Task tuần: Case study C6 (E8)

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-06_write-c6-case-study` |
| Tuần | `week-20_2026-12-13_to_2026-12-19` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 19/12/2026 |
| Nhánh thực hiện | `docs/week-20/task-06-write-c6-case-study` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 20 bàn giao "case study C6 (E8)"; [bản đăng ký](../../../architecture/final-test-preregistration-v1.md) mục 8 chốt E8 là MVP, chỉ mô tả, trên slot chọn trước:

- **Run:** slot `test-c6-normal-mixed-r2` = run `test-c6-normal-mixed-s3001-20261202t220113z` theo `dataset-v1.json` (`slot_id` trong RCA artifact là null, tra theo `run_id`); slot đó thiếu thì slot C6 eligible kế tiếp theo lần lặp (r3, r4, r5), ghi lý do. Không chọn run khác vì kết quả đẹp hơn.
- **Nội dung:**
  - ground truth của run (fault, cửa sổ, service gốc) và incident matched của `fused` (thời điểm phát hiện, độ trễ);
  - chuỗi evidence của engine: thứ hạng, điểm thành phần A, T, P, E, V của các candidate đầu, evidence của `ranking[0]`, đường lan truyền nếu có; ghi rõ P của C6 có thể bằng 0 và vì sao (công bố trước điểm 2);
  - đường truy vết của `base-manual-auto`: artifact mở theo thứ tự (trace, truy vấn metric, truy vấn log), artifact kết luận, `N_total`;
  - đặt hai cách cạnh nhau: kết luận, số thứ phải mở so với số evidence engine trả sẵn (E4 của run này, khớp báo cáo task-03); không quy đổi thành thời gian của người;
  - ở `rq4-trace-keep10` và `rq4-drop-t` của cùng run: hai cách thay đổi thế nào (mô tả, khớp báo cáo task-04);
  - một hình dòng thời gian (fault, phát hiện, cửa sổ evidence).
- **Dữ liệu:** prediction nằm ngoài Git (`~/DATN/final-analysis-v1/work`). Chép **nguyên file** cần cho case study (kết quả `RcaIncidentResult` của engine và `base-manual-auto` cho incident matched ở `rq4-full`, `rq4-trace-keep10`, `rq4-drop-t`; incident của `fused`) vào `aiops-platform/training/evaluations/final-test-v1/case-study-c6/`; sha256 của mỗi file chép khớp mục tương ứng trong `pipeline/predictions-sha256.json` (index băm file nguyên vẹn, nên không trích một phần). Script vẽ hình dòng thời gian đặt cùng thư mục.

### Không thực hiện

- Không chạy lại engine hay baseline; không sửa engine theo điều thấy trong case study.
- Không suy rộng từ một run thành kết luận về engine (bản đăng ký mục 6); error analysis theo case là tuần 21.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01 đã merge (hình, lệnh `check`); báo cáo task-03, task-04 để số khớp; prediction ở `~/DATN/final-analysis-v1/work`.
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định: nếu engine sai ở run này, case study vẫn trình bày nguyên trạng.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| File prediction của run (chép nguyên) và script hình | Data / Code | `aiops-platform/training/evaluations/final-test-v1/case-study-c6/` |
| Case study C6 | Docs | `docs/processed/architecture/final-test-case-study-c6-v1.md` |

## Definition of Done

- [x] Case study trên đúng slot chọn trước (hoặc slot thay theo luật, có lý do).
- [x] Có chuỗi evidence của engine, đường truy vết và số artifact của `base-manual-auto`, giá trị P và giải thích; số khớp báo cáo task-03, task-04.
- [x] Mỗi file chép có sha256 khớp `predictions-sha256.json`; bảng E4 (nếu có) khớp output task-01. Kết quả RCA và graph khớp `predictions-sha256.json`; ground truth và anomaly khớp sha256 trong lineage của artifact đã commit (sai lệch ghi ở mục Cập nhật tiến độ). Báo cáo không chép bảng E4; số E4 của run khớp dòng `test-c6-normal-mixed-r2` của bảng `e4-per-run`.
- [x] `freeze.mjs check --allow-test-runs` không lỗi trên nhánh.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#150](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/150).
- Kết quả review: review độc lập bằng agent (opus, high). Vòng 1: 2 must-fix (bảng cửa sổ lọc khác engine; so sánh với validation không công bằng), 5 should-fix, 7 nit, đã sửa (`ebc0356`). Vòng 2: 1 must-fix mới về `trace_id`/`span_id` của evidence metric, đã sửa đúng câu đề xuất (`2ff2651`). Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #150 được merge ngày 07/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #150") bằng merge commit `4e1f799`; card chuyển `Hoàn thành` ở PR kết thúc tuần 20.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — đã merge PR #150 (merge commit `4e1f79956862eb52906b3eec8b1b7d53b263017c`). Trước đó cùng ngày — viết case study [final-test-case-study-c6-v1](../../../architecture/final-test-case-study-c6-v1.md) trên đúng slot chọn trước `test-c6-normal-mixed-r2` (run `test-c6-normal-mixed-s3001-20261202t220113z`); dữ liệu và script ở `aiops-platform/training/evaluations/final-test-v1/case-study-c6/`; `collect.py --verify` 0 lỗi; `freeze.mjs check --allow-test-runs` không lỗi.
- 04/12/2026 — lập card.
- Ghi chú/tồn đọng: **sai lệch nhỏ so với card** (ghi ở báo cáo mục 9 và README thư mục):
  - `predictions-sha256.json` chỉ băm thư mục `results/` (prediction), nên `ground-truth.json` được kiểm với `lineage.run_ground_truth_ref` của `rca/rq4-full/detection.json`, và `anomalies-fused.parquet` với `model.inputs.anomalies_sha256` của `rca/rq4-full/rca-engine.json`. Cả hai đều là sha256 đã commit, độc lập với bản chép.
  - Incident record `fused` không chép lại: bản đã commit ở `final-test-v1/pipeline/<run>/<điều kiện>/` được kiểm với `lineage.incident_artifact_ref` của `detection.json` từng điều kiện.
  - File chép không giữ cấu trúc `results/` của thư mục làm việc vì `.gitignore` của project bỏ qua `results/`; đặt theo `files/<điều kiện>/<tên ngắn>`, đường dẫn gốc ghi ở `files-sha256.json`.
- **Phát hiện khi viết (dựng lại từ code, chưa chạy lại engine):** P(`identity`) = 1 ở run này. Theo code đã freeze, mũi tên auth `identity → gateway` (dung sai 90 s) cũng có ở run validation, nên nhận định "P = 1 ở validation mong manh vì nằm đúng biên 15 s" (rca-engine-validation-report-v1 mục 4.1, bản đăng ký mục 7 điểm 2) không đứng vững về phần biên. Không sửa tài liệu đã freeze; ghi cho error analysis tuần 21.
