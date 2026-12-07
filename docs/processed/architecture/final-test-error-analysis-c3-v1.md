# Error analysis C3 trên test v1

> **Task:** `task-02_analyze-c3-errors` (tuần 21), [card](../plan/weekly/week-21_2026-12-20_to_2026-12-26/task-02_analyze-c3-errors.md).
>
> **Trạng thái:** viết ngày 07/12/2026. **Toàn bộ tài liệu là phân tích khám phá** (bản đăng ký mục 6): không đổi engine, config, giả thuyết hay kết luận đăng ký, không kiểm định mới.
>
> **Nguồn số liệu:**
> - Giá trị trung gian (cửa sổ, thành phần điểm, evidence, đường giải thích, trace `base-manual-auto` đã đọc, cảnh báo SimpleRCA, điểm BARO) đến từ phát lại có đo bằng code freeze `599f9a0` (task-01; [README](../../../aiops-platform/training/evaluations/final-test-v1/error-analysis/README.md)). Mỗi lần phát lại đã kiểm trùng prediction đã freeze trước khi ghi.
> - Bảng sinh bằng `error-analysis/c3_tables.py` và chép nguyên văn; `c3_tables.py --check` kiểm bảng trong tài liệu này.
> - Số trích từ báo cáo tuần 20 ghi kèm tên bảng của renderer.
>
> **Tài liệu liên quan:**
> - [Báo cáo phát hiện](final-test-detection-report-v1.md) mục 2.3, 3: độ trễ C3.
> - [Báo cáo RCA](final-test-rca-report-v1.md) mục 2.3, 4: C3 theo phương pháp.
> - [Báo cáo robustness và ablation](final-test-robustness-ablation-report-v1.md) mục 2, 3.3, 3.4, 4: C3 khi bớt trace và ở E5.
> - [Báo cáo engine trên validation](rca-engine-validation-report-v1.md) mục 0, 4: C3 ở validation.

## 0. Đọc nhanh

**Fault C3** (ground truth của run): `ai-llm-provider` chậm 30 s ± 5 s trong 900 s. Đây là dependency ngoài mà owner-map quy về `ai`, và chỉ `ai-worker` gọi nó khi chạy job AI. Root cause là `ai`.

1. **Vì sao engine và `base-manual-auto` xếp `ai` đầu, bốn baseline điểm bất thường xếp `ai-worker`.**
   - Mọi cửa sổ `fused` vượt ngưỡng nằm ở `ai-worker`, với tín hiệu chính là độ trễ cạnh `ai-worker → ai-llm-provider`. Luật quy cửa sổ chỉ chuyển cửa sổ của `gateway`, nên cửa sổ này thuộc `ai-worker`; bốn baseline dựa trên điểm cửa sổ vì vậy xếp `ai-worker` đầu.
   - Engine đưa `ai` lên nhờ luật quy dependency về chủ sở hữu: E = 1 từ chính cạnh đó, T = 1 vì onset của `ai` lấy từ các cạnh do `ai-worker` gọi tới dependency của `ai`. Thêm P = 0,8, mũi tên async `ai → ai-worker`.
   - `base-manual-auto` đi theo span CLIENT chậm của `ai-worker` tới `ai-llm-provider` và quy nó về `ai`.
   - Không có bằng chứng độc lập nào từ chính `ai` (A ≈ 0,001). Đây là đúng cơ chế đã thấy ở validation.
2. **Vì sao `e5-no-graph` và `e5-evidence-m` làm cả 4 run trượt.**
   - Cả hai làm P(`ai`) về 0. `e5-evidence-m` cũng vậy vì engine chỉ dùng graph khi có modality trace.
   - Không có P, điểm `ai` (0,434–0,454) dưới `ai-worker` (0,454–0,500).
   - Đây **không phải khác biệt so với validation**: báo cáo validation mục 4 đã tính rằng bỏ P thì `ai` còn 0,44, dưới 0,50 của `ai-worker`. Câu "đúng nhờ E, không do graph" của bản đăng ký mục 2.5 tóm tắt sai báo cáo đó (mục 3).
   - Hai biến thể không cùng cơ chế ở mọi chỗ: `e5-evidence-m` còn mất support trace (V 0,33).
3. **Vì sao bớt trace làm C3 trượt.**
   - Cạnh async `ai → ai-worker` chỉ dựa trên 1–3 trace. Bớt trace thì cạnh mất, P tụt về 0,3 qua cạnh thiết kế; mất hẳn trace thì không có P. Support trace của `ai` cũng về 0 khi còn ít hơn 2 lời gọi chậm.
   - Ở `keep10`, engine trượt r3–r5 với chênh 0,006 điểm. Nó giữ được r2 chỉ nhờ T(`ai-worker`) = 0,77 ở run đó.
   - `base-manual-auto` chỉ có 1–3 trace chậm. Mất hết thì nó lùi về dashboard p95, nơi `identity` cao nhất và `ai` đứng hạng 4.
4. **Độ trễ phát hiện 149–454 s.**
   - Giả thuyết job AI đến muộn đúng, và cụ thể hơn: triệu chứng chỉ có khi `ai-worker` gọi LLM. Mỗi lời gọi chỉ làm 2 cửa sổ vượt ngưỡng, còn incident cần chuỗi 4 cửa sổ.
   - Độ trễ bằng thời điểm cửa sổ đầu của chuỗi 4 cửa sổ, cộng 85 s (100 s ở r5). Job AI đầu tiên đến ở giây 41, 153, 320 sau khi fault bắt đầu (r2–r4).
   - Run r5 và run validation chậm hơn vì job đầu tiên chỉ gọi LLM 1 lần và không có lời gọi nào khác trong 120 s sau đó (r4 cũng có job đầu gọi 1 lần nhưng job kế đến ngay sau).
5. **SimpleRCA và BARO.**
   - SimpleRCA đếm metric cảnh báo theo service; nhiễu cảnh báo ở 7–10 service lấn tín hiệu của fault. Nó chỉ đúng ở r4, khi chính `ai` có 10 cảnh báo.
   - Trong điểm của BARO không còn cột độ trễ nào của `ai-llm-provider`. Nó đúng ở r2, r3 vì `ai_cpu` có điểm cao nhất, và trượt khi `ai-worker_cpu` cao nhất; đúng hay trượt không đến từ tín hiệu độ trễ LLM.

**Không thấy dấu hiệu lỗi cài đặt:** mọi hành vi trên khớp luật đã freeze và đã ghi trong config. Phát hiện cần chuyển sang findings (task-04) ở mục 7.

