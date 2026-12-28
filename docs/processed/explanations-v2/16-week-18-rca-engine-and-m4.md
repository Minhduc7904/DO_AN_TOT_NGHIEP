# Tuần 18: RCA engine chạy thật, chọn và niêm phong trên validation, biến thể E3, pipeline một lệnh và Gate M4

> **File này giải thích gì:** RCA engine là sản phẩm chính của đồ án: khi có sự cố, nó chấm điểm từng service và nói nên nghi ai trước. File này giải thích engine chấm thế nào (mục 3, có ví dụ tính tay trọn một case), trả kết quả ra sao, được chọn và niêm phong thế nào. Phần sau là ba việc còn lại của tuần 18: dữ liệu bị làm thiếu cho E3, lệnh một phát `aiops-training analyze`, và demo 4 case từ môi trường sạch cho Gate M4.
>
> **Nguồn gốc (canonical):**
>
> - [`../plan/weekly/week-18_2026-11-29_to_2026-12-05/weekly-overview.md`](../plan/weekly/week-18_2026-11-29_to_2026-12-05/weekly-overview.md) và các card task-01 → task-08
> - [`../architecture/rca-engine-validation-report-v1.md`](../architecture/rca-engine-validation-report-v1.md) (chọn engine trên validation; dưới đây gọi tắt là "báo cáo validation"), [`../architecture/rca-mvp-pilot-report-v1.md`](../architecture/rca-mvp-pilot-report-v1.md) (pilot report Gate M4)
> - [`../guides/m4-clean-environment-checklist-v1.md`](../guides/m4-clean-environment-checklist-v1.md) (checklist môi trường sạch và kết quả thực hiện)
> - [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md) mục 6.1.5 (tập ứng viên của engine, bảng truy nguồn luật) và mục 13 (E3)
> - Config: [`rca-engine-dev-v1.json`](../../../aiops-platform/training/configs/rca-engine-dev-v1.json) (luật từng thành phần viết bằng chữ), [`rca-engine-v1.json`](../../../aiops-platform/training/configs/rca-engine-v1.json) (bản ghi niêm phong), [`rca-candidates-v2.json`](../../../aiops-platform/training/configs/rca-candidates-v2.json), [`degradation-v1.json`](../../../aiops-platform/training/configs/degradation-v1.json)
> - Code: [`../../../aiops-platform/training/src/aiops_training/rca/engine/`](../../../aiops-platform/training/src/aiops_training/rca/engine/) (`components.py`, `paths.py`, `evidence.py`, `ranker.py`), `src/aiops_training/telemetry/degradation.py`, `src/aiops_training/pipeline/analyze.py`; README [`../../../aiops-platform/training/README.md`](../../../aiops-platform/training/README.md) mục "RCA engine", "Pipeline một lệnh", "Quan sát suy giảm E3"
> - Kết quả máy đọc: [`../../../aiops-platform/training/evaluations/m4-demo-v1/`](../../../aiops-platform/training/evaluations/m4-demo-v1/), `evaluations/rca-engine-validation-v1/`, `evaluations/degradation-v1/`
> - Giá trị trung gian dùng trong ví dụ mục 3 (điểm từng cửa sổ, mũi tên, onset): lần phát lại engine ở tuần 21, `evaluations/final-test-v1/error-analysis/out/`
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** 03/12/2026. Soát lại 28/12/2026: viết lại mục 3, sửa nhận định về P ở C6, thêm kết quả thi thật ở chỗ cần. Cả 8 task làm và merge trong 01–02/12/2026, sớm hơn tuần canonical 29/11–05/12/2026; mã PR ở mục 2. Gate R điều kiện 5 vẫn mở (mục 8.6).

Đọc trước: [`02-basic-concepts.md`](02-basic-concepts.md) mục 8.2 (robust z) và 8.5 (Top-1, MRR); [`08-ai-rca-design.md`](08-ai-rca-design.md) mục 2.7–2.9 (thiết kế trên giấy của engine) và mục 6 (RQ1–RQ6); [`14-week-16-anomaly-detection.md`](14-week-16-anomaly-detection.md) (detector `fused`, cửa sổ 30 s, incident); [`15-week-17-graph-and-rca-baselines.md`](15-week-17-graph-and-rca-baselines.md) (graph động, owner-map, các baseline, `base-manual-auto`).

---

## 0. Đọc nhanh trong một phút

Đến hết tuần 17 nhóm đã có detector (báo có sự cố), incident (hồ sơ một sự cố), graph phụ thuộc (ai gọi ai) và 7 baseline (cách làm đơn giản hơn để so). Thứ còn thiếu là **chính RCA engine**: thiết kế "Hướng 1" nằm trên giấy từ blueprint 29/10/2026 nhưng chưa có dòng code nào. Tuần 18 làm năm việc:

1. **Cài engine** (task-01 → 03). Có 10 service là nghi phạm. Mỗi nghi phạm được chấm năm điểm từ 0 đến 1:

   | Điểm | Câu hỏi | Trọng số |
   | --- | --- | ---: |
   | A | Nó bất thường tới đâu? | 0,30 |
   | T | Nó có dấu hiệu lạ sớm không? | 0,20 |
   | P | Nếu nó là thủ phạm thì có giải thích được triệu chứng của service khác không? | 0,20 |
   | E | Kết nối, hạ tầng thuộc về nó có hỏng không? | 0,20 |
   | V | Bao nhiêu nguồn dữ liệu (metric, trace, log) cùng xác nhận? | 0,10 |

   Điểm cuối là tổng của từng điểm nhân trọng số. Mỗi nghi phạm kèm tối đa 5 bằng chứng mở lại được.
2. **Chọn và niêm phong đúng quy chế** (task-04 → 05). Nhóm khai báo trước 4 cấu hình được phép thử, rồi chấm đúng một lần trên 4 run lỗi validation. Cả 4 cấu hình cùng đúng 4/4, nên luật phá hòa giữ cấu hình mặc định và niêm phong thành `rca-engine.v1`. Vì vậy **không tham số nào học được từ validation**.
3. **Cài sẵn "camera bị che"** cho E3 (task-06): 6 cách làm thiếu dữ liệu trên bản sao, có seed để tái lập.
4. **Một lệnh từ run tới kết luận** (task-07): `aiops-training analyze` nối 15 bước, mỗi bước hỏng có mã thoát riêng, mọi file có sha256.
5. **Gate M4** (task-08): 4 run demo mới chạy từ một bản clone sạch trong 5 giờ 12 phút. Phát hiện 4/4, không báo động giả. Engine đúng hạng 1 cả 4 case, `base-manual-auto` cũng đúng cả 4.

```text
pilot (dữ liệu phát triển)        validation (chấm 1 lần)           demo mới (Gate M4)
task-01 A,T,P,E ─┐                task-04 khai báo 4 tổ hợp          task-07 analyze (15 bước)
task-02 evidence,V ─► task-03 ──► task-05 chấm → hòa 4/4 → freeze ─► task-08 4 run từ clone sạch
                    ranker+CLI       rca-engine.v1                    engine 4/4, base-manual-auto 4/4
task-06 degradation.v1 (E3) ── kiểm khả thi trên pilot C3 + 6 run validation ──► freeze tuần 19
```

**Kết luận quan trọng nhất để mang đi bảo vệ.** `base-manual-auto` là chương trình làm theo đúng quy trình truy vết của một kỹ sư trực (file [`15`](15-week-17-graph-and-rca-baselines.md) mục 3.5). Khi dữ liệu đầy đủ, nó và engine cùng đúng 4/4 ở validation và 4/4 ở demo, nên các run này không cho thấy engine hơn. Nhóm vì vậy chuyển giả thuyết chính sang **E3** (khi dữ liệu bị thiếu) và đo thêm **E4** (chi phí chẩn đoán).

Kết quả thi thật có sau đó, ở tuần 20: cả hai cùng đúng 16/16 khi dữ liệu đầy đủ, và E3 **không đủ bằng chứng để kết luận khác biệt** (file [`20`](20-week-20-final-test-results.md) mục 3, 4).

---

## 1. Engine trả lời câu hỏi gì cho người vận hành

**Ý chính:** engine không sửa lỗi và không thay người ra quyết định. Nó đưa cho người trực (SRE, kỹ sư vận hành) một **phiếu chẩn đoán**: nghi ai trước, vì sao, bằng chứng ở đâu, và dữ liệu có đủ để tin không. Giống bác sĩ đọc phiếu xét nghiệm đã được khoanh sẵn các chỉ số bất thường, thay vì tự lật từng trang.

Bảng dưới là phiếu thật của run demo C6. Ở C6, container `identity` bị `docker pause`, tức là đứng hình hoàn toàn.

| Câu người trực hỏi | Trường trong kết quả | Ví dụ thật (demo C6) |
| --- | --- | --- |
| Có sự cố không, từ lúc nào, lộ ra ở đâu? | incident: `window`, `symptom` | Phát hiện 15:55:25Z; triệu chứng đầu ở `gateway` (`edge.duration_p95`) |
| Nghi ai trước? | `ranking[]` (10 ứng viên, đọc Top-3) | 1. `identity` 0,800; 2. `notification` 0,297; 3. `course` 0,244 |
| Vì sao nghi người đó? | `components` {A, T, P, E, V} | A 1, T 1, P 0, E 1, V 1 (nghĩa từng điểm ở mục 3) |
| Bằng chứng nào, mở lại ở đâu? | `evidence[]` | `identity` im lặng từ 15:54:30Z; 128 span lỗi của lời gọi `gateway-identity`; 128 log timeout |
| Hỏng kiểu gì, ở bộ phận nào? | `mechanism`, `candidate.component` | `dependency_unavailable`, `identity` |
| Lỗi lan thế nào? | `propagation_path` | Rỗng ở run này (P = 0, giải thích ở mục 3.3) |
| Người đứng thứ hai có thật đáng nghi không? | evidence `stance: refutes` | `notification`: "tín hiệu đều dưới ngưỡng; lớn nhất z 1,25" |
| Dữ liệu có đủ để tin không? | `telemetry_quality.status`, `verdict`, `missing_modalities` | Chất lượng `partial`, vì chính `identity` im lặng; `verdict` `ranked` |

Pipeline in sẵn bản tóm tắt cho người đọc (`summary.md`) dạng:

```text
1. identity (điểm 0.800, cơ chế dependency_unavailable)
   - identity im lặng (không còn telemetry) từ 2026-12-01T15:54:30Z
   - 128 span CLIENT lỗi của gateway (gateway-identity) trong 128 trace; chậm nhất 5003 ms
2. notification (điểm 0.297) - Tín hiệu ... đều dưới ngưỡng; lớn nhất ... (z 1.25)
| Phương pháp | Hạng 1 |   ← bảng hạng 1 của cả 8 phương pháp đặt cạnh nhau
```

**Khi engine không chắc**, nó trả `verdict = insufficient_evidence` ("không đủ chứng cứ") với danh sách rỗng (mục 4.4), thay vì đoán bừa. Khi chấm, từ chối tính là trượt, để engine không "né" case khó.

**Ba điều engine không làm** (nên nói rõ khi trình bày):

- Không chứng minh nhân quả. Nó chỉ xếp hạng theo dấu hiệu.
- Không thấy được lỗi mà telemetry không ghi. Ví dụ cấu hình sai (`config_drift`) không để lại tín hiệu nào engine nhận ra.
- Không thay người kết luận cuối cùng. Vai trò của nó là "hỗ trợ" theo ADR-006, xem [`08`](08-ai-rca-design.md) mục 1.2.

---

## 2. Bối cảnh: tám task, một người, hai ngày

**Ý chính:** cả 8 task làm trong 01–02/12/2026, sớm hơn lịch canonical. Quyết định nền tảng của tuần: **phát triển engine chỉ trên run pilot** (run thử nghiệm dùng để viết và sửa code); validation chỉ dùng đúng một lần, qua tập ứng viên khai báo trước.

| Task | Việc | PR (merge commit) | Test mới | Lỗi phải sửa khi review |
| --- | --- | --- | ---: | ---: |
| 01 | Thành phần A, T, P, E (`components.py`, `paths.py`) | #125 (`361974a`) | 20 | 1 |
| 02 | Gom bằng chứng, thành phần V (`evidence.py`, 792 dòng) | #126 (`902bfe0`) | 17 | 3 |
| 03 | Ranker, `verdict`, lệnh `rca-engine` | #127 (`e32e1ea`) | 16 | 2 |
| 04 | Khai báo `rca-candidates.v2` trước validation | #128 (`000a67d`) | 8 | 1 |
| 05 | Chấm 4 tổ hợp trên validation, chọn, niêm phong `rca-engine.v1` | #129 (`a453b9d`) | — | 2 |
| 06 | Phép biến đổi E3 `degradation.v1` | #130 (`e2b04b5`) | 22 | 1 |
| 07 | Pipeline một lệnh `analyze`, sửa consumer khi thiếu modality | #131 (`f87f392`) | 14 + 12 | 4 |
| 08 | Checklist môi trường sạch, 4 run demo, pilot report, Gate M4 | #132 (`f25ceba`) | — | 2 |

