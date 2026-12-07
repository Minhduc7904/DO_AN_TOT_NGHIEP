# Kết quả RCA trên artifact đầy đủ và chi phí chẩn đoán trên test v1

> **Task:** `task-03_report-rca-main-table-and-diagnosis-cost` (tuần 20), [card](../plan/weekly/week-20_2026-12-13_to_2026-12-19/task-03_report-rca-main-table-and-diagnosis-cost.md).
>
> **Trạng thái:** viết ngày 07/12/2026 từ evaluation artifact đã freeze ở [`aiops-platform/training/evaluations/final-test-v1/`](../../../aiops-platform/training/evaluations/final-test-v1/README.md), sinh trên checkout của merge commit freeze `599f9a0`. Không chạy lại `evaluate-rca` hay `compare-rca`; không đổi họ kiểm định.
>
> **Tài liệu liên quan:**
> - [Bản đăng ký trước](final-test-preregistration-v1.md): mục 1.3, 2.2 (E2), 2.4 (E4), 3, 6, 7, 11.
> - [Sanity check](final-test-sanity-check-v1.md) mục 6 (ngày log trùng).
> - Báo cáo phát hiện của cùng tập test: [final-test-detection-report-v1](final-test-detection-report-v1.md).
> - Kết quả đã công bố: [rca-engine-validation-report-v1](rca-engine-validation-report-v1.md), [rca-baseline-validation-report-v1](rca-baseline-validation-report-v1.md), [rca-mvp-pilot-report-v1](rca-mvp-pilot-report-v1.md).
>
> **Bảng:** mọi bảng chép nguyên văn từ output của script task-01 (`final-test-v1/report/out/tables/`), nằm giữa marker `<!-- table:… -->`. `render.py check` dựng lại bảng từ artifact và so với tài liệu này (mục 9).

## 0. Đọc nhanh

- **Mẫu số:** tập run RCA gồm 16 fault run (C2, C3, C4, C6 × lần lặp 2–5), không run nào bị loại. Mọi phương pháp có incident matched và ranking ở cả 16 run (`rca_coverage` 1, không `insufficient_evidence`).
- **Họ `e2-main` (m = 4), Top-1 end-to-end:**
  - Engine so với SimpleRCA và BARO: **đạt** (b = 9, c = 0, p Holm 0,0156 ở cả hai).
  - Engine so với ngưỡng tĩnh và Max anomaly: **không đủ bằng chứng để kết luận khác biệt** (b = 4, c = 0, p Holm 0,2500). 4 cặp bất đồng nằm dưới mức tối thiểu 8 của họ (bản đăng ký mục 3).
- **Top-1 end-to-end:**
  - Engine 16/16 và `base-manual-auto` 16/16.
  - Ngưỡng tĩnh, Max anomaly, Earliest anomaly, Graph-aware simple 12/16, cả bốn chỉ trượt ở C3.
  - SimpleRCA 7/16 và BARO 7/16.
  - Mốc xếp hạng hằng 4/16, mốc random 0/16.
- **Phần mô tả:** engine so với `base-manual-auto` có b = c = 0, chênh lệch MRR 0,000. Không có cặp bất đồng nào, nên không có dữ liệu để phân biệt hai phương pháp. Câu này không có nghĩa là "ngang" hay "tương đương" (bản đăng ký mục 2.2).
- **E4 (chỉ mô tả):**
  - `base-manual-auto` mở 3–5 artifact và kết luận đúng từ artifact thứ 3 ở cả 16 run.
  - Engine trả sẵn 5 evidence ở hạng 1 trong C2, C4, C6 và 2–3 evidence ở C3.
  - Không báo thời gian đo trong artifact, vì đo lúc máy bận; đây là sai lệch so với bản đăng ký mục 2.4 (mục 5.3).
- **Giống mẫu đã biết:** test lặp lại mẫu của validation và demo M4: engine chỉ khác bốn baseline dựa trên điểm bất thường ở C3. Ở validation, engine và `base-manual-auto` đúng C3 nhờ cùng luật quy bằng chứng về chủ sở hữu (công bố trước điểm 9). Trên test cả hai đúng C3 ở mọi run, nhưng cơ chế chưa được kiểm.
  - **Bổ sung sau error analysis tuần 21** (phân tích khám phá; [error analysis C3](final-test-error-analysis-c3-v1.md) mục 2, [findings](final-test-findings-v1.md) F1): phát lại 4 run C3 cho thấy đúng cơ chế của validation.
- **Giới hạn chính** (mục 6):
  - 16 fault run không độc lập (công bố trước điểm 14), nên p và CI có thể lạc quan hơn thực tế.
  - Engine phát triển trên cùng bốn case; nền tải test chung một số ngày log với dữ liệu phát triển, chưa có trong công bố trước.
  - CI rộng 0 ở nhiều phương pháp là suy biến của bootstrap, không phải độ chính xác.

## 1. Dữ liệu và mẫu số

- **Tập run RCA:** 16 fault slot của `dataset-v1` có `eligible` và `trace_variants` = `full` (bản đăng ký mục 1.1; `sanity/rca-runs.txt`). Không slot nào bị loại.
  - Slot `test-c2-normal-mixed-r4` dùng run thay. Run gốc bị ngắt trước khi fault bật; lý do ở báo cáo phát hiện mục 1.
  - Mọi phương pháp chạy trên cùng detection artifact `fused` của điều kiện `rq4-full`.
- **Đơn vị:** end-to-end trên mọi eligible fault run (protocol mục 18.6). Không có incident matched, không có output hoặc `insufficient_evidence` thì tính là miss, reciprocal rank 0.
  - Trên test, mọi phương pháp có output ở cả 16 run. Vì vậy conditional trùng end-to-end (bảng `e2-conditional`, mục 2.3).

<!-- table:rca-denominators -->
**RCA: mẫu số và độ phủ (rq4-full)**