## 1. Dữ liệu và cách đọc

- **Run:** 4 fault run C3 (lần lặp 2–5). Lần lặp 2–4 cùng kế hoạch tải `moodle-normal-mixed-k4-test-v1`, chỉ khác seed (3001–3003); lần lặp 5 ở cao điểm `moodle-healthy-spike-k4-test-v1`, seed 3004 (công bố trước điểm 14).

  | Slot | Run | Incident matched (`rq4-full`) |
  | --- | --- | --- |
  | `test-c3-normal-mixed-r2` | `test-c3-normal-mixed-s3001-20261202t195552z` | `inc-45e0b0b58573964a` |
  | `test-c3-normal-mixed-r3` | `test-c3-normal-mixed-s3002-20261203t000856z` | `inc-5ff7e4073aec436f` |
  | `test-c3-normal-mixed-r4` | `test-c3-normal-mixed-s3003-20261203t044250z` | `inc-248c07bf088df67a` |
  | `test-c3-healthy-spike-r5` | `test-c3-healthy-spike-s3004-20261202t133659z` | `inc-6456d58eed3b5ed3` |

  Incident matched đọc từ `runs[].matched_incident_id` của `rca/<điều kiện>/rca-engine.json`. Ở `rq4-trace-keep10` và `rq4-drop-t`, r4 có incident matched khác (`inc-87680369067b4c24`, của artifact suy giảm).
- **Phát lại** (`error-analysis/out/`):
  - `rq4-full` với 8 phương pháp;
  - `e5-no-graph`, `e5-evidence-m`, `e5-evidence-mt` với engine;
  - `rq4-trace-keep50`, `rq4-trace-keep10`, `rq4-drop-t` với engine và `base-manual-auto`;
  - run validation C3 với engine. Code `599f9a0` trùng prediction validation sinh tại `2459c5c`.

  Mọi lần phát lại trùng prediction (`verdict`, `ranking`, điểm, thành phần; `model.inputs`).
- **Dòng thời gian phát hiện** (mục 5) đọc từ ground truth, log tải, span và cửa sổ `fused` bằng `error-analysis/c3_delay.py`. Phần này chỉ đọc dữ liệu, không gọi code pipeline.
- **Cách đọc:** mỗi điểm ghi cơ chế quan sát được kèm giá trị dẫn chứng, rồi chỗ chưa kiểm được. Bốn run không đủ để ước lượng tần suất của cơ chế; tài liệu mô tả đúng các run này.

## 2. Điểm 1: vì sao `ai` đứng đầu ở engine và `base-manual-auto`

<!-- c3-table:engine-full -->
**Engine ở `rq4-full`: cửa sổ vượt ngưỡng và thành phần điểm của `ai`, `ai-worker`**

| Run | Cửa sổ vượt ngưỡng hoặc im lặng: service, `top_key` → candidate nhận | `ai`: A, T, P, E, V | Điểm `ai` | `ai-worker`: A, T, P, E, V | Điểm `ai-worker` | Hạng `ai` |
| --- | --- | --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | 4 ở `ai-worker`, `edge.duration_p95@ai-worker\|ai-llm-provider` → `ai-worker` | A 0,00, T 1,00, P 0,80, E 1,00, V 0,40 | 0,600 | A 1,00, T 0,77, P 0,00, E 0,00, V 0,00 | 0,454 | 1 |
| test-c3-normal-mixed-r3 | 4 ở `ai-worker`, `edge.duration_p95@ai-worker\|ai-llm-provider` → `ai-worker` | A 0,00, T 1,00, P 0,80, E 1,00, V 0,47 | 0,607 | A 1,00, T 1,00, P 0,00, E 0,00, V 0,00 | 0,500 | 1 |
| test-c3-normal-mixed-r4 | 4 ở `ai-worker`, `edge.duration_p95@ai-worker\|ai-llm-provider` → `ai-worker` | A 0,00, T 1,00, P 0,80, E 1,00, V 0,53 | 0,614 | A 1,00, T 1,00, P 0,00, E 0,00, V 0,00 | 0,500 | 1 |
| test-c3-healthy-spike-r5 | 4 ở `ai-worker`, `edge.duration_p95@ai-worker\|ai-llm-provider` → `ai-worker` | A 0,00, T 1,00, P 0,80, E 1,00, V 0,47 | 0,607 | A 1,00, T 1,00, P 0,00, E 0,00, V 0,00 | 0,500 | 1 |
| validation C3 | 4 ở `ai-worker`, `edge.duration_p95@ai-worker\|ai-llm-provider` → `ai-worker` | A 0,00, T 1,00, P 0,80, E 1,00, V 0,40 | 0,600 | A 1,00, T 1,00, P 0,00, E 0,00, V 0,00 | 0,500 | 1 |

- Điểm = 0,3·A + 0,2·T + 0,2·P + 0,2·E + 0,1·V (cờ của `rca-engine.v1`); thành phần làm tròn 2 chữ số, điểm 3 chữ số.
- Nguồn: `error-analysis/out/<đích>/<run>/rca-engine/<incident>.json` (`windows`, `components`, `combined_scores`, `order`); validation: run `validation-c3-normal-mixed-s2001-20261123t193231z`.
<!-- /c3-table:engine-full -->

<!-- c3-table:ai-evidence -->
**Evidence của `ai` ở `rq4-full` (kho evidence trước khi chọn)**

| Slot | Metric vượt ngưỡng quy về `ai` (khóa, bên báo, z) | Nhóm trace quy về `ai` | Support theo modality | Mechanism, dependency |
| --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | `edge.duration_p95@ai-worker\|ai-llm-provider` (bên báo `ai-worker`, z 999,5); `edge.duration_p95@ai-worker\|ai-postgres` (bên báo `ai-worker`, z 3,5) | span client của `ai-worker` tới `ai-llm-provider`: 1 trace | metrics 1,00, traces 0,20, logs 0,00 | `dependency_latency`, `ai-llm-provider` |
| test-c3-normal-mixed-r3 | `edge.duration_p95@ai-worker\|ai-llm-provider` (bên báo `ai-worker`, z 999,5) | span client của `ai-worker` tới `ai-llm-provider`: 2 trace | metrics 1,00, traces 0,40, logs 0,00 | `dependency_latency`, `ai-llm-provider` |
| test-c3-normal-mixed-r4 | `edge.duration_p95@ai-worker\|ai-llm-provider` (bên báo `ai-worker`, z 999,5) | span client của `ai-worker` tới `ai-llm-provider`: 3 trace | metrics 1,00, traces 0,60, logs 0,00 | `dependency_latency`, `ai-llm-provider` |
| test-c3-healthy-spike-r5 | `edge.duration_p95@ai-worker\|ai-llm-provider` (bên báo `ai-worker`, z 999,5) | span client của `ai-worker` tới `ai-llm-provider`: 2 trace | metrics 1,00, traces 0,40, logs 0,00 | `dependency_latency`, `ai-llm-provider` |

