# Findings, limitations và Gate M5 của final test v1

> **Task:** `task-04_write-findings-limitations-and-gate-m5` (tuần 21), [card](../plan/weekly/week-21_2026-12-20_to_2026-12-26/task-04_write-findings-limitations-and-gate-m5.md).
>
> **Trạng thái:** viết ngày 07/12/2026. Đây là tài liệu tổng hợp làm nguồn cho chương kết quả và limitation của báo cáo đồ án (tuần 22). Tài liệu **không tính số mới, không chạy lại gì**: mọi số trích từ báo cáo và bảng đã sinh, kèm mục nguồn. Phép tính lại ảnh hưởng của nhiễu SimpleRCA ở các điều kiện E3 (mục 7, dòng D12) làm trong cùng task nhưng nằm ở [error analysis C2, C4, C6](final-test-error-analysis-c2-c4-c6-v1.md) mục 5.1, theo quyết định của Bách; tài liệu này chỉ trích.
>
> **Nguồn:** 5 báo cáo tuần 20 ([phát hiện](final-test-detection-report-v1.md), [RCA](final-test-rca-report-v1.md), [robustness và ablation](final-test-robustness-ablation-report-v1.md), [runtime](final-test-runtime-report-v1.md), [case study C6](final-test-case-study-c6-v1.md)), 2 báo cáo error analysis tuần 21 ([C3](final-test-error-analysis-c3-v1.md), [C2, C4, C6](final-test-error-analysis-c2-c4-c6-v1.md)), [sanity check](final-test-sanity-check-v1.md), [bản đăng ký trước](final-test-preregistration-v1.md) và [plan v0.4](../plan/plan-v0.4-24-weeks.md) (tuần 20, 21, mục 4).
>
> **Bảng:** bốn bảng kết quả đăng ký ở mục 2 chép nguyên văn từ output của renderer tuần 20 (`final-test-v1/report/out/tables/`), nằm giữa marker `<!-- table:… -->`; `render.py check` kiểm chúng (mục 10). Các bảng khác của tài liệu này viết tay; mỗi dòng ghi nguồn.

## 0. Đọc nhanh

- **Gate M5: đạt** (mục 8). RQ1–RQ6 và E1–E5, E8 đều có câu trả lời dẫn tới bảng hoặc mục báo cáo, kể cả câu trả lời "không đủ bằng chứng để kết luận khác biệt". Không mục nào cần thêm tính năng. E6 là Target "nếu kịp", không làm; E7 không áp dụng.
- **Kết quả đăng ký** (mục 2):
  - **E2, họ `e2-main`:** engine so với SimpleRCA và BARO **đạt** (b = 9, c = 0, p Holm 0,0156). So với ngưỡng tĩnh và Max anomaly: không đủ bằng chứng để kết luận khác biệt (b = 4, c = 0, p Holm 0,2500).
  - **E3, họ `e3-engine-vs-manual`:** không đủ bằng chứng để kết luận khác biệt ở cả `rq4-trace-keep10` và `rq4-drop-t` (b = 1, c = 0, p Holm 1,0000).
  - **E5, họ `e5-ablation`:** không biến thể nào đạt; `e5-evidence-m` và `e5-no-graph` có b = 4, c = 0, p Holm 0,6250.
  - **E1, E4:** chỉ mô tả. Bốn detector phát hiện 16/16 fault run, 0 báo động giả trên 4,29 giờ khỏe. `base-manual-auto` mở 3–5 artifact; engine trả 2–5 evidence ở hạng 1.
- **Phát hiện khám phá chính** (mục 5): C3 dựa trên một tín hiệu duy nhất do `ai-worker` quan sát, và biên của engine ở C3 là mũi tên async dựng từ 1–3 trace. FN của `test-c4-normal-mixed-r2` ở ba điều kiện E3 đến từ detector và luật gộp incident, không từ RCA. Mất metric xóa mọi tín hiệu độ trễ của detector. Không có kết luận đăng ký nào đổi.
- **Giới hạn chính** (mục 6): 16 fault run không độc lập; engine phát triển trên cùng bốn case; nền tải test chung ngày log với dữ liệu phát triển; với 16 cặp, các họ kiểm định chỉ thấy được khác biệt lớn.
- **Sai lệch** (mục 7): 15 mục trong tuần 19–21, gồm một dấu hiệu lỗi cài đặt ở baseline SimpleRCA (nhiễu dấu phẩy động trong luật 2σ). Bách quyết ghi thành sai lệch đã đo, không chạy lại. Không sai lệch nào đổi kết luận của giả thuyết đăng ký.

## 1. Cách đọc

### 1.1. Ba phần tách riêng

| Phần | Gồm | Được kết luận gì | Mục |
| --- | --- | --- | --- |
| **Kết quả đăng ký** | E1–E5 theo đúng họ, phép kiểm và câu chữ của bản đăng ký mục 2, 6 | Giả thuyết E2, E3, E5 đạt hoặc "không đủ bằng chứng để kết luận khác biệt"; E1, E4 chỉ mô tả | 2 |
| **Phân tích mô tả theo plan** | RQ5 (trade-off), độ ổn định giữa lần lặp, E8 (case study), delta mô tả của E3, so engine với `base-manual-auto` ở 4 điều kiện E3 còn lại | Chỉ mô tả, không kiểm định (plan v0.4 tuần 20; overview tuần 20) | 4 |
| **Phân tích khám phá** | Error analysis tuần 21 (cơ chế trượt, khác biệt so với validation) | Cơ chế quan sát được trên đúng các run đó; không đổi câu trả lời của giả thuyết đăng ký (bản đăng ký mục 6) | 5 |

Câu trả lời RQ ở mục 3 ghi rõ phần nào đến từ đâu.

### 1.2. Mức bằng chứng của finding

- **Đo trực tiếp:** đọc từ evaluation artifact, incident record, bảng feature hoặc log tải đã freeze, không gọi code pipeline.
- **Phát lại:** giá trị trung gian của engine hoặc baseline lấy bằng cách chạy lại code freeze `599f9a0` trên đúng đầu vào đã freeze, sau khi kiểm `verdict`, thứ hạng, điểm và `model.inputs` trùng prediction đã freeze (task-01 tuần 21).
- **Suy luận:** suy theo luật trong code trên các giá trị đã đo hoặc phát lại, không có lần chạy nào kiểm trực tiếp (ví dụ phản thực tế "nếu mũi tên sync không đạt").

### 1.3. Mẫu số chung

- E1: 22 run test (16 fault run, 6 run khỏe), cả 22 eligible ([báo cáo phát hiện](final-test-detection-report-v1.md) mục 1).
- E2–E5: tập run RCA 16 fault run (C2, C3, C4, C6 × lần lặp 2–5), không run nào bị loại; mọi điều kiện và phương pháp chấm trên cùng tập ([báo cáo RCA](final-test-rca-report-v1.md) mục 1, bảng `rca-run-set`).
- Slot `test-c2-normal-mixed-r4` dùng run thay; run gốc bị ngắt trước khi fault bật ([báo cáo phát hiện](final-test-detection-report-v1.md) mục 1).
- 12/16 fault run dùng cùng kế hoạch tải, chỉ khác seed; 4 fault run cao điểm dùng cùng kế hoạch và seed (công bố trước điểm 14).

## 2. Kết quả đăng ký

### 2.1. E1: phát hiện (chỉ mô tả)

<!-- table:e1-healthy -->
**E1: báo động giả trên 6 run khỏe test và đoạn cao điểm healthy-spike**

| Detector | Báo động giả/giờ khỏe (gộp) | Healthy-run FPR (gộp) | normal-mixed: incident FP / giờ | normal-mixed: run có FP | healthy-spike: incident FP / giờ | healthy-spike: run có FP | Cao điểm healthy-spike: báo động giả / giờ |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fused | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |
| static | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |
| robust_z | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |
| iforest | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 / 2,14 h = 0,000 | 0/3 | 0 / 2,15 h = 0,000 | 0/3 | 0 / 0,50 h = 0,000 |

- CI chỉ có ở số gộp; theo profile và cao điểm là số đo thô.
- 3 run khỏe healthy-spike dùng chung một kế hoạch phiên (công bố trước điểm 5).
- Nguồn: e1/<detector>.json: `summary.healthy`, `summary.healthy.by_profile`, `summary.peak`, `bootstrap.statistics.fp_per_healthy_hour`, `bootstrap.statistics.healthy_run_fpr`
<!-- /table:e1-healthy -->