Bảng task lập ở PR #124. Mọi task do Bách phụ trách và merge, mỗi task được một agent riêng review; lỗi phải sửa đều sửa trước merge. Không có GitHub `APPROVED` vì giai đoạn tự bắt kịp không có collaborator.

**Vì sao chỉ được nhìn pilot khi phát triển.** Kết quả của các baseline trên validation, gồm cả việc chúng cùng sai ở C3, đã công bố từ 30/11/2026 18:36. Mọi commit code engine là ngày 01/12/2026, tức là sau đó. Nếu dùng validation để chỉnh công thức thì phép "chọn trên validation" sau này mất ý nghĩa, giống học sinh đã xem đề rồi mới "thi thử". Vì vậy unit test dùng đồ thị dựng tay, còn chạy thử cả chuỗi thì dùng **bản sao** 5 run pilot (4 run lỗi C2, C3, C4, C6 và 1 run khỏe).

Làm đúng quy trình như vậy vẫn còn một giới hạn. Pilot có cùng 4 case với validation, nên validation **không phải dữ liệu hoàn toàn mới** với engine (mục 5.6).

---

## 3. Năm thành phần điểm đã cài thật

**Ý chính:** engine chấm 10 service ứng viên, mỗi service năm điểm trong [0, 1], rồi cộng có trọng số. Mục 3.0 đi trọn một case thật và tính tay từng điểm. Mục 3.1–3.5 nêu luật chung và ngoại lệ của từng điểm. Luật viết bằng chữ nằm ở `rca-engine-dev-v1.json`, mục `components`; code ở `rca/engine/components.py` và `paths.py`.

### 3.0. Đi trọn một case thật: C3, vì sao `ai` thắng `ai-worker`

**Chuyện gì xảy ra.** Ở C3, nhóm làm cho nhà cung cấp LLM trả lời chậm khoảng 30 giây. Service `ai` nhận yêu cầu và xếp việc vào hàng đợi; tiến trình `ai-worker` lấy việc ra và gọi LLM. Vì vậy chỉ `ai-worker` nhìn thấy lời gọi chậm. Nhưng kết nối tới LLM thuộc trách nhiệm của `ai`, và đáp án của case là `ai`. Engine phải phân biệt **người thấy lỗi** với **chủ của thứ bị hỏng**.

**Những từ cần biết trước khi tính:**

| Từ | Nghĩa |
| --- | --- |
| Cửa sổ | Một ô telemetry dài 30 giây; ô sau bắt đầu sau ô trước 15 giây. Mỗi service có một điểm ở mỗi cửa sổ |
| Cạnh | Một loại lời gọi từ một service tới thứ nó phụ thuộc, ví dụ `ai-worker → ai-llm-provider`. Tên tín hiệu bắt đầu bằng `edge.` là đo trên cạnh |
| z | Một tín hiệu lệch bao nhiêu so với lúc bình thường ([`02`](02-basic-concepts.md) mục 8.2). Engine coi z ≥ 3 (`z_floor`) là bắt đầu bất thường |
| Điểm `fused` | Điểm bất thường của một service trong một cửa sổ, gộp z của metric, trace và log (file [`14`](14-week-16-anomaly-detection.md) mục 4.4). Trên 1,7691 là **vượt ngưỡng** |
| `top_key` | Tín hiệu mạnh nhất trong cửa sổ đó. Ví dụ `edge.duration_p95@ai-worker\|ai-llm-provider` nghĩa là: độ trễ p95 của cạnh từ `ai-worker` tới `ai-llm-provider` |
| Triệu chứng | Một service có ít nhất một cửa sổ vượt ngưỡng tính cho nó |
| Owner-map | Bảng tra "thứ này là của ai" (file [`15`](15-week-17-graph-and-rca-baselines.md) mục 1.6). `ai-llm-provider` là của `ai` |
| Onset của một service | Lúc sớm nhất service đó có dấu hiệu lạ. t0 là onset sớm nhất trong cả hệ thống |
| Prior | Mức tin đặt sẵn cho từng loại quan hệ giữa hai service, từ 0 đến 1 |
| Cửa sổ phân tích | Đoạn thời gian engine được nhìn: từ 60 giây trước lúc sự cố bắt đầu (ước lượng) tới lúc phát hiện. Mọi baseline dùng cùng đoạn này, để so công bằng |

**Dữ kiện của run validation C3.** Sự cố ước lượng bắt đầu 20:02:15, phát hiện 20:03:25, nên cửa sổ phân tích là 20:01:15 → 20:03:25. Onset trong bảng là 20:02:00, sớm hơn 20:02:15, vì nó lấy **đầu** cửa sổ 30 giây đầu tiên vượt ngưỡng, còn mốc sự cố lấy giữa cửa sổ đó.

| Dữ kiện | `ai` | `ai-worker` |
| --- | --- | --- |
| Điểm `fused` lớn nhất | 0,4167 | 499,76 |
| Cửa sổ vượt ngưỡng | Không có | 4, từ 20:02:00; `top_key` đều là cạnh tới `ai-llm-provider` |
| Cạnh thuộc về nó (owner-map) bị chậm | `ai-worker → ai-llm-provider`, z = 999,5 | Không có |
| Onset | 20:02:00, nhờ cạnh mà nó sở hữu | 20:02:00 |
| Trace chậm tính cho nó | 1 trace (2 span) | 0 |

**Tính từng điểm:**

1. **A, bất thường tới đâu.** Chia điểm `fused` của mỗi người cho điểm lớn nhất trong các ứng viên, là 499,76.
   - `ai`: 0,4167 / 499,76 = **0,0008**
   - `ai-worker`: 499,76 / 499,76 = **1**
2. **T, có sớm không.** Hai onset cùng là 20:02:00 và cũng là t0. Không ai muộn hơn ai: cả hai **1**.
3. **P, có giải thích được triệu chứng của người khác không.** Triệu chứng duy nhất trong hệ thống là `ai-worker`.
   - `ai`: có quan hệ qua hàng đợi (async) với `ai-worker`, prior 0,8. Onset của `ai` không muộn hơn `ai-worker`, nên giữ nguyên: **0,8**
   - `ai-worker`: ngoài chính nó không còn triệu chứng nào để giải thích: **0**
4. **E, đồ đạc của ai hỏng.** Lấy z lớn nhất trên các cạnh thuộc về mỗi người, chia cho z lớn nhất trong các ứng viên, là 999,5.
   - `ai`: 999,5 / 999,5 = **1**
   - `ai-worker`: không sở hữu cạnh nào bị hỏng: **0**
5. **V, mấy nguồn xác nhận.** Chấm độ mạnh của metric, trace, log rồi chia tổng cho 3.
   - `ai`: metric 1 (z rất lớn), trace 0,2 (1 trace, cần 5 để đủ điểm), log 0. V = 1,2 / 3 = **0,4**
   - `ai-worker`: tín hiệu cạnh đã tính cho `ai`, nên không còn gì của riêng nó: **0**

**Cộng lại:**

| Điểm | Trọng số | `ai` | Góp vào | `ai-worker` | Góp vào |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 0,30 | 0,0008 | 0,0003 | 1 | 0,30 |
| T | 0,20 | 1 | 0,20 | 1 | 0,20 |
| P | 0,20 | 0,8 | 0,16 | 0 | 0 |
| E | 0,20 | 1 | 0,20 | 0 | 0 |
| V | 0,10 | 0,4 | 0,04 | 0 | 0 |
| **Tổng** | 1,00 | | **0,600** | | **0,500** |

`ai` đứng đầu với biên 0,10. Ba điều cần rút ra từ phép tính này:

- **Nếu chỉ nhìn "ai bất thường nhất" thì sai.** Cột A cho `ai-worker` thắng tuyệt đối. Đó là lý do các baseline dựa trên điểm bất thường đều trượt C3.
- **C3 cần cả E lẫn P.** Bỏ P thì `ai` còn 0,44. Bỏ E thì còn 0,40. Cả hai đều dưới 0,50 của `ai-worker`.
- **Tất cả đến từ một tín hiệu.** Độ trễ của một cạnh vừa tạo A và T cho `ai-worker`, vừa tạo T, P, E, V cho `ai`. Bản thân `ai` không có tín hiệu nào của riêng nó vượt ngưỡng. Mục 5.5 nói tiếp về điểm yếu này.

### 3.1. A(s): "ai la to nhất"

**Luật chung.** Gọi a(s) là điểm `fused` lớn nhất của service s trong cửa sổ phân tích. Khi đó A(s) = a(s) / (a lớn nhất trong 10 ứng viên). Nói đời thường: chia tiếng la của mỗi người cho tiếng la to nhất để về thang 0–1.

**Cửa sổ của `gateway` tính cho ai.** `gateway` là cửa vào, chỉ được xem là nơi lộ triệu chứng, không phải ứng viên. Khi `top_key` của một cửa sổ `gateway` là cạnh tới một ứng viên, **cả cửa sổ đó được tính cho ứng viên ấy**. Ví dụ `top_key` là `edge.duration_p95@gateway|gateway-identity` thì cửa sổ thuộc về `identity`. Khi `top_key` là tín hiệu của chính `gateway`, cửa sổ ở lại với `gateway` như một triệu chứng. Luật này quyết định P ở C6 (mục 3.3).

**Ngoại lệ 1: service im lặng.** Service mất hẳn telemetry thì không đo được điểm, nhưng im lặng là dấu hiệu rất mạnh. Engine cho nó A = 1. Các điểm đo được của người khác bị nhân thêm 0,99, để người im lặng luôn đứng trên. C6 là trường hợp này: `identity` im lặng nên A = 1.

**Ngoại lệ 2: không có dữ liệu.** Service không có cửa sổ nào có điểm thì A rỗng (null), không phải 0.

**Điểm yếu lộ ra ở C6.** `notification` nhận A = 0,99 dù điểm `fused` của nó chỉ 0,93, dưới ngưỡng 1,7691. Lý do: `identity` im lặng nên không có con số, và 0,93 trở thành điểm **đo được** lớn nhất; chia cho chính nó rồi nhân 0,99 ra 0,99. Thứ hạng không bị ảnh hưởng, nhưng "A gần 1" không có nghĩa là bất thường.

**Ràng buộc thiết kế.** A giữ nguyên thứ tự của baseline Max anomaly (xếp hạng thẳng theo a(s)). Nhờ vậy nếu chỉ giữ A thì engine cho đúng thứ hạng của Max anomaly, và có test kiểm điều này. Khác biệt giữa hai cách chỉ có thể đến từ T, P, E, V.

### 3.2. T(s): "ai có dấu hiệu sớm nhất"

**Luật chung.** Lỗi thường xuất hiện ở nguyên nhân trước, rồi mới lan ra. Vì vậy ai có dấu hiệu sớm thì được điểm.

- **Onset(s)** là thời điểm sớm hơn trong hai thứ: (a) cửa sổ vượt ngưỡng đầu tiên tính cho s; (b) cửa sổ đầu tiên mà một **cạnh thuộc về s** có z ≥ 3.
- **Trễ** = onset(s) − t0, với t0 là onset sớm nhất của cả hệ thống, kể cả `gateway`.
- Trễ ≤ 15 giây thì T = 1.
- Trễ hơn 15 giây thì T = 1 − (trễ − 15) / (lúc phát hiện − t0), không xuống dưới 0.
- Không có onset thì T = 0.

**Vì sao cho phép 15 giây.** Cửa sổ dài 30 giây và trượt mỗi 15 giây, nên hai cửa sổ liền nhau chồng lên nhau một nửa. Hai onset cách nhau một bước thì không phân biệt được ai trước ai sau.

**Ví dụ tính T nhỏ hơn 1** (run test `test-c4-normal-mixed-r2`, lỗi ở kho file của `media`). t0 là 21:17:00 và lúc phát hiện là 21:18:25, cách nhau 85 giây. `media-worker` có dấu hiệu lúc 21:17:45, trễ 45 giây. T = 1 − (45 − 15) / 85 = **0,647**. `media` có dấu hiệu đúng lúc t0 nên T = 1.

**Vì sao cần nhánh (b).** Ở C3, `ai` không có cửa sổ nào vượt ngưỡng, nên theo nhánh (a) nó không có onset và T = 0. Nhánh (b) cho nó onset của cạnh `ai-llm-provider` mà nó sở hữu. Nhờ đó một nguyên nhân "không tự lộ" vẫn có thời điểm bắt đầu. Nhánh này là phần thêm so với bản phác ở file 08.

### 3.3. P(s): "nếu s là thủ phạm, nạn nhân có bị đúng kiểu không"

**Ý chính:** P là phần triệu chứng của **các service khác** mà s giải thích được qua sơ đồ gọi nhau. Đây là phần "graph" của engine. Thám tử hỏi: nếu anh ta là thủ phạm, những người bị hại có nằm ở phía lỗi sẽ lan tới không, và có bị hại sau anh ta không?

**Bước 1: lỗi lan theo hướng nào.** Engine đổi mỗi quan hệ trong graph (lấy 600 giây trước lúc phát hiện) thành "mũi tên giải thích" X → Y, đọc là "lỗi ở X giải thích được triệu chứng ở Y".