- Không có nhóm log nào quy về `ai` ở 4 run.
- Nguồn: `evidence_pool`, `evidence` của `error-analysis/out/rq4-full/<run>/rca-engine/<incident>.json`.
<!-- /c3-table:ai-evidence -->

**Cơ chế quan sát được** (phân tích khám phá):

- **Triệu chứng chỉ ở `ai-worker`.** Mọi cửa sổ `fused` vượt ngưỡng trong cửa sổ phân tích có `top_key` là `edge.duration_p95@ai-worker|ai-llm-provider`. Đó là độ trễ của lời gọi do `ai-worker` báo.
  - Luật quy cửa sổ (`attribute`) chỉ chuyển cửa sổ của `gateway` về candidate phía sau. Cửa sổ của một candidate luôn thuộc chính nó, nên 4 cửa sổ thuộc `ai-worker`.
  - Vì vậy A(`ai-worker`) = 1, còn A(`ai`) chỉ 0,0007–0,0014: các cửa sổ của chính `ai` không vượt ngưỡng.
  - Bốn baseline dựa trên điểm cửa sổ (Max anomaly, Earliest anomaly, ngưỡng tĩnh, Graph-aware simple) dùng cùng luật quy này, nên xếp `ai-worker` đầu ở cả 4 run. `ai` đứng hạng 10 ở ngưỡng tĩnh và Earliest anomaly, hạng 2–3 ở Max anomaly, hạng 3 ở Graph-aware simple (báo cáo RCA mục 2.3; hạng từng run ở bảng `rca-per-run`).
- **Engine đưa `ai` lên nhờ ba thành phần:**
  - **E(`ai`) = 1:** cạnh `ai-worker → ai-llm-provider` có z 999,5. Owner-map quy dependency `ai-llm-provider` về `ai`, nên E thuộc `ai`; `mechanism` là `dependency_latency`, dependency là `ai-llm-provider`.
  - **T(`ai`) = 1:** onset của `ai` là cửa sổ sớm nhất của một cạnh thuộc `ai` có z vượt ngưỡng sàn. Ở r3–r5 đó là cạnh tới `ai-llm-provider`; ở r2 là cạnh `ai-worker → ai-postgres` (z 3,5, cửa sổ 20:15:00), sớm hơn cạnh LLM 45 s (mục 4).
  - **P(`ai`) = 0,8:** mũi tên async `ai → ai-worker` (prior 0,8) giải thích triệu chứng duy nhất là `ai-worker`.
  - **V(`ai`) 0,40–0,53:** metric 1, trace 0,2–0,6, log 0.

  `ai-worker` có A = 1, T 0,77–1, còn P, E, V đều 0: không metric nào vượt ngưỡng quy về nó (kho metric trống). Điểm `ai` 0,600–0,614, `ai-worker` 0,454–0,500.
- **`base-manual-auto`** đọc 1–3 trace chậm. Ở mỗi trace, span kết luận là span CLIENT của `ai-worker` tới `ai-llm-provider` (32,6–34,8 s), và owner-map quy span đó về `ai` (bảng mục 4). Cùng một luật quy về chủ sở hữu như engine.
- **Có đúng cơ chế ở validation không:** có. Phát lại run validation C3 cho cùng mẫu cửa sổ và gần như cùng thành phần (dòng validation của bảng đầu: `ai` 0,600, `ai-worker` 0,500), khớp mô tả của báo cáo validation mục 0 (công bố trước điểm 9).
- **Có bằng chứng độc lập từ `ai` không:** không.
  - Mọi metric quy về `ai` là cạnh do `ai-worker` báo: `ai-worker → ai-llm-provider`, và ở r2 thêm `ai-worker → ai-postgres` (z 3,5).
  - Mọi trace quy về `ai` là span CLIENT của `ai-worker`. Không có nhóm log nào.
  - Cùng tín hiệu độ trễ đó vừa tạo A, T của `ai-worker`, vừa tạo E, P và phần lớn V của `ai`; T của `ai` cũng từ nó, trừ ở r2 (cạnh `ai-postgres` cùng do `ai-worker` gọi).

**Chưa kiểm được:** vì sao trong 4 run, không cửa sổ nào của chính `ai` vượt ngưỡng (API của `ai` chỉ tạo job và trả trạng thái). Phát lại chỉ cho thấy A(`ai`) rất nhỏ, không cho biết `ai` có bị ảnh hưởng thật hay không.

## 3. Điểm 2: `e5-no-graph` và `e5-evidence-m`

<!-- c3-table:engine-variants -->
**Engine theo đích: P và V của `ai`, điểm `ai` so với `ai-worker`, hạng `ai`**

