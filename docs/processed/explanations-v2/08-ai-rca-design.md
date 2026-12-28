# Thiết kế phần AI/RCA và cách chứng minh AI có ích

> **File này giải thích gì:** RCA engine (chương trình phát hiện sự cố và xếp hạng nguyên nhân của đồ án) hoạt động từng bước ra sao, phần nào là học máy, so với những đối thủ nào và chấm điểm thế nào. Mục 7 trả lời góp ý giữa kỳ "truy vết thủ công vẫn tìm ra, vậy AI giúp gì?" bằng kết quả thi thật. File kể theo hướng "vì sao thiết kế như vậy", và đặt điều đã làm thật ngay cạnh thiết kế.
>
> **Nguồn gốc (canonical):**
>
> - Quyết định: [ADR-006](../adr/adr-006-trim-project-scope-v1.md) (vai trò "hỗ trợ", phần học máy, `base-manual-auto` mới, case MVP), [ADR-007](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md) (bộ bằng chứng E1–E8, SimpleRCA và BARO, đăng ký trước), [ADR-002](../adr/adr-002-ai-primary-root-cause-analysis-v1.md) (quyết định cũ, một phần đã bị ADR-006 thay)
> - Thiết kế: [analysis-anomaly-rca-blueprint-v1](../architecture/analysis-anomaly-rca-blueprint-v1.md) (mục 1, 5–20), [evaluation-protocol-v1](../architecture/evaluation-protocol-v1.md) (mục 4, 5, 6.1, 9–18), [complex-case-catalogue-and-rca-result-v0](../architecture/complex-case-catalogue-and-rca-result-v0.md) (mục 5, schema kết quả), [research-questions-and-metrics-v2](../direction/research-questions-and-metrics-v2.md), [project-scope-v2](../direction/project-scope-v2.md), [plan-v0.4](../plan/plan-v0.4-24-weeks.md)
> - Kết quả: [bản đăng ký trước](../architecture/final-test-preregistration-v1.md), [final-test-findings-v1](../architecture/final-test-findings-v1.md), [case study C6](../architecture/final-test-case-study-c6-v1.md)
> - Tài liệu tham khảo: [literature-matrix-v1](../plan/literature-matrix-v1.md); giải thích dễ hiểu ở [`research-defense/`](research-defense/README.md)
> - Code và cấu hình: [`aiops_training/`](../../../aiops-platform/training/src/aiops_training/), [`configs/`](../../../aiops-platform/training/configs/)
>
> Khi ghi chú này khác code hoặc tài liệu gốc thì code và tài liệu gốc đúng.
>
> **Trạng thái:** viết 17/11/2026 như bản thiết kế, khi chưa có code. Soát lại 28/12/2026: mọi phần đã cài, đã khóa (02/12/2026) và đã có kết quả thi thật (02–03/12, công bố tới 07/12). Cách cài chi tiết đọc ở file [`14`](14-week-16-anomaly-detection.md) (phát hiện), [`15`](15-week-17-graph-and-rca-baselines.md) (graph, baseline), [`16`](16-week-18-rca-engine-and-m4.md) (engine).

Thuật ngữ thực nghiệm (run, validation/test, ground truth, window…) ở [thuật ngữ thực nghiệm](07-experiment-concepts.md). Các case và workload ở [case và workload](09-cases-and-workload.md). Thống kê và học máy ở [khái niệm nền](02-basic-concepts.md) nhóm 8.

**Đọc nhanh trong một phút:**

- Engine nhận telemetry của một lần chạy, tự phát hiện sự cố, rồi trả danh sách service nghi phạm theo thứ tự, mỗi nghi phạm kèm bằng chứng. Nó **hỗ trợ** người trực, không thay người kết luận.
- Phần học máy là **phát hiện bất thường**, học từ lúc hệ thống khỏe, không cần nhãn lỗi. Phần xếp hạng nguyên nhân là công thức cộng điểm, giải thích được, không học.
- Thi thật trên 16 lần chạy có lỗi: engine đúng 16/16. SimpleRCA và BARO, hai phương pháp đã công bố, đúng 7/16 mỗi bên; phép kiểm **đạt**.
- `base-manual-auto`, chương trình bắt chước người truy vết thủ công, **cũng đúng 16/16**. Giả thuyết chính, rằng engine đúng nhiều hơn nó khi thiếu trace, **không đạt**: không đủ bằng chứng để kết luận khác biệt.

---

## 1. Bức tranh chung: thám tử, hồ sơ vụ án và quy chế thi

### 1.1. Ba vai

| Câu hỏi | Ví như | Tài liệu |
| --- | --- | --- |
| AI xử lý dấu vết thế nào để chỉ ra nghi phạm? | **Thám tử** điều tra | blueprint-v1 |
| Dấu vết và đáp án được ghi theo mẫu nào? | **Mẫu hồ sơ vụ án** | telemetry-and-ground-truth-schema-v1 |
| Chấm thám tử thế nào cho công bằng? | **Quy chế thi** | evaluation-protocol-v1 |

```text
Chương trình chạy thí nghiệm (runner) chạy 1 run
   ├── RunGroundTruth (đáp án, cất riêng)
   └── Telemetry artifact + phiếu chất lượng (dấu vết)
                 │
                 ▼
RCA engine: feature → bất thường → incident → graph → xếp hạng → bằng chứng
                 │
                 ▼
Giám khảo: lấy kết quả của AI, mở đáp án, tính điểm
```

Điểm mấu chốt: **AI chỉ được thấy dấu vết. Đáp án chỉ được mở ở bước chấm, sau khi AI đã nộp bài.**

### 1.2. Vai trò "hỗ trợ" theo ADR-006

Tên đề tài đã đăng ký là "phát hiện bất thường và **hỗ trợ** phân tích nguyên nhân sự cố". ADR-002 từng đổi thành "AI là bên truy vết chính, kết luận không cần người". ADR-006 kéo về đúng tên đề tài:

| Điểm | ADR-002 (cũ) | ADR-006 (hiện hành) |
| --- | --- | --- |
| Vai trò | AI truy vết chính, không cần người | AI tự phát hiện incident và đưa **danh sách nghi phạm kèm bằng chứng** để hỗ trợ người vận hành |
| Học máy | "Phần chính là huấn luyện mô hình" | Detector không giám sát học từ run khỏe; ngưỡng và trọng số chọn trên validation |
| Mô hình xếp hạng học từ nhãn | Phần chính | Stretch (không làm) |
| Chứng minh giá trị | "Người không tìm ra, AI tìm ra" | So độ đúng, chi phí và độ ổn định trên cùng bộ run |
| MCP/agent LLM | Thứ yếu | Ngoài phạm vi |

Hình dung engine là **trợ lý trực ca**: tự phát hiện có chuyện, lập sẵn danh sách nghi phạm theo thứ tự, kèm vật chứng chỉ đúng chỗ. Người vận hành vẫn kết luận cuối cùng. Kết quả gọi là **xếp hạng ứng viên nguyên nhân**. Đồ án không tuyên bố "đã chứng minh nhân quả", vì telemetry chỉ là dữ liệu quan sát.

---

## 2. Dây chuyền xử lý từng bước

```text
① nhận telemetry + kiểm chất lượng
② chia window 30 giây, bước 15 giây
③ tính feature (theo service, theo cạnh gọi, theo hàng đợi)
④ chấm điểm bất thường → gộp điểm metric / trace / log
⑤ mở incident  (NORMAL → SUSPECTED → OPEN → RECOVERING → RESOLVED)
⑥ dựng graph phụ thuộc từ trace
⑦ xếp hạng nghi phạm  R(s) = 0,30·A + 0,20·T + 0,20·P + 0,20·E + 0,10·V
⑧ chọn bằng chứng
⑨ ghi RcaIncidentResult  (ranked | insufficient_evidence)
⑩ (bước riêng, sau cùng) chấm với đáp án
```

Engine là **một chương trình Python chạy bằng dòng lệnh**. Lệnh `aiops-training analyze` đi trọn từ ① tới ⑨. Nó đọc telemetry đã xuất ra file, không nằm trên đường xử lý request của LMS, nên không làm LMS chậm đi.

### 2.1. Bước ①: nhận dữ liệu và kiểm chất lượng

**Ý chính:** trước khi phân tích, mỗi run có một phiếu kiểm tra (`quality-report`) với ba mức `pass`, `partial`, `fail`. `partial` nghĩa là dùng được nhưng có chỗ thiếu đã ghi rõ. `fail` thì engine từ chối kết luận.

Phiếu kiểm những thứ như: thời gian đúng UTC, tên service thuộc 11 tên chuẩn, span có thiếu cha không, metric có bị hở không, log lỗi có kèm `trace_id` không, dữ liệu có phủ đủ các pha của run không. Chi tiết ở [`05-observability.md`](05-observability.md) mục 10.6.

Bốn đặc điểm của hệ thống mà engine phải chịu được:

- **Ba nguồn đến lệch giờ.** Log tới sau khoảng 2 giây, trace 2,5 giây, bộ đếm metric 4–10 giây. Cắt dữ liệu quá sát thì tưởng là thiếu, nên thời điểm phát hiện luôn cộng thêm 10 giây chờ.
- **Tempo (kho trace) dễ hết bộ nhớ.** Vì vậy trace được xuất tuần tự và có giới hạn số lượng.
- **Có trace gây nhiễu.** `scheduler-worker` hỏi database mỗi giây, còn hệ thống tự gọi `/ready` để kiểm sức khỏe. Bộ lọc `noise.v1` bỏ những thứ này, áp dụng **như nhau** cho engine và mọi baseline.
- **Có tín hiệu không tồn tại:** pool kết nối PostgreSQL, tuổi message trong hàng đợi, log nghiệp vụ của worker. Engine ghi việc thiếu vào kết quả chứ không đoán.

**"Không có số" khác với "bằng 0".** Đây là chỗ dễ sai nhất khi làm dữ liệu vận hành. Một ô trống có thể vì không có ai gọi, vì tín hiệu không áp dụng cho worker, vì trace bị mất, hoặc vì service đã chết. Điền 0 cho tất cả thì service chết trông giống service khỏe và rảnh. Engine giữ ô trống là trống.

Riêng **service im lặng** có cờ `telemetry_silent`. Khi một tiến trình ngừng, Prometheus vẫn trả giá trị cũ của nó thêm khoảng 5 phút, nên "mất số liệu" không phải dấu hiệu đúng. Dấu hiệu đúng là bộ đếm CPU **không tăng nữa**. Ban đầu cờ này chỉ là đề xuất; nay nó là bằng chứng đầu tiên engine đưa ra cho `identity` ở case C6.

### 2.2. Bước ②: chia window

**Ý chính:** cắt thời gian thành ô 30 giây, mỗi ô lệch ô trước 15 giây. Metric, span, log cùng xếp vào một ô để so được với nhau.

Ban đầu thiết kế để ô 60 giây. Trên validation, cả ô 60 giây lẫn ô 30 giây đều có cấu hình bắt đủ 4/4 lỗi mà không báo động giả. Ô 30 giây được chọn vì chỉ cần 75 giây dữ liệu để kết luận, so với 120–135 giây. Bước chọn này làm trước khi khóa cấu hình ([file 14](14-week-16-anomaly-detection.md) mục 9.2).

### 2.3. Bước ③: feature, tức "con số tóm tắt" của mỗi ô

**Ý chính:** mỗi ô sinh ba bảng: một dòng cho mỗi service, một dòng cho mỗi **cạnh** (bên gọi → thứ được gọi), một dòng cho mỗi hàng đợi. Detector không dùng mọi cột, chỉ dùng **11 tín hiệu triệu chứng**:

| Bảng | Tín hiệu dùng để phát hiện |
| --- | --- |
| Service | tỉ lệ request lỗi, độ trễ p95, độ trễ p95 của các lời gọi đi, tỉ lệ span lỗi, tỉ lệ log lỗi |
| Cạnh | tỉ lệ lỗi, tỉ lệ timeout, độ trễ p95 |
| Hàng đợi | số message đang chờ, số message đang xử lý, số worker đang nhận việc |

**Vì sao không dùng CPU, RAM, số request?** Đó là số đo **tải**, không phải triệu chứng. Đưa chúng vào thì detector dễ báo động mỗi lần đông người, dù đông người là chuyện bình thường. Thiết kế ban đầu có CPU và RAM trong đầu vào của Isolation Forest; bản cài đã bỏ vì lý do này.

Bản thiết kế còn đề xuất vài feature nhắm riêng từng case (CONSUMER bắt đầu muộn, trace lỗi mà không có span của service đích, độ trễ tăng đều trên mọi thao tác, mẫu câu log mới). Chúng **không được cài**; cả bốn case dùng chung 11 tín hiệu trên.

Hai bẫy khi tính, phát hiện ở tuần 13: phải dựa vào **mức tăng** của bộ đếm chứ không phải giá trị; và bộ đếm lỗi xuất hiện lần đầu giữa ô thì phải coi giá trị trước đó là 0, nếu không sẽ bỏ sót đúng lỗi đầu tiên.

### 2.4. Bước ④: chấm điểm bất thường

**Ý chính:** câu hỏi ở bước này là "ô này của service X có lạ không?". Đồ án cài bốn cách trả lời, gọi là bốn **detector**, để so với nhau:

| Detector | Ý tưởng | Ngưỡng đã khóa |
| --- | --- | --- |
| Ngưỡng tĩnh (`static`) | Vượt vạch cố định thì báo, như cảnh báo vận hành thông thường | lỗi 10%, p95 2 giây… |
| Robust z (`robust_z`) | Lệch bao nhiêu so với bình thường **của chính service đó** | z > 5 |
| **Isolation Forest** (`iforest`) | Mô hình học máy nhìn 11 tín hiệu cùng lúc | 0,780 |
| **`fused`** | Trung bình điểm của ba nguồn metric, trace, log | 1,769 |

`fused` được chọn trước làm detector **nuôi bước xếp hạng**. Mọi baseline cũng dùng incident của `fused`, để khi so kết quả thì chỉ cách xếp hạng khác nhau. Hai hạng mục khác trong thiết kế không cài: z-score thường (robust z đã thay thế) và học sâu (Stretch).

**Vì sao dùng trung vị thay cho trung bình.** Độ trễ bình thường là `100, 102, 98, 101`, có một lần lạc `5000`. Trung bình bị kéo lên khoảng 1.080, nên mọi giá trị bất thường vừa phải đều trông bình thường. Trung vị vẫn là 101. Robust z dùng trung vị và MAD (trung vị của khoảng cách từ mỗi giá trị tới trung vị), nên một lần lạc không làm hỏng thước đo:

```text
robust_z = (x − trung vị) / thang đo        thang đo = 1,4826 × MAD, và không nhỏ hơn một mức sàn
```

Ví dụ thật ở C2 trên validation: p95 của `course` lúc khỏe có trung vị 0,0200 giây, thang đo 0,01 giây. Khi có lỗi, một ô đo được 0,1225 giây. Vậy z = (0,1225 − 0,0200) / 0,01 ≈ 10,25, vượt ngưỡng 5.

**Isolation Forest hiểu đơn giản.** Mô hình cắt dữ liệu ngẫu nhiên nhiều lần. Điểm bình thường nằm giữa đám đông, cần nhiều nhát mới tách ra được. Điểm lạ nằm lẻ loi, vài nhát là tách xong. Càng ít nhát càng bất thường. Mỗi service có một mô hình riêng, học từ 4 run khỏe của tập train.

**Gộp ba nguồn.** Mỗi nguồn lấy z lớn nhất của nó, rồi tính trung bình các nguồn **có dữ liệu**. Cũng ở ô C2 trên: metric 10,25, trace 0, log 0, nên điểm `fused` = 10,25 / 3 = 3,42, vượt 1,769. Thiết kế ban đầu ghi trọng số mẫu 0,4 / 0,4 / 0,2; validation chọn trọng số bằng nhau.

### 2.5. Bước ⑤: mở incident

**Ý chính:** một ô điểm cao chưa đủ để báo động. Incident có vòng đời cố định:

```text
NORMAL → SUSPECTED (nghi) → OPEN (mở) → RECOVERING (đang hồi) → RESOLVED (xong)
```

- **Mở khi** cùng một dấu hiệu vượt ngưỡng ở **4 ô liên tiếp**, tức kéo dài khoảng 75 giây. Một cú chớp vài giây không đủ.
- **Đóng khi** có 3 ô sạch liên tiếp.
- **Gộp theo thời gian:** các bất thường mở cách nhau không quá 300 giây thì thành **một** incident có nhiều service bị ảnh hưởng. Luật đầy đủ ở [file 14](14-week-16-anomaly-detection.md) mục 6.4.
- **`detected_at`** (lúc hệ thống biết) là cuối ô thứ tư cộng 10 giây chờ dữ liệu. **`estimated_start_time`** là lúc engine ước lượng lỗi bắt đầu, lấy từ ô bất thường đầu tiên.

Thiết kế ban đầu còn định gộp theo graph (cùng nhánh gọi nhau thì gộp). Bản cài **không** làm vậy, vì hai lý do. Graph dùng ở bước gộp rồi lại dùng ở bước xếp hạng thì không đo riêng được đóng góp của nó. Và mỗi run chỉ có một lỗi, nên lợi ích chính của gộp theo graph (tách các sự cố xảy ra cùng lúc) không có chỗ dùng.

### 2.6. Bước ⑥: graph phụ thuộc động

**Ý chính:** engine dựng sơ đồ "ai gọi ai" **từ trace thật** của 600 giây trước lúc phát hiện. Gọi là "động" vì mỗi lần dựng có thể khác nhau, tùy luồng nào đang chạy.

| Loại cạnh | Lấy từ đâu | Ví dụ |
| --- | --- | --- |
| Đồng bộ (`sync`) | Span của lời gọi HTTP | `gateway → course` |
| Bất đồng bộ (`async`) | Cặp gửi/nhận message cùng trace | `ai → ai-worker` |
| Xác thực (`auth`) | Trace, cộng sơ đồ thiết kế | mọi service → `identity` |
| Tới hạ tầng (`dependency`) | Span tới PostgreSQL, MinIO, SMTP, LLM | `course → course-postgres` |
| Bàn giao (`handoff`) | Sơ đồ thiết kế | `scheduler → scheduler-worker` (qua bảng job trong database) |