- Bản đăng ký mục 2.1 không đặt phép kiểm cho E1; không viết detector nào "tốt hơn", "kém hơn" hay "ngang" detector nào.
- **Báo động giả:** cả bốn detector có 0 báo động giả trên 6 run khỏe (4,29 giờ) và trong đoạn cao điểm của 3 run `healthy-spike` (0,5 giờ). CI [0; 0] là suy biến của bootstrap theo run, không phải độ chính xác ([báo cáo phát hiện](final-test-detection-report-v1.md) mục 2.1).
- **Phát hiện:** 16/16 fault run ở cả bốn detector. `fused`, ngưỡng tĩnh, robust z có 2 FP, đều là incident trùng trong khoảng ghép của C3; Isolation Forest thêm 2 incident trước fault, `false_alarms_per_hour` 0,157 [0,000; 0,315] (bảng `e1-pooled`, mục 2.2 của báo cáo đó).
- **Độ trễ:** `fused` 62–454 s, trung vị 81,8 s; C3 chậm nhất (149–454 s). Ngưỡng tĩnh trùng `fused` ở 9/16 run, 7 run còn lại chênh 15–120 s (bảng `e1-delay`, `e1-per-run`).

### 2.2. E2: bảng chính RCA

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

- **SimpleRCA, BARO: đạt.** p Holm 0,0156 < 0,05 và b = 9 > c = 0.
- **Ngưỡng tĩnh, Max anomaly: không đủ bằng chứng để kết luận khác biệt** (n 16, b = 4, c = 0, p 0,1250, p Holm 0,2500; CI chênh lệch MRR ở bảng). Bốn cặp bất đồng đều là 4 run C3, dưới mức tối thiểu 8 của họ (bản đăng ký mục 3); bản đăng ký mục 2.2 đã nêu trước khả năng này.
- **Top-1 end-to-end** (bảng `e2-methods`): engine 16/16, `base-manual-auto` 16/16, bốn baseline điểm bất thường 12/16 (cùng trượt mọi run C3), SimpleRCA 7/16, BARO 7/16; mốc xếp hạng hằng 4/16, random 0/16.
- **Mô tả, ngoài họ:** engine so với `base-manual-auto` có b = c = 0, chênh lệch MRR 0,000 [0,000; 0,000]. Không có cặp bất đồng nào nên không có dữ liệu để phân biệt hai phương pháp; câu này không có nghĩa là "ngang" (bảng `e2-descriptive`).
- *Phân tích khám phá (F12, D12):* nhiễu dấu phẩy động ở SimpleRCA không đổi b, c hay đúng/sai Top-1 ở run nào; nó chỉ làm hạng root cause của SimpleRCA ở 3 run C6 thấp hơn 1 bậc, nên chênh lệch MRR (engine − SimpleRCA) trong bảng lớn hơn một chút so với khi không có nhiễu.

### 2.3. E3: quan sát suy giảm (giả thuyết chính)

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

- **Cả hai giả thuyết: không đủ bằng chứng để kết luận khác biệt** (n 16, b = 1, c = 0, p 1,0000, p Holm 1,0000, chênh lệch MRR +0,094 [+0,062; +0,156]). Cần ít nhất 7 cặp bất đồng cùng chiều.
- Cặp bất đồng duy nhất: `test-c3-normal-mixed-r2` ở `keep10`, `test-c6-healthy-spike-r5` ở `drop-t`. Hai phương pháp trượt gần như ở cùng các run: C3 và `test-c4-normal-mixed-r2` ([báo cáo robustness](final-test-robustness-ablation-report-v1.md) mục 2).
- p ≥ 0,05 không có nghĩa hai phương pháp chịu suy giảm như nhau (bản đăng ký mục 6).

### 2.4. E4: chi phí chẩn đoán (chỉ mô tả)

- `base-manual-auto` mở 3–5 artifact (`N_total`) và kết luận đúng từ artifact thứ 3 ở cả 16 run; `N_log_query` bằng 0 ở mọi run ([báo cáo RCA](final-test-rca-report-v1.md) mục 5.1, bảng `e4-manual-cost`, `e4-per-run`).
- Engine trả sẵn 5 evidence ở hạng 1 ở mọi run C2, C4, C6 và 2–3 evidence ở C3 (bảng `e4-engine-evidence`).
- Thời gian máy, đo lại trên máy rảnh: trung vị `T_engine` 1,20 s (1,04–2,46 s), `T_base` 0,34 s (0,27–0,49 s) trên 16 incident; hai số không cùng ranh giới I/O ([báo cáo runtime](final-test-runtime-report-v1.md) mục 4, bảng `e4-time`).
- Hai con số đếm hai thứ khác nhau (artifact phải mở, và evidence đi kèm kết luận); không quy đổi thành thời gian hay số thao tác của người (bản đăng ký mục 2.4).

### 2.5. E5: ablation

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

- **Không biến thể nào đạt.** `e5-evidence-m`, `e5-no-graph`: không đủ bằng chứng để kết luận khác biệt (n 16, b = 4, c = 0, p 0,1250, p Holm 0,6250, ΔMRR −0,125 [−0,125; −0,125]); cả hai trượt đúng 4 run C3. `e5-evidence-mt`, `e5-no-temporal`, `e5-detector-robust-z`: b = c = 0.
- p ≥ 0,05 không có nghĩa ablation không làm giảm (bản đăng ký mục 2.5).

## 3. Câu trả lời RQ1–RQ6

Ánh xạ RQ theo overview tuần 20 (bản đăng ký mục 2.5, 11 cho RQ1–RQ4; plan v0.4 tuần 20 cho RQ5, RQ6).

| RQ | Bằng chứng | Câu trả lời ngắn | Nguồn |
| --- | --- | --- | --- |
| RQ1 (modality) | E5 `e5-evidence-m`, `e5-evidence-mt`; E3 `rq4-drop-t`, `rq4-drop-l` (mô tả) | Không đủ bằng chứng để kết luận khác biệt | [Robustness](final-test-robustness-ablation-report-v1.md) mục 5; bảng `e5-family`, `e3-deltas-rca-engine` |
| RQ2 (graph) | E5 `e5-no-graph` | Không đủ bằng chứng để kết luận khác biệt (b = 4, c = 0) | Robustness mục 5; bảng `e5-family`, hình `e5-delta-top1` |
| RQ3 (temporal) | E5 `e5-no-temporal` | Không đủ bằng chứng để kết luận khác biệt (b = c = 0) | Robustness mục 5; bảng `e5-family` |
| RQ4 (robustness) | E3 họ `e3-engine-vs-manual`; delta `e3-telemetry` (mô tả) | Không đủ bằng chứng để kết luận khác biệt (b = 1, c = 0) | Robustness mục 2, 3, 5; bảng `e3-family`, hình `e3-delta-top1` |
| RQ5 (trade-off) | Benchmark runtime, chất lượng từ E2 (mô tả) | Bảng trade-off mô tả, không kết luận | [Runtime](final-test-runtime-report-v1.md) mục 6; bảng `tradeoff` |
| RQ6 (đối chứng ngưỡng, baseline, thủ công) | E1, E2, E4, độ ổn định giữa lần lặp | E1 không phân biệt được `fused` với ngưỡng tĩnh ở báo động giả; E2 đạt với SimpleRCA, BARO, không đủ bằng chứng với ngưỡng tĩnh, Max anomaly; E4 mô tả | [Phát hiện](final-test-detection-report-v1.md) mục 6; [RCA](final-test-rca-report-v1.md) mục 7; mục 3 của hai báo cáo |

**RQ1 (modality).** Hai loại số đo, đọc riêng ([robustness](final-test-robustness-ablation-report-v1.md) mục 5):
- Ablation evidence của RCA trên cùng detection artifact đầy đủ: bỏ evidence log (`e5-evidence-mt`) không đổi run nào (n 16, b = c = 0, p 1,0000, p Holm 1,0000, ΔMRR 0,000 [0,000; 0,000]); chỉ giữ metric (`e5-evidence-m`) làm trượt 4 run C3 (n 16, b = 4, c = 0, p 0,1250, p Holm 0,6250, ΔMRR −0,125 [−0,125; −0,125]). Cả hai: không đủ bằng chứng để kết luận khác biệt (bảng `e5-family`).
- Mất modality end-to-end (mô tả, họ `e3-telemetry`, p không dùng cho kết luận): mất trace giảm Top-1 của engine 0,312 (b = 5, c = 0; cả 4 run C3 và `test-c4-normal-mixed-r2`); mất log giảm 0,062 (b = 1, c = 0; chỉ `test-c4-normal-mixed-r2`) (bảng `e3-deltas-rca-engine`).
- Khám phá (mục 5, F2, F4): `e5-evidence-m` trượt C3 vì engine chỉ dùng P khi evidence có modality trace, không vì mất item evidence trace. Run C4 trượt ở `drop-t`, `drop-l` là do detector và luật gộp incident, không do RCA.

**RQ2 (graph).** `e5-no-graph` trượt 4 run C3, không đổi Top-1 ở C2, C4, C6; không đủ bằng chứng để kết luận khác biệt (n 16, b = 4, c = 0, p 0,1250, p Holm 0,6250, ΔMRR −0,125 [−0,125; −0,125]; bảng `e5-family`). Khám phá (F2): ở C3, P(`ai`) = 0,8 từ mũi tên async giữ biên của `ai`; bỏ P thì `ai` xuống dưới `ai-worker`. Điều này đã có trong báo cáo validation mục 4; câu "không do graph" của bản đăng ký mục 2.5 là tóm tắt sai (D9).