| Đích | `test-c3-normal-mixed-r2` | `test-c3-normal-mixed-r3` | `test-c3-normal-mixed-r4` | `test-c3-healthy-spike-r5` |
| --- | --- | --- | --- | --- |
| `rq4-full` | P 0,80 (mũi tên async); V 0,40; 0,600 so với 0,454; hạng 1 | P 0,80 (mũi tên async); V 0,47; 0,607 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,53; 0,614 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,47; 0,607 so với 0,500; hạng 1 |
| `e5-no-graph` | P 0,00 (ablation: graph tắt); V 0,40; 0,440 so với 0,454; hạng 2 | P 0,00 (ablation: graph tắt); V 0,47; 0,447 so với 0,500; hạng 2 | P 0,00 (ablation: graph tắt); V 0,53; 0,454 so với 0,500; hạng 2 | P 0,00 (ablation: graph tắt); V 0,47; 0,447 so với 0,500; hạng 2 |
| `e5-evidence-m` | P 0,00 (ablation modality: không có trace để dựng graph); V 0,33; 0,434 so với 0,454; hạng 2 | P 0,00 (ablation modality: không có trace để dựng graph); V 0,33; 0,434 so với 0,500; hạng 2 | P 0,00 (ablation modality: không có trace để dựng graph); V 0,33; 0,434 so với 0,500; hạng 2 | P 0,00 (ablation modality: không có trace để dựng graph); V 0,33; 0,434 so với 0,500; hạng 2 |
| `e5-evidence-mt` | P 0,80 (mũi tên async); V 0,40; 0,600 so với 0,454; hạng 1 | P 0,80 (mũi tên async); V 0,47; 0,607 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,53; 0,614 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,47; 0,607 so với 0,500; hạng 1 |
| `rq4-trace-keep50` | P 0,30 (mũi tên shared-resource); V 0,33; 0,494 so với 0,454; hạng 1 | P 0,80 (mũi tên async); V 0,33; 0,594 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,40; 0,600 so với 0,500; hạng 1 | P 0,80 (mũi tên async); V 0,40; 0,600 so với 0,500; hạng 1 |
| `rq4-trace-keep10` | P 0,30 (mũi tên shared-resource); V 0,33; 0,494 so với 0,454; hạng 1 | P 0,30 (mũi tên shared-resource); V 0,33; 0,494 so với 0,500; hạng 2 | P 0,30 (mũi tên shared-resource); V 0,33; 0,494 so với 0,500; hạng 2 | P 0,30 (mũi tên shared-resource); V 0,33; 0,494 so với 0,500; hạng 2 |
| `rq4-drop-t` | P không (không có graph); V 0,33; 0,434 so với 0,454; hạng 2 | P không (không có graph); V 0,33; 0,434 so với 0,500; hạng 2 | P không (không có graph); V 0,33; 0,434 so với 0,500; hạng 2 | P không (không có graph); V 0,33; 0,434 so với 0,500; hạng 2 |

- Ở từng run, giữa các đích: A(`ai`) luôn dưới 0,01; T, E của `ai` và A, T, E của `ai-worker` không đổi; P(`ai-worker`) bằng 0 hoặc không tính được (script kiểm; giá trị ở bảng trước). Chỉ ghi phần đổi. P = 0 hoặc không tính được thì góp 0.
- `e5-evidence-mt`: bỏ log khỏi evidence, giữ metric và trace.
- Ở `rq4-trace-keep10` và `rq4-drop-t`, `test-c3-normal-mixed-r4` có incident matched khác `rq4-full` (incident của artifact suy giảm).
- Nguồn: `error-analysis/out/<đích>/<run>/rca-engine/<incident>.json`.
<!-- /c3-table:engine-variants -->

**Cơ chế quan sát được** (phân tích khám phá):

- **P giữ biên của `ai`.**
  - Ở `rq4-full`, P góp 0,2 × 0,8 = 0,16 vào điểm `ai`, trong khi biên của `ai` so với `ai-worker` chỉ 0,107–0,146.
  - Bỏ P, điểm `ai` còn 0,440–0,454 ở `e5-no-graph`, dưới điểm `ai-worker` (0,454–0,500) ở cả 4 run. Ở r2, chênh 0,014.
- **`e5-evidence-m` cũng làm P = 0:**
  - Biến thể này bỏ trace và log khỏi evidence. Code engine chỉ dùng P khi `traces` thuộc tập modality của evidence, theo luật của protocol mục 10.1 (biến thể modality không có trace thì P không được dùng trace): ghi chú "ablation modality: không có trace để dựng graph (P = 0)".
  - V của `ai` còn 0,33 (chỉ metric), điểm 0,434. Vì vậy `e5-evidence-m` trượt đúng như `e5-no-graph`, không phải vì mất item evidence trace.
  - `e5-evidence-mt` giữ trace, bỏ log: không đổi gì, vì log không góp gì ở C3.
- **Ứng viên hạng 1 ở cả hai biến thể:** `ai-worker`, ở cả 4 run.
- **P, trace, log đóng góp bao nhiêu ở `rq4-full`:**
  - P góp 0,16.
  - Trace chỉ góp qua V: 0,1 × (0,2–0,6) / 3, tức 0,007–0,020.
  - Log góp 0.
- **Vì sao "khác validation": không khác.**
  - Bản đăng ký mục 2.5 ghi rằng ở C3 engine đúng "nhờ luật quy bằng chứng dependency về chủ sở hữu (thành phần E), không do graph (mục 0 của báo cáo đó)". Báo cáo robustness mục 4 vì vậy gọi kết quả `e5-no-graph` trên test là khác biệt so với mẫu validation.
  - Nhưng chính báo cáo validation, mục 4 (đoạn C3), đã tính: "bỏ P thì `ai` còn 0,44, bỏ E thì còn 0,40, đều dưới 0,50 của `ai-worker`. Nên kết quả C3 phụ thuộc cả E lẫn P". Nó cũng ghi rằng trên pilot, tắt graph làm `ai-worker` vượt lên đầu.
  - Phát lại run validation C3 cho P(`ai`) = 0,8 và biên 0,100 (test: 0,107–0,146). Vậy test lặp lại đúng cơ chế validation; câu của bản đăng ký là tóm tắt sai.
  - Không sửa bản đăng ký (tài liệu đã freeze). Kết luận đăng ký của E5 không đổi (b = 4, c = 0, p Holm 0,6250; bảng `e5-family`). Báo cáo robustness mục 4 được ghi thêm một dòng trỏ tới mục này.

**Chưa kiểm được:** không phát lại `e5-no-graph` trên run validation, vì thủ tục validation không chạy E5. Điểm 0,44 là phép tính của báo cáo validation từ thành phần, không phải một lần chạy.

## 4. Điểm 3: các run C3 trượt khi bớt trace

Báo cáo robustness mục 2, 3.3 (hạng đọc từ `runs[].predicted_rank` của `rca/<điều kiện>/{rca-engine,base-manual-auto}.json`; b, c ở bảng `e3-family`, `e3-remaining`):
- `rq4-trace-keep10`: engine trượt r3–r5 (hạng 2); `base-manual-auto` trượt cả 4 run (hạng 4).
- `rq4-trace-keep50`: `base-manual-auto` trượt r2 (hạng 4).
- `rq4-drop-t`: cả hai trượt cả 4 run.

<!-- c3-table:async-edge -->
**Cạnh async `ai → ai-worker` trong graph engine dựng cho incident matched**

| Điều kiện | `test-c3-normal-mixed-r2` | `test-c3-normal-mixed-r3` | `test-c3-normal-mixed-r4` | `test-c3-healthy-spike-r5` |
| --- | --- | --- | --- | --- |
| `rq4-full` | 1 trace | 2 trace | 3 trace | 3 trace |
| `rq4-trace-keep50` | không có | 1 trace | 1 trace | 2 trace |
| `rq4-trace-keep10` | không có | không có | không có | không có |

