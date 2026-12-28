# Tuần 14–15: gây lỗi theo lịch, đáp án niêm phong, runner, pilot 4 case, dataset v0 và Gate M3

> **File này giải thích gì:** đồ án gây sự cố bằng cách nào, đáp án của mỗi sự cố lấy từ đâu, một lần thí nghiệm chạy ra sao, và vì sao AI không nhìn thấy đáp án. Đây là phần biến hệ thống LMS thành "phòng thi" cho AI. Phần traffic giống người thật nằm ở [`12`](12-week-13-15-semi-real-workload.md).
>
> **Nguồn gốc (canonical):**
>
> - Plan: [tuần 14](../plan/weekly/week-14_2026-11-01_to_2026-11-07/weekly-overview.md) (task-05, 06, 07), [tuần 15](../plan/weekly/week-15_2026-11-08_to_2026-11-14/weekly-overview.md) (task-01, 03, 04, 05, 06, 08), [`gate-m3-checklist.md`](../plan/weekly/week-15_2026-11-08_to_2026-11-14/gate-m3-checklist.md)
> - Kiến trúc: [`fault-pilot-report-v1`](../architecture/fault-pilot-report-v1.md), [`dataset-v0`](../architecture/dataset-v0.md), [`dataset-v1`](../architecture/dataset-v1.md) (tập test), [`evaluation-protocol-v1`](../architecture/evaluation-protocol-v1.md) mục 6.1.1–6.1.2, 7.3, 8.6, 15.3, [`telemetry-data-dictionary-v2`](../architecture/telemetry-data-dictionary-v2.md) mục 9, [`telemetry-and-ground-truth-schema-v1`](../architecture/telemetry-and-ground-truth-schema-v1.md) mục 9.2
> - Code: [`aiops-platform/faults/`](../../../aiops-platform/faults/README.md), [`aiops-platform/experiments/`](../../../aiops-platform/experiments/README.md), `aiops-platform/training/src/aiops_training/` (thư mục `ground_truth/` và `features/`)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** Soát lại 28/12/2026. Tuần 14 làm ngày 18–19/11/2026, tuần 15 làm ngày 19–25/11/2026; số liệu tập test đo ngày 02–03/12/2026. Mọi task đã merge.

Đọc trước: [`07`](07-experiment-concepts.md) mục 3 (gây lỗi), 4 (ground truth), 6 (run), 9 (chia dữ liệu), 10 (window, feature); [`09`](09-cases-and-workload.md) mục 2 (bốn case); [`12`](12-week-13-15-semi-real-workload.md) mục 0 (hai profile tải).

---

## 0. Đọc nhanh trong một phút

Muốn chấm một "bác sĩ AI" thì phải có bệnh nhân mà ta **biết chắc** bệnh gì, phát bệnh lúc nào. Tuần 14–15 dựng đúng thứ đó: tự gây sự cố theo lịch, ghi đáp án, thu dữ liệu, rồi khóa đáp án lại.

| Trong một kỳ thi | Trong đồ án | Mục |
| --- | --- | --- |
| Đề thi: gây sự cố gì, lúc nào, bao lâu | Fault manifest và bộ chạy lịch | 1 |
| Đáp án niêm phong | `RunGroundTruth`, có kiểm "lỗi có thật sự gây triệu chứng" | 2 |
| Bảng số phát cho thí sinh | Feature v0, rồi v1 chống lộ đề | 3, 7 |
| Phòng thi tự động, sổ điểm danh không xé trang | Runner một lệnh, ledger chỉ ghi thêm | 4 |
| Thi thử xem đề có chạy không | Pilot 4 case | 5 |
| Ngân hàng đề luyện | Dataset v0: 10 run train/validation | 6 |
| Quy chế viết trước khi chấm | Evaluation protocol | 8 |
| Thanh tra kiểm đáp án | Gate M3 | 9 |

```text
Tuần 14                                Tuần 15
đề thi + bộ chạy lịch ─┐               runner ─► pilot 9 run ─► đề thi bản 2 ─► quy chế chốt (23/11)
đáp án ────────────────┼────────────►     │                                          │
bảng số v0 ────────────┘                  └─► Gate M3 (4 run sạch)                    ▼
                                                               dataset v0 (10 run) ─► bảng số v1 + kiểm lộ đề
```

File này trả lời ba câu hội đồng chắc chắn hỏi:

- **Lỗi được gây ra thế nào?** Bằng lệnh thật lên hệ thống đang chạy: làm chậm đường tới database, làm chậm nhà cung cấp AI, làm chậm kho tệp, đóng băng một service (mục 1).
- **Đáp án lấy từ đâu?** Từ nhật ký của chính lệnh gây lỗi, không suy từ dữ liệu (mục 2). Một công cụ viết riêng đối chiếu lại với dữ liệu thô (mục 9).
- **Làm sao chắc AI không thấy đáp án?** Chương trình làm bảng số không đọc tệp đáp án, và có lệnh kiểm tự động (mục 7, 10).

**Kết quả:** cả 4 case C2, C3, C4, C6 chạy lại được ổn định. 10/10 chỗ của dataset v0 có run đạt. Gate M3 đạt theo ngoại lệ một người. Về sau, 22/22 run của kỳ thi thật cũng có đáp án hợp lệ. Pilot cũng sửa lại nhiều điều mà thiết kế đã đoán (mục 5.6).

**Bảng hồ sơ PR** (chỉ để tra):

| Tuần 14 | PR | Tuần 15 | PR |
| --- | --- | --- | --- |
| task-05 fault manifest | #84 | task-01 runner | #93 |
| task-06 `RunGroundTruth` | #86 | task-03 pilot | #95 |
| task-07 feature v0 | #87 | task-04 dataset v0 | #97 |
| | | task-05 feature v1 | #100 |
| | | task-06 protocol | #99 |
| | | task-08 Gate M3 | #96 |

---

## 1. Tuần 14 task-05: fault manifest và bộ chạy lịch

"Đề thi" phải viết ra được, chạy lại được, và biết chính xác nó xảy ra lúc nào. Task này làm hai thứ: một tệp mô tả bốn sự cố có đánh số phiên bản (**fault manifest**), và một chương trình bật/tắt sự cố đúng giây rồi ghi lại giờ thật.

### 1.1. Bốn sự cố được gây ra thế nào

Không có sự cố nào là "giả vờ". Hệ thống LMS chạy thật, người dùng giả lập đang dùng, và lệnh gây lỗi tác động thật lên nó.

| Case | Thủ phạm | Lệnh làm gì | Kéo dài |
| --- | --- | --- | --- |
| C2 | `course`, thành phần `course-postgres` | Làm mỗi lượt trả lời của database chậm thêm 200 ± 20 ms | 600 s |
| C3 | `ai`, thành phần `ai-llm-provider` | Làm nhà cung cấp AI trả lời sau **30–35 giây** | 900 s |
| C4 | `media`, thành phần `media-minio` | Làm kho tệp MinIO chậm thêm 300 ± 30 ms | 600 s |
| C6 | `identity` | Đóng băng tiến trình `identity` (`docker pause`) | 300 s |

Ba công cụ đứng sau bảng này:

- **toxiproxy** (C2, C4) là một trạm trung chuyển đặt giữa service và database hoặc kho tệp. Bình thường nó chuyển thẳng. Khi có lệnh, nó giữ mỗi gói trả lời thêm vài trăm mili giây.
- **LLM stub** (C3) là máy chủ đóng vai nhà cung cấp AI. Nó trễ 30 giây **cộng thêm** một số ngẫu nhiên từ 0 tới 5 giây, nên không bao giờ nhanh hơn 30 giây.
- **`docker pause`** (C6) đóng băng tiến trình: `identity` vẫn "có mặt" nhưng không trả lời ai.

**Hai quyết định cần nhớ:**

- **C3 trễ 30–35 giây chứ không lâu hơn**, vì LMS cho phép chờ AI tối đa 240 giây. Trễ dưới mức đó thì job AI **chậm** chứ không thất bại. Đây là kiểu sự cố khó thấy hơn: không có dòng lỗi nào.
- **C6 cần thẻ service có hạn 60 giây.** Các service gọi nhau bằng thẻ do `identity` cấp ([`02`](02-basic-concepts.md) mục 5.3). Hạn mặc định dài 600 giây, nên `identity` chết rồi mà `gateway` vẫn dùng thẻ cũ rất lâu, triệu chứng không kịp lộ. Rút hạn (TTL) còn 60 giây thì triệu chứng lộ trong 300 giây gây lỗi.

Manifest có hai phiên bản. Bản 1 là dự đoán ban đầu. Bản 2 chốt sau pilot, chỉ khác ở C3: kéo từ 600 lên 900 giây (lý do ở mục 5.4). Bảng trên là bản 2.

**Vị trí của lỗi trong một run 48 phút (2.880 giây):** 360 giây đầu là khởi động, không chấm. Lỗi mặc định bật ở giây 1.080. Sau khi gỡ, phải còn ít nhất 600 giây để hệ thống hồi phục.

### 1.2. Bộ chạy lịch `fault-schedule.mjs`