| Quan hệ | Mũi tên | Prior | Vì sao |
| --- | --- | ---: | --- |
| Đồng bộ (sync): u gọi v rồi chờ | v → u | 1 | Bên bị gọi hỏng thì bên gọi chậm theo |
| Xác thực (auth): u kiểm token bằng khóa của `identity` | `identity` → u | 1 | `identity` hỏng thì mọi bên cần token đều vướng |
| Bất đồng bộ (async): hai bên qua hàng đợi | Cả hai chiều | 0,8 | Bên gửi hỏng thì bên nhận đói việc; bên nhận chậm thì bên chờ kết quả bị timeout |
| Dùng chung tài nguyên (shared) | Cả hai chiều | 0,3 | Chỉ là khả năng, nên tin ít; chỉ dùng khi không có đường nào khác nối hai service |

Bàn giao việc qua DB (`scheduler` → `scheduler-worker`) tính như async. Cạnh tới hạ tầng (Postgres, MinIO, nhà cung cấp LLM) không vào P, vì phần đó thuộc E. Mũi tên sync và async chỉ có khi lời gọi được quan sát thật; mũi tên auth và shared lấy cả từ sơ đồ thiết kế.

**Bước 2: đi tối đa hai mũi tên.** Từ s tới nạn nhân u có thể đi thẳng hoặc qua một service trung gian (`max_path_length` = 2). Service trung gian phải **cũng có triệu chứng**, vì lỗi không thể lan qua một người đang khỏe. Giá trị của đường là tích các prior, và một đường không đi qua cùng một service hai lần.

**Bước 3: kiểm thứ tự thời gian.** Nhân giá trị đường với một hệ số:

- **1** nếu s bắt đầu không muộn hơn u quá dung sai. Dung sai là 15 giây; đường có quan hệ auth thì 90 giây.
- **0,5** (`mismatch_factor`) nếu s bắt đầu muộn hơn thế.
- **0** (`no_evidence_factor`) nếu s không có onset, tức không có dấu hiệu nào của riêng nó.

Auth được 90 giây vì token đã cấp còn dùng được 60 giây. `identity` hỏng nhưng các bên khác chỉ gặp lỗi khi token hết hạn. Con số 90 đặt theo lần chạy thử tuần 13, đo được 70–74 giây. Pilot tuần 15 đo ngắn hơn, 10–20 giây, vì còn tùy lúc `identity` dừng thì token đang giữ cũ hay mới; 90 giây vẫn phủ được cả hai.

**Bước 4: lấy trung bình theo độ nặng.** Với mỗi nạn nhân u, lấy đường tốt nhất từ s tới u. P(s) là trung bình của các giá trị đó, nạn nhân nặng hơn thì tính nhiều hơn:

```text
P(s) = Σ (đường tốt nhất từ s tới u) × a(u)  /  Σ a(u)      với mọi u có triệu chứng, u khác s
```

Không còn service nào khác có triệu chứng thì P = 0.

**Ví dụ có hai nạn nhân** (cùng run `test-c4-normal-mixed-r2`). `media` bắt đầu 21:17:00. Hai service khác có triệu chứng:

| Nạn nhân | Độ nặng a(u) | Onset | Đường từ `media` | Giá trị |
| --- | ---: | --- | --- | ---: |
| `ai-worker` | 0,431 | 21:17:00 | sync (gọi thẳng `media`) | 1 × 1 = 1 |
| `media-worker` | 0,420 | 21:17:45 | async | 0,8 × 1 = 0,8 |

P(`media`) = (1 × 0,431 + 0,8 × 0,420) / (0,431 + 0,420) = 0,767 / 0,851 = **0,901**.

Đổi chiều câu hỏi thì thấy tác dụng của thời gian. Nếu `media-worker` là thủ phạm, nó phải giải thích `media`, nhưng nó bắt đầu muộn hơn `media` 45 giây, quá dung sai 15 giây. Hệ số 0,5 kéo đường này xuống 0,8 × 0,5 = 0,4. Đường hai bước `media-worker → media → ai-worker` cũng còn 0,8 × 1 × 0,5 = 0,4. Vậy P(`media-worker`) = **0,4**, kém xa `media`.

**P của root cause trên các run đã xem ở tuần 18:**

| Case | Validation | Demo | Vì sao |
| --- | ---: | ---: | --- |
| C2 `course` | 0 | 0 | Mọi cửa sổ vượt ngưỡng của `gateway` đã tính cho `course`, không còn nạn nhân nào khác |
| C3 `ai` | 0,8 | 0,8 | Một nạn nhân `ai-worker`, quan hệ async |
| C4 `media` | 0,8 | 0,90 | Demo có thêm nạn nhân `ai-worker` qua quan hệ sync, như ví dụ trên |
| C6 `identity` | 1 | **0** | Xem ngay dưới |

**Vì sao P của C6 lúc 1 lúc 0.** Root cause và kết luận giống nhau, chỉ khác một cửa sổ của `gateway`.

- **Demo:** cả 4 cửa sổ vượt ngưỡng của `gateway` đều có `top_key` là cạnh tới `identity`. Theo luật ở mục 3.1, cả 4 được tính cho `identity`. `gateway` không còn là nạn nhân, nên không còn ai để giải thích, và P = 0 cho mọi ứng viên.
- **Validation:** có thêm một cửa sổ `gateway` điểm rất thấp (2,91), với `top_key` là tỉ lệ log lỗi của chính `gateway`. Cửa sổ này ở lại với `gateway`, nên `gateway` là nạn nhân. `identity` giải thích trọn nạn nhân duy nhất đó: P = 1.

Vậy ở hai run này, P của `identity` do một cửa sổ `gateway` quyết định: tín hiệu mạnh nhất của nó có phải là cạnh tới ứng viên hay không. Engine vẫn xếp `identity` đầu ở cả hai run nhờ A, T, E, V. Trên test cũng gặp cả hai kiểu: P = 1 ở ba run C6 và P = 0 ở `test-c6-normal-mixed-r4`; engine đúng cả bốn. Task-02 tuần 19 soát lại và kết luận đây là đúng thiết kế, không phải lỗi code (file [`17`](17-week-19-freeze-and-preregistration.md) mục 2).

Có một nhận định cũ cần biết để không lặp lại. Trước niêm phong, nhóm ghi rằng P = 1 ở validation còn mong manh vì `identity` muộn hơn `gateway` đúng 15 giây, sát mép dung sai. Phát lại ở tuần 21 cho thấy điều đó không đúng: giữa `identity` và `gateway` còn mũi tên auth, dung sai 90 giây, cho cùng giá trị 1. Phần "nếu mũi tên sync trượt thì auth vẫn cho 1" là suy từ luật trong code, không phải một lần chạy (file [`21`](21-week-21-error-analysis-and-freeze.md) mục 3).

**Giới hạn đã ghi:** async được tính hai chiều với cùng prior, nên riêng P không phân biệt được bên gửi với bên nhận; việc đó dựa vào E. Quan hệ shared có code nhưng không case MVP nào có lỗi loại này (chỉ C1, thuộc Target).

### 3.4. E(s): "đồ đạc của ai bị hỏng"

**Luật chung.** E đo sức khỏe của các kết nối **thuộc về** s. Ống nước vào nhà `course` bị nghẽn thì tính cho chủ nhà `course`, dù người phát hiện là hàng xóm.

- e(s) là z lớn nhất của ba tín hiệu cạnh: tỉ lệ lỗi (`edge.error_ratio`), tỉ lệ timeout (`edge.timeout_ratio`), độ trễ p95 (`edge.duration_p95`). Chỉ xét các cạnh mà owner-map ghi là của s.
- E(s) = e(s) / max(e lớn nhất trong các ứng viên, 3).

**Cạnh nào của ai:** Postgres, MinIO, nhà cung cấp LLM thuộc service sở hữu chúng, kể cả khi worker cùng chủ là bên gọi. Cạnh HTTP giữa hai service thuộc bên **được gọi**. Cạnh xác thực thuộc `identity`.

**Vì sao mẫu số không nhỏ hơn 3.** Khi không cạnh nào hỏng thật, z lớn nhất có thể chỉ là 1,5. Nếu chia cho 1,5 thì người đó được E = 1, như thể đồ đạc hỏng nặng. Chia cho 3 thì chỉ còn 0,5 (ví dụ minh họa).

**Dữ liệu bị bỏ:** cửa sổ khởi động (warm-up), dòng thiếu mức bình thường để so, và dòng mà bên gọi đã im lặng. Thiếu cả bảng z của cạnh thì E rỗng.

**Ví dụ:** C2 E(`course`) = 1 nhờ cạnh tới `course-postgres`. C3 E(`ai`) = 1 và E(`ai-worker`) = 0. C6 E(`identity`) = 1 nhờ cạnh `gateway → identity` (z 966 ở demo).

**Điểm cần nói khi bảo vệ.** A và E đọc **cùng tín hiệu cạnh**, chỉ khác người nhận điểm: A tính cho bên gọi, E tính cho chủ sở hữu. Vì vậy hai điểm này không phải hai bằng chứng độc lập; config ghi rõ điều đó ở `overlap_with_anomaly`. Luật "worker cùng chủ" có từ blueprint 29/10/2026 (mục 11.3, 12.3), không phải thêm vào sau khi thấy C3.

### 3.5. V(s): "có bao nhiêu nguồn xác nhận"

**Luật chung.** Có ba nguồn dữ liệu (modality): metric, trace, log. Mỗi nguồn được chấm một độ mạnh từ 0 đến 1, rồi V(s) = tổng độ mạnh / 3.

| Nguồn | Độ mạnh | Vì sao mốc này |
| --- | --- | --- |
| Metric | min(1, z / 10) khi z lớn nhất ≥ 3, dưới 3 thì 0; service im lặng = 1 | 10 gấp đôi ngưỡng z cao nhất (5) từng thử cho detector |
| Trace | min(1, số trace bất thường / 5) | 5 là số span tối thiểu trong luật trace của SimpleRCA |
| Log | min(1, số log lỗi / 5) | Cùng mốc với trace |

Hai chi tiết cho trace và log:

- Số trace là số trace **khác nhau**, đã trừ mức nền: lúc khỏe vẫn có khoảng 5% span bị coi là chậm và một ít span lỗi, phần đó không tính.
- Nếu tỉ lệ lỗi của trace hoặc log (`service.trace_error_rate`, `service.log_error_rate`) có z cao thì độ mạnh lấy theo số lớn hơn.

**Thiếu nguồn khác với không thấy gì.** Nguồn không dùng được (file thiếu, bị bỏ có chủ đích ở E3, hoặc worker không gắn log) thì độ mạnh là **rỗng** và được ghi vào `missing_modalities`. V vẫn chia cho 3, nên thiếu một nguồn thì V tối đa 2/3. Đây là khoản trừ có chủ ý: ít nhân chứng thì bớt tin.

**Ví dụ:** C2 `course` có metric 1, trace 1, log 0, nên V = 2/3 = 0,667. C6 `identity` ở demo có V = 1: nó im lặng, có 128 trace lỗi và 128 log timeout. Các span và log đó do `gateway` ghi, nhưng được tính cho `identity` theo cùng luật sở hữu như E.

### 3.6. Bảng số thật trên validation

| Case | Hạng | Ứng viên | Điểm | A | T | P | E | V |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C2 | 1 | `course` (root cause) | 0,767 | 1 | 1 | 0 | 1 | 0,667 |
|  | 2 | `notification` | 0,001 | 0,003 | 0 | 0 | 0,003 | 0 |
| C3 | 1 | `ai` (root cause) | 0,6 | 0,001 | 1 | 0,8 | 1 | 0,4 |
|  | 2 | `ai-worker` | 0,5 | 1 | 1 | 0 | 0 | 0 |
| C4 | 1 | `media` (root cause) | 0,92 | 1 | 1 | 0,8 | 1 | 0,6 |
|  | 2 | `media-worker` | 0,486 | 0,42 | 1 | 0,8 | 0 | 0 |
| C6 | 1 | `identity` (root cause) | 1 | 1 | 1 | 1 | 1 | 1 |
|  | 2 | `notification` | 0,297 | 0,99 | 0 | 0 | 0,002 | 0 |

Tự kiểm một dòng: C4 `media` = 0,3 × 1 + 0,2 × 1 + 0,2 × 0,8 + 0,2 × 1 + 0,1 × 0,6 = 0,3 + 0,2 + 0,16 + 0,2 + 0,06 = 0,92.

### 3.7. Mười một luật thêm sau khi chạy thử pilot hoặc review

**Ý chính:** protocol mục 6.1.5 bắt kê khai mọi luật được đặt **sau khi đã nhìn dữ liệu**. Cả 11 luật dưới đây đều đặt sau khi kết quả baseline trên validation đã công bố. Có luật sinh từ pilot C3, đúng case mà các baseline điểm bất thường sai. Công khai điều này để hội đồng tự đánh giá engine "khớp dữ liệu" tới mức nào.