**RQ3 (temporal).** `e5-no-temporal` không đổi run nào: không đủ bằng chứng để kết luận khác biệt (n 16, b = c = 0, p 1,0000, p Holm 1,0000, ΔMRR 0,000 [0,000; 0,000]; bảng `e5-family`). Trên 16 run này, tắt T không đổi hạng 1 ở run nào; điều đó không có nghĩa T vô ích.

**RQ4 (robustness).** Giả thuyết engine đúng nhiều hơn `base-manual-auto` khi giữ 10% trace hoặc mất trace: không đủ bằng chứng để kết luận khác biệt ở cả hai điều kiện (mỗi điều kiện n 16, b = 1, c = 0, p 1,0000, p Holm 1,0000, chênh lệch MRR +0,094 [+0,062; +0,156]; bảng `e3-family`). Mô tả: Top-1 của engine và `base-manual-auto` là 0,750 và 0,688 ở `keep10`; 0,688 và 0,625 ở `drop-t`; ở `rq4-drop-m`, `base-manual-auto` đúng 2 run C6 mà engine trượt. Plan v0.4 cũng ghi so engine với SimpleRCA ở RQ4; phần đó chỉ là delta mô tả của từng phương pháp (bản đăng ký mục 11; bảng `e3-deltas-simplerca`). Khám phá (F3, F4, F6, F8, F10): cặp bất đồng ở `keep10` (C3 r2) do một tín hiệu nhỏ không thuộc fault giữ, không cho thấy engine bền hơn có hệ thống; cặp ở `drop-t` (`test-c6-healthy-spike-r5`) do luật chọn panel dashboard của `base-manual-auto`; FN của C4 r2 là của detector; mất metric làm detector không còn tín hiệu độ trễ nào.

**RQ5 (trade-off), mô tả** ([runtime](final-test-runtime-report-v1.md) mục 6):
- Engine và `base-manual-auto` cùng đúng Top-1 16/16.
- Bước RCA trung vị mỗi run có incident: engine 1,29 s, `base-manual-auto` 0,35 s, BARO 14,8 s, các baseline còn lại dưới 1,1 s (cùng ranh giới, gồm I/O).
- Engine đọc nhiều modality nhất và là phương pháp duy nhất có `mechanism` và điểm thành phần; `base-manual-auto` là phương pháp duy nhất ghi nhật ký thao tác. Cột giải thích chỉ đếm trường có mặt, không chấm chất lượng giải thích.

**RQ6 (đối chứng), theo từng phần:**
- **Phát hiện (E1):** `fused` và ngưỡng tĩnh `loose` có cùng số đo ở mọi chỉ số đăng ký trừ độ trễ (trùng 9/16 run, chênh 15–120 s ở 7 run). Không có báo động giả nào ở run khỏe để so, nên E1 trên test **không cho đủ thông tin để phân biệt** hai detector ở báo động giả ([phát hiện](final-test-detection-report-v1.md) mục 6).
- **Khoanh vùng (E2):** như mục 2.2. Engine khác bốn baseline điểm bất thường chỉ ở C3, và ở C3 engine cùng `base-manual-auto` đúng nhờ cùng luật quy về chủ sở hữu (F1).
- **Chi phí (E4):** như mục 2.4, chỉ mô tả.
- **Độ ổn định giữa lần lặp:** mục 4.2.
- Mọi phép so sánh có bảng theo case: `e1-per-case`, `e2-per-case`, `e3-e5-per-case`.

## 4. Phân tích mô tả theo plan

### 4.1. E3: delta và các điều kiện còn lại

- **Delta so với `rq4-full`** (họ `e3-telemetry`, p chỉ mô tả; [robustness](final-test-robustness-ablation-report-v1.md) mục 3.1): Top-1 của engine theo điều kiện là `keep50` 1,000; `keep10` 0,750; `log-no-trace-id` 1,000; `drop-m` 0,188; `drop-t` 0,688; `drop-l` 0,938. BARO chỉ đổi Top-1 ở `drop-m`, đúng giới hạn đã biết (bản đăng ký mục 2.3).
- **`rq4-drop-m`:** detector chỉ ra incident matched ở 5/16 fault run, là nguồn chính của phần giảm ở mọi phương pháp (bảng `e3-e5-detection`; robustness mục 8). Không viết "giảm có ý nghĩa thống kê" vì họ `e3-telemetry` chỉ mô tả.
- **Engine so với `base-manual-auto` ở 4 điều kiện còn lại** (chạy bù `compare-rca`, D1): `keep50` b = 1, c = 0; `log-no-trace-id` và `drop-l` b = c = 0; `drop-m` b = 0, c = 2, chênh lệch MRR −0,062 [−0,125; 0,000] (bảng `e3-remaining`).

### 4.2. Độ ổn định giữa lần lặp

- **Phát hiện** ([phát hiện](final-test-detection-report-v1.md) mục 3): mọi fault run được cả bốn detector phát hiện ở mọi lần lặp; mọi run khỏe có 0 báo động giả. Độ trễ `fused` dao động ít ở C2 (66–82 s), C6 (62–68 s), vừa ở C4 (82–159 s), rộng ở C3 (149, 265, 434 s ở lần lặp 2–4; 454 s ở lần lặp 5). Cơ chế của C3: F5.
- **RCA** ([RCA](final-test-rca-report-v1.md) mục 3): engine, `base-manual-auto` và bốn baseline điểm bất thường cho cùng kết quả ở mọi lần lặp. Ở C3 (cả SimpleRCA và BARO) và C4 (SimpleRCA), kết quả đổi giữa lần lặp 2–4, vốn chỉ khác seed; BARO ở C4 chỉ đúng ở lần lặp 5 (cao điểm, khác kế hoạch). Cả hai ổn định ở C2 (đúng) và C6 (trượt). Cơ chế: F11, F12.

### 4.3. E8: case study C6

[Case study](final-test-case-study-c6-v1.md) trên slot chọn trước `test-c6-normal-mixed-r2`:
- Engine xếp `identity` hạng 1, A, T, P, E, V đều bằng 1, `mechanism` `dependency_unavailable`, 5 evidence ở hạng 1 (2 metric, 2 trace, 1 log), đường `identity → ai-worker`.
- `base-manual-auto` mở 5 artifact (2 truy vấn metric, 3 trace), đúng từ artifact thứ 3.
- Ở `keep10` cả hai vẫn đúng; ở `drop-t` engine mất P (không có graph), điểm 0,767, `base-manual-auto` lùi về dashboard p95.
- Giới hạn: một run; mốc xếp hạng hằng cũng đúng ở cả 4 run C6, nên giá trị của case study nằm ở chuỗi evidence, không ở đúng hay sai.

## 5. Phân tích khám phá: findings

Mọi mục là phân tích khám phá (bản đăng ký mục 6): cơ chế quan sát được trên đúng các run ghi ở cột "Run", không ước lượng tần suất, không đổi kết luận đăng ký.

### 5.1. Findings

