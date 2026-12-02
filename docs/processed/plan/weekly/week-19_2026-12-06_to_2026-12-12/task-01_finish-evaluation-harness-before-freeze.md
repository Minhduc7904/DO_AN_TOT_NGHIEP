# Task tuần: Hoàn tất harness đánh giá trước freeze

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-01_finish-evaluation-harness-before-freeze` |
| Tuần | `week-19_2026-12-06_to_2026-12-12` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 05/12/2026 |
| Nhánh thực hiện | `feat/week-19/task-01-finish-evaluation-harness-before-freeze` |

## Yêu cầu và phạm vi

### Cần thực hiện

Freeze manifest ghim commit phân tích ([evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 6.3), nên mọi code chấm dùng ở tuần 20 phải có và được kiểm trước `frozen_at`:

- **Đường dẫn config tương đối:** evaluation artifact (`detection.json`, `rca/*.json`) đang ghi đường dẫn tuyệt đối của máy chạy (tồn đọng từ task-05 tuần 18, pilot report mục 7). Ghi đường dẫn tương đối theo gốc `aiops-platform/training` cùng sha256, để artifact tái lập được trên máy khác.
- **Nguồn trạng thái quality của phát hiện:** `evaluate-detection` lấy `telemetry_quality_status` từ gate của run manifest (bản export của runner), không từ quality report của artifact được phân tích (protocol mục 8.2, variant-aware gate). Khi đánh giá artifact của pipeline hoặc artifact suy giảm, phải dùng quality report của chính artifact đó; giữ hành vi cũ cho artifact của runner.
- **Phép so ghép cặp giữa biến thể phân tích** (E3 protocol mục 13.3–13.5; E5 mục 10–12):
  - ghép cặp (full, biến thể) theo `run_id` với kiểm điều kiện cặp hợp lệ của mục 13.3 (cùng ground truth, cùng config, chỉ khác đúng một điều kiện);
  - outcome end-to-end: thiếu incident/kết quả hoặc `insufficient_evidence` là miss, reciprocal rank 0 (mục 13.5);
  - delta `degraded − full` theo phương pháp, bootstrap CI 95% của delta;
  - so hai phương pháp trong cùng điều kiện (ví dụ engine với `base-manual-auto` ở `rq4-trace-keep10`): dùng lại hoặc mở rộng `compare-rca` (`evaluation/rca/harness.py`, đã có McNemar exact, Holm, bootstrap ghép cặp trên cùng detection artifact) cho detection artifact của biến thể; phần mới chỉ là ghép (full, biến thể), delta và Holm xuyên điều kiện. Thống kê dùng `evaluation/rca/stats.py`, không viết bản thứ hai;
  - họ phép so, luật ghép cặp, seed bootstrap đặt trong config có version (bump `rca-evaluation.v1` hoặc config mới) để task-04 ghim vào freeze manifest.
- Test:
  - nhánh thống kê (CI, McNemar, Holm) chỉ chạy khi `final_test` (config `rca-evaluation.v1`, `statistics.policy`), nên kiểm bằng unit test trên artifact dựng tay có `final_test` = true, nhiều case, nhiều run;
  - chạy thử trên **một run pilot có `dropped_by_budget` = 0** (không dùng `c2-spike` hay `c3` bị Tempo OOM): engine, `base-manual-auto`, SimpleRCA, BARO trên đủ 6 biến thể của `degradation.v1`, để lỗi khi thiếu modality lộ ra trước freeze; kiểm ghép cặp, lineage, delta, miss end-to-end và số cặp bất đồng (ngoài test không có CI hay p);
  - **không** chạy engine/baseline trên biến thể suy giảm của validation: giả thuyết E3 (task-04) phải được viết trước khi xem kết quả suy giảm trên dữ liệu chưa dùng để phát triển. Ghi tên run pilot đã xem output E3 để task-04 công bố trong bản đăng ký;
  - chấm lại validation chỉ trên artifact đầy đủ, để kiểm hồi quy;
  - leakage: gói `rca`, `pipeline` vẫn không import `evaluation`.

### Không thực hiện

- Không đổi luật chấm đã freeze (`detection-evaluation.v1`, `rca-evaluation.v1`) ngoài hai lỗi trên; nếu phải bump version thì ghi lý do.
- Không chạy E3/E5 trên test (tuần 20); không chạm split test.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: harness phát hiện và RCA (tuần 16–17), `degradation.v1` (task-06 tuần 18), công tắc thành phần và modality của engine (task-03 tuần 18), pipeline `analyze` (task-07 tuần 18).
- Người hoặc phần việc cần phối hợp: task-04 dùng tên lệnh và công thức của phép so ghép cặp để viết giả thuyết.
- Rủi ro/giả định: sửa nguồn trạng thái quality có thể đổi `telemetry_quality_status` của artifact cũ khi chấm lại; đối chiếu số đã chấm trên validation không đổi (Top-1, MRR, phát hiện).

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Sửa đường dẫn và nguồn quality | Code | `aiops-platform/training/src/aiops_training/evaluation/` |
| Phép so ghép cặp E3/E5 và lệnh CLI | Code | `aiops-platform/training/src/aiops_training/evaluation/` |
| Test | Code | `aiops-platform/training/tests/` |
| Ghi chú protocol (lệnh, công thức) | Docs | `docs/processed/architecture/evaluation-protocol-v1.md` mục 13.5, 20.7 |

## Definition of Done

- [x] Evaluation artifact mới không còn đường dẫn tuyệt đối; chấm lại validation cho cùng Top-1, MRR và kết quả phát hiện như bản đã commit.
- [x] `evaluate-detection` dùng quality report của artifact được phân tích khi có; có test.
- [x] Lệnh so ghép cặp chạy trên 6 cặp (full, biến thể) của một run pilot cho engine và 3 baseline, ra delta và số cặp bất đồng, không phương pháp nào lỗi khi thiếu modality.
- [x] Unit test nhánh thống kê (`final_test` = true): delta, bootstrap CI, McNemar exact, Holm xuyên điều kiện; test cho cặp không hợp lệ, miss end-to-end và `insufficient_evidence`.
- [x] Họ phép so, luật ghép cặp, seed bootstrap nằm trong config có version.
- [x] Test của gói training đạt; leakage guard đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#135](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/135).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Đã review bằng agent riêng; 3 must-fix, 7 should-fix và các nit đã sửa trong PR (xem mô tả PR). CI GitHub đạt trước khi merge. PR #135 được Bách (người phụ trách) merge ngày 02/12/2026 (merge commit `baa7284`); card chuyển `Hoàn thành` trên nhánh task-02 (PR #136).

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 02/12/2026 — đã merge PR #135 (`baa7284`), chuyển Hoàn thành. Trước đó cùng ngày — cài xong, chờ review:
  - Đường dẫn tương đối: `portable_path` (đường dẫn trong repo ghi tương đối với `aiops-platform/training`, ngoài repo giữ nguyên), áp cho mọi ref của detection và RCA artifact.
  - `evaluate-detection --quality-reports`: trạng thái chất lượng lấy từ quality report của artifact được phân tích; thiếu report thì `telemetry_quality_missing`; gate của runner ghi ở `runner_telemetry_quality_status`. Mặc định giữ hành vi cũ.
  - `compare-variants`, `compare-family` (module `evaluation/rca/variants.py`, config `configs/rca-comparison-v1.json` `rca-comparison.v1`: điều kiện E3/E5, họ biến thể `e3-telemetry`, `e5-ablation` làm họ Holm, họ giả thuyết `e3-engine-vs-manual`); `paired_methods` tách từ `compare-rca` để dùng chung.
  - Review bằng agent riêng: 3 must-fix (biến thể có incident matched mà không prediction bị tính miss; run vắng bị tính miss; mọi lý do loại bị tính miss), 7 should-fix (nhãn điều kiện, họ Holm khai báo trước, nguồn quality của mốc, id artifact, dữ liệu từng cặp, kiểm luật 13.3 đủ, test) và các nit đã sửa (`3f67fc3`).
  - Bằng chứng DoD:
    - hồi quy: chấm lại validation (`fused-equal-q0.999`, engine `r1`, `r2`) cho `summary` và `runs` phát hiện, `summary`, `references`, `statistics`, `runs` RCA trùng bản đã commit (bỏ qua trường đường dẫn và trường mới);
    - chạy thử E3 trên `pilot-c2-normal-mixed-s23-20261120t075709z`: 4 phương pháp × 6 biến thể, 48/48 bước thoát 0 trên commit sạch `3f67fc3` (sau review) ([kết quả](../../../../../aiops-platform/training/evaluations/e3-pilot-dryrun-v1/README.md)); lần chạy đầu bắt được lỗi `compare-variants` dừng khi biến thể không có prediction nào (`rq4-drop-m`), đã sửa (`0cbe6c5`);
    - test: `tests/test_rca_variants.py` (nhánh thống kê với `final_test`, luật ghép cặp, ba loại yếu tố, miss end-to-end, `insufficient_evidence`, họ Holm, mức tối thiểu 7 cặp bất đồng), test mới ở `tests/test_detection_harness.py`; toàn bộ test gói training đạt.
- Ghi chú/tồn đọng:
  - Quan sát trên pilot C2 cho task-04 công bố: `rq4-drop-m` làm detector không ra incident (mọi phương pháp miss); `base-manual-auto` vẫn đúng ở `rq4-trace-keep10` và `rq4-drop-t` (lùi về dashboard p95).
  - Artifact đã chấm trước task này vẫn giữ đường dẫn tuyệt đối; không chấm lại (sha256 không đổi). `lineage.dataset_manifest.path` trong `detector-e1-v1.json` (config đã freeze) không sửa, task-04 ghi.
