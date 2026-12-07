# Robustness (E3) và ablation (E5) trên test v1

> **Task:** `task-04_report-robustness-and-ablation` (tuần 20), [card](../plan/weekly/week-20_2026-12-13_to_2026-12-19/task-04_report-robustness-and-ablation.md).
>
> **Trạng thái:** viết ngày 07/12/2026 từ evaluation artifact đã freeze ở [`aiops-platform/training/evaluations/final-test-v1/`](../../../aiops-platform/training/evaluations/final-test-v1/README.md), sinh trên checkout của merge commit freeze `599f9a0`. Có một phần chạy bù ngoài thủ tục đã freeze: 4 lần `compare-rca` cho các điều kiện E3 ngoài họ giả thuyết (mục 1.2).
>
> **Tài liệu liên quan:**
> - [Bản đăng ký trước](final-test-preregistration-v1.md): mục 1.3, 2.3 (E3), 2.5 (E5), 3, 6, 7, 10, 11.
> - [Sanity check](final-test-sanity-check-v1.md) mục 6 (ngày log trùng).
> - Mốc `rq4-full` và chi phí E4: [final-test-rca-report-v1](final-test-rca-report-v1.md). Phát hiện của detector: [final-test-detection-report-v1](final-test-detection-report-v1.md).
>
> **Bảng:** mọi bảng chép nguyên văn từ output của script task-01 (`final-test-v1/report/out/tables/`), nằm giữa marker `<!-- table:… -->`. `render.py check` dựng lại bảng từ artifact và so với tài liệu này (mục 9).

## 0. Đọc nhanh

- **E3, giả thuyết chính (họ `e3-engine-vs-manual`, m = 2):** ở cả `rq4-trace-keep10` và `rq4-drop-t`, engine so với `base-manual-auto` có b = 1, c = 0, p Holm 1,0000: **không đủ bằng chứng để kết luận khác biệt**. Cần ít nhất 7 cặp bất đồng cùng chiều (bản đăng ký mục 2.3).
- **Suy giảm làm cả hai phương pháp trượt gần như ở cùng các run:**
  - ở C3, engine xếp `ai` hạng 2, `base-manual-auto` hạng 4;
  - ở `test-c4-normal-mixed-r2`, detector không ra incident matched, nên mọi phương pháp miss.
- **Top-1 của engine theo điều kiện** (mốc `rq4-full` 1,000): `keep50` 1,000; `keep10` 0,750; `log-no-trace-id` 1,000; `drop-m` 0,188; `drop-t` 0,688; `drop-l` 0,938. `rq4-drop-m` làm detector chỉ còn phát hiện 5/16 fault run.
- **E5 (họ `e5-ablation`, m = 5):** không biến thể nào đạt.
  - `e5-evidence-m` và `e5-no-graph`: cùng trượt 4 run C3 (b = 4, c = 0, p Holm 0,6250), không đủ bằng chứng để kết luận khác biệt.
  - `e5-evidence-mt`, `e5-no-temporal`, `e5-detector-robust-z`: không đổi run nào (b = c = 0).
- **RQ1–RQ4:** cả bốn câu trả lời đều là "không đủ bằng chứng" theo luật của bản đăng ký. Số đo mô tả cho thấy phần giảm lớn nhất ở điều kiện mất metric (`rq4-drop-m`), đi cùng việc detector không ra incident (mục 3.1, 3.2, 8).
- **Giới hạn chính** (mục 6): 16 run không độc lập; engine phát triển trên cùng bốn case; output E3 trên pilot C2 đã xem trước khi đăng ký; ngày log trùng dữ liệu phát triển.

## 1. Dữ liệu, mẫu số và phần chạy bù

### 1.1. Mẫu số

- Mọi điều kiện E3 và E5 chấm trên cùng tập run RCA: 16 fault run, không run nào bị loại (bảng `rca-run-set` của báo cáo task-03).
- Mỗi điều kiện E3 có detection artifact `fused` riêng, chạy trên telemetry đã suy giảm. Các ablation `rca_config` của E5 dùng lại detection artifact của `rq4-full`; `e5-detector-robust-z` có detection artifact robust z riêng.
- Biến thể có quality `fail` vẫn được chấm thành miss, không loại khỏi mẫu số (bản đăng ký mục 1.3). Cột "Trạng thái biến thể" của các bảng delta ghi số run theo trạng thái: `ranked`, `no_matched_incident`, `insufficient_evidence`.

### 1.2. Phần thủ tục bỏ sót (sai lệch)

- Bản đăng ký mục 2.3 yêu cầu báo b, c và CI chênh lệch MRR của engine so với `base-manual-auto` ở cả 4 điều kiện E3 ngoài họ giả thuyết.
- `final-analysis.sh` đã freeze không gọi `compare-rca` cho 4 điều kiện này. Theo quyết định của overview tuần 20, task-04 chạy bù đúng 4 lần gọi `compare-rca` trên checkout freeze `599f9a0`, mỗi điều kiện một lần.
  - Đầu vào là evaluation artifact đã có, trùng từng byte bản đã commit.
  - Lệnh, config và sha256 ghi ở [`compare/e3-remaining/README.md`](../../../aiops-platform/training/evaluations/final-test-v1/compare/e3-remaining/README.md).
- Đây là **sai lệch so với thủ tục đã freeze**. p và p Holm trong 4 file đó chỉ là mô tả, không vào bảng nào.

## 2. E3: giả thuyết chính (đăng ký)

Engine so với `base-manual-auto` ở hai điều kiện của giả thuyết: McNemar exact hai phía trên Top-1 end-to-end ghép cặp theo run, Holm với m = 2, bootstrap ghép cặp CI 95% của chênh lệch reciprocal rank (bản đăng ký mục 2.3).