| # | Finding | Mức bằng chứng | Run | Nguồn |
| --- | --- | --- | --- | --- |
| F1 | **C3 dựa trên một tín hiệu duy nhất do `ai-worker` quan sát** (độ trễ cạnh `ai-worker → ai-llm-provider`). Engine và `base-manual-auto` đưa `ai` lên hạng 1 nhờ cùng luật quy dependency về chủ sở hữu; A(`ai`) dưới 0,01, không có metric, trace hay log nào từ chính `ai`. Bốn baseline điểm bất thường không có luật đó nên xếp `ai-worker` đầu. Cùng cơ chế với validation | Phát lại | 4 run C3 test, 1 run validation C3 | [EA C3](final-test-error-analysis-c3-v1.md) mục 2 |
| F2 | **Biên của engine ở C3 là P**, tức mũi tên async `ai → ai-worker` (prior 0,8) dựng từ 1–3 trace. Bỏ P thì điểm `ai` (0,434–0,454) dưới `ai-worker` (0,454–0,500): `e5-no-graph` trượt vì tắt graph; `e5-evidence-m` trượt vì engine chỉ dùng P khi evidence có modality trace | Phát lại | 4 run C3 × `e5-no-graph`, `e5-evidence-m`, `e5-evidence-mt` | EA C3 mục 3 |
| F3 | **Bớt trace làm mất cạnh async và support trace.** `keep10`: P còn 0,3 qua cạnh thiết kế, engine trượt r3–r5 với chênh 0,006 điểm; `drop-t`: không có graph. `base-manual-auto` mất toàn bộ 1–3 trace chậm của job AI ở `keep10`, `drop-t` (ở `keep50` chỉ mất trace của r2), lùi về dashboard p95 nơi `ai` hạng 4 | Phát lại | 4 run C3 × `keep50`, `keep10`, `drop-t` | EA C3 mục 4 |
| F4 | **Cặp bất đồng của RQ4 ở `keep10` không cho thấy engine bền hơn có hệ thống:** engine giữ C3 r2 nhờ một tín hiệu nhỏ không thuộc fault (cạnh `ai-worker → ai-postgres`, z 3,5) làm T(`ai-worker`) = 0,77 | Phát lại | `test-c3-normal-mixed-r2` | EA C3 mục 4, 7 |
| F5 | **Độ trễ phát hiện C3 do workload và luật persistence quyết định:** triệu chứng chỉ có khi job AI gọi LLM; một lời gọi chỉ làm 2 cửa sổ vượt, incident cần chuỗi 4 cửa sổ. Độ trễ bằng cửa sổ đầu của chuỗi cộng 85 s (100 s ở r5); detector không chậm nhận ra tín hiệu | Đo trực tiếp (log tải, span, cửa sổ `fused`) | 4 run C3 test, 1 run validation C3 | EA C3 mục 5 |
| F6 | **FN của `test-c4-normal-mixed-r2` ở `keep10`, `drop-t`, `drop-l` đến từ detector và luật gộp incident, không từ RCA.** `fused` lấy trung bình các modality có dữ liệu, nên thiếu một modality làm một biến động metric của `gateway` khoảng 5 phút trước fault (do lịch tải) vượt ngưỡng. Incident mở trước fault rồi hấp thụ đợt của fault theo `merge_gap` 300 s; đợt của fault vẫn mở ở giây 89 như `rq4-full` | Đo trực tiếp (incident record, cửa sổ `fused`); luật gộp đọc từ code | C4 r2; cùng cơ chế ở C3 r2, C3 r5, C4 r4, C4 r5 nhưng không gộp | [EA C2, C4, C6](final-test-error-analysis-c2-c4-c6-v1.md) mục 2 |
| F7 | **Cùng cơ chế giải thích toàn bộ phần FP tăng** ở `keep10` (2 → 5) và `drop-t`, `drop-l` (2 → 7): số incident mở trước fault bằng đúng số FP tăng | Đo trực tiếp | 16 fault run × 3 điều kiện | EA C2, C4, C6 mục 2 |
| F8 | **`drop-m` xóa mọi tín hiệu độ trễ và im lặng của detector:** modality trace và log của `fused` chỉ có tín hiệu tỉ lệ lỗi; im lặng suy từ counter CPU. Mọi fault chỉ gây chậm (C2 r2–r4, C3, C4) không còn cửa sổ vượt nào; chỉ fault có log lỗi được phát hiện (4 run C6, C2 r5) | Đo trực tiếp (cửa sổ `fused`); bộ tín hiệu đọc từ code | 16 fault run | EA C2, C4, C6 mục 3 |
| F9 | **Engine ở C6 khi mất metric chỉ còn V** (evidence trace và log của fault): `identity` mất A, T, P, E vì im lặng, cửa sổ cạnh `gateway-identity` và metric cạnh đều là metric; cửa sổ log lỗi của chính `identity` chỉ đến sau `detected_at`. Đúng hay trượt tùy candidate khác có cửa sổ lỗi của chính nó (`ai-worker` ở r2, `course` ở r5) | Phát lại | 4 run C6 × `drop-m` | EA C2, C4, C6 mục 3 |
| F10 | **`base-manual-auto` trượt `test-c6-healthy-spike-r5` ở `drop-t`** vì luật chọn panel dashboard: không có trace, có candidate có lỗi (`course` 0,0063) thì panel đổi sang `error_ratio`, nơi `identity` đang pause có tỉ lệ lỗi 0 | Phát lại | 4 run C6 × `drop-t` | EA C2, C4, C6 mục 4 |
| F11 | **SimpleRCA và BARO theo case.** C3: đúng hay trượt đến từ nhiễu cảnh báo metric (SimpleRCA) hoặc từ cột CPU (BARO), không từ tín hiệu độ trễ LLM; trong điểm BARO không còn cột độ trễ nào của `ai-llm-provider`. C6: `identity` im lặng có ít cảnh báo SimpleRCA (3–6) hơn service nhiễu nhất (7–13); cột BARO dẫn đầu là CPU hoặc cột của service khác. C4: SimpleRCA đúng ở r2, r5, hai run có lời gọi minio trong đoạn tham chiếu và có cảnh báo độ trễ của `media`, chưa tách được yếu tố nào quyết định; BARO đúng r5 nhờ `media_latency` (438,4), trượt r2–r4 khi cột CPU dẫn đầu | Phát lại; bảng feature | 4 run C3, 4 run C4, 4 run C6 | EA C3 mục 6; EA C2, C4, C6 mục 5 |
| F12 | **Nhiễu dấu phẩy động trong luật 2σ của SimpleRCA** (dấu hiệu lỗi cài đặt): 25/628 cảnh báo metric ở `rq4-full` chỉ có do nhiễu; không đổi đúng/sai Top-1 hay Top-3 ở điều kiện nào của E2, E3; hạng root cause tốt lên 1 bậc ở 3 run C6 (mọi điều kiện trừ `drop-m`) và ở C4 r3 trong `keep50`, `keep10`, `drop-t`. Xử lý: D12 | Phát lại (cảnh báo đã ghi) và đo trực tiếp (feature); phần "bỏ cảnh báo nhiễu" là suy luận (phản thực tế) | 16 fault run × 7 điều kiện (run có incident matched) | EA C2, C4, C6 mục 5.1, bảng `simplerca-noise`, `simplerca-noise-e3` |
| F13 | **P = 1 của C6 ở validation không phụ thuộc biên 15 s:** đường engine ghi là mũi tên sync đúng biên, nhưng mũi tên auth `identity → gateway` (dung sai 90 s) có cùng giá trị 1. Nhận định trước freeze "P = 1 mong manh vì nằm đúng biên" không đứng vững về phần biên (D10) | Phát lại; phần "nếu sync không đạt" là suy luận | 1 run validation C6, 1 run test C6 | EA C2, C4, C6 mục 6 |
| F14 | **C2:** engine và `base-manual-auto` đúng với biên rộng; điểm khác thường duy nhất là P(`course`) = 0 ở r3, r4 vì triệu chứng duy nhất là chính `course` | Phát lại | 4 run C2 | EA C2, C4, C6 mục 7 |

### 5.2. Câu hỏi báo cáo tuần 20 để lại

Tiêu chí kết thúc tuần 21: mọi mục báo cáo tuần 20 để cho "error analysis tuần 21" có câu trả lời hoặc ghi rõ chưa kiểm được và vì sao.

| Câu hỏi để lại | Nơi để lại | Trả lời | Chưa kiểm được, và vì sao |
| --- | --- | --- | --- |
| Cơ chế đưa `ai` lên hạng 1 ở C3 trên test có giống validation không | [RCA](final-test-rca-report-v1.md) mục 0, 4, 6, 7 | Có (F1) | Vì sao không cửa sổ nào của chính `ai` vượt ngưỡng: phát lại chỉ cho thấy A(`ai`) rất nhỏ, không cho biết `ai` có bị ảnh hưởng thật hay không (EA C3 mục 2) |
| Vì sao `e5-no-graph`, `e5-evidence-m` làm C3 trượt, "khác validation" | [Robustness](final-test-robustness-ablation-report-v1.md) mục 4, 6 | Không khác validation; bản đăng ký mục 2.5 tóm tắt sai (F2, D9) | `e5-no-graph` không phát lại được trên validation vì thủ tục validation không chạy E5; điểm 0,44 là phép tính của báo cáo validation (EA C3 mục 3) |
| Các run C3 trượt khi bớt trace | Robustness mục 2, 3 | F3, F4 | Trace nào được `degrade` giữ ở từng run: tài liệu chỉ đọc kết quả sau khi bớt (EA C3 mục 4) |
| Độ trễ phát hiện C3 149–454 s | [Phát hiện](final-test-detection-report-v1.md) mục 3 | Giả thuyết "job AI đến muộn" đúng; điều kiện cụ thể là hai lời gọi LLM gần nhau (F5) | Vì sao seed đổi phiên tạo job AI đầu tiên, vì sao job gọi LLM 1 hay 2 lần: không đọc cơ chế lập lịch của k6 (EA C3 mục 5) |
| SimpleRCA, BARO ở C3 | RCA mục 2.3, 4 | F11 | CPU của `ai` tăng ở r2, r3 có do fault không, vì sao `ai` nhiều cảnh báo SimpleRCA ở r4: chưa đọc từng request; thống kê trong `metric_alert` không lấy được (EA C3 mục 6; L29) |
| `test-c4-normal-mixed-r2` không có incident ở `keep10`, `drop-t`, `drop-l` | Robustness mục 3.2 | F6, F7 | Nguyên nhân độ trễ `gateway → identity` tăng trước fault (không thuộc fault, chưa đọc trace của khoảng đó); trace nào bị bớt ở các cửa sổ `gateway` (chỉ đọc cửa sổ sau khi bớt) (EA C2, C4, C6 mục 2) |
| `drop-m`: detector 5/16, engine trượt 2 run C6 (có phải do mất `telemetry_silent:identity`) | Robustness mục 6; [case study](final-test-case-study-c6-v1.md) mục 6 | Một phần; lý do đầy đủ là mất mọi tín hiệu metric quy về `identity` (F8, F9) | Vì sao chỉ C2 r5 có log lỗi trong khoảng fault: giả thuyết timeout ở cao điểm, chưa đọc log (EA C2, C4, C6 mục 3) |
| `base-manual-auto` trượt `test-c6-healthy-spike-r5` ở `drop-t` | Robustness mục 3.1; card task-03 tuần 21 | F10 | Lỗi của `course` ở r5 có do fault không: chưa đọc từng request (EA C2, C4, C6 mục 4) |
| SimpleRCA, BARO trượt C6, đúng C4 2/4 và 1/4 | RCA mục 2.3, 4 | F11 (kèm F12) | Ở C4: vì sao r3, r4 `media` không có cảnh báo độ trễ của chính nó; vì sao BARO không có cột `media-minio` ở r3, r4 (có thể RCAEval bỏ cột không đổi trước `inject_time`); vì sao cột độ trễ `media-minio` ở r2, r5 chỉ có điểm 0,75–0,90; vì sao `media_latency` chỉ tăng mạnh ở run cao điểm. Thống kê trong `metric_alert` và thống kê robust trong `baro()` không lấy được bằng phát lại (EA C2, C4, C6 mục 5; L23, L29) |
| P = 1 của C6 ở validation có phụ thuộc biên 15 s không | Case study mục 0, 3.3 | Không (F13) | Phần "nếu sync không đạt" là suy luận theo luật, không có lần chạy với onset khác (EA C2, C4, C6 mục 6) |
| Nguyên nhân từng lần trượt ở E2 | RCA mục 2.3 | Mọi lần trượt của E2 thuộc C3 (bốn baseline điểm bất thường, SimpleRCA, BARO), C4 và C6 (SimpleRCA, BARO): F1, F11 | Như hai dòng SimpleRCA, BARO ở trên |