- Graph dựng từ span trong 600 s trước `detected_at`; `trace_calls` là số trace quan sát được cạnh. `explaining_arcs` chỉ dùng cạnh async đã quan sát; không có cạnh thì đường giải thích dùng cạnh thiết kế shared-resource `ai ↔ ai-worker` (prior 0,3).
- Nguồn: `graph_edges` (`observed`, `trace_calls`) của `error-analysis/out/<điều kiện>/<run>/rca-engine/<incident>.json`.
<!-- /c3-table:async-edge -->

<!-- c3-table:manual -->
**`base-manual-auto` theo điều kiện: trace đã đọc, phiếu và hạng**

| Điều kiện | `test-c3-normal-mixed-r2` | `test-c3-normal-mixed-r3` | `test-c3-normal-mixed-r4` | `test-c3-healthy-spike-r5` |
| --- | --- | --- | --- | --- |
| `rq4-full` | 1 trace lỗi/chậm, đọc 1, phiếu `ai` 1; hạng 1 `ai`; hạng `ai` 1 | 2 trace lỗi/chậm, đọc 2, phiếu `ai` 2; hạng 1 `ai`; hạng `ai` 1 | 3 trace lỗi/chậm, đọc 3, phiếu `ai` 3; hạng 1 `ai`; hạng `ai` 1 | 2 trace lỗi/chậm, đọc 2, phiếu `ai` 2; hạng 1 `ai`; hạng `ai` 1 |
| `rq4-trace-keep50` | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,020); hạng 1 `identity`; hạng `ai` 4 | 1 trace lỗi/chậm, đọc 1, phiếu `ai` 1; hạng 1 `ai`; hạng `ai` 1 | 1 trace lỗi/chậm, đọc 1, phiếu `ai` 1; hạng 1 `ai`; hạng `ai` 1 | 1 trace lỗi/chậm, đọc 1, phiếu `ai` 1; hạng 1 `ai`; hạng `ai` 1 |
| `rq4-trace-keep10` | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,020); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,019); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,019); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,005); hạng 1 `identity`; hạng `ai` 4 |
| `rq4-drop-t` | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,020); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,019); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,019); hạng 1 `identity`; hạng `ai` 4 | 0 trace lỗi/chậm → dashboard `p95_seconds` (`identity` 0,048, `ai` 0,005); hạng 1 `identity`; hạng `ai` 4 |

- Mọi trace đã đọc có span kết luận là span CLIENT của `ai-worker` tới `ai-llm-provider` (dài 32,6–34,8 s), phiếu cho `ai` theo owner-map (script kiểm).
- Nguồn: `examined_traces`, `votes`, `fallback`, `dashboard_metric` của `error-analysis/out/<điều kiện>/<run>/base-manual-auto/<incident>.json`; hạng: `runs[].candidate_ranking`, `.predicted_rank` của `rca/<điều kiện>/base-manual-auto.json`.
<!-- /c3-table:manual -->

**Cơ chế quan sát được ở engine** (phân tích khám phá; dòng `rq4-trace-*`, `rq4-drop-t` của bảng mục 3):

- **Hai thứ mất theo trace.**
  - **Cạnh async.** Ở `rq4-full`, cạnh `ai → ai-worker` dựa trên 1, 2, 3, 3 trace (r2–r5). Bớt trace thì cạnh mất: ở `keep50` mất ở r2 (chỉ có 1 trace), ở `keep10` mất ở cả 4 run. Khi không có cạnh, đường giải thích `ai → ai-worker` đi qua cạnh thiết kế shared-resource (prior 0,3), nên P = 0,3.
  - **Support trace của `ai`.** Engine đếm span chậm vượt mức kỳ vọng (5% số span của thực thể), làm tròn xuống, rồi chia cho 5 (`_traces` của `evidence.py`). Một lời gọi chậm đơn lẻ vì vậy cho 0. Ở `rq4-full`, r2 có 0,2 vì trace duy nhất của nó chứa 2 lời gọi chậm. Ở `keep50` cả 4 run còn trace chậm nhưng support trace về 0 ở r2, r3 (r3 còn 1 trace với 1 lời gọi) và 0,2 ở r4, r5; ở `keep10` về 0 ở cả 4 run. V còn 0,33 khi support trace bằng 0.
- **`keep50`:** r3–r5 giữ cạnh async (P 0,8) và đúng. r2 còn P 0,3 nhưng vẫn đúng: 0,494 so với 0,454.
- **`keep10`:** P 0,3 ở cả 4 run, điểm `ai` 0,494.
  - r3–r5 trượt vì `ai-worker` có 0,500, chênh 0,006.
  - r2 giữ hạng 1 vì `ai-worker` chỉ có 0,454, do T(`ai-worker`) = 0,77 ở run này. Onset của `ai` ở r2 là cửa sổ 20:15:00, đến từ cạnh `ai-worker → ai-postgres` (z 3,5), sớm hơn triệu chứng `ai-worker` (20:15:45) 45 s. Lệch đó vượt dung sai 15 s, nên T(`ai-worker`) = 1 − (45 − 15) / 130 = 0,77.
  - Ở r3–r5 onset của `ai` trùng onset triệu chứng, nên T(`ai-worker`) = 1. Đúng hay trượt ở `keep10` vì vậy phụ thuộc vào một tín hiệu cạnh nhỏ không thuộc độ trễ LLM.
  - Ở r4, `keep10` và `drop-t` có incident matched khác `rq4-full`: `inc-87680369067b4c24`, mở bởi chuỗi trên khóa `edge.duration_p95@ai-worker|ai-worker-media` từ cửa sổ 05:05:15, `detected_at` 05:08:25 (30 s sớm hơn `rq4-full`). Cửa sổ đầu của nó (`top_key` là cạnh `ai-worker → ai-postgres`) thuộc `ai-worker`, nên onset của `ai` và của triệu chứng `ai-worker` cùng là 05:05:15 và T(`ai-worker`) = 1. Cùng loại tín hiệu nhỏ như r2, nhưng ở đây nó không giúp `ai`.
- **`drop-t`:** không có trace nên không có graph, P không tính được (góp 0). Điểm `ai` 0,434, dưới `ai-worker` ở cả 4 run.
- **Engine vẫn giữ `ai` ở hạng 2,** vì E(`ai`) = 1 đến từ metric cạnh, không cần trace.