| Phương pháp | Run | Fault run | Bị loại | Loại theo lý do | Eligible | Matched | Có output | insufficient_evidence | Thiếu output | Chỉ diagnostic | Diagnostic theo lý do | Version |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RCA engine | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | rca-engine-dev.v1#rca-engine:511102e3c526; rca-evaluation.v1; service-candidates.v1 |
| Ngưỡng tĩnh | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | rca-baselines.v1#static-threshold:8c76d8eb2699; rca-evaluation.v1; service-candidates.v1 |
| Max anomaly | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | rca-baselines.v1#max-anomaly:8c76d8eb2699; rca-evaluation.v1; service-candidates.v1 |
| SimpleRCA | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | simplerca.v1#simplerca:4415fbb61ad9; rca-evaluation.v1; service-candidates.v1 |
| BARO | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | baro.v1#baro:3b0945ed1045; rca-evaluation.v1; service-candidates.v1 |
| base-manual-auto | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | base-manual-auto.v1#base-manual-auto:1e28c5650586; rca-evaluation.v1; service-candidates.v1 |
| Earliest anomaly | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | rca-baselines.v1#earliest-anomaly:8c76d8eb2699; rca-evaluation.v1; service-candidates.v1 |
| Graph-aware simple | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | rca-baselines.v1#graph-aware-simple:fee3b836b734; rca-evaluation.v1; service-candidates.v1 |

- Theo lý do ghi `lý do (số run): tên run`. Version ghi config phương pháp; config đánh giá; tập ứng viên.
- Nguồn: rca/rq4-full/<phương pháp>.json: `summary.n_runs`, `summary.n_fault_runs`, `summary.excluded_count`, `summary.excluded_by_reason`, `summary.coverage`, `summary.diagnostic_only_by_reason`, `model.config_ref`, `evaluation_config_version`, `candidate_set_version`
<!-- /table:rca-denominators -->

<!-- table:rca-run-set -->
**RCA: tập run và mẫu số phía phát hiện theo điều kiện (detection artifact của tập run RCA)**

| Điều kiện | Slot | Run eligible | Loại theo lý do | Run bị thay | K | R theo case |
| --- | --- | --- | --- | --- | --- | --- |
| rq4-full | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-trace-keep50 | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-trace-keep10 | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-log-no-trace-id | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-drop-m | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-drop-t | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| rq4-drop-l | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |
| e5-detector-robust-z | 16 | 16 | không | không | 4 | C2 4; C3 4; C4 4; C6 4 |

- Nguồn: Tập run: sanity/rca-runs.txt (16 run, phải trùng `runs[].run_id` của rca-engine.json mọi điều kiện và của detection.json); rca/<điều kiện>/detection.json: `summary.n_slots`, `summary.eligible_run_ids`, `summary.excluded_by_reason`, `summary.replaced_runs`, `summary.K`, `summary.R`
<!-- /table:rca-run-set -->

Bảng `rca-run-set` có cả các điều kiện E3 và E5 vì chúng dùng chung tập run; kết quả của chúng ở báo cáo task-04.

## 2. E2: bảng chính RCA

### 2.1. Họ `e2-main` (kết quả đăng ký)

Engine so với từng baseline của họ, ghép cặp theo run: McNemar exact hai phía trên Top-1 end-to-end, Holm trong họ, bootstrap ghép cặp CI 95% của chênh lệch reciprocal rank (bản đăng ký mục 1.3, 2.2).

<!-- table:e2-main -->
**E2 (đăng ký): họ `e2-main`, m = 4 — RCA engine so với từng baseline, Top-1 end-to-end**

| Baseline | Cặp | b (engine đúng, baseline sai) | c (baseline đúng, engine sai) | p McNemar | p Holm | Chênh lệch MRR (engine − baseline) | Kết luận |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ngưỡng tĩnh | 16 | 4 | 0 | 0,1250 | 0,2500 | +0,225 [+0,225; +0,225] | không đủ bằng chứng để kết luận khác biệt |
| Max anomaly | 16 | 4 | 0 | 0,1250 | 0,2500 | +0,156 [+0,135; +0,167] | không đủ bằng chứng để kết luận khác biệt |
| SimpleRCA | 16 | 9 | 0 | 0,0039 | 0,0156 | +0,442 [+0,288; +0,563] | đạt |
| BARO | 16 | 9 | 0 | 0,0039 | 0,0156 | +0,429 [+0,305; +0,545] | đạt |

