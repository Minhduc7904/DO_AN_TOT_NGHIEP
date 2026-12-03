# Tuần 18: RCA engine chạy thật, chọn và niêm phong trên validation, biến thể E3, pipeline một lệnh và Gate M4

> **File này giải thích gì:** những gì đã làm ở tuần 18 của plan. Gồm năm thành phần điểm A, T, P, E, V của RCA engine đã cài thật (task-01, task-02), cách gom bằng chứng và kết quả `RcaIncidentResult` thật (task-02, task-03), ranker tuyến tính và cách chọn engine bằng tập ứng viên khai báo trước `rca-candidates.v2` (task-04, task-05), phép biến đổi quan sát suy giảm E3 `degradation.v1` (task-06), lệnh một phát `aiops-training analyze` (task-07), và demo 4 case từ môi trường sạch cho Gate M4 (task-08). Có thêm một mục riêng "engine trả lời câu hỏi gì cho người vận hành" để dùng khi trình bày.
>
> **Nguồn gốc (canonical):**
>
> - [`../plan/weekly/week-18_2026-11-29_to_2026-12-05/weekly-overview.md`](../plan/weekly/week-18_2026-11-29_to_2026-12-05/weekly-overview.md) và các card task-01 → task-08
> - [`../architecture/rca-engine-validation-report-v1.md`](../architecture/rca-engine-validation-report-v1.md) (chọn engine trên validation), [`../architecture/rca-mvp-pilot-report-v1.md`](../architecture/rca-mvp-pilot-report-v1.md) (pilot report Gate M4)
> - [`../guides/m4-clean-environment-checklist-v1.md`](../guides/m4-clean-environment-checklist-v1.md) (checklist môi trường sạch và kết quả thực hiện)
> - [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md) mục 6.1.5 (tập ứng viên của engine, bảng truy nguồn luật) và mục 13 (E3)
> - Config: [`rca-engine-dev-v1.json`](../../../aiops-platform/training/configs/rca-engine-dev-v1.json) (luật từng thành phần viết bằng chữ), [`rca-engine-v1.json`](../../../aiops-platform/training/configs/rca-engine-v1.json) (bản ghi freeze), [`rca-candidates-v2.json`](../../../aiops-platform/training/configs/rca-candidates-v2.json), [`degradation-v1.json`](../../../aiops-platform/training/configs/degradation-v1.json)
> - Code: [`../../../aiops-platform/training/src/aiops_training/rca/engine/`](../../../aiops-platform/training/src/aiops_training/rca/engine/) (`components.py`, `paths.py`, `evidence.py`, `ranker.py`), `src/aiops_training/telemetry/degradation.py`, `src/aiops_training/pipeline/analyze.py`; README [`../../../aiops-platform/training/README.md`](../../../aiops-platform/training/README.md) mục "RCA engine", "Pipeline một lệnh", "Quan sát suy giảm E3"
> - Kết quả máy đọc: [`../../../aiops-platform/training/evaluations/m4-demo-v1/`](../../../aiops-platform/training/evaluations/m4-demo-v1/), `evaluations/rca-engine-validation-v1/`, `evaluations/degradation-v1/`
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** 03/12/2026. Tuần canonical 29/11–05/12/2026; thực tế cả 8 task làm và merge trong 01–02/12/2026: bảng task PR #124; task-01 PR #125 (`361974a`), task-02 PR #126 (`902bfe0`), task-03 PR #127 (`e32e1ea`), task-04 PR #128 (`000a67d`), task-05 PR #129 (`a453b9d`), task-06 PR #130 (`e2b04b5`), task-07 PR #131 (`f87f392`), task-08 PR #132 (`f25ceba`, 02/12/2026). Mọi task do Bách phụ trách, review bằng agent riêng, PR do Bách merge theo ngoại lệ giai đoạn tự bắt kịp. Gate R điều kiện 5 vẫn mở (mục 8.6).

Đọc trước: [`08-ai-rca-design.md`](08-ai-rca-design.md) mục 2.7–2.9 (thiết kế năm thành phần điểm, bằng chứng, `RcaIncidentResult` trên giấy) và mục 6 (RQ1–RQ6); [`07-experiment-concepts.md`](07-experiment-concepts.md) mục 9 và 11.3 (chia dữ liệu, E1–E8); [`14-week-16-anomaly-detection.md`](14-week-16-anomaly-detection.md) (detector `fused`, cửa sổ 30 s, incident); [`15-week-17-graph-and-rca-baselines.md`](15-week-17-graph-and-rca-baselines.md) (graph động, owner-map, các baseline, `base-manual-auto`, cách chọn baseline bằng tập ứng viên).

---

## 0. Đọc nhanh trong một phút

Đến hết tuần 17 nhóm có detector, incident, graph phụ thuộc và 7 baseline đã chọn và niêm phong. Thứ còn thiếu là **chính RCA engine**: thiết kế "Hướng 1" đã nằm trên giấy từ blueprint 29/10/2026 nhưng chưa có dòng code. Tuần 18 làm năm việc:

1. **Cài engine** (task-01 → 03): mỗi nghi phạm được chấm năm điểm từ 0 đến 1 (A: lạ tới đâu; T: lạ sớm không; P: có giải thích được triệu chứng của service khác theo sơ đồ gọi nhau không; E: đồ đạc của nó có hỏng không; V: bao nhiêu nguồn dữ liệu xác nhận). Điểm cuối là tổng có trọng số `0,30·A + 0,20·T + 0,20·P + 0,20·E + 0,10·V`. Mỗi nghi phạm kèm tối đa 5 bằng chứng mở lại được.
2. **Chọn và niêm phong đúng quy chế** (task-04 → 05): khai báo trước 4 cấu hình được phép thử, chấm đúng một lần trên 4 run lỗi validation. Cả 4 cùng đúng 4/4 nên luật hòa chọn cấu hình mặc định, niêm phong thành `rca-engine.v1`. Nói thẳng: **không tham số nào học được từ validation**, và engine **ngang** `base-manual-auto`, không hơn.
3. **Cài sẵn "camera bị che"** cho E3 (task-06): 6 cách làm thiếu dữ liệu (giữ 50%/10% trace, log mất `trace_id`, mất hẳn metric/trace/log) trên bản sao dữ liệu, có seed để tái lập.
4. **Một lệnh từ run tới kết luận** (task-07): `aiops-training analyze` nối 15 bước, mỗi bước có mã thoát riêng, mọi file có sha256.
5. **Gate M4** (task-08): 4 run demo mới chạy từ một bản clone sạch trong 5 giờ 12 phút. Phát hiện 4/4, không báo động giả; engine đúng hạng 1 cả 4 case, `base-manual-auto` cũng vậy.

```text
pilot (dữ liệu phát triển)        validation (chấm 1 lần)           demo mới (Gate M4)
task-01 A,T,P,E ─┐                task-04 khai báo 4 tổ hợp          task-07 analyze (15 bước)
task-02 evidence,V ─► task-03 ──► task-05 chấm → hòa 4/4 → freeze ─► task-08 4 run từ clone sạch
                    ranker+CLI       rca-engine.v1                    engine 4/4 = base-manual-auto
task-06 degradation.v1 (E3) ── kiểm khả thi trên pilot C3 + 6 run validation ──► freeze tuần 19
```

Kết luận quan trọng nhất để mang đi bảo vệ: trên dữ liệu đầy đủ, engine **không** vượt được quy trình truy vết thủ công tự động hóa (`base-manual-auto`). Giá trị cần chứng minh được dời sang **E3** (khi quan sát bị thiếu) và **E4** (chi phí chẩn đoán), đo trên test ở tuần 20.

---

## 1. Engine trả lời câu hỏi gì cho người vận hành

**Ý chính:** engine không sửa lỗi và không thay người ra quyết định. Nó đưa cho người trực (SRE) một **phiếu chẩn đoán**: nghi ai trước, vì sao, bằng chứng ở đâu, và dữ liệu có đủ để tin không. Giống bác sĩ đọc phiếu xét nghiệm đã được khoanh sẵn các chỉ số bất thường, thay vì tự lật từng trang.

| Câu người trực hỏi | Engine trả lời bằng trường nào | Ví dụ thật (demo C6, `identity` bị `docker pause`) |
| --- | --- | --- |
| Có sự cố không, từ lúc nào, lộ ra ở đâu? | incident: `window`, `symptom` | Phát hiện 15:55:25Z, triệu chứng đầu ở `gateway` (`edge.duration_p95`) |
| Nghi ai trước? | `ranking[]` (đủ 10 ứng viên, đọc Top-3) | 1. `identity` 0,800; 2. `notification` 0,297; 3. `course` 0,244 |
| Vì sao nghi người đó? | `components` {A, T, P, E, V} | A 1, T 1, P 0, E 1, V 1: im lặng, im lặng sớm nhất, cạnh tới nó hỏng, ba nguồn xác nhận |
| Bằng chứng nào, mở lại ở đâu? | `evidence[]`: metric (tên + nhãn + cửa sổ), trace (`trace_id`, `span_id`), log | `identity` im lặng từ 15:54:30Z; 128 span CLIENT lỗi `gateway-identity` trong 128 trace; 128 log `dependency.failure` (timeout) |
| Hỏng kiểu gì, ở bộ phận nào? | `mechanism`, `candidate.component`, `dependency_identity` | `dependency_unavailable`, component `identity` |
| Lỗi lan thế nào? | `propagation_path` | Rỗng ở run này (P = 0, giải thích ở mục 3.3) |
| Người đứng thứ hai có thật đáng nghi không? | evidence `stance: refutes` | `notification`: "tín hiệu đều dưới ngưỡng; lớn nhất z 1,25" |
| Dữ liệu có đủ để tin không? | `telemetry_quality.status`, `diagnostics.order[].missing_modalities`, `verdict` | Quality `partial` (chính vì `telemetry_silent:identity`), `verdict` `ranked` |

Pipeline in sẵn bản tóm tắt cho người đọc (`summary.md`) dạng:

```text
1. identity (điểm 0.800, cơ chế dependency_unavailable)
   - identity im lặng (không còn telemetry) từ 2026-12-01T15:54:30Z
   - 128 span CLIENT lỗi của gateway (gateway-identity) trong 128 trace; chậm nhất 5003 ms
2. notification (điểm 0.297) - Tín hiệu ... đều dưới ngưỡng; lớn nhất ... (z 1.25)
| Phương pháp | Hạng 1 |   ← bảng hạng 1 của cả 8 phương pháp đặt cạnh nhau
```