<!-- table:e3-family -->
**E3 (đăng ký, giả thuyết chính): họ `e3-engine-vs-manual`, m = 2 — RCA engine so với base-manual-auto, Top-1 end-to-end**

| Điều kiện | Cặp | b (engine đúng, manual sai) | c (manual đúng, engine sai) | p McNemar | p Holm | Chênh lệch MRR (engine − manual) | Kết luận |
| --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-trace-keep10 | 16 | 1 | 0 | 1,0000 | 1,0000 | +0,094 [+0,062; +0,156] | không đủ bằng chứng để kết luận khác biệt |
| rq4-drop-t | 16 | 1 | 0 | 1,0000 | 1,0000 | +0,094 [+0,062; +0,156] | không đủ bằng chứng để kết luận khác biệt |

- Đạt khi p Holm < 0,05 và b > c (bản đăng ký mục 1.3). McNemar exact hai phía.
- Mức tối thiểu: 7 cặp bất đồng cùng chiều (bản đăng ký mục 2.3).
- Nguồn: compare/e3-family.json: `hypotheses.<id>` (`primary_only_top1`, `other_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `mrr_difference`)
<!-- /table:e3-family -->

- **Cả hai giả thuyết: không đủ bằng chứng để kết luận khác biệt.** b = 1, c = 0, p 1,0000, p Holm 1,0000. Mức tối thiểu là 7 cặp bất đồng cùng chiều; ở đây chỉ có 1.
- **Cặp bất đồng duy nhất** (đọc từ `runs[].end_to_end_top1_hit`, `.predicted_rank` của `rca/<điều kiện>/{rca-engine,base-manual-auto}.json`):
  - `rq4-trace-keep10`: `test-c3-normal-mixed-r2`, engine hạng 1, `base-manual-auto` hạng 4.
  - `rq4-drop-t`: `test-c6-healthy-spike-r5`, engine hạng 1, `base-manual-auto` hạng 2.
- **Các run cả hai cùng trượt:**
  - `rq4-trace-keep10`: C3 lần lặp 3–5 (engine hạng 2, `base-manual-auto` hạng 4) và `test-c4-normal-mixed-r2`.
  - `rq4-drop-t`: cả 4 run C3 (engine hạng 2, `base-manual-auto` hạng 4) và `test-c4-normal-mixed-r2`.
  - Ở `test-c4-normal-mixed-r2`, detector `fused` của điều kiện không ra incident matched (mục 3.2), nên mọi phương pháp miss.
- **Chênh lệch MRR** (engine − `base-manual-auto`) là +0,094 [+0,062; +0,156] ở cả hai điều kiện. Nó đến từ cặp bất đồng và từ các run C3 cùng trượt, nơi engine xếp `ai` hạng 2 còn `base-manual-auto` xếp hạng 4. Chênh lệch này không thuộc tiêu chí "đạt", chỉ là chỉ số kèm.
- **p ≥ 0,05 không có nghĩa hai phương pháp chịu suy giảm như nhau** (bản đăng ký mục 6).
- **Số artifact `base-manual-auto` mở** ở hai điều kiện này: báo cáo task-03 mục 5.1.

## 3. E3: phần mô tả

### 3.1. Delta so với `rq4-full` của bốn phương pháp

`compare-variants` với họ `e3-telemetry` (m = 6). p và p Holm là mô tả, không dùng cho kết luận (bản đăng ký mục 2.3). Delta = biến thể − `rq4-full`.

<!-- table:e3-deltas-rca-engine -->
**E3 (mô tả): RCA engine, biến thể − rq4-full (Top-1/Top-3/MRR end-to-end, CI 95% bootstrap ghép cặp)**

| Điều kiện | Cặp | Top-1 (mốc → biến thể) | ΔTop-1 | ΔTop-3 | ΔMRR | b (mốc đúng, biến thể sai) | c (biến thể đúng, mốc sai) | p (mô tả) | p Holm (mô tả) | Trạng thái biến thể |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-trace-keep50 | 16 | 1,000 → 1,000 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-trace-keep10 | 16 | 1,000 → 0,750 | −0,250 [−0,375; −0,125] | −0,062 [−0,188; 0,000] | −0,156 [−0,281; −0,062] | 4 | 0 | 0,1250 | 0,5000 | no_matched_incident 1; ranked 15 |
| rq4-log-no-trace-id | 16 | 1,000 → 1,000 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-drop-m | 16 | 1,000 → 0,188 | −0,812 [−0,938; −0,625] | −0,688 [−0,750; −0,562] | −0,750 [−0,844; −0,625] | 13 | 0 | 0,0002 | 0,0015 | no_matched_incident 11; ranked 5 |
| rq4-drop-t | 16 | 1,000 → 0,688 | −0,312 [−0,438; −0,250] | −0,062 [−0,188; 0,000] | −0,188 [−0,312; −0,125] | 5 | 0 | 0,0625 | 0,3125 | no_matched_incident 1; ranked 15 |
| rq4-drop-l | 16 | 1,000 → 0,938 | −0,062 [−0,188; 0,000] | −0,062 [−0,188; 0,000] | −0,062 [−0,188; 0,000] | 1 | 0 | 1,0000 | 1,0000 | no_matched_incident 1; ranked 15 |

- Họ `e3-telemetry` (m = 6) chỉ mô tả: p không dùng cho kết luận (bản đăng ký mục 2.3). Delta âm là giảm khi suy giảm.
- Nguồn: compare/e3-variants-rca-engine.json: `conditions.<điều kiện>` (`reference`, `variant`, `delta_ci`, `reference_only_top1`, `variant_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `variant_status_counts`)
<!-- /table:e3-deltas-rca-engine -->