Chương trình này chờ tới mốc, bật lỗi, chờ hết thời lượng, rồi gỡ. Trước đó nó kiểm điều kiện cần có (**precheck**), ví dụ hỏi thẳng container `identity` xem hạn thẻ có đúng 60 giây không. Mỗi việc được ghi một dòng kèm giờ UTC thật. Đây là hai dòng thật (rút gọn) của một run C2 trong kỳ thi:

```text
{"ts":"2026-12-02T19:10:48.838Z","event":"fault.activate",  "case_id":"C2","drift_ms":1,"ok":true, ...}
{"ts":"2026-12-02T19:20:48.815Z","event":"fault.deactivate","case_id":"C2","drift_ms":0,"ok":true, ...}
```

`drift_ms` là độ lệch giữa giờ định làm và giờ bắt đầu làm: 1 mili giây. Hai mốc `ts` này về sau trở thành `fault_start` và `fault_end` trong đáp án.

**Vì sao ghi giờ thật chứ không ghi "giây thứ 1.080".** Metric, trace và log đều đóng dấu theo đồng hồ thật. Đáp án dùng cùng loại đồng hồ thì ghép được ngay với dữ liệu, không phải cộng thêm một mốc có thể lệch.

**Luôn gỡ lỗi.** Bật được một nửa rồi hỏng thì gỡ ngay. Bấm dừng giữa chừng cũng gỡ trước khi thoát. Nếu một lỗi sót sang run sau, run đó sẽ có triệu chứng mà đáp án không ghi, tức là đáp án sai.

**`--align-peak`: đặt lỗi đúng lúc đông nhất.** Chương trình đọc kế hoạch traffic, dò từng bước 30 giây, và chọn khoảng thời gian có nhiều phiên bắt đầu nhất. Mục đích là xem detector có nhầm "đông người" với "có sự cố" không, và lỗi có đổi tính chất khi đông không. Mục 5.3 cho thấy C2 đổi hẳn.

### 1.3. Chạy thử 18/11/2026

Chạy lần lượt cả bốn case trong một run 15 phút với traffic đơn giản, mỗi lỗi 120–150 giây. Mọi lệnh thành công, lệch mốc 0–1 ms. Độ trễ trung bình của thành phần bị gây lỗi:

| Case | Trước lỗi | Trong lỗi |
| --- | --- | --- |
| C2 | 1,9 ms | 373 ms |
| C4 | 1,3 ms | 369 ms |
| C3 | 1,2 ms | 31,6 s (chỉ **3 lời gọi**) |
| C6 | CPU của `identity` vẫn tăng | CPU đứng yên; gateway bắt đầu trả lỗi sau khoảng 70 giây |

**Ba điều rút ra:**

- Thẻ hạn 60 giây làm khoảng 0,05% request nhận lỗi 401 giả, kể cả khi không có sự cố. Vì vậy hạn này được đặt cho **mọi** run thí nghiệm. Nếu chỉ đặt cho run C6 thì run khỏe và run lỗi khác cấu hình, và AI có thể học nhầm khác biệt đó.
- C3 chỉ có 3 lời gọi, vừa đủ để kết luận. Đây là dấu hiệu sớm cho thấy C3 cần kéo dài.
- C4 không chạm tới bước người dùng gửi tệp thẳng lên kho. Nó chỉ làm chậm phần `media` và `media-worker` làm việc với kho.

---

## 2. Tuần 14 task-06: `RunGroundTruth`, đáp án niêm phong của mỗi run

Mỗi run có một tệp `ground-truth.json` ghi: chạy tải gì, gây lỗi gì, bật và tắt lúc nào, thủ phạm là ai, và **run có hợp lệ để chấm không**. Đáp án được làm từ lệnh gây lỗi, không từ dữ liệu quan sát.

**Đáp án thật của một run C2 trong kỳ thi** (rút gọn):

```text
run_id                test-c2-normal-mixed-s3001-20261202t185200z
fault_type            dependency_latency
root_cause_service    course
root_cause_component  course-postgres
fault_start           2026-12-02T19:10:48.838Z     ◄── đúng ts của fault.activate ở mục 1.2
fault_end             2026-12-02T19:20:48.815Z     ◄── đúng ts của fault.deactivate
verification          trung bình 1,28 ms → 285,7 ms: đạt
run_status            valid
```

### 2.1. Mỗi trường lấy từ đâu

| Trường | Nguồn |
| --- | --- |
| Tải: profile, seed, giờ bắt đầu và kết thúc | Bản tóm tắt k6 ghi sau khi chạy (`k6-summary.json`), tức tải **đã chạy**, không phải tải định chạy |
| Loại lỗi, thủ phạm | Fault manifest |
| `fault_start`, `fault_end` | Giờ của lệnh bật và gỡ **thành công** trong nhật ký |
| Triệu chứng và đường lan dự kiến | Viết tay cho từng case trong `ground_truth/cases.py` |
| Khoảng chờ cho phép của C6 | 0 tới 90 giây, bằng hạn thẻ (đọc từ container thật) cộng 30 giây. Số 30 là giả định |

**Vì sao không lấy mốc lỗi từ lúc dữ liệu bắt đầu xấu.** Detector cũng nhìn vào dữ liệu để tìm lúc bắt đầu xấu. Nếu đáp án cũng làm theo cách đó thì detector "khớp đáp án" là chuyện đương nhiên, giống chấm bài bằng chính bài làm. Lấy giờ của lệnh thì đáp án độc lập với mọi thuật toán.

### 2.2. Kiểm chứng: lỗi có thật sự gây triệu chứng không

Lệnh chạy thành công chưa chắc sự cố đã xảy ra. Ví dụ ở C3, nếu không ai dùng tính năng AI trong lúc đó thì nhà cung cấp AI chậm cũng chẳng ai thấy. Vì vậy mỗi run lỗi phải qua bước kiểm `verification_checks` trên metric đã thu:

- **C2, C3, C4:** độ trễ trung bình của thành phần thủ phạm trong lúc lỗi phải **gấp ít nhất 2 lần** mức 300 giây trước đó, và có **ít nhất 3 lời gọi**. Bỏ 15 giây đầu và bỏ lời gọi thăm dò. Nếu trước lỗi không có lời gọi nào để so (hay gặp ở C3), thì trong lỗi phải từ 0,1 giây trở lên.
- **C6:** bộ đếm CPU của `identity` có tăng trước lỗi và **đứng yên** trong lúc lỗi. Đồng thời lỗi xin thẻ của gateway phải tăng trong vòng 90 giây.

**Ví dụ với run C2 ở trên:** trước lỗi có 1.082 lời gọi, trung bình 1,28 ms. Trong lỗi có 7.825 lời gọi, trung bình 285,7 ms. Gấp khoảng 223 lần, đạt.

**Vì sao C6 nhìn "bộ đếm có tăng không" thay vì "còn có số liệu không".** Khi một service dừng, bộ thu telemetry vẫn phát lại giá trị cuối thêm khoảng 5 phút. Giống đồng hồ điện: mặt đồng hồ vẫn hiện số, nhưng số không nhảy thì nhà đã mất điện.

### 2.3. Trạng thái run

| `run_status` | Khi nào |
| --- | --- |
| `failed` | Tải không chạy được |
| `invalid` | Điều kiện trước run không đạt; bật hoặc gỡ lỗi không trọn; bị ngắt; lỗi nằm ngoài khoảng có tải; kiểm chứng không đạt hoặc chưa chạy |
| `valid` | Còn lại |

Run `invalid` bị **loại khỏi phép chấm**, không tính là AI bỏ sót. Nếu không, một lần gây lỗi hụt sẽ thành điểm trừ oan cho mọi phương pháp.

Cách loại này cũng không "chọn run dễ cho AI". Kiểm chứng chỉ đòi triệu chứng **tối thiểu ở chính thủ phạm**, không đòi sự cố phải lan rộng hay dễ thấy.

### 2.4. Triệu chứng và đường lan ghi trong đáp án

Đường lan là chuỗi service bị ảnh hưởng, đi từ thủ phạm ra ngoài. Bảng dưới là bản hiện hành trong `cases.py`:

| Case | Triệu chứng | Đường lan |
| --- | --- | --- |
| C2 | Mọi truy vấn của `course` chậm, không có dòng lỗi (ngày thường) | `course-postgres → course → gateway-course → gateway` |
| C3 | Job AI chạy lâu ở `ai-worker` | `ai-llm-provider → ai-worker` |
| C4 | Upload, đọc tệp, tạo ảnh thu nhỏ chậm | `media-minio → media → media-worker → gateway-media → gateway` |
| C6 | Đăng nhập lỗi ngay; sau một khoảng yên lặng mọi trang qua gateway lỗi | `identity → gateway-identity-token → gateway → <worker>-identity-token` |

Các tên dạng `gateway-course` là tên của **cạnh gọi**: gateway gọi sang `course`.

Bản tuần 14 là dự đoán trước khi chạy thử. C3 ban đầu được đoán là lan tới tận `course` và `gateway`; pilot không thấy điều đó nên đường lan được thu lại còn hai chặng. Ở C6, nhánh worker vẫn ghi trong đáp án nhưng pilot chưa xác nhận được (mục 5.2).

---

## 3. Tuần 14 task-07: feature pipeline v0

