# Tuần 13–15: traffic học viên phát lại từ log Moodle thật, và cách chứng minh nó "giống người thật"

> **File này giải thích gì:** toàn bộ phần **workload** (traffic giả lập người dùng) đã làm thật từ tuần 13 tới tuần 15 của plan: trạng thái chốt của tuần 13 (PR #75–#81 đã merge, #79 được thay bằng #81); bốn task workload của tuần 14 (công cụ đổi log Moodle thành file phiên, k6 phát lại phiên học viên mức 2+, workload giảng viên/admin/job lịch mức 2 cùng hai profile khỏe `normal-mixed` và `healthy-spike`, kiểm chứng độ thực v1 so với hold-out); và hai task của tuần 15: tìm điểm gãy tải `λ_knee` rồi đóng băng profile `@v1` (task-02), tiêu chí độ thực v2 đăng ký trước cùng kết quả 10/10 run đạt v2, 0/10 đạt v1 (task-07). Đây là phần trả lời góp ý giữa kỳ thứ hai của giảng viên: "traffic giả lập phải gần hành vi người dùng thật".
>
> Phần fault manifest, `RunGroundTruth`, feature, runner, pilot 4 case, dataset v0 và Gate M3 **không** nằm ở đây; xem [`13-week-14-15-faults-runner-pilot-dataset.md`](13-week-14-15-faults-runner-pilot-dataset.md).
>
> **Nguồn gốc (canonical):**
>
> - Plan tuần: [`../plan/weekly/week-13_2026-10-25_to_2026-10-31/weekly-overview.md`](../plan/weekly/week-13_2026-10-25_to_2026-10-31/weekly-overview.md); [`../plan/weekly/week-14_2026-11-01_to_2026-11-07/`](../plan/weekly/week-14_2026-11-01_to_2026-11-07/weekly-overview.md) (card task-01 → task-04); [`../plan/weekly/week-15_2026-11-08_to_2026-11-14/task-02_find-load-knee-and-freeze-profiles.md`](../plan/weekly/week-15_2026-11-08_to_2026-11-14/task-02_find-load-knee-and-freeze-profiles.md), [`task-07_validate-workload-realism-v2.md`](../plan/weekly/week-15_2026-11-08_to_2026-11-14/task-07_validate-workload-realism-v2.md)
> - Thiết kế và kết quả: [`../architecture/workload-design-v1.md`](../architecture/workload-design-v1.md) (mục 2.3, 7, 8, 13, 15), [`../architecture/workload-realism-report-v1.md`](../architecture/workload-realism-report-v1.md) (mục 1–12), [`../architecture/workload-realism-criteria-v2.md`](../architecture/workload-realism-criteria-v2.md) (đăng ký trước, **không sửa sau 19/11/2026**), [`../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md`](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md)
> - Code: [`../../../aiops-platform/load/README.md`](../../../aiops-platform/load/README.md) và `aiops-platform/load/` (`tools/moodle-to-sessions.mjs`, `tools/build-replay-plan.mjs`, `scenarios/student-replay.js`, `scenarios/profile.js`, `scenarios/knee.js`, `lib/reaction.js`, `tools/realism.mjs`, `tools/realism-v2.mjs`, `tools/validate-realism.mjs`, `tools/health-check.mjs`)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** 03/12/2026. Tuần 13 làm và merge ngày 17/11/2026. Workload tuần 14 merge 18–19/11/2026 (PR #83, #85, #88, #89, #90, #91). Tuần 15: task-02 merge 20/11/2026 (PR #94); task-07 merge 25/11/2026 (PR #98, bổ sung PR #108). Lịch canonical của ba tuần này là 25/10–14/11/2026; làm muộn để bù tiến độ.

Đọc trước: [`07-experiment-concepts.md`](07-experiment-concepts.md) mục 2 (workload) và mục 11.1–11.2 (bán thực, hold-out); [`research-defense/01-why-these-two-questions.md`](research-defense/01-why-these-two-questions.md) (góp ý giữa kỳ); [`research-defense/02-semi-real-data.md`](research-defense/02-semi-real-data.md) (ý tưởng ban đầu, nay có chỗ lỗi thời, xem mục 8). [`09-cases-and-workload.md`](09-cases-and-workload.md) mục 4 là bản thiết kế cũ, nhiều chỗ đã thay.

---

## 0. Đọc nhanh trong một phút

Giảng viên góp ý sau giữa kỳ: k6 bắn request đều đặn thì "bình thường" quá phẳng, detector nào cũng bắt được lỗi, kết quả không thuyết phục. Phải làm traffic **giống người thật**, và nếu làm theo hướng khác gợi ý thì **phải chứng minh được**.

Nhóm làm như sau:

1. **Lấy hành vi thật thay vì tự bịa.** Học viên không còn là "người ảo theo bảng xác suất tự đặt" mà là **phát lại từng phiên thật** từ log Moodle của Đại học Perugia (208.109 dòng, 1.234 sinh viên, 91 ngày). 95,2% số dòng log đổi được sang thao tác của LMS đề tài. Giảng viên, admin, job lịch không có log công khai nên vẫn dùng mô hình giả định (mức 2).
2. **Chia log làm hai phần**: 60 ngày đầu để dựng workload ("đoạn xây"), 31 ngày cuối giữ kín ("hold-out") chỉ để kiểm tra cuối cùng.
3. **Phát lại cho đủ tải mà không méo hành vi**: nén một ngày còn 48 phút nhưng **chỉ nén giờ bắt đầu phiên**, giữ nguyên thời gian nghỉ của từng người; chồng 4 ngày log lên nhau (`k` = 4). Giờ bắt đầu phiên lấy đúng từ log, không sinh ngẫu nhiên kiểu Poisson.
4. **Đo trước khi khẳng định**: so traffic sinh ra với hold-out bằng 7 đại lượng có ngưỡng chốt trước. Theo ngưỡng cố định ban đầu (v1), bán thực đạt 6/7, **trượt**. Phát hiện quan trọng: chính hai nửa của log thật cũng trượt ngưỡng đó (lệch −37%). Nhóm viết tiêu chí mới (v2), **đăng ký trước** rồi chấm trên run mới: **10/10 run đạt v2, 0/10 đạt v1**.
5. **Đặt trần tải an toàn**: đo điểm gãy tải được `λ_knee` ≥ 5,6 phiên/s (chỉ là cận dưới vì máy sinh tải hết RAM trước khi LMS gãy), giữ `k` = 4, đóng băng hai profile `normal-mixed@v1` và `healthy-spike@v1`.

```text
log Moodle thật ──► cắt phiên ──► đoạn xây (ngày 0–59) ──► kế hoạch phát lại (k = 4, nén ×30) ──► k6 phát lại ──► run
 (208.109 dòng)     (34.248)   └► hold-out (ngày 60–90) ─────────────────────────────────────────┐            │
                                                                                                 ▼            ▼
                                                                         so 7 đại lượng: v1 (ngưỡng cố định) 0/10 đạt
                                                                                         v2 (so với dao động của ngày thật) 10/10 đạt
```

Câu được phép nói trước hội đồng: **"traffic học viên bán thực giống thật theo tiêu chí v2 (đăng ký trước)"**, luôn kèm bốn giới hạn ở mục 6.6. Câu **không** được nói: "giống thật" trơn, hoặc "đạt tiêu chí độ thực ban đầu".

---

## 1. Tuần 13 đã chốt thế nào

**Ý chính:** cả 6 task tuần 13 đã merge ngày 17/11/2026. Các file giải thích cũ ghi "PR #75–#79 chưa merge" là lỗi thời.

| Task | PR | Nội dung liên quan workload |
| --- | --- | --- |
| task-01 | #78 | Tài liệu thiết kế workload `workload-design-v1` (mức 1 + 2, sau đó bổ sung mức 2+) |
| task-02 | #76 | k6 mức 1: 7 hành trình W1–W7 cố định, nay dùng làm mốc "giả lập đơn giản" |
| task-03 | #75 | toxiproxy, LLM stub, `fault-control.mjs` (thuộc file 13) |
| task-04 | #77 | Export Prometheus/Tempo/Loki ra Parquet |
| task-05 | **#81** (thay #79) | Data dictionary v2, kiểm chất lượng dữ liệu |
| task-06 | #80 | ADR-007 (chiến lược dữ liệu bán thực), plan v0.4, rà soát tài liệu |

- **Vì sao #79 thành #81:** PR #79 bị merge nhầm vào nhánh của task-04 sau khi #77 đã vào `main`, nên thay đổi không tới `main`; mở lại thành #81. Thứ tự merge thật: #78 → #75 → #76 → #77 → #81 → #80. `plan-v0.4` dòng 611 vẫn ghi "task-05 PR #79", là chỗ lệch chưa sửa.
- **ADR-007 đổi hướng workload ngay trong tuần 13** (task-06): học viên không còn dùng mức 2 thuần giả định mà dùng mức 2+ (phát lại log thật). `workload-design-v1` được bổ sung mục 13 (mức 2+), mục 14 (mức 3 offline, Stretch), mục 10.4 (so ba nguồn tải với hold-out).
- **Trạng thái hồ sơ:** trên `main`, tuần 13 vẫn "Chờ xử lý" và tuần 14 vẫn "Đang thực hiện". Lý do không nằm ở workload mà ở **Gate R điều kiện 5** (Bách tự dựng stack từ máy sạch và giải thích W1–W7), được ghi ngoại lệ và kéo dài từng tuần tới tuần 19. Khi báo cáo nên nói: "mọi task đã merge, còn điều kiện 5 của Gate R".

**Bốn mức workload sau ADR-007** (nhắc lại ngắn, chi tiết ở [`research-defense/02`](research-defense/02-semi-real-data.md) mục 2):

| Mức | Là gì | Dùng cho |
| --- | --- | --- |
| 1 | Kịch bản cố định lặp lại, như máy bắn request | Smoke test; mốc so sánh "giả lập đơn giản" |
| 2 | Người ảo có profile, mục tiêu, máy trạng thái với xác suất **tự đặt** | Giảng viên, admin, job lịch; và "mức 2 thuần" cho học viên chỉ để làm đối thủ khi so độ thực |
| **2+** | **Phát lại phiên thật** của học viên từ log Moodle | **Học viên**, nguồn traffic chính |
| 3 offline | LLM viết persona và nội dung một lần rồi đóng băng | Stretch, **chưa làm** |

"**Bán thực**" = phần học viên là hành vi thật (mức 2+), phần còn lại mô phỏng.

---

## 2. Task-01 tuần 14: biến log Moodle thành "file phiên" (PR #83)

**Ý chính:** một bộ công cụ Node `.mjs` (không phụ thuộc thư viện ngoài) tải log Moodle, kiểm vân tay, cắt phiên, ánh xạ sự kiện sang thao tác của LMS, chia đoạn xây/hold-out, rồi dựng **kế hoạch phát lại** cho k6.

### 2.1. Dữ liệu: log Moodle Unistudium 2022

- **Là gì:** nhật ký thật của nền tảng học trực tuyến Moodle ở Đại học Perugia (Ý), một học kỳ năm 2022, học kết hợp. Mỗi dòng ghi "ai (ẩn danh), làm sự kiện gì, ở khóa nào, lúc nào (tới giây)". Công khai trên Zenodo (record 13763175), giấy phép CC BY 4.0.
- **Quy mô:** 208.109 dòng; 1.234 sinh viên, mỗi người thuộc đúng một khóa (A 503, B 142, C 384, D 205); 45 loại sự kiện chuẩn của Moodle; 91 ngày liên tiếp.
- **Vì sao chọn bộ này:** là log LMS công khai duy nhất tìm được vừa tải tự do, vừa có giờ tới giây, vừa dùng tên sự kiện chuẩn, vừa cho dùng lại. OULAD lớn hơn nhưng chỉ có **tổng click mỗi ngày**, không dựng được phiên (không biết trong ngày người học vào lúc nào, làm gì, nghỉ bao lâu). EdNet chỉ cho dùng phi thương mại; KDD Cup 2015 không rõ giấy phép; MOOCCubeX một tệp 21 GB.
- **Giới hạn của dữ liệu:** mốc thời gian đã bị dịch (giá trị nhỏ nhất ứng năm 1977) và README không ghi múi giờ, nên chỉ dùng **hình dạng** đông vắng theo giờ, không dùng giờ tuyệt đối. Một trường, 4 khóa, một học kỳ: không đại diện mọi LMS.
- **Không commit dữ liệu:** CSV và file phiên là dữ liệu của bên thứ ba; repo chỉ có script và sha256. Script `tools/fetch-moodle-log.sh` kiểm **md5 + sha256** và từ chối file lệch.

### 2.2. Ánh xạ sự kiện và tỉ lệ 95,2%

Mỗi sự kiện Moodle được đổi thành một **trạng thái** (thao tác) của máy trạng thái học viên, rồi thành API thật của LMS:

| Sự kiện Moodle | Thao tác | API của LMS |
| --- | --- | --- |
| `course_viewed` và các trang xem khóa | `OPEN_COURSE` | `GET /courses/:id`, `GET /courses/:id/lessons` |
| `course_module_viewed` | `READ_LESSON` | `GET /courses/:id/lessons` (kèm `PUT …/progress` khi có completion) |
| `attempt_started` | `START_QUIZ` | `POST /student/quizzes/:id/attempts` |
| `attempt_submitted`, `user_graded` | `SUBMIT` | `POST /student/attempts/:id/submit` |
| `discussion_viewed` | `NOTIF` (LMS không có diễn đàn; gần nhất là đọc thông báo) | `GET /notifications/me` |
| `attempt_viewed`, `feedback_viewed`… | gộp vào thao tác trước (sự kiện phụ) | không tạo request riêng |
| `access_prevented`, diễn đàn, nộp tệp… | **bỏ** | — |

Kết quả đo trên log thật (18/11/2026):

- **Phủ 95,19%** số dòng (198.095 dòng = 171.892 thao tác riêng + 18.476 sự kiện phụ + 7.727 sự kiện trùng). Bỏ 10.014 dòng, trong đó `access_prevented` (Moodle chặn truy cập) chiếm 8.961.
- ADR-007 từng ước tính 90,6% với bảng ánh xạ thô; số chính thức là **95,2%**.
- "Sự kiện trùng": cùng thao tác lặp lại trong ≤ 1 giây coi là một (`DUPLICATE_WINDOW_S = 1`).

### 2.3. Phiên: đơn vị phát lại

**Phiên** = một lần người dùng mở LMS, làm một chuỗi thao tác rồi rời đi. Cắt phiên khi một người nghỉ **quá 30 phút** (`GAP_S = 1800`, quy ước phổ biến trong phân tích log web).

- **34.248 phiên** thô; **34.247** phiên có ít nhất một thao tác ánh xạ được. Hai số đều đúng, khác định nghĩa.
- Phiên thật rất ngắn: trung vị **3 thao tác** (tứ phân vị 2–6, lớn nhất 148), kéo dài trung vị **46 giây**; 17,9% phiên chỉ có 1 sự kiện. Nhiều người vào xem nhanh rồi đi. Đây là điều mô hình tự đặt khó nghĩ ra.
- Thời gian nghỉ giữa hai thao tác (**think time**): tứ phân vị 7 / 15 / 55 giây, p90 308 giây.
- Tỉ lệ thao tác: `READ_LESSON` 46,5%, `OPEN_COURSE` 42,2%, các thao tác quiz mỗi loại khoảng 2,2–2,4%. Chỉ khóa A có nộp quiz.

Định dạng một phiên trong file: `{session_id, user_key, course_key, day_index, start_offset_s, actions: [{state, think_s}]}`. Tức là "người nào, khóa nào, ngày nào, bắt đầu giây thứ mấy trong ngày, rồi làm gì và nghỉ bao lâu trước mỗi việc".

### 2.4. Đoạn xây và hold-out

Hình dung ôn thi: dùng đề cũ để ôn, nhưng **giữ riêng một bộ đề** không bao giờ mở ra khi ôn, chỉ dùng để tự kiểm tra lần cuối.

| Phần | Ngày | Số phiên | Dùng để |
| --- | --- | ---: | --- |
| **Đoạn xây** (`moodle-build-v1.json`) | 0–59 (60 ngày) | 24.538 | Chọn ngày, dựng kế hoạch, mọi tham số. Trung vị 308,5 phiên/ngày; ngày đông nhất là ngày 40 với 1.376 phiên |
| **Hold-out** (`moodle-holdout-v1.json`) | 60–90 (31 ngày) | 9.709 | **Chỉ** để kiểm chứng độ thực. Không tham số nào được chỉnh theo phần này |

Vì sao cắt theo thời gian (60 ngày đầu, 31 ngày cuối) chứ không trộn ngẫu nhiên: để hold-out thật sự là "dữ liệu chưa thấy", giống như tương lai. Cái giá: cuối học kỳ người học dùng LMS khác đầu kỳ (gần thi), và điều này sẽ quay lại ở mục 5.3.

### 2.5. Kế hoạch phát lại và hệ số chồng `k` = 4

**Vấn đề:** một ngày trung vị của log chỉ khoảng 291 phiên. Nén vào 48 phút thì tải chỉ khoảng 0,9 request/giây, quá ít để detector thấy tín hiệu.

**Cách làm:** **chồng `k` ngày** lên cùng một run 48 phút. Id người dùng gắn hậu tố ngày để hai ngày không dùng chung tài khoản. Báo cáo phải luôn ghi "tải đã khuếch đại `k` lần".

- `normal-mixed` (ngày thường): lấy `k` ngày có số phiên **gần trung vị nhất** của đoạn xây.
- `healthy-spike` (ngày sát hạn quiz): lấy **ngày cao điểm** (ngày 40) và `k − 1` ngày đông kế tiếp.
- Nén lịch: một ngày 24 giờ → 2.880 giây (hệ số 30: 1 giờ thật = 2 phút chạy). Think time kẹp trần 300 giây (có ghi tỉ lệ bị kẹp).

| Kế hoạch (`k` = 4) | Ngày log | Phiên | Thao tác | Think bị kẹp ở 300 s |
| --- | --- | ---: | ---: | ---: |
| `moodle-normal-mixed` | 30, 43, 52, 42 | 1.246 | 5.557 | 9,3% |
| `moodle-healthy-spike` | 40, 46, 39, 26 | 4.221 | 26.373 | 12,0% |
| `assumed-normal-mixed` (mức 2 thuần, seed 1) | — | 1.246 | 5.189 | 0% |
| `learned-normal-mixed` (học ma trận từ log kiểu WESSBAS, seed 1) | — | 1.246 | 5.939 | 9,9% |

`k` = 4 lúc này chỉ là giá trị khởi đầu; được giữ sau phép đo điểm gãy tải ở tuần 15 (mục 7).

Hai nguồn phụ: **`assumed`** (mức 2 thuần, phiên sinh từ bảng chuyển giả định, dùng làm đối thủ khi so độ thực) và **`learned`** (chuỗi Markov học từ đoạn xây, chỉ dùng khi thiếu phiên; Markov bậc 1 có xu hướng sinh phiên dài hơn thật nên không làm nguồn chính). Bộ sinh số có seed là mulberry32, seed theo phiên băm bằng FNV-1a 32 bit (`lib/rng.js`).

---

## 3. Task-02 tuần 14: k6 phát lại phiên học viên (PR #85)

**Ý chính:** scenario `student-replay.js` phát lại từng phiên trong kế hoạch: **một iteration của k6 = một phiên**, giờ bắt đầu đúng như log, thao tác và thời gian nghỉ đúng như log, nhưng **vẫn phản ứng như người** khi hệ thống lỗi.

### 3.1. Giờ bắt đầu phiên theo giờ thật của log, không dùng Poisson

Đây là quyết định quan trọng nhất của task, nên hiểu kỹ để trả lời hội đồng.

- **Thiết kế cũ** (plan v0.4, `workload-design-v1` mục 7.7, các file `07`, `research-defense/02`): số phiên mỗi "giờ" lấy từ log, còn **thời điểm cụ thể** trong giờ sinh ngẫu nhiên theo **Poisson** (Paxson & Floyd 1995).
- **Đã làm** (quyết định 18/11/2026, card task-02 tuần 14): dùng **giờ bắt đầu thật** của từng phiên trong log, ở độ phân giải **30 giây chạy** (= 15 phút của ngày thật). Cách cài: executor `ramping-arrival-rate` của k6, tốc độ không đổi trong mỗi ô 30 giây và bằng đúng số phiên bắt đầu trong ô đó của kế hoạch.

**Vì sao không Poisson:**

1. Poisson (Paxson & Floyd) chỉ là **mô hình xấp xỉ** của quá trình đến thật. Ở đây đã có chính quá trình đến thật (giờ tới giây) thì giữ nó, không thay bằng một xấp xỉ.
2. Traffic thật **dồn cục**: có đợt đăng nhập dồn lúc vào lớp, có đợt kéo dài. Poisson trong mỗi giờ làm mượt những đợt này. Bằng chứng đo được ở task-04 (mục 5): index of dispersion (độ dồn cục, Poisson ≈ 1) của hold-out là 9,78, bán thực 10,03; nguồn mức 2 thuần (giờ bắt đầu chia đều theo đường cong giả định) chỉ 5,03, đỉnh/trung bình 2,08 so với 4,02 của hold-out. Nhận xét của người viết: mức 2 thuần khác bán thực cả ở nội dung phiên, nên con số này **gợi ý** chứ không chứng minh riêng tác dụng của việc bỏ Poisson.
3. Nhận xét của người viết: giờ bắt đầu là dữ liệu cố định trong kế hoạch, không phụ thuộc seed, nên dễ tái lập hơn.

Ví von: muốn mô phỏng dòng người vào siêu thị, có camera ghi lại giờ từng người bước vào thì cứ chiếu lại đúng giờ đó, không cần tung xúc xắc đoán giờ.

Một chi tiết nhỏ: **bên trong** mỗi ô 30 giây, k6 vẫn rải các lần bắt đầu đều nhau. Tức là giờ thật được giữ tới mức 30 giây, mịn hơn thì đều.

**Chỗ lệch tài liệu:** `workload-design-v1` mục 7.7 vẫn viết "theo Poisson", mục 7.6 và 15 viết "cách đều trong mỗi stage". Sự thật theo code và card: **giờ bắt đầu thật của log, độ phân giải 30 giây** (`load/README.md`, mục "Mức 2+").

### 3.2. Các quyết định khác

| Quyết định | Lý do |
| --- | --- |
| **Một iteration = một phiên**; iteration thứ i phát phiên thứ i | Kế hoạch phiên (tài khoản, độ kiên nhẫn…) chỉ phụ thuộc `WORKLOAD_SEED` và có `plan_hash`, nên tái lập được |
| **`dropped_iterations` phải bằng 0**, nếu không tóm tắt ghi `plan_reproducible = false` và run không dùng làm dữ liệu | k6 thiếu "người ảo" (VU) rảnh thì bỏ phiên, các phiên sau lệch giờ |
| **Số VU dựng sẵn tính từ kế hoạch**: `⌈1,15 × đỉnh phiên đồng thời⌉ + 10`, tối đa thêm `max(50, ⌈0,3 × đỉnh⌉)` | Think time không nén nên giờ đỉnh có nhiều phiên dài chồng nhau; lần chạy đầu với 40 VU bỏ 13 iteration |
| **Think time giữ như log**, chỉ kẹp 300 s | Nén think time sẽ làm từng người thao tác nhanh bất thường |
| **Chèn `LOGIN` + `DASH` đầu phiên** | Log Moodle không ghi bước đăng nhập |
| **Phản ứng với phản hồi** (`lib/reaction.js`): chậm quá kiên nhẫn thì đếm, chậm quá 2 × kiên nhẫn thì bỏ ngang; 0/429/502/503/504 thử lại tối đa 2 lần có backoff; 401 làm mới token rồi đăng nhập lại; 3 lỗi thì bỏ phiên | Đúng chuỗi "System Response → Update User State" giảng viên gợi ý: phiên thật nhưng vẫn đổi theo phản hồi của hệ thống khi có lỗi |
| **Nhật ký** `actions.jsonl` (một dòng một request) và `sessions.jsonl` (một dòng một phiên, có `end_reason`) | Dùng để đo độ thực và chấm "khỏe" |

Khóa Moodle A–D được ánh xạ sang bốn khóa **seed** (id tiền tố `5eed`) nhỏ nhất. Sau review: phải đọc **hết các trang** danh mục khóa, vì sau các run có giảng viên tạo khóa mới, khóa seed bị đẩy sang trang 2.

### 3.3. Bằng chứng tái lập (18/11/2026)

Chạy thử đoạn 5 phút quanh 10 giờ sáng của ngày nén (đỉnh 80 phiên/phút), kế hoạch `moodle-normal-mixed-k4-v1`:

| Run | Seed | Phiên | Request | `dropped_iterations` | p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `w14-t02-replay-repro-a` | 101 | 269 | 2.313 | 0 | 42,5 ms |
| `w14-t02-replay-repro-b` | 101 | 269 | 2.317 | 0 | 42,7 ms |
| `w14-t02-replay-repro-c` (120 s) | 202 | 104 | 872 | 0 | 42,8 ms |

- Cùng seed (a, b): `plan_hash` trùng 269/269 phiên; chuỗi (thao tác, endpoint) trùng hoàn toàn **265/269 (98,5%)**, trên ngưỡng 90% của thiết kế. 4 phiên khác vì thử lại sau lỗi mạng.
- Khác seed (c): 0/104 `plan_hash` trùng.
- **Bất ngờ:** lỗi `EOF` lẻ tẻ ở `PUT …/lessons/:id/progress`, nhiều khả năng do Gateway đóng kết nối keep-alive đúng lúc k6 dùng lại. Xử lý như lỗi mạng (thử lại); chưa điều tra sâu vì LMS đã đóng băng.

**Điều cần hiểu đúng về seed:** ở mức 2+, đổi seed **không đổi phiên nguồn**; nó chỉ đổi phần ngẫu nhiên của bộ phát (gán tài khoản, độ kiên nhẫn). Phiên nào được phát do **ngày log** quyết định. Điều này quan trọng ở mục 6 (số mẫu độc lập).

---

## 4. Task-03 tuần 14: giảng viên, admin, job lịch và hai profile khỏe (PR #88 + #90)

**Ý chính:** ghép học viên (mức 2+) với giảng viên, admin, job lịch (mức 2) thành hai **profile khỏe** có phiên bản; chạy cả ngày nén mới lộ ra hai lỗi của chính workload, sửa xong thì cả hai profile đạt tiêu chí "khỏe".

### 4.1. Profile là gì và gồm những gì

**Profile khỏe** = một cấu hình tải có phiên bản, **không có lỗi**, dùng để AI học "bình thường" và để đo báo động giả. Ví von: hai "ngày mẫu" của trường, một ngày học bình thường và một ngày sát hạn nộp bài.

Lệnh: `RUN_ID=… PROFILE=normal-mixed WORKLOAD_SEED=7 ./run-k6.sh profile`. Sáu scenario chạy song song:

| Scenario | Ai | Mức | Lịch |
| --- | --- | --- | --- |
| `students` | Học viên | 2+ | Phát lại kế hoạch `moodle-<profile>-k4-v1` |
| `instructors` | Giảng viên | 2 | 90 phiên/ngày theo trọng số giờ; mục tiêu I1 soạn bài 0,45 · I2 upload 0,30 · I3 dùng AI soạn bài 0,20 · I4 xem tổng quan 0,05 |
| `admin_adhoc` | Admin | 2 | Một phiên mỗi giờ 8h–18h (gửi thông báo đơn 0,6; tài khoản 0,4) |
| `admin_batch_<i>` | Admin | 2 | Đợt thông báo hàng loạt lúc 8h và 19h |
| `admin_cleanup_<i>` | Job lịch | 2 | Dọn media lúc 2h |

Tỉ lệ I3 (dùng AI) cố ý đặt cao để case C3 có đủ job AI trong cửa sổ lỗi. Mọi xác suất của giảng viên/admin là **giả định** (không có log công khai), ghi rõ ở `workload-design-v1` mục 4, 9.

**Ngưỡng tự chặn:** `dropped_iterations` = 0 và tỉ lệ request lỗi < 0,5%, vượt thì k6 thoát mã 99, run không dùng. Mỗi run ghi `workload-manifest.json` ("lý lịch" workload: profile có phiên bản, seed, hash kế hoạch, mốc UTC, tóm tắt).

### 4.2. Tiêu chí "khỏe"

Một run khỏe phải thỏa **mọi** dòng (`workload-design-v1` mục 8.4; ngưỡng là giả định, neo vào Nielsen: dưới 1 giây người dùng không bị ngắt mạch suy nghĩ):

| Tiêu chí | Ngưỡng |
| --- | --- |
| p95 thời gian phản hồi tại Gateway, mỗi cửa sổ 60 s | < 1 s (`normal`), < 2 s (spike) |
| Phản hồi ngoài danh sách mong đợi | < 0,5% |
| Phiên bỏ ngang (`impatient`, `too_many_errors`, `auth_failed`) | < 1% |
| `dropped_iterations` | 0 |
| CPU container > 80% kéo dài > 1 phút | không |
| Bộ nhớ container | < 85% giới hạn, không restart/OOM |
| `unexpected_status` (lỗi của chính workload) | 0 |

### 4.3. Chạy cả ngày mới lộ lỗi: sửa theo bằng chứng

| Run | Kết quả | Hành động |
| --- | --- | --- |
| `w14-t03-normal-mixed-r1` | Trượt: bỏ 42 phiên (đặt tay 120 VU; giờ đỉnh cần khoảng 180) | Tính số VU từ kế hoạch |
| `w14-t03-smoke-merge-2` (3 phút) | Đạt: 1.590 request, lỗi 0,06%, p95 44 ms | |
| `…-normal-mixed-r2`, `…-healthy-spike-r2` | normal đạt; **spike trượt**: 39 dòng **409** `QUIZ_ATTEMPT_ALREADY_SUBMITTED`; Tempo chạm 88% giới hạn 512 MiB | Gán tài khoản theo người dùng; Tempo 1 GiB |
| `…-healthy-spike-r3`, `…-normal-mixed-r3` | spike vẫn 35 dòng 409 (cả 30 phiên lỗi chồng lên phiên của **cùng một người**); normal hỏng ở setup vì một **401** không được thử lại | Gán tài khoản **theo phiên**; setup thử lại lỗi tạm thời |
| `…-healthy-spike-r4`, `…-normal-mixed-r4` | **Đạt cả hai** | |

**Lỗi 409: vì sao hai phiên của cùng một người lại chạy chồng nhau.** Đây là hệ quả phụ của việc "chỉ nén giờ bắt đầu, không nén think time":

- Ngoài đời, hai phiên của cùng một sinh viên cách nhau ít nhất 30 phút (định nghĩa phiên).
- Nén ×30 thì 30 phút còn 1 phút chạy, nhưng phiên trước vẫn kéo dài đúng như thật (có thể vài phút). Vậy là hai phiên chạy **chồng nhau** trên một tài khoản. Ở `healthy-spike` `k` = 4 có **1.071 cặp** như vậy.
- Phiên sau "tiếp tục" lượt làm quiz phiên trước đang mở rồi nộp; phiên trước lưu câu trả lời thì bị 409. Lỗi này là của **workload**, không phải của hệ thống.
- Ví von: hai bản ghi hình của cùng một người được tua nhanh khác nhau, nên trên màn hình người đó xuất hiện hai lần cùng lúc.

**Cách sửa: gán tài khoản theo phiên** (`accountAssignment` trong `lib/reaction.js`, `workload-design-v1` mục 13.4): không bao giờ để hai phiên chạy cùng lúc trên một tài khoản (khoảng đệm 30 s); phiên nối tiếp của một người giữ tài khoản cũ **nếu tài khoản đó đã rảnh**, còn không thì lấy tài khoản mới theo hoán vị có seed. Tóm tắt run ghi `accounts_overlapping`, phải bằng 0. Ở `healthy-spike`, 2.153 người dùng log thành 3.692 "người ảo" trên 1.000 tài khoản seed.

**Lỗi 401: setup không thử lại.** Token dịch vụ sống 60 giây (TTL 60 s, cần cho case C6, đặt cho **mọi** run thí nghiệm để run khỏe và run lỗi cùng cấu hình), nên thỉnh thoảng có 401 `SERVICE_TOKEN_INVALID`. Một 401 ở bước setup làm hỏng cả run. Sửa: request setup thử lại tối đa 3 lần với lỗi tạm thời.

### 4.4. Kết quả run r4 (19/11/2026)

| Tiêu chí | `normal-mixed-r4` | `healthy-spike-r4` |
| --- | --- | --- |
| p95 Gateway, cửa sổ 60 s lớn nhất | 0,058 s | 0,058 s |
| Phản hồi ngoài mong đợi | 0,14% | 0,08% |
| Phiên bỏ ngang | 0,22% (3 `auth_failed`) | 0,02% (1 `auth_failed`) |
| `dropped_iterations`; `unexpected_status`; `accounts_overlapping` | 0; 0; 0 | 0; 0; 0 |
| Bộ nhớ cao nhất | Grafana 83,8%, Tempo 45,6% | Grafana 82,7%, Tempo 39,9% |
| Quy mô | 1.349 phiên (học viên 1.245, giảng viên 90, admin 14), 13.866 request | 4.324 phiên (học viên 4.220), 51.260 request |
| VU học viên dựng sẵn; RAM k6 ở đỉnh | 230; 396 MiB | 1.062; 3,07 GiB |

Tính thô của người viết: khoảng 4,8 request/s (normal) và 17,8 request/s (spike) trung bình trên 2.880 giây. Lỗi còn lại đều có nguyên nhân đã biết (401 do TTL 60 s, `EOF` thử lại được, 1 lần 503 ở `POST …/ai-jobs`). Cảnh báo để lại: Grafana đứng 83–84% giới hạn 512 MiB dù không ai mở dashboard; tuần 15 vượt ngưỡng và được nâng lên 768 MiB (mục 7).

**Quy trình:** PR #88 merge 18/11 **khi DoD chưa đủ** theo yêu cầu của Bách (task giữ "Đang thực hiện"); PR #90 merge 19/11 mang bằng chứng cả ngày và hai bản sửa, task chuyển "Hoàn thành".

---

## 5. Task-04 tuần 14: kiểm chứng độ thực v1 (PR #89 + #91)

**Ý chính:** chạy ba loại traffic cùng điều kiện, đo 7 đại lượng so với hold-out, chấm theo ngưỡng **chốt trước**. Kết quả: bán thực gần hold-out nhất ở **mọi** đại lượng nhưng chỉ đạt 6/7 ngưỡng, nên **chưa được** nói "giống thật". Chẩn đoán cho thấy ngưỡng trượt là ngưỡng mà ngay dữ liệu thật cũng không qua.

### 5.1. Đo gì, bằng thước nào

Ba đại lượng mức phiên đo hai cách (KS D và lệch trung vị) + một đại lượng tỉ lệ = **7 tiêu chí có ngưỡng**:

| Đại lượng | Thước đo | Ngưỡng v1 |
| --- | --- | --- |
| Số thao tác mỗi phiên | KS D; lệch trung vị | D < 0,1; \|lệch\| < 10% |
| Thời lượng phiên | KS D; lệch trung vị | D < 0,1; \|lệch\| < 10% |
| Think time | KS D; lệch trung vị | D < 0,1; \|lệch\| < 10% |
| Tỉ lệ loại thao tác | JSD | < 0,05 |
| Dáng theo giờ; đỉnh/trung bình; index of dispersion; Hurst | Pearson; các chỉ số dồn cục | Chỉ báo cáo, **không** ngưỡng |

Giải thích các thước đo bằng lời thường:

- **KS D (Kolmogorov–Smirnov):** vẽ hai đường "bao nhiêu % phiên có giá trị ≤ x" chồng lên nhau; D là chỗ hai đường cách xa nhất. D = 0 là trùng khít, D = 0,1 là có một điểm lệch 10 điểm phần trăm. Đo **cả hình dạng** phân phối.
- **Lệch trung vị:** trung vị (giá trị giữa) của nguồn lệch bao nhiêu % so với trung vị hold-out. Chỉ nhìn **một điểm** của phân phối.
- **JSD (Jensen–Shannon):** hai "giỏ hàng" thao tác (bao nhiêu % đọc bài, bao nhiêu % mở khóa…) khác nhau đến đâu. 0 là giống hệt.
- **Pearson dáng giờ:** đường đông vắng theo giờ của run và của hold-out có cùng dáng không (1 = cùng dáng).
- **Đỉnh/trung bình, index of dispersion, Hurst:** độ "dồn cục". Dispersion = phương sai/trung bình số request mỗi ô 30 s (đến ngẫu nhiên đều ≈ 1, lớn hơn là dồn cục). Hurst gần 1 là có đợt đông kéo dài (phụ thuộc dài hạn).

**Điều kiện kết luận "giống thật"** (ADR-007, chốt trước): bán thực đạt **mọi** ngưỡng **và** gần hold-out hơn hai nguồn đơn giản. Ngưỡng ghi cứng trong code (`THRESHOLDS = {jsd: 0.05, ks_d: 0.1, median_rel: 0.1}` ở `tools/realism.mjs`) trước khi chạy.

### 5.2. Ba run so sánh `r2` (19/11/2026)

Cùng stack, cùng 2.880 s, chạy lần lượt trên `main` `ba2d7da`, TTL token 600 s (để đo hành vi người dùng không lẫn nhiễu 401):

- (a) **Mức 1** `w14-t04-level1-r2`: W1 1 VU, W3 4 VU; 11.406 request.
- (b) **Mức 2 thuần** `w14-t04-assumed-r2`: kế hoạch `assumed-normal-mixed-k4-v1`; 10.163 request.
- (c) **Bán thực** `w14-t04-moodle-r2`: kế hoạch `moodle-normal-mixed-k4-v1` (ngày 30, 43, 52, 42); 12.880 request; lỗi 0,04% (5 `EOF`, thử lại được).

**Đo ở phía client, không ở log gateway** như thiết kế viết: log gateway không mang định danh người dùng hay phiên, nên không cắt được phiên ở phía server. Bộ đo dùng nhật ký k6 (mỗi dòng là một request đã thật sự gửi tới gateway). Bỏ `LOGIN`, `DASH`, `REGISTER`, `REFRESH` ở mọi nguồn vì log Moodle không có các bước này.

| Đại lượng | (a) Mức 1 | (b) Mức 2 thuần | (c) Bán thực | Hold-out |
| --- | --- | --- | --- | --- |
| Phiên quan sát | 1.462 | 1.111 | 1.245 | 9.709 |
| KS D thao tác/phiên | 0,423 | 0,158 | **0,087** | |
| Lệch trung vị thao tác | +133% | **0%** | **0%** | trung vị 3 |
| KS D thời lượng | 0,684 | 0,288 | **0,099** | |
| Lệch trung vị thời lượng | −87% | −44% | −42% | trung vị 65 s |
| KS D think time | 0,962 | 0,118 | **0,075** | |
| Lệch trung vị think | −89% | +20% | **0%** | trung vị 14 s |
| JSD tỉ lệ thao tác | 0,300 | 0,132 | **0,019** | |
| Pearson dáng giờ | −0,02 | 0,68 | 0,96 | |
| Đỉnh/trung bình | 1,25 | 2,08 | 3,16 | 4,02 |
| Index of dispersion | 0,14 | 5,03 | 10,03 | 9,78 |
| Hurst | 0,30 | 0,99 | 0,98 | 0,97 |
| **Đạt ngưỡng** | **0/7** | **1/7** | **6/7** | |

(Đậm = đạt.) Đọc bảng:

- **Mức 1** đúng như "máy bắn request": tải phẳng (dispersion 0,14), phiên dày thao tác, gần như không nghỉ.
- **Mức 2 thuần** có trung vị số thao tác đúng (tham số giả định chọn theo OULAD) nhưng hình dạng lệch (KS D 0,158; JSD 0,132): bảng xác suất tự đặt không tái tạo được hành vi thật.
- **Bán thực** gần hold-out nhất ở **mọi** dòng; dispersion và Hurst gần như trùng hold-out. Trượt duy nhất: **trung vị thời lượng −42%**. KS D thời lượng 0,099 đạt nhưng chỉ cách ngưỡng 0,001, nên **không dùng làm luận điểm**.
- Lần đo pilot `r1` (18/11, code trước review, TTL 60 s) cho số gần trùng; bán thực 5/7 vì KS D thời lượng 0,101. Chênh 5/7 → 6/7 nằm trong dao động giữa hai lần chạy, **không coi là cải thiện**. Bản pilot của báo cáo từng ghi nhầm mức 2 thuần 2/7; đúng là 1/7.

### 5.3. Chẩn đoán: vì sao trượt, và vì sao v1 có vấn đề

Để tách "lỗi của bộ phát" khỏi "khác biệt có sẵn trong dữ liệu", chạy cùng bộ đo trên các cặp khác (không chỉnh gì theo kết quả):

| So sánh | KS D thao tác | KS D thời lượng | Lệch trung vị thời lượng | KS D think |
| --- | --- | --- | --- | --- |
| Run bán thực so với **chính kế hoạch** của nó | 0,018 | 0,020 | −3% | 0,075 |
| Kế hoạch `normal-mixed` so với hold-out | 0,072 | 0,088 | −40% | 0,020 |
| **Toàn bộ đoạn xây (60 ngày) so với hold-out** | 0,069 | 0,064 | **−37%** | 0,026 |

Ba kết luận:

1. **Bộ phát trung thành với kế hoạch** (KS D khoảng 0,02). Phần lệch không nằm ở cách phát lại.
2. **Hai nửa của chính log thật đã lệch −37%** về trung vị thời lượng. Nghĩa là với ngưỡng "lệch < 10%", **dữ liệu thật của chính LMS đó cũng trượt**. Một thước đo mà hàng thật cũng không qua thì không phân biệt được hàng tốt với hàng xấu.
3. **Vì sao trung vị nhảy xa dù KS D nhỏ:** khoảng 18% phiên chỉ có một thao tác (thời lượng đúng 0), và quanh trung vị phân phối rất thưa. Một dịch chuyển nhỏ của cả đường phân phối làm trung vị "nhảy" sang chỗ khác. Thêm nữa, 31 ngày cuối học kỳ là giai đoạn gần thi, phiên dài hơn. Ví von: đo chiều cao "học sinh đứng giữa" của một lớp mà lớp chia hai nhóm rõ (rất thấp và rất cao, ít người ở giữa); thêm bớt vài em là người đứng giữa đổi hẳn.

Thêm: think time của run lệch thêm khoảng 0,05 KS D chỉ vì log ghi theo **giây nguyên** còn run đo bằng số thực. Đây là giới hạn của phép đo, không phải hành vi khác.

**Hai lỗi đo đã sửa** sau lần chạy đầu (công cụ đo sai đại lượng, không phải đổi ngưỡng): (1) k6 ≥ 0.41 ghi `vu`, `iter` vào `metadata` chứ không vào tag, nên mức 1 bị dồn thành 2 "phiên" (sửa thành 1.507); (2) thời lượng phiên của run từng tính cả thời gian server xử lý, trong khi log tính tổng khoảng nghỉ (sửa: KS D thời lượng bán thực 0,174 → 0,101).

**Kết luận theo v1** (giữ nguyên tới nay): **chưa đạt**. Chỉ được nói "bán thực gần hold-out hơn mức 1 và mức 2 thuần trên mọi đại lượng đo". Theo ADR-007, **không được đổi ngưỡng sau khi xem số**; muốn đổi phải viết **phiên bản tiêu chí mới**, ghi lý do trước lần đo kế tiếp và báo cáo song song tiêu chí cũ. Đó chính là task-07 tuần 15.

---

## 6. Task-07 tuần 15: tiêu chí độ thực v2 đăng ký trước (PR #98, bổ sung PR #108)

**Ý chính:** v2 đổi câu hỏi từ "lệch có nhỏ hơn một con số tự chọn không" sang "lệch có **nhiều hơn mức các nhóm ngày thật vẫn thường lệch nhau** không". Ngưỡng do dữ liệu quyết định. Tiêu chí được commit **trước** khi chấm run nào; bằng chứng chính là 10 run chạy **sau** đó: 10/10 đạt v2.

### 6.1. Ví von: mẻ bánh của tiệm

Muốn kiểm một mẻ bánh làm theo công thức của tiệm có "giống bánh của tiệm" không:

- **v1** dùng thước cố định: cân nặng lệch dưới 10%. Nhưng hai mẻ bánh thật của chính tiệm (mẻ đầu tháng, mẻ cuối tháng) đã lệch 37%. Thước này đánh trượt cả bánh thật.
- **v2** lấy 1.000 mẻ bánh thật của tiệm làm chuẩn, xem mỗi mẻ lệch "mẻ kiểm tra" (hold-out) bao nhiêu. Mẻ của em đạt nếu nó **không lệch hơn 95% mẻ thật**.

### 6.2. Định nghĩa v2 (`workload-realism-criteria-v2.md` mục 2; hằng `CRITERIA_V2` trong `tools/realism-v2.mjs`)

1. **Cùng 7 đại lượng** và cùng bộ đo như v1, cùng hold-out (ngày 60–90).
2. **Làm tròn mốc thời gian của run xuống giây** (`timeResolutionMs` = 1000), vì log ghi theo giây. Riêng việc này đưa KS D think time của bán thực từ 0,075 về 0,029.
3. **Nhóm ngày tham chiếu:** rút **1.000 nhóm**, mỗi nhóm `k` = 4 ngày khác nhau, từ **đoạn xây** (seed 20261119). Pool ngày theo profile: `normal-mixed` lấy ngày có số phiên trong khoảng tứ phân vị [Q1, Q3] = [204, 576] (31 ngày); `healthy-spike` lấy ngày có số phiên ≥ Q3 (16 ngày). Mỗi nhóm dựng thành kế hoạch đúng như kế hoạch phát lại.
4. **Cùng cỡ mẫu:** nguồn có `n` phiên thì mỗi nhóm tham chiếu cũng rút (có hoàn lại) đúng `n` phiên rồi mới đo, để nhiễu do cỡ mẫu ngang nhau.
5. **Điểm:** mỗi khoảng cách của nguồn đổi thành **thứ hạng giữa** (mid-rank) trong 1.000 nhóm: (số nhóm lệch ít hơn + ½ số nhóm lệch bằng) / 1.000. **Điểm = thứ hạng lớn nhất** trong 7 đại lượng (đại lượng tệ nhất quyết định).
6. **Ngưỡng `tau`** = phân vị 95% của điểm của chính các nhóm thật (mỗi nhóm xếp hạng so với 999 nhóm còn lại). **Đạt khi điểm ≤ `tau`.**
7. Quá trình đến (dáng giờ, đỉnh/trung bình, dispersion, Hurst): chỉ báo cáo cạnh khoảng 2,5–97,5% của nhóm thật, không ngưỡng.

**Đọc điểm thế nào:** điểm 0,49 nghĩa là ở đại lượng tệ nhất, khoảng 49% nhóm ngày thật lệch hold-out ít hơn nguồn, tức nguồn nằm giữa đám đông, bình thường. Điểm 1,000 nghĩa là nguồn lệch hơn **mọi** nhóm thật.

**Vì sao `tau` khoảng 0,99 chứ không phải 0,95:** điểm lấy **lớn nhất** trong 7 thứ hạng. Một nhóm thật chỉ cần một trong 7 đại lượng rơi vào vùng cao là điểm cao. Nếu đòi từng đại lượng ≤ 0,95 thì dữ liệu thật sẽ trượt nhiều hơn 5%. Lấy phân vị 95% của chính "điểm lớn nhất" thì đúng 5% nhóm thật trượt, như ý định.

**Kết luận "giống thật" theo v2** chỉ được viết khi bán thực **đạt** và có điểm **thấp hơn** cả mức 1 lẫn mức 2 thuần (giữ cấu trúc điều kiện của v1).

### 6.3. Đăng ký trước và thiên lệch đã thú nhận

- Tài liệu và mã chấm được push ở commit **`602230b`, 19/11/2026 15:18 +07**, trước khi chấm bất kỳ run nào theo v2, kể cả ba run `r2` đã có. Sau đó **không sửa**; muốn đổi phải viết v3.
- **Thiên lệch ghi thẳng trong tài liệu:** v2 được nghĩ ra **sau khi** xem kết quả v1. Vì vậy chấm lại `r2` theo v2 là "chấm sau khi xem dữ liệu", chỉ là kiểm tra hợp lý. **Bằng chứng chính** phải là run chạy sau thời điểm đăng ký, trên nhóm ngày chưa ai đo.
- **Đổi cách làm ngày 19/11:** ban đầu card định chạy 3 run nhiều seed trên cùng kế hoạch để đo dao động. Bỏ, vì ở mức 2+ đổi seed không đổi phiên (mục 3.3): r1 và r2 khác cả code lẫn TTL mà KS D thời lượng chỉ đổi 0,101 → 0,099. Dao động thật nằm ở **nhóm ngày log**, và v2 đã đưa nó vào phân phối tham chiếu.

### 6.4. Kết quả

**Chấm lại `r2` (sau khi xem dữ liệu):**

| | Mức 1 | Mức 2 thuần | Bán thực |
| --- | --- | --- | --- |
| Điểm / `tau` | 1,000 / 0,987 | 1,000 / 0,987 | **0,490 / 0,986** |
| Đạt v2 | không | không | **có** |

Phân vị 95% của nhóm ngày thật: KS D thời lượng **0,17**, lệch trung vị thời lượng **65%** (so với 0,1 và 10% của v1). Lệch −42% của bán thực chỉ có thứ hạng 0,42: gần một nửa nhóm ngày thật lệch hold-out nhiều hơn thế. v2 vẫn phân biệt được nguồn: mức 2 thuần trượt ở think time (KS D 0,118 so với phân vị 95% là 0,05) và tỉ lệ thao tác (JSD 0,132 so với 0,09).

**Bằng chứng chính: 10 run train/validation của dataset v0** (chạy từ 23/11/2026 09:14Z, **bốn ngày sau** đăng ký; chấm **mọi** run đang giữ slot, không chọn run):

| Profile | Run đạt v2 | Nhóm ngày khác nhau đạt v2 | Run đạt v1 | Điểm v2 |
| --- | --- | --- | --- | --- |
| `normal-mixed` | 7/7 (3 khỏe, 4 có lỗi) | 2/2 | 0/7 | 0,386–0,687 |
| `healthy-spike` | 3/3 (khỏe) | 2/2 | 0/3 | 0,499–0,919 |
| **Tổng** | **10/10** | **4/4** | **0/10** | |

- **Mọi run trượt v1** ở lệch trung vị thời lượng, đúng như chẩn đoán mục 5.3. Một số run trượt thêm KS D thao tác (0,104–0,105), JSD (0,071) hoặc trung vị think (14%); theo v2 các khoảng cách đó vẫn trong dao động của ngày thật.
- **Run có lỗi vẫn đạt.** Lỗi chỉ đổi phần nhỏ của phiên trong cửa sổ lỗi. Riêng C6 (`identity` bị dừng): 213/1.160 phiên học viên (18,4%) `auth_failed` không có thao tác, chỉ còn 947 phiên quan sát, vẫn đạt (0,593). Run khỏe là bằng chứng sạch hơn.
- **Số mẫu độc lập ít hơn số dòng.** Phiên do ngày log quyết định, seed chỉ đổi phần phụ. Hai run train `normal-mixed` ghép được 1.265/1.265 phiên cùng số thao tác. Thực chất chỉ có **4 nhóm ngày**: train NM (36, 42, 31, 48), validation NM (6, 52, 29, 13), train HS (39, 26, 33, 20), validation HS (46, 41, 19, 44). Tỉ lệ "theo nhóm ngày" (4/4) mới là số mẫu độc lập.
- **Dáng theo giờ:** nhóm validation `normal-mixed` có Pearson 0,68, **ngoài** dải 0,74–0,97 của ngày thật (C6: 0,38). Nguyên nhân ở 4 ngày được chọn, không ở bộ phát: tính trên chính file kế hoạch cũng ra 0,677. Đại lượng này không có ngưỡng nên không làm run trượt, nhưng phải ghi.

**Bổ sung cho `healthy-spike` (PR #108, 25/11/2026).** Điều kiện thứ hai (bán thực tốt hơn nguồn đơn giản) ở `healthy-spike` chưa có số vì `r2` chỉ chạy `normal-mixed`. Cấu hình và luật được **commit trước khi chạy** (`53b9f9a`): được viết "giống thật" khi điểm của **cả hai** nguồn đơn giản **> 0,919** (điểm cao nhất của ba run bán thực `healthy-spike`); mỗi nguồn đúng một run, không chạy lại vì điểm.

| | Mức 2 thuần | Mức 1 |
| --- | --- | --- |
| Run | `pilot-healthy-healthy-spike-s401-20261125t030333z` | `w15-t07-level1-healthy-spike` (3 VU W1 + 13 VU W3) |
| Phiên quan sát | 3.891 | 6.216 |
| Điểm v2 / `tau` | **1,000 / 0,988** | **1,000 / 0,987** |

Cả hai 1,000 > 0,919: điều kiện thỏa. Mức 2 thuần lại trượt rõ ở thời lượng, think time, tỉ lệ thao tác.

### 6.5. Kết luận được phép viết

- **Theo v1:** chưa đạt ở run nào (`r2` và 10 run dataset). **Không** dùng cụm "giống thật" theo v1.
- **Theo v2:** được viết **"traffic học viên bán thực `normal-mixed` giống thật theo tiêu chí v2"** và **"traffic học viên bán thực `healthy-spike` giống thật theo tiêu chí v2"**.
- Kết luận **chỉ cho học viên**; giảng viên, admin, job lịch là mức 2 giả định.
- Cả v1 lẫn v2 giữ nguyên; kết quả trên không dẫn tới sửa tiêu chí nào.

### 6.6. Bốn giới hạn bắt buộc đi kèm

Mỗi lần viết "giống thật theo v2" phải kèm (báo cáo độ thực mục 12):

| # | `normal-mixed` | `healthy-spike` |
| --- | --- | --- |
| 1 | **Nghĩa hẹp của v2 với bán thực:** kế hoạch bán thực chính là một nhóm ngày thật, nên v2 chỉ kiểm (a) bộ phát giữ đúng hình dạng phiên của kế hoạch và (b) nhóm ngày đã chọn không bất thường ở 7 đại lượng. v2 **không** chứng minh log Moodle giống người dùng của LMS đề tài | Như bên trái; thêm: pool chỉ 16 ngày và 8 ngày của hai nhóm bán thực chiếm một nửa pool, nên vế (b) yếu hơn |
| 2 | Dáng theo giờ của nhóm validation (0,68) nằm ngoài dải của ngày thật | 1/4 ngày nhóm validation và 2/4 ngày nhóm train đã nằm trong kế hoạch được đo trước đó |
| 3 | 1/4 ngày của mỗi nhóm đã nằm trong kế hoạch `r2` (ngày 42 ở train, 52 ở validation) | Chỉ 2 nhóm ngày độc lập |
| 4 | Chỉ 2 nhóm ngày độc lập; phép so với nguồn đơn giản là **chấm sau khi xem dữ liệu** (dùng lại `r2`) | Mỗi nguồn đơn giản một run, một seed; luật đặt sau khi biết điểm bán thực nhưng trước khi có số của nguồn đơn giản |

**Giới hạn 1 là quan trọng nhất khi bảo vệ.** Với mức 1 và mức 2 thuần, v2 là phép thử thật (hai nguồn này không lấy từ log nên phải tự nằm trong dao động của dữ liệu thật, và cả hai trượt). Với bán thực, v2 chủ yếu kiểm "phát lại có đúng không" và "chọn ngày có lạ không". Câu hỏi "người học ở Perugia có giống người dùng LMS của em không" thì **không phép đo nào trong đồ án trả lời được**, vì LMS đề tài không có người dùng thật.

Mẫu câu gợi ý cho báo cáo: *"Traffic học viên được phát lại từ 34.247 phiên thật của log Moodle Unistudium 2022 (95,2% số dòng ánh xạ được). Theo tiêu chí v2 đăng ký trước (commit `602230b`), traffic bán thực đạt ở 10/10 run train/validation (4/4 nhóm ngày), còn hai nguồn giả lập đơn giản đều có điểm tối đa 1,000. Theo ngưỡng cố định v1, không run nào đạt, vì ngưỡng trung vị thời lượng đánh trượt cả hai nửa của chính log thật (−37%). Kết luận có nghĩa hẹp: bộ phát trung thành với phiên thật và các nhóm ngày được chọn không bất thường; nó không chứng minh hành vi trong log giống người dùng của LMS đề tài."*

---

## 7. Task-02 tuần 15: điểm gãy tải `λ_knee` và đóng băng profile (PR #94)

**Ý chính:** tăng dần tốc độ người dùng mới vào hệ thống để tìm mức cao nhất mà stack còn "khỏe". Đo được **`λ_knee` ≥ 5,6 phiên/s**, chỉ là **cận dưới** vì máy sinh tải hết RAM trước khi LMS gãy. Từ đó chốt hai profile dưới trần an toàn, giữ `k` = 4.

### 7.1. Vì sao cần điểm gãy

Run khỏe phải **thật sự khỏe**: nếu tải quá cao làm hệ thống tự chậm hoặc tự lỗi, thì "bình thường" mà AI học được đã chứa sự cố, và báo động trên run đó không biết là đúng hay sai. Nhưng tải cũng phải **đủ cao** để có tín hiệu. Nguyên tắc (`workload-design-v1` mục 8.4): đỉnh `normal-mixed` ≤ **0,35 × `λ_knee`**, đỉnh `healthy-spike` ≤ **0,8 × `λ_knee`**. Hai hệ số này là **giả định**, chừa biên cho lúc có lỗi làm phiên dài ra.

Ví von: đổ nước vào phễu nhanh dần cho tới khi tràn; tốc độ cuối cùng chưa tràn là sức chứa của phễu.

### 7.2. Cách đo

- Scenario `scenarios/knee.js`: chỉ học viên, phiên lấy lần lượt từ kế hoạch `normal-mixed` (phiên thật). Tốc độ bắt đầu phiên **không đổi trong mỗi bậc 3 phút**, bắt đầu 0,2 và tăng 0,2 phiên/s mỗi bậc.
- Cả lịch là **một** scenario `ramping-arrival-rate` (bậc nhảy bằng stage dài 0 s). Tách mỗi bậc thành scenario riêng thì k6 phải dựng sẵn tổng VU của mọi bậc: 11.948 VU, không chạy nổi.
- Chấm bằng `health-check.mjs --steps` theo từng bậc (bỏ 60 s đầu mỗi bậc làm khoảng chuyển tiếp), dùng đúng tiêu chí "khỏe" ở mục 4.2. `λ_knee` = bậc khỏe cuối cùng trước bậc đầu tiên không khỏe. Mỗi vi phạm được phân nguyên nhân: `client` (máy/k6), `system` (stack) hay `mixed`.

### 7.3. Kết quả (19/11/2026)

| Run | Cấu hình | Kết quả |
| --- | --- | --- |
| `w15-t02-knee-r1` | 0,2 → 5,0 phiên/s, 25 bậc, 1.000 học viên seed, seed 21 | 11.699 phiên, 0 iteration bị bỏ. **LMS khỏe mọi bậc** (p95 Gateway 37–40 ms, ngoài mong đợi ≤ 0,24%). Vi phạm đầu tiên: **bộ nhớ Grafana** 93–99% giới hạn 512 MiB ở bậc 1–8 (11.397 lần chạm trần, không OOM), nguyên nhân `system` ở stack quan sát, dù không ai mở dashboard |
| Sửa | Nâng Grafana lên 768 MiB (commit `8530e52`); **tiêu chí giữ nguyên** | |
| `w15-t02-knee-r2` | 4,0 → 5,6 phiên/s, 9 bậc, **1.500** học viên seed (để không dùng chung tài khoản), seed 22 | 7.775 phiên, 1.261 VU, 0 iteration bị bỏ. **Cả 9 bậc khỏe**; Grafana cao nhất 74% |

**Vì sao chỉ là cận dưới (≥ 5,6):** stack **chưa gãy** ở bậc cao nhất đã đo. p95 Gateway đứng yên 37–40 ms, CPU cả máy chỉ khoảng 11%. Thứ chạm giới hạn trước là **máy sinh tải**: k6 cần khoảng 4 GB RAM cho khoảng 1.260 VU, RAM trống của máy xuống 4,2–4,4 GB (gần mức an toàn 4 GB của máy 15 GB). Muốn đo cao hơn phải có máy sinh tải riêng. Tức là: phễu chưa tràn, nhưng vòi bơm đã hết sức.

**Hệ quả của cận dưới:** trần thật của LMS cao hơn hoặc bằng 5,6, nên trần `normal-mixed` 1,96 và `healthy-spike` 4,48 tính từ 5,6 là **thận trọng** (an toàn hơn hoặc bằng biên đã định). Điều không biết được: hệ thống gãy ở đâu và gãy kiểu gì.

**Giới hạn khác của phép đo:** LMS không đặt giới hạn bộ nhớ, nên tiêu chí bộ nhớ thực tế chỉ tác dụng với container quan sát; "LMS khỏe" chủ yếu dựa trên p95, phản hồi ngoài mong đợi, phiên bỏ ngang. Các bậc 0,2–3,8 với Grafana 768 MiB suy từ r1 (nơi chỉ Grafana vi phạm). p95 37–40 ms là giá trị nội suy trong một ô histogram 25–50 ms, chỉ cho biết mức, không đủ mịn để nói xu hướng.

### 7.4. Chốt mức tải và đóng băng profile

| Profile | Đỉnh kế hoạch (phiên/s, ô 60 s) | Trần | Tỉ lệ so với `λ_knee` | Kết quả |
| --- | ---: | ---: | ---: | --- |
| `normal-mixed` | 1,18 | 0,35 × 5,6 = **1,96** | 0,21 | đạt |
| `healthy-spike` | 4,3 | 0,8 × 5,6 = **4,48** | 0,77 | đạt |

- **Giữ `k` = 4.** Phần dư của `normal-mixed` (mới dùng 0,21 × `λ_knee`) được ghi lại, **không tự tăng** tải.
- **Profile đóng băng:** `normal-mixed@v1` = kế hoạch `moodle-normal-mixed-k4-v1`; `healthy-spike@v1` = `moodle-healthy-spike-k4-v1`; cùng lịch giảng viên/admin `params/staff-assumed-v1.json`. Số VU dựng sẵn không thuộc nội dung tải nên đổi số VU không đổi phiên bản.
- RAM của k6 ở đỉnh spike: 3,07 GiB, máy còn ≥ 5,1 GB.

**Kế hoạch theo split cho dataset** (cùng luật chọn ngày, nhưng mỗi tập lấy ngày từ nhóm ngày riêng theo luật `day-split-v1`; chi tiết ở [`13`](13-week-14-15-faults-runner-pilot-dataset.md)). Kiểm với trần 1,96 / 4,48:

| Split | `normal-mixed` đỉnh | `healthy-spike` đỉnh |
| --- | ---: | ---: |
| train | 1,63 | 3,83 |
| validation | **2,43** (vượt) | 3,53 |
| test (nhóm 1) | 1,22 | 4,02 |

Validation `normal-mixed` vượt trần vì ngày 6 và ngày 13 cùng thứ trong tuần, cùng có đợt đăng nhập dồn khoảng 12:00 (81 và 49 phiên trong cùng ô 60 s), chồng lên nhau. Nhóm **không đổi luật chọn ngày sau khi xem số**; giữ kế hoạch với điều kiện run khỏe validation `normal-mixed` phải đạt tiêu chí khỏe. Kết quả: đạt (p95 lớn nhất 0,091 s, ngoài mong đợi 0,16%, bỏ ngang 0,47%). Lập luận phụ: đỉnh 2,43 chỉ kéo dài một ô 60 s và bằng 0,43 lần cận dưới 5,6. Ngoại lệ tương tự lặp lại ở tuần 19 với kế hoạch test nhóm 3 (đỉnh 1,98, vượt 1%; xem [`17`](17-week-19-freeze-and-preregistration.md) mục 3.1).

---

## 8. Những gì đã thay đổi so với thiết kế ban đầu

| Thiết kế cũ (ở đâu) | Thực tế | Lý do |
| --- | --- | --- |
| Học viên dùng mức 2: người ảo với xác suất tự đặt (`09` mục 4.4, plan v0.3) | Học viên dùng **mức 2+** phát lại phiên thật; mức 2 chỉ còn cho giảng viên/admin/job lịch | ADR-007: xác suất tự đặt không trả lời được "số này ở đâu ra" |
| Ước tính 90,6% dòng log ánh xạ được (`07` mục 11.1, ADR-007) | **95,2%** (198.095/208.109) | Bảng ánh xạ chính thức đầy đủ hơn |
| Giờ bắt đầu phiên theo **Poisson** trong mỗi giờ (`07` mục 11.1, `research-defense/02` mục 2.3, `workload-design-v1` mục 7.7) | **Giờ bắt đầu thật** của log, độ phân giải 30 s | Đã có quá trình đến thật thì không thay bằng xấp xỉ; giữ được độ dồn cục |
| Đo độ thực **trên log gateway** (`research-defense/02` mục 3, `workload-design-v1` mục 10.4) | Đo **phía client** (nhật ký k6) | Log gateway không có định danh phiên |
| Chỉ có ngưỡng v1; "không đạt thì báo đúng số, không đổi ngưỡng" (`07` mục 11.2, `research-defense/02` mục 3) | v1 **trượt** (6/7, rồi 0/10); thêm **v2 là phiên bản mới, đăng ký trước**; báo song song cả hai | Ngưỡng v1 đánh trượt cả dữ liệu thật (−37%) |
| "Mỗi người dùng một tài khoản cố định" (card task-02 tuần 14) | **Gán tài khoản theo phiên**, không cho hai phiên chồng trên một tài khoản | 1.071 cặp phiên cùng người chạy chồng khi nén, gây 409 |
| Tải mục tiêu "khoảng 5–20 request/s" (`research-defense/02` mục 2.3) | Chốt bằng `λ_knee`: `k` = 4; khoảng 4,8 request/s (`normal-mixed`) và 17,8 request/s (`healthy-spike`) theo tính thô của người viết | Trần tải phải dựa trên đo, không dựa trên con số mục tiêu |
| Mức 2: tham số, kiên nhẫn, đường cong, nhịp nén "chưa chốt" (`09` mục 4.4, 4.6) | Đã chốt: 48 phút (2.880 s), `k` = 4, số VU 230/1.062, `λ_knee` ≥ 5,6 | Pilot tuần 14–15 |
| Ba profile đối chứng tùy chọn "chưa chốt" (`07` mục 2, `09` mục 4.5) | Không thêm `upload media peak`, `AI job healthy`; `notification batch` chỉ khi C1 vào | Pilot tuần 15: run khỏe đã có đủ upload và lời gọi AI, không báo nhầm |
| Cùng seed thì "cùng chuỗi thao tác" (`07` mục 2) | Cùng seed thì **kế hoạch phiên** trùng (hash), chuỗi thao tác trùng khoảng 98,5% (khác do thử lại); seed **không đổi phiên nguồn** | Phiên do ngày log quyết định |
| TTL token 60 s "chỉ bật cho run C6" (card task-05 tuần 14) | TTL 60 s cho **mọi** run thí nghiệm | Run khỏe và run lỗi phải cùng cấu hình |

**Chỗ lỗi thời trong `research-defense/02-semi-real-data.md`** (file đó dừng ở 17/11/2026, trước khi làm):

- "Trạng thái tại 17/11/2026 … mức 2+ làm ở tuần 14" → đã làm xong, có số đo.
- Mục 2.3 "Lúc bắt đầu phiên theo phân phối Poisson" → giờ thật của log, độ phân giải 30 s.
- Mục 2.3 "Mục tiêu khoảng 5–20 request/giây" → chốt bằng điểm gãy tải (mục 7).
- Mục 3 bước 3 "Đo trên log gateway" → đo phía client.
- Mục 3 bước 4 chỉ có ngưỡng v1 → v1 trượt; v2 đăng ký trước và kết quả 10/10; câu được phép viết kèm bốn giới hạn.
- Các phần còn đúng, dùng được khi bảo vệ: lý do chọn Unistudium thay OULAD, 95,2% và `access_prevented`, nén lịch không nén think time, chồng phiên có ghi hệ số, lý do không dùng LLM agent online, các giới hạn ở mục 5.

---

## 9. Nối với câu hỏi nghiên cứu và bằng chứng E1–E8

**Phần này đóng góp gì:**

- **Trả lời góp ý giữa kỳ thứ hai** ("traffic phải giống người thật; làm hướng khác thì phải chứng minh được"). Nhóm không chọn mức 3 online (AI agent đóng vai người) mà chọn phát lại hành vi thật, và **có chứng minh**: so ba nguồn trên hold-out, ngưỡng chốt trước, đăng ký trước, báo cả kết quả trượt.
- **Là nền của mọi bằng chứng E1–E8.** AI học "bình thường" từ run khỏe, và mọi run lỗi chạy trên nền tải này. Nếu tải là "đồ chơi" thì kết quả RCA dễ bị thổi phồng: Fang và cs. 2025 cho thấy đổi từ tải benchmark cũ sang tải theo hành vi, Top-1 trung bình của 11 phương pháp tụt còn 0,21 (xem [`08`](08-ai-rca-design.md) mục 7.3).
- **E1 (phát hiện dưới tải thật):** đo báo động giả trên run khỏe `healthy-spike` (ngày sát hạn quiz thật, đỉnh 4,3 phiên/s so với 1,18 của `normal-mixed`). Câu hỏi: ngưỡng tĩnh có nhầm "đông người" với "sự cố" không. Ở tập test có 3 run khỏe mỗi profile ([`17`](17-week-19-freeze-and-preregistration.md) mục 3.1).
- **E2:** run lỗi đặt **trùng cao điểm** (`--align-peak`) dựa trên chính kế hoạch phát lại, để detector và RCA phải phân biệt lỗi giữa lúc đông nhất.
- **Kiểm độ thực trên tập test đã đăng ký trước** (bản đăng ký mục về workload): task-06 tuần 19 chấm cả 22 run test theo v1 và v2, báo tỉ lệ đạt, không chọn run; không đạt thì vẫn giữ run và báo đúng số. Đã biết trước: 0/10 v1, 10/10 v2 trên train/validation.

**Câu hội đồng có thể hỏi**

1. **"Em nói traffic giống người thật, chứng minh thế nào?"**
   Gợi ý: phát lại 34.247 phiên thật của một LMS Moodle; giữ kín 31 ngày cuối làm hold-out; so ba nguồn bằng 7 đại lượng. Bán thực gần hold-out nhất ở mọi đại lượng (ví dụ JSD 0,019 so với 0,132 và 0,300). Theo tiêu chí v2 đăng ký trước: 10/10 run đạt, hai nguồn đơn giản điểm 1,000. Nói luôn nghĩa hẹp (giới hạn 1).

2. **"Em trượt tiêu chí rồi đổi tiêu chí, có phải dời cột gôn không?"**
   Gợi ý: không xóa v1, vẫn báo v1 trượt 0/10. v2 là **phiên bản mới**, lý do có số (hai nửa log thật lệch −37%, phân vị 95% của ngày thật là 65%), commit `602230b` **trước** khi chấm; bằng chứng chính là run chạy 4 ngày sau. Thiên lệch "nghĩ ra sau khi xem v1" được ghi thẳng trong tài liệu. v2 không dễ dãi: hai nguồn đơn giản vẫn trượt với điểm tối đa.

3. **"Log của một trường ở Ý thì liên quan gì LMS của em?"**
   Gợi ý: đúng là giới hạn, và v2 không chứng minh điều đó. Đây là log LMS công khai duy nhất có giờ tới giây và cho dùng lại; sự kiện Moodle ánh xạ được 95,2% sang API của LMS đề tài. Thay thế duy nhất là tự đặt xác suất, và mức 2 thuần cho thấy cách đó lệch xa hơn nhiều (KS D think time 0,118 so với 0,029 sau làm tròn).

4. **"Dồn cả ngày vào 48 phút và chồng 4 ngày, có làm hệ thống quá tải giả không?"**
   Gợi ý: chỉ nén giờ bắt đầu, giữ nguyên nhịp nghỉ của từng người. Mức tải đặt dưới trần đo được: `λ_knee` ≥ 5,6 phiên/s, `normal-mixed` chỉ dùng 0,21 và `healthy-spike` 0,77 lần cận dưới đó; cả hai profile đạt tiêu chí khỏe (p95 0,058 s). Báo cáo luôn ghi đã khuếch đại 4 lần; mức tải tuyệt đối không đại diện quy mô người dùng thật nào.

5. **"Sao không sinh giờ đến bằng Poisson như các bài kinh điển, hoặc dùng AI agent đóng vai người?"**
   Gợi ý: Poisson là mô hình xấp xỉ quá trình đến; đã có giờ thật thì giữ, và giờ thật giữ được độ dồn cục (dispersion 10,03 so với hold-out 9,78). AI agent online chậm (khoảng 8 giây mỗi bước), không tái lập, hành vi lệch người thật ([`research-defense/02`](research-defense/02-semi-real-data.md) mục 4).

---

## Tóm tắt

- Tuần 13 đã merge hết ngày 17/11/2026 (PR #75–#78, #80, **#81** thay #79). ADR-007 chuyển học viên sang **mức 2+**: phát lại phiên thật từ log Moodle Unistudium 2022; giảng viên/admin/job lịch vẫn mức 2 giả định.
- Task-01 tuần 14: 208.109 dòng log → **95,2%** ánh xạ được → **34.248** phiên (cắt ở 30 phút nghỉ); đoạn xây ngày 0–59 (24.538 phiên), hold-out ngày 60–90 (9.709 phiên, chỉ để kiểm chứng). Kế hoạch phát lại chồng `k` = 4 ngày, nén một ngày còn 2.880 s.
- Task-02 tuần 14: một iteration = một phiên; giờ bắt đầu **thật** của log ở độ phân giải 30 s, không Poisson; think time giữ như log; vẫn phản ứng như người khi lỗi. Cùng seed trùng 98,5% chuỗi thao tác.
- Task-03 tuần 14: hai profile khỏe; chạy cả ngày lộ lỗi 409 (hai phiên cùng người chạy chồng do nén lịch) và 401 ở setup; sửa bằng **gán tài khoản theo phiên** và thử lại; r4 đạt cả hai profile.
- Task-04 tuần 14: theo v1, bán thực 6/7, mức 2 thuần 1/7, mức 1 0/7; **chưa đạt**. Trượt trung vị thời lượng (−42%), trong khi hai nửa log thật cũng lệch −37%.
- Task-07 tuần 15: tiêu chí **v2** so với dao động của 1.000 nhóm ngày thật, đăng ký trước ở `602230b`; **10/10 run đạt v2, 0/10 đạt v1**; nguồn đơn giản điểm 1,000 ở cả hai profile. Được viết "giống thật theo v2", bắt buộc kèm bốn giới hạn, nghĩa hẹp là quan trọng nhất.
- Task-02 tuần 15: **`λ_knee` ≥ 5,6 phiên/s** (cận dưới, k6 hết RAM trước khi LMS gãy); trần 1,96 và 4,48; giữ `k` = 4; đóng băng `normal-mixed@v1`, `healthy-spike@v1`.

## Câu hỏi tự kiểm tra

1. Vì sao không dùng OULAD để phát lại phiên, dù nó lớn hơn log Unistudium?
   <details><summary>Đáp án</summary>OULAD chỉ có tổng click mỗi ngày của mỗi người, không có thời điểm trong ngày, nên không dựng được phiên (vào lúc nào, làm gì, nghỉ bao lâu). Unistudium có giờ tới giây và tên sự kiện chuẩn của Moodle. OULAD chỉ còn dùng để kiểm tra vĩ mô.</details>

2. Tỉ lệ 95,2% là tỉ lệ gì, và phần bị bỏ chủ yếu là gì?
   <details><summary>Đáp án</summary>Tỉ lệ số dòng log ánh xạ được sang thao tác của LMS (198.095/208.109), gồm thao tác riêng, sự kiện phụ gộp vào thao tác trước và sự kiện trùng. Phần bỏ 10.014 dòng, trong đó <code>access_prevented</code> (Moodle chặn truy cập) chiếm 8.961; còn lại là diễn đàn, nộp tệp… mà LMS đề tài không có.</details>

3. Hold-out là gì và vì sao không được dùng để chọn ngày hay chỉnh tham số?
   <details><summary>Đáp án</summary>31 ngày cuối của log (ngày 60–90, 9.709 phiên) được giữ kín. Nếu dùng nó để chọn hay chỉnh thì phép so cuối cùng chỉ cho thấy workload khớp với chính dữ liệu đã dùng để xây, giống ôn thi bằng chính đề thi.</details>

4. Khi nén một ngày còn 48 phút, cái gì bị nén và cái gì giữ nguyên? Việc này gây ra lỗi gì?
   <details><summary>Đáp án</summary>Chỉ nén giờ bắt đầu phiên (hệ số 30); think time trong phiên giữ như log để hành vi từng người không méo. Hệ quả: hai phiên của cùng một người ngoài đời cách nhau ≥ 30 phút có thể chạy chồng nhau khi phát lại (1.071 cặp ở <code>healthy-spike</code>), gây 409 <code>QUIZ_ATTEMPT_ALREADY_SUBMITTED</code>. Sửa bằng gán tài khoản theo phiên.</details>

5. Vì sao chọn giờ bắt đầu thật của log thay vì sinh Poisson?
   <details><summary>Đáp án</summary>Poisson chỉ là mô hình xấp xỉ quá trình đến thật; ở đây đã có giờ thật (tới giây) thì giữ nó. Giờ thật giữ được độ dồn cục: index of dispersion của bán thực 10,03 so với hold-out 9,78. Độ phân giải là 30 giây chạy (15 phút ngày thật); bên trong mỗi ô k6 rải đều.</details>

6. Ở mức 2+, đổi <code>WORKLOAD_SEED</code> thì cái gì thay đổi? Điều này ảnh hưởng thế nào tới cách đếm số mẫu độc lập?
   <details><summary>Đáp án</summary>Chỉ phần ngẫu nhiên của bộ phát (gán tài khoản, độ kiên nhẫn) đổi; phiên được phát vẫn lấy từ cùng file kế hoạch. Vì vậy hai run cùng kế hoạch khác seed gần như trùng số đo; số mẫu độc lập là số nhóm ngày (4), không phải số run (10).</details>

7. Theo v1, bán thực trượt tiêu chí nào? Vì sao nhóm kết luận ngưỡng đó có vấn đề?
   <details><summary>Đáp án</summary>Trượt lệch trung vị thời lượng phiên (−42%, ngưỡng ±10%). Chính đoạn xây so với hold-out của log thật đã lệch −37%, do khoảng 18% phiên có thời lượng 0 và phân phối thưa quanh trung vị, cộng với cuối kỳ phiên dài hơn. Ngưỡng mà dữ liệu thật cũng trượt thì không phân biệt được workload tốt với xấu.</details>

8. Tiêu chí v2 tính điểm thế nào và khi nào một nguồn "đạt"?
   <details><summary>Đáp án</summary>Rút 1.000 nhóm 4 ngày thật từ đoạn xây (cùng cỡ mẫu với nguồn), đo khoảng cách của mỗi nhóm tới hold-out. Mỗi khoảng cách của nguồn đổi thành thứ hạng giữa trong 1.000 nhóm; điểm là thứ hạng lớn nhất trong 7 đại lượng. Đạt khi điểm ≤ <code>tau</code>, tức phân vị 95% điểm của chính các nhóm thật (khoảng 0,99).</details>

9. Vì sao việc nghĩ ra v2 sau khi thấy v1 trượt không làm kết quả mất giá trị hoàn toàn?
   <details><summary>Đáp án</summary>v2 là phiên bản mới, không xóa v1 (vẫn báo 0/10 v1). Tiêu chí và mã chấm được commit (<code>602230b</code>) trước khi chấm bất kỳ run nào; bằng chứng chính là 10 run chạy 4 ngày sau, chấm hết không chọn. Thiên lệch được ghi rõ; chấm lại <code>r2</code> theo v2 chỉ coi là kiểm tra hợp lý. v2 vẫn đánh trượt hai nguồn đơn giản với điểm 1,000.</details>

10. Với traffic bán thực, đạt v2 chứng minh được gì và không chứng minh được gì?
    <details><summary>Đáp án</summary>Chứng minh bộ phát giữ đúng hình dạng phiên của kế hoạch và nhóm ngày được chọn không bất thường ở 7 đại lượng. Không chứng minh hành vi của sinh viên Perugia giống người dùng của LMS đề tài; đây là giới hạn bắt buộc phải nói kèm.</details>

11. <code>λ_knee</code> đo được bao nhiêu và vì sao chỉ là cận dưới?
    <details><summary>Đáp án</summary>≥ 5,6 phiên/s. Ở bậc cao nhất đã đo, stack vẫn khỏe (p95 Gateway 37–40 ms, CPU máy khoảng 11%), nhưng k6 đã cần khoảng 4 GB RAM cho khoảng 1.260 VU và RAM trống của máy xuống 4,2–4,4 GB, nên không tăng tiếp được. Điểm gãy thật cao hơn hoặc bằng 5,6, chưa biết là bao nhiêu.</details>

12. Kế hoạch validation <code>normal-mixed</code> có đỉnh 2,43 phiên/s, vượt trần 1,96. Nhóm xử lý thế nào và vì sao?
    <details><summary>Đáp án</summary>Giữ kế hoạch, không đổi luật chọn ngày sau khi xem số (đổi luật lúc đó là chỉnh theo kết quả). Đặt điều kiện: run khỏe validation <code>normal-mixed</code> phải đạt tiêu chí khỏe, và đã đạt (p95 lớn nhất 0,091 s, bỏ ngang 0,47%). Đỉnh chỉ kéo dài một ô 60 s và bằng 0,43 lần cận dưới 5,6; nguyên nhân là ngày 6 và 13 cùng thứ trong tuần có đợt đăng nhập trùng giờ.</details>