**Cơ chế quan sát được ở `base-manual-auto`:**

- Ở `rq4-full`, nó chỉ có 1–3 trace lỗi/chậm trong cửa sổ, đều là trace của job AI. Mỗi trace kết luận `ai`.
- Bớt trace thì các trace này mất:
  - `keep50` mất trace duy nhất của r2;
  - `keep10` và `drop-t` không còn trace lỗi/chậm nào ở cả 4 run.
- Không có phiếu thì nó lùi về dashboard p95. Ở đó `identity` cao nhất (0,048 s), còn `ai` chỉ 0,005–0,020 s vì API của `ai` không chậm. `ai` đứng hạng 4.
- Khác engine, nó không còn tín hiệu nào chỉ về `ai`, vì luật quy về chủ sở hữu của nó chỉ áp lên span.

**Thành phần, evidence hay trace nào mất, theo từng phương pháp:**
- Engine mất mũi tên async (P 0,8 → 0,3 hoặc không có) và support trace (V → 0,33). Nó giữ E, T của `ai` từ metric cạnh.
- `base-manual-auto` mất toàn bộ trace chậm của job AI, tức nguồn kết luận duy nhất của nó.

**Chưa kiểm được:** bớt trace ở E3 chọn trace theo luật của `degrade`. Tài liệu này không kiểm trace nào được giữ ở từng run, chỉ đọc kết quả sau khi bớt.

## 5. Điểm 4: độ trễ phát hiện C3

Độ trễ `fused` của C3 ở lần lặp 2–5 là 149,1; 264,9; 434,4; 454,5 s (báo cáo phát hiện, bảng `e1-per-run`); validation là 737 s (detection-validation-report-v1 mục 8.3).

<!-- c3-table:delay -->
**Dòng thời gian phát hiện C3 (giây tính từ `fault_start`, tới `detected_at`)**

| Run | Seed; `fault_start` sau `workload_start` | Job AI đầu tiên của run: giây sau `workload_start` (phiên) | Độ trễ | Job AI tạo tới `detected_at` (`POST …/ai-jobs`) | Lời gọi `ai-llm-provider`: bắt đầu–kết thúc (trace) | Cửa sổ `ai-worker` vượt ngưỡng với khóa của incident (bắt đầu) | Cửa sổ đầu của chuỗi mở incident |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | 3001; 1080 | 1121 (instructors-2) | 149,1 | 41, 126 | 41–74 (f22c); 74–107 (f22c); 126–161 (5871) | 64, 79, 94, 109, 139 | 64 |
| test-c3-normal-mixed-r3 | 3002; 1080 | 1233 (instructors-10) | 264,9 | 153, 224 | 154–187 (bf5c); 187–219 (bf5c); 224–259 (229b) | 180, 195, 210, 225, 255 | 180 |
| test-c3-normal-mixed-r4 | 3003; 1080 | 1400 (instructors-11) | 434,4 | 320, 356, 387 | 321–354 (895d); 356–389 (e6e0); 387–422 (8218); 389–422 (e6e0) | 349, 364, 379, 394, 409, 424 | 349 |
| test-c3-healthy-spike-r5 | 3004; 1200 | 1364 (instructors-16) | 454,5 | 164, 341, 382 | 164–197 (094f); 341–374 (7527); 383–417 (0f0f); 417–450 (0f0f) | 189, 204, 354, 369, 399, 414, 444 | 354 |
| validation-c3 | 2001; 1080 | 1512 (instructors-11) | 736,5 | 432, 627 | 432–465 (f00f); 627–660 (69c0); 660–695 (69c0) | 457, 472, 652, 667, 682, 697 | 652 |

- Khóa: `edge.duration_p95@ai-worker|ai-llm-provider`. Incident mở khi chuỗi của khóa có 4 cửa sổ vượt, hai cửa sổ liên tiếp của chuỗi kết thúc cách nhau không quá 120 s (`persistence_windows`, `max_chain_gap_seconds` của `incident-e1-v1`); `detected_at` = cuối cửa sổ thứ 4 + 10 s.
- Lời gọi cùng trace là cùng một job. Độ trễ của 4 run test trùng `detection_delay_seconds` của `rca/rq4-full/detection.json` (script kiểm).
- Nguồn: `error-analysis/out/c3-detection-delay.json` (`c3_delay.py`).
<!-- /c3-table:delay -->

**Cơ chế quan sát được** (phân tích khám phá):

- **Triệu chứng chỉ có khi job AI chạy.**
  - Fault làm `ai-llm-provider` chậm suốt 900 s, nhưng chỉ lời gọi LLM của `ai-worker` mới lộ độ trễ đó. Lời gọi chỉ có khi một phiên instructor tạo job AI (`POST …/ai-jobs`).
  - Mỗi lời gọi dài khoảng 33 s. Một lời gọi đơn lẻ chỉ làm 2 cửa sổ 30 s (bước 15 s) vượt ngưỡng (r5 giây 189, 204; validation giây 457, 472). Khóa này là histogram độ trễ dependency do `ai-worker` báo; cửa sổ không có lời gọi nào được ghi nhận vào histogram thì không có dữ liệu cho khóa, nên không cắt chuỗi.
- **Incident cần 4 cửa sổ** trên cùng khóa, hai cửa sổ liên tiếp kết thúc cách nhau không quá 120 s. Vì vậy một lời gọi đơn lẻ không đủ; cần hai lời gọi gần nhau, trong cùng job (2 lời gọi, cùng trace) hoặc ở hai job liền nhau.
  - **r2:** job đầu đến ở giây 41 và gọi LLM 2 lần liên tiếp. Chuỗi bắt đầu ở cửa sổ giây 64, phát hiện ở giây 149.
  - **r3:** job đầu ở giây 153, 2 lời gọi. Chuỗi từ 180, phát hiện ở 265.
  - **r4:** job đầu ở giây 320 chỉ gọi 1 lần, job thứ hai đến ở giây 356, đủ nối chuỗi từ 349. Phát hiện ở 434.
  - **r5:** job đầu ở giây 164 chỉ gọi 1 lần, cho 2 cửa sổ (189, 204). Lời gọi kế bắt đầu ở giây 341; cửa sổ vượt kế tiếp (354) kết thúc sau cửa sổ 204 tới 150 s, quá 120 s, nên chuỗi bắt đầu lại từ 354. Phát hiện ở 454, thêm 15 s vì một cửa sổ không có dữ liệu ở giữa chuỗi.
  - **Validation:** cùng mẫu với r5. Job đầu ở giây 432 chỉ gọi 1 lần; job sau ở giây 627 gọi 2 lần; phát hiện ở 737. Báo cáo detection validation mục 8.3 ước lời gọi đầu ở khoảng giây 470 từ cuối cửa sổ; span cho thấy nó chạy từ giây 432 tới 465.