<!-- table:e3-deltas-base-manual-auto -->
**E3 (mô tả): base-manual-auto, biến thể − rq4-full (Top-1/Top-3/MRR end-to-end, CI 95% bootstrap ghép cặp)**

| Điều kiện | Cặp | Top-1 (mốc → biến thể) | ΔTop-1 | ΔTop-3 | ΔMRR | b (mốc đúng, biến thể sai) | c (biến thể đúng, mốc sai) | p (mô tả) | p Holm (mô tả) | Trạng thái biến thể |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-trace-keep50 | 16 | 1,000 → 0,938 | −0,062 [−0,188; 0,000] | −0,062 [−0,188; 0,000] | −0,047 [−0,141; 0,000] | 1 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-trace-keep10 | 16 | 1,000 → 0,688 | −0,312 [−0,438; −0,250] | −0,312 [−0,438; −0,250] | −0,250 [−0,375; −0,188] | 5 | 0 | 0,0625 | 0,2500 | no_matched_incident 1; ranked 15 |
| rq4-log-no-trace-id | 16 | 1,000 → 1,000 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-drop-m | 16 | 1,000 → 0,312 | −0,688 [−0,750; −0,562] | −0,688 [−0,750; −0,562] | −0,688 [−0,750; −0,562] | 11 | 0 | 0,0010 | 0,0059 | no_matched_incident 11; ranked 5 |
| rq4-drop-t | 16 | 1,000 → 0,625 | −0,375 [−0,562; −0,250] | −0,312 [−0,438; −0,250] | −0,281 [−0,406; −0,188] | 6 | 0 | 0,0312 | 0,1562 | no_matched_incident 1; ranked 15 |
| rq4-drop-l | 16 | 1,000 → 0,938 | −0,062 [−0,188; 0,000] | −0,062 [−0,188; 0,000] | −0,062 [−0,188; 0,000] | 1 | 0 | 1,0000 | 1,0000 | no_matched_incident 1; ranked 15 |

- Họ `e3-telemetry` (m = 6) chỉ mô tả: p không dùng cho kết luận (bản đăng ký mục 2.3). Delta âm là giảm khi suy giảm.
- Nguồn: compare/e3-variants-base-manual-auto.json: `conditions.<điều kiện>` (`reference`, `variant`, `delta_ci`, `reference_only_top1`, `variant_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `variant_status_counts`)
<!-- /table:e3-deltas-base-manual-auto -->

<!-- table:e3-deltas-simplerca -->
**E3 (mô tả): SimpleRCA, biến thể − rq4-full (Top-1/Top-3/MRR end-to-end, CI 95% bootstrap ghép cặp)**

| Điều kiện | Cặp | Top-1 (mốc → biến thể) | ΔTop-1 | ΔTop-3 | ΔMRR | b (mốc đúng, biến thể sai) | c (biến thể đúng, mốc sai) | p (mô tả) | p Holm (mô tả) | Trạng thái biến thể |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-trace-keep50 | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-trace-keep10 | 16 | 0,438 → 0,312 | −0,125 [−0,312; 0,000] | −0,125 [−0,312; 0,000] | −0,115 [−0,281; 0,000] | 2 | 0 | 0,5000 | 1,0000 | no_matched_incident 1; ranked 15 |
| rq4-log-no-trace-id | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-drop-m | 16 | 0,438 → 0,188 | −0,250 [−0,500; 0,000] | −0,312 [−0,500; −0,062] | −0,308 [−0,487; −0,126] | 6 | 2 | 0,2891 | 1,0000 | no_matched_incident 11; ranked 5 |
| rq4-drop-t | 16 | 0,438 → 0,312 | −0,125 [−0,312; 0,000] | −0,125 [−0,312; 0,000] | −0,113 [−0,279; +0,004] | 2 | 0 | 0,5000 | 1,0000 | no_matched_incident 1; ranked 15 |
| rq4-drop-l | 16 | 0,438 → 0,312 | −0,125 [−0,312; 0,000] | −0,125 [−0,312; 0,000] | −0,110 [−0,275; +0,006] | 2 | 0 | 0,5000 | 1,0000 | no_matched_incident 1; ranked 15 |

- Họ `e3-telemetry` (m = 6) chỉ mô tả: p không dùng cho kết luận (bản đăng ký mục 2.3). Delta âm là giảm khi suy giảm.
- Nguồn: compare/e3-variants-simplerca.json: `conditions.<điều kiện>` (`reference`, `variant`, `delta_ci`, `reference_only_top1`, `variant_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `variant_status_counts`)
<!-- /table:e3-deltas-simplerca -->

<!-- table:e3-deltas-baro -->
**E3 (mô tả): BARO, biến thể − rq4-full (Top-1/Top-3/MRR end-to-end, CI 95% bootstrap ghép cặp)**

| Điều kiện | Cặp | Top-1 (mốc → biến thể) | ΔTop-1 | ΔTop-3 | ΔMRR | b (mốc đúng, biến thể sai) | c (biến thể đúng, mốc sai) | p (mô tả) | p Holm (mô tả) | Trạng thái biến thể |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-trace-keep50 | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-trace-keep10 | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | +0,003 [−0,014; +0,024] | 0 | 0 | 1,0000 | 1,0000 | no_matched_incident 1; ranked 15 |
| rq4-log-no-trace-id | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | ranked 16 |
| rq4-drop-m | 16 | 0,438 → 0,000 | −0,438 [−0,625; −0,312] | −0,625 [−0,750; −0,438] | −0,571 [−0,695; −0,455] | 7 | 0 | 0,0156 | 0,0938 | insufficient_evidence 5; no_matched_incident 11 |
| rq4-drop-t | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | −0,007 [−0,031; +0,021] | 0 | 0 | 1,0000 | 1,0000 | no_matched_incident 1; ranked 15 |
| rq4-drop-l | 16 | 0,438 → 0,438 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | −0,008 [−0,032; +0,019] | 0 | 0 | 1,0000 | 1,0000 | no_matched_incident 1; ranked 15 |