**Khi engine không chắc**, nó trả `verdict = insufficient_evidence` với danh sách rỗng (mục 4.4), thay vì đoán bừa. Khi chấm, từ chối tính là trượt, để engine không "né" case khó.

**Ba điều engine không làm** (nên nói rõ khi trình bày): không chứng minh nhân quả (chỉ xếp hạng theo dấu hiệu); không thấy được lỗi mà telemetry không ghi (ví dụ cấu hình sai không có tín hiệu: `config_drift` chưa sinh được); không thay người kết luận cuối cùng (vai trò "hỗ trợ" theo ADR-006, xem [`08`](08-ai-rca-design.md) mục 1.2).

---

## 2. Bối cảnh: tám task, một người, hai ngày

**Ý chính:** cả 8 task làm trong 01–02/12/2026, sớm hơn lịch canonical. Quyết định nền tảng của tuần: **phát triển engine chỉ trên run pilot**, validation chỉ dùng đúng một lần qua tập ứng viên khai báo trước.

| Task | Việc | PR | Test mới |
| --- | --- | --- | --- |
| 01 | Thành phần A, T, P, E (`components.py`, `paths.py`) | #125 | 20 |
| 02 | Gom bằng chứng, thành phần V (`evidence.py`, 792 dòng) | #126 | 17 |
| 03 | Ranker, `verdict`, lệnh `rca-engine` | #127 | 16 |
| 04 | Khai báo `rca-candidates.v2` trước validation | #128 | 8 |
| 05 | Chấm 4 tổ hợp trên validation, chọn, freeze `rca-engine.v1` | #129 | — |
| 06 | Phép biến đổi E3 `degradation.v1` | #130 | 22 |
| 07 | Pipeline một lệnh `analyze`, sửa consumer khi thiếu modality | #131 | 14 + 12 |
| 08 | Checklist môi trường sạch, 4 run demo, pilot report, Gate M4 | #132 | — |

**Vì sao chỉ được nhìn pilot khi phát triển.** Kết quả của các baseline trên validation (gồm lỗi chung ở C3) đã công bố từ 30/11/2026 18:36, trước khi engine có dòng code nào (mọi commit code engine là ngày 01/12/2026). Nếu dùng validation để chỉnh công thức thì phép "chọn trên validation" sau đó mất ý nghĩa, giống học sinh đã xem đề rồi mới "thi thử". Vì vậy unit test dùng đồ thị dựng tay, chạy thử end-to-end dùng **bản sao** 5 run pilot (4 run lỗi C2, C3, C4, C6 và 1 run khỏe). Lưu ý: pilot cùng 4 case với validation, nên kể cả làm đúng quy trình thì validation **không phải ngoài mẫu** với engine (mục 5.6).

**Review.** Mỗi task được một agent riêng review. Số lỗi "phải sửa" theo card: task-01: 1; task-02: 3; task-03: 2; task-04: 1; task-05: 2 (sau khi chấm, về cách giải thích C3, C6); task-06: 1 (cộng phát hiện consumer chưa chịu được nguồn vắng mặt, giao task-07); task-07: 4; task-08: 2. Tất cả sửa trước merge. Không có GitHub `APPROVED` vì không có collaborator.

---

## 3. Năm thành phần điểm đã cài thật

**Ý chính:** mỗi ứng viên trong 10 service của `service-candidates.v1` nhận năm điểm trong [0, 1]. Luật từng thành phần viết bằng chữ trong `rca-engine-dev-v1.json`, mục `components`; code ở `rca/engine/components.py`. Ví dụ dưới lấy từ validation (VR mục 4) và từ file kết quả demo.

### 3.0. Ba khái niệm dùng chung

- **Cửa sổ phân tích** của một incident: từ `onset − 60 s` tới `detected_at`. Onset là thời điểm ước lượng sự cố bắt đầu. Giống hệt cửa sổ của mọi baseline, để so công bằng.
- **Điểm a(s)**: điểm bất thường `fused` lớn nhất của service s trong cửa sổ, đúng con số mà baseline Max anomaly dùng. `gateway` không phải ứng viên, nên cửa sổ của `gateway` mà tín hiệu mạnh nhất (`top_key`) là **cạnh gọi tới một ứng viên** được **quy cả cửa sổ** cho ứng viên đó (ví dụ cửa sổ có `top_key` `edge.duration_p95@gateway|gateway-identity` thuộc về `identity`). Luật này quyết định P ở C6 (mục 3.3).
- **`z_floor` = 3**: ngưỡng robust z thấp nhất của lưới detector; dưới mức này một cạnh chưa coi là bất thường.

### 3.1. A(s): "ai la to nhất"

- **Cách tính:** A(s) = a(s) / max a(c) trên 10 ứng viên. Ứng viên **im lặng** (mất hẳn telemetry, điểm vô cực) nhận A = 1; khi có ai im lặng, mọi điểm hữu hạn được nhân thêm 0,99 để người im lặng vẫn đứng trên (hằng `SILENT_FINITE_CAP = 0.99`). Không có cửa sổ nào có điểm thì A rỗng (null).
- **Lời thường:** chia tiếng la của mỗi người cho tiếng la to nhất để về thang 0–1. Người mất tích hẳn coi như la to nhất.
- **Ràng buộc thiết kế:** A phải là biến đổi đơn điệu (giữ nguyên thứ tự) của đúng điểm Max anomaly. Nhờ vậy khi "chỉ giữ A", ranking của engine trùng Max anomaly (có test), và phép so "chỉ dùng mức độ bất thường" của protocol mục 11 chỉ khác nhau ở phần graph và thời gian.
- **Ví dụ:** C2 `course` A = 1 (độ trễ tăng mạnh). C6 `identity` im lặng nên A = 1. C3 `ai` A = 0,001 (validation), 0,0 (demo), còn `ai-worker` A = 1, vì detector quy độ trễ cạnh `ai-worker → ai-llm-provider` về **bên gọi** `ai-worker`.
- **Điểm yếu lộ ra:** ở C6, `notification` hạng 2 có A = 0,99 dù tín hiệu của nó dưới ngưỡng (điểm fused 0,93). Lý do: khi có ứng viên im lặng, điểm hữu hạn lớn nhất, dù rất nhỏ, bị kéo lên 0,99. Không đổi thứ hạng ở validation và demo, nhưng "A gần 1" không có nghĩa là bất thường (VR mục 5).

### 3.2. T(s): "ai có dấu hiệu sớm nhất"

- **Cách tính:** onset(s) là thời điểm sớm nhất của (a) cửa sổ vượt ngưỡng đầu tiên đã quy về s (im lặng thì cửa sổ im lặng đầu tiên), và (b) cửa sổ đầu tiên mà **một cạnh thuộc s** theo owner-map có z ≥ 3. Gọi t0 là onset sớm nhất của cả hệ (kể cả `gateway`). Nếu onset(s) − t0 ≤ 15 s thì T = 1; muộn hơn thì T giảm tuyến tính về 0 khi tiến tới `detected_at`. Không có onset thì T = 0.
- **Vì sao dung sai 15 s:** bằng đúng bước trượt cửa sổ của detector. Hai onset cách nhau dưới một bước thì cửa sổ chồng lên nhau, không phân biệt được ai trước ai sau.
- **Lời thường:** trong 15 giây đầu coi như cùng về nhất; càng muộn càng mất điểm.
- **Ví dụ:** C2 `course` T = 1. C3 cả `ai` lẫn `ai-worker` đều T = 1: `ai` không tự lộ, nhưng nhánh (b) cho nó onset của cạnh `ai-llm-provider` (thuộc `ai`). C6 `notification` T = 0 (không có cửa sổ vượt ngưỡng).
- **Mới so với thiết kế:** nhánh (b) cho phép một nguyên nhân "không tự lộ" vẫn có thời điểm bắt đầu, nhờ cạnh mà nó sở hữu.

### 3.3. P(s): "nếu s là thủ phạm, nạn nhân có bị đúng kiểu không"

**Ý chính:** P là phần triệu chứng của **service khác** mà s giải thích được qua graph, theo đúng loại cạnh và đúng thứ tự thời gian. Đây là phần "graph" của engine.

1. **Dựng mũi tên giải thích X → Y** ("lỗi ở X giải thích được triệu chứng ở Y") từ graph v2 trong cửa sổ 600 s:
   - cạnh đồng bộ (sync) u gọi v cho mũi tên v → u: bên bị gọi hỏng thì bên gọi chậm theo;
   - cạnh xác thực (auth) u → `identity` cho `identity` → u, là cạnh thiết kế, có cả khi chưa quan sát;
   - cạnh bất đồng bộ (async) qua hàng đợi cho mũi tên **cả hai chiều**: producer hỏng thì consumer đói việc; consumer chậm thì bên chờ kết quả timeout. Bàn giao qua DB (scheduler → scheduler-worker) dùng cùng ngữ nghĩa;
   - tài nguyên dùng chung (shared) hai chiều nhưng chỉ dùng khi không có đường nào khác;
   - cạnh tới hạ tầng (Postgres, MinIO, nhà cung cấp LLM) **không** vào P; phần đó do E lo.
2. **Duyệt đường đơn** (không lặp node, nên chịu được vòng `course → ai → course`) dài tối đa `max_path_length` = 2. **Node trung gian phải là service có triệu chứng.** Trọng số đường là tích `edge_type_prior`: sync 1, auth 1, async 0,8, shared 0,3.
3. **Nhân với tính nhất quán thời gian:** 1 nếu s bắt đầu không muộn hơn triệu chứng quá dung sai (15 s; riêng auth 90 s vì token còn hạn 60 s mới lộ lỗi, đo được lỗi token 70–74 s sau khi dừng `identity`); 0,5 (`mismatch_factor`) nếu s muộn hơn; **0** (`no_evidence_factor`) nếu s không có onset nào.
4. **P(s)** = Σ best(s, u)·a(u) / Σ a(u), lấy trên các service **khác s** có triệu chứng. Không có triệu chứng nào khác thì P = 0.

**Lời thường:** thám tử hỏi "nếu anh ta là thủ phạm, những người bị hại có nằm đúng phía sau anh ta trên sơ đồ, và bị hại sau anh ta không?". Đường càng dài, càng qua kênh lỏng (hàng đợi, tài nguyên chung) thì càng ít tin.

**Ví dụ thật:**