| # | Luật | Đặt sau khi |
| ---: | --- | --- |
| 1 | Service trung gian trên đường lan truyền phải có triệu chứng | Chạy thử pilot C3 |
| 2 | Ứng viên không có dấu hiệu của chính nó không được điểm P (`no_evidence_factor` 0) | Chạy thử pilot C2 |
| 3 | Mẫu số của P chỉ gồm triệu chứng của service khác | Review task-01 |
| 4 | Độ mạnh trace trừ mức nền 5% (`slow_expected_fraction`) | Review task-02 trên run pilot khỏe |
| 5 | Bằng chứng căn cứ ưu tiên im lặng | Chạy thử pilot C6 |
| 6 | Từ chối khi không ứng viên nào có bằng chứng ủng hộ, xét **mọi** ứng viên | Review task-03 |
| 7 | Bàn giao qua DB tính như async | Review task-01 (nguồn blueprint mục 11.5) |
| 8 | E và bằng chứng metric bỏ dòng mà bên gọi đã im lặng | Review task-01 |
| 9 | Độ mạnh trace đếm trace khác nhau, trừ tỉ lệ lỗi bình thường | Review task-02 |
| 10 | Nguồn không dùng được có độ mạnh rỗng | Review task-02 |
| 11 | `component`, `mechanism` lấy từ bằng chứng căn cứ (chỉ đổi cách trình bày, không đổi điểm) | Review task-02 trên pilot C2, C4 |

**Ba luật đầu chặn những lỗi cụ thể:**

- **Luật 1:** ở pilot C3 có đường `ai → course → ai-worker` đi qua `course`, trong khi `course` không hề bất thường.
- **Luật 2:** ở pilot C2, `identity` đang khỏe vẫn được P = 1, vì sơ đồ thiết kế nối `identity` với mọi service qua xác thực.
- **Luật 3:** trước đó mẫu số gồm cả triệu chứng của chính ứng viên. Service có triệu chứng nặng nhất vì thế không bao giờ đạt P cao.

**Luật 4** đến từ một run khỏe: đếm thô cho nguồn trace của `course` độ mạnh 0,8 dù không có lỗi nào.

**Luật 6 giúp phép so ablation sạch hơn.** Ablation là tắt một phần của engine rồi xem điểm giảm bao nhiêu. Bản đầu chỉ xét bằng chứng của ứng viên hạng 1. Ở pilot C3, khi tắt graph, `ai-worker` vượt lên hạng 1 rồi kết quả bị từ chối. Biến thể đó vừa xếp sai vừa bị từ chối, nên không rõ trượt vì lý do nào, và đóng góp của graph bị phóng đại. Người viết hiểu lý do từ chối là `ai-worker` không có bằng chứng ủng hộ nào, khớp với demo C3 ở mục 4.3.

Ngoài owner-map và luật "xác thực trỏ về `identity`", **không luật nào gọi tên case hay tên service**. Card task-01 cấm luật viết riêng cho một case.

---

## 4. Gộp bằng chứng, ranker và `RcaIncidentResult` thật

### 4.1. Bằng chứng được chọn và nén thế nào (task-02)

**Ý chính:** điểm số chỉ nói "nghi ai". Bằng chứng nói "vì sao", và người trực phải mở lại được nó. Mỗi ứng viên nhận tối đa **5 bằng chứng**.

**Chọn cái nào.** Engine đi **xoay vòng theo nguồn**: một metric, một trace, một log, rồi lặp lại; trong mỗi nguồn lấy cái mạnh nhất trước. Nó không so độ lớn giữa các nguồn, để hàng nghìn dòng log không "đè" mất một metric quan trọng. Con số 5 là một cái cho mỗi nguồn cộng hai cái mạnh tiếp theo.

**Tín hiệu nào là của ai.** Cùng luật sở hữu như E:

- Tín hiệu đo trên chính service đó (`service.*`), span SERVER và log HTTP lỗi của nó. Trừ `downstream_latency_p95`, vì số đó đo các lời gọi đi, tức là thứ nó phụ thuộc.
- Tín hiệu hàng đợi (`queue.*`) của hàng đợi mà nó nhận việc.
- Tín hiệu cạnh, span CLIENT (lời gọi đi) và log `dependency.failure` khi owner-map ghi thứ bị gọi là của nó.
- Im lặng (`telemetry_silent`) là bằng chứng metric mạnh nhất.

**Mỗi loại bằng chứng ghi gì:**

- **Metric:** giá trị lúc sự cố, mức bình thường, chênh lệch, tăng bao nhiêu lần, z, lúc bắt đầu, nhãn và cửa sổ.
- **Trace:** gộp các span giống nhau thành một dòng (số span, số trace, tối đa 3 tên operation), kèm `trace_id`/`span_id` của span chậm nhất để mở lại trong Grafana Tempo.
- **Log:** một câu tóm tắt dựng từ trường có cấu trúc, tối đa 200 ký tự. **Không chép nguyên văn message**, vì chuỗi trong log là dữ liệu không tin cậy.

**Ủng hộ hay bác bỏ (`stance`).** Bằng chứng thường là `supports`. Ứng viên không có bằng chứng ủng hộ nào thì nhận một mục `refutes`, trỏ vào tín hiệu mạnh nhất của nó dù vẫn dưới ngưỡng. Nghĩa là "đã xem, không thấy gì".

**Kiểu hỏng (`mechanism`)** chỉ có ba giá trị: `dependency_latency` (phụ thuộc chậm), `dependency_unavailable` (phụ thuộc không dùng được), `queue_backlog` (hàng đợi ứ). Engine đọc nó từ một **bằng chứng căn cứ**, chọn theo thứ tự: im lặng, rồi cạnh thuộc ứng viên, rồi hàng đợi, rồi tín hiệu của chính service. `config_drift` chưa có tín hiệu nào nhận ra được nên không sinh.

**Đường lan truyền (`propagation_path`)** là đường đóng góp nhiều nhất vào P, viết theo chiều lỗi lan; rỗng khi P = 0.

Engine chỉ đọc dữ liệu đã export, không truy vấn thẳng Prometheus, Tempo hay Loki. Một giới hạn: span gửi và nhận tin nhắn (PRODUCER/CONSUMER) chưa dùng làm bằng chứng; bằng chứng về hàng đợi lấy từ metric.

### 4.2. Ranker tuyến tính (task-03)

Ranker là bước cộng năm điểm và xếp thứ tự:

```text
R(s) = 0,30·A(s) + 0,20·T(s) + 0,20·P(s) + 0,20·E(s) + 0,10·V(s)
```

- Điểm rỗng góp 0. Nếu mọi điểm đều rỗng thì R cũng rỗng và ứng viên xếp cuối.
- Kết quả làm tròn 9 chữ số rồi sắp giảm dần. Bằng điểm thì xếp theo một thứ tự cố định của `service-candidates.v1` (`identity, course, media, media-worker, notification, notification-worker, scheduler, scheduler-worker, ai, ai-worker`). Thứ tự này không có ý nghĩa chẩn đoán, chỉ để chạy lại ra đúng kết quả cũ.
- Lệnh `rca-engine` có cờ ghi đè trọng số, độ dài đường, prior và ngưỡng từ chối, để task-05 chạy các cấu hình khác nhau mà không sửa code.

**Công tắc tắt từng phần** nằm trong config, chuẩn bị cho E5 ở tuần 20:

- Tắt graph: P = 0.
- Tắt thời gian: T = 0, và bước kiểm thứ tự thời gian trong P luôn cho 1. Riêng luật "không có dấu hiệu thì hệ số 0" vẫn áp.
- Chọn nguồn bằng chứng: chỉ metric (M), metric và trace (M+T), hoặc cả ba (M+T+L). Không có trace thì không dựng được graph, nên P = 0.

Chạy thử trên 4 run pilot cho hạng 1 là `course`, `ai`, `media`, `identity`, khoảng 2 giây mỗi incident gồm cả dựng graph. Đây chỉ là kiểm code, vì pilot là dữ liệu phát triển.

### 4.3. `RcaIncidentResult` thật: ví dụ demo C3 (rút gọn)

File gốc: `aiops-platform/training/evaluations/m4-demo-v1/predictions/rca-engine/demo-c3-normal-mixed-s41-20261201/inc-bc58d2ba47d5394f.json`. Lược bỏ phần dài (sha256, `parameters`, 8 ứng viên cuối) bằng `…`; giá trị là nguyên văn.

```json
{
  "rca_result_schema_version": "0",
  "incident_id": "inc-bc58d2ba47d5394f",
  "run_id": "demo-c3-normal-mixed-s41-20261201",
  "window": { "start": "2026-12-01T13:21:45Z", "end": "2026-12-01T13:24:10Z" },
  "telemetry_quality": { "report": "quality-report.json", "sha256": "35c281fa…", "status": "pass" },
  "verdict": "ranked",
  "model": {
    "name": "rca-engine", "version": "1", "detector": "fused",
    "config_ref": "rca-engine-dev.v1#rca-engine:511102e3c526",
    "graph_ref": "graph.v1/demo-c3-…/2026-12-01T13:14:10.000Z_2026-12-01T13:24:10.000Z@sha256:af193c4a…",
    "parameters": { "…": "…" }, "lineage": { "…": "…" }, "inputs": { "…": "sha256 mọi đầu vào" }
  },
  "symptom": { "service": "ai-worker", "signal": "edge.duration_p95", "first_seen": "2026-12-01T13:22:45Z" },
  "ranking": [
    {
      "rank": 1,
      "candidate": { "service": "ai", "component": "ai-llm-provider", "dependency_identity": "ai-llm-provider" },
      "score": 0.6,
      "components": { "A": 0.0, "T": 1.0, "P": 0.8, "E": 1.0, "V": 0.4 },
      "mechanism": "dependency_latency",
      "propagation_path": ["ai", "ai-worker"],
      "evidence": [
        { "kind": "metric", "service": "ai-worker", "metric": "edge.duration_p95",
          "labels": { "caller_service": "ai-worker", "dependency_identity": "ai-llm-provider" },
          "value": 10.0, "baseline": { "median": 0.00475, "scale": 0.01, "scale_basis": "unit_floor" },
          "delta": 9.99525, "change_ratio": 2105.263158, "statistical_score": 999.525,
          "first_observed_at": "2026-12-01T13:22:30Z", "stance": "supports",
          "window": { "start": "2026-12-01T13:22:30Z", "end": "2026-12-01T13:23:00Z" } },
        { "kind": "trace", "service": "ai-worker", "stance": "supports",
          "trace_id": "373b6777ae907235c079aeb38f3637c3", "span_id": "b84af3b2711a2c4e",
          "summary": "2 span CLIENT chậm của ai-worker (ai-llm-provider) trong 1 trace; chậm nhất 34845 ms" }
      ]
    },
    {
      "rank": 2,
      "candidate": { "service": "ai-worker", "component": "ai-worker", "dependency_identity": null },
      "score": 0.5,
      "components": { "A": 1.0, "T": 1.0, "P": 0.0, "E": 0.0, "V": 0.0 },
      "mechanism": null, "propagation_path": [],
      "evidence": [
        { "kind": "metric", "metric": "queue.messages_unacked", "statistical_score": 1.0, "stance": "refutes",
          "summary": "Tín hiệu của ai-worker trong cửa sổ đều dưới ngưỡng; lớn nhất queue.messages_unacked … (z 1)" }
      ]
    }
  ],
  "diagnostics": {
    "verdict_reason": null,
    "order": [
      { "service": "ai", "score": 0.6, "components": { "…": "…" }, "missing_modalities": [] },
      { "service": "ai-worker", "score": 0.5, "components": { "…": "…" }, "missing_modalities": ["logs"] }
    ],
    "notes": { "components": {}, "evidence": [] }
  }
}
```

**Đọc ví dụ này thế nào:**

- `value` 10,0 là **mức trần** mà metric độ trễ ghi được, không phải thời gian thật. Lời gọi thật kéo dài 34,8 giây, thấy ở span chậm nhất (34.845 ms). Mức bình thường là 0,00475 giây, nên tăng khoảng 2.105 lần và z ≈ 1.000.
- Mọi bằng chứng của `ai` nằm ở **phía `ai-worker`** (trường `service` ghi `ai-worker`). `ai` không tự lộ, nên A = 0. Nó đứng đầu nhờ T, P, E, đều đến từ cạnh `ai-llm-provider` mà owner-map ghi là của `ai`. Đây là điểm yếu của C3 (mục 5.5).
- `ai-worker` có V = 0 và `missing_modalities: ["logs"]`. Worker không gắn thu log, còn tín hiệu cạnh đã tính cho `ai`, nên nó chỉ còn một mục `refutes`.

**So với thiết kế ở 08 mục 2.9**, kết quả thật có thêm:

- `components`: năm điểm của mỗi ứng viên.
- `diagnostics`: điểm của **mọi** ứng viên, giữ cả khi engine từ chối, để vẫn tính được tỉ lệ từ chối.
- `model.parameters`, `lineage`, `inputs`, `detector`: cấu hình và sha256 của mọi đầu vào, để tái lập.
- Bằng chứng có thêm `stance`, `baseline`, `delta`, `change_ratio`, `statistical_score`, `first_observed_at`.

Kết quả ghi một lần, không ghi đè, ở `results/<variant>/<run_id>/<incident_id>.json`, kèm `manifest.json` và `timings.jsonl`.

### 4.4. `insufficient_evidence` thật

