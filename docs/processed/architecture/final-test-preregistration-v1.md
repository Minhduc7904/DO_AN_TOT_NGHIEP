# Bản đăng ký trước cho final test v1

| Trường | Nội dung |
| --- | --- |
| Task | `task-04_freeze-protocol-and-preregister` (tuần 19), [card](../plan/weekly/week-19_2026-12-06_to_2026-12-12/task-04_freeze-protocol-and-preregister.md) |
| Căn cứ | [ADR-007](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md) mục 4 (đăng ký trước); [evaluation-protocol-v1](evaluation-protocol-v1.md) mục 6.3 (final-test freeze manifest), 6.4 (sau khi đã xem test) |
| Ngày viết | 02/12/2026, trước khi chạy bất kỳ run test nào (`aiops-platform/experiments/ledger.jsonl` chưa có dòng nào của run `test-`) |
| Người phụ trách | Bách (giai đoạn tự bắt kịp, không có collaborator; quyết định ngày 02/12/2026 ở mục "Quyết định đã chốt" của [overview tuần 19](../plan/weekly/week-19_2026-12-06_to_2026-12-12/weekly-overview.md)) |
| Freeze manifest máy đọc | `aiops-platform/experiments/freeze/final-test-freeze-v1.json`: version và sha256 của từng config, protocol, dataset manifest, file phiên Moodle. Tài liệu này không chép lại sha256 và **không** ghi sha256 của freeze manifest (tránh vòng tham chiếu) |
| `analysis_code_commit` | `7bf5194d71a286c50baa10960d12b7149517ed76` (HEAD của `main` sau khi task-01, task-02, task-03, task-07 tuần 19 đã merge; merge PR #138) |
| `frozen_at` | Thời điểm merge commit của PR freeze lên `main` (PR merge bằng merge commit). `freeze.mjs check --rev origin/main` in giá trị; task-05 ghi vào card của nó, không ghi trong tài liệu này. `git diff <analysis_code_commit> <merge commit freeze>` chỉ được chạm tài liệu và `aiops-platform/experiments/freeze/` (freeze manifest, script kiểm, thủ tục phân tích, config ablation E5) |
| Trạng thái protocol | [evaluation-protocol-v1](evaluation-protocol-v1.md) vẫn ghi "Đề xuất", Đức chưa xác nhận (giai đoạn tự bắt kịp, protocol mục 25, 26). Bản đăng ký này chốt theo bản hiện tại; thay đổi sau khi Đức review là phiên bản mới (`final-test-preregistration-v2`) và được báo như sai lệch (mục 12) |

Mọi số trong tài liệu dẫn nguồn trong repo. Số do tài liệu này tự tính từ công thức đã freeze ghi rõ là "tính từ công thức". Chỗ không có nguồn ghi "chưa có".

## 0. Đọc nhanh

| Bằng chứng | Hướng kỳ vọng | Chỉ số chính | Phép kiểm | Họ Holm |
| --- | --- | --- | --- | --- |
| **E1** | Chỉ mô tả: báo động giả/giờ và độ trễ của `fused` cạnh ngưỡng tĩnh `loose` (không kết luận "tốt hơn" hay "ngang") | Báo động giả/giờ trên 6 run khỏe test; độ trễ phát hiện trên fault run | Không kiểm định; bootstrap CI 95% từng detector | Không có |
| **E2** | Top-1 end-to-end của engine cao hơn từng baseline trong họ | Top-1, MRR end-to-end trên fault run test | McNemar exact hai phía trên Top-1; bootstrap ghép cặp CI 95% của chênh lệch MRR | `e2-main`, m = 4: ngưỡng tĩnh, Max anomaly, SimpleRCA, BARO |
| **E3** (giả thuyết chính mới) | Ở `rq4-trace-keep10` và `rq4-drop-t`, Top-1 end-to-end của engine cao hơn `base-manual-auto` | Top-1 end-to-end; kèm delta so với `rq4-full` và CI chênh lệch MRR | McNemar exact hai phía | `e3-engine-vs-manual`, m = 2 |
| **E4** | Không có hướng kiểm định | Số artifact `base-manual-auto` mở so với số evidence engine trả sẵn | Không; chỉ mô tả | Không có |
| **E5** | Top-1 end-to-end của bản engine đầy đủ cao hơn từng bản ablation | Delta Top-1, MRR end-to-end (ablation − đầy đủ) | McNemar exact hai phía | `e5-ablation`, m = 5 |

`base-manual-auto` trên artifact đầy đủ, Earliest anomaly, Graph-aware simple, random và xếp hạng hằng chỉ báo mô tả (mục 2.2). E7 không áp dụng (mục 8).

## 1. Quy tắc chung

### 1.1. Dữ liệu và đơn vị

- **Dataset:** phần test của [`dataset-v1`](dataset-v1.md) (mục 2): 16 fault run (C2, C3, C4, C6 × lần lặp 2–5; lần lặp 5 trùng cao điểm trên `healthy-spike`) và 6 run khỏe (3 `normal-mixed`, 3 `healthy-spike`). Train và validation giữ nguyên của dataset v0. `K` = 4, `R` = 5 (protocol mục 5.3, 6.1.1 bảng I).
- **Đơn vị:** detection theo fault run và run khỏe (protocol mục 4.3, 17); RCA theo incident matched của fault run, end-to-end trên mọi eligible fault run (mục 18.6): không có incident matched, không có output hoặc `insufficient_evidence` là miss, reciprocal rank 0.
- **Detector nuôi RCA:** `fused` của `detector-e1.v1` với `incident-e1.v1` (protocol mục 6.1.4, phần "Đầu vào chung"). Mọi phương pháp RCA của một điều kiện chạy trên cùng detection artifact của điều kiện đó.
- **Eligibility:** luật đã chốt ở protocol mục 6.1.1 bảng F và mục 8 (`eligibility.v1`), áp máy móc như sau, quyết trước khi xem output nào của run test:
  - **E1:** mọi run eligible của phần test (`evaluate-detection --dataset dataset-v1.json --split test`), gồm cả fault run có trace bị loại (detector chỉ dùng tỉ lệ từ trace, bảng F hệ quả (c)) và run khỏe có trace là mẫu; các run này được ghi tên trong kết quả.
  - **E2, E3 (cả 7 điều kiện), E4, E5:** **tập run RCA** = fault slot của `dataset-v1` có `eligible` và `trace_variants = full` trong output `check-dataset.mjs` (`final-analysis.sh rca-runs`). Mọi điều kiện và mọi phương pháp chấm trên cùng tập này (`evaluate-detection --run-id` từng run), nên các cặp của một họ Holm có cùng n trước khi lọc theo chất lượng của từng biến thể (protocol mục 13.3). Tập nhỏ hơn 16 thì báo đúng như vậy kèm lý do loại.

### 1.2. Cấu hình đã freeze

Chỉ dùng các config dưới đây, đúng version ghi trong freeze manifest; không chọn lại gì trên test (protocol mục 6.4, 9.3).

| Phần | Version | Giá trị chính | Nguồn |
| --- | --- | --- | --- |
| Feature, lọc nhiễu | feature v1, `noise.v1` | Cửa sổ 30 s, bước 15 s | Protocol mục 6.1.1 bảng G; `detector-e1-v1.json` `window_seconds` |
| Detector E1 | `detector-e1.v1` | `fused` trọng số bằng nhau (1/3), ngưỡng 1,7691 (q 99,9%); ngưỡng tĩnh `loose`; robust z 5; Isolation Forest ngưỡng 0,7800 (q 99,5%), 200 cây, `max_samples` 256, seed 20260819 | [`configs/detector-e1-v1.json`](../../../aiops-platform/training/configs/detector-e1-v1.json) |
| Incident | `incident-e1.v1` | Persistence 4 cửa sổ, merge gap 300 s, `max_chain_gap_seconds` 120, recovery 3 cửa sổ, cửa sổ tương quan 300 s; `late_tolerance` 30 + 3 × 15 = 75 s (protocol mục 17.3) | [`configs/incident-e1-v1.json`](../../../aiops-platform/training/configs/incident-e1-v1.json) |
| Chấm phát hiện | `detection-evaluation.v1` | Bootstrap percentile 10.000 lần, seed 20261125, theo run, tầng: case (fault run) và profile (run khỏe); đoạn cao điểm 600 s ở `healthy-spike` | [`configs/detection-evaluation-v1.json`](../../../aiops-platform/training/configs/detection-evaluation-v1.json) |
| RCA engine | `rca-engine.v1` | Trọng số A 0,30; T 0,20; P 0,20; E 0,20; V 0,10; `max_path_length` 2 | [`configs/rca-engine-v1.json`](../../../aiops-platform/training/configs/rca-engine-v1.json); protocol mục 6.1.5 |
| Baseline RCA | `rca-e2.v1` | `base-manual-auto` (`slow_threshold_ms` 1000, `dominant_fraction` 0,5, `max_traces` 10, đếm `manual-artifacts.v1`); SimpleRCA (`k_sigma` 2, `m` 3, tham chiếu 600 s); BARO (600 s); Graph-aware simple (`max_path_length` 2, `propagation_weight` 0,5); Max anomaly, Earliest anomaly, ngưỡng tĩnh (không tham số) | [`configs/rca-e2-v1.json`](../../../aiops-platform/training/configs/rca-e2-v1.json); protocol mục 6.1.4 |
| Chấm RCA | `rca-evaluation.v1` | `rca_result_schema_version` "0"; bootstrap percentile 10.000 lần, seed 20261130, theo run, tầng case; McNemar exact hai phía; Holm; random seed 20261130 | [`configs/rca-evaluation-v1.json`](../../../aiops-platform/training/configs/rca-evaluation-v1.json) |
| So ghép cặp E3/E5 | `rca-comparison.v1` | Điều kiện, họ biến thể `e3-telemetry`, `e5-ablation`, họ giả thuyết `e3-engine-vs-manual` | [`configs/rca-comparison-v1.json`](../../../aiops-platform/training/configs/rca-comparison-v1.json) |
| Suy giảm E3 | `degradation.v1` | Giữ 50%, 10% trace (whole-trace), log mất `trace_id`/`span_id`, bỏ M/T/L; seed 20261201 | [`configs/degradation-v1.json`](../../../aiops-platform/training/configs/degradation-v1.json); protocol mục 13.1 |
| Export trace của run test | `tempo-export.v2`, runner có `trace-recheck` | | [dataset-v1](dataset-v1.md) mục 4; protocol mục 6.1.1 bảng F |

### 1.3. Mức ý nghĩa, Holm và cách gọi lệnh

- α = 0,05 cho mỗi họ. Mọi McNemar exact là **hai phía**, như `mcnemar_exact` và `rca-evaluation.v1` (`p = min(1, 2 · P(X ≤ min(b, c)))`, X ~ Bin(b + c; 0,5)). Muốn dùng một phía phải bump version config và ghi lý do trước `frozen_at`; bản này không đổi.
- Holm–Bonferroni trong từng họ khai báo ở mục 0. Không gộp các họ, không thêm hay bớt phương pháp khỏi họ sau khi xem kết quả.
- Một giả thuyết **đạt** khi p hiệu chỉnh Holm < 0,05 **và** chiều của các cặp bất đồng khớp hướng kỳ vọng (b > c, với b là số run phương pháp chính đúng mà phương pháp kia sai). Đạt ý nghĩa nhưng ngược chiều được báo là kết quả ngược hướng kỳ vọng, không bỏ.
- CI và p chỉ tính khi chấm với `--final-test` (protocol mục 20.7; `rca-evaluation.v1` `statistics.policy`). Họ Holm của `compare-rca` là đúng tập `--others` trong một lần gọi (`compare_rca` trong `evaluation/rca/harness.py`), nên tập đó được ghi ở mục 2.2 và phải gọi đúng như vậy.
- **Chiều của cặp bất đồng:** b = số run phương pháp chính đúng Top-1 mà phương pháp kia sai: `primary_only_top1` trong output `compare-rca`, `compare-family` (c = `other_only_top1`); `reference_only_top1` trong `compare-variants` (bản đầy đủ là mốc, c = `variant_only_top1`).
- **Thủ tục:** [`aiops-platform/experiments/freeze/final-analysis.sh`](../../../aiops-platform/experiments/freeze/final-analysis.sh), chạy từ checkout của merge commit freeze, môi trường `uv sync --group baro` trong `aiops-platform/training` (BARO cần nhóm `baro`):
  1. `final-analysis.sh prepare <runs> <work> <run_id>…` cho 22 run: `analyze --with-baselines` trên artifact đầy đủ, anomaly và incident của 4 detector; fault run thêm `degrade` 6 biến thể và `analyze` từng biến thể, engine với 4 config ablation E5 và engine trên incident robust z.
  2. Chép `dataset-v1.json` (đã gắn `run_id`) và `ledger.jsonl` của campaign (bản trên `main` sau task-05) vào working tree của checkout freeze (đường dẫn được phép sau freeze; `check` đối chiếu phần khai báo và `code_commit`). Rồi `node aiops-platform/experiments/check-dataset.mjs aiops-platform/experiments/datasets/dataset-v1.json --runs-dir <runs> > check-dataset.json` và `final-analysis.sh rca-runs check-dataset.json aiops-platform/experiments/datasets/dataset-v1.json` → tập run RCA. Lệnh dừng khi `check-dataset` có lỗi, khi fault slot có run mà không có artifact trong `<runs>`, hoặc khi tập rỗng; slot bị loại hoặc chưa có run in kèm lý do.
  3. `final-analysis.sh evaluate <work> <out> --rca-runs <file> --e1-dataset dataset-v1.json --final-test`: E1, chấm RCA từng điều kiện và phương pháp, `compare-rca` (E2), `compare-variants` (E3 theo phương pháp, E5), `compare-family` (E3), chi phí E4. Kết quả ghi ở `aiops-platform/training/evaluations/final-test-v1/`.
  `prepare` và `evaluate` chạy `freeze.mjs check --allow-test-runs --require-external` trước và đòi HEAD là merge commit freeze; artifact chấm ghi `analysis_code_commit` và được `check` đối chiếu. Biến thể suy giảm chạy `analyze --continue-on-quality-fail`: biến thể có quality `fail` vẫn có incident và kết quả, được chấm thành miss theo `rca-comparison.v1` (luật miss end-to-end); `rq4-full` giữ mặc định (quality `fail` thì run đã bị loại ở bước eligibility). Thủ tục đã chạy thử trọn trên run pilot (không trên validation hay test). Tuần 20 chỉ chạy thủ tục này, không viết code chấm mới (overview tuần 19, quyết định "Code phân tích đủ trước freeze").

## 2. Giả thuyết E1–E5

### 2.1. E1 — Phát hiện dưới tải bán thực so với ngưỡng cố định

Định nghĩa theo protocol mục 17.5–17.8 và `detection-evaluation.v1`.

| Trường | Nội dung |
| --- | --- |
| So sánh chính | `fused` (`detector-e1.v1`) so với ngưỡng tĩnh `loose`; cùng feature, cùng `incident-e1.v1`, chỉ detector đổi (protocol mục 17.8) |
| Hướng kỳ vọng | Trên run khỏe test, báo động giả/giờ của `fused` không cao hơn ngưỡng tĩnh, nhất là trong đoạn cao điểm `healthy-spike`; recall trên 16 fault run không thấp hơn |
| Chỉ số chính | (1) `fp_per_healthy_hour`: incident trên 6 run khỏe test chia tổng thời lượng evaluation interval của chúng, gộp và theo profile (mục 17.7); kèm báo động giả trong đoạn cao điểm 600 s của 3 run `healthy-spike` (`peak_segment`). (2) Độ trễ phát hiện `detected_at − fault_start` của fault run matched, theo case và theo nhóm `align_peak` (mục 17.5) |
| Chỉ số kèm | Recall, Precision, F1 gộp và theo case; healthy-run FPR; `false_alarms_per_hour` (gồm phần không có fault của fault run) |
| Phép kiểm | **Không kiểm định, chỉ mô tả:** không viết `fused` "tốt hơn", "kém hơn" hay "ngang" ngưỡng tĩnh; chỉ báo số đo và CI cạnh nhau. Bootstrap percentile CI 95% từng detector cho recall, precision, F1, `false_alarms_per_hour`, `fp_per_healthy_hour`, `healthy_run_fpr` (`detection-evaluation.v1` `bootstrap.statistics`). Độ trễ báo count, mean, median và giá trị từng run (config không có bootstrap cho độ trễ) |
| Họ Holm | Không có. Protocol mục 20.7 chỉ đặt CI cho E1; `rca-comparison.v1` và harness phát hiện không có phép kiểm ghép cặp cho phát hiện |
| Chỉ mô tả | Robust z và Isolation Forest (cùng bảng); chênh lệch giữa detector chỉ đọc qua số đo và CI cạnh nhau, không viết "tốt hơn có ý nghĩa thống kê" |

Thời lượng khỏe: 6 run × (2.880 − 360) s = 15.120 s ≈ 4,2 giờ theo timeline của fault manifest (`test_healthy_seconds_planned` trong freeze manifest); thực đo ở validation khoảng 0,72 giờ mỗi run sau warm-up (detection-validation-report-v1 mục 7), tức khoảng 4,3 giờ, vì cửa sổ chấm kéo tới hết grace 30 s của export. Đoạn cao điểm 3 × 600 s = 0,5 giờ. Với 3 run mỗi profile, CI theo profile không còn suy biến như cảnh báo `bootstrap.risk` của `detection-evaluation.v1` (viết khi test chỉ có 1 run mỗi profile); giới hạn độc lập của 3 run `healthy-spike` ở mục 7.

Kết quả sơ bộ đã biết: trên validation cả bốn detector khớp 4/4 fault run, chỉ Isolation Forest có 1 báo động giả trên 3,54 giờ (detection-validation-report-v1 mục 7). E1 trên test có thể không phân biệt được `fused` với ngưỡng tĩnh; khi đó báo đúng như vậy.

### 2.2. E2 — Bảng chính RCA trên artifact đầy đủ

Định nghĩa theo protocol mục 15.2, 15.2.1, 15.5, 18, 20.3, 20.7; cấu hình thống kê của `rca-evaluation.v1`.

| Trường | Nội dung |
| --- | --- |
| Điều kiện | `rq4-full` (artifact đầy đủ), detection artifact `fused` |
| Phương pháp chính | RCA engine `rca-engine.v1` |
| Hướng kỳ vọng (họ `e2-main`) | Top-1 end-to-end của engine cao hơn từng baseline của họ |
| Chỉ số chính | Top-1 và MRR end-to-end, gộp và theo case, kèm Top-3, `rca_coverage`, `insufficient_evidence_runs` (mục 18.5–18.6) |
| Phép kiểm | McNemar exact hai phía trên Top-1 end-to-end ghép cặp theo run; bootstrap ghép cặp CI 95% của chênh lệch reciprocal rank (engine − baseline), phân tầng theo case; CI 95% bootstrap của Top-1, Top-3, MRR từng phương pháp |
| Họ Holm `e2-main` (m = 4) | Engine (`rca-engine.v1`, `config_ref` `rca-engine-dev.v1#rca-engine:511102e3c526`) so với: **ngưỡng tĩnh** (`rca-baselines.v1#static-threshold:8c76d8eb2699`), **Max anomaly** (`rca-baselines.v1#max-anomaly:8c76d8eb2699`), **SimpleRCA** (`simplerca.v1#simplerca:4415fbb61ad9`), **BARO** (`baro.v1#baro:3b0945ed1045`), theo `rca-engine-v1.json`, `rca-e2-v1.json`. Một lần gọi `compare-rca --primary rq4-full/rca-engine.json --others rq4-full/static-threshold.json rq4-full/max-anomaly.json rq4-full/simplerca.json rq4-full/baro.json` (`final-analysis.sh`); artifact chấm với `evaluate-rca --final-test`. E2, mốc `rq4-full` của E3 và mốc của E5 dùng **một** detection artifact `rq4-full` (fused, tập run RCA, quality report của artifact phân tích) |
| Chỉ mô tả | `base-manual-auto` (`base-manual-auto.v1#base-manual-auto:1e28c5650586`), Earliest anomaly, Graph-aware simple (`rca-baselines.v1#graph-aware-simple:fee3b836b734`): một lần gọi `compare-rca` riêng (`--others` ba artifact này); báo số cặp bất đồng (b, c) và CI chênh lệch MRR. p và p Holm lệnh in ra nằm trong artifact nhưng không dùng cho kết luận nào. Random và xếp hạng hằng: mốc tham chiếu trong từng artifact (Top-1, Top-3, MRR thực và kỳ vọng giải tích 0,1 / 0,3 / H₁₀/10 ≈ 0,293), không vào họ kiểm định (`rca-evaluation.v1` `comparison_family.note`; `compare-rca` từ chối `analyst_kind` của mốc) |

Lý do chọn họ:

- Ngưỡng tĩnh, SimpleRCA, BARO là baseline bảng chính theo ADR-007 (protocol mục 1.4); Max anomaly là baseline dựa trên điểm bất thường gần engine nhất (chỉ còn thành phần A thì engine trùng Max anomaly, README training mục RCA engine), nằm trong danh sách của card task-04.
- `base-manual-auto` không có hướng kỳ vọng trên artifact đầy đủ: validation (4/4, rca-engine-validation-report-v1 mục 0) và demo M4 (4/4, rca-mvp-pilot-report-v1 mục 4) đều cho engine ngang nó; vai trò của nó trên quan sát đầy đủ là đối chứng mạnh (protocol mục 15.1–15.2), giả thuyết có hướng chuyển sang E3. **McNemar không chứng minh hai phương pháp ngang nhau:** p > 0,05 chỉ được viết là "không đủ bằng chứng để kết luận khác biệt", kèm b, c và CI chênh lệch MRR; không viết "ngang", "tương đương" hay "bằng".
- Earliest anomaly và Graph-aware simple là baseline nội bộ (blueprint, tuần 17), không thuộc bảng chính E2 của ADR-007; giữ mô tả để họ kiểm định không phình.

Đã biết trên validation: engine khác Max anomaly, Earliest anomaly, ngưỡng tĩnh, Graph-aware simple, SimpleRCA chỉ ở C3 (rca-engine-validation-report-v1 mục 0; rca-baseline-validation-report-v1 mục 2). Nếu test lặp lại mẫu đó, số cặp bất đồng tối đa từ C3 là 4, dưới mức tối thiểu 8 của m = 4 (mục 3), nên họ `e2-main` có thể không đạt dù engine thắng ở C3.

### 2.3. E3 — Quan sát suy giảm (giả thuyết chính mới)

Quyết định ngày 02/12/2026 ở overview tuần 19 (mục "Quyết định đã chốt"); điều kiện và ghép cặp theo protocol mục 13; lệnh của task-01 tuần 19 (README training; [`evaluations/e3-pilot-dryrun-v1`](../../../aiops-platform/training/evaluations/e3-pilot-dryrun-v1/README.md)).

| Trường | Nội dung |
| --- | --- |
| Giả thuyết | Ở `rq4-trace-keep10` và `rq4-drop-t`, Top-1 end-to-end của engine cao hơn `base-manual-auto` |
| Lý do | `base-manual-auto` đi theo trace (protocol mục 15.2), engine dùng metric, trace, log và graph thiết kế (protocol mục 13.1: "đó là giả thuyết đăng ký trước, không phải kết luận") |
| Chỉ số chính | Top-1 end-to-end trên mọi eligible fault run của điều kiện, ghép cặp theo run, cùng detection artifact `fused` của điều kiện |
| Phép kiểm | McNemar exact **hai phía**; bootstrap ghép cặp CI 95% của chênh lệch reciprocal rank (engine − `base-manual-auto`) |
| Họ Holm | `e3-engine-vs-manual` của `rca-comparison.v1`, m = 2 (`e3-trace-keep10`, `e3-drop-t`). Lệnh (`final-analysis.sh`): `compare-family --family e3-engine-vs-manual --artifact rq4-trace-keep10=rq4-trace-keep10/rca-engine.json --artifact rq4-trace-keep10=rq4-trace-keep10/base-manual-auto.json --artifact rq4-drop-t=rq4-drop-t/rca-engine.json --artifact rq4-drop-t=rq4-drop-t/base-manual-auto.json` |
| Kèm (mô tả) | Delta so với `rq4-full` của từng phương pháp (Top-1, Top-3, MRR; biến thể − mốc) bằng `compare-variants` với họ `e3-telemetry` (6 điều kiện) cho engine, `base-manual-auto`, SimpleRCA, BARO; delta phát hiện (P/R/F1/Delay) đọc từ detection artifact từng điều kiện. p, p Holm của `compare-variants` là mô tả |
| Điều kiện E3 còn lại | `rq4-trace-keep50`, `rq4-log-no-trace-id`, `rq4-drop-m`, `rq4-drop-l`: chỉ mô tả, gồm cả so engine với `base-manual-auto` (b, c, CI chênh lệch MRR) |

**Mức tối thiểu phát hiện được.** Với m = 2, giả thuyết có p nhỏ nhất phải có p thô < 0,025: khi mọi cặp bất đồng cùng chiều cần **ít nhất 7 cặp** (6 cặp cho p = 0,031 > 0,025); có cặp ngược chiều thì cần nhiều hơn (ví dụ 8 và 1 cho p ≈ 0,039). Giả thuyết còn lại so với 0,05 khi giả thuyết đầu đạt (protocol mục 20.7; test `test_minimum_detectable_effect_of_e3_family`). Với 16 fault run (ít hơn nếu tập run RCA loại run vì trace, mục 1.1) lực kiểm định thấp: E3 chỉ phát hiện được khi engine đúng mà `base-manual-auto` sai ở gần nửa số run. Không đạt thì báo mô tả (mục 6).

**Đã xem trước khi đăng ký** (công bố, mục 7): output E3 trên một run pilot C2; `rq4-drop-m` làm `fused` không ra incident, mọi phương pháp miss; `base-manual-auto` vẫn đúng ở `rq4-trace-keep10` (còn 3 trace chậm) và `rq4-drop-t` (lùi về dashboard p95, 2 truy vấn metric). Giả thuyết và config không đổi theo quan sát này.

**Giới hạn đã biết của E3:** fallback nối async bằng `message_id` không khả thi vì span PRODUCER không có `message_id` (protocol mục 13.4); `rq4-drop-m` làm mất `telemetry_silent:identity` ở C6 (mục 13.1); BARO chỉ dùng metric nên chỉ đổi ở `rq4-drop-m` (mục 13.1).

### 2.4. E4 — Chi phí chẩn đoán

Theo protocol mục 15.4, 19.4, 20.4.

| Trường | Nội dung |
| --- | --- |
| Hướng kỳ vọng | Không đặt hướng kiểm định |
| Chỉ số chính | `base-manual-auto`: `N_total` = `N_trace` + `N_metric_query` + `N_log_query` tới khi luật ra kết luận, và "kết luận đúng ở artifact thứ mấy" (`diagnosis_cost`, `summarize_cost` của harness RCA, artifact `rq4-full/base-manual-auto.json`). Engine: số phần tử của `ranking[0].evidence` trong `RcaIncidentResult` của incident matched (`matched_incident_id` trong `rq4-full/rca-engine.json`) ở mỗi run eligible của tập run RCA (protocol mục 15.4); `final-analysis.sh` ghi ở `e4-engine.json` (`evidence_top1`, `T_engine_seconds`) |
| Báo cáo | Theo case: trung vị, min, max; run kết luận đúng và sai báo riêng; run không có chi phí (miss, không matched) đếm riêng. Thêm số artifact của `base-manual-auto` ở `rq4-trace-keep10` và `rq4-drop-t` (mô tả, cạnh E3) |
| Thời gian | `T_engine` (`rca_runtime_per_incident` của protocol mục 19.1; lệnh `rca-engine` ghi ở `timings.jsonl` của run, khóa `T_base_seconds`, đọc trực tiếp vì harness chỉ gắn thời gian vào chi phí của `base-manual-auto`) và `T_base` (`T_base_seconds` của `diagnosis_cost`) báo count, mean, median, min, max (protocol mục 19.4); **không quy đổi** thành thời gian của người, không viết "nhanh hơn X lần" (mục 15.4) |
| Phép kiểm, Holm | Không |

Mô tả định tính đi kèm (overview tuần 19): pipeline tự động; phần phân tích sau khi có telemetry khoảng 1 phút mỗi run, export từ backend mất thêm 11,4–14,5 phút ở demo (rca-mvp-pilot-report-v1 mục 2). Trên validation `base-manual-auto` mở 3–5 artifact và kết luận đúng từ artifact thứ 3 ở cả 4 run (rca-baseline-validation-report-v1 mục 4).

Trường `evidence_count` của RCA evaluation artifact cộng evidence của **mọi** entry trong ranking (`evaluation/rca/harness.py`), không phải `ranking[0].evidence` của protocol mục 15.4; E4 không dùng trường này (xem mục 11).

### 2.5. E5 — Ablation

Theo protocol mục 10–12, 1.4; họ `e5-ablation` của `rca-comparison.v1`; công tắc `ablation` của `configs/rca-engine-dev-v1.json`.

| Điều kiện | Yếu tố đổi | Ý nghĩa |
| --- | --- | --- |
| `e5-evidence-m` | `rca_config` | Engine chỉ dùng evidence metric |
| `e5-evidence-mt` | `rca_config` | Engine bỏ evidence log |
| `e5-no-graph` | `rca_config` | Tắt graph (P = 0, không đường lan truyền) |
| `e5-no-temporal` | `rca_config` | Tắt temporal (T = 0) |
| `e5-detector-robust-z` | `detector` | Detector `fused` thay bằng robust z của `detector-e1.v1`, cùng feature và incident rule |

| Trường | Nội dung |
| --- | --- |
| Hướng kỳ vọng | Top-1 end-to-end của bản đầy đủ cao hơn từng bản ablation (b = `reference_only_top1` > c = `variant_only_top1`; delta = ablation − đầy đủ < 0). p ≥ 0,05 không được đọc là "ablation không làm giảm" |
| Chỉ số chính | Delta Top-1, MRR end-to-end ghép cặp theo run trên artifact đầy đủ; kèm Top-3, `rca_coverage`, Average Rank conditional |
| Phép kiểm | McNemar exact hai phía trên Top-1; bootstrap ghép cặp CI 95% của delta |
| Họ Holm | `e5-ablation`, m = 5: `compare-variants --reference rq4-full/rca-engine.json --variant e5-evidence-m=… --variant e5-evidence-mt=… --variant e5-no-graph=… --variant e5-no-temporal=… --variant e5-detector-robust-z=…` (`final-analysis.sh`) |
| Config | 4 điều kiện `rca_config`: [`aiops-platform/experiments/freeze/e5/`](../../../aiops-platform/experiments/freeze/e5/) (`rca-engine-e5-*-v1.json`, bản chép `rca-engine-dev-v1.json` chỉ đổi khối `ablation` và version), chạy với đúng `cli_flags` của `rca-engine.v1`, cùng incident và anomaly `fused` của `rq4-full`. `e5-detector-robust-z`: anomaly và incident robust z của `detector-e1.v1`/`incident-e1.v1`, engine `rca-engine.v1` |
| Chỉ mô tả | Kết quả theo case; delta phát hiện của `e5-detector-robust-z` |

Đã biết trước: ở C6, P(`identity`) phụ thuộc việc có cửa sổ `gateway` không quy được về candidate, nên `e5-no-graph` có thể không đổi gì ở C6 (rca-engine-validation-report-v1 mục 4.1); ở C3 engine đúng nhờ luật quy bằng chứng dependency về chủ sở hữu (thành phần E), không do graph (mục 0 của báo cáo đó). Ablation modality ở đây là **ablation evidence của RCA** trên cùng detection artifact đầy đủ (A, T vẫn từ `fused` trên đủ modality); mất modality end-to-end là điều kiện `rq4-drop-t`, `rq4-drop-l` của E3 (mục 11).

## 3. Mức tối thiểu phát hiện được của từng họ

Khi mọi cặp bất đồng cùng chiều, p hai phía = 2 × 0,5ⁿ với n cặp; Holm yêu cầu p nhỏ nhất < 0,05/m.

| Họ | m | Ngưỡng của p nhỏ nhất | Số cặp bất đồng cùng chiều tối thiểu | Nguồn |
| --- | --- | --- | --- | --- |
| `e3-engine-vs-manual` | 2 | 0,025 | 7 (6 cặp: 0,031) | Protocol mục 20.7; test `test_minimum_detectable_effect_of_e3_family` |
| `e2-main` | 4 | 0,0125 | 8 (7 cặp: 0,0156; 8 cặp: 0,0078) | Tính từ công thức McNemar của `rca-evaluation.v1`; chưa có test riêng |
| `e5-ablation` | 5 | 0,01 | 8 (7 cặp: 0,0156) | Tính từ công thức; chưa có test riêng |
| `e3-telemetry` (mô tả) | 6 | 0,0083 | 8 | Tính từ công thức; không dùng cho kết luận |

Với tối đa 16 cặp, mọi họ chỉ phát hiện được khác biệt lớn (protocol mục 20.7). Đây là giới hạn của mẫu, không phải lý do để bỏ kiểm định hay đổi kiểm định sau khi xem kết quả.

## 4. Độ thực workload áp cho run test

- **Ngưỡng v1** (ADR-007 mục 2; protocol mục 5.4): JSD < 0,05 cho tỉ lệ loại thao tác; KS D < 0,1 và lệch trung vị < ±10% cho số thao tác/phiên, thời lượng phiên, think time. Đã biết trước: 0/10 run train/validation đạt v1 (workload-realism-report-v1 mục 12).
- **Tiêu chí v2** ([workload-realism-criteria-v2](workload-realism-criteria-v2.md) mục 2, `CRITERIA_V2`): điểm = thứ hạng lớn nhất trong bảy đại lượng so với 1.000 nhóm ngày tham chiếu; đạt khi điểm ≤ `tau` (phân vị 95%). "Giống thật theo v2" chỉ được viết khi bán thực đạt v2 và có điểm thấp hơn hai nguồn đơn giản (mức 1, mức 2 thuần); điểm của hai nguồn này đã đo (1,000 ở cả hai profile, workload-realism-report-v1 mục 11–12), không chạy lại.
- **Áp dụng:** task-06 chấm traffic học viên của mọi run test (22 run) bằng `validate-realism.mjs` theo profile của run, báo cả v1 lẫn v2 và tỉ lệ run đạt; không chọn run để báo. Mức kế hoạch đã chấm trước khi chạy: ba kế hoạch `normal-mixed` test đạt v2 (dataset-v1 mục 3).
- **Không đạt:** run vẫn thuộc dataset (độ thực không phải gate của mục 8.6), báo đúng số đo và ghi giới hạn; không đổi ngưỡng v1, v2 sau khi xem kết quả (protocol mục 5.4).
- Kết luận chỉ cho traffic học viên; giảng viên, admin, job lịch là mức 2 giả định. Kèm các giới hạn của workload-realism-report-v1 mục 12.
- **Tiêu chí khỏe** (workload-design-v1 mục 8.4) là điều kiện của dataset-v1 cho `test-healthy-normal-mixed-3` (ngoại lệ đỉnh nhóm 3): trượt thì ghi và xử lý theo mục 5 dưới đây (dataset-v1 mục 3).

## 5. Luật khi slot thiếu (protocol mục 8.6)

1. Chỉ thay run khi gate thực thi hoặc gate chất lượng dữ liệu đã khai báo fail (`RunGroundTruth.run_status` khác `valid`, gate thực thi khác `pass`, chất lượng không thuộc luật nhận run ở protocol mục 6.1.1 bảng F). Không thay vì kết quả phát hiện hay RCA xấu; không xem output của model để chọn slot cần thay.
2. Run thay có `run_id` mới, `replacement_for_run_id` trỏ run cũ, cùng seed, kế hoạch phiên, lịch fault của slot (dataset-v1 mục 2); run cũ giữ trong ledger cùng lý do. Run bị thay không được chấm (`detection-evaluation.v1` `eligibility.replaced_runs`). Spec của run thay là spec của slot (`specs/dataset-v1/<slot>.json`) thêm `run_id` mới và `replacement_for_run_id`; ghi **ngoài Git** (`aiops-platform/experiments/runs/replacement-specs/`, bị ignore) để checkout của merge commit freeze vẫn sạch, và chép vào `aiops-platform/experiments/specs/dataset-v1/replacements/` sau campaign (đường dẫn được phép sau freeze).
3. Run hỏng trước khi workload bắt đầu (lỗi môi trường, bước dữ liệu seed) không tính là run bị thay (tiền lệ dataset-v0 mục 6.2).
4. Slot cao điểm có độ phủ trace thấp do lỗi export có hệ thống: không rerun; runner đã tự export lại một lần (`trace-recheck`); bản được giữ vẫn không đạt thì run ra khỏi tập run RCA (mục 1.1), vẫn vào E1 (dataset-v1 mục 4).
5. Không giới hạn số lần thay mỗi slot: chỉ thay khi gate fail (điều 1), mọi lần thay ghi ledger kèm lý do, nên số lần thay tự nó là thông tin báo cáo. Slot vẫn chưa có run đạt gate khi task-06 tổng hợp E1–E5 thì ghi là slot thiếu kèm lý do; mẫu số của mọi bảng giảm tương ứng và được ghi (protocol mục 20.6). Không lấy run ngoài slot (pilot, demo, validation) bù vào.
6. Slot cao điểm của một case bị thiếu làm điều kiện "mỗi case ít nhất một run test trùng cao điểm" (protocol mục 5.3) không đạt cho case đó: báo thẳng, không thay bằng slot khác.

## 6. Luật báo cáo khi không đạt ý nghĩa

Theo protocol mục 20.7, 5.3, 19.4 và ADR-007 mục 5:

- Không tuyên bố "có ý nghĩa thống kê" khi p hiệu chỉnh Holm ≥ 0,05; không suy diễn từ một run; runtime và tài nguyên chỉ báo mô tả (mục 19.4).
- p ≥ 0,05 không có nghĩa là hai phương pháp ngang nhau. Câu được dùng: "không đủ bằng chứng để kết luận khác biệt", kèm n, b, c, p thô, p Holm và CI chênh lệch MRR.
- Luôn báo đủ mẫu số (`n_runs`, `n_pairs`, run bị loại, `K`, `R`, version config; mục 20.6), kết quả theo case, mốc random và xếp hạng hằng (mục 18.4).
- Thắng, hòa hay thua đều báo cáo; case engine hòa hoặc thua baseline báo đầy đủ (mục 15.5).
- Không đổi phép kiểm, họ Holm, một phía/hai phía hay tập run sau khi xem kết quả (mục 6.4, 20.7). Phân tích thêm nghĩ ra sau khi xem test ghi là phân tích khám phá, tách khỏi kết quả đăng ký.

## 7. Công bố trước

Những điều đã biết tại thời điểm viết, có thể ảnh hưởng tới cách đọc kết quả test:

| # | Điều đã biết | Nguồn |
| --- | --- | --- |
| 1 | **Output E3 trên run pilot C2** (`pilot-c2-normal-mixed-s23-20261120t075709z`) đã được xem trước khi đăng ký E3: `rq4-drop-m` làm detector không ra incident; `base-manual-auto` vẫn đúng ở `rq4-trace-keep10` và `rq4-drop-t` nhờ lùi về dashboard p95. Đây là output E3 duy nhất đã xem; không chạy E3 trên validation hay test | `evaluations/e3-pilot-dryrun-v1/README.md`; card task-01 tuần 19 |
| 2 | **C6: P = 0 ở run demo** (validation P = 1). P(`identity`) phụ thuộc việc có cửa sổ `gateway` mà tín hiệu chính không phải cạnh tới candidate; P = 1 ở validation mong manh (cửa sổ điểm 2,91, lệch đúng biên dung sai 15 s). Soát là đúng thiết kế, không sửa engine | rca-engine-validation-report-v1 mục 4.1; rca-mvp-pilot-report-v1 mục 4.2 |
| 3 | **Export trace khác nhau giữa split:** train, validation export bằng v1 (độ phủ 0,989–0,996); test bằng `tempo-export.v2`. Bằng chứng v2 lấy từ export chạy khoảng 1,5 giờ sau run; export ngay sau run bằng v2 chưa thử, runner có bước `trace-recheck` export lại một lần. Run validation `healthy-spike` có trace là mẫu 52,5% | dataset-v1 mục 4; protocol mục 6.1.1 bảng F |
| 4 | **Ngoại lệ đỉnh tải:** kế hoạch `normal-mixed` test nhóm 3 có đỉnh 1,98 phiên/s, vượt giới hạn 1,96 trong một ô 60 s; giữ kế hoạch, kèm điều kiện tiêu chí khỏe cho `test-healthy-normal-mixed-3` | dataset-v1 mục 3 |
| 5 | **3 run khỏe `healthy-spike` cùng một kế hoạch phiên** (seed 3006, 3009, 3010): báo động giả/giờ của profile này không độc lập theo ngày log; bootstrap lấy mẫu lại theo run nên CI có thể hẹp hơn thực tế | dataset-v1 mục 2; plan v0.4 tuần 19 mục 2 |
| 6 | **Validation nhỏ:** 1 fault run mỗi case (4 run); chỉ C2 đặt trùng cao điểm `normal-mixed`; không fault run validation nào trên `healthy-spike`. Nhiều lựa chọn quyết bằng luật hòa | dataset-v0 mục 4; plan v0.4 tuần 19 mục 3; detection-validation-report-v1 mục 0, 9; rca-engine-validation-report-v1 mục 3 |
| 7 | **Demo M4:** engine 4/4 ngang `base-manual-auto` 4/4; Graph-aware simple, Max anomaly, Earliest anomaly, ngưỡng tĩnh 3/4 (trượt C3); SimpleRCA 2/4; BARO 1/4 | rca-mvp-pilot-report-v1 mục 4 |
| 8 | **Kết quả validation đã công bố:** 4 detector khớp 4/4; baseline (`base-manual-auto` 4/4, năm baseline 3/4, BARO 2/4); engine 4/4 mọi tổ hợp. Engine phát triển trên pilot cùng bốn case, một số luật đặt sau khi thấy kết quả baseline trên validation, gồm luật sinh từ pilot C3 | Protocol mục 6.1.3–6.1.5; các báo cáo validation |
| 9 | **C3:** engine và `base-manual-auto` đúng nhờ cùng luật quy bằng chứng dependency về chủ sở hữu, từ một tín hiệu duy nhất ở `ai-worker`; không có bằng chứng độc lập từ `ai` | rca-engine-validation-report-v1 mục 0 |
| 10 | **Run pilot trace ở cao điểm** (`pilot-c2-healthy-spike-peak-s51-trace`): đã xem thống kê export và kiểm ground truth thô (latency `course-postgres` 1,0 ms → 105,6 s); kế hoạch pilot chung ngày 40 với kế hoạch spike test. Không chạy phát hiện hay RCA trên run này | dataset-v1 mục 4.1 |
| 11 | Điểm độ thực v2 mức kế hoạch của ba kế hoạch `normal-mixed` test đã biết (đạt) | dataset-v1 mục 3 |
| 12 | Isolation Forest không vượt được ở `course` và `scheduler` do luật phân vị gộp mọi service; SimpleRCA là baseline duy nhất lệch mặc định (`k_sigma` 2) | Protocol mục 6.1.3 (kết quả); rca-baseline-validation-report-v1 mục 3 |
| 13 | `lineage.dataset_manifest.path` trong `detector-e1-v1.json`, `incident-e1-v1.json`, `rca-e2-v1.json` là đường dẫn tuyệt đối của worktree cũ; sha256 vẫn khớp. Không sửa file đã freeze | Các file config; card task-04 |
| 14 | **Fault run test không độc lập như con số 16 gợi ý:** 12 fault run `normal-mixed` (lần lặp 2–4) dùng cùng kế hoạch `moodle-normal-mixed-k4-test-v1` và cùng lịch fault mặc định (bật giây 1.080), chỉ khác seed 3001–3003; 4 fault run cao điểm dùng cùng kế hoạch `healthy-spike` test và cùng seed 3004, C2 và C4 trùng cả lịch. McNemar và bootstrap theo run giả định các run độc lập, nên p và CI có thể lạc quan hơn thực tế; kết quả được đọc là trên đúng tập kế hoạch này, không suy rộng theo ngày log | dataset-v1 mục 2 |
| 15 | **Thủ tục chạy thử trên run pilot:** `final-analysis.sh` đã chạy trọn trên 2 fault run pilot (C2, C6 `normal-mixed`) và 1 run khỏe pilot để kiểm thủ tục (không trên validation hay test); output không dùng để chọn gì | Mục 1.3 |

## 8. E6, E7, E8

- **E7 (thử nghiệm người): không áp dụng.** Ra khỏi kế hoạch ngày 19/11/2026 vì không có người tham gia hợp lệ (protocol mục 15.3); Bách xác nhận lại ngày 02/12/2026 (overview tuần 19). Sau `frozen_at` không thêm. Wilcoxon (mục 20.7) không dùng.
- **E6 (RCAEval RE2): Target, ngoài các giả thuyết đăng ký.** Đã làm bước tái lập BARO trên 90 case RE2-TT (AC@1 0,667, khớp số công bố; protocol mục 15.7). Chạy engine trên RCAEval chưa làm và không thuộc việc chuyển sang tuần 20 (overview tuần 19, tiêu chí kết thúc tuần). Nếu làm, dùng config đã freeze, không tune, báo mô tả.
- **E8 (case study C6): MVP, mô tả.** Slot chọn trước: `test-c6-normal-mixed-r2` (run C6 đầu tiên theo lần lặp; protocol mục 15.8); slot đó thiếu thì lấy slot C6 eligible kế tiếp theo lần lặp (r3, r4, r5). Trình bày chuỗi evidence của engine cạnh đường truy vết của `base-manual-auto` và số artifact đã mở; ghi rõ P của C6 có thể bằng 0 (mục 7, dòng 2).

## 9. Chốt các điểm còn mở của protocol

Protocol mục 27 đã cập nhật: mọi giá trị đều "Đã chốt" kèm nơi chốt. Các mục danh sách đề xuất được chốt tại đây:

| Mục 27 | Chốt |
| --- | --- |
| 3. Owner-level Top-K | Diagnostic phụ (`rca-evaluation.v1` `metrics.owner_level`), báo cạnh Top-K service-level; **không** thuộc giả thuyết nào, không thay chỉ số chính |
| 4. Số run khỏe test | 3 mỗi profile (`normal-mixed`, `healthy-spike`), seed 3005–3010 (dataset-v1 mục 2); không thêm profile đối chứng upload/AI job (protocol mục 6.1.1 bảng B) |
| 6. FF thành case riêng | Không. FF không có case, không vào campaign; CPU/RSS chỉ là bằng chứng phụ (protocol mục 4.2); 4 case MVP giữ nguyên (overview tuần 19: không thêm case) |
| 7. Tài liệu nguồn còn lệch | Không sửa thêm trước freeze. Chỗ config đã freeze khác blueprint ghi ở protocol mục 6.1.5 (`edge_type_prior`, ngưỡng `insufficient_evidence`); ADR-007 rồi ADR-006 được ưu tiên khi đoạn chi tiết mâu thuẫn (protocol, đầu tài liệu) |

## 10. Rà checklist protocol mục 25

Trạng thái: **đạt** (có bằng chứng chạy), **giới hạn đã ghi** (một phần không có hoặc không làm, đã ghi), **không áp dụng**.

| Concern | Trạng thái | Bằng chứng |
| --- | --- | --- |
| Run identity/split | Đạt (train, validation); test kiểm ở task-05 | `check-dataset.mjs` 10/10 run train/validation, không lỗi (dataset-v1 mục 5); dataset-v0 mục 6. Test: `check-dataset --require-complete` sau campaign |
| Ground truth | Đạt | 9/9 run pilot `valid` (protocol mục 6.1.1 bảng F); 10/10 run dataset v0 `valid` (bảng I); Gate M3 `verify-raw-ground-truth` 6/6 trên run pilot cao điểm (dataset-v1 mục 4.1) |
| Candidate set | Đạt | `service-candidates.v1`, 10 service, `gateway` là triệu chứng; chốt ở Gate R (protocol mục 27, danh sách đề xuất 1) |
| Điều kiện vào campaign | Đạt (C2, C3, C4, C6); không áp dụng cho C1, C5, C7 | Protocol mục 6.1.1 bảng I: `K` = 4, `case_verification_status = run`; C1, C5, C7 chưa có injector |
| Floor | Đạt (khai báo); chạy ở task-05 | `R` = 5; 16 fault run test, lần lặp 5 trùng cao điểm cho cả 4 case (dataset-v1 mục 2) |
| Healthy runs | Giới hạn đã ghi | Seed tách biệt giữa split, kiểm bằng `check-dataset` (dataset-v1 mục 5); train 2, validation 1, test 3 mỗi profile. Không có profile chuyên biệt (batch lớn, upload peak, AI job): quyết định ở protocol mục 6.1.1 bảng B; 3 run `healthy-spike` test cùng kế hoạch (mục 7) |
| Workload | Giới hạn đã ghi | Mức 2+, mức 2 chạy được (bảng B); đạt v2 ở 10/10 run train/validation, 0/10 đạt v1, kèm bốn giới hạn (workload-realism-report-v1 mục 12) |
| Artifact lineage | Đạt | Manifest export có sha256; artifact suy giảm có `source_artifact_id`, quality report riêng (protocol mục 13.1, 13.2); `compare-variants` kiểm lineage (mục 13.5) |
| Quality gate | Đạt | `quality.py`, `lib/eligibility.mjs` trong `check-dataset.mjs`; Tempo OOM (`partial_modality:traces`) là source outage, không nhận (protocol mục 6.1.1 bảng F, 8.3) |
| Nhiễu | Đạt | `noise.v1` (protocol mục 6.1.1 bảng G) |
| RQ1 | Giới hạn đã ghi | `e5-evidence-m`, `e5-evidence-mt` là ablation evidence trên cùng detection artifact; mất modality end-to-end đo bằng `rq4-drop-t`, `rq4-drop-l` (mục 2.5, 11). Log worker `not_instrumented` (protocol mục 10.3) |
| RQ2 | Giới hạn đã ghi | Graph dựng được trên 6 run validation (rca-baseline-validation-report-v1 mục 5); cạnh `scheduler → scheduler-worker` không cùng trace (protocol mục 11); C6 có thể không có đóng góp của graph (mục 7, dòng 2) |
| RQ3 | Đạt | Thành phần T của engine, công tắc `ablation.temporal` (`rca-engine-dev-v1.json`); độ trễ thu thập theo modality cố định ở `available_after_s` (protocol mục 6.1.1 bảng F) |
| RQ4/E3 | Giới hạn đã ghi | 36/36 biến thể khả thi trên 6 run validation (protocol mục 13.1); fallback `message_id` không khả thi (mục 13.4) |
| Baseline đã công bố | Đạt | SimpleRCA, BARO đã cài (protocol mục 15.2.1); BARO tái lập 90/90 case RE2-TT (mục 15.7) |
| System metrics | Giới hạn đã ghi | Thời gian từng bước có ở demo (rca-mvp-pilot-report-v1 mục 2), `timings.jsonl` của engine; overhead instrumentation chưa đo, `OTEL_SDK_DISABLED` chưa kiểm chứng (protocol mục 14) |
| Đối chứng thủ công | Đạt; phần E7 không áp dụng | `base-manual-auto.v1` chọn trên validation, freeze ở `rca-e2.v1`; đếm `manual-artifacts.v1` (protocol mục 6.1.4, 15.2); E7 ra khỏi kế hoạch (mục 15.3) |
| `RcaIncidentResult` | Đạt | Schema "0", nơi lưu `results/<analysis_variant_id>/<run_id>/` (protocol mục 16); owner-level Top-K chốt là diagnostic phụ (mục 9) |
| Rerun | Đạt | `replacement_for_run_id` đã dùng ở dataset v0 (protocol mục 6.1.1 bảng I); luật ở mục 5 |

## 11. Sai lệch và chỗ cần lưu ý so với tài liệu khác

- **`base-manual-auto` ngoài họ Holm E2.** Protocol mục 15.5 và 20.7 ghi McNemar cho engine so với từng baseline của bảng chính. Bản này vẫn chạy McNemar cho `base-manual-auto` (lần gọi `compare-rca` mô tả) nhưng không đặt hướng và không dùng p cho kết luận, vì không có giả thuyết có hướng trên artifact đầy đủ (mục 2.2).
- **E1 không có kiểm định.** Card task-04 ghi "phép kiểm" cho mọi giả thuyết; protocol mục 20.7 chỉ đặt CI cho E1, và code phân tích tại `analysis_code_commit` không có phép kiểm ghép cặp cho phát hiện (`rca-comparison.v1` `detection_delta`). Thêm phép kiểm là viết code chấm mới sau freeze, trái quyết định của overview tuần 19.
- **E5 modality.** Protocol mục 1.4/10.1 viết "bỏ T, bỏ L; M là mốc", còn họ `e5-ablation` dùng M và M+T (biến thể bắt buộc của mục 10.1). `rca-engine-dev-v1.json` (`ablation.rule`) ghi biến thể RQ1 chỉ hợp lệ khi đi cùng detector chạy trên cùng tập modality, trong khi `rca-comparison.v1` (yếu tố `rca_config`) bắt cùng detection artifact. Bản này đọc E5 modality theo `rca-comparison.v1`: ablation evidence của RCA; phần end-to-end lấy từ E3.
- **Đếm evidence của engine (E4).** Dùng `ranking[0].evidence` theo protocol mục 15.4, không dùng `evidence_count` của artifact (tổng mọi entry).
- **Mục 5.3 của protocol** dẫn "không suy diễn từ một run (mục 19.4)", nhưng mục 19.4 nói về runtime; luật báo cáo chính nằm ở mục 20.7 và ADR-007 mục 5.
- **McNemar của E3 với baseline khác.** Protocol mục 13.5 và 20.7 ghi McNemar "engine với từng baseline (E2, E3)". Ở E3, bản này chỉ kiểm định engine với `base-manual-auto` (họ `e3-engine-vs-manual`); với SimpleRCA, BARO và các điều kiện E3 khác chỉ báo delta so với `rq4-full` và số cặp bất đồng (mô tả), để họ Holm không phình khi chỉ có 16 run.
- **Thủ tục và config ablation nằm trong thư mục freeze.** `final-analysis.sh` và 4 config E5 được thêm sau `analysis_code_commit`, trong `aiops-platform/experiments/freeze/` (đường dẫn được phép của PR freeze). Thủ tục chỉ gọi lệnh `aiops-training` có sẵn tại `analysis_code_commit`; config E5 chỉ đổi khối `ablation` của `rca-engine-dev-v1.json`. Cả hai được ghim sha256 trong freeze manifest.

## 12. Thay đổi sau `frozen_at`

Theo protocol mục 6.3, 6.4: không đổi giả thuyết, họ Holm, phép kiểm, config hay tập run sau `frozen_at`. Lỗi cài đặt rõ ràng: ghi lỗi và run bị ảnh hưởng, bump version, không ghi đè artifact cũ, chạy lại toàn bộ phần bị ảnh hưởng theo cùng luật, báo như sai lệch so với bản đăng ký này. Thay đổi bắt buộc ghi thành `final-test-preregistration-v2` kèm lý do.