Detector không đọc được hàng triệu dòng metric, trace, log thô. Cần gom chúng thành bảng: mỗi dòng là một service trong một khoảng thời gian, mỗi cột là một con số như "bao nhiêu request/giây", "chậm bao nhiêu". Các con số đó gọi là **feature**. Ngay từ bản đầu, chương trình này **không đọc** đáp án, fault manifest hay nhật ký tải.

- **Khoảng thời gian (cửa sổ, ô):** dài 60 giây, trượt mỗi 15 giây. Hai ô kề nhau chồng lên nhau 45 giây.
- **Bảng service:** mỗi dòng là một ô × một trong 11 service. Cột gồm tốc độ request, tỉ lệ lỗi, độ trễ, CPU, bộ nhớ, tỉ lệ lỗi trong trace và log.
- **Bảng cạnh:** mỗi dòng là một ô × một mối gọi, ví dụ `course → course-postgres`. Số liệu lấy từ metric vì metric đếm đủ mọi lời gọi, còn trace có thể bị cắt bớt khi xuất.

**"Không đo được" khác "đo được bằng 0".** Cột `telemetry_silent` bật lên khi một service từng hoạt động mà bộ đếm CPU không tăng suốt cả ô. Khi đó các cột khác để **trống**, không ghi 0. Nếu ghi 0, detector sẽ tưởng service đang rảnh, trong khi nó đã chết.

Kết quả trên run chạy thử 15 phút: thủ phạm của cả bốn case hiện rõ trong bảng.

| Case | Cột | Trước lỗi → trong lỗi (trung vị) |
| --- | --- | --- |
| C2 | Độ trễ `course → course-postgres` | 1,3 ms → 377 ms |
| C4 | Độ trễ `media → media-minio` | 1,2 ms → 365 ms |
| C3 | Độ trễ `ai-worker → ai-llm-provider` | 1,2 ms → 31,7 s |
| C6 | Tỉ lệ lỗi `gateway → gateway-identity-token` | 0 → 1,0; `identity` im lặng ở 6 ô |

v0 còn hai lỗ hổng: có chỗ "nhìn thấy tương lai", và ghi 0 khi thiếu dữ liệu. Tuần 15 sửa ở v1 (mục 7).

---

## 4. Tuần 15 task-01: runner một lệnh và dòng thời gian một run

Một run gồm hơn mười bước, chạy tay thì sớm muộn cũng quên hoặc nhầm. **Runner** là chương trình chạy trọn một run bằng một lệnh, theo một "phiếu đặt hàng" viết sẵn, và ghi mọi run vào một cuốn sổ chỉ được viết thêm.

### 4.1. Run spec, `run_id`, ledger

- **Run spec** là phiếu đặt hàng: tập nào (train, validation, test), tải gì, seed bao nhiêu, gây lỗi gì, lúc nào. Runner xóa các biến môi trường có sẵn trong máy trước khi chạy, để không lẫn cấu hình.
- **`run_id`** là tên duy nhất của run, đọc là biết nội dung: `validation-c4-normal-mixed-s2001-20261123t203506z` là tập validation, case C4, tải ngày thường, seed 2001, chạy lúc 20:35:06 UTC. Mỗi tập có khoảng seed riêng (pilot 1–999, train 1000–1999, validation 2000–2999, test 3000–3999); sai khoảng thì runner từ chối.
- **Ledger** (`ledger.jsonl`) là sổ nhật ký, như sổ phòng thí nghiệm không được xé trang. Mỗi run có một dòng lúc bắt đầu và một dòng lúc kết thúc. Run chết đột ngột chỉ có dòng bắt đầu, nên vẫn lộ ra khi soát. Chạy lại phải dùng `run_id` mới và ghi rõ thay cho run nào.

| Ledger | Số run | Chạy xong | Hỏng | Bị ngắt |
| --- | ---: | ---: | ---: | ---: |
| Lúc niêm phong kỳ thi (`599f9a0`) | 40 | 31 | 6 | 3 |
| Hiện tại trên `main` | 63 | 53 | 6 | 4 |

Chênh lệch 23 run là đợt chạy tập test: 22 run được chấm và 1 run bị ngắt rồi chạy lại.

### 4.2. Dòng thời gian một run

**Trước khi bắt đầu**, runner kiểm: người chạy đã xác nhận cho xóa dữ liệu cũ, tên run chưa dùng, không có run khác đang chạy, RAM trống từ 4.000 MB, đĩa trống từ 5.000 MB. Trượt điều nào thì dừng, không tạo gì.

| Bước | Làm gì | Mất bao lâu |
| --- | --- | --- |
| 1. Reset | Xóa sạch dữ liệu, dựng lại cả hệ thống, chờ 13 container báo khỏe | khoảng 29 s (image có sẵn) |
| 2. Dữ liệu mẫu | Nạp cùng một bộ tài khoản, khóa học | |
| 3. Kiểm môi trường | Hạn thẻ đúng 60 s, không còn lỗi sót | vài giây |
| 4. Tải + lịch lỗi | k6 chạy 48 phút; lỗi bật tắt song song theo lịch | 2.880 s |
| 5. Gỡ lỗi | Luôn chạy, kể cả khi bị ngắt | vài giây |
| 6. Gate thực thi | Chấm đạt/trượt: mọi bước trên thành công, k6 không rơi phiên | |
| 7. Export | Chép metric, trace, log ra tệp | 9–17 phút (ngày thường), 60–80 phút (cao điểm, theo bản export tuần 15) |
| 8. Kiểm chất lượng | Ghi `pass`, `partial` hoặc `fail` | |
| 9. Đáp án | Tạo `ground-truth.json` và kiểm chứng | |
| 10. Feature | Tạo bảng số | khoảng 1 phút |
| 11. Ghi sổ | Lý lịch run (`run-manifest.json`), dòng kết thúc trong ledger | |

**Bên trong 48 phút tải** (lịch mặc định):

```text
giây  0 ────── 360 ──────────── 1.080 ═══ lỗi ═══╗ ─────── hồi phục ─────── 2.880
      khởi động   bình thường        C2 600 s → 1.680   còn 1.200 s
      (bỏ)        720 s              C3 900 s → 1.980   còn   900 s
                                     C4 600 s → 1.680   còn 1.200 s
                                     C6 300 s → 1.380   còn 1.500 s
```

720 giây "bình thường" trước lỗi có hai công dụng: làm mốc so sánh cho bước kiểm đáp án (cần 300 giây) và làm đoạn tham chiếu cho hai baseline SimpleRCA và BARO (cần 600 giây).

**Tổng thời gian:** khoảng 1 giờ tới 1 giờ 9 phút cho run ngày thường. Run cao điểm lâu hơn vì export nhiều trace: 1,5 tới hơn 2 giờ.

**Vì sao phải export ngay.** Bước reset của run sau xóa sạch dữ liệu của run trước, và kho telemetry cũng chỉ giữ 24 giờ.

**Khi bị ngắt giữa chừng:** runner dừng k6 cho kịp ghi tóm tắt, gỡ lỗi, ghi trạng thái `aborted` vào sổ và giữ lại những gì đã có.

### 4.3. Bằng chứng ngày 19/11/2026

| Run | Chuyện gì xảy ra | Kết luận |
| --- | --- | --- |
| Run khỏe, seed 11 | Đủ mọi bước trong 68 phút. Xuất log bị quá hạn vì máy hết bộ nhớ | Tăng thời gian chờ khi export |
| C2, seed 12 | Lỗi bật đúng lúc (lệch 31 ms), database 1,1 → 288 ms. Nhưng k6 rơi 1 phiên admin | Gate đánh trượt, run không dùng. Tăng số người ảo dựng sẵn |
| C2, seed 13 | Cố ý ngắt 60 giây sau khi lỗi bật | Lỗi được gỡ, sổ ghi `aborted`, đáp án `invalid`: đúng thiết kế |

Hai run đầu tiên trong ngày hỏng vì chưa nạp dữ liệu mẫu. Chúng vẫn nằm trong sổ.

**Vì sao rơi một phiên cũng trượt.** Rơi phiên nghĩa là tải thật khác với tải ghi trong lý lịch. Khi đó không còn chắc hai run "cùng tải" có thật sự cùng tải.

---

## 5. Tuần 15 task-03: pilot 4 case MVP

Trước khi thi thật phải thi thử. **Pilot** là chạy thật từng case dưới tải bán thực để trả lời: sự cố có xảy ra như đã nghĩ không, sau bao lâu thì thấy triệu chứng, và lỗi cần kéo dài bao nhiêu. Kết quả: cả 4 case chạy được, nhưng 3/4 case diễn ra khác thiết kế.

### 5.1. Thiết lập

- **9 run pilot:** mỗi case một run theo lịch mặc định, mỗi case một run trùng cao điểm, và một run khỏe để đối chứng. Run pilot **không thuộc bộ dữ liệu**, không vào kết quả cuối.
- **Bộ đo triệu chứng:** với từng tín hiệu, tìm lúc đầu tiên nó vượt ngưỡng: độ trễ gấp ít nhất 2 lần **và** tăng ít nhất 50 ms so với 300 giây trước lỗi. Phải vượt ở hai ô 15 giây liên tiếp mới tính, để bỏ qua những cú nhảy lẻ.
- **Run khỏe đối chứng:** chạy bộ đo này trên run không có lỗi, 38 tín hiệu không lần nào báo (36 không vượt ngưỡng, 2 không có lời gọi). Nghĩa là những gì đo được ở run lỗi **không phải dao động tự nhiên** của tải.