| Case | P của root cause | Vì sao |
| --- | --- | --- |
| C3 | `ai` 0,8 (validation và demo) | Đúng bằng prior async của mũi tên `ai → ai-worker`; thời gian khớp "hiển nhiên" vì cùng một onset. Đường `["ai", "ai-worker"]` |
| C4 | `media` 0,8 (validation), 0,90 (demo) | Demo: đường `["media", "ai-worker"]`; `media-worker` cũng có P 0,8 |
| C2 | `course` 0 (cả hai) | Các cửa sổ `gateway` đã quy về `course`, không còn triệu chứng của service khác |
| C6 | `identity` 1 (validation), **0 (demo)** | Xem dưới |

**Vì sao P của C6 bằng 0 ở demo.** Ở demo, cả 4 cửa sổ `gateway` vượt ngưỡng đều có `top_key` là cạnh `gateway|gateway-identity`, nên cả 4 quy về `identity`; `gateway` không còn là triệu chứng, mẫu số bằng 0, mọi ứng viên P = 0. Ở validation có thêm một cửa sổ `gateway` điểm rất thấp (2,91) với `top_key` `service.log_error_rate@gateway`, không quy được cho ai, nên `gateway` là triệu chứng: P = 0,99 × 1 × 1 / 0,99 = 1, và độ lệch thời gian đúng 15 s, nằm sát biên dung sai. Tuần 18 ghi hiện tượng này ở pilot report; **kết luận "đúng thiết kế, không sửa code" là của task-02 tuần 19**, xem [`17`](17-week-19-freeze-and-preregistration.md) mục 2.

**Ba luật P đặt sau khi chạy thử hoặc review** (bảng truy nguồn, mục 3.7): node trung gian phải là triệu chứng (pilot C3: đường `ai → course → ai-worker` đi qua `course` không bất thường); `no_evidence_factor` = 0 (pilot C2: `identity` khỏe nhận P = 1 qua cạnh auth thiết kế); mẫu số chỉ gồm triệu chứng của service khác (review task-01: trước đó mẫu số bị chặn bởi service có triệu chứng lớn nhất).

**Giới hạn đã ghi:** async được cài hai chiều cùng prior, P không phân biệt producer với consumer (việc đó chuyển sang E); công thức shared-resource có code nhưng không case MVP nào để kiểm (chỉ C1, thuộc Target).

### 3.4. E(s): "đồ đạc của ai bị hỏng"

- **Cách tính:** e(s) = z lớn nhất (≥ 0) của ba tín hiệu cạnh `edge.error_ratio`, `edge.timeout_ratio`, `edge.duration_p95` (chiều tăng) trên mọi cạnh có `dependency_identity` **quy về s theo owner-map**: hạ tầng do s sở hữu (kể cả khi **worker cùng chủ** gọi), cạnh HTTP quy về bên được gọi, cạnh xác thực quy về `identity`. Bỏ cửa sổ warmup, dòng thiếu baseline, dòng `caller_silent` (bên gọi đã im). E(s) = e(s) / max(max e(c), 3). Thiếu bảng z cạnh thì E rỗng.
- **Lời thường:** ống nước nối vào nhà `course` (`course-postgres`) bị nghẽn thì lỗi tính cho chủ nhà `course`, dù người phát hiện là hàng xóm. `ai-worker` gọi nhà cung cấp LLM, nhưng `ai-llm-provider` thuộc sở hữu của `ai`, nên chậm thì tính cho `ai`.
- **Ví dụ:** C2 E(`course`) = 1 (cạnh `course-postgres`). C3 E(`ai`) = 1, E(`ai-worker`) = 0. C6 E(`identity`) = 1 qua cạnh `gateway|gateway-identity` (z 966 ở demo).
- **Điểm cần nói khi bảo vệ:** A và E đọc **cùng tín hiệu `edge.*`**, chỉ khác ai nhận điểm. Điểm fused (A) gộp z cạnh về bên gọi; E quy cùng z đó về chủ sở hữu. Ablation tuần 20 phải ghi phần chồng này (`overlap_with_anomaly` trong config dev). Luật "worker cùng chủ" **có từ blueprint 29/10/2026** (mục 11.3, 12.3), không thêm sau khi thấy C3.

### 3.5. V(s): "có bao nhiêu nhân chứng độc lập"

- **Độ mạnh từng nguồn** (modality) trong [0, 1]:
  - metric = min(1, z_max / 10) với z_max ≥ 3; im lặng = 1. Mức bão hòa 10 = gấp đôi ngưỡng z cao nhất của lưới detector (5);
  - trace = max(min(1, n / 5), độ mạnh của `service.trace_error_rate`), n là số trace **phân biệt** có span bất thường, sau khi trừ mức nền (span chậm trừ 5% tổng span, `slow_expected_fraction`; span lỗi trừ tỉ lệ lỗi median của baseline). Mức 5 = số span tối thiểu của luật trace SimpleRCA;
  - log = max(min(1, số log / 5), độ mạnh của `service.log_error_rate`).
- **Nguồn không dùng được** với ứng viên đó (artifact thiếu, bị bỏ có chủ đích `filtered_by_degradation`, lỗi, hoặc runtime không có log như các worker `not_instrumented`) thì độ mạnh là **rỗng**, ghi vào `missing_modalities`, **không phải 0**.
- **V(s) = (tổng các độ mạnh không rỗng) / 3.** Không chia lại theo số nguồn còn lại, nên thiếu một nguồn thì V tối đa 2/3: đây là "chiết khấu khi thiếu telemetry".
- **Ví dụ:** C2 `course` V = 0,667 (metric 1, trace 1, log 0). C6 `identity` V = 1 (im lặng; 128 span lỗi; 128 log `dependency.failure`). C3 `ai` V = 0,4; phép tách (1 + 0,2 + 0) / 3 với trace = 1/5 vì chỉ 1 trace là **suy ra từ luật** của người viết, khớp số trong file.
- **Khác thiết kế:** 08 đoán V(`identity`) ở C6 là "trung bình, vì bằng chứng nằm ở phía bên gọi". Thực tế V = 1, vì span và log của `gateway` có `dependency_identity` thuộc `identity` được tính cho `identity` theo cùng luật sở hữu như E.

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

Kiểm tay công thức: C2 = 0,3·1 + 0,2·1 + 0,2·0 + 0,2·1 + 0,1·0,667 = 0,767. C3 `ai` ≈ 0,2 + 0,16 + 0,2 + 0,04 = 0,6; `ai-worker` = 0,3 + 0,2 = 0,5.

### 3.7. Mười một luật thêm sau khi chạy thử pilot hoặc review

**Ý chính:** protocol mục 6.1.5 bắt buộc kê khai mọi luật được đặt **sau khi đã nhìn dữ liệu**. Tất cả đều đặt sau khi kết quả baseline trên validation đã công bố, và có luật sinh từ pilot C3, đúng case mà các baseline điểm bất thường sai. Công khai điều này là để hội đồng tự đánh giá mức "khớp dữ liệu".

| # | Luật | Đặt sau khi |
| ---: | --- | --- |
| 1 | Node trung gian của đường lan truyền phải là triệu chứng | Chạy thử pilot C3 |
| 2 | Ứng viên không có bằng chứng của chính nó không được cộng P (`no_evidence_factor` 0) | Chạy thử pilot C2 |
| 3 | Mẫu số của P chỉ gồm triệu chứng của service khác | Review task-01 |
| 4 | Độ mạnh trace trừ mức nền (`slow_expected_fraction` 0,05) | Review task-02 trên run pilot khỏe (đếm thô cho `course.traces` 0,8 khi không có lỗi) |
| 5 | Item căn cứ ưu tiên im lặng | Chạy thử pilot C6 |
| 6 | Từ chối khi không ứng viên nào có evidence ủng hộ, xét **mọi** ứng viên | Review task-03 |
| 7 | Bàn giao qua DB dùng ngữ nghĩa async | Review task-01 (nguồn blueprint mục 11.5) |
| 8 | E và evidence metric bỏ dòng `caller_silent` | Review task-01 |
| 9 | Độ mạnh trace đếm trace phân biệt, trừ tỉ lệ lỗi median | Review task-02 |
| 10 | Nguồn không dùng được có độ mạnh rỗng | Review task-02 |
| 11 | `component`, `mechanism` lấy từ item căn cứ (chỉ đổi trường trình bày, không đổi điểm) | Review task-02 trên pilot C2, C4 |

Ngoài owner-map và ngữ nghĩa loại cạnh (auth trỏ về `identity`), **không luật nào gọi tên case hay tên service**; card task-01 cấm luật riêng cho một case (ví dụ chỉ để sửa C3).

**Luật 6 có câu chuyện riêng.** Bản đầu chỉ xét evidence của ứng viên hạng 1. Review chỉ ra: ở pilot C3, khi tắt graph thì thứ hạng đổi (`ai-worker` vượt lên) rồi kết quả bị từ chối. Biến thể "tắt graph" vì thế bị tính trượt do từ chối chồng lên do xếp sai, làm phóng đại đóng góp của thành phần bị tắt khi làm ablation. Đổi sang xét mọi ứng viên để phép so sạch hơn. (Người viết hiểu lý do bị từ chối là `ai-worker` không có item ủng hộ nào, vì tín hiệu cạnh đã tính cho `ai`; khớp với ví dụ demo C3 ở mục 4.3.)

---

## 4. Gộp bằng chứng, ranker và `RcaIncidentResult` thật

### 4.1. Bằng chứng được chọn và nén thế nào (task-02)

**Ý chính:** mỗi ứng viên nhận tối đa **5 item** bằng chứng, chọn **xoay vòng theo nguồn** (metric, trace, log, rồi lặp lại), trong mỗi nguồn xếp theo độ mạnh. Không so độ lớn thô giữa các nguồn, để hàng nghìn dòng log không "đè" một metric. Con số 5 = một item mỗi nguồn cộng hai item mạnh tiếp theo.