Cạnh xác thực phải lấy thêm từ sơ đồ thiết kế, vì token chỉ xin lại định kỳ nên nhiều ô không có lời gọi nào để thấy.

**Hai điểm riêng của graph này:**

- **Có vòng.** `course` gọi `ai`, rồi `ai-worker` gọi lại `course`. Thuật toán vì vậy giới hạn đường đi tối đa 2 bước và không đi qua một service hai lần.
- **Hạ tầng không bao giờ là nghi phạm.** Database chậm thì service **sở hữu** nó chịu trách nhiệm. Bảng tra này tên là `owner-map.v1`:

| Tín hiệu ở | Quy về |
| --- | --- |
| `course-postgres`, `course-rabbitmq` (tương tự với service khác) | `course` |
| `media-minio` | `media` |
| `notification-smtp` | `notification-worker` |
| `ai-llm-provider` | **`ai`**, dù tiến trình gọi LLM là `ai-worker` |
| Lời gọi HTTP `<bên gọi>-<bên nhận>` | bên nhận |
| `*-identity-token`, `*-identity-jwks` | `identity` |

Dòng `ai-llm-provider → ai` quyết định kết quả ở C3, nên phải nói rõ nguồn gốc: luật này có trong bản thiết kế từ trước khi có engine, và `base-manual-auto` cũng dùng đúng bảng này.

### 2.7. Bước ⑦: xếp hạng nghi phạm, phần quan trọng nhất

**Vì sao không chọn "service bất thường nhất".** Người hét to nhất ở hiện trường chưa chắc là thủ phạm. Ở C3, `ai-worker` là nơi duy nhất thấy lời gọi LLM chậm, nên nó có điểm bất thường cao nhất. Nhưng thứ bị hỏng là kết nối thuộc về `ai`. Chọn "ai bất thường nhất" thì sai cả bốn lần.

**Năm điểm cho mỗi ứng viên `s`,** mỗi điểm nằm trong khoảng 0 tới 1:

| Điểm | Hỏi gì | Trọng số |
| --- | --- | ---: |
| **A** | s bất thường tới đâu, so với người bất thường nhất? | 0,30 |
| **T** | s có dấu hiệu **sớm** không? | 0,20 |
| **P** | Nếu s là thủ phạm, triệu chứng ở **các service khác** có nằm đúng phía lỗi sẽ lan tới không? | 0,20 |
| **E** | Các kết nối **thuộc về** s có hỏng không? | 0,20 |
| **V** | Bao nhiêu nguồn (metric, trace, log) cùng xác nhận? | 0,10 |

```text
R(s) = 0,30·A(s) + 0,20·T(s) + 0,20·P(s) + 0,20·E(s) + 0,10·V(s)
```

**Ví dụ thật, C3 trên validation:**