Engine được quyền nói "không đủ chứng cứ". Nó kiểm năm điều kiện theo thứ tự và dừng ở điều kiện đầu tiên đúng; khi đó danh sách xếp hạng rỗng và lý do ghi ở `diagnostics.verdict_reason`:

1. Phiếu chất lượng dữ liệu là `fail`.
2. Không ứng viên nào có điểm.
3. **Không ứng viên nào** có bằng chứng `supports`, ví dụ chỉ thấy triệu chứng ở `gateway` (`require_supporting_evidence`).
4. Điểm hạng 1 thấp hơn `min_score`. Ngưỡng này để 0, tức tắt.
5. Hạng 1 hơn hạng 2 ít hơn `min_gap_top1_top2`. Ngưỡng này để 0, tức tắt.

Trên validation và 4 run demo, engine từ chối **0 lần**. Vì sao điều kiện 4 và 5 bị tắt: xem mục 5.3.

---

## 5. Chọn engine đúng quy chế: `rca-candidates.v2` và `rca-engine.v1`

### 5.1. Vì sao phải khai báo trước (task-04)

**Ý chính:** nếu thử nhiều cấu hình rồi mới chọn cái đẹp nhất, điểm đẹp có thể chỉ là may. Vì vậy tuần 18 làm với engine đúng điều tuần 17 đã làm với baseline: liệt kê trước **mọi** cấu hình được phép thử, luật chọn, luật phá hòa, ghim sha256 các file, rồi mới chấm. Giống nộp đề cương trước khi xem kết quả.

Thứ tự này kiểm được. File `rca-candidates-v2.json` vào `main` lúc 04:45:29 UTC 01/12/2026 (merge `000a67d`). Lần chấm bắt đầu lúc 04:55:31 UTC, theo ledger (sổ ghi mọi lần chạy).

**Được phép thử 4 cấu hình engine:** 2 bộ trọng số nhân 2 độ dài đường.

- **Trọng số:** bộ tham chiếu của blueprint (0,30/0,20/0,20/0,20/0,10), và bộ bằng nhau (0,20 cho cả năm), tức là "không biết gì thì coi như nhau". Không thêm bộ khác, vì 4 run lỗi không đủ để chọn 5 con số.
- **Độ dài đường tối đa của P** (`max_path_length`): 2 hoặc 3. Không dài hơn, vì đường dài có giá trị nhỏ dần, đòi mọi service trung gian đều có triệu chứng, và 4 run không phân biệt được. Không có 1, vì sẽ cắt mất chuỗi đi qua một service trung gian.

Ngoài 4 cấu hình này, file chép nguyên 27 tổ hợp baseline của v1, tổng 31. Baseline không chọn lại; `rca-e2.v1` vẫn là bản niêm phong của baseline.

**Phần cố định, không chọn** (mỗi giá trị kèm lý do): các prior, dung sai 15 và 90 giây, hệ số 0,5 và 0, `z_floor` 3, đoạn 60 giây trước sự cố, cửa sổ graph 600 giây, tham số bằng chứng; mọi công tắc ablation tắt.

**Luật chọn, theo thứ tự:** nhiều run đúng hạng 1 nhất; hòa thì MRR cao nhất ([`02`](02-basic-concepts.md) mục 8.5); vẫn hòa thì số thứ tự `tie_rank` ghi sẵn nhỏ nhất. Từ chối tính là trượt.

**Khóa code:** code chấm điểm khóa ở merge commit của file khai báo. Đổi giá trị hay file đã ghim thì phải ra `rca-candidates.v3`.

### 5.2. Công bố trước

File khai báo và protocol mục 6.1.5 ghi rõ ba điều nhóm **đã biết** trước khi chấm:

- Kết quả baseline trên validation đã công bố từ 30/11/2026 18:36.
- Engine phát triển trên 5 run pilot cùng 4 case với validation, nên validation không phải dữ liệu hoàn toàn mới.
- Trên pilot engine đúng 4/4, nhưng đó không phải số đánh giá.

Cộng với bảng 11 luật ở mục 3.7.

### 5.3. Hai sai lệch có lý do

Thiết kế ban đầu (blueprint mục 12.8, 17.5, 17.6 và protocol 6.1.2) định chọn hai thứ trên validation. Thực tế cả hai thành **luật cố định khai báo trước**, điều protocol mục 9.2 cho phép, và được ghi là sai lệch.

**Sai lệch 1: ngưỡng từ chối `insufficient_evidence`.** Engine chỉ từ chối khi chất lượng dữ liệu `fail`, hoặc khi không ứng viên nào có bằng chứng ủng hộ; hai ngưỡng điểm `min_score` và `min_gap` để tắt. Lý do: trên validation, chỉ run lỗi mới có incident, nên câu trả lời đúng luôn tồn tại. Khi đó mọi ngưỡng từ chối chỉ có thể làm giảm Top-1, và "chọn trên validation" luôn ra "tắt". Tập train cũng không giúp được, vì gần như không có incident nào. Nói đời thường: hỏi "có nên cho thí sinh quyền bỏ câu không" bằng một đề mà câu nào cũng có đáp án thì câu trả lời luôn là "không".

**Sai lệch 2: prior của từng loại quan hệ.** Cố định sync 1, auth 1, async 0,8, shared 0,3 theo thứ tự của blueprint mục 12.5. Lý do: 4 case MVP không có lỗi loại shared, và chỉ C3, C4 có async, nên validation không phân biệt được các giá trị prior.

### 5.4. Kết quả chấm (task-05)

| Cấu hình | Trọng số A/T/P/E/V | `max_path_length` | Top-1 | MRR | Từ chối | `tie_rank` |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| `rca-engine-r1` | 0,3/0,2/0,2/0,2/0,1 | 2 | 4/4 | 1 | 0 | 1 |
| `rca-engine-r2` | 0,3/0,2/0,2/0,2/0,1 | 3 | 4/4 | 1 | 0 | 2 |
| `rca-engine-r3` | 0,2 × 5 | 2 | 4/4 | 1 | 0 | 3 |
| `rca-engine-r4` | 0,2 × 5 | 3 | 4/4 | 1 | 0 | 4 |

Cả 4 hòa hoàn toàn, nên luật phá hòa chọn r1, tức đúng cấu hình phát triển. Báo cáo viết thẳng: **"Validation không cho thông tin để chọn trọng số hay độ dài đường. Không tham số nào được học từ validation."**

**Hồ sơ để kiểm lại:**

| Mục | Nội dung |
| --- | --- |
| Ledger | `evaluations/rca-engine-validation-v1/ledger.jsonl`, 12 dòng: `setup` (commit `2459c5c`, chứa `000a67d`), `prepare` (sinh lại điểm bất thường, sha256 trùng bản đã commit), 4 cặp `score_started`/`score`, `select`, `freeze`; không có `score_failed` |
| Kiểm trước mỗi bước | Code sạch, và code chấm điểm giống hệt merge commit của file khai báo |
| Bản niêm phong | `configs/rca-engine-v1.json`: config dev sha256 `8d10f85e…`, cờ `--weights=A=0.3,T=0.2,P=0.2,E=0.2,V=0.1 --max-path-length=2`, 13 config ghim |
| Dấu nhận diện | `config_ref` = `rca-engine-dev.v1#rca-engine:511102e3c526`; mọi kết quả ở test phải mang đúng chuỗi này |
| Tái lập | Chạy lại vào thư mục riêng cho kết quả **giống hệt từng file** ở cả 4 cấu hình, khoảng 1 phút một lượt |
| Chi phí | 1,7–1,9 giây mỗi incident, gồm dựng graph |

Review trước khi chấm bắt hai lỗi của chương trình chọn. Chúng được sửa trước bước `setup`, nên không phải bỏ lần chấm nào.

### 5.5. Engine cạnh baseline trên validation: cùng 4/4 với `base-manual-auto`

Cùng 4 run lỗi, cùng incident `fused`, cùng dữ liệu phát hiện (kiểm bằng sha256):

| Phương pháp | Top-1 | Top-3 | MRR | Hạng C2 | C3 | C4 | C6 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| **RCA engine** | 4/4 | 4/4 | 1 | 1 | 1 | 1 | 1 |
| `base-manual-auto` | 4/4 | 4/4 | 1 | 1 | 1 | 1 | 1 |
| Max anomaly | 3/4 | 4/4 | 0,833 | 1 | 3 | 1 | 1 |
| Graph-aware simple | 3/4 | 4/4 | 0,833 | 1 | 3 | 1 | 1 |
| Earliest anomaly | 3/4 | 3/4 | 0,775 | 1 | 10 | 1 | 1 |
| Ngưỡng tĩnh | 3/4 | 3/4 | 0,775 | 1 | 10 | 1 | 1 |
| SimpleRCA | 3/4 | 3/4 | 0,786 | 1 | 7 | 1 | 1 |
| BARO | 2/4 | 2/4 | 0,625 | 1 | 4 | 1 | 4 |
| Mốc hằng | 1/4 | 3/4 | 0,486 | 2 | 9 | 3 | 1 |
| Mốc ngẫu nhiên | 0/4 | 1/4 | 0,243 | 2 | 9 | 9 | 4 |

"Mốc hằng" luôn trả một thứ tự cố định; "mốc ngẫu nhiên" xếp bừa. Chúng cho biết đoán mò được bao nhiêu.

**Đọc đúng chỗ khác biệt ở C3 (điểm yếu cần nói thẳng).** Engine chỉ khác 4 baseline dựa trên điểm bất thường (Max anomaly, Earliest anomaly, ngưỡng tĩnh, Graph-aware simple) ở C3. Khác biệt đó **không phải năng lực riêng của engine**, vì hai lý do.

Thứ nhất, `ai` không có bằng chứng độc lập nào (A = 0,001). Mọi thứ là **một tín hiệu** do `ai-worker` quan sát, được chuyển sang `ai` nhờ owner-map. Thứ hai, `base-manual-auto` cũng đúng C3 nhờ **cùng luật quy về chủ sở hữu** đó. Vậy điều C3 chứng minh là "luật owner-map có ích", không phải "engine thông minh hơn".

Biên ở C3 cũng chỉ là 0,10 (0,60 so với 0,50), và như đã tính ở mục 3.0, bỏ P hoặc bỏ E là thua. Với trọng số bằng nhau thì biên rộng hơn (0,64 so với 0,40).

Còn hai giới hạn của bảng này. Với 4 run, chênh lệch một run không có ý nghĩa thống kê. Và mọi phương pháp đều có incident để chẩn đoán ở cả 4 run, nên chưa thấy được lỗi phát hiện ảnh hưởng tới RCA ra sao.

### 5.6. Giới hạn đã ghi (báo cáo validation mục 5, `known_risks`)

- **Validation không phải dữ liệu mới với engine.** Kết quả baseline đã biết trước, pilot có cùng 4 case, và có luật sinh từ pilot C3. Chỉ run test là run mới; test cũng vẫn là 4 case đó.
- **Validation quá nhỏ.** Với 4 run lỗi, Top-1 chỉ có 5 mức (0/4 tới 4/4), và lựa chọn hoàn toàn do luật phá hòa.
- **Số lần được thử không đều.** Engine 4 cấu hình, Max anomaly 1, `base-manual-auto` và SimpleRCA 8, Graph-aware simple 6, BARO 2.
- **Chưa kiểm chứng** ở thời điểm đó: các prior async, auth, shared; điểm yếu của A khi root cause im lặng (mục 3.1); P của C6 lúc 0 lúc 1 (mục 3.3).
- File `scores/*.json` còn đường dẫn tuyệt đối của máy chạy. Task-01 tuần 19 sửa code sinh ra chúng, còn các file đã chấm giữ nguyên.

---

## 6. Phép biến đổi E3 `degradation.v1` (task-06)

### 6.1. Vì sao làm ở tuần 18

**Ý chính:** E3 hỏi "khi camera bị che bớt, phương pháp nào còn chỉ đúng thủ phạm?". Muốn hỏi được thì phải có công cụ che camera đúng cách. Plan v0.4 đặt việc **chạy** E3 ở tuần 20. Nhưng protocol đòi cấu hình E3 phải có mặt trong bản niêm phong tuần 19 (mục 6.3), và phải được kiểm là chạy được **trước** khi niêm phong (mục 6.2, 13.1). Tuần 19 đã kín 22 run test, nên phần **cài đặt** được kéo lên tuần 18. Phạm vi không đổi.

### 6.2. Sáu biến thể

Mọi biến thể làm **trên bản sao dữ liệu của cùng một run**, không chạy lại tải hay lỗi. Nhờ vậy so được theo cặp: cùng run, cùng đáp án, chỉ khác lượng dữ liệu nhìn thấy.

| Tên biến thể | Gọi tắt | Làm gì |
| --- | --- | --- |
| `rq4-full` | mốc | Dữ liệu đầy đủ, dùng để so |
| `rq4-trace-keep50` | `keep50` | Giữ khoảng 50% trace |
| `rq4-trace-keep10` | `keep10` | Giữ khoảng 10% trace, gần mức lấy mẫu thường gặp ở hệ thống thật |
| `rq4-log-no-trace-id` | | Xóa `trace_id`, `span_id` khỏi mọi log; nội dung log giữ nguyên |
| `rq4-drop-m` / `rq4-drop-t` / `rq4-drop-l` | `drop-m` / `drop-t` / `drop-l` | Bỏ hẳn metric / trace / log |