- **Từ cửa sổ đầu của chuỗi tới `detected_at`** là 85 s khi 4 cửa sổ liền nhau (r2–r4, validation): cửa sổ thứ 4 bắt đầu sau 45 s, dài 30 s, cộng 10 s chờ dữ liệu. Ở r5 là 100 s vì chuỗi có một cửa sổ trống.
- **Vì sao ba lần lặp cùng kế hoạch lại khác nhau:** fault bắt đầu cùng mốc 1080 s sau `workload_start`. Nhưng job AI đầu tiên của cả run đến ở giây 1121, 1233, 1400, do các phiên instructor khác nhau tạo (`instructors-2`, `-10`, `-11`). Không run nào có job AI trước khi fault bắt đầu.
  - Độ trễ vì vậy do lúc job AI đến và số lời gọi LLM của job, cộng luật persistence của incident, quyết định; không phải do detector chậm nhận ra tín hiệu (cửa sổ đầu tiên có lời gọi LLM đã vượt ngưỡng).
  - Giả thuyết đã ghi ("job AI đến muộn như ở validation") đúng. Điều kiện cụ thể hơn là phải có hai lời gọi LLM gần nhau.

**Chưa kiểm được:**
- Vì sao seed khác lại đổi phiên tạo job AI đầu tiên và thời điểm của nó. Không đọc cơ chế lập lịch của k6 ở đây.
- Vì sao có job gọi LLM 1 lần, có job gọi 2 lần.

## 6. Điểm 5: SimpleRCA và BARO ở C3

Báo cáo RCA, bảng `rca-per-run`: SimpleRCA trượt r2, r3, r5 (hạng 6, 7, 9), đúng r4. BARO đúng r2, r3, trượt r4, r5; validation và demo M4 của BARO đều trượt C3.

<!-- c3-table:simplerca -->
**SimpleRCA ở `rq4-full`: số cảnh báo theo service**

| Slot | Hạng `ai` | Top-3 (số cảnh báo) | Cảnh báo của `ai` | Tín hiệu cảnh báo của hạng 1 | Số service có cảnh báo |
| --- | --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | 6 | `media` 8, `media-worker` 7, `course` 6 | 4 | call_count, cpu_usage, downstream_latency_p95, duration_mean, duration_p95, duration_p99, memory_usage, request_rate | 10 |
| test-c3-normal-mixed-r3 | 7 | `media` 8, `ai-worker` 7, `course` 5 | 4 | call_count, cpu_usage, duration_p95, duration_p99, latency_p95, latency_p99, memory_usage, request_rate | 10 |
| test-c3-normal-mixed-r4 | 1 | `ai` 10, `course` 8, `ai-worker` 7 | 10 | call_count, cpu_usage, downstream_latency_p95, duration_mean, duration_p95, duration_p99, latency_p50, latency_p95, latency_p99, request_rate | 7 |
| test-c3-healthy-spike-r5 | 9 | `course` 9, `media` 6, `ai-worker` 6 | 2 | call_count, cpu_usage, duration_mean, duration_p95, duration_p99, latency_p95, latency_p99, memory_usage, request_rate | 10 |

- Điểm SimpleRCA của service là số cảnh báo (một cảnh báo mỗi metric của service). Mọi cảnh báo ở 4 run là metric: luật p95 span vào và luật log không cảnh báo service nào. `ai-worker` không có p95 span vào ở cả đoạn tham chiếu lẫn cửa sổ phân tích (cần ít nhất `min_trace_spans` = 5 span SERVER/CONSUMER mỗi đoạn), và không service nào có log khớp từ khóa (script kiểm).
- Nguồn: `alerts`, `entry_span_p95_ms`, `error_log_counts` của `error-analysis/out/rq4-full/<run>/simplerca/<incident>.json`; hạng: `rca/rq4-full/simplerca.json`.
<!-- /c3-table:simplerca -->

<!-- c3-table:baro -->
**BARO ở `rq4-full`: cột metric có điểm cao nhất**

| Slot | Hạng `ai` | 3 cột điểm cao nhất | Cột cao nhất của `ai` | Cột cao nhất của `ai-worker` | Cột có `ai-llm-provider` |
| --- | --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | 1 | `ai_cpu` 66,6; `media-worker_cpu` 55,9; `ai-worker_cpu` 13,0 | `ai_cpu` 66,6 | `ai-worker_cpu` 13,0 | không |
| test-c3-normal-mixed-r3 | 1 | `ai_cpu` 39,7; `ai-worker_cpu` 11,8; `media-worker_cpu` 8,8 | `ai_cpu` 39,7 | `ai-worker_cpu` 11,8 | không |
| test-c3-normal-mixed-r4 | 3 | `ai-worker_cpu` 37,5; `identity_latency` 26,9; `ai_cpu` 16,9 | `ai_cpu` 16,9 | `ai-worker_cpu` 37,5 | không |
| test-c3-healthy-spike-r5 | 5 | `ai-worker_cpu` 10,9; `identity_latency` 5,7; `notification_cpu` 5,2 | `ai_latency` 4,9 | `ai-worker_cpu` 10,9 | `ai-worker_dep-workload@ai-llm-provider` 0,2 |

- Điểm service của BARO là điểm cao nhất trong các cột của service.
- Nguồn: `metric_scores` của `error-analysis/out/rq4-full/<run>/baro/<incident>.json`; hạng: `rca/rq4-full/baro.json`.
<!-- /c3-table:baro -->

**Cơ chế quan sát được** (phân tích khám phá):