| | A | T | P | E | V | R |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ai` (đáp án) | 0,001 | 1 | 0,8 | 1 | 0,4 | 0 + 0,20 + 0,16 + 0,20 + 0,04 = **0,60** |
| `ai-worker` | 1 | 1 | 0 | 0 | 0 | 0,30 + 0,20 = **0,50** |

Cột A cho `ai-worker` thắng tuyệt đối. `ai` vượt lên nhờ E (kết nối hỏng là của nó) và P (nó giải thích được triệu chứng ở `ai-worker`). Bỏ một trong hai điểm đó thì `ai-worker` lại đứng đầu. Phép tính từng điểm ở [file 16](16-week-18-rca-engine-and-m4.md) mục 3.0.

**Service im lặng xử lý riêng.** Bản thiết kế lo rằng ở C6, `identity` không phát gì nên không có điểm A. Bản cài giải quyết bằng một luật: im lặng được coi là bất thường cao nhất, A = 1.

**Lỗi lan khác nhau theo loại cạnh.** Lỗi ở bên được gọi lan ngược về bên gọi (`sync`), và engine tin mức 1. Qua hàng đợi (`async`), lỗi có thể đi cả hai chiều, mức tin 0,8. Xác thực (`auth`) cho phép trễ tới 90 giây, vì token cũ còn dùng được một lúc; các cạnh khác chỉ 15 giây.

**Trọng số lấy từ đâu.** Chúng kế thừa từ bản thiết kế cũ. Trên validation, bốn bộ cấu hình được so cho kết quả như nhau (4/4), nên luật đã khai báo trước là giữ bộ mặc định. Nói cách khác, validation **không chứng minh** bộ trọng số này là tốt nhất; nó chỉ không cho lý do để đổi.

**Khi bằng điểm,** thứ hạng theo một thứ tự cố định bắt đầu bằng `identity, course, media, …`. Thứ tự này chỉ để chạy lại ra đúng kết quả cũ, không có nghĩa service nào dễ là thủ phạm hơn.

### 2.8. Bước ⑧: bằng chứng

**Ý chính:** điểm số chỉ nói "nghi ai". Bằng chứng nói "vì sao", và người trực phải mở lại được nó.

- Mỗi nghi phạm có tối đa **5 bằng chứng**, chọn xoay vòng metric → trace → log. Không đếm thô số lượng, vì hàng nghìn dòng log sẽ đè mất một metric quan trọng.
- Mỗi bằng chứng ghi giá trị lúc sự cố, mức bình thường, lúc bắt đầu, và mã để mở lại (`trace_id`, `span_id`, hoặc tên metric kèm nhãn và khoảng thời gian).
- Bằng chứng có hướng: `supports` (ủng hộ) hoặc `refutes` (đã xem, không thấy gì).
- Chuỗi lấy từ log là **dữ liệu không tin cậy**: engine dựng câu tóm tắt từ các trường có cấu trúc, không chép nguyên văn.

### 2.9. Bước ⑨: kết quả `RcaIncidentResult`

**Ý chính:** mỗi incident cho ra một file JSON, ghi một lần và không sửa. File gồm: incident nào, triệu chứng đầu tiên, danh sách xếp hạng, và với mỗi nghi phạm là điểm, năm điểm thành phần, kiểu hỏng, đường lan, bằng chứng.

Hạng 1 thật của run C6 trong case study (rút gọn, `test-c6-normal-mixed-r2`):

```json
{
  "rank": 1,
  "candidate": { "service": "identity", "component": "identity", "dependency_identity": null },
  "score": 1.0,
  "components": { "A": 1.0, "T": 1.0, "P": 1.0, "E": 1.0, "V": 1.0 },
  "mechanism": "dependency_unavailable",
  "propagation_path": ["identity", "ai-worker"],
  "evidence": [
    { "kind": "metric", "service": "identity", "metric": "telemetry_silent", "stance": "supports",
      "summary": "identity im lặng (không còn telemetry) từ 2026-12-02T22:20:15Z" },
    { "kind": "trace", "service": "gateway", "stance": "supports",
      "summary": "155 span CLIENT lỗi của gateway (gateway-identity) trong 155 trace; chậm nhất 5002 ms" },
    { "kind": "log", "service": "gateway", "stance": "supports",
      "summary": "155 log dependency.failure của gateway: gateway-identity (timeout)" },
    { "kind": "metric", "service": "gateway", "metric": "edge.duration_p95", "stance": "supports",
      "summary": "edge.duration_p95 tại gateway|gateway-identity: 9.732 (z 968), …" },
    { "kind": "trace", "service": "gateway", "stance": "supports",
      "summary": "115 span CLIENT lỗi của gateway (gateway-identity-token) trong 115 trace; chậm nhất 3002 ms" }
  ]
}
```

Đọc thành lời: "Nghi `identity`, kiểu hỏng là không dùng được. Nó ngừng phát tín hiệu từ 22:20:15. Trong cửa sổ phân tích có 155 lời gọi từ `gateway` tới nó bị quá giờ, và 115 lần xin token bị lỗi." Lỗi thật được bật lúc 22:20:02.

**`insufficient_evidence` (không đủ chứng cứ).** Engine được quyền không kết luận. Thiết kế định đặt ngưỡng điểm rồi chọn trên validation. Bản cài đổi thành luật cố định khai báo trước. Lý do: trên validation, run nào có incident cũng là run lỗi, nên ngưỡng từ chối nào cũng chỉ có thể làm mất điểm, không có căn cứ để chọn. Engine từ chối khi phiếu chất lượng là `fail`, hoặc khi **không nghi phạm nào** có bằng chứng ủng hộ. Từ chối bị tính là **trượt** khi chấm, để engine không né case khó. Trên 16 run test có dữ liệu đầy đủ, engine từ chối 0 lần.

---

## 3. Phần nào là "học máy" thật, phần nào không

**Ý chính:** phần học máy là **detector không giám sát**. Nó học "bình thường trông thế nào" từ run khỏe, không cần ai gắn nhãn lỗi. Phần xếp hạng nguyên nhân **không học**.

| Thành phần | Lấy từ đâu | Bản chất |
| --- | --- | --- |
| Trung vị, MAD của từng tín hiệu | 4 run khỏe của train | Thống kê |
| Isolation Forest | 4 run khỏe của train | **Học máy không giám sát** |
| Ngưỡng của Isolation Forest và `fused` | Phân bố điểm trên train khỏe | Thống kê |
| Độ dài ô, số ô liên tiếp, ngưỡng z, trọng số gộp | So trên validation | Chọn tham số |
| Trọng số của `R(s)`, độ dài đường trong graph | So trên validation, hòa thì giữ mặc định | Chọn tham số |
| Graph phụ thuộc | Dựng từ trace của từng run | Suy ra từ dữ liệu, không học |
| Mô hình xếp hạng học từ nhãn ("Hướng 2") | — | **Không làm** (Stretch) |

**"Hướng 2" là gì.** Đưa cho máy nhiều sự cố kèm đáp án, để nó tự học cách xếp hạng thay cho công thức cộng điểm ở mục 2.7. Đồ án không làm, vì bốn lý do:

1. **Quy chế cấm** dùng lại run lỗi của validation và test làm dữ liệu huấn luyện. Muốn học có nhãn phải tạo thêm một tập run lỗi riêng.
2. **Quá ít dữ liệu.** Chỉ có 20 run lỗi với 4 đáp án khác nhau. Máy dễ **học thuộc** kiểu "thấy cạnh token lỗi thì đáp `identity`".
3. **Không đo được khả năng tổng quát.** Test dùng lại đúng bốn case của validation. Muốn biết máy có học được quy luật chung không thì phải giữ lại một loại lỗi nó chưa từng thấy.
4. **Công thức cộng điểm giải thích được.** Mỗi thứ hạng tách ra được thành năm điểm, hợp với vai trò hỗ trợ người trực.

**Điểm mạnh của cách không giám sát:** detector chỉ học "bình thường", nên về nguyên tắc vẫn báo được lỗi kiểu mới chưa từng thấy. Đây là lập luận từ thiết kế; đồ án chưa thử với lỗi ngoài bốn case.

**Câu nói gợi ý trước hội đồng:** "Phát hiện bất thường dùng học máy không giám sát, học từ dữ liệu vận hành khỏe. Xếp hạng nguyên nhân là mô hình chấm điểm giải thích được, kết hợp đồ thị phụ thuộc và thứ tự thời gian. Mọi cấu hình khóa trước khi thi. Tham số detector chọn trên validation; trọng số xếp hạng giữ theo thiết kế, vì validation không phân biệt được các bộ trọng số."

**Giới hạn phải nhận:** validation chỉ có 4 run lỗi, một run mỗi case. Nhiều cấu hình cùng đúng 4/4, nên validation không phân biệt được chúng.

---

## 4. Các baseline để so sánh

**Ý chính:** baseline là phương pháp khác dùng làm mốc. Điểm của engine chỉ có nghĩa khi đặt cạnh chúng. Bảy baseline đều nhận **cùng incident, cùng telemetry, cùng 10 ứng viên** như engine, chỉ khác cách suy luận.

| Baseline | Cách nghĩ | Đúng hạng 1 ở test |
| --- | --- | ---: |
| Max anomaly | "Ai kêu to nhất là thủ phạm" | 12/16 |
| Earliest anomaly | "Ai kêu đầu tiên là thủ phạm" | 12/16 |
| Ngưỡng tĩnh | "Ai vượt nhiều vạch đỏ nhất là thủ phạm" | 12/16 |
| Graph-aware simple | Như Max anomaly, cộng điểm nếu bên gọi mình cũng kêu | 12/16 |
| `base-manual-auto` | Bắt chước người trực lần theo trace (mục 4.1) | 16/16 |
| **SimpleRCA** (đã công bố) | Đếm số cảnh báo của mỗi service từ metric, trace, log | 7/16 |
| **BARO** (đã công bố) | Metric của ai lệch xa thói quen nhất | 7/16 |
| *RCA engine* | *R(s) với A, T, P, E, V* | *16/16* |
| Mốc: xếp hạng hằng | Danh sách cố định, không nhìn dữ liệu | 4/16 |
| Mốc: ngẫu nhiên | Xáo trộn có seed | 0/16 |

Bốn dòng đầu là **nhóm điểm bất thường**. Cả bốn trượt đúng 4 run C3, vì lý do ở mục 2.7.

**Vì sao cần SimpleRCA và BARO.** Nếu mọi đối thủ đều do nhóm tự dựng, hội đồng có quyền nghi nhóm dựng đối thủ yếu. Hai phương pháp này do người ngoài công bố (Fang et al. 2025, `[L-Fang2025]`, https://arxiv.org/abs/2510.04711; Pham et al., FSE 2024, `[L-BARO]`, https://arxiv.org/abs/2405.09330). Trước khi dùng, nhóm chạy lại BARO trên 90 case công khai của RCAEval và ra kết quả khớp số đã công bố (Top-1 0,667), để chắc rằng không cài sai đối thủ. SimpleRCA không có mã nguồn công khai nên phải cài theo mô tả trong bài. BARO chỉ đọc metric, còn SimpleRCA không dùng graph và thứ tự thời gian; đó là giới hạn có sẵn của chúng.

**Vì sao cần hai mốc "đoán mù".** Chúng cho biết điểm bao nhiêu thì đạt được mà không cần nhìn dữ liệu (mục 5.3).

### 4.1. `base-manual-auto`: định nghĩa cũ và mới

Đây là đối thủ quan trọng nhất, vì nó đại diện cho câu hỏi của hội đồng: "người ta tự truy vết thì sao?".

**Định nghĩa cũ** (ADR-002) chỉ cho nó tìm trace lỗi **trong đường request của triệu chứng**. Cách này bị coi là "tự chứng minh": các case được chọn đúng vì nguyên nhân nằm ngoài đường request, rồi đối thủ lại bị cấm nhìn ra ngoài đó. Giống thi chạy mà buộc chân đối thủ. Nó cũng sai thực tế, vì trace của hệ thống đã nối xuyên hàng đợi, một kỹ sư thật sẽ thấy.

**Định nghĩa mới** (ADR-006) mô phỏng cách kỹ sư làm thật. Bản đã cài:

```text
1. Xem 2 bảng dashboard: tỉ lệ lỗi 5xx và độ trễ p95 theo service.
2. Tìm trace có span lỗi, hoặc span dài từ 1.000 ms.
3. Mở từng trace, đi theo nhánh lỗi/chậm tới span gọi ra ngoài SÂU NHẤT
   (được đi qua cả hàng đợi và lời gọi xác thực).
4. Kết luận chủ sở hữu của thứ mà span đó gọi tới, theo cùng owner-map với engine.
5. Dừng khi 3 trace cùng kết luận một service, hoặc đã mở 10 trace.
   Không trace nào kết luận được thì tra log, rồi lùi về dashboard.
```

Minh họa với C6:

```text
GET /api/v1/...            [gateway, SERVER]  5xx
 └─ gateway-identity-token POST /internal/v1/auth/service-token  [gateway, CLIENT]  LỖI
    (không có span của course: request không tới service đích)