## 6. Limitations hợp nhất

Mỗi mục ghi nguồn và ảnh hưởng tới cách đọc kết quả. Mục 6.6 đối chiếu từng mục giới hạn của các báo cáo nguồn với danh sách này.

### 6.1. Dữ liệu và workload

| # | Giới hạn | Ảnh hưởng tới cách đọc | Nguồn |
| --- | --- | --- | --- |
| L1 | **Ngày log trùng dữ liệu phát triển.** Kế hoạch `normal-mixed` test nhóm 1 (12/16 fault run, 13 run) chung ngày 30, 43 với kế hoạch pilot dùng để phát triển engine và demo M4; kế hoạch `healthy-spike` test (7 run) chung ngày 40 với kế hoạch pilot cao điểm. Công bố trước điểm 10 chỉ ghi ngày 40 ở góc export trace; phần trùng của nhóm 1 và việc nền tải trùng dữ liệu phát triển không có trong 15 điểm công bố trước (D14) | Nền tải test không hoàn toàn mới so với lúc phát triển engine. Detector và baseline z không fit trên ngày test. Mức ảnh hưởng tới phát hiện, RCA và độ thực chưa đo | [Sanity check](final-test-sanity-check-v1.md) mục 6; [phát hiện](final-test-detection-report-v1.md) mục 5; [RCA](final-test-rca-report-v1.md) mục 6; [robustness](final-test-robustness-ablation-report-v1.md) mục 6; [case study](final-test-case-study-c6-v1.md) mục 8 |
| L2 | **Kế hoạch tải dùng chung.** 12 fault run `normal-mixed` cùng kế hoạch và lịch fault, chỉ khác seed; 4 fault run cao điểm cùng kế hoạch và seed 3004 (C2, C4 trùng cả lịch); 3 run khỏe `healthy-spike` cùng một kế hoạch phiên | Biến động của lịch tải lặp lại giữa các run (ví dụ đợt `gateway` trước fault giống hệt ở C3 r2 và C4 r2, F6). Báo động giả/giờ của `healthy-spike` không độc lập theo ngày log | Công bố trước điểm 5, 14; phát hiện mục 5; EA C2, C4, C6 mục 2 |
| L3 | **Độ thực workload chỉ cho traffic học viên.** v1 đạt 0/22 run; v2 đạt 21/22 (`test-c2-healthy-spike-r5` trượt vì fault làm 46% phiên dừng sớm). Giảng viên, admin, job lịch là mức 2 giả định. Câu "giống thật theo v2" phải kèm bốn giới hạn của workload-realism-report-v1 mục 12 (nghĩa của v2 với bán thực; dáng theo giờ và pool tham chiếu; một số ngày đã xem trước; chỉ 2 nhóm ngày độc lập và phép so với nguồn đơn giản chấm sau khi xem dữ liệu) | Kết luận độ thực không áp cho phần tải không phải học viên; điểm của fault run phản ánh cả tác động của fault | Phát hiện mục 4; sanity check mục 6; bản đăng ký mục 4 |
| L4 | **Ngoại lệ đỉnh tải của kế hoạch nhóm 3** (1,98 phiên/s, vượt 1,96 trong một ô 60 s), giữ kèm điều kiện tiêu chí khỏe | Run `test-healthy-normal-mixed-3` đạt tiêu chí khỏe và có 0 báo động giả; không ảnh hưởng thêm | Công bố trước điểm 4; phát hiện mục 5 |

### 6.2. Thiết kế đánh giá

| # | Giới hạn | Ảnh hưởng tới cách đọc | Nguồn |
| --- | --- | --- | --- |
| L5 | **4 fault run mỗi case, không độc lập** (L2). McNemar và bootstrap theo run giả định run độc lập | p và CI có thể lạc quan hơn thực tế; kết quả đọc trên đúng tập kế hoạch này, không suy rộng theo ngày log; error analysis không ước lượng tần suất cơ chế | Công bố trước điểm 14; phát hiện mục 5; RCA mục 6; robustness mục 6; EA C3 mục 8; EA C2, C4, C6 mục 9 |
| L6 | **Mẫu nhỏ, lực kiểm định thấp.** Với 16 cặp, `e3-engine-vs-manual` cần ít nhất 7 cặp bất đồng cùng chiều, `e2-main` và `e5-ablation` cần 8 | Các họ chỉ thấy được khác biệt lớn; "không đủ bằng chứng" không có nghĩa là không khác | Bản đăng ký mục 3; RCA mục 6; robustness mục 6 |
| L7 | **CI suy biến** (rộng 0) khi phương pháp đúng hoặc trượt đồng loạt trong từng case, hoặc khi không có sự kiện (0 báo động giả, recall 1) | CI không thể hiện bất định ở các ô đó; không đọc là chính xác tuyệt đối | Phát hiện mục 2.1, 2.2; RCA mục 2.2, 6; robustness mục 6 |
| L8 | **Engine phát triển trên pilot cùng bốn case;** một số luật đặt sau khi thấy kết quả baseline trên validation, gồm luật sinh từ pilot C3 | Test kiểm khả năng lặp lại trên run mới của đúng bốn case, không kiểm khả năng tổng quát sang case khác. Cơ chế quan sát ở C3 là cơ chế đã dự kiến (F1) | Công bố trước điểm 8; RCA mục 4, 6; robustness mục 6; EA C3 mục 8; EA C2, C4, C6 mục 9 |
| L9 | **C3 dựa trên một tín hiệu** (đã xác nhận ở F1) và biên của engine ở C3 là P dựng từ 1–3 trace (F2) | 4 cặp bất đồng của E2 với ngưỡng tĩnh và Max anomaly đến từ luật quy về chủ sở hữu mà `base-manual-auto` cũng dùng; C3 không phải bằng chứng năng lực riêng của engine | Công bố trước điểm 9; RCA mục 4, 6; EA C3 mục 7 |
| L10 | **Validation nhỏ:** 1 fault run mỗi case, không fault run validation nào trên `healthy-spike`; nhiều lựa chọn quyết bằng luật hòa. Kết quả validation và demo M4 (mỗi bên 4 run) đã biết trước khi đăng ký | So với validation chỉ để đặt cạnh, không dùng để kết luận | Công bố trước điểm 6, 7; phát hiện mục 5; RCA mục 4 |
| L11 | **Export trace khác nhau giữa split:** train, validation bằng v1; test bằng `tempo-export.v2`, cả 22 run giữ trace đầy đủ | Mọi so sánh với validation có trace (detector, engine, `base-manual-auto`) là so giữa hai cách export | Công bố trước điểm 3; phát hiện mục 5; RCA mục 4 |
| L12 | **Output E3 trên pilot C2 đã xem trước khi đăng ký** | Giả thuyết E3 đặt khi đã biết `base-manual-auto` vẫn đúng ở pilot C2 khi bớt trace; C2 test lặp lại phần lớn mẫu đó | Công bố trước điểm 1; robustness mục 6 |
| L13 | **E5 modality là ablation evidence của RCA** trên cùng detection artifact; mất modality end-to-end chỉ có ở E3 (mô tả). Engine chỉ dùng P khi evidence có modality trace | `e5-evidence-m` đo cả việc mất P, không chỉ mất evidence (F2); câu trả lời RQ1 phải đọc hai loại số đo riêng | Bản đăng ký mục 2.5, 11; robustness mục 5; EA C3 mục 3 |
| L14 | **E3 end-to-end gộp ảnh hưởng của detector và RCA:** mọi phương pháp chạy trên detection artifact của điều kiện; `fused` lấy trung bình các modality có dữ liệu | Một phần delta E3 là của detector, không của RCA: FN của C4 r2 (F6) và 11/16 run không có incident ở `drop-m` (F8) là miss ở mọi phương pháp | Bản đăng ký mục 1.1, 1.3; robustness mục 3.2, 8; EA C2, C4, C6 mục 2, 3 |
| L15 | **Giới hạn E3 đã biết:** fallback nối async bằng `message_id` không khả thi (span PRODUCER không có `message_id`); `drop-m` làm mất `telemetry_silent:identity` ở C6; BARO chỉ dùng metric | Cạnh async chỉ dựng được từ trace (F2, F3); BARO chỉ đổi ở `drop-m` | Bản đăng ký mục 2.3; robustness mục 6 |
| L16 | **Graph và log thiếu một phần:** log của worker là `not_instrumented`; cạnh `scheduler → scheduler-worker` không cùng trace | Ablation log chỉ bỏ được log của service có instrument; graph có thể thiếu cạnh này (RQ1, RQ2) | Bản đăng ký mục 10; robustness mục 6 |
| L17 | **Không có báo động giả nào trên run khỏe** | E1 không có số đo nào phân biệt được bốn detector ở chỉ số chính (1); bản đăng ký mục 2.1 đã nêu trước khả năng này | Phát hiện mục 5, 6 |
| L18 | **C6 dễ với mốc xếp hạng hằng:** thứ tự tie-break đặt `identity` đầu, mốc hằng đúng cả 4 run C6 | Top-1 đúng ở C6 tự nó không chứng tỏ phương pháp dùng telemetry | Case study mục 7, 8; RCA mục 2.2 |
| L19 | **Protocol và bản đăng ký chưa được Đức xác nhận** (giai đoạn tự bắt kịp); review bằng agent, không có GitHub `APPROVED` | Thay đổi sau khi Đức review là phiên bản mới (`final-test-preregistration-v2`), báo như sai lệch | Bản đăng ký, đầu tài liệu; card các task tuần 19–21 |
| L34 | **Không có profile khỏe chuyên biệt** (batch lớn, upload peak, AI job); run khỏe chỉ có `normal-mixed` và `healthy-spike`, 3 run mỗi profile | 0 báo động giả trên run khỏe chỉ nói về hai profile này, không về các mẫu tải bất thường nhưng khỏe | Bản đăng ký mục 9 (điểm 4), 10 (dòng Healthy runs) |