- Họ `e3-telemetry` (m = 6) chỉ mô tả: p không dùng cho kết luận (bản đăng ký mục 2.3). Delta âm là giảm khi suy giảm.
- Nguồn: compare/e3-variants-baro.json: `conditions.<điều kiện>` (`reference`, `variant`, `delta_ci`, `reference_only_top1`, `variant_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `variant_status_counts`)
<!-- /table:e3-deltas-baro -->

![E3: ΔTop-1 theo điều kiện, CI 95%](../../../aiops-platform/training/evaluations/final-test-v1/report/out/figures/e3-delta-top1.svg)

![E3: ΔMRR theo điều kiện, CI 95%](../../../aiops-platform/training/evaluations/final-test-v1/report/out/figures/e3-delta-mrr.svg)

- **`rq4-trace-keep50` và `rq4-log-no-trace-id`:** engine, SimpleRCA và BARO không đổi Top-1. `base-manual-auto` mất 1 run ở `keep50` (`test-c3-normal-mixed-r2`, hạng 4) và không đổi ở `log-no-trace-id`.
- **`rq4-trace-keep10`:** engine mất 4 run (C3 lần lặp 3–5, C4 r2), `base-manual-auto` mất 5 (cả 4 run C3, C4 r2), SimpleRCA mất 2. BARO không đổi Top-1.
- **`rq4-drop-t`:** engine mất 5 run (cả 4 run C3, C4 r2), `base-manual-auto` mất 6 (thêm `test-c6-healthy-spike-r5`), SimpleRCA mất 2. BARO không đổi Top-1.
- **`rq4-drop-l`:** engine và `base-manual-auto` chỉ mất `test-c4-normal-mixed-r2`, run mà detector không ra incident matched. SimpleRCA mất 2, BARO không đổi Top-1.
- **`rq4-drop-m`:** mọi phương pháp giảm mạnh nhất.
  - Detector chỉ ra incident matched ở 5/16 fault run (`test-c2-healthy-spike-r5` và 4 run C6). 11 run còn lại là miss với mọi phương pháp.
  - Engine đúng 3/16 (mất thêm `test-c6-normal-mixed-r2` và `test-c6-healthy-spike-r5`, hạng 2). `base-manual-auto` đúng 5/16.
  - BARO 0/16: 5 run có incident đều `insufficient_evidence`, vì BARO chỉ dùng metric.
  - SimpleRCA có b = 6, c = 2: nó đúng ở 2 run mà mốc trượt.
- **BARO chỉ đổi Top-1 ở `rq4-drop-m`**, đúng giới hạn đã biết (bản đăng ký mục 2.3). Ở các điều kiện khác, MRR của nó lệch dưới 0,01.

### 3.2. Phát hiện theo điều kiện

<!-- table:e3-e5-detection -->
**Phát hiện theo điều kiện trên tập run RCA (fused; e5-detector-robust-z: robust z)**

| Điều kiện | Fault run | TP | FP | FN | Recall (Δ) | Precision (Δ) | F1 (Δ) | Độ trễ trung bình, giây (Δ) | Độ trễ trung vị, giây (Δ) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-full | 16 | 16 | 2 | 0 | 1,000 (0,000) | 0,889 (0,000) | 0,941 (0,000) | 146,6 (0,0) | 81,8 (0,0) |
| rq4-trace-keep50 | 16 | 16 | 2 | 0 | 1,000 (0,000) | 0,889 (0,000) | 0,941 (0,000) | 146,6 (0,0) | 81,8 (0,0) |
| rq4-trace-keep10 | 16 | 15 | 5 | 1 | 0,938 (−0,062) | 0,750 (−0,139) | 0,833 (−0,108) | 148,4 (+1,8) | 81,6 (−0,3) |
| rq4-log-no-trace-id | 16 | 16 | 2 | 0 | 1,000 (0,000) | 0,889 (0,000) | 0,941 (0,000) | 146,6 (0,0) | 81,8 (0,0) |
| rq4-drop-m | 16 | 5 | 0 | 11 | 0,312 (−0,688) | 1,000 (+0,111) | 0,476 (−0,465) | 68,7 (−77,9) | 67,4 (−14,4) |
| rq4-drop-t | 16 | 15 | 7 | 1 | 0,938 (−0,062) | 0,682 (−0,207) | 0,789 (−0,152) | 148,4 (+1,8) | 81,6 (−0,3) |
| rq4-drop-l | 16 | 15 | 7 | 1 | 0,938 (−0,062) | 0,682 (−0,207) | 0,789 (−0,152) | 149,4 (+2,8) | 81,6 (−0,3) |
| e5-detector-robust-z | 16 | 16 | 2 | 0 | 1,000 (0,000) | 0,889 (0,000) | 0,941 (0,000) | 146,6 (0,0) | 81,8 (0,0) |

- Mô tả (bản đăng ký mục 2.3 dòng Kèm, mục 2.5 dòng Chỉ mô tả).
- Nguồn: rca/<điều kiện>/detection.json: `summary.pooled`, `summary.detection_delay`; Δ = điều kiện − rq4-full
<!-- /table:e3-e5-detection -->

- `rq4-trace-keep50` và `rq4-log-no-trace-id` cho detection trùng `rq4-full`.
- `rq4-trace-keep10`, `rq4-drop-t`, `rq4-drop-l`: 15/16 fault run, FN là `test-c4-normal-mixed-r2`; FP tăng từ 2 lên 5 (`keep10`) hoặc 7 (`drop-t`, `drop-l`).
- `rq4-drop-m`: 5/16 fault run, recall 0,312. Mất metric đi cùng việc `fused` không ra incident ở 11/16 run. Bản đăng ký mục 7 điểm 1 đã nêu điều tương tự trên pilot C2; dry-run pilot ghi phát hiện phụ thuộc metric là hệ quả của `detector-e1.v1` ([`evaluations/e3-pilot-dryrun-v1`](../../../aiops-platform/training/evaluations/e3-pilot-dryrun-v1/README.md)).
- `e5-detector-robust-z` cho detection trùng `fused` ở mọi chỉ số. Báo cáo phát hiện mục 2.3 cũng ghi robust z và `fused` có độ trễ trùng nhau ở cả 16 run.

### 3.3. Engine so với `base-manual-auto` ở 4 điều kiện còn lại

Mô tả, không kiểm định. CI lấy từ phần chạy bù ở mục 1.2.

<!-- table:e3-remaining -->
**E3 (mô tả): RCA engine so với base-manual-auto ở 4 điều kiện còn lại**

| Điều kiện | Cặp | b (engine đúng, manual sai) | c (manual đúng, engine sai) | Chênh lệch MRR (engine − manual) |
| --- | --- | --- | --- | --- |
| rq4-trace-keep50 | 16 | 1 | 0 | +0,047 [0,000; +0,141] |
| rq4-log-no-trace-id | 16 | 0 | 0 | 0,000 [0,000; 0,000] |
| rq4-drop-m | 16 | 0 | 2 | −0,062 [−0,125; 0,000] |
| rq4-drop-l | 16 | 0 | 0 | 0,000 [0,000; 0,000] |

- Không kiểm định (bản đăng ký mục 2.3). CI lấy từ `compare-rca` của code đã freeze chạy riêng vì `final-analysis.sh` không gọi cho các điều kiện này (sai lệch so với thủ tục; overview tuần 20). Chưa chạy thì ghi `chưa có`.
- Nguồn: Cặp, b, c: đếm từ `runs[].end_to_end_top1_hit` của rca/<điều kiện>/rca-engine.json và base-manual-auto.json; CI: compare/e3-remaining/<điều kiện>.json (`comparisons.<điều kiện>-base-manual-auto.mrr_difference`)
<!-- /table:e3-remaining -->

- `rq4-trace-keep50`: b = 1 (`test-c3-normal-mixed-r2`), c = 0, chênh lệch MRR +0,047 [0,000; +0,141].
- `rq4-log-no-trace-id`, `rq4-drop-l`: b = c = 0; hai phương pháp đúng ở đúng cùng các run.
- `rq4-drop-m`: b = 0, c = 2 (hai run C6 nêu ở mục 3.1), chênh lệch MRR −0,062 [−0,125; 0,000].

### 3.4. Theo case

<!-- table:e3-e5-per-case -->
**E3, E5 theo case: ΔTop-1 / ΔMRR (biến thể − mốc), số cặp**

| Phương pháp | Điều kiện | C2 | C3 | C4 | C6 |
| --- | --- | --- | --- | --- | --- |
| RCA engine | rq4-trace-keep50 | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| RCA engine | rq4-trace-keep10 | 0,000 / 0,000 (n 4) | −0,750 / −0,375 (n 4) | −0,250 / −0,250 (n 4) | 0,000 / 0,000 (n 4) |
| RCA engine | rq4-log-no-trace-id | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| RCA engine | rq4-drop-m | −0,750 / −0,750 (n 4) | −1,000 / −1,000 (n 4) | −1,000 / −1,000 (n 4) | −0,500 / −0,250 (n 4) |
| RCA engine | rq4-drop-t | 0,000 / 0,000 (n 4) | −1,000 / −0,500 (n 4) | −0,250 / −0,250 (n 4) | 0,000 / 0,000 (n 4) |
| RCA engine | rq4-drop-l | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | −0,250 / −0,250 (n 4) | 0,000 / 0,000 (n 4) |
| base-manual-auto | rq4-trace-keep50 | 0,000 / 0,000 (n 4) | −0,250 / −0,188 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| base-manual-auto | rq4-trace-keep10 | 0,000 / 0,000 (n 4) | −1,000 / −0,750 (n 4) | −0,250 / −0,250 (n 4) | 0,000 / 0,000 (n 4) |
| base-manual-auto | rq4-log-no-trace-id | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| base-manual-auto | rq4-drop-m | −0,750 / −0,750 (n 4) | −1,000 / −1,000 (n 4) | −1,000 / −1,000 (n 4) | 0,000 / 0,000 (n 4) |
| base-manual-auto | rq4-drop-t | 0,000 / 0,000 (n 4) | −1,000 / −0,750 (n 4) | −0,250 / −0,250 (n 4) | −0,250 / −0,125 (n 4) |
| base-manual-auto | rq4-drop-l | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | −0,250 / −0,250 (n 4) | 0,000 / 0,000 (n 4) |
| SimpleRCA | rq4-trace-keep50 | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| SimpleRCA | rq4-trace-keep10 | 0,000 / 0,000 (n 4) | −0,250 / −0,208 (n 4) | −0,250 / −0,250 (n 4) | 0,000 / 0,000 (n 4) |
| SimpleRCA | rq4-log-no-trace-id | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| SimpleRCA | rq4-drop-m | −0,750 / −0,750 (n 4) | −0,250 / −0,355 (n 4) | −0,500 / −0,586 (n 4) | +0,500 / +0,458 (n 4) |
| SimpleRCA | rq4-drop-t | 0,000 / 0,000 (n 4) | −0,250 / −0,200 (n 4) | −0,250 / −0,250 (n 4) | 0,000 / 0,000 (n 4) |
| SimpleRCA | rq4-drop-l | 0,000 / 0,000 (n 4) | −0,250 / −0,200 (n 4) | −0,250 / −0,250 (n 4) | 0,000 / +0,008 (n 4) |
| BARO | rq4-trace-keep50 | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| BARO | rq4-trace-keep10 | 0,000 / 0,000 (n 4) | 0,000 / +0,042 (n 4) | 0,000 / −0,028 (n 4) | 0,000 / 0,000 (n 4) |
| BARO | rq4-log-no-trace-id | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| BARO | rq4-drop-m | −1,000 / −1,000 (n 4) | −0,500 / −0,633 (n 4) | −0,250 / −0,528 (n 4) | 0,000 / −0,123 (n 4) |
| BARO | rq4-drop-t | 0,000 / 0,000 (n 4) | 0,000 / +0,042 (n 4) | 0,000 / −0,069 (n 4) | 0,000 / 0,000 (n 4) |
| BARO | rq4-drop-l | 0,000 / 0,000 (n 4) | 0,000 / +0,042 (n 4) | 0,000 / −0,069 (n 4) | 0,000 / −0,003 (n 4) |
| RCA engine | e5-evidence-m | 0,000 / 0,000 (n 4) | −1,000 / −0,500 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| RCA engine | e5-evidence-mt | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| RCA engine | e5-no-graph | 0,000 / 0,000 (n 4) | −1,000 / −0,500 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| RCA engine | e5-no-temporal | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |
| RCA engine | e5-detector-robust-z | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) | 0,000 / 0,000 (n 4) |

- Mô tả, không có CI theo case.
- Nguồn: compare/e3-variants-<phương pháp>.json, compare/e5.json: `conditions.<điều kiện>.per_case.<case>` (`n_pairs`, `delta_top1`, `delta_mrr`)
<!-- /table:e3-e5-per-case -->

- Ở `keep10` và `drop-t`, mọi thay đổi Top-1 của engine nằm ở C3 và một run C4; `base-manual-auto` thêm một run C6 ở `drop-t`. Ở `drop-l`, cả hai chỉ đổi ở một run C4. Ở `drop-m`, thay đổi có ở cả bốn case, chủ yếu do detector không ra incident.
- Không có CI theo case; bảng chỉ để định vị thay đổi.

## 4. E5: ablation (đăng ký)

Bản engine đầy đủ (mốc `rq4-full`) so với từng ablation: McNemar exact hai phía, Holm với m = 5, bootstrap ghép cặp CI 95% của delta (bản đăng ký mục 2.5). b = `reference_only_top1` (mốc đúng, ablation sai).

<!-- table:e5-family -->
**E5 (đăng ký): họ `e5-ablation`, m = 5 — bản engine đầy đủ so với từng ablation**

| Biến thể | Cặp | Top-1 (mốc → biến thể) | ΔTop-1 | ΔTop-3 | ΔMRR | b (mốc đúng, biến thể sai) | c (biến thể đúng, mốc sai) | p McNemar | p Holm | rca_coverage (mốc → biến thể) | Average Rank conditional (mốc → biến thể) | Kết luận |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| e5-evidence-m | 16 | 1,000 → 0,750 | −0,250 [−0,250; −0,250] | 0,000 [0,000; 0,000] | −0,125 [−0,125; −0,125] | 4 | 0 | 0,1250 | 0,6250 | 1,000 → 1,000 | 1,00 → 1,25 | không đủ bằng chứng để kết luận khác biệt |
| e5-evidence-mt | 16 | 1,000 → 1,000 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | 1,000 → 1,000 | 1,00 → 1,00 | không đủ bằng chứng để kết luận khác biệt |
| e5-no-graph | 16 | 1,000 → 0,750 | −0,250 [−0,250; −0,250] | 0,000 [0,000; 0,000] | −0,125 [−0,125; −0,125] | 4 | 0 | 0,1250 | 0,6250 | 1,000 → 1,000 | 1,00 → 1,25 | không đủ bằng chứng để kết luận khác biệt |
| e5-no-temporal | 16 | 1,000 → 1,000 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | 1,000 → 1,000 | 1,00 → 1,00 | không đủ bằng chứng để kết luận khác biệt |
| e5-detector-robust-z | 16 | 1,000 → 1,000 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | 1,000 → 1,000 | 1,00 → 1,00 | không đủ bằng chứng để kết luận khác biệt |

- Delta = ablation − đầy đủ; hướng kỳ vọng b > c (bản đăng ký mục 2.5). Đạt khi p Holm < 0,05 và b > c. p ≥ 0,05 không có nghĩa ablation không làm giảm.
- Mức tối thiểu: 8 cặp bất đồng cùng chiều (bản đăng ký mục 3).
- Nguồn: compare/e5.json: `conditions.<biến thể>` (`reference`, `variant`, `delta_ci`, `reference_only_top1`, `variant_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `reference_side`, `variant_side`)
<!-- /table:e5-family -->