### 5.2. C6: đóng băng `identity`

**Chuyện xảy ra.** `identity` bị đóng băng. Người đăng nhập chờ 5 giây rồi nhận lỗi. Người đã đăng nhập vẫn dùng bình thường thêm một lúc, vì gateway còn thẻ cũ. Thẻ hết hạn, gateway xin thẻ mới không được, và **mọi** trang đều lỗi. Lúc này service nào trông cũng hỏng, trừ thủ phạm: `identity` chỉ im lặng.

**Số đo (lịch mặc định):**

- Lỗi xin thẻ đầu tiên xuất hiện sau **10 giây**, metric thấy sau 20 giây. Lúc cao điểm là 1,2 và 10 giây.
- 889/892 trace lỗi **dừng ở gateway**, không đi tới service đích. Người truy vết thủ công mở trace ra sẽ thấy gateway hỏng, không thấy `identity`.
- 295 phiên không đăng nhập được. 9,7% request của cả run bị lỗi.

**Khoảng yên lặng** là thời gian từ lúc `identity` dừng tới lỗi xin thẻ đầu tiên của gateway: **10–20 giây, không phải 70–74 giây** như lần chạy thử tuần 13. Hai con số khác nhau do thời điểm. Lỗi chỉ lộ khi gateway phải xin thẻ mới. Nếu lúc `identity` dừng thẻ đã cũ, gateway xin lại ngay và lỗi lộ sớm. Nếu thẻ vừa mới lấy, lỗi lộ muộn. Đáp án cho phép 0–90 giây nên bao được cả hai.

Lỗi xin thẻ đầu tiên chưa chắc đã chạm tới người dùng. Trong khoảng giây 17–36, vẫn có 3 request tới được `course` bằng thẻ cũ còn hạn.

**Đừng nhầm hai thứ cùng gọi là "im lặng":**

| | Khoảng yên lặng | `telemetry_silent` |
| --- | --- | --- |
| Nghĩa | Từ lúc `identity` dừng tới lỗi xin thẻ đầu tiên ở gateway | Bộ đếm CPU của `identity` ngừng tăng |
| Độ dài | 10–20 giây; 1,2–10 giây lúc cao điểm | Gần bằng thời gian đóng băng: 305–310 giây |

Trong 9 run pilot, chỉ hai run C6 có cờ `telemetry_silent`, không run nào bị gắn nhầm.

**Điều chưa xác nhận.** Thiết kế đoán các worker cũng dần mất thẻ. Pilot chỉ thấy đúng 1 lỗi ở `ai-worker`, chưa đủ để coi là triệu chứng.

### 5.3. C2: database của `course` chậm

**Ngày thường (`normal-mixed`): chậm, không lỗi.** Truy vấn trung bình từ 1,3 lên 289 ms, và triệu chứng lộ sau 10 giây. Không có dòng lỗi nào. Chỉ 2 phiên bỏ đi vì mất kiên nhẫn.

**Lúc cao điểm (`healthy-spike`): sự cố đổi hẳn tính chất.** Cùng một lệnh gây lỗi, nhưng 75–81% request thất bại.

Cơ chế: `course` có một số đường nối cố định tới database, gọi là **pool kết nối**, giống một tổng đài có số máy hữu hạn. Mỗi truy vấn chậm giữ máy lâu hơn. Khi đông người, mọi máy đều bận và truy vấn phải xếp hàng. Thời gian chờ (trung vị) lên tới **60,7 giây**. Gateway chỉ chờ 5 giây rồi trả lỗi 504. Tệ hơn, `course` vẫn chạy tiếp những truy vấn mà gateway đã bỏ, nên hàng đợi không vơi. Khi gỡ lỗi, hệ thống hồi phục trong 1–2 phút.

**Xử lý.** Cường độ giữ nguyên. Đáp án kỳ vọng của C2 ở cao điểm ghi thêm lỗi 504. Dữ liệu không có metric về pool, nên không phân biệt được "pool cạn" với "database chậm".

**Một vấn đề về trace.** Run cao điểm này sinh quá nhiều trace. Công cụ export tìm được 50.923 trace, loại 16.095 trace thăm dò sức khỏe, còn 34.828. Ngân sách lúc đó chỉ 20.000, nên 14.828 trace (43%) bị bỏ. Ngoài ra có những trace chưa từng được tìm thấy, vì Tempo giới hạn số kết quả mỗi lần tìm. Vấn đề này được sửa ở tuần 19 ([`17`](17-week-19-freeze-and-preregistration.md) mục 3.2).

### 5.4. C3: nhà cung cấp AI chậm

**Chuyện xảy ra.** Giảng viên nhờ AI soạn bài. Việc này được xếp vào hàng đợi, `ai-worker` lấy ra và gọi nhà cung cấp AI. Bình thường gần như tức thì, giờ mất 30–35 giây. Job dồn lại trong hàng đợi. Nhưng job **vẫn xong**, vì 35 giây còn xa giới hạn 240 giây. Không có lỗi, không có trang nào chậm; giảng viên chỉ thấy phải chờ.

**Triệu chứng đến muộn vì ít người dùng AI.** Trước khi nhờ AI, giảng viên phải tạo khóa, tạo bài, tải tài liệu, mất 3–4 phút. Ở lịch mặc định, job AI đầu tiên đến 264 giây sau khi bật lỗi. Triệu chứng lộ ở giây **275** (hàng đợi dồn) và **305** (lời gọi chậm). Lúc cao điểm là 70 và 100 giây.

**Vì sao kéo từ 600 lên 900 giây.** Trong 8 run pilot, job AI đầu tiên đến sau 14, 24, 111, 230, 264, 291, 329 và 458 giây (số cuối là run C6, nơi giảng viên bị chặn đăng nhập). Lấy trường hợp 329 giây: cộng 30 giây chờ AI và khoảng 40 giây để phát hiện thì đã tới giây 400. Với 600 giây chỉ còn khoảng 3 phút để quan sát; với 900 giây còn khoảng 8 phút.

**Đường lan được thu hẹp** còn `ai-llm-provider → ai-worker`. Các service `ai`, `course`, `gateway` không có triệu chứng.

**Sự cố phụ:** Tempo (kho trace) hết bộ nhớ giữa lúc export và bị hệ điều hành tắt. Giới hạn bộ nhớ được nâng lên 1,5 GiB.

### 5.5. C4: kho tệp chậm

**Chuyện xảy ra.** Mọi thao tác với kho tệp mất thêm khoảng 300 ms. Tải lên chậm, tạo ảnh thu nhỏ chậm, nhưng không hỏng.

**Triệu chứng đến muộn vì ít người tải tệp:** 100 giây ở `media`, 110 giây ở gateway, 155 giây ở `media-worker`. Lúc cao điểm là 25, 35 và 25 giây. Độ trễ này do **lượt tải tệp đầu tiên đến muộn**, không do lỗi khởi phát chậm.

**Chuỗi "tệp biến mất" bị bỏ.** Thiết kế ban đầu đoán: tệp kẹt ở trạng thái chờ, rồi job dọn dẹp tưởng là rác và xóa mất. Điều đó không thể xảy ra trong một run 48 phút, vì ba lý do:

- job dọn chạy ở phút 4, trước khi có lỗi;
- tệp chỉ bị coi là bỏ dở sau 30 phút, trong khi từ lúc bật lỗi tới hết run chỉ còn 30 phút;
- trễ 300 ms làm tải tệp chậm chứ không hỏng.

**Bài học về nhiễu.** Hệ thống tự thăm dò kho tệp vài giây một lần để kiểm sức khỏe. Lời gọi thăm dò này cũng chậm ngay khi bật lỗi. Nếu tính cả nó, C4 sẽ có "triệu chứng" tức thì mà không người dùng nào gặp. Tuần 15 thêm bộ lọc để bỏ các lời gọi này (mục 7.1).

### 5.6. Thiết kế đoán gì, thực tế ra sao

| Case | Thiết kế đoán | Pilot thấy |
| --- | --- | --- |
| C2 | Mọi thao tác chậm, không lỗi | Đúng ở ngày thường. Ở cao điểm thành cạn pool, 75–81% request 504 |
| C3 | Job có thể thất bại, `course` lỗi muộn | Job chậm nhưng vẫn xong. Chỉ lan tới `ai-worker`. Cần kéo dài 900 s |
| C4 | Tệp vừa tải lên biến mất | Tải tệp và tạo ảnh thu nhỏ chậm. Không mất tệp |
| C6 | Yên lặng 70–74 s, worker hỏng dần | Yên lặng 10–20 s. Nhánh worker chưa xác nhận |

Cả 4 case đủ điều kiện vào kỳ thi thật: gây lại được, có tín hiệu bắt buộc, đáp án hợp lệ, tham số đã chốt. Ba case dự phòng C1, C5, C7 không vào vì chưa có công cụ gây lỗi.