- **Ai sở hữu tín hiệu nào:** `service.*` của chính s (trừ `downstream_latency_p95`, là phía gọi); `queue.*` của hàng đợi s tiêu thụ; `edge.*`, span CLIENT và log `dependency.failure` có `dependency_identity` thuộc s theo owner-map; span SERVER và log HTTP lỗi của chính s. `telemetry_silent` của s là bằng chứng metric mạnh nhất.
- **Item metric** ghi giá trị lúc sự cố, mức bình thường (`baseline` gồm median, scale), chênh lệch (`delta`), tỉ lệ thay đổi (`change_ratio`), z (`statistical_score`), lúc bắt đầu (`first_observed_at`), nhãn và cửa sổ.
- **Item trace** gộp span bất thường theo mẫu (service, loại span, dependency, trạng thái): số span, số trace, tối đa 3 tên operation, span chậm nhất với `trace_id`/`span_id` để mở lại trong Grafana Tempo.
- **Item log**: `dependency.failure` quy về s và log HTTP lỗi ≥ 500 của s; `summary` dựng từ trường có cấu trúc (tối đa 200 ký tự), **không chép message thô**, vì chuỗi trong log là dữ liệu không tin cậy.
- **`stance`:** item ủng hộ là `supports`. Ứng viên không có item ủng hộ thì nhận một item `refutes` trỏ đúng tín hiệu mạnh nhất (vẫn dưới ngưỡng): "đã xem, không thấy gì".
- **`mechanism`** chỉ trong ba từ: `dependency_latency`, `dependency_unavailable`, `queue_backlog`; lấy từ "item căn cứ" theo thứ tự ưu tiên im lặng → cạnh thuộc ứng viên → hàng đợi → tín hiệu service. `config_drift` chưa có tín hiệu nhận ra nên không sinh.
- **`propagation_path`:** đường đóng góp nhiều nhất vào P, theo chiều lan lỗi; rỗng khi P = 0.
- **Nguyên tắc:** engine chỉ đọc artifact đã export, không truy vấn Prometheus/Tempo/Loki trực tiếp.
- **Giới hạn:** span PRODUCER/CONSUMER chưa dùng làm bằng chứng trace; bằng chứng async lấy từ bảng z hàng đợi.

### 4.2. Ranker tuyến tính (task-03)

```text
R(s) = 0,30·A(s) + 0,20·T(s) + 0,20·P(s) + 0,20·E(s) + 0,10·V(s)
```

- Thành phần rỗng góp 0; R rỗng khi mọi thành phần có trọng số dương đều rỗng (xếp cuối).
- Làm tròn 9 chữ số, sắp giảm dần; bằng điểm thì phá hòa theo thứ tự cố định của `service-candidates.v1` (`identity, course, media, media-worker, notification, notification-worker, scheduler, scheduler-worker, ai, ai-worker`). Thứ tự này chỉ để kết quả lặp lại được.
- Lệnh `rca-engine` có cờ ghi đè `--weights`, `--max-path-length`, `--edge-type-prior`, `--min-score`, `--min-gap`, `--require-supporting-evidence`, để task-05 chạy các tổ hợp giống cách chạy baseline.
- **Công tắc ablation qua config**, không sửa code (chuẩn bị cho E5 tuần 20): "không graph" (P = 0); "không thời gian" (T = 0 và phần so thời gian trong P = 1, nhưng luật `no_evidence_factor` vẫn áp); chọn nguồn M, M+T, M+T+L (không có trace thì không dựng graph nên P = 0).
- Chạy thử trên 4 run pilot: hạng 1 là `course`, `ai`, `media`, `identity`, khoảng 2 s mỗi incident gồm dựng graph. Đây chỉ là kiểm code: pilot là dữ liệu phát triển.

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

- `value` 10,0 là **trần histogram** của metric độ trễ; lời gọi thật kéo dài 34,8 s (thấy ở span chậm nhất 34.845 ms). Mức bình thường là 0,00475 s, nên tăng khoảng 2.105 lần, z ≈ 1.000.
- Mọi bằng chứng của `ai` nằm ở **phía `ai-worker`**: `ai` không tự lộ (A = 0). Nó đứng đầu vì E, T, P (đều đến từ cạnh `ai-llm-provider` thuộc `ai` theo owner-map). Đây chính là điểm mong manh của C3 (mục 5.5).
- `ai-worker` có V = 0 và `missing_modalities: ["logs"]`: worker không có log (không gắn instrumentation log), và tín hiệu cạnh đã được tính cho `ai`, nên nó chỉ còn một item `refutes`.

**Mới so với thiết kế 08 mục 2.9:** `components` trong mỗi phần tử ranking; khối `diagnostics` (giữ điểm và thành phần của **mọi** ứng viên, kể cả khi từ chối, để báo được tỷ lệ từ chối và độ đúng khi `ranked`); `model.parameters`, `model.lineage`, `model.inputs` (sha256 mọi đầu vào), `model.detector`; evidence có `stance`, `baseline`, `delta`, `change_ratio`, `statistical_score`, `first_observed_at`. Kết quả ghi bất biến ở `results/<variant>/<run_id>/<incident_id>.json` qua `write_result`, kèm `manifest.json` và `timings.jsonl`.

### 4.4. `insufficient_evidence` thật

Engine kiểm theo thứ tự, gặp điều kiện đầu tiên thì từ chối (ranking rỗng, lý do ghi ở `diagnostics.verdict_reason`):

1. phiếu chất lượng `overall_status` = `fail`;
2. không ứng viên nào có điểm;
3. `require_supporting_evidence` bật và **không ứng viên nào** có item `supports` (ví dụ chỉ thấy triệu chứng ở `gateway`);
4. điểm hạng 1 < `min_score` (= 0, tức tắt);
5. hạng 1 − hạng 2 < `min_gap_top1_top2` (= 0, tắt).

Trên validation và 4 run demo: **0 lần** từ chối. Vì sao điều kiện 4 và 5 bị tắt: xem sai lệch thứ nhất ở mục 5.3.

---

## 5. Chọn engine đúng quy chế: `rca-candidates.v2` và `rca-engine.v1`

### 5.1. Vì sao phải khai báo trước (task-04)

**Ý chính:** làm cho engine đúng điều tuần 17 đã làm cho baseline: liệt kê trước **mọi** cấu hình được phép thử, luật chọn, luật hòa, ghim sha256 các file, rồi mới chấm. Giống nộp đề cương trước khi xem kết quả, chống "thử đến khi đẹp". File `rca-candidates-v2.json` vào `main` lúc 04:45:29 UTC 01/12/2026 (merge `000a67d`); lần chấm đầu (`setup` trong ledger) lúc 04:55:31 UTC.

- **Chép nguyên** 27 tổ hợp baseline của v1, không chọn lại baseline (`rca-e2.v1` vẫn là bản niêm phong của baseline).
- **Không gian của engine: 4 tổ hợp.** Trọng số {tham chiếu 0,30/0,20/0,20/0,20/0,10; bằng nhau 0,20 × 5} × `max_path_length` {2, 3}. Tổng file khai báo 31 tổ hợp.
  - Chỉ 2 bộ trọng số: bộ tham chiếu của blueprint và bộ "không thông tin". Thêm bộ khác thì 4 run lỗi không đủ để chọn 5 trọng số, và bộ đặt tay theo pilot sẽ khớp dữ liệu phát triển.
  - `max_path_length` 2 như Graph-aware simple, 3 thêm một bước trung gian. Không dài hơn vì đường dài yếu dần theo tích prior, đòi mọi node trung gian là triệu chứng, và 4 run không phân biệt được. Không có 1 vì sẽ cắt chuỗi hai cạnh qua một triệu chứng trung gian. (Review bắt lỗi bản nháp chép lý do của Graph-aware simple sang cho 3.)
- **Luật cố định** (không chọn, kèm lý do): lookback 60 s, cửa sổ graph 600 s, `edge_type_prior` (sync 1, auth 1, async 0,8, shared 0,3), dung sai 15 s (auth 90 s), `mismatch_factor` 0,5, `no_evidence_factor` 0, `z_floor` 3, tham số evidence, mọi công tắc ablation tắt.
- **Luật chọn:** nhiều run đúng Top-1 nhất → tổng reciprocal rank lớn nhất (làm tròn 9 chữ số) → `tie_rank` nhỏ nhất. `insufficient_evidence` tính là trượt.
- **Đóng băng code:** code chấm điểm (`rca/engine/`, hàm baseline engine gọi, pipeline feature và graph) khóa ở merge commit; đổi giá trị hay file đã ghim phải ra `rca-candidates.v3`.

### 5.2. Công bố trước

File và protocol mục 6.1.5 ghi rõ ba điều nhóm **đã biết** trước khi chấm: kết quả baseline trên validation đã công bố từ 30/11/2026 18:36; engine chỉ phát triển trên 5 run pilot cùng 4 case nên **không ngoài mẫu**; trên pilot engine đúng 4/4 nhưng đó không phải số đánh giá. Cộng bảng 11 luật ở mục 3.7.

### 5.3. Hai sai lệch có lý do

Protocol mục 9.2 cho phép thay việc chọn trên validation bằng một **luật cố định khai báo trước** (deterministic baseline). Hai chỗ dùng quyền này, cả hai đều lệch so với blueprint (mục 12.8, 17.5, 17.6) và protocol 6.1.2, và đã ghi là sai lệch:

| Sai lệch | Thiết kế cũ | Thực tế | Lý do |
| --- | --- | --- | --- |
| Ngưỡng `insufficient_evidence` | Chọn trên validation | Luật cố định: từ chối khi quality `fail` hoặc không ứng viên nào có evidence ủng hộ; `min_score`, `min_gap` tắt | Mọi run validation có incident đều là run lỗi (run khỏe không có incident fused), nên ngưỡng nào làm engine từ chối **chỉ có thể làm giảm** Top-1: "chọn" trên validation luôn ra "tắt". Train gần như không có incident fused (phân vị 99,9% cho 0 incident/giờ), nên căn cứ duy nhất là pilot |
| `edge_type_prior` | Chọn trên validation | Cố định sync 1, auth 1, async 0,8, shared 0,3 theo thứ tự của blueprint mục 12.5 | 4 case MVP không có shared-resource, chỉ C3, C4 có async: validation không phân biệt được prior |

Lời thường cho sai lệch thứ nhất: hỏi "có nên cho thí sinh quyền bỏ câu không" bằng một đề mà câu nào cũng có đáp án thì câu trả lời luôn là "không", nên phép chọn đó vô nghĩa.

### 5.4. Kết quả chấm (task-05)

**Chống rò rỉ, kiểm được từ ledger** (`evaluations/rca-engine-validation-v1/ledger.jsonl`, 12 dòng): `setup` trên commit `2459c5c` (chứa merge `000a67d`); `prepare` sinh lại anomalies có sha256 trùng với incident đã commit; 4 cặp `score_started`/`score`, không `score_failed`; rồi `select`, `freeze`. Mỗi bước kiểm code sạch và code chấm điểm giống hệt merge commit của v2. Review trước khi chấm bắt hai lỗi của runner chọn; sửa trước `setup` nên không phải bỏ lần chấm nào.

| Variant | Trọng số A/T/P/E/V | `max_path_length` | Top-1 | MRR | Từ chối | `tie_rank` |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| `rca-engine-r1` | 0,3/0,2/0,2/0,2/0,1 | 2 | 4/4 | 1 | 0 | 1 |
| `rca-engine-r2` | 0,3/0,2/0,2/0,2/0,1 | 3 | 4/4 | 1 | 0 | 2 |
| `rca-engine-r3` | 0,2 × 5 | 2 | 4/4 | 1 | 0 | 3 |
| `rca-engine-r4` | 0,2 × 5 | 3 | 4/4 | 1 | 0 | 4 |