![E5: ΔTop-1 theo biến thể, CI 95%](../../../aiops-platform/training/evaluations/final-test-v1/report/out/figures/e5-delta-top1.svg)

![E5: ΔMRR theo biến thể, CI 95%](../../../aiops-platform/training/evaluations/final-test-v1/report/out/figures/e5-delta-mrr.svg)

- **Không biến thể nào đạt.**
  - `e5-evidence-m` và `e5-no-graph`: b = 4, c = 0, p 0,1250, p Holm 0,6250. Cả hai trượt đúng 4 run C3, đưa `ai` xuống hạng 2; ΔTop-1 −0,250, ΔMRR −0,125. Mức tối thiểu của họ là 8 cặp bất đồng cùng chiều (bản đăng ký mục 3).
  - `e5-evidence-mt`, `e5-no-temporal`, `e5-detector-robust-z`: không đổi run nào, b = c = 0.
- **p ≥ 0,05 không có nghĩa ablation không làm giảm** (bản đăng ký mục 2.5). Với 16 run, họ này chỉ phát hiện được khác biệt lớn.
- **`rca_coverage` giữ 1,000 ở mọi biến thể.** Average Rank conditional tăng từ 1,00 lên 1,25 ở `e5-evidence-m` và `e5-no-graph`.
- **So với điều đã biết trước** (bản đăng ký mục 2.5):
  - Đã dự báo `e5-no-graph` có thể không đổi ở C6. Trên test, C6 không đổi.
  - Đã ghi rằng ở validation engine đúng C3 nhờ thành phần E, không do graph. Trên test, tắt graph làm C3 trượt ở cả 4 run. Đây là khác biệt so với mẫu validation; cơ chế để error analysis tuần 21.
  - **Bổ sung sau error analysis tuần 21** ([error analysis C3](final-test-error-analysis-c3-v1.md) mục 3; phân tích khám phá): không có khác biệt cơ chế. Báo cáo validation mục 4 đã tính rằng bỏ P thì `ai` xuống dưới `ai-worker`, tức C3 phụ thuộc cả E lẫn P. Câu "không do graph" của bản đăng ký mục 2.5 tóm tắt sai báo cáo đó. Phát lại run validation C3 cho cùng P = 0,8 và biên 0,100 (test: 0,107–0,146). Kết luận đăng ký của E5 không đổi.