**Kiểm lỗi có kéo dài đủ không.** Nếu gỡ lỗi quá sớm, triệu chứng chưa kịp lộ thì mọi detector đều trượt, và đó là lỗi của đề chứ không phải của AI. Quy tắc: thời lượng lỗi phải lớn hơn độ trễ triệu chứng dài nhất, cộng 10 giây thu thập, cộng 135 giây (thời gian lâu nhất một detector được phép cần để báo, mục 8.2).

| Case | Cần tối thiểu | Thời lượng đã chốt |
| --- | --- | --- |
| C2 | 300 + 10 + 135 = 445 s | 600 s |
| C3 | 329 + 35 + 10 + 135 = 509 s | 900 s |
| C4 | 155 + 10 + 135 = 300 s | 600 s |
| C6 | 20 + 10 + 135 = 165 s | 300 s |

(C2 lấy 300 giây vì tín hiệu xa nhất, `ai-worker` gọi `course` chậm, chỉ lộ khi có job AI. C3 cộng 35 giây chờ AI.)

---

## 6. Tuần 15 task-04: dataset v0

AI cần hai loại dữ liệu trước khi thi: **train** (run khỏe, để học thế nào là bình thường) và **validation** (có cả khỏe lẫn lỗi, để chọn ngưỡng). Dataset v0 gồm 10 run như vậy. Điều quan trọng nhất là chúng không được dính tới tập **test** dùng để thi thật.

### 6.1. Luật chia ngày log `day-split-v1`

Traffic lấy từ ngày thật trong log Moodle. Nếu cùng một ngày vừa để luyện vừa để thi thì AI đã "thấy trước" nhịp tải của đề. Vì vậy các ngày được chia cho ba tập, không ngày nào chung.

- **Chia kiểu chọn đội bóng.** Xếp 60 ngày từ đông tới vắng, rồi lần lượt phát cho test, validation, train, train, validation, test… Mỗi tập được 20 ngày và không tập nào toàn ngày đông.
- **Vì sao không cắt ba khối liền nhau.** Càng về sau học kỳ càng đông: 20 ngày đầu cao nhất 832 phiên, ngày 40 có 1.376. Cắt khối thì ba tập có mức tải rất khác nhau.
- **Ngày đông nhất (ngày 40) rơi vào test.** Như vậy báo động giả được đo ở lúc tải cao nhất, tức là làm khó cho phương pháp chứ không làm dễ.
- 31 ngày giữ kín của log không vào tập nào, chỉ để kiểm độ thực ([`12`](12-week-13-15-semi-real-workload.md) mục 2.4).

Luật được viết vào code **trước** khi sinh kế hoạch. Kế hoạch validation ngày thường sau đó có đỉnh vượt trần tải đã đặt. Nhóm không đổi luật chọn ngày mà giữ kế hoạch kèm một điều kiện (chi tiết ở [`12`](12-week-13-15-semi-real-workload.md) mục 7.4).

### 6.2. Seed và slot

**Slot** là một "chỗ ngồi" trong kỳ thi: tập nào, case nào, profile nào, seed nào. Mỗi slot chỉ nhận một run.

| Tập | Slot | Profile | Seed |
| --- | --- | --- | --- |
| train | 2 khỏe | `normal-mixed` | 1001, 1002 |
| train | 2 khỏe | `healthy-spike` | 1003, 1004 |
| validation | 1 khỏe | `normal-mixed` | 2002 |
| validation | 1 khỏe | `healthy-spike` | 2003 |
| validation | C2, C3, C4, C6 | `normal-mixed` (C2 đặt vào lúc đông nhất) | **cùng** 2001 |

- **Bốn case dùng chung một seed**, để khác biệt giữa các case chỉ đến từ lỗi, không từ tải.
- **Run chạy lại phải giữ seed của slot.** Nếu được đổi seed, có thể chạy lại tới khi gặp tải dễ.
- **Tập test** được khai báo ở đây nhưng chưa chạy. Tuần 19 thay phần này bằng `dataset-v1` có 22 slot, giữ nguyên train và validation.

### 6.3. Kết quả

Hàng đợi chạy từ 23/11 tới 24/11/2026, mỗi lúc một run. **10/10 slot có run đạt**: thực thi đạt, đáp án hợp lệ, chất lượng dữ liệu được nhận.

- **Độ phủ trace** (số trace tìm được chia số request k6 đã gửi) là 0,989–0,996, trên mức tối thiểu 0,98.
- **Một run chỉ giữ 52,5% trace:** run khỏe cao điểm của validation, vì ngân sách export lúc đó là 20.000 trace. Sau run này ngân sách được nâng lên 60.000.

### 6.4. Sáu run không giữ slot

- **Năm run hỏng trước khi có tải.** Thư mục làm việc mới chưa cài thư viện. Chúng được chạy lại bằng `run_id` mới. Luật "hỏng trước khi có tải thì không tính là run bị thay" được đặt **sau khi** việc này xảy ra, và tài liệu ghi rõ điều đó.
- **Một run train bị ngắt chủ động** sau khoảng 14 phút, để dùng ngân sách trace mới. Protocol chỉ cho chạy lại khi run trượt gate, nên đây là **lệch luật** và được ghi là lệch luật. Quyết định đưa ra trước khi run có bất kỳ kết quả nào.

Run giữ 52,5% trace thì **không** được thay. Nó đã đạt gate, và chạy lại một run đã đạt là chọn dữ liệu. Hệ quả được ghi trước: báo động giả của detector dùng trace trên run đó đo trên một phần dữ liệu.

### 6.5. Kiểm tự động `check-dataset.mjs`

Lệnh này soát bộ dữ liệu theo các luật trên và báo lỗi khi:

- hai tập có chung ngày log, seed hoặc `run_id`; hoặc có ngày thuộc phần giữ kín;
- run không chạy đúng kế hoạch của tập (so bằng sha256);
- run giữ slot chưa đạt gate, hoặc đáp án không `valid`;
- có run lỗi lọt vào train;
- tập test đã bị chạy trước giờ thi.

Giới hạn tự nhận: lệnh không phát hiện được một run chạy lại mà người làm không khai. Việc đó phải soát bằng mắt trong ledger.

---

## 7. Tuần 15 task-05: feature v1 chống lộ đề

**Lộ đề** (leakage) là khi AI có được thông tin mà lúc vận hành thật nó không thể có. Kết quả sẽ đẹp giả tạo. Bản v1 chặn ba đường lộ: nhìn thấy tương lai, học từ tập chấm, và cột đáp án lọt vào bảng số.

### 7.1. Thay đổi so với v0

**Đường lộ 1: nhìn thấy tương lai.** Có hai chỗ.

*Chỗ thứ nhất: trace.* Ví dụ minh họa: một lời gọi bắt đầu lúc 10:00:50, thất bại lúc 10:01:05. Ô thời gian là 10:00:00–10:01:00. Bản v0 xếp lời gọi vào ô này theo lúc **bắt đầu**, nên ô "biết" có lỗi trước khi lỗi xảy ra 5 giây. Bản v1 xếp theo lúc **kết thúc**, tức vào ô sau.

*Chỗ thứ hai: ô cuối chưa đủ dữ liệu.* Metric cần khoảng 10 giây, trace 3 giây, log 2 giây mới về tới kho. Nếu lệnh export hỏi kho trước khi dữ liệu về đủ, ô cuối trông như traffic tụt đột ngột. Bản v1 bỏ các ô kết thúc muộn hơn "giờ hỏi trừ 10 giây". Ví dụ thật ở run C2 của mục 2: lệnh export bắt đầu hỏi lúc 19:41:38,5, nên mốc cắt là 19:41:28,5 và 3 ô cuối bị bỏ.

**Các thay đổi khác:**

| Thay đổi | Vì sao |
| --- | --- |
| Bộ lọc nhiễu `noise.v1`: bỏ lời gọi thăm dò sức khỏe | Ở `scheduler`, toàn bộ 0,2 request/giây là thăm dò. Ở C4, lời gọi thăm dò cũng chậm theo (mục 5.5) |
| Thiếu cả một loại dữ liệu thì để trống, không ghi 0 | Số 0 sẽ bị học như quan sát thật |
| Đánh dấu các ô khởi động và các ô có trace bị cắt | Để bước học bỏ qua |
| Thêm bảng hàng đợi | Ở C3, job dồn trong hàng đợi, bảng cạnh gọi không thấy được |

### 7.2. Học "bình thường" chỉ trên train khỏe

**Đường lộ 2: học từ tập chấm.** Nếu "mức bình thường" được tính cả từ run test thì đề thi đã góp phần vào bài học.

Lệnh `fit-baseline` chỉ đọc các run train không có lỗi. Với mỗi con số của mỗi service, nó ghi lại mức giữa (trung vị) và mức dao động thường ngày (MAD). Validation và test chỉ được **áp** các mức này, không được học lại. Thiếu dữ liệu của một run train thì lệnh từ chối chạy, không âm thầm học trên tập nhỏ hơn.

Sau đó mỗi giá trị mới được đổi thành **robust z**, tức "lệch bao nhiêu lần mức dao động thường ngày":

```text
z = (giá trị − trung vị) ÷ (1,4826 × MAD)
```