→ span lỗi sâu nhất gọi tới identity → kết luận identity
```

Nó không được dùng mô hình đã học, graph, điểm bất thường hay đáp án. Nó ghi lại từng thứ đã mở, để đo công sức (mục 5.4).

**Hai điểm luật còn mở lúc thiết kế, và cách đã chốt:**

- **Quy về chủ sở hữu ở C3.** Nếu engine đổi `ai-worker` thành `ai` còn đối thủ thì không, engine thắng nhờ quy ước chứ không nhờ phân tích. Vì vậy hai bên dùng chung `owner-map.v1`.
- **"Chậm" so với cái gì.** Thiết kế gợi ý so theo từng loại request. Bản cài dùng mốc cố định 1.000 ms, cộng luật "đi vào nhánh con nào chiếm từ nửa thời gian trở lên". Trên validation, mốc 500 ms và 1.000 ms cho cùng kết luận.

---

## 5. Cách chấm điểm

### 5.1. Phát hiện: ghép incident với đáp án

**Ý chính:** đáp án ghi lỗi bật lúc nào, tắt lúc nào. Incident rơi đúng khoảng đó thì là phát hiện đúng.

- **Báo trước khi lỗi bật là báo nhầm**, kể cả khi incident đó còn mở lúc lỗi bắt đầu.
- **Được báo trễ một khoảng tính sẵn** sau khi lỗi tắt, đủ để gom 4 ô liên tiếp: `late_tolerance` = 30 + 3 × 15 = **75 giây**. (Thiết kế ban đầu với ô 60 giây là 90 giây.)
- **Nhiều incident trong một run:** cái sớm nhất trong khoảng chấp nhận là đúng (TP). Mọi cái khác là báo nhầm (FP). Không có cái nào thì là bỏ sót (FN).

| Chỉ số | Công thức | Nghĩa |
| --- | --- | --- |
| Precision | TP / (TP + FP) | Trong các lần báo động, bao nhiêu phần đúng |
| Recall | TP / (TP + FN) | Trong các sự cố thật, bắt được bao nhiêu phần |
| Độ trễ phát hiện | `detected_at − fault_start` | Phát hiện sau bao lâu |
| Báo nhầm mỗi giờ khỏe | số lần báo nhầm / số giờ chạy khỏe | Mức "ồn" của cảnh báo |

Ví dụ thật: ở test, `fused` có 16 TP, 0 FN và 2 FP. Hai FP này là incident mở thêm lần nữa ở C3, khi lỗi vẫn là lỗi cũ. Vậy recall = 16/16 = 1, precision = 16/18 = 0,889. Trên 6 run khỏe (4,29 giờ) không có báo nhầm nào.

Độ trễ phải đọc **theo từng case**, vì nó gồm cả thời gian triệu chứng chưa lộ. C3 mất 149–454 giây vì triệu chứng chỉ có khi job AI gọi LLM, và cần hai lời gọi gần nhau mới đủ 4 ô.

### 5.2. Xếp hạng nguyên nhân

| Chỉ số | Nghĩa |
| --- | --- |
| Top-1 | Đáp án đứng hạng 1 |
| Top-3 | Đáp án nằm trong 3 hạng đầu |
| MRR | Trung bình của `1 / hạng của đáp án`: hạng 1 được 1 điểm, hạng 2 được 0,5, hạng 3 được 0,33 |

**Top-1 và MRR là chỉ số chính.** Ví dụ thật về MRR: Max anomaly đúng hạng 1 ở 12 run; ở 4 run C3, đáp án đứng hạng 3, 3, 2, 3. MRR = (12 × 1 + 1/3 + 1/3 + 1/2 + 1/3) / 16 = 13,5 / 16 = **0,844**.

**Hai cách lấy mẫu số**, đây là ý quan trọng:

- **Có điều kiện:** chỉ tính các run đã phát hiện được và có xếp hạng.
- **Toàn trình (end-to-end):** tính **mọi** run lỗi. Không phát hiện được, hoặc từ chối kết luận, thì tính **trượt**. Đây là cách dùng để kết luận.

Ví dụ thật cho thấy vì sao phải dùng toàn trình. Khi bỏ hẳn metric (điều kiện `drop-m` của E3), engine chỉ phát hiện được 5 trong 16 run, và trong 5 run đó đúng hạng 1 ở 3 run, hạng 2 ở 2 run:

| Chỉ số | Có điều kiện (trên 5) | Toàn trình (trên 16) |
| --- | --- | --- |
| Top-1 | 3/5 = 60% | 3/16 = 19% |
| Top-3 | 5/5 = 100% | 5/16 = 31% |
| MRR | (3 + 2 × 0,5) / 5 = 0,80 | 4 / 16 = 0,25 |

Chỉ nhìn cột giữa thì tưởng engine vẫn ổn khi mất metric. Cột phải mới nói đúng điều người vận hành gặp.

**So hai phương pháp** bằng phép kiểm McNemar: chỉ đếm những run mà hai bên cho kết quả khác nhau, rồi hỏi "có thể do may rủi không?". Thử nhiều phép kiểm cùng lúc thì phải nâng tiêu chuẩn lên (hiệu chỉnh Holm). Giải thích kèm ví dụ ở [khái niệm nền](02-basic-concepts.md) mục 8.7, 8.8 và [file 20](20-week-20-final-test-results.md) mục 0.1. Không đạt thì chỉ được viết "không đủ bằng chứng để kết luận khác biệt".

Chấm ở **mức service**, trên 10 ứng viên cố định. `gateway` không nằm trong danh sách, vì không case nào có nguyên nhân ở đó. Mọi phương pháp phải xếp đủ 10, không được lặng lẽ bỏ ứng viên thiếu dữ liệu.

### 5.3. Rủi ro "Top-3 bão hòa"

**Ý chính:** khi có ít đáp án khác nhau, một danh sách **không nhìn dữ liệu** vẫn đạt Top-3 cao.

| Bộ đề | Số đáp án khác nhau | Danh sách cố định đạt |
| --- | --- | --- |
| Bản cũ F1–F5 | 3 | Top-3 100% |
| Bảy case C1–C7 | 5 (`identity` chiếm 3 case) | Top-3 khoảng 71%, Top-1 khoảng 43% |
| **Bốn case MVP** | 4 | **Top-3 75%, Top-1 25%** |

Với bốn case MVP, danh sách của bộ chấm (`identity, course, media, media-worker, …, ai, ai-worker`) đặt đáp án ở hạng 1, 2, 3 và 9. MRR = (1 + 1/2 + 1/3 + 1/9) / 4 = **0,486**, đúng bằng số đo ở test. Bản thiết kế từng ghi 0,52; đó là khi cố tình xếp cả bốn đáp án vào bốn hạng đầu. Xếp ngẫu nhiên kỳ vọng Top-1 10%, Top-3 30%, MRR khoảng 0,293.

Vì vậy bộ bốn case giảm được rủi ro ở Top-1 nhưng **không giảm ở Top-3**. Khi báo cáo phải đọc Top-1, MRR, kết quả từng case, và luôn đặt cạnh hai mốc đoán mù.

### 5.4. Thời gian chẩn đoán và số artifact

**Ý chính:** đo xem mỗi cách tốn bao nhiêu. Phần này chỉ mô tả, không có phép kiểm.

- **Số artifact phải mở** của `base-manual-auto`: mỗi bảng dashboard, mỗi trace, mỗi lần tra log tính là một. Đây là thước gần nhất cho công sức của người khi chưa có người thật.
- **`T_engine`, `T_base`:** thời gian **máy** chạy bước RCA của hai bên. Hai số có phạm vi đọc/ghi file khác nhau, nên không chia cho nhau.
- **`T_human`** (thời gian của người) có trong thiết kế nhưng **không đo**, vì thử nghiệm với người đã bỏ khỏi kế hoạch.

Từ các số này **không kết luận được** "nhanh hơn người bao nhiêu lần".

---

## 6. Sáu câu hỏi nghiên cứu RQ1–RQ6

**Ý chính:** RQ là điều đồ án muốn biết. E1–E8 là các phép đo để trả lời. Bốn câu đầu được trả lời là "không đủ bằng chứng để kết luận khác biệt", và đó là câu trả lời hợp lệ, vì cách đọc kết quả đã chốt trước khi thi.

| RQ | Hỏi gì | Đo bằng | Trả lời |
| --- | --- | --- | --- |
| RQ1 | Thêm trace và log vào metric có giúp không? | E5: chỉ dùng bằng chứng metric; bỏ log | Không đủ bằng chứng. Mô tả: chỉ còn metric thì trượt 4 run C3; bỏ log không đổi run nào |
| RQ2 | Graph phụ thuộc có giúp xếp hạng không? | E5: tắt graph | Không đủ bằng chứng. Mô tả: tắt thì trượt 4 run C3 |
| RQ3 | Thứ tự thời gian có giúp không? | E5: tắt T | Không đủ bằng chứng. Mô tả: không đổi run nào |
| RQ4 | Khi thiếu telemetry, engine có đúng nhiều hơn `base-manual-auto` không? | E3 | Không đủ bằng chứng. Mỗi điều kiện chỉ khác nhau 1 run |
| RQ5 | Tốn bao nhiêu thời gian, đọc bao nhiêu dữ liệu, giải thích được gì? | Đo thời gian chạy | Chỉ mô tả: bước xếp hạng mất trung vị 1,29 giây mỗi run |
| RQ6 | So với ngưỡng cố định, truy vết thủ công và phương pháp đã công bố thì sao? | E1, E2, E4 | Đạt với SimpleRCA, BARO; các phần còn lại ở mục 7.4 |

**Ablation** là cách trả lời RQ1–RQ3: tháo đúng một bộ phận của engine, giữ nguyên mọi thứ khác, rồi xem có hỏng không.

**Giả thuyết đã đổi so với bản thiết kế.** Ban đầu có một nhóm giả thuyết H1–H6 viết theo RQ. Bản đăng ký trước ([final-test-preregistration-v1](../architecture/final-test-preregistration-v1.md), khóa 02/12/2026, trước lần thi đầu tiên) thay bằng E1–E5, vì mỗi giả thuyết phải gắn với đúng một phép đo và một tập run. Trong đó:

- **E3 là giả thuyết chính.** Lý do: ở validation, engine và `base-manual-auto` đều đã đúng 4/4 khi đủ dữ liệu, nên chỗ duy nhất còn có thể thấy khác biệt là khi thiếu dữ liệu.
- **E3 rộng hơn thiết kế.** Ban đầu chỉ có một phép thử "bỏ 50% trace". Bản đăng ký có 6 điều kiện: giữ 50% trace, giữ 10% trace, log mất `trace_id`, mất hẳn metric, mất hẳn trace, mất hẳn log. Chỉ hai điều kiện (giữ 10% trace, mất hẳn trace) có phép kiểm.
- **E5 có 5 biến thể cố định:** chỉ bằng chứng metric; bỏ bằng chứng log; tắt graph; tắt thời gian; thay `fused` bằng robust z.

Ablation theo từng loại cạnh và ablation điểm V không làm (Target).

---

## 7. Trả lời góp ý giữa kỳ: "truy vết thủ công vẫn tìm ra, vậy AI giúp gì?"

Đây là mục quan trọng nhất cho buổi bảo vệ. Mục 7.1–7.3 giải thích cách hiểu câu hỏi. Mục 7.4–7.6 đặt kỳ vọng cạnh kết quả thật. Mục 7.7–7.8 là điểm yếu và câu trả lời.

### 7.1. Hiểu đúng câu hỏi

Góp ý của giảng viên: "chứng minh việc áp dụng ML/AI giúp chẩn đoán **hiệu quả hơn hoặc nhanh hơn** truy vết thủ công, vì truy vết thủ công vẫn có thể tìm ra nguyên nhân". Giảng viên **đã chấp nhận** rằng người tra thủ công tìm ra được. Câu hỏi thật là: tìm ra **với chi phí bao nhiêu, có ổn định không, có sớm không**.

So sánh đời thường: bác sĩ giỏi đọc phim vẫn chẩn đoán đúng. Máy sàng lọc không thay bác sĩ; nó báo ca bất thường, khoanh sẵn vùng cần nhìn, và mỗi lần đọc cho cùng một kết quả. So sánh này nói về **vai trò** của engine. Engine có làm người trực nhanh hơn thật không thì đồ án chưa đo.

### 7.2. Hai lập luận đã bỏ

**"Người không tìm ra, AI tìm ra."** ADR-002 định chứng minh theo hướng này. ADR-006 bỏ vì hai lý do. Đó là so sánh tự chứng minh (mục 4.1). Và nó không đúng sự thật: trace nối xuyên hàng đợi, nên ở các case này dấu vết của nguyên nhân nằm ngay trong trace. Kết quả thi xác nhận: `base-manual-auto` đúng 16/16.

**"AI thắng mọi case."** ADR-007 bỏ kỳ vọng này trước khi có kết quả, vì nghiên cứu cho thấy baseline đơn giản rất mạnh (mục 7.3). Hứa thắng mọi case rồi không thắng thì cả báo cáo mất tin cậy.

### 7.3. Vì sao không hứa "thắng mọi case": baseline đơn giản rất mạnh

**Ý chính:** trong nghiên cứu RCA cho microservice, phương pháp phức tạp thường không hơn rõ cách đơn giản. Và khi đề thi quá dễ, phương pháp nào trông cũng giỏi.

| Kết quả nghiên cứu | Nguồn |
| --- | --- |
| Đánh giá 21 phương pháp RCA: không phương pháp nào nổi bật ở mọi tình huống; vài phương pháp dựa trên nhân quả gần như chọn ngẫu nhiên; NSigma và BARO chỉ mất khoảng 0,01 giây mỗi case | Pham et al., ASE 2024 (`[L-Pham2024ASE]`, https://arxiv.org/abs/2408.13729) |
| SimpleRCA (đếm cảnh báo theo service) có Top-1 cao hơn phương pháp mới nhất trên 7/11 bộ dữ liệu, thấp hơn trên 4/11 | Fang et al. 2025 (`[L-Fang2025]`, https://arxiv.org/abs/2510.04711) |
| Trên bộ dữ liệu mới, khó và giống thật hơn, Top-1 trung bình của 11 phương pháp chỉ còn 0,21, cao nhất 0,37; Nezha từ 0,87 xuống 0,04 | Fang et al. 2025 |
| Trên bộ RE2-TT (Train Ticket), Top-1: BARO đa nguồn 0,69; TraceRCA 0,66; PDiagnose 0,48; CIRCA 0,32; MicroRank 0,16 | Pham et al., RCAEval, WWW 2025 Companion (`[L-RCAEval]`, https://arxiv.org/abs/2412.17015), bảng 6 |

**Hai chỗ dễ trích sai.** Bộ dữ liệu mới của Fang et al. đổi nhiều thứ cùng lúc (tải, độ sâu lời gọi, loại lỗi, cách lọc case), nên không được nói Nezha tụt "chỉ vì tải". Và con số "tải của benchmark cũ chỉ 0,14–4,35 request/giây" là bốn ví dụ trên hệ Train-Ticket, không phải mọi benchmark.

**Hệ quả cho đồ án.** `base-manual-auto` về bản chất gần TraceRCA: đi theo span lỗi hoặc chậm nhất. TraceRCA là một phương pháp mạnh trong bảng trên. Vì vậy từ lúc thiết kế, nhóm đã ghi rằng khi đủ dữ liệu, nhiều khả năng sẽ không thấy khác biệt giữa engine và nó. Kết quả thi đúng như vậy: hai bên cùng đúng 16/16.

### 7.4. Lập luận ban đầu và bộ bằng chứng E1–E8

**Lập luận lúc thiết kế** (ADR-007 mục 3): khi đủ dữ liệu, luật đơn giản hoặc người đã đủ tìm ra nguyên nhân; engine có thể tạo giá trị ở bốn chỗ: phát hiện sự cố trong nhiễu của tải thật (E1), giữ độ đúng khi thiếu dữ liệu (E3), giảm công sức (E4), và chạy tự động, ổn định (E2). Mỗi chỗ được biến thành một phép đo.

**Kết quả thật, trên 16 run lỗi và 6 run khỏe:**

| Bằng chứng | Kỳ vọng | Kết quả | Được nói |
| --- | --- | --- | --- |
| **E1** phát hiện | Ít báo nhầm hơn ngưỡng tĩnh | Cả hai bắt 16/16 và 0 lần báo nhầm trên run khỏe | Không phân biệt được hai detector về báo nhầm |
| **E2** khoanh vùng | Đúng nhiều hơn 4 đối thủ | Engine 16/16; SimpleRCA, BARO 7/16; ngưỡng tĩnh, Max anomaly 12/16 | **Đạt** với SimpleRCA, BARO. Không đủ bằng chứng với hai cái còn lại |
| **E3** thiếu dữ liệu (**giả thuyết chính**) | Đúng nhiều hơn `base-manual-auto` | Giữ 10% trace: 12 và 11. Mất trace: 11 và 10 | Không đủ bằng chứng để kết luận khác biệt |
| **E4** công sức | Mở ít thứ hơn | Thủ công mở 3–5 thứ; engine trả sẵn 2–5 bằng chứng | Chỉ mô tả, không quy ra thời gian của người |
| **E5** ablation | Tháo bộ phận nào cũng kém đi | Tháo graph, hoặc chỉ dùng metric: trượt 4 run C3. Ba biến thể khác: không đổi | Không đủ bằng chứng ở cả 5 biến thể |
| **E8** case study C6 | Chuỗi bằng chứng đọc được | Cả hai cách cùng chỉ ra `identity` | Chỉ mô tả, một run |
| **E6** dữ liệu ngoài | Chạy engine trên RCAEval | **Không làm** (dừng ở MVP, 09/12/2026); chỉ tái lập BARO | Chưa có bằng chứng ngoài testbed này |
| **E7** thử với người | 2–3 người dùng thử | **Không làm** (bỏ 19/11/2026) | Không có số liệu về người |

**Vì sao thắng 9 run thì đạt, thắng 4 run thì không.** Engine hơn BARO ở 9 run và không thua run nào. Nếu hai bên thật ra như nhau, chuyện lệch hẳn một phía cả 9 lần có xác suất 2 × 0,5⁹ ≈ 0,004. Hiệu chỉnh cho 4 phép kiểm (nhân 4) thành 0,016, vẫn dưới mức 0,05: đạt. Với Max anomaly chỉ có 4 run khác nhau: 2 × 0,5⁴ = 0,125, tự nó đã trên 0,05. Bốn run đó đều là C3. Với 16 run và 4 phép kiểm, cần ít nhất 8 run khác nhau cùng chiều mới đạt.

**Vì sao "cùng đúng 16/16" không được nói là hai phương pháp như nhau.** Phép kiểm chỉ học được từ những run mà hai bên khác nhau. Ở đây không có run nào như vậy, tức là **không có dữ liệu để phân biệt**. Giống hai học sinh cùng được 10 điểm ở một đề dễ: đề đó không cho biết ai giỏi hơn, cũng không chứng minh hai em giỏi như nhau.

**Vì sao E3 từng được kỳ vọng.** Hệ thống thật thường chỉ giữ một phần trace để tiết kiệm. `base-manual-auto` sống nhờ trace, còn engine có thêm metric, log và graph. Nhưng trên test, hai bên trượt gần như ở cùng các run (mục 7.5 điểm 6).

### 7.5. Vì sao từng kỳ vọng engine có lợi thế, và điều thật sự xảy ra

Sáu lý do dưới đây viết lúc thiết kế, khi chưa có dữ liệu. Giữ lại vì hội đồng có thể hỏi "sao em nghĩ AI sẽ giúp?".

1. **Ngưỡng cố định khó đặt dưới tải thật (E1).**
   - *Kỳ vọng:* đặt thấp thì báo nhầm lúc đông, đặt cao thì báo muộn; detector học "bình thường" của từng service sẽ tránh được cả hai.
   - *Thực tế:* ngưỡng tĩnh không báo nhầm lần nào trên run khỏe, kể cả trong cao điểm. Một cách hiểu (suy luận): tải cao điểm vẫn nằm trong sức chịu của LMS khỏe, nên không sinh triệu chứng để báo nhầm. Độ trễ phát hiện của hai bên trùng nhau ở 9/16 run, 7 run còn lại chênh 15–120 giây.
2. **"Trace chậm nhất" dễ bị thao tác vốn dĩ chậm đánh lừa (E2).**
   - *Kỳ vọng:* job AI bình thường cũng lâu, nên cách thủ công dễ chọn nhầm.
   - *Thực tế:* không xảy ra. `base-manual-auto` kết luận đúng ngay từ trace đầu tiên ở cả 16 run.
3. **Nhiều triệu chứng cùng lúc (E2, E4).**
   - *Kỳ vọng:* ở C6, người tra đứng trước nhiều trace lỗi rải rác, còn engine gom thành một incident.
   - *Thực tế:* engine gom đúng thành một incident. Nhưng trong case study, cả ba trace mà cách thủ công mở đều chỉ về `identity`, nên sự rải rác không gây khó.
4. **Lỗi lộ muộn (E2, E8).**
   - *Kỳ vọng:* C6 im lặng 70–74 giây trước khi lan rộng; C4 bị đứt chuỗi trace ở job dọn dẹp; thành phần thời gian T sẽ giúp.
   - *Thực tế:* C6 chỉ im lặng 10–20 giây, chuỗi đứt ở C4 không xảy ra ([09](09-cases-and-workload.md) mục 2.3, 2.4). Tắt T không đổi run nào.
5. **Chi phí (E4).**
   - *Kỳ vọng:* cách thủ công phải mở nhiều thứ.
   - *Thực tế:* chỉ 3–5 thứ: 2 bảng dashboard và 1–3 trace. Lỗi ở bốn case này tạo trace rất khác thường nên dễ thấy.
6. **Quan sát thiếu (E3).**
   - *Kỳ vọng:* mất trace thì cách thủ công sụp, engine còn metric và log.
   - *Thực tế:* cả hai cùng giảm. Engine cũng dựa vào trace ở C3, vì mũi tên `ai → ai-worker` trong graph chỉ dựng từ 1–3 trace. Mất metric thì engine đúng 3/16 và cách thủ công 5/16, vì detector không còn thấy độ trễ và chỉ mở được incident ở 5 run.

**Bài học chung.** Bốn case MVP có một điểm giống nhau: lỗi nằm ngay ở service gốc và để lại dấu vết lớn. Đề như vậy không tách được phương pháp tinh vi khỏi luật đơn giản nhưng hợp lý. Đây là nhận xét rút ra từ kết quả, chưa được kiểm bằng case khó hơn.

### 7.6. Kỳ vọng và kết quả theo từng case MVP

| Case | Dự đoán lúc thiết kế | Kết quả test (đúng / 4 run) |
| --- | --- | --- |
| C2 | Dễ, dùng làm đối chứng; nhiều cách sẽ cùng đúng | Mọi phương pháp 4/4 |
| C3 | Tùy luật quy về chủ sở hữu | Engine 4, thủ công 4; bốn baseline điểm bất thường **0**; SimpleRCA 1; BARO 2 |
| C4 | Khó nhất với cách thủ công | Không khó: engine, thủ công, bốn baseline điểm bất thường đều 4; SimpleRCA 2; BARO 1 |
| C6 | Cách thủ công có thể đúng; engine có thể gặp khó vì `identity` im lặng | Engine, thủ công, bốn baseline điểm bất thường đều 4; SimpleRCA 0; BARO 0 |

**C3 cần nói thẳng.** Engine khác bốn baseline điểm bất thường chỉ ở case này. Nhưng bằng chứng về `ai` là **một** tín hiệu duy nhất, do `ai-worker` ghi. Nó được chuyển sang `ai` nhờ bảng `owner-map`, và `base-manual-auto` cũng đúng nhờ cùng bảng đó. Vậy C3 cho thấy luật quy về chủ sở hữu có ích, không cho thấy engine có năng lực riêng.

**C6 cũng có giới hạn.** Đáp án `identity` đứng đầu danh sách cố định, nên mốc đoán mù cũng đúng 4/4 ở case này. Giá trị của C6 nằm ở chuỗi bằng chứng (mục 2.9), không nằm ở việc đúng.

### 7.7. Điểm yếu phải nói thẳng

- **Giả thuyết chính không đạt.** Không đủ bằng chứng rằng engine đúng nhiều hơn `base-manual-auto` khi thiếu trace.
- **Ít dữ liệu và các run không độc lập.** 16 run chỉ gồm 4 kiểu lỗi, mỗi kiểu lặp 4 lần. Phép kiểm vì vậy chỉ thấy được khác biệt lớn.
- **Engine được phát triển trên chính bốn kiểu lỗi này.** Test dùng lần chạy mới, không dùng loại lỗi mới. Không nói được engine sẽ đúng với lỗi khác.
- **Trọng số chưa được chứng minh.** Validation cho mọi bộ trọng số cùng kết quả.
- **Tự ra đề, tự chấm.** Hệ thống, case và quy trình thủ công đều do nhóm làm. Cách giảm: đăng ký trước, baseline đã công bố, cùng `owner-map` và bộ lọc nhiễu cho mọi bên. E6 (dữ liệu ngoài) không làm nên điểm này còn nguyên.
- **`base-manual-auto` là chương trình, không phải người.** Nó cũng nhận sẵn incident từ detector `fused`, nên không đo được việc người trực tự nhận ra sự cố.
- **Không có số liệu về người**, nên không nói "nhanh hơn người" hay "giảm công sức X%".
- **Chưa chấm chất lượng bằng chứng.** Đồ án đếm bằng chứng và cho xem ví dụ, chưa nhờ ai đánh giá chúng có dễ hiểu không.
- **Quy chế chấm chưa có người thứ hai xác nhận.** Phần này làm theo ngoại lệ một người.

Danh sách đầy đủ (36 giới hạn, các sai lệch thủ tục) ở [final-test-findings-v1](../architecture/final-test-findings-v1.md) mục 6, 7.

### 7.8. Gợi ý câu trả lời ngắn trước hội đồng

Bản này viết theo kết quả thật.

> "Nhóm đồng ý rằng truy vết thủ công vẫn tìm ra nguyên nhân, và kết quả của nhóm cũng cho thấy điều đó. Nhóm viết một chương trình bắt chước cách người trực lần theo dashboard và trace. Khi đủ dữ liệu, nó đúng 16 trên 16 lần, engine cũng 16 trên 16, nên không có dữ liệu để phân biệt hai cách.
>
> Nhóm đăng ký trước giả thuyết rằng khi thiếu trace, engine sẽ đúng nhiều hơn. Kết quả là không đủ bằng chứng để kết luận khác biệt, và nhóm báo đúng như vậy.
>
> Phần đạt được là: so với hai phương pháp đã công bố, SimpleRCA và BARO, engine đúng nhiều hơn, 16 so với 7 trên 16 lần, và phép kiểm đạt. Engine chạy tự động từ dữ liệu giám sát tới danh sách nghi phạm, mỗi nghi phạm kèm bằng chứng mở lại được. Vai trò của nó là hỗ trợ người trực. Nhóm chưa thử với người thật nên không nói nó nhanh hơn người."

**Nếu bị hỏi tiếp:**

- **"Vậy sao không dùng luôn cách thủ công cho gọn?"** Trên bốn case này, xét riêng việc chỉ đúng service thì chưa có bằng chứng để chọn engine thay nó. Khác biệt thấy được là ở đầu ra: engine trả thêm điểm từng thành phần, kiểu hỏng và bằng chứng từ nhiều nguồn; quy trình kia trả nhật ký các bước đã mở. Cách nào giúp người trực hơn thì phải thử với người.
- **"Học máy đóng góp gì?"** Học máy nằm ở phát hiện. Cả bốn detector, gồm cả ngưỡng tĩnh, đều bắt 16/16. Vì vậy trên test này chưa thấy học máy hơn ngưỡng tĩnh. Điều nói được là detector học từ dữ liệu khỏe chạy được dưới tải phát lại từ log thật mà không báo nhầm trên 6 run khỏe; riêng Isolation Forest có 2 lần báo trước khi lỗi bật.
- **"Giả thuyết chính không đạt thì đồ án còn lại gì?"** Một hệ thống thử có đáp án và tải dựng từ log thật; một dây chuyền phân tích chạy bằng một lệnh; một quy trình đánh giá khóa trước khi thi; và kết quả, gồm cả phần không đạt, kèm giải thích vì sao.

**Không được nói:** "engine ngang người", "engine tốt hơn cách thủ công", "bền hơn khi thiếu dữ liệu", "nhanh hơn X lần", "chứng minh được nguyên nhân".

---

## 8. Phạm vi và lịch của phần AI

### 8.1. MVP, Target, Stretch, ngoài phạm vi

MVP là phần bắt buộc, Target là phần làm nếu còn thời gian, Stretch là hướng mở. Ngày 09/12/2026 nhóm chốt dừng ở MVP.

| Tầng | Hạng mục của phần AI/RCA | Trạng thái |
| --- | --- | --- |
| **MVP** | Xuất telemetry và kiểm chất lượng; feature; 4 detector; vòng đời incident; graph; engine có bằng chứng; 7 baseline; một lệnh từ run tới kết quả; E1–E5 và E8 trên 4 case × 5 run | Xong |
| **Target** | Tìm điểm đổi trạng thái; cạnh dùng chung; case C1, C5, C7; ablation theo loại cạnh và điểm V; E6; E7 | Không làm (E6 mới tái lập BARO) |
| **Stretch** | Mô hình xếp hạng học từ nhãn; học sâu; suy luận nhân quả đầy đủ; nhiều lỗi cùng lúc | Không làm |
| **Ngoài phạm vi** | MCP server và agent LLM đọc kết quả; dùng LLM để xếp hạng | — |

### 8.2. Lịch: kế hoạch và thực tế

Số tuần trong plan là **thứ tự công việc**, không phải tuần theo lịch. Ngày 17/11/2026 phần AI chưa có dòng code nào; tới 07/12/2026 đã có kết quả thi và phân tích lỗi. Thiết kế chia việc cho hai người, thực tế Bách làm phần này theo ngoại lệ một người.

| Tuần plan | Việc của phần AI | Ngày làm thật | Mốc |
| --- | --- | --- | --- |
| 13 | Xuất telemetry, kiểm chất lượng | 17/11 | |
| 14 | Đáp án, feature bản đầu | 18–19/11 | |
| 15 | Chạy thử 4 case, bộ dữ liệu đầu tiên | 19–25/11 | **M3** đạt |
| 16 | Detector, vòng đời incident | 25/11 | |
| 17 | Graph, 7 baseline | 25/11–01/12 | |
| 18 | Engine, demo trên run mới | 01–02/12 | **M4** đạt |
| 19 | Khóa, đăng ký trước, 22 run thi | 02–04/12 | |
| 20 | Đọc kết quả E1–E5, E8 | 04–07/12 | |
| 21 | Phân tích lỗi, kết luận, giới hạn | 07/12 | **M5** đạt |

M5 "đạt" nghĩa là mọi câu hỏi nghiên cứu đã có câu trả lời, không có nghĩa mọi giả thuyết đều đạt. Bảng đầy đủ kèm PR ở [file 18](18-progress-summary-to-week-19.md) mục 2.

---

## Tóm tắt

- Engine **hỗ trợ** người vận hành: tự phát hiện incident, trả danh sách nghi phạm kèm bằng chứng. Nó không chứng minh nhân quả.
- Dây chuyền: kiểm chất lượng → ô 30 giây, bước 15 giây → feature → điểm bất thường → incident → graph → `R(s) = 0,30·A + 0,20·T + 0,20·P + 0,20·E + 0,10·V` → bằng chứng → `RcaIncidentResult`.
- Học máy là detector không giám sát (Isolation Forest, thống kê bền) học từ 4 run khỏe. Phần xếp hạng không học; trọng số chọn trên validation và hòa nên giữ mặc định.
- Hạ tầng không bao giờ là nghi phạm; tín hiệu quy về service sở hữu qua `owner-map.v1`, dùng chung cho engine và `base-manual-auto`.
- Chấm toàn trình: không phát hiện được hoặc từ chối kết luận đều là trượt. Đọc Top-1, MRR, từng case, luôn kèm mốc đoán mù (Top-3 75% mà không cần nhìn dữ liệu).
- Kết quả: engine 16/16, `base-manual-auto` 16/16 (không có dữ liệu để phân biệt). Đạt so với SimpleRCA, BARO (7/16). Không đủ bằng chứng so với ngưỡng tĩnh, Max anomaly (12/16).
- Giả thuyết chính E3 không đạt: mỗi điều kiện thiếu trace chỉ có 1 run hai bên khác nhau.
- E6 và E7 không làm, nên chưa có bằng chứng ngoài testbed này và chưa có số liệu về người.

## Câu hỏi tự kiểm tra

1. ADR-006 đổi vai trò của RCA engine thế nào so với ADR-002?

<details><summary>Đáp án</summary>
Từ "AI truy vết chính, kết luận không cần người" thành "tự động phát hiện incident và xếp hạng nghi phạm kèm bằng chứng để hỗ trợ người vận hành", đúng tên đề tài đã đăng ký.
</details>

2. Năm thành phần của `R(s)` là gì, trọng số bao nhiêu, lấy từ đâu?

<details><summary>Đáp án</summary>
A mức bất thường 0,30; T dấu hiệu sớm 0,20; P khớp hướng lan truyền 0,20; E kết nối hỏng thuộc về s 0,20; V số nguồn xác nhận 0,10. Trọng số kế thừa từ bản thiết kế. Trên validation các bộ so sánh đều đúng 4/4 nên giữ mặc định; chưa có bằng chứng đây là bộ tốt nhất.
</details>

3. Phần nào của engine là học máy, và vì sao không học xếp hạng từ các run lỗi?

<details><summary>Đáp án</summary>
Detector không giám sát (Isolation Forest, cùng thống kê bền) học từ run khỏe. Không học xếp hạng từ run lỗi vì quy chế cấm dùng lại run lỗi của validation và test, chỉ có 20 run lỗi với 4 đáp án (dễ học thuộc), không có loại lỗi "chưa thấy" để đo tổng quát, và công thức cộng điểm dễ giải thích hơn.
</details>

4. Vì sao định nghĩa cũ của `base-manual-auto` bị coi là "tự chứng minh"?

<details><summary>Đáp án</summary>
Nó bị cấm nhìn ra ngoài đường request, trong khi case được chọn chính vì nguyên nhân nằm ngoài đường request, nên engine thắng là chắc. Hơn nữa trace đã nối xuyên hàng đợi nên kỹ sư thật vẫn thấy dấu vết.
</details>

5. Một run có `verdict = "insufficient_evidence"` được tính thế nào ở điểm toàn trình?

<details><summary>Đáp án</summary>
Tính là trượt: Top-1 và Top-3 trượt, <code>1/hạng = 0</code>. Nhờ vậy engine không thể né case khó bằng cách từ chối. Trên 16 run test với dữ liệu đầy đủ, engine từ chối 0 lần.
</details>

6. Với 4 case MVP, một danh sách cố định đạt Top-3 bao nhiêu? Hệ quả khi báo cáo?

<details><summary>Đáp án</summary>
75% Top-3, 25% Top-1, MRR 0,486. Vì vậy không kết luận bằng Top-3; phải đọc Top-1, MRR, từng case và đặt cạnh mốc danh sách cố định, mốc ngẫu nhiên.
</details>

7. Bốn chỗ kỳ vọng engine có giá trị là gì, và kết quả ra sao?

<details><summary>Đáp án</summary>
Phát hiện (E1): bắt 16/16, nhưng ngưỡng tĩnh cũng vậy và cả hai không báo nhầm trên run khỏe, nên không phân biệt được về báo nhầm. Khoanh vùng (E2): đạt so với SimpleRCA và BARO, không đủ bằng chứng so với ngưỡng tĩnh và Max anomaly. Thiếu dữ liệu (E3): không đủ bằng chứng để kết luận khác biệt với <code>base-manual-auto</code>. Công sức (E4): chỉ mô tả, thủ công mở 3–5 thứ, engine trả sẵn 2–5 bằng chứng.
</details>

8. Vì sao không được nói "AI nhanh hơn người X lần"?

<details><summary>Đáp án</summary>
Đồ án không đo người thật: E7 đã bỏ. <code>T_engine</code> và <code>T_base</code> đều là thời gian máy chạy, lại đo hai phạm vi đọc file khác nhau.
</details>

9. Ở C3, điều gì có thể làm phép so với cách thủ công thiếu công bằng, và đã xử lý thế nào?

<details><summary>Đáp án</summary>
Lời gọi chậm nằm ở tiến trình <code>ai-worker</code> nhưng đáp án là <code>ai</code>. Nếu chỉ engine được quy về chủ sở hữu thì nó thắng nhờ quy ước. Vì vậy hai bên dùng chung <code>owner-map.v1</code>. Bốn baseline điểm bất thường gắn điểm theo nơi thấy tín hiệu nên trượt cả 4 run C3; khác biệt đó đến từ luật quy đổi, không phải năng lực riêng của engine.
</details>

10. Engine và `base-manual-auto` cùng đúng 16/16. Vì sao không được kết luận hai cách như nhau?

<details><summary>Đáp án</summary>
Phép kiểm chỉ dùng những run mà hai bên cho kết quả khác nhau, và ở đây không có run nào. Không có dữ liệu để phân biệt thì không kết luận được khác, cũng không kết luận được như nhau.
</details>

11. Engine đúng thêm 4 run so với Max anomaly mà phép kiểm vẫn không đạt. Tính lại và giải thích.

<details><summary>Đáp án</summary>
Bốn run khác nhau, cùng chiều: p = 2 × 0,5<sup>4</sup> = 0,125, lớn hơn 0,05 ngay cả trước khi hiệu chỉnh. Cần ít nhất 8 run khác nhau cùng chiều. Hơn nữa cả bốn run đều là C3, tức một kiểu lỗi lặp lại.
</details>