- **`e5-detector-robust-z`** không thuộc RQ1–RQ4. Detection của nó trùng `fused` (mục 3.2) và RCA không đổi; dẫn sang RQ6 phần phát hiện ở báo cáo task-02.

## 5. Trả lời RQ1–RQ4

Theo ánh xạ đã chốt ở overview tuần 20 (bản đăng ký mục 2.5, 11).

- **RQ1 (modality).** Có hai loại số đo khác nhau, đọc riêng:
  - **Ablation evidence của RCA** (cùng detection artifact đầy đủ; bảng `e5-family`): bỏ evidence log (`e5-evidence-mt`) không đổi run nào; chỉ giữ evidence metric (`e5-evidence-m`) làm trượt 4 run C3. Cả hai: không đủ bằng chứng để kết luận khác biệt.
  - **Mất modality end-to-end** (detector và RCA cùng chạy trên telemetry suy giảm; bảng `e3-deltas-rca-engine`, `e3-e5-detection`): mất trace (`rq4-drop-t`) giảm Top-1 của engine 0,312 (5 run: cả 4 run C3 và một run detector không ra incident); mất log (`rq4-drop-l`) giảm 0,062 (chỉ run detector không ra incident). Đây là số đo mô tả của họ `e3-telemetry`, không có kết luận kiểm định.
  - **Kết luận:** không đủ bằng chứng theo luật đăng ký. Mô tả trên 16 run này:
    - bỏ evidence log không đổi hạng 1 ở run nào, và `rq4-drop-l` chỉ đổi ở run detector không ra incident. Điều này không có nghĩa log không đóng góp; ablation log chỉ bỏ được log của các service có instrument (mục 6);
    - mất trace đi cùng việc C3 trượt;
    - mất metric (`rq4-drop-m`, ngoài ánh xạ RQ1) đi cùng việc detector không ra incident ở 11/16 run.