Ví dụ minh họa: độ trễ thường ngày có trung vị 40 ms, MAD 2 ms. Hôm nay đo được 55 ms. z = (55 − 40) ÷ (1,4826 × 2) ≈ 5,1, nghĩa là lệch hơn 5 lần mức thường. Giải thích từ gốc ở [`02`](02-basic-concepts.md) mục 8.2.

Có những con số ở run khỏe không hề dao động, nên MAD bằng 0 và không chia được. Tuần 16 thêm luật thang dự phòng và mức sàn cho trường hợp này ([`14`](14-week-16-anomaly-detection.md) mục 8.2).

### 7.3. `check-leakage`: kiểm lộ đề tự động

**Đường lộ 3: cột đáp án lọt vào bảng số.** Lệnh `check-leakage` soát cả ba đường và báo lỗi khi:

- một run nằm ở hai tập;
- "mức bình thường" được học trên run không phải train khỏe, hoặc trên bộ dữ liệu khác;
- lý lịch của bước học không khớp sha256 của tệp thật;
- bảng số có cột mang đáp án: `fault_*`, `root_cause_*`, `expected_*`, `scenario_id`, `case_id`, `repeat_index`, `split`;
- các run dùng khác phiên bản feature, khác bộ lọc nhiễu hoặc khác độ dài ô;
- có ô vượt mốc cắt theo thời gian.

Mỗi loại vi phạm có một **test cố ý phạm luật** để chắc rằng lệnh bắt được. Người review còn bắt một lỗi của chính lệnh này: bản đầu **tin lý lịch tự khai**, nên phải sửa để đối chiếu với sha256 thật.

### 7.4. Số đo trên dataset v0

- Bảng số được tạo cho 10/10 run. Mỗi run 48 phút cho 191 ô, 2.101 dòng service, khoảng 7.000 dòng cạnh và 4.584 dòng hàng đợi.
- Xử lý một run mất khoảng 62 giây và 1,7 GB bộ nhớ.
- Mỗi run mất 2–3 ô cuối do luật cắt ở mục 7.1.
- `check-leakage` không báo lỗi. Sau kỳ thi thật, lệnh này chạy lại trên cả 32 run (10 train/validation và 22 test) và cũng không báo lỗi ([`19`](19-week-19-test-campaign-and-analysis.md) mục 2.3).

---

## 8. Tuần 15 task-06: protocol sau pilot, và loại E7

**Evaluation protocol** là quy chế chấm thi. Task này điền vào đó mọi con số rút ra từ pilot, **trước** khi có detector hay phương pháp tìm thủ phạm nào chạy trên validation. Mỗi con số ghi rõ lấy từ run pilot nào. Mốc chốt: 23/11/2026 lúc 21:20 (14:20 giờ UTC).

### 8.1. Mục 6.1.1: chín bảng giá trị đã chốt

| Bảng | Chốt gì |
| --- | --- |
| A. Lịch của một run | 2.880 s; khởi động 360 s; chấm từ giây 360 tới 2.880; thời lượng lỗi từng case |
| B. Tải | Trần tải; số run khỏe mỗi profile: train 2, validation 1, test 3 |
| C. Cường độ lỗi | Như bảng ở mục 1.1 |
| D. Độ trễ triệu chứng | Số đo pilot và phép kiểm thời lượng ở mục 5.6 |
| E. Thời gian chờ của LMS | Gateway 5 s, xin thẻ 3 s, AI 240 s |
| F. Thu thập và chất lượng | Bước metric 5 s, ngân sách trace, luật nhận run (xem dưới) |
| G. Lọc nhiễu | `noise.v1` cho mọi run và mọi phương pháp |
| H. Run trùng cao điểm | Cách đặt; ở test, mỗi case một run trên `healthy-spike` |
| I. Case vào kỳ thi | Bốn case, mỗi case 5 lần: 1 validation, 4 test |

**Luật nhận run có dữ liệu chưa trọn (bảng F).** Hiếm run nào dữ liệu hoàn hảo, nên phải viết trước thiếu tới đâu thì vẫn nhận:

- trace bị thiếu ở bước tìm kiếm thì nhận; nếu độ phủ dưới 0,98 thì chỉ loại phần chấm có dùng trace;
- trace bị bỏ vì hết ngân sách thì **chỉ** nhận ở run khỏe;
- log trùng không quá 0,1%;
- `identity` im lặng ở C6, nếu khoảng im lặng khớp với lúc gây lỗi.

**Chỗ phải nói thẳng về thứ tự.** Hai run khỏe validation chạy **trước** mốc chốt. Luật "nhận run khỏe bị bỏ trace vì ngân sách" được đặt **sau khi** thấy một trong hai run đó bị như vậy, và nhờ luật này run đó được nhận. Protocol ghi rõ điều này. Lập luận kèm theo: đây là luật về chất lượng dữ liệu, đặt khi chưa detector nào chạy, nên không thể chọn theo kết quả phát hiện.

### 8.2. Mục 6.1.2: tập ứng viên cho validation chọn

Detector có vài núm vặn. Nếu thử vô số cách vặn rồi chọn cách đẹp nhất thì dễ chọn trúng may rủi. Vì vậy danh sách cách vặn được viết trước:

- **Độ dài ô:** 30 hoặc 60 giây.
- **Persistence** (phải bất thường bao nhiêu ô liên tiếp mới báo): 3 hoặc 4 với ô 30 giây, 5 hoặc 6 với ô 60 giây.
- **Ngưỡng robust z:** 3, 4 hoặc 5.

Tổng cộng 2 × 2 × 3 = **12 cách**. Thời gian báo lâu nhất được phép là độ dài ô cộng (persistence − 1) × 15 giây. Với ô 60 giây và persistence 6: 60 + 5 × 15 = **135 giây**, chính là con số ở mục 5.6.

**Luật chọn cũng viết trước:** không quá 1 báo động giả mỗi giờ; trong số đạt, ưu tiên bắt được nhiều run lỗi nhất, rồi ít báo động giả hơn, rồi báo sớm hơn, rồi ngưỡng cao hơn.

**Vì sao chỉ 12 cách.** Validation chỉ có 4 run lỗi, nên tỉ lệ bắt được chỉ có 5 mức, từ 0/4 tới 4/4. Càng thử nhiều cách càng dễ có cách trúng cả 4 nhờ may.

Tuần 16 mở rộng danh sách này thành bản v2 ([`14`](14-week-16-anomaly-detection.md) mục 8).

### 8.3. E7 ra khỏi kế hoạch

E7 là thử nghiệm với người thật: họ có tìm ra sự cố nhanh hơn khi có báo cáo của AI không. Nhóm bỏ từ **19/11/2026**, vì ngoài hai thành viên không có ai tham gia. Người đã dựng hệ thống thì không hợp lệ, vì đã biết trước đáp án.

Hệ quả: phần so với truy vết thủ công dựa trên `base-manual-auto`, một chương trình làm theo quy trình của kỹ sư. Đồ án **không có số đo nào về người thật**.

---

## 9. Tuần 15 task-08: Gate M3 theo ngoại lệ một người

Đáp án do code của nhóm tạo ra. Nếu chính code đó sai thì mọi kết quả sau đều sai. Gate M3 là bước thanh tra: dựng lại mọi thứ từ đầu và kiểm đáp án bằng một đường khác.

Kế hoạch đòi hai thành viên đổi case cho nhau để kiểm. Giai đoạn này Bách làm một mình, nên gate làm theo ngoại lệ: kiểm bằng **một công cụ viết bằng ngôn ngữ khác, hỏi thẳng dữ liệu thô**. Đây là độc lập về **code**, không độc lập về **người**.

### 9.1. Cách làm

- **Dựng lại từ thư mục trống**, chỉ theo tài liệu hướng dẫn. Log Moodle tải lại từ nguồn công khai và khớp vân tay sha256. Kế hoạch traffic sinh lại cũng khớp sha256 đã ghi trong sổ.
- **Chạy 4 run lỗi**, mỗi case một run.
- **Danh sách tiêu chí được commit trước run đầu tiên** và không sửa sau đó.
- **Đối chiếu bằng `verify-raw-ground-truth.mjs`.** Công cụ này viết bằng JavaScript, không gọi code đáp án (viết bằng Python). Với mỗi run, nó tự hỏi bốn nguồn:
  1. Nhật ký lỗi: mốc trong đáp án có trùng giờ của lệnh không, thủ phạm có đúng không.
  2. Prometheus (metric): thủ phạm có chậm gấp 2 lần không, lệch đầu tiên có nằm trong lúc gây lỗi không.
  3. Tempo (trace): lời gọi của thủ phạm có chậm hoặc lỗi không.
  4. Loki (log), chỉ với C6: có dòng báo lỗi xin thẻ không.

### 9.2. Kết quả (23/11/2026)

| Case | Số phép kiểm đạt | Số đo từ dữ liệu thô |
| --- | --- | --- |
| C2 | 6/6 | Database 1,4 → 293 ms, lệch đầu tiên sau 5 s |
| C3 | 6/6 | 21 lời gọi AI, trung bình 32,3 s |
| C4 | 6/6 | Kho tệp 1,4 → 337 ms, lệch đầu tiên sau 120 s vì ít lượt tải tệp |
| C6 | 7/7 | CPU `identity` từ 5,46 s xuống 0; 873 lỗi xin thẻ; im lặng 310 s |