- **SimpleRCA** cho mỗi service số metric cảnh báo. Luật `either` của tổ hợp đã freeze: một cửa sổ của metric lệch khỏi trung bình quá 2 độ lệch chuẩn (`k_sigma` 2, chọn trên validation) hoặc vượt P95 của 600 s tham chiếu.
  - 7–10 service có cảnh báo, trải trên CPU, bộ nhớ, `request_rate`, `call_count` và các cột độ trễ cạnh (`duration_mean/p95/p99`). Service xếp đầu có 8–10 cảnh báo trải trên nhiều loại tín hiệu. Config của SimpleRCA đã ghi giới hạn này (`known_limitations` của `simplerca-v1.json`: nhiễu nền 20–30 cảnh báo, service nhiều metric có điểm nền cao).
  - Tín hiệu của fault (`call_count` của cạnh `ai-worker|ai-llm-provider`, `messages_unacked` của hàng đợi job AI) được tính cho `ai-worker`, không cho `ai`. SimpleRCA không quy dependency về chủ sở hữu.
  - `ai` có 2–4 cảnh báo ở r2, r3, r5, nên đứng hạng 6–9. Ở r4, chính `ai` có 10 cảnh báo, gồm `latency_p50/p95/p99` của `ai` và độ trễ cạnh `ai|ai-postgres`, nên lên hạng 1.
  - Luật p95 span vào và luật log không cảnh báo service nào. Luật span vào cần ít nhất 5 span SERVER/CONSUMER mỗi đoạn (`min_trace_spans`); ở 4 incident, `ai-worker` không có p95 ở cả đoạn tham chiếu lẫn cửa sổ phân tích, nên luật không xét nó. Không service nào có log khớp từ khóa.
- **BARO** xếp service theo cột metric có điểm cao nhất.
  - Trong `metric_scores` không còn cột độ trễ nào của `ai-llm-provider`; chỉ r5 có cột `ai-worker_dep-workload@ai-llm-provider`, điểm 0,2. Adapter của BARO có dựng cột độ trễ cho dependency (ví dụ `ai-worker_dep-latency-90@ai-postgres` có điểm), nên cột LLM có thể đã bị RCAEval bỏ vì không đổi ở đoạn trước `inject_time`, khi chưa có lời gọi LLM nào (chưa kiểm được).
  - Thứ hạng do cột CPU quyết định: `ai_cpu` cao nhất ở r2, r3 (66,6; 39,7), nên `ai` đúng; `ai-worker_cpu` cao nhất ở r4, r5, nên `ai` hạng 3 và 5.
  - BARO đúng ở r2, r3 vì CPU của `ai`, không vì tín hiệu độ trễ LLM.

**Chưa kiểm được:**
- CPU của `ai` tăng ở r2, r3 có do fault không (ví dụ do các phiên instructor hỏi trạng thái job), hay chỉ trùng thời điểm.
- Vì sao `ai` có nhiều cảnh báo SimpleRCA ở r4. Có thể liên quan tới ba job AI gần nhau ở r4 (mục 5), nhưng chưa kiểm.

## 7. Chuyển sang findings (task-04)

Mọi mục dưới đây là phân tích khám phá, không đổi kết luận đăng ký.

- **C3 dựa trên một tín hiệu duy nhất** do `ai-worker` quan sát. Engine và `base-manual-auto` đúng nhờ luật quy dependency về chủ sở hữu; không có bằng chứng độc lập từ `ai`. Bằng chứng: phát lại 4 run test và run validation.
- **Biên của engine ở C3 là P,** tức mũi tên async `ai → ai-worker` dựa trên 1–3 trace. Mất mũi tên này thì engine trượt C3 ở mọi run, trừ r2 ở `keep50` và `keep10` (giữ nhờ T(`ai-worker`) = 0,77), dù vì ablation graph, ablation evidence trace, bớt trace hay mất trace. Bằng chứng: phát lại `e5-no-graph`, `e5-evidence-m`, `keep50`, `keep10`, `drop-t`.
- **Bản đăng ký mục 2.5 tóm tắt sai báo cáo validation** về C3 ("nhờ E, không do graph"); báo cáo validation mục 4 đã ghi C3 phụ thuộc cả E lẫn P. Đây là sai lệch tài liệu, phát hiện sau khi đã có output. Nó không đổi kết luận E5 (không biến thể nào đạt). Ghi vào mục sai lệch của task-04.
- **Engine giữ r2 ở `keep10` nhờ một tín hiệu nhỏ không thuộc fault** (cạnh `ai-worker → ai-postgres`, z 3,5, làm T(`ai-worker`) = 0,77). Cặp bất đồng duy nhất của RQ4 ở `keep10` (engine hạng 1, `base-manual-auto` hạng 4) vì vậy không cho thấy engine bền hơn một cách có hệ thống trên C3.
- **Độ trễ phát hiện C3 do workload và luật persistence quyết định:** thời điểm và số lời gọi LLM của job AI, cộng điều kiện chuỗi 4 cửa sổ của incident; không phải do detector chậm nhận ra tín hiệu. Bằng chứng: dòng thời gian của 4 run test và run validation.
- **SimpleRCA và BARO ở C3:** đúng hay trượt đến từ nhiễu cảnh báo metric hoặc từ CPU, không từ tín hiệu độ trễ LLM.

## 8. Giới hạn

- **Bốn run, ba cùng kế hoạch tải.** Cơ chế mô tả đúng các run này, không ước lượng tần suất. Kế hoạch `normal-mixed` test nhóm 1 dùng chung ngày log với kế hoạch pilot dùng để phát triển engine (báo cáo RCA mục 6).
- **Engine được phát triển trên pilot cùng bốn case**, trong đó có luật sinh từ pilot C3 (báo cáo validation mục 5). Cơ chế ở đây là cơ chế đã dự kiến, không phải năng lực tổng quát.
- **Giá trị trung gian là của code freeze trên đúng đầu vào freeze.** Giá trị không lấy được (hệ số thời gian từng đường, thống kê trong `metric_alert` của SimpleRCA, thống kê robust trong `baro()`) ghi ở README của `error-analysis/`.
- **Dòng thời gian phát hiện** đọc log tải của runner (`actions.jsonl`). Thời điểm job AI là thời điểm client gửi request, không phải lúc `ai-worker` nhận message.

## 9. Tái lập

Từ `aiops-platform/training/evaluations/final-test-v1/error-analysis/`:

```bash
R() { uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training python replay.py "$@"; }
# các lệnh phát lại C3: README.md, mục Lệnh
uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training python c3_delay.py
python3 c3_tables.py                     # out/c3-tables.md
python3 c3_tables.py --check ../../../../../docs/processed/architecture/final-test-error-analysis-c3-v1.md
```

- `replay.py` cần worktree freeze và `~/DATN/final-analysis-v1/work`. `c3_delay.py` cần thêm log tải của run (`experiments/runs/<run>/workload/` trong worktree freeze; validation: `~/DATN/wt-w15-t04`).
- `c3_tables.py` chỉ đọc `out/` và `../rca/`, chạy được không cần dữ liệu ngoài Git.