- **RQ2 (graph).** `e5-no-graph` trượt 4 run C3, b = 4, c = 0, p Holm 0,6250: không đủ bằng chứng để kết luận khác biệt (bảng `e5-family`, hình `e5-delta-top1`). Tắt graph không đổi Top-1 ở C2, C4, C6.
- **RQ3 (temporal).** `e5-no-temporal` không đổi run nào, b = c = 0: không đủ bằng chứng để kết luận khác biệt. Điều này không có nghĩa thành phần T vô ích; trên 16 run này, tắt T không đổi hạng 1 ở run nào.
- **RQ4 (robustness, E3).** Giả thuyết engine đúng nhiều hơn `base-manual-auto` khi giữ 10% trace hoặc mất trace: không đủ bằng chứng để kết luận khác biệt ở cả hai điều kiện (b = 1, c = 0; bảng `e3-family`).
  - Mô tả: hai phương pháp suy giảm ở gần như cùng các run (mục 2). Top-1 của engine và `base-manual-auto` là 0,750 và 0,688 ở `keep10`; 0,688 và 0,625 ở `drop-t` (bảng `e3-deltas-rca-engine`, `e3-deltas-base-manual-auto`, hình `e3-delta-top1`).
  - Ở `rq4-drop-m`, `base-manual-auto` đúng 2 run C6 mà engine trượt (bảng `e3-remaining`).

## 6. Giới hạn

