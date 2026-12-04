# Task tuần: Freeze protocol và đăng ký trước

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-04_freeze-protocol-and-preregister` |
| Tuần | `week-19_2026-12-06_to_2026-12-12` |
| Trạng thái | Hoàn thành |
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

- [x] Freeze manifest phủ mọi mục của protocol mục 6.3; script kiểm sha256 khớp với file trên `main`.
- [x] Bản đăng ký trước có giả thuyết E1–E5 (hướng, chỉ số chính, phép kiểm, họ Holm), gồm giả thuyết E3 engine so với `base-manual-auto`.
- [x] Protocol mục 25 đã rà, mục 27 không còn dòng "Còn mở".
- [x] `git diff <analysis_code_commit> <merge commit freeze>` chỉ chạm file freeze, tài liệu, script kiểm.
- [x] PR freeze đã merge vào `main`, thời điểm merge commit ghi là `frozen_at`; chưa có run test nào trong ledger.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#139](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/139).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Đã review ba lượt bằng agent riêng: lượt 1 có 3 must-fix, 10 should-fix (`a2e64e9`); lượt 2 có 2 must-fix, 6 should-fix (`acb80b8`); lượt 3 không còn must-fix, 2 should-fix và nit đã sửa. CI GitHub đạt trước khi merge. PR #139 được Bách (người phụ trách) merge ngày 02/12/2026 bằng merge commit `599f9a0`; card chuyển `Hoàn thành` trên nhánh task-05.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 02/12/2026 — đã merge PR #139: **`frozen_at` = 2026-12-02T18:12:52+07:00**, merge commit `599f9a08f1ee998ffcf60f830a30b72f5c905fc0`. `freeze.mjs check --require-external` trên checkout sạch của merge commit: không lỗi, không cảnh báo, ledger chưa có run test (DoD 4, 5). Trước đó cùng ngày — làm xong, chờ review:
  - Freeze manifest [`final-test-freeze-v1.json`](../../../../../aiops-platform/experiments/freeze/final-test-freeze-v1.json) (`final-test-freeze.v1`): `analysis_code_commit` = `7bf5194` (HEAD của `main` sau task-01, 02, 03, 07); mỗi dòng protocol mục 6.3 có sha256 và version của config, tài liệu, file dữ liệu, code chính; giá trị suy từ `dataset-v1` (K 4, R 5, 4 slot cao điểm, seed, kế hoạch, giờ khỏe dự kiến); sha256 của file ngoài Git (2 file phiên Moodle, 4 kế hoạch test, model IForest); danh sách file cố ý không ghim kèm lý do.
  - `freeze.mjs check`: luật lấy từ manifest tại merge commit freeze; pha A (trước freeze chỉ tài liệu và thư mục freeze), pha B (sau freeze chỉ tài liệu, ledger, `run_id` của dataset, kết quả final test, spec run thay); tài liệu đóng băng (bản đăng ký, protocol); working tree; run test phải chạy từ commit freeze với code sạch; artifact chấm phải ghi commit freeze. 7 test trên repo git tạm, gồm test phủ config.
  - Thủ tục phân tích [`final-analysis.sh`](../../../../../aiops-platform/experiments/freeze/final-analysis.sh) (prepare, rca-runs, evaluate) và 4 config ablation E5: chạy E1–E5 bằng lệnh có sẵn tại `analysis_code_commit`; đã chạy thử trọn trên 2 fault run và 1 run khỏe pilot (thoát 0; họ E2 4 phép so, E3 m = 2, E5 m = 5). Lần chạy thử bắt được: BARO cần `uv sync --group baro`; `analyze` không sinh anomaly robust z/iforest và incident static; model IForest cần metadata cạnh file.
  - Bản đăng ký trước [final-test-preregistration-v1](../../../architecture/final-test-preregistration-v1.md): E1 mô tả kèm CI; E2 họ `e2-main` m = 4 (ngưỡng tĩnh, Max anomaly, SimpleRCA, BARO), `base-manual-auto` mô tả; E3 engine so với `base-manual-auto` ở `rq4-trace-keep10`, `rq4-drop-t`, McNemar hai phía, Holm m = 2 (≥ 7 cặp bất đồng cùng chiều); E4 mô tả; E5 họ `e5-ablation` m = 5; tập run RCA máy móc; luật slot thiếu, luật báo cáo; 15 điểm công bố trước; rà checklist mục 25.
  - Protocol: mục 6.3 trỏ bản freeze; mục 26, 27 cập nhật, mục 27 không còn "Còn mở"; bảng B, H.
  - Kiểm: `node --test` toàn bộ `aiops-platform` đạt; `freeze.mjs check --require-external` không lỗi trên nhánh (cảnh báo "chưa qua merge commit" đúng thiết kế).
- Ghi chú/tồn đọng:
  - DoD 4, 5 kiểm sau khi merge: PR phải merge bằng merge commit; `freeze.mjs check --rev origin/main` in `frozen_at`, task-05 ghi vào card của nó và chạy campaign từ checkout của merge commit.
  - PR này chuyển card task-07 sang `Hoàn thành` (finalization của task khác).