### 6.3. Baseline

| # | Giới hạn | Ảnh hưởng tới cách đọc | Nguồn |
| --- | --- | --- | --- |
| L20 | **`base-manual-auto` không phải người;** E7 (thử nghiệm người) không áp dụng | "Số artifact mở" là số bước của một quy trình tự động, không phải của một SRE thật; không quy đổi thành thời gian người | Bản đăng ký mục 2.4, 8; RCA mục 5; case study mục 5 |
| L21 | **SimpleRCA lệch mặc định** (`k_sigma` 2, chọn trên validation) | Kết quả SimpleRCA là của cấu hình đã chọn, không phải mặc định công bố | Công bố trước điểm 12; RCA mục 2.1, 6 |
| L22 | **Nhiễu dấu phẩy động trong luật 2σ của SimpleRCA** (F12, D12) | Không đổi đúng/sai Top-1, Top-3 ở điều kiện nào; MRR và hạng của SimpleRCA thấp hơn một chút so với luật có dung sai | EA C2, C4, C6 mục 5.1 |
| L23 | **BARO: cột không đổi trước `inject_time` có thể bị RCAEval bỏ** (chưa kiểm); thống kê robust trong `baro()` không lấy được | Không giải thích được đầy đủ vì sao cột độ trễ của dependency bị fault vắng hoặc có điểm thấp (F11) | EA C3 mục 6; EA C2, C4, C6 mục 5 |
| L24 | **Isolation Forest không vượt được ở `course` và `scheduler`** do luật phân vị gộp mọi service | Phát hiện của Isolation Forest ở hai service này dựa vào service khác | Công bố trước điểm 12 |
| L36 | **Bộ ngưỡng tĩnh `loose` có biên hẹp ở C2, C4** (tồn đọng từ tuần 15–20) | Kết quả của ngưỡng tĩnh ở C2, C4 có thể nhạy với đổi nhỏ của ngưỡng; không chọn lại sau freeze | Overview tuần 20, 21 (tồn đọng) |

### 6.4. Đo lường

| # | Giới hạn | Ảnh hưởng tới cách đọc | Nguồn |
| --- | --- | --- | --- |
| L25 | **Máy dùng chung khi đo runtime:** ứng dụng cá nhân mở, swap 4 GiB gần đầy; toàn lệnh lệch trung vị 1,5 % giữa 3 lần lặp, không có lần đo đối chứng khi swap trống | Số tuyệt đối chỉ đúng cho máy và điều kiện này; thứ tự giữa các phương pháp khó bị đổi | [Runtime](final-test-runtime-report-v1.md) mục 7 |
| L26 | **Ranh giới I/O khác nhau:** `rca_runtime_per_incident` chỉ có ở engine, `base-manual-auto`, BARO và không cùng ranh giới I/O; không có peak RSS từng bước; robust z, Isolation Forest không đo; thời gian export không đo lại | So thời gian giữa phương pháp chỉ dùng thời gian bước (cùng ranh giới); `T_engine`, `T_base` không so trực tiếp | Runtime mục 3, 7; case study mục 5, 8 |
| L27 | **Đếm tham số theo `overrides`** bỏ qua tham số cố định trong config riêng của mỗi phương pháp | Cột độ phức tạp của RQ5 đánh giá thấp độ phức tạp cấu hình của mọi phương pháp | Runtime mục 6, 7 |
| L28 | **Cột giải thích của RQ5 và đối chiếu evidence với ground truth chỉ đếm trường có mặt;** không có luật chấm evidence đã đăng ký | Không kết luận được evidence có đúng hay hữu ích | Runtime mục 6; case study mục 8 |
| L29 | **Giá trị trung gian của error analysis có giới hạn:** một số giá trị không lấy được (hệ số thời gian từng đường, thống kê trong `metric_alert`, thống kê robust trong `baro()`); mức detector đọc từ dữ liệu đã freeze, không phát lại detector; dòng thời gian C3 lấy thời điểm client gửi request | Một số cơ chế ghi "chưa kiểm được" (mục 5.2) | EA C3 mục 8; EA C2, C4, C6 mục 9; README `error-analysis/` |
| L30 | **Kiểm leakage có một phần chỉ bằng test:** `prepare` chép `ground-truth.json` cạnh thư mục telemetry; `analyze` đọc `run-manifest.json` (có `spec.fault`) nhưng code chỉ lấy `run_id` và mốc truy vấn | Không kiểm được bằng cách soi output; bằng chứng là 21 test leakage trên đúng code freeze | Sanity check mục 5 |
| L35 | **Overhead của instrumentation chưa đo;** `OTEL_SDK_DISABLED` chưa kiểm chứng | Runtime ở RQ5 là của pipeline phân tích; chi phí thu thập telemetry trên service không có số đo | Bản đăng ký mục 10 (dòng System metrics) |

### 6.5. Phạm vi

| # | Giới hạn | Ảnh hưởng tới cách đọc | Nguồn |
| --- | --- | --- | --- |
| L31 | **E6 (RCAEval RE2) không làm.** Target "nếu kịp"; chỉ có bước tái lập BARO trên 90 case RE2-TT | Không có số đặt cạnh benchmark công khai cho engine | Bản đăng ký mục 8; overview tuần 21 |
| L32 | **C1, C5, C7 không làm** (cần campaign mới); Stretch mức 3 offline không làm | Kết quả chỉ cho bốn case MVP (C2, C3, C4, C6) | Bản đăng ký mục 10 (điều kiện vào campaign); overview tuần 21 |
| L33 | **E8 là một run** | Case study không suy rộng thành kết luận về engine | Case study mục 8 |

### 6.6. Đối chiếu với mục giới hạn của từng nguồn

