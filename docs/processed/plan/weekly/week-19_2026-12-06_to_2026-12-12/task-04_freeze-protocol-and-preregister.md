# Task tuần: Freeze protocol và đăng ký trước

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-04_freeze-protocol-and-preregister` |
| Tuần | `week-19_2026-12-06_to_2026-12-12` |
| Trạng thái | Đang thực hiện |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 07/12/2026 |
| Nhánh thực hiện | `feat/week-19/task-04-freeze-protocol-and-preregister` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo [evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 6.3 (final-test freeze manifest, đăng ký trước theo ADR-007 mục 4) và plan v0.4 tuần 19:

- **Freeze manifest máy đọc** (JSON) có mọi mục của danh sách mục 6.3, mỗi config kèm version và sha256: protocol, manifest test (task-03), case và R, slot cao điểm, workload và seed, file phiên Moodle (sha256), fault manifest, feature/window, `detector-e1.v1`, `incident-e1.v1`, `rca-engine.v1` (hoặc bản sau task-02), `rca-e2.v1` (`base-manual-auto` và cách đếm artifact E4, SimpleRCA, BARO, ngưỡng tĩnh), `degradation.v1`, gate chất lượng (bản sau task-03 nếu đổi luật trace), `detection-evaluation.v1`, `rca-evaluation.v1` hoặc config so ghép cặp E3/E5 của task-01 (họ phép so, luật ghép cặp, seed bootstrap), version export trace (nếu task-03 sửa), `rca_result_schema_version`, `analysis_code_commit`, E7 "không áp dụng". Mọi đường dẫn tương đối theo gốc repo; `lineage.dataset_manifest.path` tuyệt đối trong `detector-e1-v1.json` (config đã freeze) ghi là đã biết, không sửa file đó.
- **Commit được ghim:**
  - `analysis_code_commit` = HEAD của `main` ngay sau khi task-01, task-02, task-03 và task-07 (runner tự kiểm trace sau export, thêm ngày 02/12/2026) đã merge;
  - `frozen_at` = thời điểm merge commit của PR freeze lên `main` (không phải commit trên branch);
  - `git diff <analysis_code_commit> <merge commit freeze>` chỉ chạm freeze manifest, tài liệu và script kiểm sha256.
- **Bản đăng ký trước** (tài liệu): giả thuyết E1–E5 với hướng kỳ vọng, chỉ số chính, phép kiểm và họ hiệu chỉnh Holm:
  - E1: detector `fused` so với cảnh báo ngưỡng cố định (độ trễ, báo động giả mỗi giờ trên 6 run khỏe);
  - E2: engine so với random, xếp hạng hằng, ngưỡng tĩnh, `base-manual-auto`, Max anomaly, SimpleRCA, BARO (Top-1, MRR; McNemar exact; bootstrap CI 95%); liệt kê họ Holm (phương pháp nào kiểm định, phương pháp nào chỉ mô tả, gồm Earliest anomaly và Graph-aware simple). Kỳ vọng với `base-manual-auto` trên artifact đầy đủ ghi là mô tả (số cặp bất đồng, CI chênh lệch MRR); p > 0,05 không được tuyên bố là "ngang";
  - **E3: ở `rq4-trace-keep10` và `rq4-drop-t`, Top-1 end-to-end của engine cao hơn `base-manual-auto`**, McNemar exact **hai phía** (như `mcnemar_exact` và `rca-evaluation.v1`; muốn một phía thì bump version và ghi lý do), họ Holm m = 2, kèm delta so với full và bootstrap CI của chênh lệch MRR, bằng lệnh của task-01. Ghi mức tối thiểu phát hiện được: với m = 2 cần ≥ 7 cặp bất đồng cùng chiều (6 cặp: p = 0,031 > 0,025); với 16 fault run (hoặc 12 nếu task-03 loại slot cao điểm) lực kiểm định thấp. Các điều kiện E3 còn lại báo mô tả. Công bố run pilot đã xem output E3 (task-01);
  - E4: số artifact `base-manual-auto` phải mở so với số evidence engine trả sẵn; thời gian báo mô tả, không quy đổi;
  - E5: ablation modality, graph, temporal, detector theo công tắc của task-03 tuần 18;
  - ngưỡng độ thực workload (JSD < 0,05; KS D < 0,1; trung vị lệch < ±10%) và tiêu chí v2 áp cho run test;
  - luật khi slot thiếu (mục 8.6), luật báo cáo khi không đạt ý nghĩa thống kê (mục 19.4);
  - chốt mọi dòng "Còn mở" của protocol mục 27 (pre-fault tối thiểu và số phiên C3 lấy từ task-03; owner-level Top-K; FF có thành case riêng hay không; cập nhật dòng IForest/fusion/RCA weight đã chọn) và rà checklist mục 25.
- **Commit bản freeze là `frozen_at`**, merge vào `main` trước `run.started` của run test đầu tiên. Cập nhật protocol mục 6.3 trỏ tới bản freeze; các điểm còn mở trong protocol được chốt trong bản này.

### Không thực hiện

- Không chọn lại config nào; không chạy run test; không xem dữ liệu test.
- Không đổi giả thuyết sau `frozen_at`; thay đổi bắt buộc ghi thành phiên bản mới kèm lý do (mục 6.3, 6.4).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-01, task-02, task-03, task-07 đã merge; báo cáo chọn trên validation (detection-validation-report-v1, rca-baseline-validation-report-v1, rca-engine-validation-report-v1); kết quả độ thực v2.
- Người hoặc phần việc cần phối hợp: task-05 chỉ bắt đầu sau khi task này merge.
- Rủi ro/giả định: phép kiểm với 16 fault run có lực thấp; bản đăng ký ghi trước rằng không đạt ý nghĩa thì báo mô tả, không tuyên bố.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Freeze manifest máy đọc | Data | `aiops-platform/experiments/freeze/` |
| Bản đăng ký trước | Docs | `docs/processed/architecture/` |
| Script kiểm sha256 của freeze manifest | Code | cạnh freeze manifest, có test |
| Cập nhật protocol mục 6.3 | Docs | `docs/processed/architecture/evaluation-protocol-v1.md` |

## Definition of Done

- [ ] Freeze manifest phủ mọi mục của protocol mục 6.3; script kiểm sha256 khớp với file trên `main`.
- [ ] Bản đăng ký trước có giả thuyết E1–E5 (hướng, chỉ số chính, phép kiểm, họ Holm), gồm giả thuyết E3 engine so với `base-manual-auto`.
- [ ] Protocol mục 25 đã rà, mục 27 không còn dòng "Còn mở".
- [ ] `git diff <analysis_code_commit> <merge commit freeze>` chỉ chạm file freeze, tài liệu, script kiểm.
- [ ] PR freeze đã merge vào `main`, thời điểm merge commit ghi là `frozen_at`; chưa có run test nào trong ledger.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 02/12/2026 — lập card.
- Ghi chú/tồn đọng: Chưa có.