Mốc lỗi trong đáp án trùng nhật ký tuyệt đối (lệch 0 ms). **Không run nào phải chạy lại.**

Một chi tiết đáng nhớ ở C3: metric đếm 21 lời gọi còn trace thấy 23. Lý do là hàm đếm của Prometheus bỏ qua giá trị đầu tiên của một bộ đếm mới xuất hiện. Hai nguồn lệch nhau vì cách đếm, không phải vì mất dữ liệu.

**Giới hạn:**

- Một người vừa viết công cụ vừa chạy run.
- Bằng chứng C3 yếu hơn. Trước lỗi không có lời gọi AI nào để so, nên cả hai công cụ đều phải dùng luật dự phòng "từ 0,1 giây trở lên".
- Mốc so sánh của C4 mỏng (8 lời gọi), nhưng độ trễ tăng khoảng 250 lần nên kết luận vững.

Công cụ này về sau được chạy cho **cả 16 run lỗi của kỳ thi thật**, và đạt 16/16.

---

## 10. Chống lộ đề và giữ đáp án đúng: tổng hợp

Không có một chốt chặn duy nhất. Mỗi bước chặn một kiểu sai khác nhau. Đây là bảng nên thuộc khi bảo vệ.

| Rủi ro | Cách chặn | Ở bước |
| --- | --- | --- |
| Đáp án lệch giờ thật | Ghi giờ UTC của chính lệnh gây lỗi | 1 |
| Lỗi sót sang run sau | Luôn gỡ lỗi; reset sạch trước mỗi run | 1, 4 |
| Đáp án làm từ chính tín hiệu detector dùng | Mốc lỗi lấy từ nhật ký lệnh | 2 |
| Gây lỗi hụt bị tính là "AI trượt" | Kiểm chứng; run hụt thành `invalid` và bị loại | 2 |
| Giấu run hỏng, chạy lại tới khi đẹp | Ledger chỉ ghi thêm; chỉ thay run trượt gate; giữ nguyên seed | 4, 6 |
| Chọn cường độ lỗi theo kết quả AI | Chốt từ pilot, trước khi detector nào chạy | 5, 8 |
| Cùng ngày log ở train và test | Chia ngày log theo luật viết trước | 6 |
| Bảng số "biết" tương lai | Xếp theo lúc kết thúc; cắt theo độ trễ thu thập | 7 |
| Cột đáp án lọt vào bảng số | Pipeline không đọc đáp án; `check-leakage` | 7 |
| Học "bình thường" từ tập chấm | Chỉ học trên train khỏe, đối chiếu sha256 | 7 |
| Đổi luật sau khi thấy kết quả | Luật và danh sách ứng viên viết trước | 8 |
| Code đáp án sai | Công cụ thứ hai hỏi thẳng dữ liệu thô | 9 |

**Điểm mạnh để trình bày:** đáp án không bao giờ suy từ dữ liệu, và mọi chỗ lệch luật đều được ghi lại, kể cả lệch nhỏ.

**Hai điểm yếu phải nói:** các phép kiểm "độc lập" đều do một người làm. Và ở kỳ thi thật, đáp án nằm khá gần: tệp đáp án được chép cạnh thư mục dữ liệu, và chương trình phân tích có đọc tệp lý lịch `run-manifest.json`, trong đó ghi case đã gây lỗi. Code chỉ lấy tên run và mốc giờ từ tệp này. Bằng chứng cho điều đó là 21 test tự động trên đúng bản code đã niêm phong; nhìn kết quả thì không kiểm được.

---

## 11. Những gì đã thay đổi so với thiết kế ban đầu

| Thiết kế ban đầu | Thực tế | Lý do |
| --- | --- | --- |
| Mốc lỗi lấy từ `fault-control.mjs` | Lấy từ nhật ký của `fault-schedule.mjs`, chương trình gọi `fault-control.mjs` | Cần ghi giờ thật và luôn gỡ lỗi |
| Độ trễ C3 là 2–2,5 giây | 30–35 giây | Đủ rõ mà vẫn dưới giới hạn 240 giây |
| Hạn thẻ 60 giây chỉ cho run C6 | Cho mọi run | Run khỏe và run lỗi phải cùng cấu hình |
| Thời lượng từng pha chưa chốt | Như bảng ở mục 4.2 | Pilot đo được độ trễ triệu chứng |
| C6 yên lặng 70–74 giây | 10–20 giây (1,2–10 giây lúc cao điểm) | Tùy thẻ gateway đang giữ cũ hay mới |
| C3: job có thể thất bại, lan tới `course` | Job chậm nhưng xong, chỉ lan tới `ai-worker` | 30–35 giây dưới giới hạn 240 giây |
| C4: tệp biến mất do job dọn | Tải tệp và ảnh thu nhỏ chậm | Job dọn không kịp chạm tới trong một run |
| C2 chỉ là database chậm | Ở cao điểm thành cạn pool | Pilot trùng cao điểm |
| Pilot mỗi case một run | 9 run pilot, cộng 4 run Gate M3 | Cần cả run trùng cao điểm và run khỏe đối chứng |
| Bốn quy tắc chống lộ đề | Thêm luật chia ngày log và hai lệnh kiểm tự động | Traffic dùng ngày thật |
| Ô 60 giây là giá trị khởi điểm | Ô 30 hoặc 60 giây, để validation chọn | Viết trước tập ứng viên |
| Có thử nghiệm với người (E7) | Bỏ | Không có người tham gia hợp lệ |
| Hai thành viên đổi case ở Gate M3 | Một người, kiểm bằng công cụ độc lập | Giai đoạn Bách làm một mình |

---

## 12. Nối với câu hỏi nghiên cứu và bằng chứng E1–E8

Tuần 14–15 không cho ra kết quả AI nào. Chúng tạo **cái nền để kết quả sau này có nghĩa**. Bằng chứng nền này đứng vững là kỳ thi thật ngày 02–03/12/2026:

| Phần nền | Kết quả ở tập test |
| --- | --- |
| Runner | 22/22 slot có run đạt. Một run bị ngắt trước khi lỗi bật, chạy lại cùng seed |
| Đáp án | 22/22 `valid` |
| Đối chiếu đáp án với dữ liệu thô | 16/16 run lỗi đạt |
| Độ phủ trace | 0,991–0,998, nhờ bản export mới |
| Lộ đề | `check-leakage` không báo lỗi trên 32 run |

**Mỗi bằng chứng dùng gì từ đây:**

- **E1 (phát hiện):** run khỏe, run trùng cao điểm, khoảng chấm và luật chọn detector.
- **E2 (tìm thủ phạm):** đáp án của từng run; 720 giây bình thường trước lỗi làm tham chiếu cho hai baseline đã công bố.
- **E3 (thiếu dữ liệu):** luật nhận trace theo độ phủ 0,98.
- **E4 (công sức chẩn đoán):** chuỗi nhân quả thật, ví dụ 889/892 trace lỗi của C6 dừng ở gateway.
- **E5 (tháo từng phần):** bảng hàng đợi và tín hiệu im lặng.
- **E8 (phân tích sâu C6):** khoảng yên lặng thật, nhánh worker chưa xác nhận.

Kết quả của từng bằng chứng ở [`20`](20-week-20-final-test-results.md).

### Câu hội đồng có thể hỏi

1. **"Lỗi được gây ra thế nào, có phải giả lập trong dữ liệu không?"**
   Gợi ý: không sửa dữ liệu. Hệ thống chạy thật và em gây lỗi thật: chèn trạm trung chuyển làm chậm đường tới database và kho tệp, cho máy chủ đóng vai nhà cung cấp AI trả lời chậm, đóng băng tiến trình `identity`. Metric, trace, log là do hệ thống tự sinh ra khi gặp các lỗi đó. Giới hạn: đây là bốn kiểu lỗi do nhóm chọn, không phải sự cố tự nhiên.

2. **"Đáp án lấy từ đâu, làm sao biết nó đúng?"**
   Gợi ý: mốc lỗi là giờ thật của lệnh bật và tắt, không suy từ dữ liệu. Mỗi run lỗi còn phải chứng tỏ lỗi có tác dụng, ví dụ database từ 1,28 lên 285,7 ms; không đạt thì bị loại. Sau đó một công cụ thứ hai, viết bằng ngôn ngữ khác, hỏi thẳng kho metric, trace, log để đối chiếu: 4/4 run ở Gate M3 và 16/16 run lỗi của tập test đều đạt.

3. **"Làm sao chắc model không thấy đáp án?"**
   Gợi ý: ba lớp. Chương trình làm bảng số không đọc tệp đáp án. Mức "bình thường" chỉ học từ run train khỏe. Lệnh `check-leakage` báo lỗi nếu có cột đáp án, run trùng tập, hoặc ô thời gian nhìn thấy tương lai; mỗi luật có test cố ý vi phạm. Lệnh này chạy trên cả 32 run và không báo lỗi. Nói thẳng giới hạn: chương trình phân tích có mở tệp lý lịch run, trong đó ghi case đã gây lỗi. Việc nó chỉ lấy tên run và mốc giờ được kiểm bằng test tự động, không kiểm được bằng cách nhìn kết quả.