- Đạt khi p Holm < 0,05 và b > c (bản đăng ký mục 1.3). McNemar exact hai phía.
- Mức tối thiểu: 8 cặp bất đồng cùng chiều (bản đăng ký mục 3).
- Nguồn: compare/e2-main.json: `comparisons.rq4-full-<baseline>` (`primary_only_top1`, `other_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `mrr_difference`)
<!-- /table:e2-main -->

- **SimpleRCA và BARO: đạt.** p Holm 0,0156 < 0,05 và b = 9 > c = 0.
  - Chênh lệch MRR (engine − baseline): +0,442 [+0,288; +0,563] với SimpleRCA, +0,429 [+0,305; +0,545] với BARO.
- **Ngưỡng tĩnh và Max anomaly: không đủ bằng chứng để kết luận khác biệt.**
  - b = 4, c = 0, p 0,1250, p Holm 0,2500. Engine không sai ở run nào mà hai baseline này đúng.
  - Chênh lệch MRR +0,225 [+0,225; +0,225] với ngưỡng tĩnh, +0,156 [+0,135; +0,167] với Max anomaly.
  - Bốn cặp bất đồng đều là 4 run C3. Họ có m = 4 nên cần ít nhất 8 cặp bất đồng cùng chiều mới có thể đạt (bản đăng ký mục 3).
  - Bản đăng ký mục 2.2 đã nêu trước tình huống này: nếu test lặp lại mẫu validation, số cặp bất đồng tối đa là 4.
- **p ≥ 0,05 không có nghĩa engine ngang ngưỡng tĩnh hay Max anomaly** (bản đăng ký mục 6). Nó chỉ nói 16 run này không đủ để kết luận.
- **SimpleRCA lệch mặc định** (protocol mục 15.2.1; công bố trước điểm 12): SimpleRCA dùng `k_sigma` 2 thay cho mặc định 3, chọn trên validation vì đưa C6 từ hạng 3 lên hạng 1 (Top-1 3/4 so với 2/4; rca-baseline-validation-report-v1 mục 3). Trên test, SimpleRCA trượt C6 ở cả 4 run.

### 2.2. Top-1, Top-3, MRR của mọi phương pháp và mốc

<!-- table:e2-methods -->
**E2: RCA end-to-end trên mọi eligible fault run (rq4-full; CI 95% bootstrap)**

| Phương pháp | n | Top-1 đúng | Top-1 | Top-3 | MRR | rca_coverage | insufficient_evidence | Owner-level Top-1 (conditional, phụ) | Owner-level Top-3 (conditional, phụ) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RCA engine | 16 | 16/16 | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 | 0 | 16/16 | 16/16 |
| Ngưỡng tĩnh | 16 | 12/16 | 0,750 [0,750; 0,750] | 0,750 [0,750; 0,750] | 0,775 [0,775; 0,775] | 1,000 | 0 | 16/16 | 16/16 |
| Max anomaly | 16 | 12/16 | 0,750 [0,750; 0,750] | 1,000 [1,000; 1,000] | 0,844 [0,833; 0,865] | 1,000 | 0 | 16/16 | 16/16 |
| SimpleRCA | 16 | 7/16 | 0,438 [0,312; 0,625] | 0,625 [0,438; 0,812] | 0,558 [0,437; 0,712] | 1,000 | 0 | 9/16 | 14/16 |
| BARO | 16 | 7/16 | 0,438 [0,312; 0,625] | 0,625 [0,438; 0,750] | 0,571 [0,455; 0,695] | 1,000 | 0 | 10/16 | 12/16 |
| base-manual-auto | 16 | 16/16 | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 | 0 | 16/16 | 16/16 |
| Earliest anomaly | 16 | 12/16 | 0,750 [0,750; 0,750] | 0,750 [0,750; 0,750] | 0,775 [0,775; 0,775] | 1,000 | 0 | 16/16 | 16/16 |
| Graph-aware simple | 16 | 12/16 | 0,750 [0,750; 0,750] | 1,000 [1,000; 1,000] | 0,833 [0,833; 0,833] | 1,000 | 0 | 16/16 | 16/16 |
| Random (mốc) | 16 | 0/16 | 0,000 | 0,250 | 0,228 | 1,000 | 0 | — | — |
| Xếp hạng hằng (mốc) | 16 | 4/16 | 0,250 | 0,750 | 0,486 | 1,000 | 0 | — | — |
| Random (kỳ vọng giải tích) | — | — | 0,100 | 0,300 | 0,293 | — | — | — | — |

- End-to-end: không có incident matched, không có output hoặc insufficient_evidence là miss, reciprocal rank 0 (protocol mục 18.6).
- Owner-level là diagnostic phụ, không thuộc giả thuyết nào (bản đăng ký mục 9); mẫu số là run conditional (incident matched có ranking), không phải mọi eligible fault run.
- Nguồn: rca/rq4-full/<phương pháp>.json: `summary.end_to_end`, `statistics.variant.end_to_end`, `summary.coverage`, `summary.owner_level`; mốc: `references` của `rca-engine.json`
<!-- /table:e2-methods -->

![E2: Top-1 end-to-end theo phương pháp, CI 95%](../../../aiops-platform/training/evaluations/final-test-v1/report/out/figures/e2-top1.svg)

![E2: MRR end-to-end theo phương pháp, CI 95%](../../../aiops-platform/training/evaluations/final-test-v1/report/out/figures/e2-mrr.svg)

- **CI có độ rộng 0 là suy biến, không phải chính xác tuyệt đối.**
  - Bootstrap của `rca-evaluation.v1` lấy mẫu lại có hoàn lại theo run trong từng case (`stats.bootstrap_mean_ci`), giữ nguyên số run mỗi case.
  - Nếu giá trị theo run (hit Top-1, reciprocal rank, hoặc chênh lệch reciprocal rank) giống nhau ở cả 4 run của mọi case, mọi mẫu lại cho cùng một trung bình và CI chỉ còn một điểm. Ví dụ: MRR của ngưỡng tĩnh rộng 0 vì C3 luôn ở hạng 10; MRR của Max anomaly có CI [0,833; 0,865] vì hạng ở C3 đổi giữa 2 và 3.
  - Vì tầng là case, CI không phản ánh biến thiên giữa các case. CI rộng 0 chỉ mô tả 16 run này; nó không nói phương pháp sẽ đúng y như vậy trên run khác. Chênh lệch MRR có độ rộng 0 ở mục 2.1 cũng vì lý do đó.
- **Mốc:** xếp hạng hằng đạt 4/16 (đúng cả 4 run C6); random thực 0/16, MRR 0,228, so với kỳ vọng giải tích 0,100 / 0,300 / 0,293.
  - Mọi phương pháp, kể cả SimpleRCA và BARO, có Top-1 và MRR trên cả hai mốc.
- **Owner-level** (diagnostic phụ, không thuộc giả thuyết nào):
  - Engine, `base-manual-auto` và bốn baseline dựa trên điểm bất thường đạt 16/16.
  - SimpleRCA đạt 9/16, BARO 10/16.
  - Ở C3, bốn baseline dựa trên điểm bất thường xếp `ai-worker` đầu ở cả 4 run. `ai-worker` có cùng owner với service gốc `ai`, nên Top-1 owner-level đúng dù Top-1 service sai (nguồn: `rca/rq4-full/<phương pháp>.json`, `runs[].candidate_ranking[0]`, `.owner_level_top1_hit`).

### 2.3. Theo case và conditional

<!-- table:e2-per-case -->
**E2 theo case: Top-1 đúng / n và MRR end-to-end (rq4-full)**

| Phương pháp | C2: Top-1 / MRR | C3: Top-1 / MRR | C4: Top-1 / MRR | C6: Top-1 / MRR |
| --- | --- | --- | --- | --- |
| RCA engine | 4/4; 1,000 | 4/4; 1,000 | 4/4; 1,000 | 4/4; 1,000 |
| Ngưỡng tĩnh | 4/4; 1,000 | 0/4; 0,100 | 4/4; 1,000 | 4/4; 1,000 |
| Max anomaly | 4/4; 1,000 | 0/4; 0,375 | 4/4; 1,000 | 4/4; 1,000 |
| SimpleRCA | 4/4; 1,000 | 1/4; 0,355 | 2/4; 0,586 | 0/4; 0,292 |
| BARO | 4/4; 1,000 | 2/4; 0,633 | 1/4; 0,528 | 0/4; 0,123 |
| base-manual-auto | 4/4; 1,000 | 4/4; 1,000 | 4/4; 1,000 | 4/4; 1,000 |
| Earliest anomaly | 4/4; 1,000 | 0/4; 0,100 | 4/4; 1,000 | 4/4; 1,000 |
| Graph-aware simple | 4/4; 1,000 | 0/4; 0,333 | 4/4; 1,000 | 4/4; 1,000 |
| Random (mốc) | 0/4; 0,252 | 0/4; 0,123 | 0/4; 0,306 | 0/4; 0,230 |
| Xếp hạng hằng (mốc) | 0/4; 0,500 | 0/4; 0,111 | 0/4; 0,333 | 4/4; 1,000 |

- Không có CI theo case trong artifact.
- Nguồn: rca/rq4-full/<phương pháp>.json: `summary.per_case.<case>.end_to_end`; mốc: `references.<mốc>.per_case.<case>.end_to_end` của `rca-engine.json`
<!-- /table:e2-per-case -->

<!-- table:e2-conditional -->
**E2: RCA conditional (chỉ run có incident matched và output; rq4-full)**

| Phương pháp | n conditional | Top-1 | Top-3 | MRR | Average Rank |
| --- | --- | --- | --- | --- | --- |
| RCA engine | 16 | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,00 |
| Ngưỡng tĩnh | 16 | 0,750 [0,750; 0,750] | 0,750 [0,750; 0,750] | 0,775 [0,775; 0,775] | 3,25 |
| Max anomaly | 16 | 0,750 [0,750; 0,750] | 1,000 [1,000; 1,000] | 0,844 [0,833; 0,865] | 1,44 |
| SimpleRCA | 16 | 0,438 [0,312; 0,625] | 0,625 [0,438; 0,812] | 0,558 [0,437; 0,712] | 3,50 |
| BARO | 16 | 0,438 [0,312; 0,625] | 0,625 [0,438; 0,750] | 0,571 [0,455; 0,695] | 3,81 |
| base-manual-auto | 16 | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,00 |
| Earliest anomaly | 16 | 0,750 [0,750; 0,750] | 0,750 [0,750; 0,750] | 0,775 [0,775; 0,775] | 3,25 |
| Graph-aware simple | 16 | 0,750 [0,750; 0,750] | 1,000 [1,000; 1,000] | 0,833 [0,833; 0,833] | 1,50 |

- Chỉ số chính là end-to-end; conditional báo kèm (protocol mục 20.3).
- Nguồn: rca/rq4-full/<phương pháp>.json: `summary.conditional`, `statistics.variant.conditional`
<!-- /table:e2-conditional -->

- **C2:** mọi phương pháp đúng 4/4.
- **C3:** engine và `base-manual-auto` đúng 4/4.
  - Ngưỡng tĩnh và Earliest anomaly xếp `ai` hạng 10; Max anomaly hạng 2–3; Graph-aware simple hạng 3.
  - SimpleRCA đúng 1/4, BARO 2/4.
- **C4:** sáu phương pháp đúng 4/4; SimpleRCA 2/4, BARO 1/4.
- **C6:** sáu phương pháp đúng 4/4; SimpleRCA và BARO 0/4. Mốc hằng cũng đúng 4/4 ở C6.
- Nguyên nhân từng lần trượt thuộc error analysis tuần 21.
  - Bổ sung sau error analysis tuần 21: [findings](final-test-findings-v1.md) mục 5.2.

### 2.4. Phần mô tả: `base-manual-auto`, Earliest anomaly, Graph-aware simple

Không có hướng kỳ vọng, không kiểm định. p mà lệnh `compare-rca` in vào artifact không dùng cho kết luận nào (bản đăng ký mục 2.2).

<!-- table:e2-descriptive -->
**E2 (mô tả): RCA engine so với base-manual-auto, Earliest anomaly, Graph-aware simple**

| Phương pháp | Cặp | b (engine đúng, phía kia sai) | c (phía kia đúng, engine sai) | Chênh lệch MRR (engine − phía kia) |
| --- | --- | --- | --- | --- |
| base-manual-auto | 16 | 0 | 0 | 0,000 [0,000; 0,000] |
| Earliest anomaly | 16 | 4 | 0 | +0,225 [+0,225; +0,225] |
| Graph-aware simple | 16 | 4 | 0 | +0,167 [+0,167; +0,167] |

- Không có hướng kỳ vọng, không kiểm định; p trong artifact không dùng cho kết luận (bản đăng ký mục 2.2).
- Nguồn: compare/e2-descriptive.json: `comparisons.rq4-full-<phương pháp>`
<!-- /table:e2-descriptive -->

- **`base-manual-auto`:** b = c = 0. Hai phương pháp đúng Top-1 ở đúng cùng 16 run, chênh lệch MRR 0,000 [0,000; 0,000].
  - Không có cặp bất đồng nào nên McNemar không có thông tin. Câu được dùng là "không đủ bằng chứng để kết luận khác biệt"; không viết "ngang", "tương đương" hay "bằng".
  - Vai trò so sánh có hướng giữa engine và `base-manual-auto` nằm ở E3 (task-04), khi quan sát bị suy giảm.
- **Earliest anomaly, Graph-aware simple:** b = 4, c = 0, cả bốn đều ở C3. Chênh lệch MRR +0,225 và +0,167.

## 3. Độ ổn định giữa lần lặp (mô tả)

Mô tả theo plan v0.4 tuần 20; không thuộc giả thuyết đăng ký, không kiểm định. Lần lặp 2–4 khác nhau chỉ ở seed; lần lặp 5 ở cao điểm `healthy-spike` (công bố trước điểm 14).

<!-- table:rca-per-run -->
**RCA theo run (rq4-full): ✓/✗ Top-1 end-to-end, kèm hạng của service gốc**

| Slot | Case | Lần lặp | Cao điểm | RCA engine | Ngưỡng tĩnh | Max anomaly | SimpleRCA | BARO | base-manual-auto | Earliest anomaly | Graph-aware simple |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | C2 | 2 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c2-normal-mixed-r3 | C2 | 3 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c2-normal-mixed-r4 | C2 | 4 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c2-healthy-spike-r5 | C2 | 5 | có | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c3-normal-mixed-r2 | C3 | 2 | không | ✓ 1 | ✗ 10 | ✗ 3 | ✗ 6 | ✓ 1 | ✓ 1 | ✗ 10 | ✗ 3 |
| test-c3-normal-mixed-r3 | C3 | 3 | không | ✓ 1 | ✗ 10 | ✗ 3 | ✗ 7 | ✓ 1 | ✓ 1 | ✗ 10 | ✗ 3 |
| test-c3-normal-mixed-r4 | C3 | 4 | không | ✓ 1 | ✗ 10 | ✗ 2 | ✓ 1 | ✗ 3 | ✓ 1 | ✗ 10 | ✗ 3 |
| test-c3-healthy-spike-r5 | C3 | 5 | có | ✓ 1 | ✗ 10 | ✗ 3 | ✗ 9 | ✗ 5 | ✓ 1 | ✗ 10 | ✗ 3 |
| test-c4-normal-mixed-r2 | C4 | 2 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 9 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c4-normal-mixed-r3 | C4 | 3 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 5 | ✗ 2 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c4-normal-mixed-r4 | C4 | 4 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 7 | ✗ 2 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c4-healthy-spike-r5 | C4 | 5 | có | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c6-normal-mixed-r2 | C6 | 2 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 3 | ✗ 8 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c6-normal-mixed-r3 | C6 | 3 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 3 | ✗ 7 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c6-normal-mixed-r4 | C6 | 4 | không | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 3 | ✗ 9 | ✓ 1 | ✓ 1 | ✓ 1 |
| test-c6-healthy-spike-r5 | C6 | 5 | có | ✓ 1 | ✓ 1 | ✓ 1 | ✗ 6 | ✗ 9 | ✓ 1 | ✓ 1 | ✓ 1 |

- Hạng `—`: không có ranking đánh giá được (miss end-to-end).
- Lần lặp 2–4 cùng kế hoạch phiên và lịch fault, chỉ khác seed; lần lặp 5 ở cao điểm healthy-spike (công bố trước điểm 14). Mô tả theo plan v0.4 tuần 20.
- Nguồn: rca/rq4-full/<phương pháp>.json: `runs[].end_to_end_top1_hit`, `runs[].predicted_rank`
<!-- /table:rca-per-run -->

- **Kết quả không đổi giữa các lần lặp:**
  - Engine và `base-manual-auto` đúng ở cả 16 run, ở mọi lần lặp kể cả cao điểm.
  - Ngưỡng tĩnh, Max anomaly, Earliest anomaly, Graph-aware simple đúng ở mọi run C2, C4, C6 và trượt ở mọi run C3. Hạng của `ai` ở C3 gần như không đổi (10 ở ngưỡng tĩnh và Earliest anomaly; 2–3 ở Max anomaly; 3 ở Graph-aware simple).
- **Kết quả đổi giữa các lần lặp:**
  - SimpleRCA đúng C3 chỉ ở lần lặp 4, C4 ở lần lặp 2 và 5.
  - BARO đúng C3 ở lần lặp 2, 3, và C4 chỉ ở lần lặp 5.
  - Cả hai trượt C6 ở mọi lần lặp.
  - Ở C3 (cả hai phương pháp) và C4 (SimpleRCA), kết quả đổi giữa lần lặp 2–4, vốn chỉ khác seed. BARO ở C4 chỉ đúng ở lần lặp 5 (cao điểm, khác kế hoạch). Ở C2 và C6, kết quả của cả hai ổn định.
  - Vì vậy với SimpleRCA và BARO, kết quả của một run đơn lẻ ở C3, C4 có thể khác run khác của cùng case.

## 4. Đặt cạnh kết quả đã công bố

Chỉ để đặt cạnh (công bố trước điểm 7, 8); không đổi cách đọc kết quả test theo đó.

| Phương pháp | Validation (4 run) | Demo M4 (4 run) | Test (16 run) |
| --- | --- | --- | --- |
| RCA engine | 4/4 | 4/4 | 16/16 |
| `base-manual-auto` | 4/4 | 4/4 | 16/16 |
| Max anomaly, Graph-aware simple | 3/4 (trượt C3) | 3/4 (trượt C3) | 12/16 (trượt mọi run C3) |
| Earliest anomaly, ngưỡng tĩnh | 3/4 (trượt C3) | 3/4 (trượt C3) | 12/16 (trượt mọi run C3) |
| SimpleRCA | 3/4 (trượt C3) | 2/4 | 7/16 |
| BARO | 2/4 | 1/4 | 7/16 |

Nguồn: rca-engine-validation-report-v1 mục 0; rca-baseline-validation-report-v1 mục 2; rca-mvp-pilot-report-v1 mục 4. Bảng này viết tay từ các báo cáo đó, không do script sinh.

- **Giống:**
  - Engine đúng mọi run, cùng mẫu với `base-manual-auto`.
  - Bốn baseline dựa trên điểm bất thường chỉ trượt ở C3, và xếp `ai-worker` đầu như ở validation.
- **Khác, chỉ ở SimpleRCA và BARO:**
  - SimpleRCA trượt C6 ở cả 4 run; validation đúng C6, demo M4 cũng trượt C6.
  - BARO đúng C4 chỉ 1/4 run; validation đúng C4, demo M4 cũng trượt C4.
  - BARO đúng C3 ở 2/4 run (lần lặp 2, 3), trong khi validation và demo M4 đều trượt C3.
  - Kết quả của hai phương pháp này đổi giữa các lần lặp (mục 3); validation và demo chỉ có 1 run mỗi case.
- **C3 không phải bằng chứng năng lực riêng của engine** (công bố trước điểm 9).
  - Ở validation, engine và `base-manual-auto` đúng C3 nhờ cùng luật quy bằng chứng dependency về chủ sở hữu, từ một tín hiệu duy nhất ở `ai-worker`.
  - Trên test, cả hai đúng C3 ở mọi run, còn bốn baseline không dùng luật đó thì xếp `ai-worker` đầu.
  - Nếu cơ chế giống validation thì 4 cặp bất đồng của engine với ngưỡng tĩnh và Max anomaly đến từ luật quy về chủ sở hữu. Artifact đánh giá chỉ cho thấy ứng viên xếp đầu, chưa cho thấy evidence nào đưa `ai` lên hạng 1; kiểm trên test thuộc error analysis tuần 21.
  - **Bổ sung sau error analysis tuần 21** (phân tích khám phá; [error analysis C3](final-test-error-analysis-c3-v1.md) mục 2): cơ chế giống validation, nên 4 cặp bất đồng này đến từ luật quy về chủ sở hữu ([findings](final-test-findings-v1.md) F1, L9).
- **Engine được phát triển trên pilot cùng bốn case** (công bố trước điểm 8). Một số luật được đặt sau khi thấy kết quả baseline trên validation, gồm luật sinh từ pilot C3.
- **Hai giới hạn khi đặt cạnh:**
  - Validation và demo chỉ có 1 run mỗi case (công bố trước điểm 6).
  - Validation export trace bằng v1, test bằng `tempo-export.v2`, và cả 16 fault run test giữ trace đầy đủ (công bố trước điểm 3). Engine và `base-manual-auto` đều dùng trace, nên so với validation là so giữa hai cách export.

## 5. E4: chi phí chẩn đoán (chỉ mô tả)

Bản đăng ký mục 2.4: không đặt hướng kiểm định, không quy đổi thành thời gian của người.

### 5.1. `base-manual-auto`: số artifact mở

<!-- table:e4-manual-cost -->
**E4: số artifact base-manual-auto mở tới khi kết luận, theo case — trung vị (min–max)**

| Điều kiện | Case | Run có chi phí | Không có chi phí | Kết luận đúng | Kết luận sai | Artifact tới kết luận (đúng) | Artifact tới kết luận (sai) | Đúng ở artifact thứ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-full | C2 | 4 | 0 | 4 | 0 | 5,0 (5–5) | — | 3,0 (3–3) |
| rq4-full | C3 | 4 | 0 | 4 | 0 | 4,0 (3–5) | — | 3,0 (3–3) |
| rq4-full | C4 | 4 | 0 | 4 | 0 | 4,5 (4–5) | — | 3,0 (3–3) |
| rq4-full | C6 | 4 | 0 | 4 | 0 | 5,0 (5–5) | — | 3,0 (3–3) |
| rq4-trace-keep10 | C2 | 4 | 0 | 4 | 0 | 5,0 (5–5) | — | 3,0 (3–3) |
| rq4-trace-keep10 | C3 | 4 | 0 | 0 | 4 | — | 2,0 (2–2) | — |
| rq4-trace-keep10 | C4 | 3 | 1 | 3 | 0 | 2,0 (2–2) | — | 2,0 (2–2) |
| rq4-trace-keep10 | C6 | 4 | 0 | 4 | 0 | 5,0 (5–5) | — | 3,0 (3–3) |
| rq4-drop-t | C2 | 4 | 0 | 4 | 0 | 2,0 (2–2) | — | 2,0 (2–2) |
| rq4-drop-t | C3 | 4 | 0 | 0 | 4 | — | 2,0 (2–2) | — |
| rq4-drop-t | C4 | 3 | 1 | 3 | 0 | 2,0 (2–2) | — | 2,0 (2–2) |
| rq4-drop-t | C6 | 4 | 0 | 3 | 1 | 2,0 (2–2) | 2,0 (2–2) | 2,0 (2–2) |

- Không báo `t_base_seconds_*`: thời gian trong artifact đo lúc máy bận (README final-test-v1); thời gian E4 lấy từ benchmark task-05 tuần 20.
- Chỉ mô tả, không kiểm định (bản đăng ký mục 2.4).
- Không có chi phí: fault run không bị loại nhưng thiếu output, không có incident matched hoặc diagnostic_only (`summarize_cost` của harness RCA).
- Nguồn: rca/<điều kiện>/base-manual-auto.json: `summary.diagnosis_cost.<case>` (`runs`, `runs_without_cost`, `correct_runs`, `incorrect_runs`, `artifacts_to_conclusion_correct`, `artifacts_to_conclusion_incorrect`, `correct_at_artifact`)
<!-- /table:e4-manual-cost -->

- **Artifact đầy đủ (`rq4-full`):**
  - `base-manual-auto` kết luận đúng ở cả 16 run, sau 3–5 artifact (`N_total`; trung vị 5,0 ở C2, C6; 4,0 ở C3; 4,5 ở C4).
  - Ở mọi run, kết luận đúng có từ artifact thứ 3. Ở validation, artifact thứ 3 là trace đầu tiên được mở sau hai panel dashboard (rca-baseline-validation-report-v1 mục 4); trên test, `N_metric_query` cũng bằng 2 ở mọi run.
  - `N_log_query` bằng 0 ở mọi run (bảng `e4-per-run`).
- **Hai điều kiện E3 (`rq4-trace-keep10`, `rq4-drop-t`), chỉ để đặt cạnh E3:**
  - Ở C3, `base-manual-auto` kết luận sai ở cả 4 run, sau 2 artifact.
  - Ở C4, 1 run không có chi phí. Run `test-c4-normal-mixed-r2` không có incident matched ở hai điều kiện này (`rca/<điều kiện>/base-manual-auto.json`, `runs[].matched_incident_id`).
  - Ở `rq4-drop-t`, C6 có 1 run kết luận sai.
  - Các run còn lại kết luận đúng, sau 5 artifact ở C2 và C6 của `rq4-trace-keep10`, sau 2 artifact ở các ô khác.
  - Kết quả E3 và phần phát hiện của các điều kiện này ở báo cáo task-04.

### 5.2. Engine: số evidence trả sẵn ở hạng 1

<!-- table:e4-engine-evidence -->
**E4: số evidence engine trả sẵn ở hạng 1 (incident matched) theo case, trung vị (min–max)**

| Case | Run eligible | Engine đúng Top-1 | Engine sai Top-1 | Không có ranking | Không có incident matched | Không eligible |
| --- | --- | --- | --- | --- | --- | --- |
| C2 | 4 | 4 run: 5,0 (5–5) | 0 run: — | 0 | 0 | 0 |
| C3 | 4 | 4 run: 2,0 (2–3) | 0 run: — | 0 | 0 | 0 |
| C4 | 4 | 4 run: 5,0 (5–5) | 0 run: — | 0 | 0 | 0 |
| C6 | 4 | 4 run: 5,0 (5–5) | 0 run: — | 0 | 0 | 0 |

- Đếm `ranking[0].evidence`, không dùng `evidence_count` của artifact (bản đăng ký mục 11). Không báo `T_engine_seconds` (đo lúc máy bận).
- Không có ranking: incident matched nhưng engine trả insufficient_evidence hoặc không có output (script E4 ghi 0 evidence); tách riêng, không tính vào đúng/sai.
- Nguồn: compare/e4-engine.json: `runs[].evidence_top1`, `.incident_id`, `not_counted`; kết quả: rca/rq4-full/rca-engine.json `runs[].end_to_end_top1_hit`, `.ranking_produced`, `.verdict`
<!-- /table:e4-engine-evidence -->

<!-- table:e4-per-run -->
**E4 theo run (rq4-full): artifact base-manual-auto mở và evidence engine trả sẵn**

| Slot | N_trace | N_metric_query | N_log_query | N_total | base-manual-auto đúng | Đúng ở artifact thứ | Evidence engine (hạng 1) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c2-normal-mixed-r3 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c2-normal-mixed-r4 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c2-healthy-spike-r5 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c3-normal-mixed-r2 | 1 | 2 | 0 | 3 | ✓ | 3 | 3 |
| test-c3-normal-mixed-r3 | 2 | 2 | 0 | 4 | ✓ | 3 | 2 |
| test-c3-normal-mixed-r4 | 3 | 2 | 0 | 5 | ✓ | 3 | 2 |
| test-c3-healthy-spike-r5 | 2 | 2 | 0 | 4 | ✓ | 3 | 2 |
| test-c4-normal-mixed-r2 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c4-normal-mixed-r3 | 2 | 2 | 0 | 4 | ✓ | 3 | 5 |
| test-c4-normal-mixed-r4 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c4-healthy-spike-r5 | 2 | 2 | 0 | 4 | ✓ | 3 | 5 |
| test-c6-normal-mixed-r2 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c6-normal-mixed-r3 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c6-normal-mixed-r4 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |
| test-c6-healthy-spike-r5 | 3 | 2 | 0 | 5 | ✓ | 3 | 5 |

- Run engine không trả ranking ghi lý do thay cho số (script E4 ghi 0 evidence cho các run này; bảng `e4-engine-evidence` cũng tách riêng).
- Nguồn: rca/rq4-full/base-manual-auto.json: `runs[].diagnosis_cost`; compare/e4-engine.json: `runs[].evidence_top1`, `.incident_id`; rca/rq4-full/rca-engine.json: `runs[].ranking_produced`, `.verdict`
<!-- /table:e4-per-run -->

- Engine có incident matched và ranking ở cả 16 run, đúng Top-1 ở cả 16. Vì vậy không có run "sai", "không có ranking" hay "không matched" để báo riêng.
- `ranking[0].evidence` có 5 phần tử ở mọi run C2, C4, C6. Ở C3 là 3 phần tử ở lần lặp 2 và 2 phần tử ở lần lặp 3–5. Số này đếm theo protocol mục 15.4, không dùng `evidence_count` của artifact (tổng evidence của mọi entry; bản đăng ký mục 11).
- **Đặt cạnh, không quy đổi:** `base-manual-auto` mở 3–5 artifact theo thứ tự cố định tới khi kết luận. Engine trả 2–5 evidence đã gắn sẵn với ứng viên hạng 1.
  - Hai con số đếm hai thứ khác nhau: artifact phải mở, và bằng chứng đi kèm kết luận.
  - Không suy ra người dùng engine cần ít thao tác hơn bao nhiêu (bản đăng ký mục 2.4).

### 5.3. Thời gian: sai lệch so với bản đăng ký mục 2.4

- Bản đăng ký mục 2.4 định báo `T_engine` và `T_base` (count, mean, median, min, max) từ artifact.
- Hai số này được đo lúc máy đang chạy việc khác, có lúc chấm độ thực chạy song song (sanity check mục 2; README `final-test-v1`). Vì vậy báo cáo này **không báo** `T_engine_seconds` của `compare/e4-engine.json` và `T_base_seconds`, `t_base_seconds_*` của `diagnosis_cost`.
- Thời gian của E4 thay bằng số đo trên máy rảnh của task-05 tuần 20, ghi trong báo cáo runtime `docs/processed/architecture/final-test-runtime-report-v1.md` (task-05 viết). Đây là sai lệch về nguồn số đo, không đổi định nghĩa: vẫn báo count, mean, median, min, max và không quy đổi thành thời gian của người.

## 6. Giới hạn

- **Ngày log trùng với dữ liệu phát triển** (sanity check mục 6, hậu kiểm 04/12/2026):
  - Engine được phát triển trên các run pilot phát lại kế hoạch `moodle-normal-mixed-k4-v1` (công bố trước điểm 8). Demo M4 (mục 4) cũng phát lại kế hoạch này.
  - Kế hoạch `normal-mixed` test nhóm 1, dùng ở 12/16 fault run (lần lặp 2–4), chung ngày 30 và 43 với kế hoạch đó. Phiên đầu tiên của run pilot C2 và của `test-c6-normal-mixed-r2` cùng là `user195#13@d30`.
  - 4 fault run cao điểm dùng kế hoạch `healthy-spike` test, chung ngày 40 với kế hoạch của run pilot cao điểm. Bản đăng ký mục 7 điểm 10 chỉ ghi ngày 40 ở góc export trace.
  - Seed, `run_id`, thời điểm chạy khác nhau, nhưng case và lịch fault mặc định có thể trùng (C2 `normal-mixed` ở cả pilot lẫn test).
  - Mức ảnh hưởng tới kết quả RCA chưa đo được.
  - Phần trùng của nhóm 1 **không có** trong 15 điểm công bố trước: đây là sai lệch phát hiện sau khi đã có output, trước khi đọc kết quả E1–E5.
- **Engine phát triển trên cùng bốn case** (công bố trước điểm 8): pilot dùng C2, C3, C4, C6, và một số luật được đặt sau khi thấy kết quả baseline trên validation. Test kiểm khả năng lặp lại trên run mới của đúng bốn case này, không kiểm khả năng tổng quát sang case khác.
- **C3 dựa vào một tín hiệu ở validation** (công bố trước điểm 9): ở validation, engine và `base-manual-auto` đúng C3 nhờ cùng luật quy về chủ sở hữu. Trên test cả hai đúng C3 ở mọi run, cơ chế chưa kiểm (mục 4).
  - Bổ sung sau error analysis tuần 21: đã kiểm bằng phát lại, cùng cơ chế ([findings](final-test-findings-v1.md) F1, L9).
- **Lệch mặc định của SimpleRCA** (công bố trước điểm 12): `k_sigma` 2, chọn trên validation (mục 2.1).
- **Fault run không độc lập** (công bố trước điểm 14):
  - 12 fault run `normal-mixed` chung kế hoạch và lịch fault, chỉ khác seed.
  - 4 fault run cao điểm chung kế hoạch và seed 3004; C2 và C4 trùng cả lịch.
  - McNemar và bootstrap theo run giả định các run độc lập, nên p và CI có thể lạc quan hơn thực tế. Kết quả đạt của SimpleRCA và BARO đọc trên đúng tập kế hoạch này, không suy rộng theo ngày log.
- **Mẫu nhỏ:** với 16 cặp, họ `e2-main` chỉ phát hiện được khác biệt lớn (ít nhất 8 cặp bất đồng cùng chiều; bản đăng ký mục 3).
- **CI suy biến** khi phương pháp đúng hoặc trượt đồng loạt trong từng case (mục 2.2).

## 7. Trả lời RQ6, phần khoanh vùng và chi phí

RQ6 phần khoanh vùng hỏi engine khoanh vùng service gốc so với các baseline thế nào, và chi phí chẩn đoán ra sao (plan v0.4 tuần 20, phần A). Số liệu ở bảng `e2-main`, `e2-methods`, `e2-per-case`, `e4-manual-cost`, `e4-engine-evidence` và hai hình ở mục 2.2.

- **Trên artifact đầy đủ, engine đúng Top-1 ở 16/16 fault run test.**
  - So với SimpleRCA và BARO, giả thuyết `e2-main` đạt (b = 9, c = 0, p Holm 0,0156).
  - So với ngưỡng tĩnh và Max anomaly, không đủ bằng chứng để kết luận khác biệt. Engine chỉ khác hai baseline này ở 4 run C3, dưới mức tối thiểu 8 cặp của họ.
- **Engine và `base-manual-auto` đúng ở đúng cùng 16 run,** nên artifact đầy đủ không có dữ liệu để phân biệt hai phương pháp. Câu hỏi đó chuyển sang E3 (task-04).
- **Chi phí, chỉ mô tả:** `base-manual-auto` mở 3–5 artifact, kết luận đúng từ artifact thứ 3. Engine trả 2–5 evidence ở hạng 1. Thời gian đo trên máy rảnh ở báo cáo runtime của task-05.
- **Đọc kết quả cùng giới hạn ở mục 6:** engine phát triển trên cùng bốn case; ở validation, C3 đúng nhờ một luật quy về chủ sở hữu mà `base-manual-auto` cũng dùng, còn trên test cơ chế chưa kiểm; 16 run không độc lập; ngày log trùng dữ liệu phát triển.
  - Bổ sung sau error analysis tuần 21: trên test, C3 cũng đúng nhờ luật đó ([findings](final-test-findings-v1.md) F1).

## 8. Phần khám phá

Không có. Thông tin ứng viên xếp đầu ở C3 (mục 2.2, 4) đọc từ `runs[].candidate_ranking[0]` của chính artifact RCA để giải thích bảng đăng ký, không phải phép phân tích mới.

## 9. Tái lập

```bash
cd aiops-platform/training/evaluations/final-test-v1/report
uv run --project ../../.. python render.py build    # sinh lại out/ từ artifact
uv run --project ../../.. python render.py check ../../../../../docs/processed/architecture/final-test-rca-report-v1.md
```

`check` thoát 0 khi mọi khối bảng trong tài liệu khớp bảng dựng lại từ artifact. Phần văn bản không được `check` kiểm:
- bảng đặt cạnh validation và demo ở mục 4 (viết tay từ các báo cáo đã công bố);
- ứng viên xếp đầu ở C3 và owner-level theo run (`runs[].candidate_ranking[0]`, `.owner_level_top1_hit`);
- run không có chi phí ở mục 5.1 (`runs[].matched_incident_id` của artifact E3).
