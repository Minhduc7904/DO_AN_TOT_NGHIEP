# Tuần 16: phát hiện bất thường, gom thành sự cố và chọn cấu hình phát hiện (E1 sơ bộ)

> **File này giải thích gì:** những gì đã làm ở tuần 16 của plan: bốn detector bất thường (ngưỡng tĩnh, robust z, Isolation Forest, điểm hợp nhất `fused`) chạy trên 11 tín hiệu triệu chứng (task-01); feature và baseline cửa sổ 30 s (task-02); máy trạng thái incident (task-03); bộ chấm phát hiện (task-04); bản khai báo trước `detection-candidates.v2` (task-05); chọn cấu hình trên validation, E1 sơ bộ và phân tích lỗi (task-06). Cuối file thêm hai quyết định về detector được ghi ở tuần 17: giữ `detector-e1.v1` dù Isolation Forest có trần điểm, và gộp incident chỉ theo thời gian. Đây là phần **học máy** của đề tài, nên file nói rõ phần nào học, học từ đâu, và vì sao không học có nhãn.
>
> **Nguồn gốc (canonical):**
>
> - [`../plan/weekly/week-16_2026-11-15_to_2026-11-21/weekly-overview.md`](../plan/weekly/week-16_2026-11-15_to_2026-11-21/weekly-overview.md) và các card task-01 → task-06; [`../plan/weekly/week-17_2026-11-22_to_2026-11-28/weekly-overview.md`](../plan/weekly/week-17_2026-11-22_to_2026-11-28/weekly-overview.md) mục "Quyết định đã chốt"
> - [`../architecture/detection-validation-report-v1.md`](../architecture/detection-validation-report-v1.md) (báo cáo chọn cấu hình, nguồn chính của mọi con số)
> - [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md) mục 6.1.2, 6.1.3, 17; [`../architecture/telemetry-data-dictionary-v2.md`](../architecture/telemetry-data-dictionary-v2.md) mục 9.7; [`../architecture/analysis-anomaly-rca-blueprint-v1.md`](../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 9, 10.3
> - Config: [`../../../aiops-platform/training/configs/detection-candidates-v2.json`](../../../aiops-platform/training/configs/detection-candidates-v2.json), [`detector-e1-v1.json`](../../../aiops-platform/training/configs/detector-e1-v1.json), [`incident-e1-v1.json`](../../../aiops-platform/training/configs/incident-e1-v1.json), [`detection-evaluation-v1.json`](../../../aiops-platform/training/configs/detection-evaluation-v1.json)
> - Code: [`../../../aiops-platform/training/src/aiops_training/anomaly/`](../../../aiops-platform/training/src/aiops_training/anomaly/) (`signals.py`, `detectors.py`, `iforest.py`), [`incident/lifecycle.py`](../../../aiops-platform/training/src/aiops_training/incident/lifecycle.py), `evaluation/detection/`, `evaluation/detector_selection/`; [`../../../aiops-platform/training/README.md`](../../../aiops-platform/training/README.md)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** 03/12/2026. Tuần canonical là 15–21/11/2026, nhưng bảng task lập ngày 25/11/2026 (PR #102) để bù tiến độ, và **cả 6 task merge trong cùng ngày 25/11/2026** (PR #103–#107, #110). Hai quyết định về detector ghi ở tuần 17 (PR #114, cũng ngày 25/11/2026). Gate R điều kiện 5 (Bách tự dựng stack và giải thích) vẫn mở như ngoại lệ từ tuần 13.

Đọc trước: [`07-experiment-concepts.md`](07-experiment-concepts.md) mục 10 (cửa sổ, feature) và 11.3 (bộ bằng chứng E1–E8); [`08-ai-rca-design.md`](08-ai-rca-design.md) mục 2.4, 2.5 (thiết kế detector và incident), 3 (phần nào là học máy), 5.1 (cách chấm phát hiện); [`13-week-14-15-faults-runner-pilot-dataset.md`](13-week-14-15-faults-runner-pilot-dataset.md) (feature v1, baseline healthy, dataset v0, pilot 4 case); [`12-week-13-15-semi-real-workload.md`](12-week-13-15-semi-real-workload.md) (profile `normal-mixed`, `healthy-spike`, cao điểm).

---

## 0. Đọc nhanh trong một phút

Tới hết tuần 15, đồ án đã có "camera" (telemetry), "đề thi" (dataset v0: 4 run train khỏe, 6 run validation) và bảng feature theo cửa sổ. Tuần 16 làm phần **canh gác**: nhìn bảng feature và hỏi "lúc này, service này có đang ốm không?", rồi gom các lần "ốm" thành **sự cố** (incident) có giờ phát hiện.

Ví von bệnh viện: mỗi 15 giây, y tá đo 11 chỉ số của từng bệnh nhân (service). Có bốn cách đọc chỉ số:

1. **Ngưỡng tĩnh:** "sốt trên 39 độ thì báo", như kỹ sư vận hành đặt cảnh báo.
2. **Robust z:** so với **mức thường của chính bệnh nhân đó** lúc khỏe, lệch gấp 5 lần độ dao động thường thì báo.
3. **Isolation Forest:** một mô hình học máy nhìn cả 11 chỉ số cùng lúc, hỏi "tổ hợp chỉ số này có lạ so với lúc khỏe không?".
4. **`fused`:** gộp ba nguồn camera (metric, trace, log) thành một điểm.

Một lần đo cao chưa đủ: phải cao **4 lần đo liên tiếp** mới mở hồ sơ sự cố, và gom các bệnh nhân cùng ốm một lúc vào chung một hồ sơ.

```text
feature cửa sổ 30 s ─► z theo baseline khỏe ─► 4 detector ─► máy trạng thái incident ─► incident record
 (task-02)               (fit trên 4 run train)  (task-01)      (task-03)                       │
                                                                                                 ▼
 khai báo trước v2 (task-05) ──► chấm trên validation, chỉ chỗ này đọc đáp án (task-04) ──► chọn, freeze (task-06)
                                                                                     detector-e1.v1, incident-e1.v1
```

Kết quả chính: cửa sổ **30 s**, persistence **4**, robust z **5**, merge gap **300 s**, `max_chain_gap` **120 s**, recovery **3**, ngưỡng tĩnh bộ **`loose`**, Isolation Forest ngưỡng **0,780**, `fused` trọng số bằng nhau ngưỡng **1,769**. Trên validation cả 4 detector bắt được **4/4** fault run; chỉ Isolation Forest có **1 báo động giả** (0,28/giờ). Nghĩa là trên validation **chưa thấy học máy hơn ngưỡng tĩnh**. Đây chỉ là số để chọn, không phải kết luận; E1 thật đo trên test (tuần 20) và đã được đăng ký trước là **chỉ mô tả**.

---

## 1. Tuần 16 trong thực tế: ai làm, làm theo thứ tự nào

**Ý chính:** cả 6 task do Bách làm (giai đoạn tự bắt kịp), review bằng agent riêng 2–4 vòng mỗi task, CI GitHub đạt, Bách tự merge. Plan v0.4 từng chia tuần 16 thành phần B (Bách: detector, `fused`, incident, E1) và phần A (Đức: bộ chấm, baseline ngưỡng tĩnh, kiểm báo nhầm lúc tải cao); thực tế Bách làm cả hai.

| Task | Việc | PR | Merge commit |
| --- | --- | --- | --- |
| task-01 | Bốn detector, `AnomalyRecord` | #105 | `fa3cee0` |
| task-02 | Feature và baseline cửa sổ 30 s | #104 | `4244401` |
| task-03 | Máy trạng thái incident, incident record | #106 | `a680a1a` |
| task-04 | Bộ chấm phát hiện (harness) | #107 | `e5289f9` |
| task-05 | Khai báo `detection-candidates.v2` | #103 | `f57c322` |
| task-06 | Chọn trên validation, E1 sơ bộ, phân tích lỗi | #110 | `886d394` |
| (tuần 17) | Ghi hai quyết định về detector và gộp incident | #114 | `a5b0e7c` |

**Thứ tự thật khác số task:** task-02 và task-01 → task-03 → task-04 → task-05 → task-06. Task-05 (bản khai báo) merge **sau** nhóm code vì nó mô tả luật mà code đã cài, nhưng phải nằm trên `main` **trước lần chấm validation đầu tiên**. Ledger của task-06 chứng minh điều này: lần chấm đầu lúc 08:19:33 UTC ngày 25/11/2026, trên commit `175e1cf` có chứa `f57c322`.

---

## 2. Phần "học máy" nằm ở đâu

**Ý chính:** học máy ở đây là **học không giám sát**: máy chỉ được xem dữ liệu lúc hệ thống **khỏe** và học "bình thường trông thế nào"; khi chạy, cái gì khác xa "bình thường" thì bị coi là bất thường. Máy **không bao giờ** được xem "lỗi trông thế nào". Phần xếp hạng nguyên nhân (tuần 17–18) không học, xem [`08`](08-ai-rca-design.md) mục 3.

Ví von: dạy một bảo vệ nhận ra người lạ bằng cách cho anh ta xem mặt nhân viên công ty suốt một tháng, chứ không đưa ảnh "kẻ trộm". Anh ta không cần biết kẻ trộm trông thế nào, chỉ cần biết ai **không phải** nhân viên.

| Thành phần | Học từ đâu | Học cái gì | Bản chất |
| --- | --- | --- | --- |
| Baseline healthy (trung vị, thang đo) | 4 run train khỏe | Mức thường và độ dao động thường của từng (bảng, thực thể, cột) | Thống kê |
| Isolation Forest | Cửa sổ sau warm-up của 4 run train khỏe, 676 cửa sổ mỗi service (30 s) | Một rừng 200 cây mỗi service, "đám đông" của vector 11 chiều lúc khỏe | **Học máy không giám sát** |
| Ngưỡng của Isolation Forest và `fused` | Điểm của chính 4 run train khỏe | Phân vị q (ví dụ 99,5%) của điểm lúc khỏe | Thống kê trên điểm của model |
| Window, persistence, ngưỡng z, tham số incident, bộ ngưỡng tĩnh, q, trọng số | 6 run validation | **Chọn** trong tập ứng viên khai báo trước | Hiệu chỉnh tham số |
| Hyperparameter Isolation Forest (200 cây, `max_samples` 256, seed) | Không học | Cố định có lý do | Không tune |

**Vì sao không học có nhãn** (tức không dạy máy bằng các run có lỗi kèm đáp án):

1. **Tập train không có fault run nào.** Dataset v0 chỉ cho 4 run khỏe vào train (tổng quan tuần 16, mục rủi ro "Train không có fault run").
2. **Quy chế cấm** dùng lại fault run của validation/test làm dữ liệu học (protocol mục 5.3).
3. **Quá ít dữ liệu và quá ít loại lỗi:** cả đồ án chỉ có 4 case. Mô hình học từ chừng ấy dễ học thuộc kiểu "thấy cạnh token lỗi thì là C6" chứ không học được quy luật.
4. **Lợi thế của không giám sát:** về nguyên tắc vẫn báo được lỗi kiểu mới chưa từng thấy, vì nó chỉ cần biết "bình thường".

Nói trước hội đồng: "Phát hiện bất thường dùng học máy không giám sát (Isolation Forest) và thống kê robust, học từ dữ liệu vận hành khỏe; tham số chọn trên tập validation tách biệt, trong một tập ứng viên khai báo trước."

---

## 3. Mười một tín hiệu triệu chứng (`signals.v1`) và vì sao bỏ tín hiệu tải

**Ý chính:** cả bốn detector chỉ nhìn **cùng 11 tín hiệu triệu chứng** (để E1 chỉ đổi detector, không đổi dữ liệu). Bảng feature có nhiều cột hơn, nhưng detector cố ý bỏ các cột đo **tải**.

| # | Tín hiệu | Bảng | Nghĩa đời thường | Kênh | Hướng xấu |
| --- | --- | --- | --- | --- | --- |
| 1 | `error_rate` | service | Tỉ lệ request trả lỗi | metric | tăng |
| 2 | `latency_p95` | service | Thời gian trả lời của 5% request chậm nhất | metric | tăng |
| 3 | `downstream_latency_p95` | service | Thời gian chờ các service/DB mà nó gọi | metric | tăng |
| 4 | `trace_error_rate` | service | Tỉ lệ span lỗi trong trace | trace | tăng |
| 5 | `log_error_rate` | service | Số dòng log lỗi mỗi giây | log | tăng |
| 6 | `error_ratio` | cạnh | Tỉ lệ lời gọi A → B bị lỗi | metric | tăng |
| 7 | `timeout_ratio` | cạnh | Tỉ lệ lời gọi A → B quá hạn | metric | tăng |
| 8 | `duration_p95` | cạnh | Độ chậm của lời gọi A → B | metric | tăng |
| 9 | `messages_ready` | hàng đợi | Thư đang chờ trong hộp | metric | tăng |
| 10 | `messages_unacked` | hàng đợi | Thư đã lấy ra nhưng chưa xử lý xong | metric | tăng |
| 11 | `consumers` | hàng đợi | Số worker đang nhận thư | metric | **giảm** |

**Vì sao bỏ tín hiệu tải** (`request_rate`, `call_count`, CPU, bộ nhớ): tải tăng theo giờ trong ngày, và cao điểm trước hạn nộp quiz là **hợp lệ**, không phải bệnh. Lớp học đông người hơn lúc sát giờ nộp bài là bình thường; chỉ khi bài nộp bị lỗi, chậm, hộp thư ứ đọng hay mất người xử lý mới là triệu chứng. Nếu đưa tải vào, detector sẽ báo động mỗi lần cao điểm, đúng điểm yếu mà E1 muốn đo. Cũng bỏ p50, p99, mean vì trùng thông tin với p95.

Bốn luật dùng chung:

- **Trace chỉ dùng tỉ lệ** (`trace_error_rate`), không dùng số đếm tuyệt đối như `span_count`, vì trace có thể bị lấy mẫu (run validation `healthy-spike` chỉ có 52,5% trace): số đếm giảm một nửa không có nghĩa là hệ thống ốm.
- **Quy về service:** tín hiệu của cạnh tính cho **bên gọi** (nơi đo được lời gọi chậm hay lỗi; `course-postgres` không phải ứng viên); tín hiệu hàng đợi tính cho **worker tiêu thụ**. `consumers` không xét hàng đợi dead-letter vì loại hàng đợi này không có consumer theo thiết kế.
- **Im lặng** (`telemetry_silent`, runtime ngừng nhịp tim như `identity` bị pause ở C6) luôn bị coi là bất thường ở cả bốn detector, không đi qua z.
- **"Không có số" khác "bình thường":** service không có giá trị triệu chứng nào trong cửa sổ thì cờ `flagged` rỗng (không biết), không phải "không vượt".

Nhận xét của người viết: 9/11 tín hiệu thuộc kênh metric, trace và log mỗi kênh chỉ có 1 tín hiệu. Điều này quan trọng khi đọc trọng số của `fused` (mục 4.4).

---

## 4. Bốn detector, giải thích cho người không học thống kê

**Ý chính:** mọi detector chấm cho từng cặp **(cửa sổ, service)** và trả cùng một dạng: điểm, cờ vượt ngưỡng, lý do, và **khóa bằng chứng** (tín hiệu nào làm nó vượt, dạng `<bảng>.<cột>@<thực thể>`, ví dụ `edge.duration_p95@ai-worker|ai-worker-llm-provider`). Đầu ra là `anomaly-record.v2`. Lệnh: `uv run aiops-training detect <features_dir> --detector {static|robust_z|iforest|fused} --config ...`. Không code detector nào đọc ground truth (có test riêng chặn việc này).

### 4.1. Ngưỡng tĩnh (`static`, Baseline A)

- **Làm gì:** so giá trị thô với một ngưỡng cố định. Điểm = max(giá trị / ngưỡng) với tín hiệu "tăng là xấu", và ngưỡng / giá trị với `consumers` (mất hết consumer: điểm vô cùng). Vượt khi điểm > 1.
- **Học gì:** không học. Mô phỏng cảnh báo mà một kỹ sư vận hành tự đặt; là đối chứng của E1 và RQ6.
- **Ba bộ ứng viên:**

| Bộ | Tỉ lệ lỗi (service, trace, cạnh, timeout) | Latency p95 (service, downstream, cạnh) | `messages_ready` | `messages_unacked` | `consumers` |
| --- | --- | --- | --- | --- | --- |
| **`loose` (chọn)** | 10% | 2 s | 200 | 100 | < 1 |
| `medium` | 5% | 1 s | 100 | 50 | < 1 |
| `strict` | 1% | 0,5 s | 50 | 20 | < 1 |

- **Không đặt ngưỡng cho `log_error_rate`** vì đơn vị là dòng/giây, phụ thuộc tải.

### 4.2. Robust z-score (`robust_z`, Baseline C)

- **Làm gì:** với mỗi tín hiệu của mỗi thực thể, học từ dữ liệu khỏe "mức thường" (trung vị) và "độ dao động thường" (thang đo). Khi chạy, `z = (giá trị − trung vị) / thang đo`. z = 5 nghĩa là lệch gấp 5 lần dao động thường. Điểm của service = **z có hướng lớn nhất** trên mọi tín hiệu và thực thể của nó.
- **Vì sao "robust" (bền):** dùng trung vị và MAD (độ lệch tuyệt đối trung vị) thay vì trung bình và độ lệch chuẩn. Một request lạc 5.000 ms giữa các request 100 ms kéo trung bình lên rất cao, nhưng trung vị gần như không đổi. Ví dụ chi tiết ở [`08`](08-ai-rca-design.md) mục 2.4.
- **Thang đo tính thế nào** (luật `mad|meanad|unit_floor.v2`, file `features/baseline.py`), theo bậc:
  1. thang đo = 1,4826 × MAD;
  2. MAD = 0 thì dùng 1,2533 × MeanAD (độ lệch tuyệt đối trung bình, modified z-score của Iglewicz và Hoaglin);
  3. cả hai bằng 0 (tín hiệu hằng trên train) thì dùng **sàn theo đơn vị**;
  4. **(mới ở v2)** thang đo **không bao giờ nhỏ hơn sàn theo đơn vị**.
- **Sàn theo đơn vị** = thay đổi nhỏ nhất coi là có nghĩa với từng đơn vị đo: tỉ lệ 0,01; giây 0,01 s; request/s và dòng log/s 0,05; số lời gọi và message 1; consumer 0,2; CPU 0,01; bộ nhớ 1 MiB. Hiểu bằng ví dụ: tỉ lệ lỗi lúc khỏe luôn 0, thì z = 3 nghĩa là tăng 3 điểm phần trăm; mất một consumer là z = 5.
- **Vì sao phải thêm bậc 4 (phát hiện khi review task-01):** có tín hiệu mà MAD trên train chỉ là **sai số làm tròn của máy tính**: 8,7e-19 giây ở `media-worker.downstream_latency_p95` (tức 0,00000000000000000087 giây). Chia cho số nhỏ như vậy, một dao động vô hại cũng thành z cỡ **1e15** (một triệu tỉ) **trên chính run khỏe**. Giống cái cân nhà bếp hiển thị "lệch 1 tỉ lần" chỉ vì có hạt bụi. Sàn đơn vị chặn chuyện này.
- **Công thức khác bản thiết kế?** Blueprint viết `0,6745 × (x − trung vị) / MAD`; code viết `(x − trung vị) / (1,4826 × MAD)`. Hai cách bằng nhau (1/1,4826 ≈ 0,6745); code chỉ thêm bậc 2–4.
- **Học từ đâu:** baseline fit chỉ trên 4 run train khỏe, theo từng (bảng, thực thể, cột). Cửa sổ 30 s dùng `baselines/dataset-v0-w30.json`.
- **Đã freeze:** ngưỡng z = **5** (ứng viên {3, 4, 5}). Robust z còn là detector **dùng để chọn** window/persistence và tham số incident cho cả bốn detector (mục 9).

### 4.3. Isolation Forest (`iforest`, Model D, phần học máy)

- **Ý tưởng (Liu, Ting, Zhou 2008):** mô hình cắt dữ liệu ngẫu nhiên nhiều lần. Điểm bình thường nằm giữa đám đông, cần nhiều nhát mới tách riêng được; điểm lạ nằm lẻ loi, vài nhát là tách xong. Ít nhát thì điểm bất thường cao. Giống trò chơi "đoán người trong lớp bằng câu hỏi có/không": người có đặc điểm lạ (cao 2 mét) chỉ cần một hai câu là đoán ra.
- **Đầu vào của một (cửa sổ, service):** vector **11 chiều** theo đúng thứ tự `signals.v1`; mỗi chiều = **z có hướng lớn nhất** của tín hiệu đó trên các thực thể của service (bản thân service, các cạnh nó gọi, các hàng đợi nó tiêu thụ). Như vậy Isolation Forest chạy trên **z đã chuẩn hóa**, không chạy trên số thô; "bộ chuẩn hóa" của nó chính là baseline healthy.
- **Chiều thiếu điền 0** (bằng trung vị của train, nghĩa là "không có bằng chứng bất thường"); cách điền không dùng thông tin nào của fault.
- **Một model mỗi service** (và mỗi độ dài cửa sổ). Worker không có HTTP nên các chiều HTTP luôn 0 trên train; cây không cắt được chiều hằng, nên model của worker thực chất chạy trên vector con. Đây là câu trả lời cho câu "worker dùng vector con hay detector riêng" mà thiết kế để chờ pilot.
- **Fit trên:** cửa sổ sau warm-up, không im lặng, có dữ liệu, của 4 run train khỏe: **676 cửa sổ mỗi service** ở cửa sổ 30 s. Model validation có sha256 `7df97006…`; fit lại cùng seed cho cùng sha256.
- **Hyperparameter cố định, không tune:** 200 cây, `max_samples` min(256, số cửa sổ fit), `max_features` 1,0, không bootstrap, seed 20260819. Lý do: 6 run validation không đủ để chọn thêm chiều nào nữa.
- **Điểm:** −`score_samples` của scikit-learn, nằm trong (0, 1], càng cao càng bất thường. Khóa bằng chứng khi vượt: mọi tín hiệu có z > 0.
- **Ngưỡng đã freeze:** **0,7800** = phân vị 99,5% điểm của train (mục 4.5).
- **Artifact model** ghi thứ tự feature, baseline, hyperparameter, seed, run fit, `window_s`, commit, sha256. Lệnh `detect` từ chối khi model khác `window_s`, khác baseline hay khác bộ tín hiệu.

### 4.4. Điểm hợp nhất đa nguồn (`fused`, "điểm của engine")

- **Làm gì:** gộp ba "kênh camera" metric (M), trace (T), log (L). Điểm mỗi kênh = max(0, z có hướng lớn nhất của các tín hiệu thuộc kênh đó). Điểm gộp = **trung bình có trọng số** trên các kênh **có dữ liệu** trong cửa sổ (trọng số chuẩn hóa lại). Lưu cả điểm từng kênh để giải thích.
- **Dự phòng khi thiếu kênh:** chỉ bỏ kênh **không có giá trị nào** trong cửa sổ (ví dụ worker không có HTTP hay log). Kênh có giá trị nhưng thiếu baseline cho điểm 0 và vẫn tính trọng số. Không đổi cách chạy theo chất lượng export của run.
- **Đã freeze:** trọng số **bằng nhau** (1/3 mỗi kênh), ngưỡng **1,7691** (q 99,9%). Ứng viên còn lại: 0,4/0,4/0,2 (giảm trọng số log vì `log_error_rate` phụ thuộc tải).
- **Vai trò:** `fused` là detector **nuôi RCA** ở tuần 17–18 (engine xếp hạng trên incident của `fused`). Nó được chọn làm đầu vào RCA vì là "điểm của engine" theo thiết kế, không phải vì thắng ở phát hiện.

### 4.5. Ngưỡng theo phân vị (cho Isolation Forest và `fused`)

**Ý chính:** điểm của Isolation Forest hay `fused` không có đơn vị dễ hiểu như "10% lỗi", nên ngưỡng được đặt bằng cách hỏi "lúc khỏe, 99,5% điểm nằm dưới mức nào?".

- Lấy mọi điểm (cửa sổ, service) của 4 run train khỏe, **gộp mọi service**, bỏ warm-up, cửa sổ im lặng, `flagged` rỗng, điểm rỗng. Ở cửa sổ 30 s mỗi loại điểm có **7.436 giá trị**. Tính phân vị bằng `numpy.quantile` nội suy tuyến tính.
- Không dùng q 100% (giá trị lớn nhất) vì nó do đúng một cửa sổ quyết định, và thiên thấp vì model fit trên chính các cửa sổ đó.

| Điểm | q 99% | q 99,5% | q 99,9% |
| --- | --- | --- | --- |
| Isolation Forest | 0,744 | **0,780** (chọn) | 0,842 |
| `fused`, trọng số bằng nhau | 0,772 | 1,375 | **1,769** (chọn) |
| `fused`, 0,4/0,4/0,2 | 0,936 | 1,650 | 2,123 |

Chi tiết "gộp mọi service" này về sau gây ra phát hiện quan trọng nhất của tuần: trần điểm của Isolation Forest (mục 9.4).

### 4.6. So sánh nhanh

| | Ngưỡng tĩnh | Robust z | Isolation Forest | `fused` |
| --- | --- | --- | --- | --- |
| Nhìn | Số thô | z từng tín hiệu | Vector z 11 chiều | z gộp theo kênh |
| Học từ train khỏe | Không | Trung vị, thang đo | Rừng cây mỗi service + ngưỡng phân vị | Ngưỡng phân vị (z từ baseline) |
| Bằng chứng khi vượt | Tín hiệu vượt ngưỡng riêng | Tín hiệu có z > 5 | Mọi tín hiệu z > 0 | Mọi tín hiệu z > 0 |
| Tham số freeze | Bộ `loose` | z = 5 | 0,780 (q 99,5%) | 1/3 mỗi kênh, 1,769 (q 99,9%) |

**Không làm:** z-score thường (robust z thay thế), change-point (mức Target), học sâu (mức Stretch), diagnostic E1 trên run tải mức 1 (không bắt buộc).

---

## 5. Cửa sổ 30 s (task-02)

**Ý chính:** trước tuần 16 feature chỉ có cửa sổ 60 s. Tập ứng viên v1 (khai báo 23/11/2026) muốn thử cả 30 s, nên task-02 thêm feature 30 s **mà không đổi một byte nào** của kết quả 60 s đã dùng.

**Cửa sổ và bước.** Cửa sổ dài W giây, trượt mỗi 15 giây: mỗi 15 giây chụp một "ảnh tóm tắt" của W giây gần nhất. Bước 15 s **cố định, không chọn**: bằng 3 mẫu metric 5 s; bước nhỏ hơn không giúp phát hiện sớm hơn vì metric chỉ đủ sau 10 s. Vì bước nhỏ hơn cửa sổ, các ô **chồng nhau**: một sự kiện ngắn rơi vào W/15 ô liên tiếp (2 ô với 30 s).

**Vì sao thử 30 s, không dưới, không trên** (protocol 6.1.2):

| Lựa chọn | Lý do |
| --- | --- |
| 30 s | Cửa sổ ngắn nhất còn gồm hai bước. C2 và C6 lộ triệu chứng sau 10–20 s; cửa sổ ngắn bớt "pha loãng" triệu chứng sớm và giảm `late_tolerance` |
| Không dùng 15 s | Cạnh thưa: C3 chỉ có 11–15 lời gọi provider trong cả cửa sổ fault, C4 có 27–42 lượt upload trong 600 s; ô 15 s phần lớn trống |
| Không quá 60 s | Độ trễ dài của C3 (275–305 s ở pilot) do job AI đến muộn; cửa sổ dài không rút ngắn được mà chỉ tăng `late_tolerance` |

Ví von pha loãng: một giọt mực trong cốc nước nhỏ thì thấy rõ, trong xô nước thì nhạt. Triệu chứng 15 giây trong ô 30 s chiếm một nửa, trong ô 60 s chỉ một phần tư.

**Task-02 đã làm (PR #104):**

- `features --window-s 30` ghi vào thư mục riêng `telemetry/features-w30/` (60 s giữ `features/`).
- `window_s` ghi trong manifest feature và baseline. `apply-baseline`, `check-leakage` **từ chối khi `window_s` lệch**. Trước đó chỉ so version, nên lỡ áp baseline 60 s lên feature 30 s sẽ không ai biết.
- Không ghi đè baseline cũ (đổi file làm đổi sha256 trong lineage tuần 15). Thêm luật thang đo v2 (mục 4.2) và hai baseline mới: `dataset-v0-w60.json` (sha256 `9d8ffe38…`) và `dataset-v0-w30.json` (`08ddaefb…`), mỗi baseline 11 nhóm service, 38 cạnh, 24 hàng đợi. Ở 60 s, sàn đơn vị thay giá trị tính được ở 106 thống kê (75 từ MAD, 31 từ MeanAD).
- Hồi quy 60 s: bảng sinh bằng code mới **bằng hệt** code cũ (`pyarrow.Table.equals`).

**Số đo:** 10/10 run thoát 0; **mỗi run 193 cửa sổ 30 s** (60 s: 191). Card dự đoán gấp đôi nhưng sai: cùng bước 15 s nên số ô gần như bằng nhau, chỉ hơn ở hai đầu. Mỗi run 61,1–74,0 s, RSS đỉnh 1.618–1.849 MB (ngang bản 60 s; cần khoảng 2 GB RAM trống). Chỉ run validation C6 có cửa sổ im lặng (18 cửa sổ).

**Chốt 30 s** là kết quả của bước 1 trên validation (mục 9.2), không phải của task-02.

---

## 6. Máy trạng thái incident (task-03)

**Ý chính:** một ô điểm cao chưa đủ để gọi là sự cố. Module `incident/` (PR #106) biến chuỗi cờ của **bất kỳ** detector nào thành incident, hoàn toàn theo config, **không đọc đáp án**. Lệnh: `uv run aiops-training incidents <dir>/anomalies-<detector>.parquet --config ...`.

### 6.1. Các trạng thái (theo từng service)

```text
NORMAL ──vượt──► SUSPECTED ──chuỗi đủ 4 ô──► OPEN ──ô không vượt──► RECOVERING ──3 ô sạch liên tiếp──► RESOLVED
   ▲                │ mọi chuỗi đứt                ▲                     │ vượt lại
   └────────────────┘                              └─────────────────────┘
```

Ví von bệnh viện: SUSPECTED = "theo dõi"; OPEN = "nhập viện"; RECOVERING = "đang hồi phục, chưa cho về"; RESOLVED = "xuất viện".

### 6.2. Luật mở: persistence đếm theo **khóa bằng chứng**

- Mỗi khóa bằng chứng (ví dụ `edge.duration_p95@ai-worker|ai-worker-llm-provider`) có **chuỗi riêng**. Ô vượt cộng vào chuỗi của các khóa trong bằng chứng của nó.
- Một khóa chỉ **đứt chuỗi** khi một ô **quan sát được** khóa đó mà khóa bình thường. Ô **không quan sát được** khóa (cạnh thưa không có lời gọi nào, như C3) thì **bỏ qua: không cộng, không đứt**.
- **Bằng chứng khác nhau không cộng dồn:** 3 ô vượt do cạnh thưa rồi 2 ô vượt do log là hai chuỗi dài 3 và 2, không phải 5.
- **`max_chain_gap_seconds` (thêm ngoài card):** hai ô vượt liên tiếp của cùng khóa cách nhau quá khoảng này thì chuỗi bắt đầu lại, để hai sự kiện lẻ cách nhau rất lâu không ghép thành một chuỗi.
- Recovery **không** đòi quan sát được bằng chứng: nếu đòi, một cạnh chỉ xuất hiện trong lúc fault sẽ giữ đợt mở mãi.

**Vì sao đếm theo khóa mà không theo service** (phát hiện khi review task-01, thành luật v2): `log_error_rate` có giá trị ở **mọi** ô của **mọi** service, worker luôn có tín hiệu hàng đợi. Nếu đếm theo service thì gần như không bao giờ có ô "không dữ liệu", và cạnh thưa của C3 không bao giờ tích đủ persistence: giữa hai lời gọi provider, ô có log bình thường sẽ làm đứt chuỗi. Ví von: thám tử theo dõi từng manh mối riêng; manh mối "dấu giày" không bị xóa chỉ vì hôm nay không ai đi qua.

### 6.3. Các mốc thời gian

| Mốc | Cách tính | Ý nghĩa |
| --- | --- | --- |
| `detected_at` | `window_end` của ô hoàn tất persistence **+ 10 s** | Lúc hệ thống "biết" có sự cố; 10 s là độ trễ thu thập metric |
| `estimated_start_time` | `window_end` của ô vượt đầu tiên trong chuỗi **− 15 s** | Ước lượng lúc triệu chứng bắt đầu: dữ liệu mới làm ô vượt nằm ở bước cuối của nó. Nếu ô trước trống (cạnh thưa) thì thời điểm thật có thể sớm tới `window_start` |
| `resolved_at` | `window_end` ô hoàn tất recovery + 10 s | Rỗng nếu tới cuối run chưa hồi phục |

`estimated_start_time` về sau là mốc chia "trước/sau" cho baseline BARO ở tuần 17 (xem [`15`](15-week-17-graph-and-rca-baselines.md)).

### 6.4. Luật gộp thành incident (chỉ theo thời gian)

Đợt mở của mọi service sắp theo giờ mở. Một đợt **nhập vào incident đang xét** nếu: (a) incident còn mở, **hoặc** (b) đợt mở không muộn hơn `resolved_at` lớn nhất + `merge_gap_seconds`, **hoặc** (c) đợt mở trong `correlation_window_seconds` kể từ `detected_at` của incident. Không thì mở incident mới.

Hệ quả: C6 (nhiều service lỗi cùng lúc) thành **một** incident có nhiều `affected_services`; service tái phát sau khoảng ngắn không thành incident mới; incident mở **trước** fault rồi kéo dài qua fault vẫn là một incident, và bộ chấm tính nó thành FP + FN (lifecycle không tách theo mốc fault vì không được biết mốc đó).

### 6.5. Tham số thật (`incident-e1.v1`, đã freeze)

| Tham số | Giá trị | Từ đâu, vì sao |
| --- | --- | --- |
| `window_seconds` | 30 | Bước 1 trên validation |
| `persistence_windows` | 4 | Bước 1. Một sự kiện đơn lẻ nằm trong W/15 = 2 ô chồng nhau; P = 3 lọc được sự kiện kéo dài dưới 15 s; P = 4 đòi bất thường kéo dài thêm hai bước (30 s). Bốn ô liên tiếp phủ 30 + 3 × 15 = 75 s |
| `recovery_windows` | 3 | Luật cố định W/15 + 1: 3 ô sạch liên tiếp phủ 2W = 60 s, nên ô sạch cuối không chồng lên ô sạch đầu; mọi dữ liệu bất thường đã ra khỏi cửa sổ |
| `merge_gap_seconds` | 300 | Bước 2a; cả 4 ứng viên hòa, chọn theo `tie_rank` |
| `max_chain_gap_seconds` | 120 | Bước 2a. 120 s chịu được 3–4 lời gọi provider C3 (mỗi lời gọi 30–35 s) không có dữ liệu |
| `correlation_window_seconds` | 300 | Luật cố định. Triệu chứng cùng fault lộ cách nhau ~30 s (C3), ~55 s (C4), ~290 s (C2: `course-postgres` ở 10 s, `ai-worker → course` ở 300 s, chỉ khi có job AI). 300 s giữ được C2 nhưng **sát biên** |

### 6.6. Incident record (`incident-record.v1`)

- `incident_id` **xác định**: `inc-` + 16 ký tự đầu của sha256 băm từ run, detector, version và nội dung config, window, persistence, ngưỡng, `window_end` ô mở. Không dùng UUID ngẫu nhiên vì bộ chấm dùng id để phá hòa; chạy hai lần cùng input ra cùng id.
- Trường chính: `detected_at`, `estimated_start_time`, `resolved_at`, `affected_services`, `first_symptom`, `trigger_reason` (ví dụ "4 cửa sổ vượt liên tiếp ở X"), `peak_score`, danh sách đợt, **timeline** trỏ tới từng bằng chứng, lineage tới detector, feature, baseline, model.

---

## 7. Bộ chấm phát hiện (task-04)

**Ý chính:** harness (PR #107) là **chỗ duy nhất trong đường chấm được đọc đáp án**. Detector và lifecycle không được biết lỗi xảy ra lúc nào; chỉ bộ chấm mới mở "phong bì đáp án". Config có version: `detection-evaluation.v1`. Lệnh: `uv run aiops-training evaluate-detection ...`. Khái niệm Precision, Recall, F1 đã giải thích ở [`08`](08-ai-rca-design.md) mục 5.1; dưới đây chỉ nêu cách cài thật.

| Phần | Cài đặt |
| --- | --- |
| Khoảng đánh giá | `[workload_start + 360 s, workload_end]`; 360 s là warm-up. Incident ngoài khoảng chỉ ghi chẩn đoán |
| Báo sớm | Không cho phép (early tolerance 0): `detected_at` trước `fault_start` là FP, kể cả khi incident còn mở lúc fault bắt đầu |
| Khoảng chấp nhận | `[fault_start, fault_end + late_tolerance]` |
| `late_tolerance` | `window + (persistence − 1) × 15 s`, **tra từ file v1**, harness không tự tính: 60 s (30, P3), **75 s (30, P4, đã chốt)**, 120 s (60, P5), 135 s (60, P6). Không bù độ trễ lan truyền của case; độ trễ đó xử lý bằng cách cho fault chạy đủ lâu |
| Ghép | Sắp theo `detected_at` (hòa theo `incident_id`); incident sớm nhất trong khoảng chấp nhận là TP; mọi incident khác trong khoảng đánh giá là FP; không có thì FN |
| Báo động giả/giờ (dùng để chọn) | Tử số: incident trên run khỏe + incident ngoài khoảng chấp nhận của fault run. Mẫu số: thời lượng khoảng đánh giá của run khỏe + của fault run **trừ** `[fault_start, fault_end + late_tolerance]` (trừ cả đoạn đuôi vì tử số không đếm incident ở đó) |
| FP mỗi giờ khỏe, healthy-run FPR | Chỉ trên run khỏe; FPR = số run khỏe có ≥ 1 incident / số run khỏe |
| Đoạn cao điểm | 600 s có nhiều lần bắt đầu phiên nhất trong **kế hoạch phát lại** của run `healthy-spike` (tính từ kế hoạch tải, không từ telemetry, kiểm `plan_sha256`). 600 s bằng thời lượng fault C2 trùng cao điểm |
| Detection Delay | `detected_at − fault_start`, chỉ cho TP; theo case và theo nhóm trùng cao điểm |
| Bootstrap CI | Percentile 95%, 10.000 lần, seed 20261125, lấy mẫu lại **theo run** trong từng tầng (case, profile). Mỗi tầng một run thì ghi `degenerate`, không báo CI |
| Không giấu mẫu số | Ghi rõ run bị loại theo 11 lý do (`run_not_collected`, `telemetry_quality_fail`…) |
| Chặn | Split test chỉ chấm được khi có `--final-test`; code chưa commit bị từ chối |
| Luật chọn | Hàm `select_combination` (mục 8.3), thêm `tie_rank` cho luật hòa |

Vì sao đo báo động giả **trong đoạn cao điểm** riêng: đó là chỗ lời phê của giảng viên ("dữ liệu thật làm ngưỡng tĩnh dễ hỏng") có thể kiểm được. Nếu ngưỡng tĩnh báo nhầm lúc cao điểm còn detector học máy không, thì học máy có giá trị.

Chạy thử trên incident thật của 4 fault run pilot và 1 run pilot khỏe: robust z khớp 4/4, 0 FP. Giới hạn ghi lại: pilot không có run khỏe `healthy-spike` nên phần đoạn cao điểm tới task-06 mới chạy trên run thật; CLI vẫn ghi artifact rồi trả mã 1 khi không tính được đoạn cao điểm, nên script phải kiểm mã thoát.

---

## 8. Khai báo trước `detection-candidates.v2` (task-05)

### 8.1. Khai báo trước là gì, vì sao bắt buộc

**Ý chính:** trước khi nhìn bất kỳ kết quả validation nào, ghi vào một file có version, commit vào `main`, **mọi** giá trị sẽ thử, **luật chọn** và **luật hòa**, kèm lý do lấy từ train, pilot hay tài liệu. Sau đó chỉ chạy và áp luật; không thêm ứng viên, không đổi luật sau khi xem số. Muốn đổi thì phải ra v3 và ghi thứ tự thời gian.

Ví von: nộp barem chấm cho phòng khảo thí **trước** khi mở bài thi. Lý do: validation rất nhỏ (4 fault run, 2 run khỏe); thử đủ nhiều cấu hình thì kiểu gì cũng có một cấu hình "trúng" nhiễu của 6 run đó, và không ai tin được kết quả nếu luật có thể sửa sau.

- **v1** (23/11/2026, tuần 15): lưới (W, P) ∈ {(30,3), (30,4), (60,5), (60,6)} × z ∈ {3, 4, 5} = 12 tổ hợp; luật chọn; luật thang đo v1; luật ô không dữ liệu theo service.
- **v2** (25/11/2026, PR #103): **giữ** lưới và luật chọn của v1; **thay hai luật**; thêm các **luật cố định**; thêm ứng viên bước 2a và 2b kèm `tie_rank`.

### 8.2. Vì sao v1 phải thay hai luật

| Luật | v1 | v2 | Lý do (từ train, không từ validation) |
| --- | --- | --- | --- |
| Thang đo robust z | MAD → MeanAD → sàn đơn vị | Như v1, nhưng thang đo **không nhỏ hơn sàn đơn vị** | MAD có lúc chỉ là sai số dấu phẩy động (8,7e-19) hoặc vài phần mười mili giây, làm z tới **1e15 trên chính run khỏe** |
| Ô không dữ liệu | Chuỗi persistence theo service | Chuỗi theo **từng khóa bằng chứng**, có `max_chain_gap` | `log_error_rate` luôn có giá trị nên chuỗi theo service gần như không gặp ô null; cạnh thưa của C3 không tích được persistence |

Lưới z {3, 4, 5} đặt khi thang đo theo luật v1. Đổi thang đo thì kiểm lại: trên train với luật v2, phân vị 99,9% của điểm robust z là 4,88, max 5,79, nên lưới vẫn hợp lý và được giữ.

**Luật cố định** (không chọn trên validation): bộ tín hiệu `signals.v1`; quy về service; `telemetry_silent`; `flagged` rỗng; khóa bằng chứng của từng detector; cách tính `fused`; cấu hình Isolation Forest; recovery W/15 + 1; cửa sổ tương quan 300 s; ngưỡng phân vị gộp mọi service.

### 8.3. 28 tổ hợp và luật chọn

| Bước | Chọn gì | Ứng viên (theo `tie_rank`, 1 = ưu tiên khi hòa) | Số tổ hợp |
| --- | --- | --- | --- |
| 1 | Window, persistence, ngưỡng z (bằng robust z) | 4 cặp (W, P) × z {3, 4, 5}; merge 120 s, chain gap 120 s | 12 |
| 2a | Tham số incident (bằng robust z), dùng chung cho 4 detector | merge300-chain120 (1), merge300-chain300 (2), merge120-chain120 (3, trùng bước 1, dùng lại), merge120-chain300 (4) | 4 (3 lần chấm mới) |
| 2b | Ngưỡng tĩnh | `loose` (1), `medium` (2), `strict` (3) | 3 |
| 2b | Isolation Forest | q 99,9% (1), q 99,5% (2), q 99% (3) | 3 |
| 2b | `fused` | (q 99,9%, bằng nhau) (1), (q 99,9%, 0,4/0,4/0,2) (2), (q 99,5%, bằng nhau) (3), (q 99,5%, 0,4/0,4/0,2) (4), (q 99%, bằng nhau) (5), (q 99%, 0,4/0,4/0,2) (6) | 6 |
| | **Tổng** | | **28 tổ hợp, 27 lần chấm** |

Bước 1 dùng merge/chain gap 120 s, giá trị nhỏ và **bảo thủ**: tách được nhiều incident hơn, nên báo động giả không bị đánh giá thấp.

**Luật chọn**, áp theo thứ tự:

1. **Điều kiện:** báo động giả ≤ 1 lần/giờ.
2. Trong các tổ hợp đạt: nhiều fault run khớp nhất.
3. Hòa: ít báo động giả/giờ hơn.
4. Hòa tiếp: bước 1 chọn `late_tolerance` nhỏ hơn rồi ngưỡng z lớn hơn; bước 2a/2b chọn `tie_rank` nhỏ hơn.
5. Không tổ hợp nào đạt điều kiện: chọn tổ hợp ít báo động giả nhất, ghi "không đạt".

**`tie_rank` là gì:** thứ tự ưu tiên viết sẵn để phá hòa, giống luật "bằng điểm thì xét môn Toán". Nhận xét của người viết: thứ tự trong v2 nghiêng về phía ít báo động hơn (ngưỡng phân vị cao trước, bộ ngưỡng tĩnh lỏng trước, merge gap lớn trước) và về baseline bắt buộc (trọng số bằng nhau trước); tài liệu gốc chỉ ghi lý do riêng cho trọng số bằng nhau.

### 8.4. Căn cứ train, công bố, rủi ro biết trước

- **Căn cứ train** (in-sample, cửa sổ 60 s, 2,83 giờ sau warm-up của 4 run, persistence 5), incident/giờ: robust z z3 0,71, z4 0,35, z5 0; ngưỡng tĩnh cả 3 bộ 0; Isolation Forest q 99% 0,35, q 99,5% và q 99,9% 0; `fused` q 99% 1,06, q 99,5% 0,35, q 99,9% 0 (cả hai bộ trọng số). Ý: mỗi lưới trải từ "báo nhiều" tới "gần như không báo" trên train; báo động giả thật đo trên validation.
- **Công bố trung thực:** bảng z của 6 run validation đã được sinh hai lần chỉ để chạy `check-leakage` (24/11 và 25/11); không bảng nào được đọc, thống kê hay chạy detector. Bộ ngưỡng tĩnh được đặt khi đã biết độ lớn triệu chứng ở pilot (C2 khoảng 0,29 s; C4 khoảng 0,3–0,6 s), nên dự đoán lúc đó là chỉ bộ `strict` (0,5 s) bắt được C4.
- **Rủi ro ghi trước** (`known_risks`): `log_error_rate` có thể tăng theo tải ở `healthy-spike`; bằng chứng z > 0 của `fused` và Isolation Forest rộng hơn nên persistence dễ đạt hơn; **ngân sách chọn không đều** (robust z 12 tổ hợp và cả tham số incident; `fused` 6; ngưỡng tĩnh và Isolation Forest mỗi cái 3), nên E1 hơi nghiêng về robust z và `fused`; incident báo giả ngay trước fault có thể "nuốt" fault thành FP + FN; tương quan 300 s sát mốc 290 s của C2; gộp chỉ theo thời gian; trace `healthy-spike` validation là mẫu 52,5%.

---

## 9. Chọn cấu hình trên validation (task-06)

### 9.1. Cách chạy để không ai nghi "chỉnh cho đẹp"

**Ý chính:** lệnh `uv run aiops-training select-detectors {setup|step1|step2a|step2b|freeze|archive|report|all}` (PR #110) chấm đúng 27 lần, mỗi lần ghi vào **ledger** chỉ-ghi-thêm `evaluations/validation-v1/ledger.jsonl` (sổ chấm thi: một dòng mỗi lần chấm, không xóa, không sửa).

- Lệnh **từ chối chấm** khi: HEAD không chứa `f57c322` (bản khai báo v2); code training có thay đổi chưa commit hoặc khác tree sha ghi ở `setup`; tổ hợp đã có trong ledger (không chấm lại).
- Kết quả mỗi bước commit trước khi chạy bước sau: bước 1 `4b2c3dd`, 2a `d5f4c35`, 2b `d20ca1e`, freeze `8f5c8fe`.
- `setup` kiểm 10 run đã áp đúng baseline 30 s và 60 s, chạy `check-leakage` cả hai: không lỗi. Không chạm split test.
- Ledger đặt ở `evaluations/` chứ không ở `configs/` như card dự kiến, vì harness coi thay đổi chưa commit trong `configs/` là "code bẩn" và sẽ chặn chính lần chấm kế tiếp.
- **Tái lập:** chạy `select-detectors all` vào thư mục riêng: 309 s, RSS 369 MB; 27/27 artifact giống hệt (bỏ thời điểm, id, lineage), model fit lại cùng sha256, 5 lựa chọn và 2 config freeze giống hệt.

### 9.2. Bước 1: window, persistence, ngưỡng z

Báo động giả đo trên 3,47–3,56 giờ (khác nhau vì đoạn loại trừ dài theo `late_tolerance`).

| Hạng | Tổ hợp | `late_tolerance` (s) | Fault khớp | Báo động giả | /giờ | Đạt |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | **`w30-p4-z5` (chọn)** | 75 | 4/4 | 0 | 0 | có |
| 2 | `w60-p5-z5` | 120 | 4/4 | 0 | 0 | có |
| 3 | `w60-p6-z5` | 135 | 4/4 | 0 | 0 | có |
| 4 | `w60-p6-z4` | 135 | 4/4 | 0 | 0 | có |
| 5 | `w30-p3-z5` | 60 | 4/4 | 1 | 0,28 | có |
| 6 | `w30-p4-z4` | 75 | 4/4 | 1 | 0,28 | có |
| 7 | `w60-p5-z4` | 120 | 4/4 | 1 | 0,29 | có |
| 8 | `w60-p6-z3` | 135 | 4/4 | 1 | 0,29 | có |
| 9 | `w30-p3-z4` | 60 | 4/4 | 2 | 0,56 | có |
| 10 | `w30-p4-z3` | 75 | 4/4 | 2 | 0,56 | có |
| 11 | `w60-p5-z3` | 120 | 4/4 | 3 | 0,86 | có |
| 12 | `w30-p3-z3` | 60 | 4/4 | 4 | 1,12 | **không** |

Đọc bảng: mọi tổ hợp đều 4/4, nên **recall không phân biệt được gì**. Quyết định do báo động giả (4 tổ hợp có 0), rồi do `late_tolerance`: 75 s của (30 s, P4) nhỏ hơn 120 s và 135 s của 60 s. Báo động giả giảm khi z hoặc persistence tăng, đúng chiều kỳ vọng. Window/persistence chọn ở đây rồi **cố định cho cả bốn detector**.

### 9.3. Bước 2a: tham số incident

Cả 4 bộ đều 4/4, 0 báo động giả. Chọn **merge300-chain120 hoàn toàn do `tie_rank`**. Validation không phân biệt được tham số incident.

### 9.4. Bước 2b: ngưỡng ba detector còn lại

| Detector | Tổ hợp | Ngưỡng | Fault khớp | Báo động giả | /giờ | Đạt |
| --- | --- | --- | --- | --- | --- | --- |
| Tĩnh | **`static-loose` (chọn)** | bộ loose | 4/4 | 0 | 0 | có |
| | `static-medium` | bộ medium | 4/4 | 0 | 0 | có |
| | `static-strict` | bộ strict | 4/4 | 0 | 0 | có |
| Isolation Forest | **`iforest-q0.995` (chọn)** | 0,780 | 4/4 | 1 | 0,28 | có |
| | `iforest-q0.99` | 0,744 | 4/4 | 1 | 0,28 | có |
| | `iforest-q0.999` | 0,842 | **2/4** | 0 | 0 | có |
| `fused` | **`fused-equal-q0.999` (chọn)** | 1,769 | 4/4 | 0 | 0 | có |
| | `fused-w442-q0.999` | 2,123 | 4/4 | 0 | 0 | có |
| | `fused-equal-q0.995` | 1,375 | 4/4 | 1 | 0,28 | có |
| | `fused-w442-q0.995` | 1,650 | 4/4 | 1 | 0,28 | có |
| | `fused-equal-q0.99` | 0,772 | 3/4 | 5 | 1,41 | không |
| | `fused-w442-q0.99` | 0,936 | 3/4 | 5 | 1,41 | không |

Isolation Forest: q 99,9% không báo giả nhưng chỉ 2/4, nên thua theo luật "nhiều fault khớp nhất"; q 99,5% và q 99% hòa (4/4, 1 báo giả), chọn q 99,5% theo `tie_rank`.

**Ba phát hiện bất ngờ:**

1. **Ngưỡng tĩnh hòa hoàn toàn, và dự đoán từ pilot sai.** v2 dự đoán chỉ bộ `strict` bắt được C4. Trên validation, p95 cửa sổ 30 s cao hơn nhiều so với pilot: C2 `course.latency_p95` và `gateway → course` khoảng 2,32 s; C4 `gateway → media`, `media.latency_p95` khoảng 2,35 s; C3 `ai-worker.downstream_latency_p95` 10 s (đây là trần của histogram; lời gọi thật kéo dài 32,6–34,8 s); C6 `gateway → identity` lỗi 100%. Cả ba bộ đều vượt, nên chọn `loose` theo thứ tự. Nhưng **biên rất hẹp**: ô vượt đầu tiên của C2 chỉ 2,012 s (vượt ngưỡng 2 s đúng 12 ms); ở C4 giá trị dao động 2,05–2,35 s và có ô rơi xuống dưới 2 s ngay trong fault.
2. **Isolation Forest có trần điểm theo service.** Mỗi service một model, và điểm mỗi model **bão hòa** ở một mức tối đa riêng. Điểm lớn nhất quan sát được trên 4 run train và 6 run validation:

   | `scheduler` | `course` | `gateway` | `notification` | `identity` | `media` | `ai-worker` | `scheduler-worker` | `notification-worker` | `ai` | `media-worker` |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
   | 0,500 | 0,746 | 0,788 | 0,811 | 0,826 | 0,834 | 0,838 | 0,842 | 0,847 | 0,849 | 0,855 |

   Ngưỡng phân vị lại **gộp mọi service**. Service có trần dưới ngưỡng thì **không bao giờ báo được**, dù dữ liệu lạ cỡ nào. Ở 0,780, `course` (trần 0,746) và `scheduler` (0,500) bị "mù". Ở run C2, `course` chạm trần 0,746 ở 49 ô (42 ô chồng lên fault, 7 ô trước fault) mà vẫn không vượt. Dò thêm: với z không âm, điểm `course` không vượt 0,746; cao nhất tìm được 0,78000 (dưới ngưỡng 0,78003) và chỉ khi z âm cỡ −1000 (không phải chứng minh chặt). Model của `scheduler` suy biến: điểm luôn đúng 0,5. Ở q 99,9% (0,842), cả `course`, `gateway`, `ai-worker` đều không vượt nên C2 và C3 không có incident (2/4). Ở q 99,5% (đã chọn), C2 vẫn được bắt qua `gateway` (0,788) và `ai-worker`.

   Giải thích trực giác (nhận xét của người viết, dựa trên cách Isolation Forest hoạt động): cây chỉ cắt trong khoảng giá trị đã thấy lúc train. Một ô có z = 5 hay z = 500 đều nằm "ngoài rìa" và đi cùng một đường như điểm khỏe xa nhất, nên nhận cùng điểm. Nếu lúc khỏe `course` đã có vài ô bị tách nhanh nhất có thể, thì điểm tối đa của lúc ốm cũng chỉ bằng điểm đó. Còn 0,5 là điểm của "không phân biệt được gì", gặp khi dữ liệu train gần như hằng.
3. **`fused` q 99%: incident báo giả "nuốt" fault.** Ở run C6, một incident báo giả mở lúc 21:55:40 (56,8 s trước `fault_start`, hồi phục 21:56:25) gom luôn các đợt của fault vào cùng incident. Kết quả: một FP (vì mở trước fault) cộng một FN (fault không có incident riêng). Đây đúng là rủi ro đã ghi trong v2.

### 9.5. Config đã freeze

| Config | Nội dung |
| --- | --- |
| `detector-e1.v1` | Cửa sổ 30 s, persistence 4. Ngưỡng tĩnh `loose`. Robust z 5. Isolation Forest 0,7800 (q 99,5%; 200 cây, `max_samples` 256, seed 20260819). `fused` trọng số bằng nhau, 1,7691 (q 99,9%) |
| `incident-e1.v1` | Persistence 4, recovery 3, merge gap 300 s, `max_chain_gap` 120 s, tương quan 300 s |
| `detection-evaluation.v1` | Giữ nguyên |

Lineage trong cả hai file: sha256 của tập ứng viên v1, v2, evaluation config, dataset manifest, baseline 30 s, model Isolation Forest (và 4 run fit), file ngưỡng train, 5 file lựa chọn, ledger lúc freeze, commit code. Các config này về sau được khóa trong freeze manifest tuần 19 (xem [`17`](17-week-19-freeze-and-preregistration.md) mục 5.1).

---

## 10. E1 sơ bộ trên validation và phân tích lỗi

### 10.1. Bảng E1 sơ bộ

Báo động giả đo trên **3,54 giờ**: 2 run khỏe (0,72 giờ mỗi run sau warm-up) cộng phần không có fault của 4 fault run. 6 run eligible, không run nào bị loại. Không báo bootstrap CI vì mỗi tầng chỉ một run (suy biến).

| Chỉ số | Ngưỡng tĩnh | Robust z | Isolation Forest | `fused` |
| --- | --- | --- | --- | --- |
| Tổ hợp | `static-loose` | `merge300-chain120` (z 5) | `iforest-q0.995` | `fused-equal-q0.999` |
| Fault khớp | 4/4 | 4/4 | 4/4 | 4/4 |
| TP / FP / FN | 4 / 0 / 0 | 4 / 0 / 0 | 4 / 1 / 0 | 4 / 0 / 0 |
| Precision / Recall / F1 | 1 / 1 / 1 | 1 / 1 / 1 | 0,80 / 1 / 0,89 | 1 / 1 / 1 |
| Báo động giả/giờ | 0 | 0 | 0,28 (1/3,54) | 0 |
| Run khỏe `normal-mixed`: FP; FPR | 0; 0/1 | 0; 0/1 | 1; 1/1 | 0; 0/1 |
| Run khỏe `healthy-spike`: FP; FPR | 0; 0/1 | 0; 0/1 | 0; 0/1 | 0; 0/1 |
| Đoạn cao điểm 600 s (0,167 giờ) | 0 | 0 | 0 | 0 |
| Delay C2, trùng cao điểm (s) | 76 | 61 | 76 | 61 |
| Delay C3 (s) | 737 | 737 | 737 | 737 |
| Delay C4 (s) | 117 | 117 | 117 | 117 |
| Delay C6 (s) | 78 | 63 | 78 | 63 |

- Mỗi fault run có đúng một incident ở cả 4 detector. Service trong incident khác nhau: robust z và `fused` có C2 `course`, `gateway`, `ai-worker` và C4 `gateway`, `media`, `media-worker`; ngưỡng tĩnh C2 `course`, `gateway`, C4 `gateway`, `media`; Isolation Forest C2 `gateway`, `ai-worker` (không có `course`, đúng như trần điểm), C4 `media`, `media-worker`. Cả 4 có C6 `gateway` và `identity` im lặng, C3 `ai-worker`.
- Cả 4 detector dùng `service.trace_error_rate`, nên "0 báo giả ở `healthy-spike`" được đo trên trace mẫu 52,5%.

### 10.2. E1 sơ bộ nói gì

Câu hỏi E1 (protocol 17.8): "dưới tải bán thực có cao điểm trước hạn quiz, detector học máy fit trên run khỏe có **ít báo động giả hơn** ngưỡng cố định mà vẫn bắt được sự cố không?".

Trên validation: **chưa thấy khác biệt**. Ngưỡng tĩnh `loose` không báo giả, kể cả trong đoạn cao điểm, và bắt 4/4. Robust z và `fused` bắt sớm hơn **15 s** (đúng một bước) ở C2 và C6. Isolation Forest, phần "học máy" thuần nhất, lại là detector **duy nhất báo giả**. Báo cáo viết: "Bốn detector gần như không phân biệt được trên validation."

**Vì sao bản đăng ký trước chốt E1 chỉ mô tả.** Bản đăng ký tuần 19 ([`final-test-preregistration-v1.md`](../architecture/final-test-preregistration-v1.md) mục 2.1) chốt E1 trên test như sau:

- So **`fused` với ngưỡng tĩnh `loose`** (cùng feature, cùng `incident-e1.v1`, chỉ đổi detector); robust z và Isolation Forest báo cùng bảng, chỉ mô tả.
- Hướng kỳ vọng: báo động giả/giờ của `fused` không cao hơn ngưỡng tĩnh (nhất là trong đoạn cao điểm), recall trên 16 fault run không thấp hơn.
- **Không kiểm định**, không viết "tốt hơn", "kém hơn" hay "ngang"; chỉ báo số đo và bootstrap CI 95% cạnh nhau. Lý do: protocol mục 20.7 chỉ đặt CI cho E1, và code chấm tại commit niêm phong không có phép kiểm ghép cặp cho phát hiện; thêm phép kiểm là viết code chấm mới sau freeze.
- Ghi trước: "E1 trên test có thể không phân biệt được `fused` với ngưỡng tĩnh; khi đó báo đúng như vậy."

Nhận xét của người viết: với 0–1 báo động giả trên vài giờ, không phép kiểm nào phân biệt được, nên "chỉ mô tả" là cách trung thực, không phải né tránh.

### 10.3. Phân tích lỗi (error analysis)

**FP duy nhất của E1** (Isolation Forest, run khỏe `normal-mixed`, `detected_at` khoảng 09:53:40 UTC):

- Service `scheduler-worker`, khóa `edge.duration_p95@scheduler-worker|scheduler-postgres`. Điểm 0,842 ở cả 18 ô vượt (ngưỡng 0,780), trong khi latency tới DB chỉ 4,9–7,6 ms và z lớn nhất chỉ 0,01–0,28: **không có triệu chứng thật**.
- Giả thuyết: **nhiễu do model**. Trên train, điểm của `scheduler-worker` gần như rời rạc: 576/676 ô ở 0,424, mức 0,842 xuất hiện 3 lần. Vector của service này gần như hằng nên model "cô lập" tổ hợp "có lời gọi DB với z hơi dương". Luật bằng chứng z > 0 của Isolation Forest quá rộng ở đây (rủi ro đã ghi ở v2).

**FN:** không có ở 4 tổ hợp E1. Ở tổ hợp không chọn: `iforest-q0.999` bỏ C2, C3 (trần điểm); `fused-*-q0.99` bỏ C6 (bị incident báo giả nuốt).

**Delay C3 = 737 s (giới hạn của workload, không của detector):**

- Fault C3 kéo dài 900 s. Lời gọi `ai-worker → ai-llm-provider` đầu tiên trong fault nằm ở ô kết thúc giây 486; mỗi lời gọi mất 32,6–34,8 s.
- Lời gọi kế tiếp đến sau khoảng 180 s, vượt `max_chain_gap` 120 s, nên chuỗi bắt đầu lại. Đợt job sau có 4 ô liên tiếp (kết thúc giây 681–726); `detected_at` = 726 + 10 ≈ 737 s.
- Pilot đo job AI đầu tiên ở 14–458 s; run validation này ở khoảng giây 470, **ngoài** dải pilot. Chain gap 300 s chỉ sớm hơn khoảng 30 s. Cả 4 detector cùng delay, nên nguyên nhân là lúc job đến, không phải detector.

**Nhóm FP của mọi 27 tổ hợp đã chấm:**

| Nhóm | Gặp ở | Giả thuyết |
| --- | --- | --- |
| `gateway` latency p95 ngay sau warm-up, run khỏe `normal-mixed` | Robust z persistence nhỏ | **Tải gần 0:** chỉ 0,03–0,2 req/s (trung vị run 4,8 req/s); một request 90 ms so với trung vị 38 ms đã thành "bất thường" |
| Cạnh thưa `gateway → identity-token / course / notification` | Robust z z = 3–4; `fused` q 99–99,5% | **Cạnh thưa:** ít lời gọi nên p95 nhảy |
| `scheduler-worker → scheduler-postgres` | Isolation Forest q 99–99,5% | Do model (ở trên) |

**Không có FP nào ở run `healthy-spike` và trong đoạn cao điểm, ở mọi tổ hợp.** Báo động giả tập trung ở `gateway`; p95 trên lưu lượng thấp là nguồn nhiễu chính. Nói cách khác, nỗi lo ban đầu "ngưỡng tĩnh báo nhầm lúc cao điểm" **chưa xuất hiện** trên validation; nhiễu thật lại đến từ lúc **vắng** khách.

---

## 11. Hai quyết định về detector ghi ở tuần 17 (PR #114)

**Ý chính:** sau task-06, hai câu hỏi mở được chốt ngày 25/11/2026 (Bách giao agent chọn theo best practice): không sửa Isolation Forest, và không gộp incident theo đồ thị.

### 11.1. Giữ `detector-e1.v1`, coi trần điểm Isolation Forest là một phát hiện của E1

Không ra `detection-candidates.v3` cho Isolation Forest. Lý do:

1. **Ngưỡng theo từng service không sửa được gốc vấn đề.** Điểm bão hòa: trên train, `course` lớn nhất 0,746 ở 2 ô **khỏe**, đúng bằng điểm của `course` trong fault C2. Ngưỡng nào bắt được ô fault của `course` cũng bắt các ô khỏe cùng điểm. Phân vị 99,9% theo service của `course` cũng là 0,746. Model `scheduler` luôn 0,5 ở cả 676 ô train.
2. **Chọn lại sau khi xem kết quả** làm tăng rủi ro khớp vào 6 run validation, trong khi lợi ích không rõ (Isolation Forest vẫn 4/4 nhờ `gateway`, `ai-worker`).
3. **Đây là kết quả đúng nghĩa của E1:** detector học máy dựa trên cô lập điểm bị giới hạn khi đặc trưng train gần hằng và ít dữ liệu. Báo cáo E1 trên test sẽ kèm **bảng trần điểm theo service** tính trên train, để người đọc biết service nào Isolation Forest không thể báo.

### 11.2. Gộp incident chỉ theo thời gian; đồ thị chỉ dùng cho RCA

Thiết kế ban đầu muốn gộp "cùng nhánh đồ thị". Quyết định giữ gộp theo thời gian của `incident-e1.v1`. Lý do:

1. **Tách được đóng góp của đồ thị cho RQ2:** RQ2 so xếp hạng "chỉ theo độ nặng" với "có đồ thị" trên **cùng incident**. Nếu incident đã gộp theo đồ thị thì phía "không đồ thị" cũng nhận incident do đồ thị quyết định, không còn so sạch được.
2. **Mỗi run có đúng một fault**; lợi ích chính của gộp theo đồ thị là tách các sự cố độc lập xảy ra cùng lúc, mà kịch bản này không có. Trên validation mỗi fault run cho đúng một incident ở cả 4 detector.
3. **Đồ thị thiếu cạnh có thể tách nhầm một fault:** cạnh xác thực tần suất thấp, `scheduler → scheduler-worker` không cùng trace (C6 lộ muộn theo TTL token).
4. Config đã freeze; đổi phải chọn lại bước 2a.

Độ lệch so với thiết kế ghi ở blueprint mục 10.3. Gộp theo đồ thị là hướng mở rộng cho kịch bản nhiều fault đồng thời.

---

## 12. Giới hạn đã ghi nhận

| Giới hạn | Hệ quả |
| --- | --- |
| Validation nhỏ: 4 fault run, 2 run khỏe | Recall chỉ có 5 mức; 0 và 0,28 báo động giả/giờ không phân biệt có ý nghĩa thống kê |
| Nhiều lựa chọn do `tie_rank`, không do bằng chứng | Bước 2a và ngưỡng tĩnh hòa hoàn toàn |
| Ngưỡng tĩnh `loose` biên hẹp ở C2/C4 | Ở test, chỉ cần p95 dưới 2 s là ngưỡng tĩnh bỏ lỡ |
| Isolation Forest không thể báo ở `course`, `scheduler` | Chỉ bắt fault ở hai service này qua service khác bị ảnh hưởng |
| Ngân sách chọn không đều (12 / 6 / 3 / 3) | E1 hơi nghiêng về robust z và `fused` |
| Gộp incident chỉ theo thời gian | Giữ có chủ đích (mục 11.2) |
| Delay C3 phụ thuộc lúc job AI đến | Trên test dao động theo seed workload hơn theo detector |
| Trace `healthy-spike` validation là mẫu 52,5% | "0 báo giả ở cao điểm" đo trên trace mẫu |

---

## 13. Những gì đã thay đổi so với thiết kế ban đầu

Thiết kế ban đầu ở [`08-ai-rca-design.md`](08-ai-rca-design.md) và [`07-experiment-concepts.md`](07-experiment-concepts.md) viết trước khi có code; dưới đây là chỗ thực tế khác.

| Thiết kế cũ (07/08) | Thực tế sau tuần 16 | Lý do |
| --- | --- | --- |
| Cửa sổ 60 s, bước 15 s, "chốt sau pilot" (08 mục 2.2; 07 mục 10) | Detector dùng **30 s**, bước 15 s cố định; chốt trên validation 25/11/2026. Feature 60 s vẫn còn để tái lập | Bước 1: cùng 0 báo giả, `late_tolerance` 75 s nhỏ hơn 120–135 s |
| Feature detector gồm CPU, RSS, tốc độ request, p50/p99, `consumer_start_delay_p95`… (08 mục 2.3) | Detector chỉ dùng **11 tín hiệu triệu chứng** `signals.v1`; bỏ tải, bỏ p50/p99/mean; trace chỉ `trace_error_rate` | Tải tăng ở cao điểm là hợp lệ; trace có thể bị lấy mẫu |
| Z-score thường là MVP (phụ) | **Không cài**; robust z thay thế | Z-score thường nhạy outlier |
| `robust_z = 0,6745 × (x − median) / MAD` | `(x − median) / thang đo`, thang đo MAD → MeanAD → sàn đơn vị, và (v2) không nhỏ hơn sàn; z = 5 | MAD có lúc là sai số máy, làm z tới 1e15 trên run khỏe |
| Isolation Forest trên vector feature thô; worker "vector con hoặc detector riêng, chọn sau pilot" | Vector **11 chiều z**, chiều thiếu điền 0; **một model mỗi service**; worker thực chất vector con; không tune; ngưỡng 0,780 | Không đủ dữ liệu để tune; z đã chuẩn hóa sẵn |
| Gộp ba nguồn 0,4/0,4/0,2 minh họa | Thử cả hai, **chọn trọng số bằng nhau**, ngưỡng 1,7691 | Luật chọn + `tie_rank` |
| Incident mở khi điểm gộp vượt 3 bước; `merge_gap_seconds: 60` (minh họa) | Persistence **4 ô theo khóa bằng chứng**, `max_chain_gap` 120 s, recovery 3, merge gap **300 s**, tương quan 300 s; áp cho **cả 4 detector** | Cạnh thưa C3; E1 chỉ đổi detector |
| Gộp theo thời gian, nhánh đồ thị, luồng nghiệp vụ | **Chỉ theo thời gian**; đồ thị chỉ dùng cho RCA | Mục 11.2 |
| `estimated_start_time` từ ô đầu, change-point, hoặc bằng chứng sớm nhất | Ô vượt đầu tiên của chuỗi − 15 s; change-point không làm | Change-point là mức Target |
| `late_tolerance` minh họa 60 + 2 × 15 = 90 s | **75 s** (30 + 3 × 15) | Theo cặp đã chọn |
| Chỉ số phát hiện: P/R/F1, delay, FPR, FP mỗi giờ khỏe | Thêm báo động giả/giờ gồm phần không fault của fault run, báo giả trong **đoạn cao điểm 600 s**, bootstrap theo run, khoảng đánh giá, chặn split test | Protocol 17, `detection-evaluation.v1` |
| Ngưỡng cố định trên lỗi, độ trễ, **CPU**, queue; "điểm yếu dự kiến: báo nhầm khi tải cao" | Không có ngưỡng CPU, không ngưỡng log. Báo nhầm lúc cao điểm **chưa thấy** trên validation; điểm yếu thật là **biên hẹp** ở C2/C4 | Kết quả validation |
| Ngưỡng/trọng số "chỉnh trên validation" | Chỉ **chọn trong tập khai báo trước** (27 lần chấm, ledger); ngưỡng Isolation Forest/`fused` là phân vị trên **train**, validation chỉ chọn q | Chống chọn trúng nhiễu |
| "Điểm mạnh của không giám sát: báo được lỗi kiểu mới" | Đúng về nguyên tắc, nhưng có giới hạn thực nghiệm: trần điểm theo service; trên validation Isolation Forest là detector duy nhất báo giả | Mục 9.4, 10.3 |
| `telemetry_silent` "đã thử với `scheduler`, chưa thử với `identity`" (07) | Luôn vượt ở cả 4 detector; validation C6 có 18 ô im lặng; `identity` im lặng nằm trong incident C6 của cả 4 detector | Task-01, task-02 |
| Tuần 16: A (Đức) làm bộ chấm và baseline ngưỡng tĩnh; "phần AI chưa có dòng code nào" | Cả 6 task do Bách làm, merge 25/11/2026 | Giai đoạn tự bắt kịp |

---

## 14. Nối với câu hỏi nghiên cứu và bằng chứng E1–E8

**Tuần 16 đóng góp gì:**

- **E1 (MVP):** toàn bộ "dụng cụ" của E1: 4 detector, máy trạng thái incident, bộ chấm có đoạn cao điểm, cấu hình đã freeze. E1 chính thức chạy trên test (22 run `dataset-v1`, 6 run khỏe, 3 đoạn cao điểm) ở tuần 20, đúng luật đã đăng ký: chỉ mô tả, `fused` cạnh ngưỡng tĩnh `loose`.
- **E2, E3, E5 (RCA):** mọi phương pháp RCA chạy trên incident của `fused` (`detector-e1.v1` + `incident-e1.v1`), nên chất lượng phát hiện là "cửa vào" của toàn bộ RCA. Biến thể E5 `e5-detector-robust-z` thay `fused` bằng robust z của cùng config. Với quy tắc "toàn trình", run không có incident tính là trượt ở RCA.
- **RQ2:** quyết định gộp chỉ theo thời gian giữ cho phép so "có đồ thị / không đồ thị" sạch.
- **RQ6:** ngưỡng tĩnh là đối chứng phát hiện.
- **Báo cáo:** trần điểm Isolation Forest là một **phát hiện** có thể viết thành mục riêng: khi nào học máy không giám sát kiểu cô lập điểm thất bại trên dữ liệu vận hành thật.

### Câu hội đồng có thể hỏi

1. **"Phần học máy của em ở đâu? Sao không dùng mô hình có giám sát hay deep learning?"**
   Gợi ý: học máy không giám sát (Isolation Forest, mỗi service một model, fit trên 676 ô khỏe của 4 run train) cộng thống kê robust (trung vị/MAD từ run khỏe). Không học có nhãn vì train không có fault run, quy chế cấm dùng fault run validation/test để học, và chỉ có 4 case nên mô hình sẽ học thuộc. Deep learning là mức Stretch, không làm vì dữ liệu quá ít.

2. **"Isolation Forest báo giả nhiều hơn ngưỡng tĩnh, vậy học máy có ích gì?"**
   Gợi ý: trên validation đúng là chưa thấy lợi (cả 4 đều 4/4, chỉ IF có 1 báo giả 0,28/giờ), và nhóm báo đúng như vậy. Detector dùng thật cho RCA là `fused` trên z học từ run khỏe; nó bắt sớm hơn ngưỡng tĩnh 15 s ở C2, C6. Trần điểm theo service là một phát hiện: IF không báo được `course` (trần 0,746 < 0,780) và `scheduler` (luôn 0,5). E1 đã đăng ký trước là chỉ mô tả, kể cả khi không phân biệt được.

3. **"Validation chỉ 6 run, chọn cấu hình như vậy có đáng tin không? Có chỉnh cho đẹp không?"**
   Gợi ý: không đáng tin để **kết luận**, chỉ để **chọn**. Chống chỉnh cho đẹp bằng: khai báo trước 28 tổ hợp và luật hòa (`f57c322`) trước lần chấm đầu; ledger chỉ-ghi-thêm 27 lần chấm, lệnh từ chối chấm lại hay chấm trên code bẩn; tái lập ra giống hệt. Khi IF lộ trần điểm cũng không ra v3 để sửa.

4. **"Vì sao cửa sổ 30 s và phải 4 ô liên tiếp?"**
   Gợi ý: 30 s là ngắn nhất còn hai bước 15 s; ngắn hơn thì cạnh thưa (C3 11–15 lời gọi) trống. Một sự kiện đơn lẻ nằm trong 2 ô chồng nhau; 4 ô đòi bất thường kéo dài thêm khoảng 30 s. Trên validation (30 s, P4, z 5) là một trong 4 tổ hợp 0 báo giả, và có `late_tolerance` nhỏ nhất (75 s).

5. **"Ngưỡng tĩnh do em tự đặt, có phải dựng đối thủ yếu để thắng không?"**
   Gợi ý: ngược lại. Ba bộ đặt theo mức cảnh báo vận hành thường gặp, khai báo trước; trên validation ngưỡng tĩnh `loose` bắt 4/4, không báo giả, kể cả lúc cao điểm, tức là đối thủ **mạnh**. Điểm yếu của nó là biên hẹp (C2 vượt 2 s chỉ 12 ms), đã ghi thành giới hạn.

---

## Tóm tắt

- Tuần 16 làm phần canh gác: 4 detector (ngưỡng tĩnh, robust z, Isolation Forest, `fused`) chấm từng (cửa sổ, service) trên **11 tín hiệu triệu chứng**, bỏ tín hiệu tải vì cao điểm là hợp lệ. Cả 6 task do Bách làm, merge 25/11/2026 (PR #103–#107, #110).
- Học máy là **không giám sát**: baseline và Isolation Forest chỉ học từ 4 run train khỏe; ngưỡng IF và `fused` là phân vị điểm trên train; validation chỉ chọn trong tập khai báo trước. Không học có nhãn vì không có fault run để học, quy chế cấm, và quá ít case.
- Robust z dùng trung vị và thang đo MAD → MeanAD → sàn đơn vị; v2 thêm "không nhỏ hơn sàn" vì MAD 8,7e-19 từng làm z tới 1e15 trên run khỏe.
- Cửa sổ 30 s (193 ô mỗi run), persistence 4 **đếm theo khóa bằng chứng**, `max_chain_gap` 120 s, recovery 3, merge gap 300 s, tương quan 300 s; `detected_at` = cuối ô hoàn tất + 10 s; `estimated_start_time` = cuối ô vượt đầu − 15 s.
- Bộ chấm là chỗ duy nhất đọc đáp án: khoảng đánh giá sau warm-up 360 s, `late_tolerance` 75 s, báo động giả/giờ trừ đoạn fault và đuôi, đoạn cao điểm 600 s từ kế hoạch tải, bootstrap 10.000 lần.
- `detection-candidates.v2`: 28 tổ hợp, 27 lần chấm, luật chọn ≤ 1 báo giả/giờ → nhiều fault khớp → ít báo giả → `late_tolerance`/`tie_rank`.
- Kết quả: cả 4 detector 4/4; chỉ IF có 1 báo giả (0,28/giờ, do model ở `scheduler-worker`); không báo giả nào ở cao điểm; robust z và `fused` sớm hơn 15 s ở C2, C6; delay C3 737 s do job AI đến muộn.
- Phát hiện: IF có **trần điểm theo service** (`course` 0,746, `scheduler` 0,5 < 0,780); ngưỡng tĩnh `loose` biên hẹp. Tuần 17 chốt giữ `detector-e1.v1` và gộp incident chỉ theo thời gian.
- E1 trên test đã đăng ký là **chỉ mô tả** (`fused` cạnh ngưỡng tĩnh `loose`, không kiểm định).

## Câu hỏi tự kiểm tra

1. Vì sao detector không dùng `request_rate`, CPU hay bộ nhớ?
   <details><summary>Đáp án</summary>Đó là tín hiệu tải. Tải tăng theo giờ và cao điểm trước hạn quiz là hợp lệ, không phải triệu chứng. Đưa tải vào thì detector sẽ báo nhầm mỗi lần cao điểm, đúng điều E1 muốn đo. Detector chỉ dùng 11 tín hiệu triệu chứng: lỗi, độ trễ, hàng đợi ứ, mất consumer.</details>

2. Phần nào của tuần 16 là học máy, học từ đâu, và vì sao không học có nhãn?
   <details><summary>Đáp án</summary>Isolation Forest (học máy không giám sát, một model mỗi service) và baseline trung vị/thang đo, đều fit chỉ trên 4 run train khỏe; ngưỡng IF và <code>fused</code> là phân vị điểm trên train. Không học có nhãn vì train không có fault run, quy chế cấm dùng fault run validation/test để học, và chỉ có 4 case nên mô hình dễ học thuộc.</details>

3. Robust z tính thang đo thế nào, và vì sao v2 phải thêm "không nhỏ hơn sàn theo đơn vị"?
   <details><summary>Đáp án</summary>Thang đo = 1,4826 × MAD; MAD = 0 thì 1,2533 × MeanAD; cả hai bằng 0 thì sàn đơn vị (tỉ lệ 0,01; giây 0,01 s…). V2 thêm sàn tối thiểu vì có MAD chỉ là sai số máy (8,7e-19 ở <code>media-worker.downstream_latency_p95</code>), làm z lên tới 1e15 trên chính run khỏe.</details>

4. Đầu vào của Isolation Forest là gì, và chiều thiếu dữ liệu được xử lý ra sao?
   <details><summary>Đáp án</summary>Vector 11 chiều theo thứ tự <code>signals.v1</code>; mỗi chiều là z có hướng lớn nhất của tín hiệu đó trên các thực thể của service. Chiều thiếu điền 0, tức bằng trung vị train ("không có bằng chứng bất thường"), không dùng thông tin fault.</details>

5. "Trần điểm theo service" của Isolation Forest là gì, và vì sao không sửa bằng ngưỡng riêng cho từng service?
   <details><summary>Đáp án</summary>Điểm của mỗi model bão hòa ở một mức tối đa riêng (<code>course</code> 0,746, <code>scheduler</code> luôn 0,5); ngưỡng 0,780 gộp mọi service nên hai service này không bao giờ báo được. Ngưỡng riêng không sửa được vì <code>course</code> đạt 0,746 cả ở 2 ô khỏe trên train: ngưỡng nào bắt được ô fault cũng bắt ô khỏe. Chọn lại sau khi xem kết quả còn tăng rủi ro khớp validation.</details>

6. Vì sao persistence đếm theo khóa bằng chứng thay vì theo service?
   <details><summary>Đáp án</summary><code>log_error_rate</code> có giá trị ở mọi ô của mọi service, nên đếm theo service thì gần như không có ô "không dữ liệu" và ô log bình thường làm đứt chuỗi của cạnh thưa C3. Đếm theo khóa: ô không quan sát được khóa thì bỏ qua (không cộng, không đứt), nên cạnh thưa vẫn tích được 4 ô.</details>

7. `detected_at` và `estimated_start_time` tính thế nào? Kiểm bằng C3: ô hoàn tất kết thúc ở giây 726 thì delay là bao nhiêu?
   <details><summary>Đáp án</summary><code>detected_at</code> = <code>window_end</code> của ô hoàn tất persistence + 10 s (độ trễ thu thập metric); <code>estimated_start_time</code> = <code>window_end</code> của ô vượt đầu tiên − 15 s. C3: 726 + 10 ≈ 737 s sau <code>fault_start</code>.</details>

8. `late_tolerance` của cấu hình đã chốt là bao nhiêu, tính ra sao, và có bù độ trễ lan truyền của case không?
   <details><summary>Đáp án</summary>75 s = 30 + (4 − 1) × 15. Không bù độ trễ lan truyền; độ trễ đó xử lý bằng cách cho fault chạy đủ lâu (C3 900 s).</details>

9. Vì sao bước 1 chọn `w30-p4-z5` dù 11/12 tổ hợp đều đạt và đều 4/4?
   <details><summary>Đáp án</summary>Theo luật khai báo trước: trong tổ hợp đạt, nhiều fault khớp nhất (hòa 4/4), rồi ít báo động giả nhất (4 tổ hợp có 0), rồi <code>late_tolerance</code> nhỏ nhất: 75 s của (30 s, P4) thắng 120 s và 135 s của 60 s.</details>

10. Vì sao `fused-equal-q0.99` mất C6?
    <details><summary>Đáp án</summary>Một incident báo giả mở 56,8 s trước <code>fault_start</code> và các đợt của fault được gộp vào cùng incident (qua merge gap/cửa sổ tương quan). Incident mở trước fault là FP, và fault không còn incident riêng nên là FN.</details>

11. E1 sơ bộ trên validation nói gì, và bản đăng ký trước chốt E1 trên test thế nào?
    <details><summary>Đáp án</summary>Chưa thấy khác biệt: cả 4 detector 4/4, ngưỡng tĩnh không báo giả kể cả ở cao điểm, chỉ Isolation Forest có 1 báo giả; robust z và <code>fused</code> sớm hơn 15 s ở C2, C6. Trên test E1 chỉ mô tả: <code>fused</code> cạnh ngưỡng tĩnh <code>loose</code>, không kiểm định, không viết "tốt hơn/kém hơn/ngang"; đã ghi trước rằng có thể không phân biệt được.</details>

12. Vì sao tuần 17 quyết định gộp incident chỉ theo thời gian dù thiết kế muốn gộp theo đồ thị?
    <details><summary>Đáp án</summary>Để RQ2 so "có đồ thị / không đồ thị" trên cùng incident; mỗi run chỉ có một fault nên không cần tách sự cố đồng thời; đồ thị thiếu cạnh tần suất thấp có thể tách nhầm một fault (C6); config đã freeze, đổi thì phải chọn lại bước 2a.</details>