| Nguồn, mục | Mục giới hạn của nguồn → mục ở đây |
| --- | --- |
| [Phát hiện](final-test-detection-report-v1.md) mục 5 | Ngày log trùng → L1; fault run không độc lập → L5; 3 run khỏe `healthy-spike` cùng kế hoạch → L2; không có báo động giả trên run khỏe → L17, L7; export trace khác split → L11; ngoại lệ đỉnh tải → L4; validation nhỏ → L10. Mục 4 (phạm vi độ thực) → L3 |
| [RCA](final-test-rca-report-v1.md) mục 6 | Ngày log trùng → L1; engine phát triển trên cùng bốn case → L8; C3 dựa vào một tín hiệu → L9; lệch mặc định SimpleRCA → L21; fault run không độc lập → L5; mẫu nhỏ → L6; CI suy biến → L7. Mục 4 (hai giới hạn khi đặt cạnh) → L10, L11; mục 5.3 → D2 |
| [Robustness](final-test-robustness-ablation-report-v1.md) mục 6 | Giới hạn E3 đã biết → L15; output E3 pilot C2 → L12; C6, C3 theo validation → F13, L9, F2; engine phát triển trên cùng bốn case → L8; RQ1, RQ2 → L16; ngày log trùng → L1; không độc lập → L5; mẫu nhỏ → L6; CI rộng 0 → L7; phần chạy bù → D1. Mục 5 (hai loại số đo RQ1) → L13; mục 8 → L14 |
| [Runtime](final-test-runtime-report-v1.md) mục 7 | Máy dùng chung → L25; robust z, Isolation Forest không đo → L26; `rca_runtime_per_incident` 3 phương pháp → L26; không có peak RSS từng bước → L26; export không đo lại → L26; tiêu chí định tính chốt sau E2 → D4; mô tả ranh giới sai → D3. Mục 6 (đếm tham số, cột giải thích) → L27, L28 |
| [Case study](final-test-case-study-c6-v1.md) mục 8 | Một run → L33; C6 dễ với mốc hằng → L18; kế hoạch tải chung ngày log → L1; giải thích P dựng lại (nay đã phát lại) → F13; đối chiếu evidence chỉ đọc tên trường → L28; thời gian máy không cùng ranh giới → L26, L20 |
| [EA C3](final-test-error-analysis-c3-v1.md) mục 8 | Bốn run, ba cùng kế hoạch → L5, L2, L1; engine phát triển trên pilot cùng bốn case → L8; giá trị trung gian → L29; dòng thời gian đọc log tải → L29 |
| [EA C2, C4, C6](final-test-error-analysis-c2-c4-c6-v1.md) mục 9 | Bốn run mỗi case → L5, L1; engine phát triển trên pilot → L8; mức detector đọc từ dữ liệu → L29; ước lượng nhiễu SimpleRCA là phản thực tế → L22; giá trị không lấy được → L29, L23 |
| [Sanity check](final-test-sanity-check-v1.md) | Mục 1 (phạm vi so với card, sự cố vận hành) → D5, D6, D7; mục 2 (thời gian đo lúc máy bận) → D2; mục 5 (leakage) → L30; mục 6 (độ thực, ngày log trùng) → L3, L1, D14 |
| [Bản đăng ký](final-test-preregistration-v1.md) mục 10 (dòng "Giới hạn đã ghi") | Healthy runs → L34, L2; Workload → L3; RQ1 → L13, L16; RQ2 → L16 (C6 có thể không có đóng góp của graph: F13); RQ4/E3 → L15; System metrics → L35 |
| [Bản đăng ký](final-test-preregistration-v1.md) mục 7 (công bố trước) | Điểm 1 → L12; 2 → F13, D10 (P của `identity` ở test bằng 1 ở r2, r3, r5 và bằng 0 ở r4 mà `identity` vẫn hạng 1, bảng `dropm-engine` của EA C2, C4, C6; nên không thành giới hạn riêng); 3 → L11; 4 → L4; 5 → L2; 6, 7 → L10; 8 → L8; 9 → L9; 10 → L1; 11 → L3; 12 → L21, L24; 13 → D15; 14 → L5; 15 → D16 (không phải giới hạn: thủ tục chạy thử trên pilot, output không dùng để chọn gì) |

## 7. Sai lệch so với thủ tục và bản đăng ký (tuần 19–21)

Gom một chỗ mọi sai lệch đã ghi ở các báo cáo và card. "Loại" ghi sai lệch so với gì: bản đăng ký (giả thuyết, luật báo cáo, công bố trước), thủ tục đã freeze (`final-analysis.sh`), card, hay tài liệu.

| # | Sai lệch | Loại | Ảnh hưởng | Nguồn |
| --- | --- | --- | --- | --- |
| D1 | **Chạy bù `compare-rca` cho 4 điều kiện E3 ngoài họ giả thuyết** (`keep50`, `log-no-trace-id`, `drop-m`, `drop-l`): `final-analysis.sh` không gọi, trong khi bản đăng ký mục 2.3 yêu cầu b, c và CI chênh lệch MRR. Chạy đúng lệnh của code freeze trên artifact đã có, output riêng ở `compare/e3-remaining/` | Thủ tục | p và p Holm trong 4 file chỉ là mô tả, không vào bảng nào; không đổi tập run, phương pháp hay config | Robustness mục 1.2; overview tuần 20 |
| D2 | **Thời gian E4 đo lại trên máy rảnh.** Bản đăng ký mục 2.4 định báo `T_engine`, `T_base` từ artifact, nhưng các số đó đo lúc máy bận. Thay bằng benchmark task-05 tuần 20 | Bản đăng ký (nguồn số đo) | Định nghĩa không đổi: vẫn count, mean, median, min, max, không quy đổi thành thời gian người | RCA mục 5.3; runtime mục 4; sanity check mục 2 |
| D3 | **Sửa mô tả luật đo của task-05:** luật đo ghi "gồm khởi động Python" cho các bước và `includes_io` = không cho `rca_runtime_per_incident`; đọc lại code thấy cả hai sai | Card (luật đo) | Chỉ sửa nhãn theo code; ranh giới đo và số đo không đổi | Runtime mục 1.4, 7 |
| D4 | **Tiêu chí hai cột định tính của RQ5 chốt sau khi đã thấy E2:** card yêu cầu chốt trước khi task-03 merge, nhưng task-03 đã merge trước khi task-05 bắt đầu | Card | Tiêu chí chỉ dùng config đã freeze, đối số lệnh và trường có trong output, không dùng kết quả đúng/sai | Runtime mục 7; card task-05 tuần 20 |
| D5 | **Task-06 tuần 19 chạy cả E3, E5** dù card (lập trước bản đăng ký) ghi "không chạy E3/E5": thủ tục đã freeze là một khối, tách ra phải sửa `final-analysis.sh` sau freeze | Card | Cùng code, cùng config thì chạy lúc nào cũng cho cùng output; task-06 không báo kết quả E1–E5 | Sanity check mục 1 |
| D6 | **Hai tiến trình chồng nhau ở run đầu (`attempt1`)** và **một log `analyze` có hạng 1 đã được mở** khi điều tra sự cố. Run đầu chạy lại bằng một tiến trình, rồi `rca-runs` và `evaluate` toàn bộ | Quy ước vận hành | Bản chạy lại trùng nội dung bản cũ (trừ số đo thời gian); không gì được chọn hay đổi theo log đã mở vì code và config đã khóa | Sanity check mục 1, 2 |
| D7 | **Đổi đường dẫn output** từ `evaluations/test-v1/` (card) sang `evaluations/final-test-v1/` (bản đăng ký chỉ định, đường dẫn được phép sau freeze); **chấm độ thực chạy song song với `prepare`** (trái quy ước một lệnh nặng mỗi lúc) | Card; quy ước vận hành | Không ảnh hưởng kết quả; thời gian đo lúc đó không dùng cho RQ5, E4 | Sanity check mục 1 |
| D8 | **Lệch nhỏ so với card case study:** index `predictions-sha256.json` chỉ băm `results/`, nên ground truth và anomaly được kiểm với sha256 trong lineage của artifact; file đặt theo `files/<điều kiện>/<tên ngắn>` vì `.gitignore` bỏ qua `results/` | Card | Mọi file chép vẫn có sha256 kiểm được | Case study mục 9 |
| D9 | **Bản đăng ký mục 2.5 tóm tắt sai báo cáo validation về C3** ("nhờ E, không do graph"); báo cáo validation mục 4 đã ghi C3 phụ thuộc cả E lẫn P. Phát hiện sau khi đã có output | Tài liệu (bản đăng ký) | Không đổi kết luận E5. Báo cáo robustness mục 4 gọi kết quả `e5-no-graph` là "khác validation" dựa trên câu sai này, đã ghi thêm dòng trỏ. Không sửa bản đăng ký (đã freeze) | EA C3 mục 3, 7; robustness mục 4 |
| D10 | **Nhận định trước freeze "P = 1 của C6 ở validation mong manh vì nằm đúng biên 15 s"** (báo cáo validation mục 4.1, bản đăng ký mục 7 điểm 2) không đứng vững về phần biên (F13). Case study viết sai loại mũi tên của đường được ghi, đã sửa | Tài liệu (công bố trước; case study) | Không đổi số nào; P vẫn bằng 1. Tài liệu đã freeze không sửa | EA C2, C4, C6 mục 6; case study mục 0, 3.3 |
| D11 | **Lệch so với card task-03 tuần 21:** giá trị mức detector đọc từ incident record và parquet đã freeze (kiểm sha256 với manifest), không phát lại; ảnh hưởng nhiễu SimpleRCA là tính lại luật, không phát lại | Card | Ghi mức bằng chứng tương ứng (mục 1.2); mỗi cảnh báo tính lại đã khớp cảnh báo phát lại | EA C2, C4, C6 mục 1, 9; card task-03 tuần 21 |
| D12 | **Dấu hiệu lỗi cài đặt ở baseline SimpleRCA:** luật 2σ so sánh số thực không dung sai, nên chuỗi tham chiếu "hằng" khác nhau ở chữ số cuối (std cỡ 1e-19) tạo cảnh báo ở cửa sổ bình thường (F12). **Quyết định của Bách (07/12/2026):** ghi thành sai lệch đã đo, không chạy lại, không `final-test-preregistration-v2`, với điều kiện không kết luận nào đổi ở E2, E3. Task-04 kiểm điều kiện đó ở 6 điều kiện E3 | Bản đăng ký mục 12 (không áp quy trình lỗi cài đặt) | Không run nào đổi đúng/sai Top-1 hay Top-3 ở 7 điều kiện, nên không phép kiểm, b, c hay ΔTop-1, ΔTop-3 nào của SimpleRCA đổi. MRR, chênh lệch MRR (`e2-main`) và ΔMRR (`e3-telemetry`) của SimpleRCA lệch một chút do hạng root cause ở 3–4 run | EA C2, C4, C6 mục 5.1, bảng `simplerca-noise`, `simplerca-noise-e3` |
| D13 | **Mở rộng phát lại SimpleRCA ở task-04** (82 lệnh, 102 file: mọi fault run có incident matched của 6 điều kiện E3) dù card ghi "không chạy lại gì": cần để kiểm điều kiện của D12 | Card | Phát lại code freeze, kiểm trùng prediction; output ở `error-analysis/out/`, không đổi artifact chấm | Card task-04 tuần 21; README `error-analysis/` |
| D14 | **Ngày log trùng dữ liệu phát triển** (L1): phần trùng của nhóm 1 (ngày 30, 43) và việc nền tải trùng dữ liệu phát triển không có trong 15 điểm công bố trước (điểm 10 chỉ ghi ngày 40 ở góc export trace); phát hiện ngày 04/12/2026 sau khi đã có output, trước khi đọc kết quả E1–E5 | Bản đăng ký (công bố trước) | Ghi ở mọi báo cáo kết quả; mức ảnh hưởng chưa đo, không dựng phép đo mới | Sanity check mục 6; phát hiện mục 5; RCA mục 6; robustness mục 6 |
| D15 | **`lineage.dataset_manifest.path`** trong ba config đã freeze là đường dẫn tuyệt đối của worktree cũ (đã công bố trước, sha256 vẫn khớp) | Tài liệu (config đã freeze) | Không ảnh hưởng; không sửa file đã freeze | Công bố trước điểm 13 |
| D16 | **Ghi chú, không phải sai lệch:** thủ tục đã chạy thử trọn trên 2 fault run và 1 run khỏe pilot trước freeze; output không dùng để chọn gì | — | — | Công bố trước điểm 15 |