- **Giới hạn E3 đã biết** (bản đăng ký mục 2.3):
  - Fallback nối async bằng `message_id` không khả thi, vì span PRODUCER không có `message_id`.
  - `rq4-drop-m` làm mất `telemetry_silent:identity` ở C6. Trên test, engine trượt 2/4 run C6 ở `drop-m`; chưa kiểm hai run này có trượt vì mất tín hiệu đó không (error analysis tuần 21).
    - Bổ sung sau error analysis tuần 21 ([error analysis C2, C4, C6](final-test-error-analysis-c2-c4-c6-v1.md) mục 3; [findings](final-test-findings-v1.md) F8, F9): mất tín hiệu im lặng là một phần lý do; lý do đầy đủ là mất mọi tín hiệu metric quy về `identity`.
  - BARO chỉ dùng metric nên chỉ đổi Top-1 ở `rq4-drop-m` (mục 3.1).
- **Output E3 trên pilot C2 đã xem trước khi đăng ký** (công bố trước điểm 1): `rq4-drop-m` làm detector không ra incident; `base-manual-auto` vẫn đúng ở `keep10` và `drop-t`. Trên test, C2 lặp lại phần lớn mẫu đó: `base-manual-auto` đúng cả 4 run C2 ở `keep10` và `drop-t`; ở `drop-m`, detector không ra incident ở 3/4 run C2. Giả thuyết và config không đổi theo quan sát này.
- **C6 và C3 theo validation** (công bố trước điểm 2, 9):
  - Ở C6, P có thể bằng 0, nên `e5-no-graph` có thể không đổi ở C6.
  - Ở validation, engine đúng C3 nhờ luật quy về chủ sở hữu (thành phần E). Trên test, `e5-no-graph` và `e5-evidence-m` làm C3 trượt (mục 4); cơ chế chưa kiểm.
    - Bổ sung sau error analysis tuần 21: đã kiểm, không khác validation (mục 4; [findings](final-test-findings-v1.md) F2, D9).
- **Engine phát triển trên pilot cùng bốn case** (công bố trước điểm 8): một số luật được đặt sau khi thấy kết quả baseline trên validation, gồm luật sinh từ pilot C3. Test kiểm khả năng lặp lại trên run mới của đúng bốn case này.
- **Giới hạn RQ1, RQ2** (bản đăng ký mục 10):
  - Log của worker là `not_instrumented`, nên ablation log chỉ bỏ được log của các service có instrument.
  - Cạnh `scheduler → scheduler-worker` không cùng trace; graph có thể thiếu cạnh này.
- **Ngày log trùng với dữ liệu phát triển** (sanity check mục 6, hậu kiểm 04/12/2026):
  - Engine phát triển trên các run pilot phát lại `moodle-normal-mixed-k4-v1`, gồm cả run pilot C2 có output E3 đã xem. Kế hoạch `normal-mixed` test nhóm 1 (12/16 fault run) chung ngày 30, 43 với kế hoạch đó.
  - 4 fault run cao điểm chung ngày 40 với kế hoạch pilot cao điểm. Bản đăng ký mục 7 điểm 10 chỉ ghi ngày 40 ở góc export trace.
  - Mức ảnh hưởng chưa đo. Phần trùng của nhóm 1 **không có** trong 15 điểm công bố trước: đây là sai lệch phát hiện sau khi đã có output, trước khi đọc kết quả E1–E5.
- **Fault run không độc lập** (công bố trước điểm 14): 12 fault run `normal-mixed` chung kế hoạch và lịch fault, chỉ khác seed; 4 fault run cao điểm chung kế hoạch và seed. p và CI có thể lạc quan hơn thực tế.
- **Mẫu nhỏ:** với 16 cặp, họ `e3-engine-vs-manual` cần ít nhất 7 cặp bất đồng cùng chiều, họ `e5-ablation` cần 8 (bản đăng ký mục 2.3, 3).
- **CI rộng 0** ở nhiều ô là suy biến của bootstrap phân tầng theo case: giá trị theo run giống nhau ở cả 4 run của mọi case (giải thích ở báo cáo task-03 mục 2.2).
- **Phần chạy bù** (mục 1.2) là sai lệch so với thủ tục đã freeze.

## 7. Phần khám phá

Không có. Danh sách run đúng/sai và hạng ở mục 2, 3 đọc từ `runs[]` của chính artifact RCA để định vị các cặp bất đồng của bảng đăng ký, không phải phép phân tích mới.

## 8. Ghi chú về `rq4-drop-m`

`rq4-drop-m` có p Holm (mô tả) 0,0015 với engine và 0,0059 với `base-manual-auto` trong họ `e3-telemetry`. Họ này chỉ mô tả, nên báo cáo không viết "giảm có ý nghĩa thống kê". Số đo cho thấy mất metric làm detector `fused` mất incident ở 11/16 fault run, và đó là nguồn chính của phần giảm.

## 9. Tái lập

```bash
cd aiops-platform/training/evaluations/final-test-v1/report
uv run --project ../../.. python render.py build    # sinh lại out/ từ artifact
uv run --project ../../.. python render.py check ../../../../../docs/processed/architecture/final-test-robustness-ablation-report-v1.md
```

`check` thoát 0 khi mọi khối bảng trong tài liệu khớp bảng dựng lại từ artifact. Phần văn bản không được `check` kiểm:
- tên run và hạng của các cặp bất đồng ở mục 2, 3 (`rca/<điều kiện>/<phương pháp>.json`, `runs[].end_to_end_top1_hit`, `.predicted_rank`, `.matched_incident_id`);
- run không được phát hiện ở mục 3.2 (`rca/<điều kiện>/detection.json`, `runs[]`).
Lệnh chạy bù `compare-rca` ở [`compare/e3-remaining/README.md`](../../../aiops-platform/training/evaluations/final-test-v1/compare/e3-remaining/README.md).