4. **"Gate M3 một người làm thì độc lập ở chỗ nào?"**
   Gợi ý: độc lập về code, không về người. Hai chương trình khác ngôn ngữ cùng ra một kết luận từ dữ liệu thô, môi trường dựng lại từ đầu, tiêu chí commit trước. Đây là ngoại lệ đã ghi, không phải gate đầy đủ.

5. **"Kéo C3 lên 900 giây có phải để AI dễ đạt không?"**
   Gợi ý: không. Lúc quyết định chưa có detector nào chạy trên validation. Căn cứ là job AI đầu tiên có thể đến muộn tới 329 giây, nên cần tối thiểu 509 giây. Cường độ lỗi không đổi.

6. **"Thiết kế nói C6 yên lặng 70–74 giây, sao giờ là 10–20 giây?"**
   Gợi ý: 70–74 giây là một lần chạy thử. Lỗi chỉ lộ khi gateway phải xin thẻ mới, nên khoảng yên lặng phụ thuộc thẻ đang giữ cũ hay mới lúc `identity` dừng, và mỗi lần một khác. Đáp án cho phép 0–90 giây nên bao được mọi lần đo.

---

## Tóm tắt

- **Gây lỗi thật, theo lịch:** 4 case có phiên bản, bật tắt đúng giây (lệch 0–1 ms), ghi giờ UTC thật, luôn gỡ khi ngắt. C3 trễ 30–35 giây trong 900 giây.
- **Đáp án** lấy từ nhật ký của lệnh gây lỗi, không từ dữ liệu. Mỗi run lỗi phải chứng tỏ lỗi có tác dụng; run hụt bị loại, không tính là AI trượt.
- **Runner** chạy trọn một run bằng một lệnh, khoảng 1 giờ ở ngày thường. Ledger chỉ ghi thêm: 40 run lúc niêm phong, 63 run hiện nay.
- **Pilot 9 run** sửa nhiều dự đoán: C2 cao điểm thành cạn pool; C3 job vẫn xong; C4 không mất tệp; C6 yên lặng 10–20 giây.
- **Dataset v0:** 10 run, chia theo ngày log, seed và `run_id`; mọi chỗ lệch luật được ghi.
- **Feature v1** chặn ba đường lộ đề: nhìn tương lai, học từ tập chấm, cột đáp án. `check-leakage` kiểm tự động.
- **Protocol** chốt mọi con số trước khi detector nào chạy trên validation; 12 cách vặn viết trước; E7 bị bỏ.
- **Gate M3** đạt theo ngoại lệ một người: độc lập về code, không về người. Công cụ đối chiếu về sau đạt 16/16 run lỗi của tập test.

## Câu hỏi tự kiểm tra

1. Kể cách gây lỗi của từng case. Có case nào sửa dữ liệu thay vì gây lỗi thật không?
   <details><summary>Đáp án</summary>C2 và C4 dùng toxiproxy, một trạm trung chuyển làm chậm đường tới database (200 ± 20 ms) và kho tệp (300 ± 30 ms). C3 cho máy chủ đóng vai nhà cung cấp AI trả lời sau 30–35 giây. C6 đóng băng tiến trình <code>identity</code>. Không case nào sửa dữ liệu.</details>

2. Vì sao `fault_start` lấy từ nhật ký lệnh mà không lấy từ lúc metric bắt đầu xấu?
   <details><summary>Đáp án</summary>Detector cũng tìm lúc metric bắt đầu xấu. Nếu đáp án làm theo cùng cách thì detector khớp đáp án là đương nhiên, giống chấm bài bằng bài làm. Giờ của lệnh thì độc lập với mọi thuật toán, và cùng đồng hồ UTC với dữ liệu.</details>

3. Run lỗi không qua bước kiểm chứng thì bị xử lý thế nào, và vì sao không tính là AI trượt?
   <details><summary>Đáp án</summary>Run thành <code>invalid</code> và bị loại. Lỗi không gây ra triệu chứng tối thiểu ở thủ phạm thì không có gì để phát hiện. Bước kiểm chỉ đòi triệu chứng tối thiểu, không đòi lan rộng, nên không phải là chọn run dễ.</details>

4. Vì sao kiểm C6 nhìn bộ đếm CPU có tăng không, thay vì còn số liệu hay không?
   <details><summary>Đáp án</summary>Khi service dừng, bộ thu telemetry vẫn phát lại giá trị cuối khoảng 5 phút, nên vẫn "có số liệu". Bộ đếm không tăng mới là dấu hiệu service đã ngừng.</details>

5. Kể các bước của một run, và vì sao phải export ngay?
   <details><summary>Đáp án</summary>Kiểm điều kiện → reset → nạp dữ liệu mẫu → kiểm môi trường → tải 48 phút cùng lịch lỗi → gỡ lỗi → chấm gate → export → kiểm chất lượng → đáp án → feature → ghi sổ. Export ngay vì bước reset của run sau xóa sạch dữ liệu, và kho telemetry chỉ giữ 24 giờ.</details>

6. Khoảng yên lặng của C6 đo được bao nhiêu, vì sao khác 70–74 giây, và nó khác cờ <code>telemetry_silent</code> thế nào?
   <details><summary>Đáp án</summary>10–20 giây ở lịch mặc định, 1,2–10 giây ở cao điểm. Nó phụ thuộc thẻ gateway đang giữ cũ hay mới lúc <code>identity</code> dừng, vì lỗi chỉ lộ khi gateway phải xin thẻ mới. Khoảng yên lặng là thời gian tới lỗi xin thẻ đầu tiên ở gateway. <code>telemetry_silent</code> báo <code>identity</code> ngừng hoạt động, kéo dài gần bằng thời gian đóng băng (305–310 giây).</details>

7. Vì sao C2 lúc cao điểm cho lỗi 504 hàng loạt, trong khi ngày thường chỉ chậm?
   <details><summary>Đáp án</summary>Mỗi truy vấn chậm giữ một kết nối database lâu hơn. Khi đông người, mọi kết nối đều bận và truy vấn xếp hàng (trung vị 60,7 giây), trong khi gateway chỉ chờ 5 giây rồi trả 504. Ngày thường vẫn còn kết nối trống nên chỉ chậm.</details>

8. Vì sao C3 kéo từ 600 lên 900 giây?
   <details><summary>Đáp án</summary>Triệu chứng chỉ lộ khi có job AI, và job đầu tiên có thể đến muộn tới 329 giây sau khi bật lỗi. Quy tắc cần tối thiểu 329 + 35 + 10 + 135 = 509 giây. Với 600 giây chỉ còn khoảng 3 phút để quan sát.</details>

9. Các ngày log được chia cho ba tập thế nào, và vì sao ngày đông nhất vào test?
   <details><summary>Đáp án</summary>Xếp 60 ngày từ đông tới vắng rồi phát lần lượt cho test, validation, train, train, validation, test…, mỗi tập 20 ngày, để không tập nào toàn ngày đông. Ngày đông nhất vào test để báo động giả được đo ở lúc tải cao nhất, tức là làm khó cho phương pháp.</details>

10. "Nhìn thấy tương lai" nghĩa là gì, và feature v1 chặn thế nào?
    <details><summary>Đáp án</summary>Là khi một ô thời gian chứa thông tin mà lúc đó chưa thể biết. v1 xếp lời gọi vào ô theo lúc kết thúc, vì chỉ khi kết thúc mới biết thành công hay lỗi. v1 cũng bỏ các ô cuối kết thúc muộn hơn giờ export trừ 10 giây, vì dữ liệu của chúng chưa về đủ.</details>

11. Làm sao chắc AI không thấy đáp án? Nêu ba lớp chặn và một giới hạn.
    <details><summary>Đáp án</summary>Chương trình làm bảng số không đọc tệp đáp án; mức bình thường chỉ học trên train khỏe; <code>check-leakage</code> báo lỗi khi có cột đáp án, run trùng tập hoặc ô vượt mốc cắt. Giới hạn: chương trình phân tích có mở <code>run-manifest.json</code>, trong đó ghi case đã gây lỗi; việc nó chỉ lấy tên run và mốc giờ được kiểm bằng test tự động, không kiểm được bằng cách nhìn kết quả.</details>

12. Chỗ nào trong dataset v0 lệch luật và được xử lý ra sao?
    <details><summary>Đáp án</summary>Một run train bị ngắt chủ động để dùng ngân sách trace mới: ghi là lệch luật, thay bằng run cùng seed. Luật "hỏng trước khi có tải thì không tính là run bị thay" đặt sau khi việc xảy ra. Luật nhận run khỏe bị bỏ trace vì ngân sách cũng đặt sau khi thấy số export. Cả ba được ghi rõ trong tài liệu.</details>

13. Gate M3 khác kế hoạch ở đâu, và giới hạn của nó là gì?
    <details><summary>Đáp án</summary>Kế hoạch đòi hai thành viên đổi case và xác nhận đáp án của nhau. Thực tế một người dựng lại từ thư mục sạch, chạy 4 run và đối chiếu bằng một công cụ JavaScript hỏi thẳng dữ liệu thô. Giới hạn: độc lập về code, không về người; bằng chứng C3 dựa vào luật dự phòng vì trước lỗi không có lời gọi AI; mốc so sánh của C4 chỉ có 8 lời gọi.</details>