Không sai lệch nào đổi giả thuyết, họ Holm, phép kiểm, config hay tập run sau `frozen_at`, và không kết luận đăng ký nào đổi.

## 8. Gate M5

Gate M5 (plan v0.4, tuần 21): "Kết quả đủ trả lời RQ1–RQ6 và E1–E5, E8 mà không cần thêm tính năng mới".

### 8.1. Bảng kiểm

| Mục | Có câu trả lời | Câu trả lời | Nguồn |
| --- | --- | --- | --- |
| RQ1 | Có | Không đủ bằng chứng để kết luận khác biệt (E5); mô tả E3 | Mục 3; robustness mục 5 |
| RQ2 | Có | Không đủ bằng chứng để kết luận khác biệt | Mục 3; robustness mục 5 |
| RQ3 | Có | Không đủ bằng chứng để kết luận khác biệt | Mục 3; robustness mục 5 |
| RQ4 | Có | Không đủ bằng chứng để kết luận khác biệt | Mục 2.3, 3; robustness mục 5 |
| RQ5 | Có | Bảng trade-off mô tả | Mục 3; runtime mục 6 |
| RQ6 | Có | E1, E2, E4 và độ ổn định, theo case | Mục 3, 4.2; phát hiện mục 6; RCA mục 7 |
| E1 | Có | Mô tả (16/16, 0 báo động giả trên run khỏe) | Mục 2.1; phát hiện mục 2 |
| E2 | Có | Đạt với SimpleRCA, BARO; không đủ bằng chứng với ngưỡng tĩnh, Max anomaly | Mục 2.2; RCA mục 2 |
| E3 | Có | Không đủ bằng chứng để kết luận khác biệt | Mục 2.3; robustness mục 2 |
| E4 | Có | Mô tả | Mục 2.4; RCA mục 5; runtime mục 4 |
| E5 | Có | Không biến thể nào đạt | Mục 2.5; robustness mục 4 |
| E8 | Có | Case study mô tả | Mục 4.3; case study |

### 8.2. Đối chiếu dòng M5 của plan v0.4 mục 4

Dòng M5: "Campaign chính đã đăng ký trước; RQ1–RQ6 và bằng chứng E1–E5, E8 (ADR-007), ablation, robustness, error analysis hoàn tất; E6 nếu kịp (E7 đã ra khỏi kế hoạch ngày 19/11/2026)".

| Thành phần | Trạng thái | Bằng chứng |
| --- | --- | --- |
| Campaign chính đã đăng ký trước | Đạt | Bản đăng ký viết ngày 02/12/2026 trước run test đầu tiên; freeze `599f9a0`; `freeze.mjs check --allow-test-runs` không lỗi |
| RQ1–RQ6, E1–E5, E8 | Đạt | Mục 8.1 |
| Ablation (E5), robustness (E3) | Đạt | Mục 2.3, 2.5; robustness |
| Error analysis | Đạt | EA C3, EA C2, C4, C6; mọi câu hỏi tuần 20 để lại có câu trả lời hoặc ghi chưa kiểm được (mục 5.2) |
| E6 nếu kịp | Không làm | Target, không bắt buộc (L31) |
| E7 | Không áp dụng | Ra khỏi kế hoạch ngày 19/11/2026 (L20) |

### 8.3. Kết luận

**Gate M5 đạt** theo kiểm của task này; chờ Bách xác nhận khi review PR.
- Mọi RQ và bằng chứng có câu trả lời dẫn tới bảng hoặc mục báo cáo. Nhiều câu trả lời là "không đủ bằng chứng để kết luận khác biệt"; gate đòi kết quả **đủ trả lời**, không đòi giả thuyết đạt.
- Không mục nào cần thêm tính năng. Các chỗ "chưa kiểm được" của error analysis (mục 5.2) là câu hỏi về hành vi của testbed, workload, luật chọn trace của `degrade`, dữ liệu feature hoặc thư viện RCAEval, ghi ở giới hạn, không cần tính năng mới để trả lời RQ.
- Dấu hiệu lỗi cài đặt ở SimpleRCA đã có quyết định (D12), không chặn task-05.
- Gate R điều kiện 5 (Bách tự dựng stack) vẫn mở; không thuộc Gate M5.

## 9. Chuyển sang tuần 22 và tồn đọng

- **Task-05 tuần 21:** đóng băng gói kết quả, gồm tài liệu này và các báo cáo nguồn. Sau đó số liệu cho báo cáo đồ án chỉ lấy từ gói đã đóng băng.
- **Tuần 22 (chương kết quả, limitation):** dùng mục 2 (đăng ký), 4 (mô tả), 5 (khám phá) tách riêng như ở đây; danh sách giới hạn lấy từ mục 6; sai lệch từ mục 7.
- **Mang tiếp, không thành task:** các mục "chưa kiểm được" ở mục 5.2; ảnh hưởng của ngày log trùng (L1) chưa đo; tồn đọng mang từ tuần 15–20 ở overview tuần 21.

## 10. Kiểm và tái lập

```bash
cd aiops-platform/training/evaluations/final-test-v1/report
uv run --project ../../.. python render.py check ../../../../../docs/processed/architecture/final-test-findings-v1.md
```

- `render.py check` kiểm 4 bảng ở mục 2 khớp bảng dựng lại từ artifact.
- Số trích trong văn bản đối chiếu tay với báo cáo nguồn ghi ở từng dòng; các báo cáo nguồn có lệnh kiểm riêng (`render.py check`, `summarize.py --check`, `c3_tables.py --check`, `c246_tables.py --check`, `collect.py --verify`).
- Bảng `simplerca-noise-e3` (D12) nằm ở báo cáo error analysis C2, C4, C6 và được `c246_tables.py --check` kiểm.