Cả 4 hòa hoàn toàn, luật hòa chọn r1, tức đúng config dev. Báo cáo viết thẳng: **"Validation không cho thông tin để chọn trọng số hay độ dài đường. Không tham số nào được học từ validation."** Chi phí khoảng 1,7–1,9 s mỗi incident gồm dựng graph.

**Niêm phong:** `configs/rca-engine-v1.json` (`rca-engine.v1`) ghi config dev kèm sha256 (`8d10f85e…`), `combination_id` `rca-engine-weightsreference-max_path_length2`, cờ `--weights=A=0.3,T=0.2,P=0.2,E=0.2,V=0.1 --max-path-length=2`, `config_ref` `rca-engine-dev.v1#rca-engine:511102e3c526`, và lineage (tập ứng viên, 13 config ghim, detection artifact, ledger, commit). Ở test, kết quả phải mang đúng `config_ref` này. Không sửa `rca-e2-v1.json`; tuần 19 đăng ký trước cả hai.

**Tái lập:** một lượt chạy lại vào thư mục riêng cho prediction **giống hệt từng file** (sha256) ở cả 4 tổ hợp, lựa chọn trùng; khoảng 1 phút một lượt.

### 5.5. Engine cạnh baseline trên validation: ngang, không hơn

Cùng 4 run lỗi, cùng incident fused, cùng sha256 detection artifact:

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

**Đọc đúng chỗ khác biệt ở C3 (điểm yếu cần nói thẳng):**

- Khác biệt **duy nhất** giữa engine và 4 baseline dựa trên điểm bất thường là C3. Nhưng đó **không phải năng lực riêng của engine**: `ai` không có bằng chứng độc lập nào (A 0,001). Mọi bằng chứng của `ai` là **một tín hiệu** do `ai-worker` quan sát (độ trễ cạnh tới `ai-llm-provider`), được quy về `ai` nhờ owner-map. Chính tín hiệu đó cũng tạo ra A và T của `ai-worker`.
- `base-manual-auto` cũng đúng C3 nhờ **cùng luật quy về chủ sở hữu**. Nên điều C3 chứng minh là "luật owner-map có ích", không phải "engine thông minh hơn".
- **Biên chỉ 0,10** (0,60 so với 0,50). Tính lại: bỏ P thì `ai` còn 0,44, bỏ E còn 0,40, đều dưới 0,50 của `ai-worker`. Tức kết quả C3 dựa vào **cả** E lẫn P. Với trọng số bằng nhau thì biên rộng hơn (0,64 so với 0,40). Trên pilot, tắt graph thì `ai-worker` vượt lên.
- Với 4 run, chênh lệch một run không có ý nghĩa thống kê. Coverage = 1 ở mọi phương pháp, nên ảnh hưởng của lỗi phát hiện lên RCA chưa thấy được.

### 5.6. Giới hạn đã ghi (VR mục 5, `known_risks`)

- **Không ngoài mẫu:** baseline validation đã biết trước; engine phát triển trên pilot cùng 4 case; có luật sinh từ pilot C3. Chỉ test là ngoài mẫu.
- **Validation quá nhỏ:** 4 run lỗi, Top-1 chỉ có 5 mức; lựa chọn hoàn toàn do luật hòa.
- **Ngân sách chọn không đều** giữa các phương pháp: engine 4 tổ hợp, Max anomaly 1, `base-manual-auto` và SimpleRCA 8, Graph-aware simple 6, BARO 2.
- **Chưa kiểm chứng:** công thức cạnh async, auth, shared; điểm yếu của A khi root cause im lặng; P của C6 mong manh.
- **Tồn đọng:** file `scores/*.json` còn đường dẫn tuyệt đối của máy chạy (đã sửa ở task-01 tuần 19). Không đổi config sau khi chấm.

---

## 6. Phép biến đổi E3 `degradation.v1` (task-06)

### 6.1. Vì sao làm ở tuần 18

**Ý chính:** E3 hỏi "khi camera bị che bớt, phương pháp nào còn chỉ đúng thủ phạm?". Plan v0.4 đặt phép **chạy** E3 ở tuần 20, nhưng protocol yêu cầu cấu hình E3 phải nằm trong bản niêm phong tuần 19 (mục 6.3) và phải được kiểm đúng, kiểm khả thi **trước** khi niêm phong (mục 6.2, 13.1). Tuần 19 đã kín campaign 22 run. Nên kéo phần **cài đặt** lên tuần 18; không đổi phạm vi.

### 6.2. Sáu biến thể

Mọi biến thể đều **offline trên cùng run**: biến đổi bản sao dữ liệu đầy đủ, không chạy lại workload hay lỗi. Nhờ vậy so được theo cặp: cùng run, cùng đáp án, chỉ khác lượng dữ liệu nhìn thấy.

| `analysis_variant_id` | Loại | Làm gì |
| --- | --- | --- |
| `rq4-full` | mốc | Dữ liệu đầy đủ |
| `rq4-trace-keep50` | `trace_keep` | Giữ khoảng 50% trace, giữ hoặc bỏ **nguyên cả trace** (không cắt lẻ span, để trace còn lại vẫn đọc được). Metric chép nguyên byte; log giữ nguyên, log trỏ tới trace đã bỏ được gắn cờ `trace_dropped_by_degradation` |
| `rq4-trace-keep10` | `trace_keep` | Như trên, giữ khoảng 10%, gần mức lấy mẫu thường gặp ở production |
| `rq4-log-no-trace-id` | `log_trace_context_drop` | Xóa `trace_id`, `span_id` khỏi mọi log; nội dung, thời điểm, tên service giữ nguyên |
| `rq4-drop-m` / `-t` / `-l` | `modality_drop` | Không ghi file của nguồn bị bỏ; manifest ghi `filtered_by_degradation`; **không điền 0** |

Tỉ lệ 0,50 và 0,10 chốt theo thiết kế, không chỉnh theo kết quả. Lời thường cho "không điền 0": camera tắt khác với camera quay một căn phòng trống. Điền 0 là nói dối rằng "không có gì xảy ra".

### 6.3. Seed và vì sao tập 10% nằm trong tập 50%

- Một seed cố định **20261201** (ngày khai báo) cho mọi run và biến thể; đổi seed là config mới.
- Với mỗi trace tính u = (8 byte đầu của sha256(`"20261201:<trace_id>"`), đọc thành số) / 2⁶⁴, một số "ngẫu nhiên giả" trong [0, 1) nhưng **luôn ra cùng giá trị** cho cùng `trace_id`. Giữ trace khi u < tỉ lệ giữ.
- Vì cùng một u được so với 0,1 và 0,5, trace nào có u < 0,1 thì chắc chắn u < 0,5: **mọi trace giữ ở 10% cũng được giữ ở 50%**. Hai mức suy giảm lồng nhau, so sánh giữa chúng không bị nhiễu bởi "lần này rút trúng trace khác".
- Mỗi bản biến đổi là **artifact dẫn xuất** `telemetry-<biến thể>/` cạnh bản gốc, ghi `source_artifact_id`, loại biến đổi, version và sha256 của config, seed, số bản ghi trước/sau; file không đổi chép nguyên byte; có phiếu chất lượng mới; không ghi đè thư mục đã có. Test: cùng seed thì cùng sha256.
- Phiếu chất lượng của bản dẫn xuất **tách** lý do do suy giảm (tiền tố `filtered_by_degradation:`) khỏi lý do khác có sẵn ở nguồn. Phiếu của artifact đầy đủ giữ nguyên từng byte (trừ `generated_at`), nên mọi config đã chọn trên validation không bị ảnh hưởng.

### 6.4. Kiểm khả thi hai bước, không chấm

Lệnh `degradation-feasibility` sinh biến thể, chạy quality gate, feature 30 s, z, detector `fused`; **không dựng incident, không đọc đáp án, không chấm**, để kết quả trên validation bị che không ảnh hưởng thiết kế engine.

1. **Pilot C3** trước: đủ 6 biến thể chạy được (giữ 7.116/14.142 trace ở keep50, 1.431/14.142 ở keep10). Bước này cùng review task-06 bắt được một lỗi: phiếu chất lượng gắn lý do `duplicates` giả cho `rq4-log-no-trace-id`; sửa ở `655aaa5`, trước bước 2 (file `pilot-feasibility.md` giữ nguyên bản sinh trước khi sửa).
2. **6 run validation** sau merge `000a67d` (bắt đầu 07:14:50 UTC): **36/36 biến thể** (6 run × 6 biến thể) chạy được feature, z, detector. Gate đều `partial`, nhưng lý do ngoài suy giảm chỉ là lý do đã có ở bản đầy đủ. Tỉ lệ giữ thật 0,496–0,508 (keep50) và 0,099–0,104 (keep10); không span nào mất cha. Run `healthy-spike` vốn chỉ có trace mẫu theo ngân sách export 20.000 trace, nên keep10 ở run này còn khoảng 5% trace gốc. Không phải đổi tỉ lệ hay nâng version config.

### 6.5. Hai phát hiện bất ngờ

- **Không nối async được bằng `message_id`.** Protocol 13.4 dự tính: khi trace bị bỏ, nối producer với consumer qua mã tin nhắn RabbitMQ. Kiểm thật: span PRODUCER **không có** `messaging.message.id` ở cả 7 run (0/302 ở pilot C3; 0/179–0/302 ở validation), span CONSUMER có 100%, log không có. Fallback này **không khả thi**; khi trace bị bỏ, cạnh async chỉ còn theo graph thiết kế và metric hàng đợi. Sửa instrumentation trước campaign sẽ làm dữ liệu không đồng nhất, nên ghi là giới hạn của E3.
- **Bỏ metric làm mất dấu hiệu chính của C6.** `rq4-drop-m` làm mất cờ `telemetry_silent:identity`: không có metric thì không suy ra được một runtime "im lặng". Đây là hệ quả đúng của điều kiện, phải ghi khi diễn giải E3 ở C6.

Review task-06 còn phát hiện **các phương pháp chưa chịu được nguồn vắng mặt**: engine và Graph-aware simple dừng vì graph cần cả `metrics.parquet` lẫn `spans.parquet`; `base-manual-auto` và BARO dừng khi thiếu file; SimpleRCA dừng khi thiếu trace và có thể gắn `trace_id` của trace đã bỏ. Việc sửa giao cho task-07.

---