Ba quy ước:

- **Giữ hoặc bỏ nguyên cả trace**, không cắt lẻ từng span, để trace còn lại vẫn đọc được từ đầu tới cuối. Metric và log giữ nguyên; log trỏ tới trace đã bỏ được gắn cờ `trace_dropped_by_degradation`.
- **Không điền 0 vào chỗ bị bỏ.** Nguồn bị bỏ được ghi là `filtered_by_degradation`. Camera tắt khác với camera quay một căn phòng trống: điền 0 là nói dối rằng "không có gì xảy ra".
- **Tỉ lệ 50% và 10% chốt theo thiết kế**, không chỉnh theo kết quả.

### 6.3. Seed và vì sao tập 10% nằm trong tập 50%

Việc bỏ trace phải ngẫu nhiên, nhưng chạy lại phải ra đúng tập cũ. Vì vậy chương trình không gieo xúc xắc mà tính cho mỗi trace một con số u trong [0, 1) từ chính `trace_id` và một seed cố định **20261201**: lấy 8 byte đầu của sha256(`"20261201:<trace_id>"`), đọc thành số, chia cho 2⁶⁴. Cùng `trace_id` thì u luôn như nhau. Trace được giữ khi u nhỏ hơn tỉ lệ giữ.

**Ví dụ thật.** Trace `373b6777…` là bằng chứng chính của demo C3 (mục 4.3). u của nó là 0,197. Vì 0,197 < 0,5 nên trace này còn ở mức 50%; vì 0,197 ≥ 0,1 nên nó mất ở mức 10%.

Cùng một u được so với cả 0,1 và 0,5, nên **mọi trace giữ ở 10% chắc chắn cũng được giữ ở 50%**. Nhờ vậy khi so hai mức, khác biệt chỉ đến từ việc bớt trace, không phải từ "lần này rút trúng trace khác".

**Hồ sơ của mỗi bản biến đổi.** Nó nằm ở thư mục riêng `telemetry-<biến thể>/`, ghi bản gốc, loại biến đổi, sha256 của config, seed và số bản ghi trước/sau. Nó không ghi đè thư mục đã có, và có phiếu chất lượng riêng. Phiếu đó tách lý do do cố ý làm thiếu (tiền tố `filtered_by_degradation:`) khỏi lý do có sẵn ở nguồn. Phiếu của bản đầy đủ không đổi, nên mọi lựa chọn trước đó trên validation không bị ảnh hưởng.

### 6.4. Kiểm khả thi hai bước, không chấm

Lệnh `degradation-feasibility` chỉ hỏi "các biến thể có chạy được không". Nó sinh biến thể, kiểm chất lượng, tính feature, z và điểm `fused`. Nó **không dựng incident, không đọc đáp án, không chấm**, để không ai vô tình thấy trước kết quả E3 trên validation.

1. **Pilot C3 trước.** Đủ 6 biến thể chạy được: giữ 7.116/14.142 trace ở mức 50% và 1.431/14.142 ở mức 10%. Bước này cùng review bắt được một lỗi: phiếu chất lượng gắn lý do `duplicates` giả cho `rq4-log-no-trace-id`. Lỗi sửa ở `655aaa5`, trước bước 2; file `pilot-feasibility.md` giữ nguyên bản sinh trước khi sửa.
2. **6 run validation** sau merge `000a67d`: **36/36 biến thể** (6 run × 6 biến thể) chạy được. Tỉ lệ giữ thật là 0,496–0,508 và 0,099–0,104; không span nào mất cha. Riêng run `healthy-spike` vốn chỉ có mẫu trace (ngân sách export 20.000), nên mức 10% ở run này còn khoảng 5% số trace gốc. Không phải đổi tỉ lệ hay nâng version config.

### 6.5. Hai phát hiện bất ngờ

- **Không nối async được bằng `message_id`.** Protocol 13.4 dự tính: khi trace bị bỏ, vẫn nối bên gửi với bên nhận qua mã tin nhắn RabbitMQ. Kiểm thật thì span gửi (PRODUCER) **không có** `messaging.message.id` ở cả 7 run (0/302 ở pilot C3; 0/179–0/302 ở validation), dù span nhận (CONSUMER) có 100%; log cũng không có. Cách này **không khả thi**: khi trace bị bỏ, quan hệ async chỉ còn theo sơ đồ thiết kế và metric hàng đợi. Sửa cách ghi trace ngay trước campaign sẽ làm dữ liệu không đồng nhất, nên nhóm ghi đây là giới hạn của E3.
- **Bỏ metric làm mất dấu hiệu chính của C6.** Ở `rq4-drop-m`, cờ `telemetry_silent:identity` biến mất, vì không có metric thì không suy ra được một tiến trình đang "im lặng". Đây là hệ quả đúng của điều kiện, phải ghi khi diễn giải E3 ở C6.

Review còn thấy **nhiều phương pháp chưa chịu được nguồn vắng mặt**. Engine và Graph-aware simple dừng vì dựng graph cần cả metric lẫn trace; `base-manual-auto` và BARO dừng khi thiếu file; SimpleRCA dừng khi thiếu trace. Việc sửa giao cho task-07.

---

## 7. Pipeline một lệnh `aiops-training analyze` (task-07)

### 7.1. Làm gì

**Ý chính:** trước task này, muốn đi từ một run tới kết luận phải gõ lần lượt nhiều lệnh. `analyze` gộp tất cả thành một, đúng định nghĩa M4 của plan v0.4: "một lệnh từ `run_id` ra incident + Top-3 ứng viên + evidence, kèm các baseline (gồm SimpleRCA, BARO) và `base-manual-auto`". Nó không viết lại chuỗi xử lý; mỗi bước gọi đúng lệnh đã có, trong cùng tiến trình.

```bash
uv run aiops-training analyze --telemetry ../experiments/runs/<run_id>/telemetry --with-baselines  # đọc bản đã export
uv run aiops-training analyze --k6-summary ../experiments/runs/<run_id>/k6-summary.json --with-baselines  # tự export từ stack
scripts/demo_analyze.sh ../experiments/runs/<run_id> [--export]                                   # bản demo, in thời gian
```

**15 bước** (đếm từ `pipeline-manifest.json` của 4 run demo):

```text
export → quality → features (30 s) → apply_baseline → detect fused → detect static → incidents
→ engine (rca-engine.v1, graph dựng trong engine)
→ 7 baseline theo rca-e2.v1: Max anomaly, Earliest, ngưỡng tĩnh, Graph-aware simple, base-manual-auto, SimpleRCA, BARO
```

### 7.2. Các lưới an toàn

- **Mã thoát theo bước.** Nhìn mã là biết hỏng ở đâu: 10 đầu vào, 11 export, 12 quality, 13 chất lượng `fail`, 14 feature, 15 robust z, 16 detector, 17 incident, 18 engine, 19 baseline, 20 tổng hợp. Thông báo giữ lỗi gốc.
- **Manifest của lần chạy** (`pipeline-run.v1`). Ghi từng bước, mã thoát, thời gian, **sha256 mọi file và config**, commit và cờ `dirty` (code có sửa dở không). Ghi cả khi dừng giữa chừng.
- **Kiểm config niêm phong.** Trước khi chạy, sha256 của mọi config ghim trong `rca-engine-v1.json` và `rca-e2-v1.json` phải khớp; lệch thì dừng mã 10.
- **Không đọc đáp án.** Pipeline chỉ gọi được các lệnh trong danh sách `ALLOWED_COMMANDS`, và danh sách đó không có lệnh chấm. So với đáp án là việc riêng, làm sau (`evaluate-detection`, `evaluate-rca`).
- **Chịu được thiếu dữ liệu.** Chất lượng `fail` thì dừng mã 13, trừ khi bật `--continue-on-quality-fail`. Nguồn được khai là không dùng được thì chạy tiếp với phần còn lại: engine và Graph-aware simple không dựng graph khi thiếu trace; `base-manual-auto` bỏ bước cần nguồn đó và từ chối khi hết căn cứ; SimpleRCA bỏ luật trace; BARO từ chối khi thiếu metric.

### 7.3. Bằng chứng không đổi hành vi

- **Gộp lệnh không đổi kết quả.** Trên pilot C3, một lệnh kèm 7 baseline chạy khoảng 70 giây. So với gõ từng lệnh riêng, feature, bảng z, điểm bất thường, incident và kết quả của 8 phương pháp **giống hệt** (chỉ khác sha256 của file có ghi giờ sinh). 6 biến thể suy giảm của run này cũng chạy hết.
- **Sửa đường "thiếu nguồn" không đổi kết quả khi đủ nguồn.** Chạy lại 8 phương pháp đã niêm phong trên 6 run validation: **64/64 file kết quả trùng từng byte** với bản đã commit.

---

## 8. Gate M4: demo 4 case từ môi trường sạch (task-08)

### 8.1. Gate M4 đòi gì, và ngoại lệ

Gate M4 là cột mốc "có bản chạy được từ đầu tới cuối". Bản gốc (plan v0.4) đòi hai người kiểm chéo: "A chạy case do B chọn và B chạy case do A chọn; so với ground truth, ghi rõ case thành công và thất bại". Giai đoạn tự bắt kịp không có người thứ hai, nên nhóm thay bằng **chạy lại từ môi trường sạch theo một checklist**, checklist được commit trước run đầu tiên. Việc thay này được ghi là ngoại lệ.

**Vì sao chạy 4 run demo mới** thay vì dùng run cũ: stack chỉ giữ telemetry 24 giờ, nên run cũ không còn dữ liệu để export. Chỉ run mới mới kiểm được bước thật "từ `run_id` tự export telemetry", và so được với bản export của runner. Run demo dùng seed 41 chưa dùng ở đâu, `run_id` có tiền tố `demo-`, mang nhãn split `pilot`, và không thuộc dataset.

### 8.2. Checklist môi trường sạch

Checklist commit `46b4ff2` lúc 11:24:32 UTC 01/12/2026, trước run đầu 11:40:09 UTC.

| Bước | Làm gì | Ghi nhận |
| --- | --- | --- |
| 1. Chuẩn bị máy | Dừng mọi thứ không thuộc đồ án; ghi phiên bản công cụ | RAM khả dụng 7,1 → 8,6 GB, swap 3,2 → 1,5 GB. Docker 29.10.1, Compose v5.3.0, Node v22.22.0, pnpm 11.19.0, uv 0.12.5 |
| 2. Clone sạch | Clone mới ở commit cố định | `~/DATN/m4-clean-20261201`, `git status` rỗng, `.env` chép từ `.env.example` |
| 3. Dữ liệu không commit | Chép kế hoạch phiên Moodle | sha256 `471ef74a…` khớp |
| 4. Dependency | `pnpm install --frozen-lockfile`, `uv sync --frozen --group baro` | Đạt |
| 5. Image | Build `--no-cache` | 7 image service (60–77 s mỗi image), rồi thêm 4 worker và 5 image observability mà README bỏ sót: 16 image tự build mang ngày 01/12/2026 |
| 6. Config niêm phong | Chạy test pipeline và tập ứng viên | Đạt; `analyze` tự kiểm sha256 ở mỗi run |
| 7. Chạy | 4 run tuần tự | 11:40:09–16:52:17, mọi run `completed`, `analyze` thoát 0 |
| 8. Sau khi chạy | Chép ledger và kết quả | Vào `aiops-platform/training/evaluations/m4-demo-v1/` |

**Lỗi gặp và cách xử lý:**

- **Cổng 3000 bị chiếm** bởi dev server Next.js của dự án khác, trong khi k6 luôn gọi gateway ở cổng này. Dừng nó, cùng một service Node ở 3092 và hai container Postgres/Redis không liên quan.
- **README bỏ sót 9 image** phải build. Đã sửa README.
- **Ledger cả 4 run ghi `code_dirty = true`** (code có file sửa dở). Lý do là file log được ghi ngay ở gốc bản clone, còn code vẫn đúng `46b4ff2`; `pipeline-manifest.json` ghi `dirty = false`.
- **Script đối chiếu với đáp án** lần đầu xóa nhầm `manifest.json` nên bộ chấm báo `prediction_not_in_manifest`. Sửa script và chạy lại.
- **Timeout export của `analyze`** mặc định 15 giây, quá ngắn (runner dùng 60 giây). Thêm cờ `--export-timeout-seconds` ngay trong commit của checklist.

### 8.3. Run và thời gian

4 run `demo-c{2,3,4,6}-normal-mixed-s41-20261201`, tải `normal-mixed` (ngày học thường) dài 48 phút. Fault bắt đầu C2 11:58:50, C3 13:14:15, C4 14:36:46, C6 15:54:17 UTC. Mọi run `completed`, gate thực thi `pass`, ground truth `valid`; không run nào phải chạy lại. k6 ở C6 thoát mã 99, nghĩa là có ngưỡng chấp nhận (threshold) của k6 không đạt; điều này bình thường khi `identity` bị pause.

