# Tuần 16: phát hiện bất thường, gom thành sự cố và chọn cấu hình phát hiện (E1)

> **File này giải thích gì:** cách hệ thống tự nhận ra "có service đang ốm" và mở một hồ sơ sự cố có giờ phát hiện. Phần này gồm bốn detector (bộ phát hiện bất thường), luật mở và đóng sự cố, bộ chấm, và cách chọn cấu hình trên validation. Đây là phần **học máy** của đề tài, nên file nói rõ phần nào học, học từ đâu, và vì sao không học có nhãn. Cuối file có kết quả trên 22 run test.
>
> **Nguồn gốc (canonical):**
>
> - [`../plan/weekly/week-16_2026-11-15_to_2026-11-21/weekly-overview.md`](../plan/weekly/week-16_2026-11-15_to_2026-11-21/weekly-overview.md) và các card task-01 → task-06; [`../plan/weekly/week-17_2026-11-22_to_2026-11-28/weekly-overview.md`](../plan/weekly/week-17_2026-11-22_to_2026-11-28/weekly-overview.md) mục "Quyết định đã chốt"
> - [`../architecture/detection-validation-report-v1.md`](../architecture/detection-validation-report-v1.md) (báo cáo chọn cấu hình, nguồn chính của số validation); [`../architecture/final-test-detection-report-v1.md`](../architecture/final-test-detection-report-v1.md) (kết quả test)
> - [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md) mục 6.1.2, 6.1.3, 17; [`../architecture/telemetry-data-dictionary-v2.md`](../architecture/telemetry-data-dictionary-v2.md) mục 9.7; [`../architecture/analysis-anomaly-rca-blueprint-v1.md`](../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 9, 10.3
> - Config: [`detection-candidates-v2.json`](../../../aiops-platform/training/configs/detection-candidates-v2.json), [`detector-e1-v1.json`](../../../aiops-platform/training/configs/detector-e1-v1.json), [`incident-e1-v1.json`](../../../aiops-platform/training/configs/incident-e1-v1.json), [`detection-evaluation-v1.json`](../../../aiops-platform/training/configs/detection-evaluation-v1.json)
> - Code: [`anomaly/`](../../../aiops-platform/training/src/aiops_training/anomaly/) (`signals.py`, `detectors.py`, `iforest.py`), [`features/baseline.py`](../../../aiops-platform/training/src/aiops_training/features/baseline.py), [`incident/lifecycle.py`](../../../aiops-platform/training/src/aiops_training/incident/lifecycle.py), `evaluation/detection/`, `evaluation/detector_selection/`; [`README.md`](../../../aiops-platform/training/README.md) của `training/`
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái:** số validation chốt ngày 25/11/2026, số test công bố ngày 07/12/2026. Soát lại 28/12/2026. Tuần canonical là 15–21/11/2026; cả 6 task làm bù và merge trong ngày 25/11/2026 (hồ sơ ở mục 1).

Đọc trước: [`02-basic-concepts.md`](02-basic-concepts.md) nhóm 8 (trung vị, robust z, Isolation Forest, precision/recall); [`08-ai-rca-design.md`](08-ai-rca-design.md) mục 2.4, 2.5 (thiết kế detector và incident); [`13-week-14-15-faults-runner-pilot-dataset.md`](13-week-14-15-faults-runner-pilot-dataset.md) (feature, dataset v0, bốn case); [`12-week-13-15-semi-real-workload.md`](12-week-13-15-semi-real-workload.md) (tải `normal-mixed`, `healthy-spike`).

---

## 0. Đọc nhanh trong một phút

Tới hết tuần 15, đồ án đã có telemetry (metric, trace, log), dataset v0 và bảng feature, tức bảng số tóm tắt theo từng khoảng thời gian. Tuần 16 làm phần **canh gác**. Nó nhìn bảng feature, hỏi "lúc này service này có đang ốm không?", rồi gom các lần "ốm" thành **sự cố** (incident) có giờ phát hiện.

Hãy hình dung một bệnh viện. Cứ 15 giây, y tá đo 11 chỉ số của từng bệnh nhân (service). Có bốn cách đọc chỉ số:

1. **Ngưỡng tĩnh:** "sốt trên 39 độ thì báo", như kỹ sư vận hành tự đặt cảnh báo.
2. **Robust z:** so với **mức thường của chính bệnh nhân đó** lúc khỏe; lệch quá 5 lần độ dao động thường thì báo.
3. **Isolation Forest:** một mô hình học máy nhìn cả 11 chỉ số cùng lúc và hỏi "tổ hợp này có lạ so với lúc khỏe không?".
4. **`fused`:** tính độ lệch riêng cho ba nguồn metric, trace, log rồi lấy trung bình thành một điểm.

Một lần đo cao chưa đủ. Phải cao **4 lần đo liên tiếp** mới mở hồ sơ, và các bệnh nhân cùng ốm một lúc được gom vào một hồ sơ.

```text
feature cửa sổ 30 s ─► z theo baseline khỏe ─► 4 detector ─► máy trạng thái incident ─► hồ sơ incident
 (task-02)              (học từ 4 run train)    (task-01)     (task-03)                      │
                                                                                             ▼
 khai báo trước v2 (task-05) ─► chấm trên validation, chỉ chỗ này đọc đáp án (task-04) ─► chọn, freeze (task-06)
                                                                                 detector-e1.v1, incident-e1.v1
```

**Các từ dùng suốt file:**

| Từ | Nghĩa trong file này |
| --- | --- |
| Ô (cửa sổ, window) | Một đoạn 30 giây dữ liệu; cứ 15 giây có một ô mới |
| Run khỏe / run lỗi (fault run) | Một lần chạy hệ thống không có / có bơm một lỗi |
| Train, validation, test | Dữ liệu để học, để chọn cấu hình, để thi thật; không trùng nhau |
| C2, C3, C4, C6 | Bốn case lỗi: DB của `course` chậm; nhà cung cấp LLM chậm; kho MinIO của `media` chậm; `identity` bị dừng |
| p95 | Mức mà 95% số lần đo nằm dưới, tức "mức của 5% chậm nhất" |
| Incident | Hồ sơ một sự cố: bắt đầu, phát hiện, hồi phục lúc nào, service nào bị |
| Báo động giả | Incident mở khi không có lỗi nào đang được bơm |
| Freeze | Khóa cấu hình trước khi thi; sau đó không sửa |

**Kết quả chọn:** cửa sổ **30 s**, **4** ô liên tiếp, robust z ngưỡng **5**, ngưỡng tĩnh bộ **`loose`**, Isolation Forest ngưỡng **0,780**, `fused` trọng số bằng nhau ngưỡng **1,769**.

**Kết quả đo:** trên validation cả 4 detector bắt được 4/4 run lỗi, chỉ Isolation Forest có 1 báo động giả. Trên test cả 4 bắt được 16/16 run lỗi và không báo giả lần nào trên 6 run khỏe. Như vậy số đo **không phân biệt được** học máy với ngưỡng tĩnh ở báo động giả. E1 (thí nghiệm về phát hiện) đã đăng ký trước là **chỉ mô tả**, nên không viết detector nào "tốt hơn".

---

## 1. Tuần 16 trong thực tế: ai làm, làm theo thứ tự nào

Cả 6 task do Bách làm trong giai đoạn tự bắt kịp. Mỗi task được review bằng agent riêng 2–4 vòng, CI GitHub đạt, rồi Bách tự merge. Plan v0.4 từng chia đôi (Bách làm detector và incident, Đức làm bộ chấm và ngưỡng tĩnh); thực tế Bách làm cả hai phần.

| Task | Việc | PR | Merge commit |
| --- | --- | --- | --- |
| task-01 | Bốn detector, `AnomalyRecord` | #105 | `fa3cee0` |
| task-02 | Feature và baseline cửa sổ 30 s | #104 | `4244401` |
| task-03 | Máy trạng thái incident, incident record | #106 | `a680a1a` |
| task-04 | Bộ chấm phát hiện (harness) | #107 | `e5289f9` |
| task-05 | Khai báo `detection-candidates.v2` | #103 | `f57c322` |
| task-06 | Chọn trên validation, E1 sơ bộ, phân tích lỗi | #110 | `886d394` |
| (tuần 17) | Ghi hai quyết định về detector và gộp incident | #114 | `a5b0e7c` |

**Thứ tự thật khác số task:** task-02, task-01, task-03, task-04, task-05, task-06. Task-05 là bản khai báo "sẽ thử những gì và chọn theo luật nào". Nó merge sau nhóm code vì mô tả luật mà code đã cài, nhưng phải có trên `main` **trước lần chấm validation đầu tiên**. Sổ ghi (ledger) của task-06 chứng minh điều này: bản khai báo merge lúc 07:32 UTC ngày 25/11/2026, lần chấm đầu bắt đầu lúc 08:19:27 UTC, trên commit `175e1cf` có chứa `f57c322`.

Tuần 16 chỉ còn Gate R điều kiện 5 (Bách tự dựng stack và giải thích) mở như ngoại lệ từ tuần 13.

---

## 2. Phần "học máy" nằm ở đâu

Hội đồng gần như chắc chắn hỏi câu này. Trả lời ngắn: học máy ở đây là **học không giám sát**. Máy chỉ được xem dữ liệu lúc hệ thống **khỏe** và học "bình thường trông thế nào". Khi chạy, cái gì khác xa bình thường thì bị coi là bất thường. Máy **không bao giờ** được xem "lỗi trông thế nào". Phần xếp hạng nguyên nhân (tuần 17–18) không học, xem [`08`](08-ai-rca-design.md) mục 3. Khái niệm nền ở [`02`](02-basic-concepts.md) mục 8.3.

Giống dạy một bảo vệ nhận ra người lạ: cho người đó xem mặt nhân viên công ty suốt một tháng, không đưa ảnh "kẻ trộm". Bảo vệ chỉ cần biết ai **không phải** nhân viên.

| Thành phần | Học hay chọn | Từ đâu |
| --- | --- | --- |
| Mức thường và độ dao động thường (baseline healthy) | Học, bằng thống kê | 4 run train khỏe |
| Isolation Forest, mỗi service một model | **Học máy không giám sát** | 676 ô mỗi service của 4 run train khỏe |
| Ngưỡng của Isolation Forest và `fused` | Tính từ phân bố điểm lúc khỏe | 4 run train khỏe |
| Độ dài ô, số ô liên tiếp, ngưỡng z, bộ ngưỡng tĩnh, trọng số | **Chọn** trong danh sách khai báo trước | 6 run validation |
| Số cây, cỡ mẫu, seed của Isolation Forest | Cố định, không chọn | Lý do ghi trong bản khai báo |

"Baseline healthy" là bảng mức thường của từng tín hiệu. Đừng nhầm với "baseline" theo nghĩa phương pháp đối chứng ở file [`15`](15-week-17-graph-and-rca-baselines.md).

**Vì sao không học có nhãn**, tức không dạy máy bằng các run lỗi kèm đáp án? Trước hết, tập train không có run lỗi nào: dataset v0 chỉ cho 4 run khỏe vào train. Quy chế cũng không cho lấy run lỗi của validation hay test làm dữ liệu học (protocol mục 5.3). Kể cả được phép thì dữ liệu vẫn quá ít. Cả đồ án có 4 loại lỗi, nên mô hình dễ học thuộc kiểu "thấy cạnh token lỗi thì là C6" chứ không học được quy luật. Đổi lại, cách không giám sát về nguyên tắc vẫn báo được kiểu lỗi chưa từng thấy, vì nó chỉ cần biết "bình thường".

Câu nói gọn trước hội đồng: "Phát hiện bất thường dùng học máy không giám sát (Isolation Forest) và thống kê bền với giá trị lạ, học từ dữ liệu vận hành khỏe; tham số chọn trên tập validation tách biệt, trong một tập ứng viên khai báo trước."

---

## 3. Mười một tín hiệu triệu chứng (`signals.v1`) và vì sao bỏ tín hiệu tải

Cả bốn detector nhìn **cùng 11 tín hiệu**, để khi so chúng với nhau chỉ có detector khác, dữ liệu giống. Bảng feature có nhiều cột hơn, nhưng detector cố ý bỏ các cột đo **tải**.

| # | Tín hiệu | Bảng | Nghĩa đời thường | Kênh | Hướng xấu |
| --- | --- | --- | --- | --- | --- |
| 1 | `error_rate` | service | Tỉ lệ request trả lỗi | metric | tăng |
| 2 | `latency_p95` | service | Thời gian trả lời, p95 | metric | tăng |
| 3 | `downstream_latency_p95` | service | Thời gian chờ các service, DB mà nó gọi, p95 | metric | tăng |
| 4 | `trace_error_rate` | service | Tỉ lệ span lỗi trong trace | trace | tăng |
| 5 | `log_error_rate` | service | Số dòng log lỗi mỗi giây | log | tăng |
| 6 | `error_ratio` | cạnh | Tỉ lệ lời gọi A → B bị lỗi | metric | tăng |
| 7 | `timeout_ratio` | cạnh | Tỉ lệ lời gọi A → B quá hạn | metric | tăng |
| 8 | `duration_p95` | cạnh | Độ chậm của lời gọi A → B, p95 | metric | tăng |
| 9 | `messages_ready` | hàng đợi | Thư đang chờ trong hộp | metric | tăng |
| 10 | `messages_unacked` | hàng đợi | Thư đã lấy ra nhưng chưa xử lý xong | metric | tăng |
| 11 | `consumers` | hàng đợi | Số worker đang nhận thư | metric | **giảm** |

"Cạnh" là một đường gọi từ service này sang service khác hoặc sang hạ tầng. "Kênh" là nguồn dữ liệu của tín hiệu. Chín tín hiệu thuộc kênh metric, còn trace và log mỗi kênh có một; điều này quan trọng khi đọc `fused` ở mục 4.4.

**Vì sao bỏ tín hiệu tải** (`request_rate`, `call_count`, CPU, bộ nhớ)? Vì tải tăng lúc cao điểm trước hạn nộp quiz là **hợp lệ**, không phải bệnh. Bài nộp bị lỗi, bị chậm hay ứ trong hàng đợi mới là triệu chứng. Đưa tải vào thì detector dễ báo động mỗi lần đông người, đúng thứ E1 muốn đo. Các cột p50, p99, trung bình cũng bị bỏ vì trùng thông tin với p95.

Bốn luật dùng chung:

- **Trace chỉ dùng tỉ lệ, không dùng số đếm.** Trace có thể bị lấy mẫu: run validation `healthy-spike` chỉ giữ 52,5% trace. Số span giảm một nửa khi đó không có nghĩa là hệ thống ốm.
- **Quy tín hiệu về một service.** Tín hiệu của cạnh tính cho **bên gọi**, vì bên gọi là nơi đo được lời gọi chậm hay lỗi. Tín hiệu hàng đợi tính cho **worker tiêu thụ**. `consumers` bỏ qua hàng đợi dead-letter (nơi chứa thư hỏng), vì loại này không có worker nhận theo thiết kế.
- **Im lặng luôn là bất thường.** `telemetry_silent` nghĩa là tiến trình ngừng phát nhịp tim, như `identity` bị dừng ở C6. Cả bốn detector đều báo, không cần tính z.
- **"Không có số" khác "bình thường".** Service không có giá trị triệu chứng nào trong ô thì cờ `flagged` để rỗng, nghĩa là "không biết".

Luật "cạnh tính cho bên gọi" có một hệ quả lớn. Ở C3, `ai-worker` là tiến trình gọi nhà cung cấp LLM, nên độ chậm của nhà cung cấp hiện ở `ai-worker`, không ở `ai`. Đây là gốc của việc các baseline RCA cùng trượt C3 (file [`15`](15-week-17-graph-and-rca-baselines.md) mục 4).

---

## 4. Bốn detector, giải thích cho người không học thống kê

Mọi detector chấm từng cặp **(ô, service)** và trả cùng một dạng kết quả: điểm, cờ vượt ngưỡng, và **khóa bằng chứng**. Khóa bằng chứng là tên của tín hiệu làm nó vượt, dạng `<bảng>.<cột>@<thực thể>`. Ví dụ `edge.duration_p95@ai-worker|ai-llm-provider` là "độ chậm p95 của lời gọi từ `ai-worker` tới nhà cung cấp LLM".

**Một ví dụ dùng cho cả bốn detector.** Đây là số thật của service `course` trong run C2 của validation. Lỗi được bật lúc 18:50:38,657 UTC (`fault_start`). Các ô kết thúc ngay trước và sau lúc đó:

| Ô kết thúc | `latency_p95` của `course` | Ngưỡng tĩnh | Robust z | `fused` | Isolation Forest |
| --- | --- | --- | --- | --- | --- |
| 18:50:30 (trước lỗi) | không quá 0,022 s | 0,011 | 0,25 | 0,08 | 0,445 |
| 18:50:45 | 0,122 s | 0,061 | **10,25** | **3,42** | 0,746 |
| 18:51:00 | 2,012 s | **1,006** | **199,3** | **66,4** | 0,746 |
| 18:51:15 | 2,228 s | **1,114** | **220,8** | **73,6** | 0,746 |
| 18:51:30 | 2,223 s | **1,111** | **220,3** | **73,4** | 0,746 |
| *Vượt khi điểm lớn hơn* | | *1* | *5* | *1,769* | *0,780* |

Số in đậm là vượt ngưỡng. Bảng này đã cho thấy ba điều. Robust z và `fused` báo sớm hơn ngưỡng tĩnh một ô. Ngưỡng tĩnh chỉ vượt vạch 2 s có 12 mili giây ở ô đầu tiên. Isolation Forest đứng yên ở 0,746 dù độ trễ tăng gần 20 lần, nên không báo `course` lần nào. Các mục dưới giải thích từng cột.

### 4.1. Ngưỡng tĩnh (`static`, Baseline A)

**Ý tưởng trong một câu:** chỉ số vượt một vạch cố định thì báo, không cần biết ngày thường nó là bao nhiêu.

**Đầu vào:** giá trị thô của tín hiệu. Không học gì từ dữ liệu.

**Các bước:** chia giá trị cho ngưỡng của nó, rồi lấy tỉ số lớn nhất trong các tín hiệu của service. Riêng `consumers` xấu khi giảm, nên lấy ngưỡng chia giá trị; mất hết consumer thì điểm là vô cùng. Điểm lớn hơn 1 là vượt.

**Ví dụ:** ô 18:51:00 ở bảng trên có p95 = 2,012 s, ngưỡng 2 s, điểm 2,012 / 2 = 1,006 > 1, vượt. Ô trước đó 0,122 / 2 = 0,061, chưa vượt, dù 0,122 s đã gấp 6 lần mức thường 0,020 s của `course`.

**Ba bộ ứng viên:**

| Bộ | Tỉ lệ lỗi | Latency p95 | `messages_ready` | `messages_unacked` | `consumers` |
| --- | --- | --- | --- | --- | --- |
| **`loose` (chọn)** | 10% | 2 s | 200 | 100 | < 1 |
| `medium` | 5% | 1 s | 100 | 50 | < 1 |
| `strict` | 1% | 0,5 s | 50 | 20 | < 1 |

Tỉ lệ lỗi áp cho service, trace, cạnh và timeout; latency áp cho service, downstream và cạnh. Không đặt ngưỡng cho `log_error_rate`, vì đơn vị là dòng/giây nên phụ thuộc tải.

**Điểm yếu:** một vạch chung cho mọi service. p95 ngày thường của `course` là 20 ms. Chậm lên 1 giây là gấp 50 lần mà bộ `loose` vẫn im. Ngưỡng tĩnh là **đối chứng** của E1: nó mô phỏng cảnh báo mà kỹ sư vận hành tự đặt.

### 4.2. Robust z-score (`robust_z`, Baseline C)

**Ý tưởng trong một câu:** đo xem giá trị lệch khỏi mức thường **của chính nó** gấp bao nhiêu lần độ dao động thường. Khái niệm nền ở [`02`](02-basic-concepts.md) mục 8.2.

**Đầu vào:** giá trị của tín hiệu và baseline healthy (`baselines/dataset-v0-w30.json`), gồm trung vị và thang đo của từng cặp (thực thể, cột), chỉ học từ 4 run train khỏe.

**Các bước:**

1. `z = (giá trị − trung vị) / thang đo`. Tín hiệu "giảm là xấu" thì đổi dấu.
2. Điểm của service là **z lớn nhất** trên mọi tín hiệu của nó, gồm cả các cạnh nó gọi và hàng đợi nó tiêu thụ.
3. Vượt khi điểm > **5** (chọn trong {3, 4, 5}).

**Ví dụ:** `latency_p95` của `course` lúc khỏe có trung vị 0,0200 s, thang đo 0,01 s. Ô 18:50:45 đo được 0,1225 s, nên z = (0,1225 − 0,0200) / 0,01 ≈ 10,25 > 5, vượt.

**"Robust" nghĩa là gì?** Là bền với giá trị lạ. Một request lạc 5.000 ms giữa các request 100 ms kéo trung bình lên rất cao, nhưng trung vị gần như không đổi. Vì vậy mức thường dùng trung vị, và độ dao động dùng MAD: trung vị của khoảng cách từ mỗi giá trị tới trung vị ([`02`](02-basic-concepts.md) mục 8.1).

**Thang đo tính thế nào** (`features/baseline.py`, luật `mad|meanad|unit_floor.v2`):

1. Thang đo = 1,4826 × MAD.
2. MAD bằng 0 thì dùng 1,2533 × MeanAD, tức trung bình của các khoảng cách đó.
3. Cả hai bằng 0 (tín hiệu không hề đổi lúc khỏe) thì dùng **sàn theo đơn vị**.
4. Trong mọi trường hợp, thang đo **không được nhỏ hơn sàn theo đơn vị** (thêm ở v2).

Sàn theo đơn vị là thay đổi nhỏ nhất đáng coi là có nghĩa: tỉ lệ 0,01; thời gian 0,01 s; request/s và dòng log/s 0,05; số lời gọi, số message 1; consumer 0,2; CPU 0,01; bộ nhớ 1 MiB.

Tính tay cho `course`: MAD = 0,00175 s, nên 1,4826 × MAD ≈ 0,0026 s. Số này nhỏ hơn sàn 0,01 s, nên thang đo là 0,01 s. Vậy z > 5 nghĩa là p95 vượt 0,0200 + 5 × 0,01 = **70 ms**. So với vạch 2 s của ngưỡng tĩnh thì nhạy hơn nhiều.

**Vì sao phải có bậc 4?** Khi review task-01, một tín hiệu có MAD chỉ là **sai số làm tròn của máy tính**: 8,7e-19 giây ở `media-worker.downstream_latency_p95`. Chia cho số bé như vậy, một dao động vô hại cũng thành z cỡ 1e15 **trên chính run khỏe**. Sàn đơn vị chặn chuyện đó.

Blueprint viết công thức là `0,6745 × (x − trung vị) / MAD`. Hai cách là một, vì 1 / 1,4826 ≈ 0,6745; code chỉ thêm bậc 2–4.

**Điểm yếu:** lấy z lớn nhất nên một tín hiệu nhiễu là đủ để vượt. Các báo động giả gặp ở ngưỡng z thấp đều kiểu này: lúc vắng khách, vài request chậm đủ làm p95 nhảy (mục 10.3).

Robust z còn có một vai trò riêng: nó là detector **dùng để chọn** độ dài ô, số ô liên tiếp và tham số incident cho cả bốn detector (mục 9).

### 4.3. Isolation Forest (`iforest`, Model D, phần học máy)

**Ý tưởng trong một câu:** cắt dữ liệu ngẫu nhiên nhiều lần; điểm lạ nằm lẻ loi nên chỉ vài nhát là bị tách riêng, điểm bình thường nằm giữa đám đông nên cần nhiều nhát (Liu, Ting, Zhou 2008). Giống trò đoán người trong lớp bằng câu hỏi có/không: người cao 2 mét chỉ cần một hai câu là đoán ra.

**Đầu vào:** một vector **11 chiều** cho mỗi (ô, service), theo đúng thứ tự 11 tín hiệu ở mục 3. Mỗi chiều là z lớn nhất của tín hiệu đó trên bản thân service, các cạnh nó gọi và hàng đợi nó tiêu thụ. Chiều không có dữ liệu thì điền 0, nghĩa là "không có bằng chứng bất thường".

**Các bước:**

1. Mỗi service có một model riêng, fit trên 676 ô sau warm-up của 4 run train khỏe.
2. Mỗi model là 200 cây; mỗi cây xem tối đa 256 ô và cắt ngẫu nhiên. Seed 20260819 cố định, nên fit lại cho đúng model cũ (sha256 `7df97006…`).
3. Điểm nằm trong (0, 1]; càng ít nhát cắt thì điểm càng cao.
4. Vượt khi điểm > **0,780**, là phân vị 99,5% của điểm lúc khỏe (mục 4.5).

**Ví dụ:** ở C2, `gateway` đạt 0,788 > 0,780 từ ô 18:51:00 nên vượt. `course` chỉ đạt 0,746 nên không vượt, dù chính nó là nguyên nhân.

**Điểm yếu, rất đáng nhớ:** Isolation Forest **không đo được "lạ tới mức nào"**. Ở bảng ví dụ, `course` có z = 10 và z = 220 cùng nhận 0,746. Cây chỉ cắt trong khoảng giá trị đã thấy lúc học, nên mọi giá trị nằm ngoài khoảng đó đi cùng một đường. Mỗi service vì vậy có một **trần điểm**, và trần của `course` thấp hơn ngưỡng (mục 9.4). Chiều ngược lại cũng xảy ra: `scheduler-worker` trên run khỏe nhận 0,842 trong khi z lớn nhất chỉ 0,28 (mục 10.3).

Hai chi tiết hay bị hỏi. Số cây, cỡ mẫu và seed **không** được tinh chỉnh, vì 6 run validation không đủ để chọn thêm chiều nào. Worker không nhận HTTP nên các chiều HTTP luôn bằng 0; cây không cắt được chiều hằng, nên model của worker thực chất chỉ dùng các chiều còn lại.

### 4.4. Điểm hợp nhất đa nguồn (`fused`, "điểm của engine")

**Ý tưởng trong một câu:** cho ba nguồn metric, trace, log mỗi nguồn một lá phiếu có điểm, rồi lấy trung bình.

**Đầu vào:** z của 11 tín hiệu, như robust z.

**Các bước:**

1. Chia tín hiệu theo kênh: metric (M), trace (T), log (L).
2. Điểm mỗi kênh = z lớn nhất trong kênh; z âm thì tính là 0.
3. Kênh **không có giá trị nào** trong ô thì bỏ ra. Kênh có giá trị nhưng bình thường vẫn được tính, với điểm 0 hoặc gần 0.
4. Điểm gộp = trung bình có trọng số của các kênh còn lại. Trọng số đã chọn là bằng nhau.
5. Vượt khi điểm gộp > **1,769**, là phân vị 99,9% của điểm lúc khỏe.

**Ba ví dụ thật từ validation:**

| Ô | M | T | L | `fused` |
| --- | --- | --- | --- | --- |
| C2, `course`, 18:50:45 | 10,25 | 0 | 0 | (10,25 + 0 + 0) / 3 = **3,42** |
| C6, `gateway`, 21:56:45 | 0,34 | 3,07 | 5,33 | (0,34 + 3,07 + 5,33) / 3 = **2,91** |
| C3, `ai-worker`, 20:02:30 | 999,5 | không có | 0 | (999,5 + 0) / 2 = **499,8** |

Dòng C6 cho thấy lợi ích của việc gộp. Metric còn bình thường, z của trace mới 3, nhưng cộng thêm log lỗi thì đủ vượt. Dòng C3 cho thấy cách bỏ kênh: `ai-worker` chỉ có 4 span trong ô, dưới mức tối thiểu 5 span để tính tỉ lệ lỗi, nên kênh trace không có giá trị. Kênh log thì vẫn có giá trị 0 (không có dòng lỗi), nên vẫn nằm trong mẫu số.

**Điểm yếu:** lấy trung bình làm loãng tín hiệu đơn độc. Nếu chỉ một kênh lệch, kênh đó phải có z > 5,31 khi đủ ba kênh (1,769 × 3), và > 3,54 khi còn hai kênh. Lệch lớn như C2, C3 thì không sao, lệch nhẹ ở đúng một kênh thì có thể bị bỏ qua.

### 4.5. Ngưỡng theo phân vị (cho Isolation Forest và `fused`)

Điểm của hai detector này không có đơn vị dễ hiểu như "10% lỗi". Vì vậy ngưỡng được đặt bằng câu hỏi: "lúc khỏe, 99,5% (hoặc 99,9%) số điểm nằm dưới mức nào?". Mức đó gọi là phân vị q.

Cách tính: lấy điểm của mọi cặp (ô, service) trên 4 run train khỏe, bỏ warm-up, ô im lặng và ô không có điểm. Còn lại **7.436 điểm** (676 ô × 11 service), gộp chung mọi service rồi lấy phân vị.

| Điểm | q 99% | q 99,5% | q 99,9% |
| --- | --- | --- | --- |
| Isolation Forest | 0,744 | **0,780** (chọn) | 0,842 |
| `fused`, trọng số bằng nhau | 0,772 | 1,375 | **1,769** (chọn) |
| `fused`, trọng số 0,4 / 0,4 / 0,2 | 0,936 | 1,650 | 2,123 |

Không dùng q 100% (điểm lớn nhất) vì nó do đúng một ô quyết định. Chi tiết "gộp chung mọi service" về sau gây ra phát hiện quan trọng nhất của tuần, ở mục 9.4.

### 4.6. So sánh nhanh

| | Ngưỡng tĩnh | Robust z | Isolation Forest | `fused` |
| --- | --- | --- | --- | --- |
| Nhìn vào | Số thô | z từng tín hiệu | Vector z 11 chiều | z gộp theo kênh |
| Học từ run khỏe | Không | Trung vị, thang đo | Rừng cây, ngưỡng | Trung vị, thang đo, ngưỡng |
| Khóa bằng chứng | Tín hiệu vượt vạch riêng | Tín hiệu có z > 5 | Mọi tín hiệu z > 0 | Mọi tín hiệu z > 0 của kênh góp điểm |
| Đã freeze | Bộ `loose` | 5 | 0,780 | 1/3 mỗi kênh, 1,769 |

Không làm: z-score thường (robust z thay thế), change-point (mức Target), học sâu (mức Stretch), chạy thử E1 trên tải mức 1 (không bắt buộc).

### 4.7. Vì sao chọn `fused` cho RCA

Mọi phương pháp tìm nguyên nhân ở tuần 17–20 đều chạy trên incident do `fused` mở. Nó được chọn **theo thiết kế, từ trước khi có kết quả**, không phải vì thắng ở phần phát hiện.

Lý do thứ nhất: blueprint đặt điểm hợp nhất đa nguồn làm điểm bất thường của engine, vì engine cần bằng chứng từ cả metric, trace và log. Lý do thứ hai: protocol mục 15.2.1 yêu cầu mọi baseline RCA chạy trên cùng incident với engine, nên cả hai bên phải dùng chung một detector. Bản khai báo `rca-candidates.v1` ghi rõ điều này.

Khi bảo vệ, đừng nói "`fused` bắt lỗi giỏi hơn". Số đo không cho phép: `fused` và robust z có độ trễ trùng nhau ở cả 16 run lỗi của test, và cả bốn detector đều bắt 16/16. Thay `fused` bằng robust z (biến thể `e5-detector-robust-z` của thí nghiệm E5) cũng không làm đổi kết quả Top-1 của engine ở run nào.

---

## 5. Cửa sổ 30 s (task-02)

Trước tuần 16, feature chỉ có ô 60 s. Task-02 thêm ô 30 s để thử xem ô ngắn có phát hiện gọn hơn không, mà **không đổi** kết quả 60 s đã dùng.

**Ô và bước.** Mỗi ô tóm tắt 30 giây gần nhất, và cứ 15 giây lại chụp một ô mới. Vì bước nhỏ hơn độ dài, các ô **chồng nhau**: một sự kiện chớp nhoáng rơi vào 30 / 15 = 2 ô liên tiếp. Bước 15 s cố định, bằng 3 mẫu metric 5 s. Bước nhỏ hơn không giúp gì nhiều, vì metric của một ô phải đợi 10 s mới đủ.

**Vì sao thử 30 s, không ngắn hơn, không dài hơn** (protocol mục 6.1.2)?

- 30 s là ô ngắn nhất còn gồm hai bước. Ở pilot, C2 và C6 lộ triệu chứng sau 10–20 s. Triệu chứng 15 giây chiếm một nửa ô 30 s nhưng chỉ một phần tư ô 60 s, nên ô ngắn ít bị pha loãng hơn.
- 15 s thì phần lớn ô sẽ trống. C3 chỉ có 11–15 lời gọi nhà cung cấp LLM trong cả đoạn lỗi 600 s của pilot; C4 có 27–42 lượt upload.
- Trên 60 s không giúp C3. C3 chậm lộ (275–305 s ở pilot) vì phải chờ có job AI, không phải vì ô ngắn.

**Kết quả của task-02:**

- Feature 30 s ghi vào thư mục riêng `telemetry/features-w30/`. Độ dài ô được ghi trong manifest và trong baseline. Lệnh áp baseline **từ chối** khi hai bên lệch độ dài; trước đó, lỡ áp baseline 60 s lên feature 30 s thì không ai biết.
- Baseline cũ không bị ghi đè, vì đổi file là đổi sha256 đã ghi trong hồ sơ tuần 15. Hai baseline mới theo luật thang đo v2: `dataset-v0-w30.json` (`08ddaefb…`) và `dataset-v0-w60.json` (`9d8ffe38…`), mỗi bản 11 nhóm service, 38 cạnh, 24 hàng đợi. Ở bản 60 s, sàn đơn vị đã thay giá trị tính được ở 106 thống kê (75 từ MAD, 31 từ MeanAD).
- Bảng 60 s sinh bằng code mới giống hệt bảng cũ.
- Mỗi run có 193 ô 30 s (60 s: 191). Card từng đoán gấp đôi, nhưng sai: số ô do **bước** quyết định, mà bước không đổi.
- Mỗi run mất 61,1–74,0 s, RSS đỉnh 1.618–1.849 MB. Trên 10 run train và validation, chỉ run C6 có ô im lặng (18 ô).

Việc **chốt** 30 s là kết quả của bước 1 trên validation (mục 9.2), không phải của task-02.

---

## 6. Máy trạng thái incident (task-03)

Một ô điểm cao chưa đủ để gọi là sự cố. Phần này biến chuỗi cờ của **bất kỳ** detector nào thành incident. Nó chỉ theo config, **không đọc đáp án**. Nhờ dùng chung một bộ luật, khi so bốn detector thì chỉ detector khác nhau.

### 6.1. Các trạng thái (theo từng service)

```text
NORMAL ──vượt──► SUSPECTED ──chuỗi đủ 4 ô──► OPEN ──ô không vượt──► RECOVERING ──3 ô sạch liên tiếp──► RESOLVED
   ▲                │ mọi chuỗi đứt                ▲                     │ vượt lại
   └────────────────┘                              └─────────────────────┘
```

Theo hình ảnh bệnh viện: SUSPECTED là "theo dõi"; OPEN là "nhập viện"; RECOVERING là "đang hồi phục, chưa cho về"; RESOLVED là "xuất viện". Một lần từ OPEN tới RESOLVED của một service gọi là một **đợt** (episode).

### 6.2. Luật mở: persistence đếm theo **khóa bằng chứng**

**Persistence** là số ô vượt liên tiếp cần có để mở sự cố, ở đây là 4. Điểm khác thường là hệ thống không đếm theo service, mà đếm riêng cho từng khóa bằng chứng:

- Ô vượt thì cộng 1 vào chuỗi của mỗi khóa trong bằng chứng của ô đó.
- Một khóa **đứt chuỗi** khi có ô **đo được** khóa đó mà nó bình thường.
- Ô **không đo được** khóa (ví dụ không có lời gọi nào trên cạnh) thì **bỏ qua**: không cộng, không đứt.
- Hai khóa khác nhau không cộng dồn: 3 ô vượt do cạnh rồi 2 ô vượt do log là hai chuỗi dài 3 và 2, không phải 5.
- Hai ô vượt của cùng khóa cách nhau quá **120 s** (`max_chain_gap_seconds`) thì đếm lại từ đầu, để hai sự kiện lẻ cách xa không ghép thành một chuỗi.

**Vì sao đếm theo khóa?** Vì C3. `log_error_rate` có giá trị ở **mọi** ô của **mọi** service. Nếu đếm theo service, thì giữa hai lời gọi LLM thưa thớt luôn có những ô chỉ có log bình thường, và các ô đó làm đứt chuỗi. Đếm theo khóa thì ô không có lời gọi LLM không nói gì về cạnh LLM, nên không xóa manh mối đang theo dõi. Giống thám tử theo từng manh mối: manh mối "dấu giày" không mất đi chỉ vì hôm nay không ai đi qua. Luật này đổi từ "theo service" sau khi review task-01.

**Luật đóng** đơn giản hơn: 3 ô có dữ liệu liên tiếp không vượt, tính theo service. Nó không đòi thấy lại đúng khóa đã mở. Nếu đòi, một cạnh chỉ xuất hiện lúc lỗi sẽ giữ hồ sơ mở mãi.

### 6.3. Các mốc thời gian

| Mốc | Cách tính | Ý nghĩa |
| --- | --- | --- |
| `detected_at` | Cuối ô hoàn tất chuỗi **+ 10 s** | Lúc hệ thống "biết" có sự cố |
| `estimated_start_time` | Cuối ô vượt đầu tiên của chuỗi **− 15 s** | Ước lượng lúc triệu chứng bắt đầu |
| `resolved_at` | Cuối ô hoàn tất hồi phục **+ 10 s** | Rỗng nếu hết run chưa hồi phục |

Cộng 10 s vì metric của một ô phải đợi 10 s mới thu đủ. Trừ 15 s vì dữ liệu mới của một ô nằm ở bước 15 giây cuối của nó; nếu ô trước còn bình thường thì triệu chứng phải bắt đầu trong bước đó.

Incident gồm nhiều đợt của nhiều service thì lấy `estimated_start_time` **sớm nhất** trong các đợt. Phần RCA (file [`15`](15-week-17-graph-and-rca-baselines.md)) gọi mốc này là **onset**, và chỉ xét các đợt đã mở tính tới `detected_at`, vì lúc phân tích thật thì chưa biết các đợt mở sau.

### 6.4. Luật gộp thành incident (chỉ theo thời gian)

Một lỗi thường làm nhiều service ốm theo. Vì vậy các đợt được gộp thành một incident theo thời gian. Xét các đợt theo giờ mở, một đợt **nhập vào incident đang có** nếu thỏa một trong ba điều:

1. incident đó còn mở;
2. đợt mở không muộn hơn lúc incident hồi phục + 300 s (`merge_gap_seconds`);
3. đợt mở trong 300 s kể từ `detected_at` của incident (`correlation_window_seconds`).

Không thỏa điều nào thì mở incident mới.

Luật này có một mặt trái. Nếu một báo động giả mở ngay **trước** khi lỗi được bật, các đợt của lỗi thật bị gom luôn vào incident đó. Bộ chấm sẽ tính incident này là báo giả, còn lỗi thật là bị bỏ sót. Module incident không tự tách được, vì nó không được biết giờ bật lỗi. Chuyện này đã xảy ra với một cấu hình ứng viên (mục 9.4).

### 6.5. Tham số thật (`incident-e1.v1`, đã freeze)

| Tham số | Giá trị | Từ đâu |
| --- | --- | --- |
| `window_seconds` | 30 | Chọn ở bước 1 |
| `persistence_windows` | 4 | Chọn ở bước 1 |
| `recovery_windows` | 3 | Luật cố định: 30 / 15 + 1 |
| `merge_gap_seconds` | 300 | Chọn ở bước 2a, do luật hòa |
| `max_chain_gap_seconds` | 120 | Chọn ở bước 2a, do luật hòa |
| `correlation_window_seconds` | 300 | Luật cố định |

- **Vì sao 4 ô?** Một sự kiện chớp nhoáng đã nằm trong 2 ô chồng nhau. Đòi 3 ô thì bất thường phải kéo dài ít nhất một bước (15 s); đòi 4 ô thì ít nhất hai bước (30 s). Bốn ô liên tiếp phủ 30 + 3 × 15 = 75 giây.
- **Vì sao 3 ô sạch?** Ba ô phủ 60 s, nên ô sạch cuối không còn chung dữ liệu với ô sạch đầu.
- **Vì sao chain gap 120 s?** Mỗi lời gọi LLM ở C3 kéo dài 30–35 s, nên 120 s chịu được khoảng trống cỡ 3–4 lời gọi.
- **Vì sao tương quan 300 s?** Ở pilot, triệu chứng của cùng một lỗi lộ cách nhau khoảng 30 s (C3), 55 s (C4) và 290 s (C2, khi có job AI gọi vào `course`). 300 s giữ được C2 nhưng **sát biên**.

### 6.6. Incident record (`incident-record.v1`)

Mỗi incident là một file JSON. Các trường chính: ba mốc thời gian ở mục 6.3, `affected_services`, triệu chứng đầu tiên, lý do mở (ví dụ "4 cửa sổ vượt liên tiếp ở X"), điểm cao nhất, danh sách đợt, dòng thời gian trỏ tới từng bằng chứng, và sha256 của detector, feature, baseline, model đã dùng.

`incident_id` là `inc-` cộng 16 ký tự đầu của một mã băm từ run, detector, nội dung config và ô mở. Không dùng id ngẫu nhiên, để chạy hai lần cùng đầu vào ra cùng id; bộ chấm cũng dùng id để phá hòa.

### 6.7. Đi hết một incident thật: C2 trên validation

Ghép các luật trên vào run C2 (detector `fused`):

1. **18:50:38,657** lỗi được bật: mọi truy vấn từ `course` tới PostgreSQL bị làm chậm. Hệ thống không biết mốc này.
2. Bốn ô kết thúc **18:50:45, 18:51:00, 18:51:15, 18:51:30** của `course` đều vượt 1,769, cùng mang khóa `edge.duration_p95@course|course-postgres`. Chuỗi của khóa đủ 4.
3. `detected_at` = 18:51:30 + 10 s = **18:51:40**. Độ trễ phát hiện = 18:51:40 − 18:50:38,657 ≈ **61 s**.
4. `estimated_start_time` = 18:50:45 − 15 s = **18:50:30**, sớm hơn giờ bật lỗi thật khoảng 9 s.
5. **18:51:55** `gateway` mở đợt của nó, vì nó gọi `course` nên cũng chậm. Incident còn mở nên đợt này được gộp vào.
6. **18:59:10** `ai-worker` mở thêm một đợt, vẫn trong cùng incident.
7. **19:01:55** incident hồi phục, dài 615 s.

Với ngưỡng tĩnh, ô 18:50:45 chưa vượt (0,122 s so với 2 s). Chuỗi bắt đầu muộn một ô, nên `detected_at` là 18:51:55 và độ trễ là 76 s.

---

## 7. Bộ chấm phát hiện (task-04)

Bộ chấm so incident với đáp án và tính điểm. Đây là **chỗ duy nhất được đọc đáp án**, tức giờ bật và tắt lỗi; detector và module incident không được biết. Precision, recall, F1 giải thích ở [`02`](02-basic-concepts.md) mục 8.4.

**Ghép incident với lỗi.** Mỗi run lỗi có một khoảng chấp nhận: từ `fault_start` tới `fault_end` + 75 s. Trong khoảng đó, incident sớm nhất là **TP** (bắt đúng). Mọi incident khác trong khoảng được chấm là **FP** (thừa). Không có incident nào trong khoảng thì lỗi đó là **FN** (bỏ sót). Trên run khỏe, mọi incident đều là FP.

75 s gọi là `late_tolerance`, tính từ độ dài ô và số ô liên tiếp: 30 + (4 − 1) × 15. Đó là thời gian ngắn nhất để một chuỗi hình thành xong. Nó **không** bù cho lỗi lan chậm; lỗi lan chậm được xử lý bằng cách cho lỗi chạy đủ lâu (C3 chạy 900 s). Báo **sớm** trước `fault_start` thì tính là FP, không được châm chước.

**FP khác "báo động giả" ở một điểm.** Incident thứ hai nằm trong khoảng chấp nhận là FP (nhãn `fp_duplicate`), nên làm giảm precision. Nhưng nó không phải báo động giả, vì lúc đó có lỗi thật. "Báo động giả/giờ" chỉ đếm incident nằm ngoài khoảng chấp nhận hoặc trên run khỏe, và chia cho thời gian không có lỗi. Phân biệt này cần khi đọc kết quả test ở mục 10.4.

| Phần còn lại | Cài đặt |
| --- | --- |
| Khoảng được chấm | Từ giây 360 (hết warm-up) tới hết tải |
| Độ trễ phát hiện | `detected_at − fault_start`, chỉ cho TP |
| Healthy-run FPR | Số run khỏe có ít nhất 1 incident / số run khỏe |
| Đoạn cao điểm | 600 s có nhiều phiên bắt đầu nhất, lấy từ **kế hoạch tải**, không từ telemetry |
| Khoảng tin cậy | Bootstrap 95%, 10.000 lần, seed 20261125, lấy mẫu lại theo run |
| Run bị loại | Ghi rõ theo 11 lý do, không loại âm thầm |
| Chặn | Test chỉ chấm được khi có `--final-test`; code chưa commit bị từ chối |

**Vì sao đo riêng đoạn cao điểm?** Vì đó là chỗ kiểm được lời góp ý của giảng viên: dữ liệu thật có cao điểm, dễ làm ngưỡng tĩnh báo nhầm. Nếu ngưỡng tĩnh báo nhầm lúc cao điểm còn detector học máy thì không, học máy có giá trị đo được.

Bộ chấm đã chạy thử trên pilot trước khi dùng thật: robust z khớp 4/4 run lỗi, 0 FP. Tầng nào chỉ có một run thì bộ chấm ghi `degenerate` và không báo khoảng tin cậy.

---

## 8. Khai báo trước `detection-candidates.v2` (task-05)

### 8.1. Khai báo trước là gì, vì sao bắt buộc

Validation chỉ có 6 run (4 lỗi, 2 khỏe). Thử đủ nhiều cấu hình thì kiểu gì cũng có một cấu hình "trúng" nhiễu của 6 run đó. Vì vậy trước khi nhìn bất kỳ kết quả nào, nhóm ghi vào một file có version **mọi** giá trị sẽ thử, **luật chọn** và **luật phá hòa**, kèm lý do lấy từ train, pilot hay tài liệu. File được commit vào `main`. Sau đó chỉ chạy và áp luật. Muốn đổi thì phải ra bản v3 và ghi rõ thứ tự thời gian. Giống nộp barem cho phòng khảo thí **trước** khi mở bài thi.

- **v1** (23/11/2026, tuần 15): danh sách độ dài ô, số ô liên tiếp và ngưỡng z; luật chọn.
- **v2** (25/11/2026): giữ danh sách và luật chọn của v1, thay hai luật tính toán, thêm các luật cố định và danh sách cho phần còn lại.

### 8.2. Vì sao v1 phải thay hai luật

Cả hai lỗi của v1 lộ ra khi review task-01, trên dữ liệu train, không phải từ validation.

| Luật | v1 | v2 |
| --- | --- | --- |
| Thang đo robust z | MAD, rồi MeanAD, rồi sàn đơn vị | Như v1, và **không bao giờ nhỏ hơn sàn** (mục 4.2) |
| Ô không có dữ liệu | Chuỗi đếm theo service | Chuỗi đếm theo **từng khóa bằng chứng** (mục 6.2) |

Danh sách ngưỡng z {3, 4, 5} được đặt khi còn dùng thang đo v1, nên phải kiểm lại sau khi đổi. Trên train với ô 60 s, 99,9% điểm robust z nằm dưới 4,88 và điểm lớn nhất là 5,79. Danh sách vẫn hợp lý nên được giữ.

**Luật cố định** là những thứ khai báo sẵn và không đem ra chọn: bộ 11 tín hiệu, cách quy về service, luật im lặng, cờ rỗng, khóa bằng chứng của từng detector, cách tính `fused`, cấu hình Isolation Forest, 3 ô hồi phục, tương quan 300 s, và phân vị gộp mọi service.

### 8.3. 28 tổ hợp và luật chọn

| Bước | Chọn gì | Ứng viên, xếp theo thứ tự ưu tiên khi hòa | Số tổ hợp |
| --- | --- | --- | --- |
| 1 | Độ dài ô W, số ô P, ngưỡng z | (30, 3), (30, 4), (60, 5), (60, 6) × z {3, 4, 5} | 12 |
| 2a | Merge gap, chain gap (giây) | (300, 120), (300, 300), (120, 120), (120, 300) | 4 |
| 2b | Bộ ngưỡng tĩnh | `loose`, `medium`, `strict` | 3 |
| 2b | Phân vị của Isolation Forest | 99,9%; 99,5%; 99% | 3 |
| 2b | Phân vị và trọng số của `fused` | 99,9%; 99,5%; 99%, mỗi mức thử trọng số bằng nhau rồi 0,4/0,4/0,2 | 6 |
| | **Tổng** | | **28, trong đó 27 lần chấm** |

Bước 1 và 2a dùng robust z để chọn, rồi áp cho cả bốn detector. Tổ hợp (120, 120) của bước 2a trùng với cấu hình đã chấm ở bước 1 nên dùng lại, vì vậy chỉ có 27 lần chấm. Bước 1 đặt cả hai khoảng ở 120 s là cách thận trọng: khoảng nhỏ tách ra nhiều incident hơn, nên báo động giả không bị đếm thiếu.

**Luật chọn**, áp theo thứ tự:

1. **Điều kiện:** báo động giả không quá 1 lần/giờ.
2. Trong các tổ hợp đạt, lấy tổ hợp bắt được nhiều run lỗi nhất.
3. Hòa thì lấy tổ hợp ít báo động giả/giờ hơn.
4. Vẫn hòa: bước 1 lấy `late_tolerance` nhỏ hơn rồi ngưỡng z lớn hơn; bước 2a và 2b lấy `tie_rank` nhỏ hơn.
5. Không tổ hợp nào đạt điều kiện thì lấy tổ hợp ít báo động giả nhất và ghi "không đạt".

**`tie_rank`** là thứ tự ưu tiên viết sẵn để phá hòa, giống luật "bằng điểm thì xét môn Toán". Nhận xét của người viết: thứ tự trong v2 nghiêng về phía ít báo động hơn (phân vị cao trước, ngưỡng tĩnh lỏng trước). Tài liệu gốc chỉ ghi lý do riêng cho việc xếp trọng số bằng nhau lên trước.

### 8.4. Căn cứ train, công bố, rủi ro biết trước

**Căn cứ train.** Danh sách ứng viên được kiểm trên chính 4 run train khỏe (ô 60 s, 2,83 giờ), tính số incident báo giả mỗi giờ:

| Detector | Mức nhạy nhất | Mức giữa | Mức ít báo nhất |
| --- | --- | --- | --- |
| Robust z (z = 3 / 4 / 5) | 0,71 | 0,35 | 0 |
| Isolation Forest (q 99% / 99,5% / 99,9%) | 0,35 | 0 | 0 |
| `fused`, cả hai bộ trọng số (q 99% / 99,5% / 99,9%) | 1,06 | 0,35 | 0 |
| Ngưỡng tĩnh (`strict` / `medium` / `loose`) | 0 | 0 | 0 |

Mỗi danh sách như vậy trải từ "báo nhiều" tới "gần như không báo", trừ ngưỡng tĩnh.

**Những điều đã công bố trước:**

- Bảng z của 6 run validation từng được sinh hai lần, chỉ để kiểm rò rỉ dữ liệu. Không ai đọc, thống kê hay chạy detector trên đó.
- Bộ ngưỡng tĩnh được đặt khi đã biết độ lớn triệu chứng ở pilot (C2 khoảng 0,29 s, C4 khoảng 0,3–0,6 s). Dự đoán lúc đó: chỉ bộ `strict` (0,5 s) bắt được C4.

**Rủi ro đã ghi trước:**

- `log_error_rate` có thể tăng theo tải ở `healthy-spike`.
- **Ngân sách chọn không đều:** robust z được thử 12 tổ hợp và còn dùng để chọn tham số incident; `fused` được 6; ngưỡng tĩnh và Isolation Forest mỗi cái 3. Vì vậy E1 hơi nghiêng về robust z và `fused`.
- Bằng chứng "z > 0" của `fused` và Isolation Forest rộng hơn hai detector kia, nên chuỗi 4 ô dễ đủ hơn.
- Báo giả ngay trước lỗi có thể nuốt lỗi thật (mục 6.4).
- Tương quan 300 s sát mốc 290 s của C2.
- Trace của run validation `healthy-spike` là mẫu 52,5%.

---

## 9. Chọn cấu hình trên validation (task-06)

### 9.1. Cách chạy để không ai nghi "chỉnh cho đẹp"

Một lệnh (`uv run aiops-training select-detectors …`) chấm đúng 27 lần. Mỗi lần ghi vào **ledger**, một sổ chỉ được ghi thêm, không xóa, không sửa (`evaluations/validation-v1/ledger.jsonl`). Lệnh **từ chối chấm** trong ba trường hợp: commit hiện tại chưa chứa bản khai báo v2; code có thay đổi chưa commit; hoặc tổ hợp đó đã được chấm rồi. Kết quả mỗi bước được commit trước khi chạy bước sau.

| Hồ sơ | |
| --- | --- |
| Commit từng bước | Bước 1 `4b2c3dd`, 2a `d5f4c35`, 2b `d20ca1e`, freeze `8f5c8fe` |
| Kiểm trước khi chấm | 10 run áp đúng baseline; `check-leakage` không lỗi; không chạm test |
| Tái lập | Chạy lại toàn bộ vào thư mục riêng: 27/27 kết quả, 5 lựa chọn, 2 config giống hệt; 309 s, RSS 369 MB |

### 9.2. Bước 1: window, persistence, ngưỡng z

Báo động giả đo trên khoảng 3,5 giờ không có lỗi (3,47–3,56 giờ, tùy `late_tolerance`). Tên `w30-p4-z5` đọc là "ô 30 s, 4 ô liên tiếp, ngưỡng z 5".

| Hạng | Tổ hợp | `late_tolerance` (s) | Bắt được | Báo động giả | /giờ | Đạt |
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

Áp luật chọn vào bảng: mọi tổ hợp đều bắt 4/4, nên tiêu chí "bắt được nhiều" không phân biệt được gì. Tiêu chí tiếp theo là ít báo động giả, còn lại 4 tổ hợp có 0. Trong bốn tổ hợp đó, `w30-p4-z5` có `late_tolerance` nhỏ nhất (75 s so với 120 s và 135 s), nên được chọn. Báo động giả giảm khi ngưỡng z hoặc số ô tăng, đúng chiều kỳ vọng.

### 9.3. Bước 2a: tham số incident

Cả 4 cặp (merge gap, chain gap) đều bắt 4/4 và không báo giả. Cặp 300 s và 120 s được chọn **hoàn toàn do `tie_rank`**. Nói cách khác, validation không cho biết gì về hai tham số này.

### 9.4. Bước 2b: ngưỡng ba detector còn lại

| Detector | Tổ hợp | Ngưỡng | Bắt được | Báo động giả | /giờ | Đạt |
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

Với Isolation Forest, phân vị 99,9% không báo giả nhưng chỉ bắt 2/4, nên thua theo luật "bắt được nhiều nhất". Hai mức còn lại hòa nhau và `tie_rank` chọn 99,5%. Với `fused`, hai bộ trọng số ở 99,9% cũng hòa, và `tie_rank` chọn trọng số bằng nhau.

**Phát hiện 1: dự đoán về ngưỡng tĩnh sai.** Bản khai báo đoán chỉ bộ `strict` bắt được C4. Thực tế cả ba bộ đều bắt được cả bốn case, vì trên ô 30 s của validation, p95 cao hơn pilot nhiều:

| Case | Tín hiệu | Giá trị trong lúc lỗi |
| --- | --- | --- |
| C2 | `course.latency_p95`, `gateway → course` | khoảng 2,32 s |
| C3 | `ai-worker.downstream_latency_p95` | 10 s |
| C4 | `media.latency_p95`, `gateway → media` | khoảng 2,35 s |
| C6 | `gateway → identity` | lỗi 100% |

Con số 10 s ở C3 là **mức trần của thước đo** (nấc cuối của histogram); lời gọi thật kéo dài 32,6–34,8 s. Cả ba bộ hòa nên chọn `loose` theo thứ tự. Nhưng **biên rất hẹp**: ô vượt đầu tiên của C2 chỉ hơn vạch 2 s đúng 12 ms, và ở C4 có ô rơi xuống dưới 2 s ngay trong lúc lỗi.

**Phát hiện 2: Isolation Forest có trần điểm theo service.** Đây là điểm lớn nhất từng quan sát được trên 4 run train và 6 run validation:

| `scheduler` | `course` | `gateway` | `notification` | `identity` | `media` | `ai-worker` | `scheduler-worker` | `notification-worker` | `ai` | `media-worker` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0,500 | 0,746 | 0,788 | 0,811 | 0,826 | 0,834 | 0,838 | 0,842 | 0,847 | 0,849 | 0,855 |

Ngưỡng 0,780 lại dùng chung cho mọi service. Vì vậy `course` (trần 0,746) và `scheduler` (0,500) **không bao giờ báo được**, dù dữ liệu lạ cỡ nào. Ở run C2, `course` chạm trần trong 49 ô, gồm 42 ô nằm trong lúc lỗi và 7 ô trước đó, mà không vượt lần nào. C2 vẫn được bắt là nhờ `gateway` (0,788) và `ai-worker`. Nâng ngưỡng lên 0,842 thì `gateway` và `ai-worker` cũng im, nên C2 và C3 mất, còn 2/4.

Vì sao có trần? Đây là giải thích của người viết, dựa trên cách thuật toán hoạt động. Cây chỉ cắt trong khoảng giá trị đã thấy lúc học. Một ô có z = 10 hay z = 220 đều nằm ngoài rìa, nên đi cùng một đường và nhận cùng điểm với ô khỏe xa nhất. Nếu lúc khỏe `course` đã có vài ô bị tách nhanh nhất có thể, thì lúc ốm cũng chỉ bằng điểm đó. Còn 0,5 là điểm của "không phân biệt được gì", gặp khi dữ liệu học gần như hằng. Nhóm đã dò thêm bằng số: với z không âm, `course` không vượt 0,746. Phép dò này không phải chứng minh chặt.

**Phát hiện 3: báo giả "nuốt" lỗi thật.** Với `fused` ở phân vị 99%, run C6 có một báo giả mở lúc 21:55:40, trước khi lỗi bật 56,8 giây. Các đợt của lỗi thật bị gộp vào incident này. Kết quả là một FP (mở trước lỗi) cộng một FN (lỗi không có incident riêng), nên chỉ còn 3/4. Đây đúng là rủi ro đã ghi trước ở mục 8.4.

### 9.5. Config đã freeze

| Config | Nội dung |
| --- | --- |
| `detector-e1.v1` | Ô 30 s, 4 ô liên tiếp; ngưỡng tĩnh `loose`; robust z 5; Isolation Forest 0,7800 (q 99,5%); `fused` trọng số bằng nhau 1,7691 (q 99,9%) |
| `incident-e1.v1` | 4 ô mở, 3 ô đóng, merge gap 300 s, chain gap 120 s, tương quan 300 s |
| `detection-evaluation.v1` | Giữ nguyên |

Hai file đầu ghi kèm sha256 của mọi thứ đã sinh ra chúng: tập ứng viên, baseline, model, file lựa chọn, ledger, commit. Tuần 19, các config này được khóa trong freeze manifest (xem [`17`](17-week-19-freeze-and-preregistration.md) mục 5.1).

---

## 10. E1 trên validation, trên test, và phân tích lỗi

### 10.1. Bảng E1 sơ bộ

Đo trên 6 run validation. Báo động giả đo trên **3,54 giờ** không có lỗi. Không có khoảng tin cậy vì mỗi tầng chỉ có một run.

| Chỉ số | Ngưỡng tĩnh | Robust z | Isolation Forest | `fused` |
| --- | --- | --- | --- | --- |
| Bắt được | 4/4 | 4/4 | 4/4 | 4/4 |
| TP / FP / FN | 4 / 0 / 0 | 4 / 0 / 0 | 4 / 1 / 0 | 4 / 0 / 0 |
| Precision / Recall / F1 | 1 / 1 / 1 | 1 / 1 / 1 | 0,80 / 1 / 0,89 | 1 / 1 / 1 |
| Báo động giả/giờ | 0 | 0 | 0,28 | 0 |
| Run khỏe `normal-mixed`: số báo giả | 0 | 0 | 1 | 0 |
| Run khỏe `healthy-spike`: số báo giả | 0 | 0 | 0 | 0 |
| Đoạn cao điểm 600 s: số báo giả | 0 | 0 | 0 | 0 |
| Độ trễ C2, trùng cao điểm (s) | 76 | 61 | 76 | 61 |
| Độ trễ C3 (s) | 737 | 737 | 737 | 737 |
| Độ trễ C4 (s) | 117 | 117 | 117 | 117 |
| Độ trễ C6 (s) | 78 | 63 | 78 | 63 |

Cách ra 0,80 của Isolation Forest: precision = TP / (TP + FP) = 4 / 5. F1 = 2 × 0,8 × 1 / (0,8 + 1) = 0,89.

Mỗi run lỗi có đúng một incident ở cả 4 detector, nhưng danh sách service trong incident khác nhau. Ở C2, `fused` và robust z có `course`, `gateway`, `ai-worker`; ngưỡng tĩnh có `course`, `gateway`; Isolation Forest chỉ có `gateway`, `ai-worker`, thiếu đúng `course` vì trần điểm.

### 10.2. E1 sơ bộ nói gì

Câu hỏi E1 (protocol mục 17.8): dưới tải bán thực có cao điểm trước hạn quiz, detector học máy fit trên run khỏe có **ít báo động giả hơn** ngưỡng cố định mà vẫn bắt được sự cố không?

Trên validation thì **chưa thấy khác biệt**. Ngưỡng tĩnh không báo giả lần nào, kể cả lúc cao điểm, và bắt 4/4. Robust z và `fused` báo sớm hơn 15 s, đúng một bước, ở C2 và C6. Isolation Forest, phần học máy thuần nhất, lại là detector duy nhất báo giả.

**Vì sao bản đăng ký trước chốt E1 chỉ mô tả?** Bản đăng ký tuần 19 ([`final-test-preregistration-v1.md`](../architecture/final-test-preregistration-v1.md) mục 2.1) đặt `fused` cạnh ngưỡng tĩnh `loose`. Hướng kỳ vọng là `fused` không báo giả nhiều hơn và không bỏ sót nhiều hơn. Nhưng **không có kiểm định**, nên không được viết "tốt hơn", "kém hơn" hay "ngang", chỉ đặt số đo và khoảng tin cậy cạnh nhau. Lý do: protocol chỉ đặt khoảng tin cậy cho E1, và code chấm đã niêm phong không có phép kiểm ghép cặp cho phát hiện; thêm vào là viết code chấm mới sau khi khóa. Bản đăng ký cũng ghi trước: "E1 trên test có thể không phân biệt được `fused` với ngưỡng tĩnh; khi đó báo đúng như vậy." Điều này đã xảy ra (mục 10.4).

### 10.3. Phân tích lỗi (error analysis)

**Báo động giả duy nhất của E1 trên validation** thuộc Isolation Forest, ở run khỏe `normal-mixed`, `detected_at` khoảng 09:53:40 UTC. Service là `scheduler-worker`. Điểm là 0,842 ở cả 18 ô vượt, trong khi lời gọi DB chỉ mất 4,9–7,6 ms và z lớn nhất chỉ 0,01–0,28. Tức là **không có triệu chứng thật**. Giả thuyết: nhiễu do model. Lúc học, vector của service này gần như không đổi (576/676 ô cùng điểm 0,424), nên một tổ hợp hơi khác đã bị coi là rất lạ.

**Vì sao C3 mất 737 s?** Do workload, không do detector; cả bốn detector cùng con số này.

1. Lỗi C3 kéo dài 900 s. Muốn thấy nhà cung cấp LLM chậm thì phải có job AI gọi tới nó. Lời gọi đầu tiên lộ ra ở ô kết thúc giây 486.
2. Lời gọi tiếp theo cách khoảng 180 s. Khoảng này vượt chain gap 120 s nên chuỗi đếm lại từ đầu.
3. Đợt job sau cho 4 ô liên tiếp, ô cuối kết thúc ở giây 726. Cộng 10 s, làm tròn mốc ô, ra 737 s.

Ở pilot, job AI đầu tiên đến trong giây 14–458, còn run validation này ở khoảng giây 470, tức ngoài dải đã thấy. Chain gap 300 s cũng chỉ sớm hơn khoảng 30 s.

**Báo động giả của mọi 27 lần chấm** rơi vào ba nhóm:

| Nhóm | Gặp ở | Giả thuyết |
| --- | --- | --- |
| p95 của `gateway` ngay sau warm-up, run `normal-mixed` | Robust z ít ô liên tiếp | Vắng khách: 0,03–0,2 req/s, một request 90 ms so với mức thường 38 ms đã thành lạ |
| Cạnh ít lời gọi `gateway → identity-token`, `course`, `notification` | Robust z 3–4; `fused` q 99–99,5% | Ít lời gọi nên p95 nhảy |
| `scheduler-worker → scheduler-postgres` | Isolation Forest q 99–99,5% | Do model, như trên |

**Không có báo động giả nào ở run `healthy-spike`, ở mọi tổ hợp.** Nỗi lo ban đầu "ngưỡng tĩnh báo nhầm lúc cao điểm" chưa xuất hiện; nhiễu thật lại đến lúc **vắng** khách. Lưu ý đi kèm: trace của run này là mẫu 52,5%, và cả 4 detector đều dùng `trace_error_rate`.

### 10.4. E1 chính thức trên test (công bố 07/12/2026)

Test gồm 22 run: 16 run lỗi (4 case × 4 lần) và 6 run khỏe. Config dùng nguyên bản đã freeze. Cách đọc đầy đủ ở [`20`](20-week-20-final-test-results.md) mục 2; dưới đây chỉ là phần liên quan tới bốn detector.

| Chỉ số | Ngưỡng tĩnh | Robust z | Isolation Forest | `fused` |
| --- | --- | --- | --- | --- |
| Bắt được | 16/16 | 16/16 | 16/16 | 16/16 |
| Báo giả trên 6 run khỏe (4,29 giờ) | 0 | 0 | 0 | 0 |
| Báo giả trong đoạn cao điểm (0,5 giờ) | 0 | 0 | 0 | 0 |
| FP trên run lỗi | 2 | 2 | 4 | 2 |
| Precision | 0,889 | 0,889 | 0,800 | 0,889 |
| Báo động giả/giờ, mọi run | 0 | 0 | 0,157 [0; 0,315] | 0 |
| Độ trễ, trung vị (s) | 89,7 | 81,8 | 85,7 | 81,8 |
| Độ trễ, nhỏ nhất – lớn nhất (s) | 68–454 | 62–454 | 66–454 | 62–454 |

- **Hai FP chung** của ba detector đầu là incident **thứ hai** trong cùng một lỗi C3 (cách incident đầu khoảng 8 và 11 phút). Chúng làm precision còn 16 / 18 = 0,889, nhưng không phải báo động giả vì lỗi vẫn đang bật.
- **Isolation Forest** có thêm 2 incident mở khoảng 3,5 phút **trước** khi lỗi bật, ở một run C3 và một run C4. Đây mới là báo động giả.
- **Độ trễ:** ngưỡng tĩnh trùng `fused` ở 9/16 run và chênh 15–120 s ở 7 run còn lại. C3 vẫn chậm nhất và dao động nhất (149–454 s), do phụ thuộc lúc job AI đến.
- **Kết luận được phép viết:** E1 không phân biệt được `fused` với ngưỡng tĩnh ở báo động giả, vì không có báo động giả nào trên run khỏe để so. Khoảng tin cậy ra [0; 0] là do mọi run đều bằng 0, không phải vì phép đo chính xác tuyệt đối.

---

## 11. Hai quyết định về detector ghi ở tuần 17 (PR #114)

Sau task-06 còn hai câu hỏi mở: có sửa Isolation Forest không, và có gộp incident theo đồ thị không. Cả hai chốt "không" ngày 25/11/2026 (Bách giao agent chọn theo best practice).

### 11.1. Giữ `detector-e1.v1`, coi trần điểm Isolation Forest là một phát hiện của E1

Cách sửa dễ nghĩ tới nhất là đặt ngưỡng riêng cho từng service. Cách này không chữa được gốc. Lúc khỏe, `course` đã có 2 ô đạt đúng 0,746, bằng điểm của nó trong lúc lỗi C2. Ngưỡng nào bắt được ô lỗi thì cũng báo giả ở hai ô khỏe đó. `scheduler` còn tệ hơn: model luôn cho 0,5 ở cả 676 ô.

Thêm nữa, sửa sau khi đã xem kết quả là tự làm khó mình: dễ khớp vào 6 run validation, trong khi Isolation Forest vẫn bắt 4/4 nhờ các service khác. Vì vậy nhóm giữ nguyên và ghi thành một phát hiện: detector kiểu "cô lập điểm lạ" bị giới hạn khi dữ liệu học gần như hằng và ít.

Quyết định lúc đó còn muốn kèm bảng trần điểm vào báo cáo E1 trên test. Báo cáo test không có bảng này; cần thì lấy ở mục 9.4 hoặc báo cáo validation.

### 11.2. Gộp incident chỉ theo thời gian; đồ thị chỉ dùng cho RCA

Thiết kế ban đầu muốn gộp các đợt "cùng nhánh đồ thị phụ thuộc". Quyết định cuối là chỉ gộp theo thời gian, vì bốn lý do:

1. **Giữ phép so công bằng cho RQ2** (câu hỏi "đồ thị có giúp không"). RQ2 so cách xếp hạng có đồ thị và không có đồ thị trên **cùng incident**. Nếu incident đã do đồ thị quyết định thì phía "không đồ thị" cũng dính đồ thị.
2. **Mỗi run chỉ có một lỗi.** Lợi ích chính của gộp theo đồ thị là tách các sự cố độc lập xảy ra cùng lúc, mà ở đây không có.
3. **Đồ thị thiếu cạnh có thể tách nhầm một lỗi.** Cạnh xin token ít lời gọi, và `scheduler → scheduler-worker` không bao giờ chung trace.
4. Config đã freeze; đổi thì phải chọn lại bước 2a.

Gộp theo đồ thị là hướng mở rộng khi có kịch bản nhiều lỗi đồng thời.

---

## 12. Giới hạn đã ghi nhận

| Giới hạn | Hệ quả |
| --- | --- |
| Validation chỉ có 4 run lỗi, 2 run khỏe | Recall chỉ có 5 mức; 0 và 0,28 báo giả/giờ không khác nhau có ý nghĩa |
| Nhiều lựa chọn do `tie_rank` | Bước 2a và ngưỡng tĩnh hòa hoàn toàn |
| Test không có báo giả nào trên run khỏe | Không so được detector theo báo động giả |
| Ngưỡng tĩnh `loose` biên hẹp ở C2, C4 | Trên test vẫn bắt 16/16, nhưng chậm hơn `fused` tới 120 s ở một run C4 |
| Isolation Forest không báo được ở `course`, `scheduler` | Chỉ bắt lỗi ở hai service này qua service khác |
| Ngân sách chọn không đều (12 / 6 / 3 / 3) | E1 hơi nghiêng về robust z và `fused` |
| Gộp incident chỉ theo thời gian | Giữ có chủ đích (mục 11.2); C3 trên test có 2 incident trùng |
| Độ trễ C3 phụ thuộc lúc job AI đến | Dao động theo tải hơn là theo detector |
| Trace `healthy-spike` validation là mẫu 52,5% | "0 báo giả ở cao điểm" của validation đo trên trace mẫu; test có đủ trace |

---

## 13. Những gì đã thay đổi so với thiết kế ban đầu

Thiết kế ban đầu ở [`08-ai-rca-design.md`](08-ai-rca-design.md) và [`07-experiment-concepts.md`](07-experiment-concepts.md), viết trước khi có code.

| Thiết kế (07/08) | Thực tế | Lý do |
| --- | --- | --- |
| Cửa sổ 60 s, "chốt sau pilot" | **30 s**, bước 15 s; chốt trên validation | Cùng 0 báo giả, `late_tolerance` nhỏ hơn |
| Feature gồm CPU, bộ nhớ, tốc độ request, p50/p99 | **11 tín hiệu triệu chứng**, bỏ tải | Cao điểm là hợp lệ; trace có thể bị lấy mẫu |
| Z-score thường là MVP phụ | Không cài | Robust z thay thế |
| `0,6745 × (x − median) / MAD` | Thêm MeanAD, sàn đơn vị, và "không nhỏ hơn sàn" | MAD có lúc chỉ là sai số máy |
| Isolation Forest trên feature thô; worker "vector con hoặc detector riêng" | Vector 11 z; một model mỗi service | z đã chuẩn hóa sẵn; không đủ dữ liệu để tune |
| Trọng số 0,4/0,4/0,2 (minh họa) | Thử cả hai, chọn **bằng nhau** | Luật chọn và `tie_rank` |
| Mở khi điểm vượt 3 bước; merge gap 60 s (minh họa) | 4 ô **theo khóa bằng chứng**; chain gap 120 s; merge gap 300 s | Cạnh thưa của C3 |
| Gộp theo thời gian, nhánh đồ thị, luồng nghiệp vụ | **Chỉ theo thời gian** | Mục 11.2 |
| `estimated_start_time` có thể từ change-point | Ô vượt đầu tiên − 15 s | Change-point là mức Target |
| `late_tolerance` 90 s (minh họa) | **75 s** | 30 + 3 × 15 |
| Chỉ số: P/R/F1, delay, FPR | Thêm báo giả/giờ, đoạn cao điểm, bootstrap theo run | Protocol mục 17 |
| Ngưỡng cố định có CPU; dự kiến yếu lúc tải cao | Không có CPU, không có log. Báo nhầm lúc cao điểm **không thấy** cả trên validation lẫn test | Kết quả đo |
| "Chỉnh" ngưỡng trên validation | Chỉ **chọn trong tập khai báo trước**, 27 lần chấm | Chống khớp nhiễu |
| "Không giám sát thì báo được lỗi kiểu mới" | Đúng về nguyên tắc, nhưng có trần điểm theo service | Mục 9.4 |
| `telemetry_silent` chưa thử với `identity` | Luôn vượt ở cả 4 detector; C6 có 18 ô im lặng | Task-01, task-02 |
| Đức làm bộ chấm và ngưỡng tĩnh | Bách làm cả 6 task | Giai đoạn tự bắt kịp |

---

## 14. Nối với câu hỏi nghiên cứu và bằng chứng E1–E8

E1 đến E8 là tám thí nghiệm của đồ án ([`07`](07-experiment-concepts.md) mục 11.3).

- **E1 (phát hiện):** tuần 16 làm ra toàn bộ dụng cụ: 4 detector, module incident, bộ chấm, cấu hình đã khóa. Kết quả test ở mục 10.4.
- **E2, E3, E5 (tìm nguyên nhân):** mọi phương pháp chạy trên incident của `fused`. Vì vậy phát hiện là cửa vào của RCA: run không có incident thì phần RCA tính là trượt. Khi bỏ bớt telemetry ở E3, cửa vào này có lúc đóng (file [`20`](20-week-20-final-test-results.md) mục 4).
- **RQ2 (đồ thị):** gộp chỉ theo thời gian giữ phép so sạch.
- **RQ6 (so với cách đơn giản và thủ công):** ngưỡng tĩnh là đối chứng cho phần phát hiện.
- **Báo cáo:** trần điểm của Isolation Forest có thể viết thành một mục riêng.

### Câu hội đồng có thể hỏi

1. **"Phần học máy của em ở đâu? Sao không dùng mô hình có giám sát hay deep learning?"**
   Gợi ý: Isolation Forest là học máy không giám sát, mỗi service một model, học trên 676 ô khỏe của 4 run train. Kèm theo là thống kê bền (trung vị, MAD) cũng học từ run khỏe. Không học có nhãn vì train không có run lỗi, quy chế cấm lấy run lỗi của validation hay test để học, và chỉ có 4 loại lỗi nên mô hình sẽ học thuộc. Deep learning là mức Stretch, không làm vì dữ liệu quá ít.

2. **"Isolation Forest báo giả nhiều hơn ngưỡng tĩnh, vậy học máy có ích gì?"**
   Gợi ý: nhóm báo đúng như số đo. Trên test, Isolation Forest có 2 báo động giả, ba detector kia không có; cả bốn đều bắt 16/16. E1 là thí nghiệm mô tả và không phân biệt được `fused` với ngưỡng tĩnh ở báo động giả. Cái học được có giá trị riêng: Isolation Forest có trần điểm theo service, nên không báo được `course` và `scheduler`. Detector nuôi phần RCA là `fused`, dùng mức thường học từ run khỏe.

3. **"Validation chỉ 6 run, chọn cấu hình như vậy có đáng tin không? Có chỉnh cho đẹp không?"**
   Gợi ý: không đủ để **kết luận**, chỉ để **chọn**. Để chống chỉnh cho đẹp: 28 tổ hợp và luật hòa được khai báo trước lần chấm đầu; ledger chỉ ghi thêm; lệnh từ chối chấm lại; chạy lại ra giống hệt. Khi Isolation Forest lộ trần điểm, nhóm cũng không ra bản mới để sửa.

4. **"Vì sao cửa sổ 30 s và phải 4 ô liên tiếp?"**
   Gợi ý: 30 s là ô ngắn nhất còn gồm hai bước 15 s; ngắn hơn thì cạnh thưa của C3 trống. Một sự kiện chớp nhoáng đã nằm trong 2 ô chồng nhau, nên 4 ô đòi bất thường kéo dài ít nhất khoảng 30 s. Trên validation, cấu hình này là một trong 4 tổ hợp không báo giả và có `late_tolerance` nhỏ nhất.

5. **"Ngưỡng tĩnh do em tự đặt, có phải dựng đối thủ yếu để thắng không?"**
   Gợi ý: ba bộ ngưỡng đặt theo mức cảnh báo vận hành thường gặp và khai báo trước. Ngưỡng tĩnh bắt 4/4 trên validation, 16/16 trên test, không báo giả lần nào, tức là một đối chứng mạnh. Điểm yếu đo được là biên hẹp và có lúc chậm hơn `fused` 15–120 s (7/16 run test).

6. **"`fused` không nổi trội thì sao lại chọn làm đầu vào RCA?"**
   Gợi ý: chọn theo thiết kế từ trước khi có kết quả, vì engine cần bằng chứng từ cả ba nguồn và mọi baseline phải chạy trên cùng incident (mục 4.7). Thay bằng robust z trên test không làm đổi Top-1 của engine ở run nào.

---

## Tóm tắt

- Bốn detector chấm từng (ô 30 s, service) trên cùng **11 tín hiệu triệu chứng**, bỏ tín hiệu tải vì cao điểm là hợp lệ. Tín hiệu của cạnh tính cho bên gọi.
- **Ngưỡng tĩnh** so với vạch cố định. **Robust z** so với mức thường của chính service. **Isolation Forest** hỏi tổ hợp 11 chỉ số có lạ không. **`fused`** lấy trung bình điểm của ba kênh metric, trace, log.
- Học máy là **không giám sát**, chỉ học từ 4 run khỏe. Validation chỉ để chọn trong tập đã khai báo trước (28 tổ hợp, 27 lần chấm).
- Incident mở khi một **khóa bằng chứng** vượt 4 ô liên tiếp, đóng sau 3 ô sạch, gộp theo thời gian. `detected_at` = cuối ô thứ tư + 10 s; `estimated_start_time` = cuối ô vượt đầu − 15 s.
- Đã chọn: ô 30 s, 4 ô, z 5, ngưỡng tĩnh `loose`, Isolation Forest 0,780, `fused` 1,769 trọng số bằng nhau.
- `fused` là đầu vào của RCA **theo thiết kế**, không phải vì thắng ở phát hiện.
- Validation: cả bốn 4/4, chỉ Isolation Forest có 1 báo giả. Test: cả bốn 16/16, 0 báo giả trên run khỏe; Isolation Forest có 2 báo giả trên run lỗi. E1 chỉ mô tả và không phân biệt được `fused` với ngưỡng tĩnh ở báo động giả.
- Phát hiện: Isolation Forest có **trần điểm theo service**, nên không báo được `course` và `scheduler`. Nhóm giữ nguyên và ghi thành giới hạn.
- C3 phát hiện chậm vì phải chờ job AI, không vì detector.

## Câu hỏi tự kiểm tra

1. Vì sao detector không dùng `request_rate`, CPU hay bộ nhớ?
   <details><summary>Đáp án</summary>Đó là tín hiệu tải. Cao điểm trước hạn quiz là hợp lệ, không phải triệu chứng. Đưa tải vào thì detector dễ báo nhầm mỗi lần đông người, đúng thứ E1 muốn đo. Detector chỉ dùng 11 tín hiệu: lỗi, độ trễ, hàng đợi ứ, mất consumer.</details>

2. Phần nào của tuần 16 là học máy, học từ đâu, và vì sao không học có nhãn?
   <details><summary>Đáp án</summary>Isolation Forest (học máy không giám sát, mỗi service một model) và baseline trung vị/thang đo, đều học chỉ từ 4 run train khỏe. Không học có nhãn vì train không có run lỗi, quy chế cấm dùng run lỗi của validation/test để học, và chỉ có 4 loại lỗi nên mô hình dễ học thuộc.</details>

3. `course.latency_p95` lúc khỏe có trung vị 0,020 s, MAD 0,00175 s. Ô mới đo được 0,122 s. Tính z.
   <details><summary>Đáp án</summary>1,4826 × 0,00175 ≈ 0,0026 s, nhỏ hơn sàn 0,01 s của đơn vị giây, nên thang đo = 0,01 s. z = (0,122 − 0,020) / 0,01 ≈ 10,2, vượt ngưỡng 5. Sàn tồn tại vì có tín hiệu mà MAD chỉ là sai số máy (8,7e-19), làm z lên tới 1e15 trên chính run khỏe.</details>

4. Một ô có điểm kênh metric 10,25, trace 0, log 0. `fused` là bao nhiêu? Nếu kênh trace không có dữ liệu thì sao?
   <details><summary>Đáp án</summary>Đủ ba kênh: 10,25 / 3 ≈ 3,42, vượt 1,769. Thiếu kênh trace thì chỉ chia cho 2: 10,25 / 2 ≈ 5,1. Kênh có dữ liệu nhưng bình thường (điểm 0) vẫn nằm trong mẫu số; chỉ kênh không có giá trị nào mới bị bỏ.</details>

5. "Trần điểm theo service" của Isolation Forest là gì, và vì sao không sửa bằng ngưỡng riêng cho từng service?
   <details><summary>Đáp án</summary>Điểm của mỗi model dừng ở một mức tối đa riêng (<code>course</code> 0,746; <code>scheduler</code> luôn 0,5). Ngưỡng 0,780 dùng chung nên hai service này không bao giờ báo được. Ngưỡng riêng không giúp vì <code>course</code> đạt 0,746 cả ở 2 ô khỏe: bắt được ô lỗi thì cũng báo giả ở ô khỏe. Sửa sau khi xem kết quả còn dễ khớp nhiễu của validation.</details>

6. Vì sao persistence đếm theo khóa bằng chứng thay vì theo service?
   <details><summary>Đáp án</summary><code>log_error_rate</code> có giá trị ở mọi ô, nên đếm theo service thì ô log bình thường nằm giữa hai lời gọi LLM sẽ làm đứt chuỗi của C3. Đếm theo khóa: ô không đo được khóa thì bỏ qua, không cộng, không đứt.</details>

7. Bốn ô vượt liên tiếp kết thúc lúc 18:50:45, 18:51:00, 18:51:15, 18:51:30. Tính `detected_at` và `estimated_start_time`.
   <details><summary>Đáp án</summary><code>detected_at</code> = 18:51:30 + 10 s = 18:51:40. <code>estimated_start_time</code> = 18:50:45 − 15 s = 18:50:30. Lỗi thật bật lúc 18:50:38,657, nên độ trễ khoảng 61 s và mốc ước lượng sớm hơn thật khoảng 9 s.</details>

8. `late_tolerance` là bao nhiêu, tính ra sao, và có bù cho lỗi lan chậm không?
   <details><summary>Đáp án</summary>75 s = 30 + (4 − 1) × 15, tức thời gian ngắn nhất để đủ 4 ô. Không bù cho lỗi lan chậm; chuyện đó xử lý bằng cách cho lỗi chạy đủ lâu (C3 900 s).</details>

9. Vì sao bước 1 chọn `w30-p4-z5` dù cả 12 tổ hợp đều bắt 4/4?
   <details><summary>Đáp án</summary>Theo luật khai báo trước: đạt điều kiện ≤ 1 báo giả/giờ (11/12 đạt), bắt được nhiều nhất (hòa), ít báo giả nhất (còn 4 tổ hợp có 0), rồi <code>late_tolerance</code> nhỏ nhất: 75 s so với 120 s và 135 s.</details>

10. Vì sao `fused` ở phân vị 99% mất C6?
    <details><summary>Đáp án</summary>Một báo giả mở 56,8 s trước khi lỗi bật, và các đợt của lỗi bị gộp vào đó theo luật thời gian. Incident mở trước lỗi là FP; lỗi không còn incident riêng nên là FN.</details>

11. Trên test, `fused` có 2 FP mà báo động giả/giờ vẫn bằng 0. Vì sao?
    <details><summary>Đáp án</summary>Hai FP đó là incident thứ hai trong lúc lỗi C3 vẫn đang bật (<code>fp_duplicate</code>). Chúng làm precision giảm còn 16/18 = 0,889. Nhưng báo động giả chỉ đếm incident ngoài khoảng có lỗi hoặc trên run khỏe, nên bằng 0.</details>

12. Được phép kết luận gì từ E1 trên test?
    <details><summary>Đáp án</summary>Chỉ mô tả: cả bốn detector bắt 16/16 và không báo giả trên 6 run khỏe (4,29 giờ). Không phân biệt được <code>fused</code> với ngưỡng tĩnh ở báo động giả, vì không có báo giả nào để so. Khác biệt đo được là độ trễ ở 7/16 run (15–120 s), không qua phép kiểm. Không viết "tốt hơn", "kém hơn" hay "ngang".</details>

13. Vì sao incident chỉ gộp theo thời gian dù thiết kế muốn gộp theo đồ thị?
    <details><summary>Đáp án</summary>Để RQ2 so "có đồ thị / không đồ thị" trên cùng incident; mỗi run chỉ có một lỗi nên không cần tách sự cố đồng thời; đồ thị thiếu cạnh có thể tách nhầm một lỗi; config đã freeze.</details>