## 7. Pipeline một lệnh `aiops-training analyze` (task-07)

### 7.1. Làm gì

**Ý chính:** đáp ứng định nghĩa M4 của plan v0.4: "một lệnh từ `run_id` ra incident + Top-3 ứng viên + evidence, kèm các baseline (gồm SimpleRCA, BARO) và `base-manual-auto`". Không viết chuỗi xử lý thứ hai; mỗi bước gọi đúng lệnh đã có, trong cùng tiến trình.

```bash
uv run aiops-training analyze --telemetry ../experiments/runs/<run_id>/telemetry --with-baselines  # đọc bản đã export
uv run aiops-training analyze --k6-summary ../experiments/runs/<run_id>/k6-summary.json --with-baselines  # tự export từ stack
scripts/demo_analyze.sh ../experiments/runs/<run_id> [--export]                                   # bản demo, in thời gian
```

**15 bước** (đếm từ `pipeline-manifest.json` của demo C2):

```text
export → quality → features (30 s) → apply_baseline → detect fused → detect static → incidents
→ engine (rca-engine.v1, graph dựng trong engine)
→ 7 baseline theo rca-e2.v1: Max anomaly, Earliest, ngưỡng tĩnh, Graph-aware simple, base-manual-auto, SimpleRCA, BARO
```

### 7.2. Các lưới an toàn

- **Mã thoát theo bước:** 10 đầu vào, 11 export, 12 quality, 13 quality gate `fail`, 14 feature, 15 robust z, 16 detector, 17 incident, 18 engine, 19 baseline, 20 tổng hợp. Nhìn mã thoát là biết hỏng ở đâu; thông báo giữ lỗi gốc (review bắt một chỗ nuốt exception, đã sửa).
- **Manifest** (`pipeline-run.v1`): từng bước có lệnh, mã thoát, thời gian; **sha256 mọi file và config**; commit và cờ `dirty`; modality không dùng được; trạng thái chất lượng. Ghi cả khi dừng giữa chừng.
- **Kiểm config ghim:** trước khi chạy, sha256 mọi config ghim trong hai bản niêm phong (`rca-engine-v1.json`, `rca-e2-v1.json`) phải khớp; lệch thì dừng mã 10.
- **Không đọc đáp án:** chỉ gọi lệnh trong `ALLOWED_COMMANDS` (không có lệnh chấm hay ground truth); test quét import. Đối chiếu với `RunGroundTruth` là bước riêng sau đó (`evaluate-detection`, `evaluate-rca`).
- **Thiếu telemetry:** gate `fail` thì dừng mã 13 (hoặc `--continue-on-quality-fail` để engine trả `insufficient_evidence`). Nguồn được manifest khai là không dùng được thì chạy với phần còn lại: engine và Graph-aware simple không dựng graph khi thiếu trace; `base-manual-auto` bỏ panel/trace/log thiếu và từ chối khi hết căn cứ; SimpleRCA bỏ luật trace; BARO từ chối khi thiếu metric.

### 7.3. Bằng chứng không đổi hành vi

- Pilot C3: một lệnh kèm 7 baseline trong khoảng 70 s, thoát 0. So với chạy từng lệnh riêng: feature, bảng z, anomalies, incident và ranking/evidence/verdict của 8 phương pháp **giống hệt** (chỉ khác sha256 của file có ghi thời điểm sinh). 6 biến thể suy giảm của pilot C3 chạy hết kèm baseline.
- Sửa consumer khi thiếu nguồn được kiểm bằng cách chạy lại 8 tổ hợp đã niêm phong (`rca-e2.v1` + `rca-engine.v1`) trên 6 run validation: **64/64 prediction trùng từng byte** với bản đã commit. Tức là sửa đường "thiếu file" không làm đổi kết quả trên dữ liệu đầy đủ.

---

## 8. Gate M4: demo 4 case từ môi trường sạch (task-08)

### 8.1. Gate M4 đòi gì, và ngoại lệ

Gate M4 gốc (plan v0.4): "A chạy case do B chọn và B chạy case do A chọn; so với ground truth, ghi rõ case thành công và thất bại". Giai đoạn tự bắt kịp không có người thứ hai, nên thay bằng **chạy lại từ môi trường sạch theo checklist** commit trước run đầu tiên, ghi là ngoại lệ.

**Vì sao chạy 4 run demo mới** thay vì dùng run cũ: telemetry của run cũ đã hết thời gian lưu 24 giờ của stack, nên chỉ run mới mới kiểm được bước thật "`run_id` → tự export telemetry" và đối chiếu với bản export của runner. Run demo nằm ngoài pilot và ngoài validation (split `pilot`, seed 41 chưa dùng, `run_id` tiền tố `demo-`, `fault-manifest-v2`). Không thuộc dataset.

### 8.2. Checklist môi trường sạch

Checklist commit `46b4ff2` lúc 11:24:32 UTC 01/12/2026, trước run đầu 11:40:09 UTC.

| Bước | Làm gì | Ghi nhận |
| --- | --- | --- |
| 1. Chuẩn bị máy | Dừng mọi thứ không thuộc đồ án; ghi phiên bản công cụ | Cổng 3000 bị dev server Next.js của dự án khác chiếm (k6 luôn gọi gateway ở 3000); dừng nó, một service Node ở 3092, hai container Postgres/Redis khác. RAM khả dụng 7,1 → 8,6 GB, swap 3,2 → 1,5 GB. Docker 29.10.1, Compose v5.3.0, Node v22.22.0, pnpm 11.19.0, uv 0.12.5 |
| 2. Clone sạch | Clone mới ở commit cố định | `~/DATN/m4-clean-20261201`, `git status` rỗng, `.env` chép từ `.env.example` |
| 3. Dữ liệu không commit | Chép kế hoạch phiên Moodle | sha256 `471ef74a…` khớp |
| 4. Dependency | `pnpm install --frozen-lockfile`, `uv sync --frozen --group baro` | Đạt |
| 5. Image | Build `--no-cache` | 7 image service (60–77 s mỗi image), rồi thêm 4 worker và 5 image observability mà README bỏ sót: 16 image tự build mang ngày 01/12/2026 |
| 6. Config niêm phong | Chạy test pipeline và tập ứng viên | Đạt; `analyze` tự kiểm sha256 ở mỗi run |
| 7. Chạy | 4 run tuần tự | 11:40:09–16:52:17, mọi run `completed`, `analyze` thoát 0 |
| 8. Sau khi chạy | Chép ledger và kết quả | Vào `aiops-platform/training/evaluations/m4-demo-v1/` |

**Lỗi gặp và cách xử lý:** cổng 3000 bị chiếm; README bỏ sót 9 image (đã sửa README); ledger cả 4 run ghi `code_dirty = true` vì file log được ghi ở gốc clone (code vẫn đúng `46b4ff2`, `pipeline-manifest.json` ghi `dirty = false`); script đối chiếu lần đầu xóa `manifest.json` của kết quả nên harness báo `prediction_not_in_manifest`, sửa script và chạy lại. Thêm một chi tiết: export của `analyze` mặc định timeout 15 s, quá ngắn so với runner (60 s), nên thêm cờ `--export-timeout-seconds` ngay trong commit checklist.

### 8.3. Run và thời gian

4 run `demo-c{2,3,4,6}-normal-mixed-s41-20261201`, workload `normal-mixed` 48 phút. Fault bắt đầu C2 11:58:50, C3 13:14:15, C4 14:36:46, C6 15:54:17 UTC. Mọi run `completed`, gate thực thi `pass`, ground truth `valid`; không run nào phải chạy lại. k6 của C6 thoát mã 99 vì threshold không đạt khi `identity` bị pause, bình thường với run lỗi C6.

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

**Phát hiện:** 4/4, **0 báo động giả**, mỗi run đúng 1 incident. Độ trễ C2 79 s, C3 595 s, C4 84 s, C6 68 s. C3 chậm vì triệu chứng chỉ có khi job AI đầu tiên gọi LLM sau khi bật lỗi (lời gọi đầu 13:22:17, 482 s sau `fault_start`), giới hạn đã biết của C3.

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

Không phương pháp nào từ chối. Khác validation: SimpleRCA hỏng thêm C6, BARO hỏng thêm C4; Max anomaly xếp `ai` hạng 10 (validation 3); **P của engine ở C6 = 0** (validation 1).

**Bằng chứng chính của engine** (hạng 1, điểm, biên với hạng 2):

| Case | Hạng 1 | Bằng chứng đầu | Biên |
| --- | --- | --- | --- |
| C2 | `course` 0,767, `dependency_latency` | `service.latency_p95` 2,30 s (z 228) từ 11:58:45; 800 span CLIENT chậm tới `course-postgres` trong 345 trace, chậm nhất 2.451 ms | 0,767 / 0,003 |
| C3 | `ai` 0,600, `dependency_latency` | `edge.duration_p95` `ai-worker → ai-llm-provider` 10 s (trần histogram; lời gọi thật 34,8 s), z ≈ 1.000; 2 span trong 1 trace | 0,600 / 0,500 |
| C4 | `media` 0,947, `dependency_latency` | `service.latency_p95` 2,23 s (z 220); 7 span CLIENT chậm `gateway-media` | 0,947 / 0,489 |
| C6 | `identity` 0,800, `dependency_unavailable` | Im lặng từ 15:54:30; 128 span CLIENT lỗi `gateway-identity`; `edge.duration_p95` z 966 | 0,800 / 0,297 |

**Vì sao các phương pháp khác hỏng** (phân loại nguyên nhân theo pilot report mục 4.2):

| Phương pháp, case | Nguyên nhân | Loại |
| --- | --- | --- |
| 4 baseline điểm bất thường, C3 | Tín hiệu duy nhất (cạnh tới `ai-llm-provider`) tính cho bên gọi `ai-worker` (điểm 499,8); `ai` không có cửa sổ vượt ngưỡng | Thành phần điểm |
| SimpleRCA, C3 và C6 | Xếp theo **số cảnh báo**; `media` có 10 cảnh báo do biến động tải, đứng trên | Luật của baseline |
| BARO, C4 | Cột CPU dao động theo tải át metric độ trễ của `media` sau chuẩn hóa median/IQR | Thành phần điểm |
| BARO, C3 | Tín hiệu độ trễ là metric phía gọi `ai-worker`, không quy về `ai` | Thành phần điểm |
| BARO, C6 | Metric của `identity` "sống" thêm khoảng 5 phút sau pause vì Collector giữ giá trị cuối; BARO không đọc cờ `telemetry_silent` | Telemetry dùng được |