| Bước | Thời gian |
| --- | --- |
| Reset + seed | 34–43 s |
| Workload (gồm lỗi) | 49,0 phút |
| Runner: export + quality + ground truth + feature | 11,5–18,4 phút |
| Pipeline: export từ stack | 11,4–14,5 phút |
| Pipeline: quality / feature | khoảng 23–24 s / khoảng 17 s |
| Pipeline: z + detector + incident | 0,8 s |
| Pipeline: RCA engine (gồm graph) | 1,3–1,4 s |
| Pipeline: 7 baseline (BARO khoảng 17 s) | 18,5–19,1 s |

Một case đầu tới cuối 75–83 phút (C2 75,3; C3 82,5; C4 77,5; C6 76,8); **tổng 5 giờ 12 phút**. **Phần phân tích sau khi có telemetry khoảng 1 phút mỗi run; export chiếm 11–15 phút.** Khi trình bày "nhanh", chỉ nói số này, không so "nhanh hơn người X lần".

### 8.4. Kết quả phát hiện và RCA (không phải số đánh giá)

**Phát hiện:** 4/4, **0 báo động giả**, mỗi run đúng 1 incident. Độ trễ C2 79 giây, C3 595 giây, C4 84 giây, C6 68 giây. C3 chậm vì triệu chứng chỉ xuất hiện khi có job AI gọi LLM. Ở run này, lời gọi đầu tiên đến 482 giây sau khi bật lỗi. Đây là giới hạn đã biết của C3.

**Hạng của root cause:**

| Phương pháp | C2 `course` | C3 `ai` | C4 `media` | C6 `identity` | Top-1 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **RCA engine** | 1 | 1 | 1 | 1 | 4/4 | 1 |
| `base-manual-auto` | 1 | 1 | 1 | 1 | 4/4 | 1 |
| Graph-aware simple | 1 | 4 | 1 | 1 | 3/4 | 0,81 |
| Max anomaly | 1 | 10 | 1 | 1 | 3/4 | 0,78 |
| Earliest anomaly | 1 | 10 | 1 | 1 | 3/4 | 0,78 |
| Ngưỡng tĩnh | 1 | 10 | 1 | 1 | 3/4 | 0,78 |
| SimpleRCA | 1 | 5 | 1 | 2 | 2/4 | 0,68 |
| BARO | 1 | 10 | 8 | 9 | 1/4 | 0,33 |

Không phương pháp nào từ chối. Khác validation ở bốn chỗ: SimpleRCA trượt thêm C6; BARO trượt thêm C4; Max anomaly xếp `ai` hạng 10 (validation hạng 3); và P của engine ở C6 bằng 0 (validation bằng 1).

**Bằng chứng chính của engine** (hạng 1, điểm, biên với hạng 2):

| Case | Hạng 1 | Bằng chứng đầu | Biên |
| --- | --- | --- | --- |
| C2 | `course` 0,767, `dependency_latency` | `service.latency_p95` 2,30 s (z 228) từ 11:58:45; 800 span CLIENT chậm tới `course-postgres` trong 345 trace, chậm nhất 2.451 ms | 0,767 / 0,003 |
| C3 | `ai` 0,600, `dependency_latency` | `edge.duration_p95` `ai-worker → ai-llm-provider` 10 s (trần histogram; lời gọi thật 34,8 s), z ≈ 1.000; 2 span trong 1 trace | 0,600 / 0,500 |
| C4 | `media` 0,947, `dependency_latency` | `service.latency_p95` 2,23 s (z 220); 7 span CLIENT chậm `gateway-media` | 0,947 / 0,489 |
| C6 | `identity` 0,800, `dependency_unavailable` | Im lặng từ 15:54:30; 128 span CLIENT lỗi `gateway-identity`; `edge.duration_p95` z 966 | 0,800 / 0,297 |

**Vì sao các phương pháp khác trượt** (phân loại nguyên nhân theo pilot report mục 4.2):

| Phương pháp, case | Nguyên nhân | Loại |
| --- | --- | --- |
| 4 baseline điểm bất thường, C3 | Tín hiệu duy nhất tính cho bên gọi `ai-worker` (điểm 499,8); `ai` không có cửa sổ vượt ngưỡng | Thành phần điểm |
| SimpleRCA, C3 và C6 | Xếp theo **số cảnh báo**; `media` có 10 cảnh báo do biến động tải, đứng trên | Luật của baseline |
| BARO, C4 | Cột CPU dao động theo tải át metric độ trễ của `media` sau chuẩn hóa median/IQR | Thành phần điểm |
| BARO, C3 | Tín hiệu độ trễ là metric phía gọi `ai-worker`, không quy về `ai` | Thành phần điểm |
| BARO, C6 | Metric của `identity` "sống" thêm khoảng 5 phút sau pause vì Collector giữ giá trị cuối; BARO không đọc cờ `telemetry_silent` | Telemetry dùng được |

**Engine không trượt case nào, nhưng có hai điểm yếu lộ ra.** C3 mong manh: chỉ một tín hiệu, 2 span trong 1 trace, biên 0,10. Ở C6, graph không đóng góp gì: P = 0, đường lan truyền rỗng, còn 0,800 đến từ A, T, E, V đều bằng 1 (0,3 + 0,2 + 0,2 + 0,1). Cơ chế giải thích ở mục 3.3.

### 8.5. Export của pipeline so với của runner, và kết luận Gate M4

Run demo có hai bản export của cùng một khung thời gian, một do runner và một do pipeline, nên so được với nhau. Metric và log **trùng số bản ghi** (ví dụ C2 có 1.890.662 metric và 28.522 log ở cả hai). Trace của pipeline nhiều hơn 6–9 trace (≤ 0,08%). Lý do: export của runner chạy ngay sau tải và chạm giới hạn số kết quả tìm kiếm của Tempo 16 lần, nên mất vài trace; export của pipeline chạy muộn hơn và không chạm. Ở cao điểm lỗi này nặng hơn nhiều (độ phủ còn 0,70), nên tuần 19 sửa export trace thành v2, xem [`17`](17-week-19-freeze-and-preregistration.md) mục 3.2.

**Kết luận: Gate M4 đạt, với ngoại lệ ở mục 8.1.** Một lệnh từ `run_id` (qua `k6-summary.json`) ra incident, Top-3 và bằng chứng, kèm 7 baseline đã niêm phong, chạy được trên 4 run mới từ môi trường sạch. Mọi bước thoát 0, manifest có sha256 mọi file.

Về độ đúng, engine và `base-manual-auto` cùng 4/4, nên demo **không đủ để nói engine hơn**. Giới hạn của demo: chỉ 4 run và không phải số đánh giá; case do chính người làm chọn; kịch bản giống dữ liệu đã dùng để phát triển engine. Không sửa engine theo kết quả demo.

### 8.6. Vì sao lần chạy checklist không tính cho Gate R điều kiện 5

Gate R điều kiện 5 (plan v0.4) đòi **chính Bách tự dựng stack từ máy sạch theo README và giải thích được W1–W7** (bảy workflow của hệ thống). Điều kiện này kiểm **hiểu biết của người làm đồ án**, không kiểm testbed.

Lần chạy checklist tuần 18 do **agent** thực hiện theo ủy quyền của Bách. Nó chứng minh "stack dựng được từ máy sạch theo hướng dẫn", không chứng minh "Bách tự dựng được và giải thích được". Vì vậy lần đó không được tính, và điều kiện vẫn mở. Nó không chặn các tuần sau vì không thay đổi testbed hay pipeline.

Nhận xét của người viết: trước buổi bảo vệ, tự chạy lại checklist này (chỉ cần một case) vừa đóng được điều kiện 5, vừa là cách luyện trả lời câu "em tự dựng lại được không".

---

## 9. Những gì đã thay đổi so với thiết kế ban đầu

| Thiết kế cũ ([`08`](08-ai-rca-design.md)) | Thực tế tuần 18 |
| --- | --- |
| Ví dụ C6: A(`identity`) "khó đo", V "trung bình" | A 1 (im lặng tính là tối đa), V 1 (span và log của bên gọi được tính cho chủ sở hữu) |
| Ví dụ C2: P(`course`) "cao" | P = 0 ở validation và demo, vì cửa sổ `gateway` đã tính cho `course` |
| Trọng số "chỉ hiệu chỉnh trên validation" | Có chấm 2 bộ trọng số × 2 độ dài đường, nhưng hòa hoàn toàn; giữ bộ tham chiếu. Trọng số chưa được kiểm chứng bằng thực nghiệm |
| Async: chỉ xét hàng đợi của bên nhận | Mũi tên hai chiều, prior 0,8 |
| Auth: cộng điểm khi có lời gọi lấy lại khóa (`*-identity-jwks`) | Mũi tên auth với dung sai 90 giây; ứng viên không có dấu hiệu riêng thì hệ số 0. Lời gọi lấy khóa chỉ xuất hiện sau lúc phát hiện ở cả hai run C6 |
| Không nói tới: service trung gian phải có triệu chứng, mẫu số của P, độ dài đường | Có, kèm bảng truy nguồn 11 luật (mục 3.7) |
| Ngưỡng `insufficient_evidence` và `edge_type_prior` chọn trên validation | Luật cố định khai báo trước (mục 5.3) |
| Ví dụ JSON C6: `dependency_identity` `gateway-identity-token`, đường `["identity","gateway"]`, metric Prometheus thô | Demo C6: `dependency_identity` null (căn cứ là im lặng), đường rỗng, metric lấy từ bảng feature |
| `RcaIncidentResult` gọn | Thêm `components`, `diagnostics`, `model.*`, và các trường của bằng chứng (mục 4.3) |
| "Một phép thử độ bền: bỏ 50% trace" | 6 biến thể E3 (ADR-007) |
| C3 "tùy luật quy về chủ sở hữu"; C4 "engine có thể trượt" | C3: engine và `base-manual-auto` đúng nhờ owner-map, 4 baseline điểm sai. C4: mọi phương pháp đúng, trừ BARO ở demo |
| M4 ở tuần 19, hai người chia việc (plan v0.3) | M4 cuối tuần 18, mọi task do Bách; đạt với ngoại lệ ở mục 8.1 |
| Trả lời hội đồng: "tham số hiệu chỉnh trên validation tách biệt" | Phải sửa: **không tham số nào của engine học được từ validation**, và validation không phải dữ liệu mới với engine |

Không đổi: thứ tự phá hòa; "Hướng 2" (ranker học máy) vẫn không làm (Stretch, ADR-006); E6 (RCAEval) không bắt đầu ở tuần 18.

---

## 10. Nối với câu hỏi nghiên cứu và bằng chứng E1–E8

Cột giữa là phần tuần 18 chuẩn bị. Cột phải là kết quả thi thật, có sau ở tuần 20; chi tiết ở file [`20`](20-week-20-final-test-results.md).

| Bằng chứng | Tuần 18 đóng góp gì | Kết quả trên 22 run test |
| --- | --- | --- |
| **E1** (phát hiện) | Demo 4/4, 0 báo động giả (minh họa) | 16/16 run lỗi, 0 báo động giả trên 6 run khỏe; chỉ mô tả |
| **E2** (bảng chính) | `rca-engine.v1` niêm phong cạnh 7 baseline; thấy trước rằng engine chỉ khác các baseline điểm ở C3 | Engine 16/16. Đạt khi so với SimpleRCA và BARO; không đủ bằng chứng để kết luận khác biệt với ngưỡng tĩnh và Max anomaly |
| **E3** (dữ liệu bị thiếu) | `degradation.v1`, chạy được 36/36; hai giới hạn ở mục 6.5 | Không đủ bằng chứng để kết luận khác biệt với `base-manual-auto` ở `keep10` và `drop-t` |
| **E4** (chi phí) | Phân tích khoảng 1 phút sau khi có telemetry; tối đa 5 bằng chứng mỗi ứng viên | Engine trả sẵn 2–5 bằng chứng ở hạng 1; `base-manual-auto` mở 3–5 thứ; chỉ mô tả |
| **E5** (ablation) | Công tắc tắt từng phần; ghi trước phần chồng giữa A và E | Không biến thể nào đạt; tắt graph làm trượt 4 run C3 |
| **E8** (case study C6) | Chuỗi bằng chứng thật của C6 | P = 1 ở run được chọn; chỉ mô tả |

**Câu hội đồng có thể hỏi:**

1. **"Engine của em có tốt hơn cách thủ công không?"** Em không có bằng chứng để nói vậy. Khi dữ liệu đầy đủ, engine và `base-manual-auto` cùng đúng 4/4 ở validation, 4/4 ở demo và 16/16 ở test. Khi chỉ còn 10% trace hoặc mất hẳn trace, em đăng ký trước giả thuyết engine đúng nhiều hơn. Kết quả là không đủ bằng chứng để kết luận khác biệt: mỗi điều kiện chỉ có 1 run hai bên khác nhau.
2. **"Engine thắng 4 baseline ở C3, sao em nói không phải năng lực riêng?"** Vì `ai` không có bằng chứng độc lập (A = 0,001). Mọi bằng chứng là một tín hiệu ở `ai-worker`, được chuyển sang `ai` nhờ owner-map; `base-manual-auto` dùng cùng luật nên cũng đúng. Biên chỉ 0,10; bỏ P hoặc bỏ E là thua.
3. **"Trọng số 0,30/0,20/… lấy ở đâu, có tối ưu không?"** Lấy từ blueprint, chưa được chứng minh là tối ưu. Em khai báo trước 2 bộ trọng số × 2 độ dài đường; cả 4 đều 4/4 nên luật phá hòa giữ bộ tham chiếu. Phép tính ở C3 cho thấy biên phụ thuộc trọng số.
4. **"Sao không chọn ngưỡng từ chối trên validation như thiết kế?"** Trên validation chỉ run lỗi mới có incident, nên mọi ngưỡng từ chối chỉ có thể làm giảm Top-1 và "chọn" luôn ra "tắt". Em thay bằng luật cố định khai báo trước, và ghi là sai lệch.
5. **"Em có chỉnh engine sau khi nhìn dữ liệu không?"** Có, trên pilot, và em kê đủ 11 luật đặt sau pilot hoặc review, kể cả luật sinh từ pilot C3. Không luật nào gọi tên case hay service. Validation chấm đúng một lần, ghi ledger; demo không dẫn tới sửa gì.
6. **"A và E cùng đọc độ trễ của cạnh, vậy có đếm hai lần không?"** Cùng tín hiệu nhưng cho hai người khác nhau: A tính cho bên gọi, E tính cho chủ sở hữu. Khi bên bị lỗi vừa là chủ vừa là bên gọi (C2: `course` gọi `course-postgres`), nó được cả hai điểm, nên em không coi A và E là hai bằng chứng độc lập.

---

## 11. Việc chuyển sang tuần 19

Những việc tuần 18 để lại, và chuyện gì đã xảy ra với chúng:

- **Niêm phong và đăng ký trước** toàn bộ config cùng giả thuyết E1–E5: xong ở tuần 19 ([`17`](17-week-19-freeze-and-preregistration.md) mục 5).
- **Hai chỗ của bộ chấm phải sửa:** artifact còn đường dẫn tuyệt đối, và trạng thái chất lượng lấy nhầm từ phiếu của runner thay vì của dữ liệu được phân tích. Xong ở task-01 tuần 19 ([`17`](17-week-19-freeze-and-preregistration.md) mục 1).
- **Export trace chạm giới hạn tìm kiếm của Tempo:** sửa thành export v2 ([`17`](17-week-19-freeze-and-preregistration.md) mục 3.2).
- **P = 0 ở demo C6:** soát ở task-02 tuần 19, đúng thiết kế, không sửa ([`17`](17-week-19-freeze-and-preregistration.md) mục 2).
- **Không sửa engine theo demo;** báo cáo nguyên trạng ở E2–E4.
- **Lần dựng sạch sau:** build lại mọi image có `build` trong `compose.full.yaml` và `compose.faults.yaml`; ghi log ra ngoài bản clone.
- **Gate R điều kiện 5** vẫn mở.

Lưu ý khi đọc tài liệu gốc: báo cáo validation mục 4.1 và pilot report mục 4.2, 7 có đoạn **bổ sung của tuần 19**; thư mục `evaluations/e3-pilot-dryrun-v1/` cũng là của tuần 19.

---

## Tóm tắt

- Engine chấm 10 service bằng năm điểm: A (bất thường tới đâu), T (có sớm không), P (giải thích được triệu chứng của service khác không), E (kết nối thuộc về nó có hỏng không), V (mấy nguồn xác nhận). Điểm cuối là `0,30·A + 0,20·T + 0,20·P + 0,20·E + 0,10·V`. Mỗi ứng viên kèm tối đa 5 bằng chứng, có `supports` và `refutes`.
- C3 là ví dụ nên thuộc: `ai` 0,600 thắng `ai-worker` 0,500 nhờ E và P, dù A của `ai` gần 0. Mọi thứ đến từ một tín hiệu, và `base-manual-auto` cũng đúng nhờ cùng owner-map.
- P của `identity` ở C6 bằng 1 hay 0 tùy có cửa sổ `gateway` nào mà tín hiệu mạnh nhất không phải cạnh tới ứng viên. Đúng thiết kế; engine vẫn đúng ở cả hai trường hợp.
- 11 luật đặt sau khi nhìn pilot hoặc review được kê khai; không luật nào gọi tên case.
- `rca-candidates.v2` khai báo 4 cấu hình trước khi chấm; cả 4 đạt 4/4 trên validation, luật phá hòa giữ cấu hình mặc định, niêm phong `rca-engine.v1`. Không tham số nào học được từ validation. Hai sai lệch có lý do: ngưỡng từ chối và prior là luật cố định.
- `degradation.v1`: 6 biến thể, seed 20261201, giữ/bỏ cả trace theo hash nên tập 10% nằm trong tập 50%; 36/36 chạy được. Không nối async bằng `message_id` được; bỏ metric làm mất dấu im lặng của `identity`.
- `aiops-training analyze`: 15 bước, mã thoát 10–20 theo bước, manifest có sha256 mọi file; sửa đường thiếu nguồn không làm đổi 64/64 kết quả đã commit.
- Gate M4 đạt (có ngoại lệ): 4 run demo từ clone sạch trong 5 giờ 12 phút; phát hiện 4/4, 0 báo động giả. Top-1: engine và `base-manual-auto` cùng 4/4, 4 baseline điểm 3/4, SimpleRCA 2/4, BARO 1/4.
- Checklist do agent chạy nên không tính cho Gate R điều kiện 5; điều kiện vẫn mở.

## Câu hỏi tự kiểm tra

1. Vì sao engine chỉ được phát triển trên run pilot, không được nhìn validation?
   <details><summary>Đáp án</summary>Kết quả baseline trên validation đã công bố trước khi engine có code. Nếu dùng validation để chỉnh công thức thì phép chọn trên validation sau đó mất ý nghĩa. Dù vậy pilot cùng 4 case với validation nên validation vẫn không phải dữ liệu hoàn toàn mới với engine.</details>

2. Ở C6, vì sao `identity` có A = 1, và vì sao `notification` lại có A = 0,99 dù dưới ngưỡng?
   <details><summary>Đáp án</summary>Ứng viên im lặng (mất telemetry) được coi là có điểm vô cực nên A = 1. Khi có ứng viên im lặng, mọi điểm hữu hạn được chia cho điểm hữu hạn lớn nhất rồi nhân 0,99, nên người có điểm hữu hạn lớn nhất (ở đây <code>notification</code>, điểm fused 0,93, dưới ngưỡng) nhận 0,99. Đây là điểm yếu đã ghi: A gần 1 không có nghĩa là bất thường.</details>

3. E khác A thế nào, dù cả hai cùng đọc tín hiệu `edge.*`?
   <details><summary>Đáp án</summary>Điểm fused (A) gộp z của cạnh về bên gọi; E quy cùng z đó về chủ sở hữu theo owner-map (hạ tầng của s, kể cả khi worker cùng chủ gọi; cạnh HTTP về bên được gọi; auth về <code>identity</code>). Ở C3, A dồn cho <code>ai-worker</code>, còn E dồn cho <code>ai</code>.</details>

4. P(`identity`) ở C6 bằng 1 ở validation nhưng 0 ở demo. Cơ chế là gì?
   <details><summary>Đáp án</summary>Cửa sổ của <code>gateway</code> có tín hiệu mạnh nhất là cạnh tới một ứng viên thì cả cửa sổ được tính cho ứng viên đó. Ở demo cả 4 cửa sổ <code>gateway</code> đều như vậy, nên không còn triệu chứng nào ở service khác, mẫu số của P bằng 0 và P = 0. Ở validation có thêm một cửa sổ điểm 2,91 mà tín hiệu mạnh nhất là log lỗi của chính <code>gateway</code>, nên <code>gateway</code> là nạn nhân và <code>identity</code> giải thích được trọn: P = 1. Nhận định cũ "P = 1 nằm đúng mép dung sai 15 s nên mong manh" không đứng vững, vì mũi tên auth có dung sai 90 s cho cùng giá trị.</details>

5. Vì sao dung sai thời gian là 15 s, và riêng cạnh xác thực là 90 s?
   <details><summary>Đáp án</summary>15 s bằng bước trượt cửa sổ của detector; hai onset cách nhau dưới một bước không phân biệt được thứ tự. Cạnh xác thực 90 s vì token còn hạn tới 60 s nên lỗi có thể lộ muộn; lần chạy thử tuần 13 đo 70–74 s sau khi dừng <code>identity</code>, pilot tuần 15 đo 10–20 s.</details>

6. `rca-candidates.v2` khai báo bao nhiêu tổ hợp engine, kết quả chấm ra sao, và chọn thế nào?
   <details><summary>Đáp án</summary>4 tổ hợp: 2 bộ trọng số (tham chiếu, bằng nhau) × <code>max_path_length</code> {2, 3}. Cả 4 đạt Top-1 4/4, MRR 1, không từ chối. Hòa hoàn toàn nên luật hòa chọn <code>tie_rank</code> 1, tức config dev, niêm phong thành <code>rca-engine.v1</code>.</details>

7. Hai sai lệch so với thiết kế ở `rca-candidates.v2` là gì, và lý do?
   <details><summary>Đáp án</summary>(1) Ngưỡng <code>insufficient_evidence</code> không chọn trên validation mà là luật cố định. Trên validation chỉ run lỗi mới có incident, nên mọi ngưỡng từ chối chỉ có thể làm giảm Top-1. (2) <code>edge_type_prior</code> cố định, vì 4 case MVP không có lỗi loại shared và chỉ hai case có async, nên validation không phân biệt được.</details>

8. Engine thắng 4 baseline điểm bất thường ở C3. Vì sao không được coi đó là năng lực riêng của engine?
   <details><summary>Đáp án</summary><code>ai</code> không có bằng chứng độc lập (A 0,001); mọi bằng chứng là một tín hiệu ở <code>ai-worker</code> được quy về <code>ai</code> nhờ owner-map, và <code>base-manual-auto</code> dùng cùng luật nên cũng đúng. Biên chỉ 0,10: bỏ P còn 0,44, bỏ E còn 0,40, đều dưới 0,50 của <code>ai-worker</code>. Với 4 run, chênh lệch một run không có ý nghĩa thống kê.</details>

9. Vì sao tập trace giữ ở mức 10% chắc chắn nằm trong tập giữ ở mức 50%?
   <details><summary>Đáp án</summary>Mỗi trace có một số u cố định tính từ sha256 của seed và <code>trace_id</code>. Trace được giữ khi u nhỏ hơn tỉ lệ giữ. Cùng một u, nếu u &lt; 0,1 thì chắc chắn u &lt; 0,5.</details>

10. Hai phát hiện bất ngờ khi kiểm khả thi E3 là gì?
    <details><summary>Đáp án</summary>Span PRODUCER không có <code>messaging.message.id</code> (0/302 ở pilot C3, 0/179–0/302 ở validation), nên không nối async bằng <code>message_id</code> được khi trace bị bỏ. Và <code>rq4-drop-m</code> làm mất cờ <code>telemetry_silent:identity</code> ở C6, vì không có metric thì không suy ra được runtime im lặng.</details>

11. Pipeline `analyze` chứng minh "không đổi hành vi" sau khi sửa phần xử lý thiếu nguồn bằng cách nào?
    <details><summary>Đáp án</summary>Chạy lại 8 tổ hợp đã niêm phong (<code>rca-e2.v1</code> + <code>rca-engine.v1</code>) trên 6 run validation bằng code mới: 64/64 prediction trùng từng byte với bản đã commit. Trên pilot C3, chạy một lệnh cho feature, z, điểm bất thường, incident và xếp hạng giống hệt chạy từng lệnh riêng.</details>

12. Gate M4 đạt với ngoại lệ gì, và vì sao lần chạy checklist không tính cho Gate R điều kiện 5?
    <details><summary>Đáp án</summary>Gate M4 gốc đòi "A chạy case B chọn và ngược lại"; không có người thứ hai nên thay bằng chạy lại từ môi trường sạch theo checklist commit trước. Gate R điều kiện 5 đòi chính Bách tự dựng stack và giải thích W1–W7; lần chạy checklist do agent làm theo ủy quyền, nên chỉ chứng minh stack dựng được, không chứng minh hiểu biết của Bách.</details>

13. Tự tính: ứng viên X có A 0,5; T 1; P 0,8; E 0; V 0,3. Ứng viên Y có A 1; T 0; P 0; E 1; V 0,6. Ai đứng trước? (số minh họa)
    <details><summary>Đáp án</summary>X = 0,3 × 0,5 + 0,2 × 1 + 0,2 × 0,8 + 0,2 × 0 + 0,1 × 0,3 = 0,15 + 0,2 + 0,16 + 0 + 0,03 = 0,54. Y = 0,3 + 0 + 0 + 0,2 + 0,06 = 0,56. Y đứng trước, biên 0,02.</details>

14. Một service bắt đầu lạ muộn hơn t0 45 giây; từ t0 tới lúc phát hiện là 85 giây. T của nó bằng bao nhiêu?
    <details><summary>Đáp án</summary>Trễ 45 giây quá dung sai 15 giây, nên T = 1 − (45 − 15) / 85 = 0,647. Đây là <code>media-worker</code> ở run <code>test-c4-normal-mixed-r2</code>.</details>