**Engine không hỏng case nào, nhưng:** C3 mong manh (một tín hiệu, 2 span trong 1 trace, biên 0,10); ở C6 graph không đóng góp (P = 0, đường rỗng; điểm 0,800 đến từ A, T, E, V đều bằng 1). Giải thích cơ chế ở mục 3.3; kết luận "đúng thiết kế" là của tuần 19 ([`17`](17-week-19-freeze-and-preregistration.md) mục 2).

### 8.5. Export của pipeline so với của runner, và kết luận Gate M4

Cùng khung thời gian, metric và log **trùng số bản ghi** (ví dụ C2 1.890.662 metric, 28.522 log). Trace của pipeline nhiều hơn 6–9 trace (≤ 0,08%): export của runner chạy ngay sau workload và chạm giới hạn tìm kiếm của Tempo 16 lần (trace bị cắt, quality `partial`); export của pipeline chạy muộn hơn, không chạm. Tuần 19 (task-03) sau đó viết lại export trace (v2) vì ở cao điểm độ phủ còn 0,70; xem [`17`](17-week-19-freeze-and-preregistration.md) mục 3.2.

**Kết luận Gate M4:** một lệnh từ `run_id` (qua `k6-summary.json`) ra incident, Top-3 và evidence, kèm 7 baseline đã niêm phong, chạy được trên 4 run mới từ môi trường sạch; mọi bước thoát 0; manifest có sha256 mọi file, `code.dirty = false`. Engine 4/4 **ngang** `base-manual-auto`, **không đủ để nói tốt hơn**. Giới hạn: 4 run (không phải số đánh giá); case do chính người làm chọn; cùng kịch bản với dữ liệu phát triển engine; không sửa engine theo kết quả demo.

### 8.6. Vì sao lần chạy checklist không tính cho Gate R điều kiện 5

Gate R điều kiện 5 (plan v0.4): **Bách tự dựng stack từ máy sạch theo README và giải thích được W1–W7**. Điều kiện này kiểm **hiểu biết của người làm đồ án**, không kiểm testbed. Lần chạy checklist tuần 18 do **agent** thực hiện theo ủy quyền của Bách (Bách chỉ cho phép dừng service không thuộc đồ án). Nó chứng minh "stack dựng được từ máy sạch theo hướng dẫn", nhưng không chứng minh "Bách tự dựng được và giải thích được". Overview tuần 18 đã nói trước: nếu Bách **tự** chạy checklist thì lần đó có thể dùng làm một phần bằng chứng; vì không phải vậy nên **không tính**. Điều kiện vẫn mở, chuyển sang tuần 19. Nó không chặn tuần 18 vì không thay đổi testbed hay pipeline.

Nhận xét của người viết: trước buổi bảo vệ, việc tự chạy lại checklist này (chỉ cần một case) vừa đóng được điều kiện 5, vừa là cách luyện trả lời câu hỏi "em tự dựng lại được không".

---

## 9. Những gì đã thay đổi so với thiết kế ban đầu

| Thiết kế cũ ([`08`](08-ai-rca-design.md)) | Thực tế tuần 18 | Lý do |
| --- | --- | --- |
| Bảng ví dụ C6/C2 là suy luận: A(`identity`) "khó đo", V "trung bình", P(`course`) "cao" | Số thật: C6 A 1, T 1, P 1 (validation) / 0 (demo), E 1, V 1; C2 A 1, T 1, **P 0**, E 1, V 0,667 | Im lặng được cho A = 1; evidence phía bên gọi được tính cho chủ sở hữu; cửa sổ `gateway` quy về ứng viên nên không thành triệu chứng |
| Trọng số "chỉ hiệu chỉnh trên validation" | Có "chọn" trên validation (2 bộ × 2 độ dài đường) nhưng hòa hoàn toàn; giữ bộ tham chiếu | 4 run không phân biệt được; trọng số vẫn **chưa được kiểm chứng** theo nghĩa thực nghiệm |
| Async: "triệu chứng ở queue của worker tiêu thụ" | Mũi tên async **hai chiều**, cùng prior 0,8; phân biệt producer/consumer chuyển cho E | Producer hỏng làm consumer đói việc, consumer chậm làm bên chờ timeout; cả hai đều xảy ra |
| Auth: cộng điểm `identity` khi `*-identity-jwks` tải lại khóa | Mũi tên auth với dung sai 90 s; ứng viên không có bằng chứng riêng bị `no_evidence_factor` 0. Cửa sổ `gateway-identity-jwks` chỉ xuất hiện sau `detected_at` ở cả hai run C6 | Luật thêm sau pilot C2 (`identity` khỏe nhận P = 1) |
| Không có các luật: node trung gian là triệu chứng; mẫu số P chỉ gồm service khác; `max_path_length`; prior cố định | Có, kèm bảng truy nguồn 11 luật | Pilot và review |
| Ngưỡng `insufficient_evidence` "chọn trên validation" | Luật cố định khai báo trước; `min_score`, `min_gap` tắt | Validation chỉ có run lỗi có incident, chọn ngưỡng chỉ làm giảm Top-1 |
| `edge_type_prior` chọn trên validation (blueprint 17.5) | Cố định sync 1, auth 1, async 0,8, shared 0,3 | 4 case không có shared, chỉ 2 case có async |
| Ví dụ JSON C6: `dependency_identity` `gateway-identity-token`, đường `["identity","gateway"]`, metric `lms_dependency_error_count_total` | Demo C6: `dependency_identity` **null** (item căn cứ là im lặng), đường **rỗng**, metric là tín hiệu feature (`telemetry_silent`, `edge.duration_p95`) chứ không phải tên metric Prometheus thô | Bằng chứng lấy từ bảng feature và z, không từ metric thô |
| Schema `RcaIncidentResult` gọn | Thêm `components`, `diagnostics`, `model.parameters/lineage/inputs/detector`, evidence có `stance`, `baseline`, `delta`, `change_ratio` | Để giải thích được, tái lập được, và báo tỷ lệ từ chối |
| Nơi lưu kết quả "chưa tồn tại" | `results/<variant>/<run_id>/<incident_id>.json`; demo commit ở `evaluations/m4-demo-v1/` | Đã cài |
| "Một phép thử độ bền: bỏ 50% trace" | 6 biến thể E3 (ADR-007), cài ở tuần 18 | ADR-007; protocol đòi kiểm trước freeze |
| Kỳ vọng C3 "tùy luật quy về chủ sở hữu"; C4 "engine có thể trượt" | C3: engine và `base-manual-auto` đều đúng nhờ owner-map, 4 baseline điểm sai. C4: mọi phương pháp trừ BARO (demo) đều đúng | Số thật validation và demo |
| Lịch plan v0.3: M4 ở tuần 19, phân việc hai người | Plan v0.4: M4 cuối tuần 18; mọi task do Bách; Gate M4 đạt với ngoại lệ "chạy lại từ môi trường sạch" | Giai đoạn tự bắt kịp |
| Gợi ý trả lời hội đồng "tham số hiệu chỉnh trên validation tách biệt" | Phải sửa: không tham số nào của engine học được từ validation; validation không ngoài mẫu với engine | VR mục 0; protocol 6.1.5 "Công bố" |

Không đổi: thứ tự phá hòa `identity < course < … < ai-worker`; "Hướng 2" (ranker học máy) vẫn không làm (Stretch, ADR-006); E6 (RCAEval) không bắt đầu ở tuần 18 vì điều kiện "M4 đúng hạn" dự kiến không đạt khi lập bảng task.

---

## 10. Nối với câu hỏi nghiên cứu và bằng chứng E1–E8

| Bằng chứng | Tuần 18 đóng góp gì |
| --- | --- |
| **E2** (bảng chính) | Engine đã chọn và niêm phong (`rca-engine.v1`) cùng 7 baseline (`rca-e2.v1`); số validation và demo cho thấy trước rủi ro "ngang `base-manual-auto`" và "chỉ khác baseline điểm ở C3" |
| **E3** (quan sát suy giảm) | `degradation.v1` cài xong, kiểm khả thi 36/36; hai giới hạn đã biết: không nối async bằng `message_id`, `rq4-drop-m` làm mất `telemetry_silent` ở C6. Tuần 19 biến E3 thành **giả thuyết chính** |
| **E4** (chi phí) | Thời gian thật: phân tích khoảng 1 phút sau khi có telemetry, export 11–15 phút; mỗi ứng viên kèm tối đa 5 bằng chứng để so với số thứ `base-manual-auto` phải mở |
| **E5** (ablation) | Công tắc tắt graph, tắt thời gian, chọn nguồn đã có trong config; đã ghi trước phần chồng giữa A và E, và rủi ro P = 0 ở C6 |
| **E8** (case study C6) | Có chuỗi bằng chứng thật của C6 (im lặng, 128 span lỗi, 128 log timeout, cạnh z 966); phải nói rõ P = 0 ở demo |
| **E1** (phát hiện) | Demo 4/4, 0 báo động giả (chỉ minh họa, không phải số đánh giá) |

**Câu hội đồng có thể hỏi:**

1. **"Engine của em có tốt hơn cách thủ công không?"** Trên dữ liệu đầy đủ thì chưa: validation và demo đều 4/4 như `base-manual-auto`. Em không tuyên bố hơn ở đó. Luận điểm em kiểm là khi quan sát bị thiếu (giữ 10% trace, mất trace) thì engine giữ được còn quy trình đi theo trace thì không; đó là E3, đăng ký trước, kiểm trên test.
2. **"Engine thắng 4 baseline ở C3, sao em nói không phải năng lực riêng?"** Vì `ai` không có bằng chứng độc lập (A = 0,001). Mọi bằng chứng là một tín hiệu ở `ai-worker`, được quy về `ai` nhờ owner-map; `base-manual-auto` dùng cùng luật nên cũng đúng. Biên chỉ 0,10; bỏ P hoặc bỏ E là thua.
3. **"Trọng số 0,30/0,20/… lấy ở đâu, có tối ưu không?"** Lấy từ blueprint. Em khai báo trước 2 bộ trọng số × 2 độ dài đường; cả 4 đều 4/4 nên luật hòa giữ bộ tham chiếu. Validation không đủ thông tin để chọn, nên trọng số chưa được kiểm chứng; phân tích độ nhạy ở C3 cho thấy biên phụ thuộc trọng số.
4. **"Sao không chọn ngưỡng từ chối trên validation như thiết kế?"** Validation chỉ có run lỗi có incident; bất kỳ ngưỡng từ chối nào cũng chỉ làm giảm Top-1, nên "chọn" luôn ra "tắt". Em thay bằng luật cố định khai báo trước (protocol 9.2 cho phép) và ghi là sai lệch.
5. **"Em có chỉnh engine sau khi nhìn dữ liệu không?"** Có, trên pilot, và em kê đủ 11 luật đặt sau pilot hoặc review, kể cả luật sinh từ pilot C3. Không luật nào gọi tên case hay service. Validation chấm đúng một lần, ghi ledger; demo không dẫn tới sửa gì. Vì vậy validation không phải ngoài mẫu; chỉ test là ngoài mẫu.

---

## 11. Việc chuyển sang tuần 19

- Niêm phong và đăng ký trước `detector-e1.v1`, `incident-e1.v1`, `rca-e2.v1`, `rca-engine.v1`, `degradation.v1`; giả thuyết E1–E5, bootstrap, McNemar exact, trước run test đầu tiên.
- Harness: artifact chấm còn đường dẫn tuyệt đối; `detection.json` lấy trạng thái chất lượng từ gate của runner thay vì phiếu của dữ liệu được phân tích (lệch tinh thần protocol 8.2).
- Export trace chạm giới hạn tìm kiếm của Tempo: xem lại ngân sách trace.
- Lần sau build lại mọi image có `build` trong `compose.full.yaml` + `compose.faults.yaml`; ghi log ra ngoài clone.
- Không sửa engine theo demo (C3 đúng nhờ owner-map; C6 P = 0); báo cáo nguyên trạng ở E2–E4.
- Gate R điều kiện 5 vẫn mở.

(Lưu ý khi đọc tài liệu gốc: VR mục 4.1 và pilot report mục 4.2, 7 có đoạn **bổ sung của tuần 19**; thư mục `evaluations/e3-pilot-dryrun-v1/` là chạy thử E3 của task-01 tuần 19. Các phần đó thuộc [`17`](17-week-19-freeze-and-preregistration.md), không phải kết quả tuần 18.)

---

## Tóm tắt

- Tuần 18 biến thiết kế "Hướng 1" thành code: năm thành phần A (lạ tới đâu), T (lạ sớm không), P (giải thích được triệu chứng của service khác qua graph), E (cạnh/hạ tầng mình sở hữu có hỏng không), V (bao nhiêu nguồn xác nhận); điểm `0,30·A + 0,20·T + 0,20·P + 0,20·E + 0,10·V`; tối đa 5 bằng chứng mỗi ứng viên, xoay vòng theo nguồn, có `supports`/`refutes`.
- Mọi luật đặt sau khi nhìn pilot hoặc review (11 luật) được kê khai; không luật nào gọi tên case.
- `rca-candidates.v2` khai báo 4 tổ hợp trước khi chấm; cả 4 đạt 4/4 trên validation, luật hòa chọn config dev, niêm phong `rca-engine.v1`. Không tham số nào học được từ validation. Hai sai lệch có lý do: ngưỡng từ chối và `edge_type_prior` là luật cố định.
- Engine ngang `base-manual-auto` (4/4), chỉ hơn 4 baseline điểm bất thường ở C3, và thắng đó đến từ owner-map, biên 0,10.
- `degradation.v1`: 6 biến thể, seed 20261201, giữ/bỏ cả trace theo hash nên tập 10% nằm trong tập 50%; 36/36 chạy được trên validation; PRODUCER không có `message_id`; bỏ metric làm mất `telemetry_silent:identity` ở C6.
- `aiops-training analyze`: 15 bước, mã thoát 10–20 theo bước, manifest sha256 mọi file; chạy lại 8 tổ hợp trên 6 run validation cho 64/64 prediction trùng từng byte.
- Gate M4: checklist commit trước, 4 run demo từ clone sạch trong 5 giờ 12 phút; phát hiện 4/4, 0 báo động giả; RCA engine 4/4 = `base-manual-auto`, 4 baseline 3/4, SimpleRCA 2/4, BARO 1/4; P = 0 ở demo C6; phân tích khoảng 1 phút, export 11–15 phút.
- Checklist do agent chạy nên không tính cho Gate R điều kiện 5 (Bách tự dựng stack); điều kiện vẫn mở.

## Câu hỏi tự kiểm tra

1. Vì sao engine chỉ được phát triển trên run pilot, không được nhìn validation?
   <details><summary>Đáp án</summary>Kết quả baseline trên validation đã công bố trước khi engine có code. Nếu dùng validation để chỉnh công thức thì phép chọn trên validation sau đó mất ý nghĩa. Dù vậy pilot cùng 4 case với validation nên validation vẫn không phải ngoài mẫu với engine.</details>

2. Ở C6, vì sao `identity` có A = 1 dù không có điểm bất thường nào, và vì sao `notification` lại có A = 0,99?
   <details><summary>Đáp án</summary>Ứng viên im lặng (mất telemetry) được coi là có điểm vô cực nên A = 1. Khi có ứng viên im lặng, mọi điểm hữu hạn được chia cho điểm hữu hạn lớn nhất rồi nhân 0,99, nên người có điểm hữu hạn lớn nhất (ở đây <code>notification</code>, điểm fused 0,93, dưới ngưỡng) nhận 0,99. Đây là điểm yếu đã ghi: A gần 1 không có nghĩa là bất thường.</details>

3. E khác A thế nào, dù cả hai cùng đọc tín hiệu `edge.*`?
   <details><summary>Đáp án</summary>Điểm fused (A) gộp z của cạnh về bên gọi; E quy cùng z đó về chủ sở hữu theo owner-map (hạ tầng của s, kể cả khi worker cùng chủ gọi; cạnh HTTP về bên được gọi; auth về <code>identity</code>). Ở C3, A dồn cho <code>ai-worker</code>, còn E dồn cho <code>ai</code>.</details>

4. P(`identity`) ở C6 bằng 1 ở validation nhưng 0 ở demo. Cơ chế là gì?
   <details><summary>Đáp án</summary>Cửa sổ của <code>gateway</code> có tín hiệu mạnh nhất là cạnh tới một ứng viên thì được quy cả cửa sổ cho ứng viên đó. Ở demo cả 4 cửa sổ <code>gateway</code> đều có <code>top_key</code> là cạnh tới <code>identity</code>, nên không còn triệu chứng nào ở service khác, mẫu số P bằng 0. Ở validation có thêm một cửa sổ điểm 2,91 với tín hiệu log lỗi của chính gateway, nên gateway là triệu chứng và P = 1, lệch thời gian đúng biên 15 s.</details>

5. Vì sao dung sai thời gian là 15 s, và riêng cạnh xác thực là 90 s?
   <details><summary>Đáp án</summary>15 s bằng bước trượt cửa sổ của detector; hai onset cách nhau dưới một bước không phân biệt được thứ tự. Cạnh xác thực 90 s vì token còn hạn 60 s nên lỗi chỉ lộ sau đó; đo thật lỗi token 70–74 s sau khi dừng <code>identity</code>.</details>

6. `rca-candidates.v2` khai báo bao nhiêu tổ hợp engine, kết quả chấm ra sao, và chọn thế nào?
   <details><summary>Đáp án</summary>4 tổ hợp: 2 bộ trọng số (tham chiếu, bằng nhau) × <code>max_path_length</code> {2, 3}. Cả 4 đạt Top-1 4/4, MRR 1, không từ chối. Hòa hoàn toàn nên luật hòa chọn <code>tie_rank</code> 1, tức config dev, niêm phong thành <code>rca-engine.v1</code>.</details>

7. Hai sai lệch so với thiết kế ở `rca-candidates.v2` là gì, và lý do?
   <details><summary>Đáp án</summary>(1) Ngưỡng <code>insufficient_evidence</code> không chọn trên validation mà là luật cố định, vì validation chỉ có run lỗi có incident nên mọi ngưỡng từ chối chỉ làm giảm Top-1. (2) <code>edge_type_prior</code> cố định, vì 4 case MVP không có shared-resource và chỉ hai case có async, validation không phân biệt được.</details>

8. Engine thắng 4 baseline điểm bất thường ở C3. Vì sao không được coi đó là bằng chứng engine giỏi hơn?
   <details><summary>Đáp án</summary><code>ai</code> không có bằng chứng độc lập (A 0,001); mọi bằng chứng là một tín hiệu ở <code>ai-worker</code> được quy về <code>ai</code> nhờ owner-map, và <code>base-manual-auto</code> dùng cùng luật nên cũng đúng. Biên chỉ 0,10: bỏ P còn 0,44, bỏ E còn 0,40, đều dưới 0,50 của <code>ai-worker</code>. Với 4 run, chênh lệch một run không có ý nghĩa thống kê.</details>

9. Vì sao tập trace giữ ở mức 10% chắc chắn nằm trong tập giữ ở mức 50%?
   <details><summary>Đáp án</summary>Mỗi trace có một số u cố định tính từ sha256 của seed và <code>trace_id</code>. Trace được giữ khi u nhỏ hơn tỉ lệ giữ. Cùng một u, nếu u &lt; 0,1 thì chắc chắn u &lt; 0,5.</details>

10. Hai phát hiện bất ngờ khi kiểm khả thi E3 là gì?
    <details><summary>Đáp án</summary>Span PRODUCER không có <code>messaging.message.id</code> (0/302 ở pilot C3, 0/179–0/302 ở validation), nên không nối async bằng <code>message_id</code> được khi trace bị bỏ. Và <code>rq4-drop-m</code> làm mất cờ <code>telemetry_silent:identity</code> ở C6, vì không có metric thì không suy ra được runtime im lặng.</details>

11. Pipeline `analyze` chứng minh "không đổi hành vi" sau khi sửa phần xử lý thiếu nguồn bằng cách nào?
    <details><summary>Đáp án</summary>Chạy lại 8 tổ hợp đã niêm phong (<code>rca-e2.v1</code> + <code>rca-engine.v1</code>) trên 6 run validation bằng code mới: 64/64 prediction trùng từng byte với bản đã commit. Trên pilot C3, chạy một lệnh cho feature, z, anomalies, incident và ranking giống hệt chạy từng lệnh riêng.</details>

12. Gate M4 đạt với ngoại lệ gì, và vì sao lần chạy checklist không tính cho Gate R điều kiện 5?
    <details><summary>Đáp án</summary>Gate M4 gốc đòi "A chạy case B chọn và ngược lại"; không có người thứ hai nên thay bằng chạy lại từ môi trường sạch theo checklist commit trước. Gate R điều kiện 5 đòi chính Bách tự dựng stack và giải thích W1–W7; lần chạy checklist do agent làm theo ủy quyền, nên chỉ chứng minh stack dựng được, không chứng minh hiểu biết của Bách.</details>
