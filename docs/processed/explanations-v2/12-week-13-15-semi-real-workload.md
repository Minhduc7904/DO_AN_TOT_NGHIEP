# Tuần 13–15: traffic học viên phát lại từ log Moodle thật, và cách chứng minh nó "giống người thật"

> **File này giải thích gì:** đồ án tạo ra lượng truy cập (traffic) giống người học thật bằng cách nào, đo độ giống đó ra sao, và đặt mức tải bao nhiêu thì an toàn. Đây là phần trả lời góp ý giữa kỳ: "traffic giả lập phải gần hành vi người dùng thật". Phần gây lỗi, chấm đáp án và bộ dữ liệu nằm ở [`13`](13-week-14-15-faults-runner-pilot-dataset.md).
>
> **Nguồn gốc (canonical):**
>
> - Plan tuần: [tuần 13](../plan/weekly/week-13_2026-10-25_to_2026-10-31/weekly-overview.md), [tuần 14](../plan/weekly/week-14_2026-11-01_to_2026-11-07/weekly-overview.md) (task-01 → task-04), tuần 15 [task-02](../plan/weekly/week-15_2026-11-08_to_2026-11-14/task-02_find-load-knee-and-freeze-profiles.md) và [task-07](../plan/weekly/week-15_2026-11-08_to_2026-11-14/task-07_validate-workload-realism-v2.md)
> - Thiết kế và kết quả: [`workload-design-v1`](../architecture/workload-design-v1.md) (mục 2.3, 7, 8, 13, 15), [`workload-realism-report-v1`](../architecture/workload-realism-report-v1.md), [`workload-realism-criteria-v2`](../architecture/workload-realism-criteria-v2.md) (đăng ký trước, **không sửa sau 19/11/2026**), [ADR-007](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md), [`final-test-detection-report-v1`](../architecture/final-test-detection-report-v1.md) mục 4 (độ thực trên tập test)
> - Code: [`aiops-platform/load/`](../../../aiops-platform/load/README.md)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** Soát lại 28/12/2026. Workload làm và merge từ 17/11 tới 25/11/2026; số liệu tập test đo ngày 02–03/12/2026.

Đọc trước: [`07`](07-experiment-concepts.md) mục 2 (workload) và 11.1–11.2 (bán thực, hold-out). Nếu chưa quen thống kê, đọc [`02`](02-basic-concepts.md) mục 8.1 (trung vị, percentile) và 8.9 (KS, JSD).

---

## 0. Đọc nhanh trong một phút

Sau giữa kỳ, giảng viên góp ý: công cụ bắn request đều đặn thì trạng thái "bình thường" quá phẳng. Khi đó detector nào cũng bắt được lỗi và kết quả không thuyết phục. Phải làm traffic **giống người thật**, và nếu chọn cách khác cách được gợi ý thì **phải chứng minh được**.

Nhóm làm như sau:

1. **Lấy hành vi thật thay vì tự bịa.** Học viên được **phát lại từng phiên thật** từ log Moodle của Đại học Perugia: 208.109 dòng, 1.234 sinh viên, 91 ngày. Đổi được 95,2% số dòng sang thao tác của LMS đề tài. Giảng viên, admin và job lịch không có log công khai, nên dùng mô hình giả định.
2. **Chia log làm hai phần.** 60 ngày đầu để dựng workload ("đoạn xây"). 31 ngày cuối giữ kín ("hold-out"), chỉ dùng để kiểm tra.
3. **Phát lại cho đủ tải mà không méo hành vi.** Một ngày nén còn 48 phút, nhưng chỉ nén **giờ bắt đầu phiên**; nhịp nghỉ của từng người giữ nguyên. Bốn ngày log được chồng lên nhau (`k` = 4) để đủ đông.
4. **Đo rồi mới nói.** So traffic sinh ra với hold-out bằng 7 thước đo.
   - Tiêu chí ban đầu (**v1**, ngưỡng cố định): đạt 6/7, tức là **trượt**. Nhưng hai nửa của chính log thật cũng trượt ngưỡng đó.
   - Tiêu chí mới (**v2**, so với mức các ngày thật vẫn lệch nhau), **đăng ký trước** rồi mới chấm run mới: 10/10 run train/validation đạt, 21/22 run test đạt.
   - v1 vẫn được báo song song: không run nào đạt.
5. **Đặt trần tải an toàn.** Hệ thống còn khỏe ở 5,6 phiên/giây, mức cao nhất đo được. Hai cấu hình tải `normal-mixed@v1` và `healthy-spike@v1` được đóng băng dưới trần tính từ số này.

```text
log Moodle thật ─► cắt phiên ─► đoạn xây (ngày 0–59) ─► kế hoạch phát lại (k = 4, nén ×30) ─► k6 phát lại ─► run
(208.109 dòng)     (34.248)  └► hold-out (ngày 60–90) ───────────────────────────┐                            │
                                                                                 ▼                            ▼
                                                       so 7 đại lượng:  v1 (ngưỡng cố định)       0/10 dataset, 0/22 test
                                                                        v2 (dao động ngày thật)  10/10 dataset, 21/22 test
```

**Câu được phép nói:** "traffic học viên bán thực giống thật **theo tiêu chí v2** (đăng ký trước)", kèm bốn giới hạn ở mục 6.6. **Không** được nói "giống thật" trống không, hoặc "đạt tiêu chí độ thực ban đầu".

---

## 1. Tuần 13 đã chốt thế nào

Tuần 13 đổi hướng cách làm traffic. Trước đó học viên là "người ảo" có xác suất do nhóm tự đặt. ADR-007 đổi sang phát lại hành vi thật.

**Bốn mức workload sau ADR-007:**

| Mức | Là gì | Dùng cho |
| --- | --- | --- |
| 1 | Kịch bản cố định lặp lại, như máy bắn request | Thử nhanh; mốc so sánh "giả lập đơn giản" |
| 2 | Người ảo có mục tiêu, chọn thao tác theo xác suất **tự đặt** | Giảng viên, admin, job lịch. Bản "mức 2 thuần" cho học viên chỉ làm đối thủ khi so độ thực |
| **2+** | **Phát lại phiên thật** của học viên từ log Moodle | **Học viên**, nguồn traffic chính |
| 3 offline | LLM viết sẵn nhân vật và nội dung rồi đóng băng | Không làm |

"**Bán thực**" nghĩa là: phần học viên là hành vi thật (mức 2+), phần còn lại là mô phỏng. Lý do chọn từng mức có ở [`research-defense/02`](research-defense/02-semi-real-data.md) mục 2.

**Bảng hồ sơ PR** (chỉ để tra):

| Task | PR | Nội dung |
| --- | --- | --- |
| Tuần 13, task-01 | #78 | Tài liệu thiết kế workload |
| Tuần 13, task-02 | #76 | k6 mức 1: 7 hành trình cố định W1–W7 |
| Tuần 13, task-03, 04 | #75, #77 | Công cụ gây lỗi; xuất telemetry (xem [`13`](13-week-14-15-faults-runner-pilot-dataset.md)) |
| Tuần 13, task-05 | #81 | Data dictionary v2, kiểm chất lượng dữ liệu. Thay #79, vì #79 bị merge nhầm vào nhánh khác nên không tới `main` |
| Tuần 13, task-06 | #80 | ADR-007, plan v0.4 |
| Tuần 14, task-01 → 04 | #83; #85; #88 + #90; #89 + #91 | Mục 2; 3; 4; 5 của file này |
| Tuần 15, task-02, 07 | #94; #98 + #108 | Mục 7; mục 6 của file này |

**Trạng thái hồ sơ:** mọi task đã merge, nhưng tuần 13 trên `main` vẫn ghi "Chờ xử lý", tuần 14 và 15 ghi "Đang thực hiện". Lý do không nằm ở workload mà ở điều kiện 5 của Gate R: Bách tự dựng hệ thống từ máy sạch và giải thích W1–W7. Việc này được ghi ngoại lệ và dời tới lúc hoàn thiện đồ án (tuần 22–23).

---

## 2. Task-01 tuần 14: biến log Moodle thành "file phiên"

Log Moodle là một danh sách dòng rời rạc. k6 (công cụ tạo tải) cần biết "người này vào lúc mấy giờ, làm gì, nghỉ bao lâu". Task này viết bộ công cụ biến cái thứ nhất thành cái thứ hai, theo năm bước: tải log, đổi sự kiện sang thao tác của LMS, cắt thành phiên, giữ riêng phần kiểm tra, rồi dựng kế hoạch phát lại.

### 2.1. Dữ liệu: log Moodle Unistudium 2022

- **Là gì:** nhật ký thật của nền tảng học trực tuyến Moodle ở Đại học Perugia (Ý), một học kỳ năm 2022. Mỗi dòng ghi: ai (đã ẩn danh), làm sự kiện gì, ở khóa nào, lúc nào (tới giây). Log công khai trên Zenodo (record 13763175), giấy phép CC BY 4.0.
- **Quy mô:** 208.109 dòng; 1.234 sinh viên, mỗi người thuộc đúng một khóa (A 503, B 142, C 384, D 205); 45 loại sự kiện; 91 ngày liên tiếp.
- **Vì sao chọn bộ này:** đây là log LMS công khai duy nhất nhóm tìm được có đủ bốn điều: tải tự do, giờ tới giây, tên sự kiện chuẩn, cho phép dùng lại. Bộ OULAD của Đại học Mở Anh lớn hơn nhưng chỉ có **tổng click mỗi ngày**, nên không biết trong ngày người học vào lúc nào và nghỉ bao lâu. EdNet cấm dùng thương mại, KDD Cup 2015 không rõ giấy phép, MOOCCubeX là một tệp 21 GB.
- **Giới hạn:** mốc thời gian đã bị dịch đi và không ghi múi giờ, nên chỉ dùng được **hình dạng** đông vắng theo giờ. Một trường, 4 khóa, một học kỳ thì không đại diện cho mọi LMS.
- **Không commit dữ liệu:** log là dữ liệu của bên thứ ba. Repo chỉ giữ script tải và vân tay sha256 (chuỗi đặc trưng của tệp; tệp đổi một byte là chuỗi đổi). Script từ chối tệp có vân tay lệch.

### 2.2. Ánh xạ sự kiện và tỉ lệ 95,2%

Moodle và LMS đề tài là hai phần mềm khác nhau, nhưng người học làm những việc giống nhau: mở khóa, đọc bài, làm quiz. Vì vậy mỗi loại sự kiện Moodle được đổi thành một **thao tác** của học viên, rồi thành lời gọi API thật của LMS:

| Sự kiện Moodle | Thao tác | API được gọi khi phát lại |
| --- | --- | --- |
| `course_viewed` và các trang xem khóa | `OPEN_COURSE` | `GET /courses/:id/lessons`, `GET /student/courses/:id/progress` |
| `course_module_viewed` | `READ_LESSON` | `PUT /student/lessons/:id/progress` |
| `course_module_viewed` ngay trước `attempt_started` | `LIST_QUIZ` | `GET /student/lessons/:id/quizzes` |
| `attempt_started` | `START_QUIZ` | `GET /student/quizzes/:id`, `POST /student/quizzes/:id/attempts` |
| `attempt_updated` | `ANSWER` | `PUT /student/attempts/:id/answers` |
| `attempt_submitted`, `user_graded` | `SUBMIT` | `POST /student/attempts/:id/submit` |
| `discussion_viewed` | `NOTIF` | `GET /notifications/me`, có thể kèm đánh dấu đã đọc |
| `user_enrolment_created` | `ENROLL` | `POST /student/courses/:id/enrollments` |

Hai điểm cần biết khi đọc bảng. LMS đề tài không có diễn đàn, nên xem thảo luận được đổi thành đọc thông báo, là việc gần nhất. Vài sự kiện hiếm (`PROFILE`, `VIEW_MEDIA`, `BROWSE`) chiếm dưới 0,1% mỗi loại nên không liệt kê.

**Tỉ lệ 95,2% tính thế nào.** 198.095 dòng dùng được chia cho 208.109 dòng. Số dòng dùng được gồm ba nhóm:

- 171.892 dòng là một thao tác riêng;
- 18.476 dòng là sự kiện phụ đi kèm (ví dụ `attempt_viewed`), được gộp vào thao tác trước;
- 7.727 dòng là sự kiện trùng, tức cùng thao tác lặp lại trong vòng 1 giây.

10.014 dòng bị bỏ. Trong đó 8.961 dòng là `access_prevented` (Moodle chặn truy cập), không phải việc người học làm. Phần còn lại là diễn đàn, nộp tệp… mà LMS đề tài không có. ADR-007 từng ước tính 90,6% bằng một bảng ánh xạ thô; 95,2% là số chính thức.

### 2.3. Phiên: đơn vị phát lại

**Phiên** là một lần người dùng mở LMS, làm một chuỗi thao tác rồi rời đi. Log không ghi "lúc rời đi", nên phải đặt quy ước: nghỉ **quá 30 phút** thì coi là phiên mới. Đây là quy ước phổ biến trong phân tích log web.

Kết quả: **34.248 phiên**. Có 34.247 phiên chứa ít nhất một thao tác đổi được. Hai số đều đúng, chỉ khác cách đếm.

**Ví dụ một phiên thật** (người 465, khóa C, ngày log 30, vào lúc 8 giờ 45):

```text
mở khóa ─(nghỉ 27 giây)─► đọc bài ─(7 giây)─► mở khóa ─(7 giây)─► đọc bài ─► rời đi
```

Phiên này có 4 thao tác. Thời lượng là 27 + 7 + 7 = 41 giây. Khoảng nghỉ giữa hai thao tác gọi là **think time** (thời gian người dùng đọc, nghĩ trước khi bấm tiếp).

Phiên thật có những đặc điểm mà người tự đặt mô hình khó nghĩ ra:

- **Rất ngắn.** Một nửa số phiên có không quá **3 thao tác** và kéo dài không quá **46 giây**. Nhiều người vào xem nhanh rồi đi. Nhưng cũng có phiên tới 148 thao tác.
- **Nghỉ rất không đều.** Một phần tư số lần nghỉ dưới 7 giây, một nửa dưới 15 giây, nhưng 10% dài hơn 308 giây.
- **Chủ yếu là đọc.** `READ_LESSON` chiếm 46,5%, `OPEN_COURSE` 42,2%; mỗi thao tác quiz chỉ khoảng 2,2–2,4%.

### 2.4. Đoạn xây và hold-out

Muốn biết mình học thật hay học vẹt thì phải giữ riêng một đề không mở ra khi ôn. Ở đây cũng vậy: nếu dựng workload từ cả 91 ngày rồi so với chính 91 ngày đó, kết quả "giống" không có ý nghĩa.

| Phần | Ngày | Số phiên | Dùng để |
| --- | --- | ---: | --- |
| **Đoạn xây** | 0–59 (60 ngày) | 24.538 | Chọn ngày, dựng kế hoạch, đặt mọi tham số |
| **Hold-out** (phần giữ kín) | 60–90 (31 ngày) | 9.709 | **Chỉ** để kiểm độ thực. Không chỉnh gì theo phần này |

Log được cắt theo thời gian chứ không trộn ngẫu nhiên. Nhờ vậy hold-out thật sự là dữ liệu "của tương lai", chưa ai thấy. Cái giá phải trả: cuối học kỳ sát kỳ thi, người học dùng LMS khác đầu kỳ. Điều này quay lại ở mục 5.3.

### 2.5. Kế hoạch phát lại và hệ số chồng `k` = 4

**Vấn đề.** Một ngày bình thường trong log chỉ có khoảng 291 phiên. Mỗi phiên sinh khoảng 8,9 request, nén vào 48 phút (2.880 giây) thì tải là 291 × 8,9 ÷ 2.880 ≈ **0,9 request/giây**. Quá ít để detector thấy tín hiệu.

**Cách làm.** Chồng `k` ngày log lên cùng một run, như thể bốn ngày học diễn ra cùng lúc. Người dùng của mỗi ngày được gắn hậu tố ngày để không lẫn nhau. Báo cáo luôn phải ghi "tải đã khuếch đại `k` lần".

- **Cấu hình `normal-mixed` (ngày thường):** lấy 4 ngày có số phiên gần trung vị nhất của đoạn xây.
- **Cấu hình `healthy-spike` (ngày sát hạn quiz):** lấy ngày đông nhất (ngày 40, 1.376 phiên) và 3 ngày đông kế tiếp.
- **Nén lịch:** 24 giờ thành 2.880 giây, tức 1 giờ thật bằng 2 phút chạy. Think time giữ như log, chỉ cắt trần ở 300 giây.

| Kế hoạch (`k` = 4) | Ngày log | Phiên | Thao tác | Think time bị cắt trần |
| --- | --- | ---: | ---: | ---: |
| `moodle-normal-mixed` | 30, 43, 52, 42 | 1.246 | 5.557 | 9,3% |
| `moodle-healthy-spike` | 40, 46, 39, 26 | 4.221 | 26.373 | 12,0% |
| `assumed-normal-mixed` (mức 2 thuần) | không có | 1.246 | 5.189 | 0% |

Kế hoạch cuối bảng sinh từ xác suất giả định, chỉ để làm đối thủ khi so độ thực. Công cụ còn sinh được kế hoạch thứ tư, `learned-normal-mixed`: học xác suất chuyển thao tác từ đoạn xây rồi sinh phiên mới. Nó chỉ để dự phòng khi thiếu phiên, vì có xu hướng sinh phiên dài hơn thật.

`k` = 4 lúc này là giá trị khởi đầu. Nó được giữ sau phép đo sức chứa ở mục 7.

---

## 3. Task-02 tuần 14: k6 phát lại phiên học viên

Task này biến kế hoạch thành traffic thật. Trong `student-replay.js`, một vòng lặp (iteration) của k6 phát đúng **một phiên**: bắt đầu đúng giờ như log, bấm đúng thứ tự như log, nghỉ đúng như log. Khi hệ thống lỗi, phiên **vẫn phản ứng như người**: thử lại, mất kiên nhẫn, bỏ đi.

### 3.1. Giờ bắt đầu phiên lấy đúng từ log, không sinh ngẫu nhiên

**Đã làm:** mỗi phiên bắt đầu đúng vào lúc nó bắt đầu trong log, với độ mịn **30 giây chạy** (bằng 15 phút của ngày thật). Bên trong mỗi ô 30 giây, k6 rải các phiên đều nhau.

**Ban đầu** thiết kế định làm khác: chỉ lấy từ log số phiên của mỗi giờ, còn thời điểm cụ thể thì sinh ngẫu nhiên theo **Poisson**. Poisson là mô hình coi người dùng đến độc lập với nhau, như giọt mưa rơi. Nhóm bỏ cách này vì hai lý do.

1. **Đã có số thật thì không cần xấp xỉ.** Camera đã ghi giờ từng người vào siêu thị thì chiếu lại đúng giờ đó, không cần tung xúc xắc đoán.
2. **Người thật đến dồn cục.** Có đợt đăng nhập ồ ạt lúc vào lớp, rồi vắng. Poisson làm mượt những đợt này.

Độ dồn cục đo bằng **index of dispersion**: đếm số request trong từng ô 30 giây, rồi lấy phương sai chia trung bình. Người đến ngẫu nhiên độc lập cho giá trị khoảng 1; càng dồn cục càng lớn.

| | Hold-out (thật) | Bán thực | Mức 2 thuần (giờ rải theo đường cong giả định) |
| --- | ---: | ---: | ---: |
| Index of dispersion | 9,78 | 10,03 | 5,03 |
| Lúc đông nhất gấp mấy lần trung bình | 4,02 | 3,16 | 2,08 |

Mức 2 thuần khác bán thực ở cả nội dung phiên, nên bảng này chỉ **gợi ý** chứ chưa chứng minh riêng tác dụng của việc bỏ Poisson.

### 3.2. Các quyết định khác

**Phát lại được y hệt.** Phiên nào chạy, tài khoản nào, độ kiên nhẫn bao nhiêu đều do kế hoạch và một con số khởi tạo (**seed**, `WORKLOAD_SEED`) quyết định. Kế hoạch của từng phiên có vân tay `plan_hash` để so hai run.

**Không được rơi phiên nào.** k6 dùng "người ảo" (VU) để chạy phiên. Hết người ảo rảnh thì k6 bỏ qua phiên đó, và mọi phiên sau lệch giờ. Vì vậy `dropped_iterations` phải bằng 0, nếu không run không được dùng làm dữ liệu. Lần chạy đầu chỉ có 40 VU và rơi 13 phiên. Từ đó số VU được tính từ kế hoạch: 1,15 lần số phiên đồng thời lúc đỉnh, cộng 10.

**Phiên phản ứng theo hệ thống.** Đây là chuỗi "hệ thống trả lời → người dùng đổi trạng thái" mà giảng viên gợi ý:

| Hệ thống trả lời | Phiên làm gì |
| --- | --- |
| Chậm hơn mức kiên nhẫn | Đếm một lần chậm; đủ số lần thì bỏ đi |
| Chậm hơn 2 lần mức kiên nhẫn | Bỏ đi ngay |
| Lỗi tạm thời (mất kết nối, 429, 502, 503, 504) | Thử lại tối đa 2 lần, mỗi lần chờ lâu hơn |
| 401 (hết hạn đăng nhập) | Làm mới token, rồi đăng nhập lại một lần |
| Gặp 3 lỗi | Bỏ phiên |

**Hai chi tiết nhỏ.** Log Moodle không ghi bước đăng nhập, nên đầu phiên được chèn thêm `LOGIN` và `DASH` (mở trang chủ). Bốn khóa A–D của log được gắn với bốn khóa có sẵn trong dữ liệu mẫu.

**Nhật ký:** `actions.jsonl` ghi mỗi request một dòng, `sessions.jsonl` ghi mỗi phiên một dòng kèm lý do kết thúc. Hai tệp này là đầu vào để đo độ thực ở mục 5.

### 3.3. Bằng chứng tái lập (18/11/2026)

Thử trên đoạn 5 phút đông nhất buổi sáng của kế hoạch `normal-mixed`:

| Run | Seed | Phiên | Request | Phiên bị rơi | p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| a | 101 | 269 | 2.313 | 0 | 42,5 ms |
| b | 101 | 269 | 2.317 | 0 | 42,7 ms |
| c (chỉ 120 giây) | 202 | 104 | 872 | 0 | 42,8 ms |

(p95 là mức mà 95% request nhanh hơn; xem [`02`](02-basic-concepts.md) mục 8.1.)

- **Cùng seed:** `plan_hash` trùng 269/269 phiên. Chuỗi thao tác trùng hoàn toàn ở **265/269 phiên (98,5%)**, trên ngưỡng 90% của thiết kế. Bốn phiên khác là do thử lại sau lỗi mạng.
- **Khác seed:** không phiên nào trùng `plan_hash`.
- **Lỗi mạng đó là gì:** kết nối đứt (`EOF`) lẻ tẻ khi gửi tiến độ học. Nhiều khả năng Gateway đóng kết nối đúng lúc k6 dùng lại. Nhóm chưa điều tra sâu vì LMS đã đóng băng.

**Điều dễ hiểu sai:** ở mức 2+, đổi seed **không đổi phiên được phát**. Nó chỉ đổi phần phụ là tài khoản và độ kiên nhẫn. Phiên nào được phát là do **ngày log** quyết định. Điều này quan trọng khi đếm số mẫu độc lập ở mục 6.4.

---

## 4. Task-03 tuần 14: giảng viên, admin, job lịch và hai profile khỏe

Trường học không chỉ có học viên. Task này ghép thêm giảng viên, admin và job lịch để thành hai **profile khỏe**: cấu hình tải có phiên bản, **không có lỗi**. AI học "bình thường" từ đây, và báo động giả cũng được đo ở đây. Hình dung như hai "ngày mẫu" của trường: một ngày học bình thường và một ngày sát hạn nộp bài.

### 4.1. Profile gồm những gì

| Thành phần | Mức | Lịch |
| --- | --- | --- |
| Học viên | 2+ | Phát lại kế hoạch ở mục 2.5 |
| Giảng viên | 2 | 90 phiên mỗi ngày: soạn bài 45%, upload tệp 30%, dùng AI soạn bài 20%, xem tổng quan 5% |
| Admin, việc lẻ | 2 | Mỗi giờ một phiên, từ 8 giờ tới 18 giờ |
| Admin, thông báo hàng loạt | 2 | Lúc 8 giờ và 19 giờ |
| Job lịch dọn media | 2 | Lúc 2 giờ |

Mọi con số của giảng viên và admin là **giả định**, vì không có log công khai. Tỉ lệ dùng AI cố ý đặt cao để case C3 (nhà cung cấp AI chậm) có đủ job AI mà quan sát.

k6 tự chặn run hỏng: rơi phiên hoặc tỉ lệ request lỗi từ 0,5% trở lên thì thoát với mã 99. Mỗi run ghi `workload-manifest.json` làm lý lịch: phiên bản profile, seed, vân tay kế hoạch, giờ chạy.

### 4.2. Tiêu chí "khỏe"

Một run khỏe phải thỏa **mọi** dòng. Các ngưỡng là giả định; mốc 1 giây dựa vào nghiên cứu của Nielsen rằng chờ dưới 1 giây thì người dùng chưa bị ngắt mạch suy nghĩ.

| Tiêu chí | Ngưỡng |
| --- | --- |
| p95 thời gian trả lời tại Gateway, mỗi cửa sổ 60 giây | < 1 s (ngày thường), < 2 s (cao điểm) |
| Phản hồi ngoài danh sách mong đợi | < 0,5% |
| Phiên bỏ ngang vì chậm hoặc lỗi | < 1% |
| Phiên bị rơi (`dropped_iterations`) | 0 |
| CPU của container trên 80% kéo dài hơn 1 phút | không có |
| Bộ nhớ container | < 85% giới hạn, không khởi động lại |
| Lỗi của chính workload (`unexpected_status`) | 0 |

### 4.3. Chạy cả ngày mới lộ lỗi của workload

Các lần chạy thử vài phút đều đạt. Chạy trọn 48 phút mới lộ hai lỗi, cả hai nằm ở **bộ tạo tải**, không ở LMS.

| Run | Kết quả | Hành động |
| --- | --- | --- |
| `normal-mixed-r1` | Rơi 42 phiên vì đặt tay 120 VU, giờ đỉnh cần khoảng 180 | Tính số VU từ kế hoạch |
| `healthy-spike-r2` | 39 lỗi 409; Tempo dùng 88% bộ nhớ | Gán tài khoản theo người dùng; nâng Tempo lên 1 GiB |
| `healthy-spike-r3`, `normal-mixed-r3` | Vẫn 35 lỗi 409; run kia hỏng vì một lỗi 401 lúc chuẩn bị | Gán tài khoản theo **phiên**; bước chuẩn bị biết thử lại |
| `healthy-spike-r4`, `normal-mixed-r4` | **Đạt cả hai** | |

**Lỗi 409: một người xuất hiện hai lần cùng lúc.** Đây là hệ quả phụ của việc chỉ nén giờ bắt đầu.

- Ngoài đời, hai phiên của cùng một sinh viên cách nhau hơn 30 phút.
- Nén 30 lần thì 30 phút còn 1 phút. Nhưng phiên trước vẫn dài như thật, có thể vài phút. Vì vậy phiên sau bắt đầu khi phiên trước chưa xong. `healthy-spike` có **1.071 cặp** như vậy.
- Hai phiên dùng chung một tài khoản. Phiên sau nộp mất bài quiz mà phiên trước đang làm. Phiên trước lưu câu trả lời thì bị từ chối bằng 409 `QUIZ_ATTEMPT_ALREADY_SUBMITTED`.

Cách sửa là gán tài khoản theo **phiên**: không bao giờ có hai phiên cùng lúc trên một tài khoản. Phiên sau chỉ được dùng lại tài khoản cũ nếu tài khoản đó đã rảnh.

**Lỗi 401: bước chuẩn bị không thử lại.** Các service gọi nhau bằng thẻ có hạn 60 giây ([`02`](02-basic-concepts.md) mục 5.3). Hạn ngắn này cần cho case C6 và áp cho mọi run, để run khỏe và run lỗi cùng cấu hình. Thỉnh thoảng một lời gọi rơi đúng lúc thẻ hết hạn và nhận 401. Một lỗi như vậy ở bước chuẩn bị làm hỏng cả run, nên bước này được cho thử lại tối đa 3 lần.

### 4.4. Kết quả run r4 (19/11/2026)

| Tiêu chí | `normal-mixed-r4` | `healthy-spike-r4` |
| --- | --- | --- |
| p95 Gateway, cửa sổ xấu nhất | 0,058 s | 0,058 s |
| Phản hồi ngoài mong đợi | 0,14% | 0,08% |
| Phiên bỏ ngang | 0,22% (3 phiên) | 0,02% (1 phiên) |
| Phiên bị rơi; lỗi của workload | 0; 0 | 0; 0 |
| Bộ nhớ cao nhất | Grafana 83,8% | Grafana 82,7% |
| Quy mô | 1.349 phiên (1.245 học viên), 13.866 request | 4.324 phiên (4.220 học viên), 51.260 request |
| VU học viên; RAM của k6 lúc đỉnh | 230; 396 MiB | 1.062; 3,07 GiB |

Chia số request cho 2.880 giây thì tải trung bình khoảng 4,8 request/giây ở `normal-mixed` và 17,8 ở `healthy-spike`. Các lỗi còn lại đều biết nguyên nhân. Điều cần để ý: Grafana đứng sát ngưỡng 85% dù không ai mở dashboard. Tuần 15 nó vượt ngưỡng và được nâng bộ nhớ (mục 7.3).

---

## 5. Task-04 tuần 14: kiểm chứng độ thực theo tiêu chí v1

Nói "traffic giống người thật" thì phải đo. Task này chạy ba loại traffic trong cùng điều kiện, so từng loại với hold-out, rồi chấm theo ngưỡng **đã chốt trước khi chạy**. Kết quả: bán thực gần hold-out nhất ở mọi thước đo, nhưng trượt một ngưỡng, nên **chưa** được nói "giống thật". Tìm nguyên nhân thì thấy ngưỡng đó đánh trượt cả dữ liệu thật.

### 5.1. Đo gì, bằng thước nào

Một phiên được mô tả bằng bốn câu hỏi: làm bao nhiêu thao tác, kéo dài bao lâu, nghỉ bao lâu giữa hai thao tác, và làm những loại việc gì. Ba câu đầu ra con số, nên mỗi câu đo bằng hai thước. Câu cuối ra tỉ lệ, đo bằng một thước. Tổng cộng **7 tiêu chí**:

| Đại lượng | Thước đo | Ngưỡng v1 |
| --- | --- | --- |
| Số thao tác mỗi phiên | KS D; lệch trung vị | < 0,1; dưới 10% |
| Thời lượng phiên | KS D; lệch trung vị | < 0,1; dưới 10% |
| Think time | KS D; lệch trung vị | < 0,1; dưới 10% |
| Tỉ lệ các loại thao tác | JSD | < 0,05 |

**KS D: hai nhóm phiên lệch nhau nhiều nhất bao nhiêu điểm phần trăm.** Với mỗi mốc thời gian, hỏi "bao nhiêu % phiên ngắn hơn hoặc bằng mốc này" ở cả hai bên. KS D là chỗ hai câu trả lời xa nhau nhất. Ví dụ thật với thời lượng phiên:

| So với hold-out | Mốc lệch nhất | Phía được so | Hold-out | KS D |
| --- | --- | ---: | ---: | ---: |
| Bán thực | 211 giây | 72,5% phiên ≤ 211 giây | 62,7% | **0,099** |
| Mức 2 thuần | 298 giây | 95,3% phiên ≤ 298 giây | 66,6% | **0,288** |

Đọc dòng dưới: ở mức 2 thuần, chỉ khoảng 5% phiên dài quá 5 phút, trong khi một phần ba phiên thật dài hơn thế. Bảng xác suất tự đặt đã bỏ sót cả nhóm người học lâu.

**Lệch trung vị: người đứng giữa hàng khác nhau bao nhiêu.** Xếp mọi phiên theo độ dài, lấy phiên ở chính giữa. Hold-out có trung vị 65 giây, run bán thực 38 giây, nên lệch là (38 − 65) ÷ 65 = **−42%**. Khác với KS D, thước này chỉ nhìn **một điểm**.

**JSD: hai "giỏ" thao tác khác nhau đến đâu.** 0 là giống hệt, 1 là không có gì chung. Tỉ lệ thật của vài thao tác:

| Thao tác | Hold-out | Bán thực | Mức 2 thuần |
| --- | ---: | ---: | ---: |
| `READ_LESSON` | 42,4% | 48,8% | 26,8% |
| `OPEN_COURSE` | 40,0% | 43,3% | 23,4% |
| `LIST_QUIZ` | 3,9% | 1,7% | 10,3% |
| `BROWSE` (lướt danh mục khóa) | 0% | 0% | 8,6% |
| **JSD so với hold-out** | | **0,019** | **0,132** |

Tính tay khoản lớn nhất trong 0,132: `BROWSE` chiếm 8,6% ở mức 2 thuần nhưng 0% ở hold-out. Trung bình hai bên là 4,3%. Phần đóng góp là ½ × 0,086 × log₂(0,086 ÷ 0,043) = 0,043. Nói cách khác, mô hình tự đặt cho học viên hay lướt danh mục khóa, còn người học thật gần như không làm việc đó.

**Bốn số đo phụ** về nhịp đông vắng chỉ để báo cáo, không có ngưỡng: Pearson dáng giờ (đường đông vắng theo giờ có cùng dáng không, 1 là cùng dáng), tỉ lệ đỉnh trên trung bình, index of dispersion (mục 3.1), và Hurst (gần 1 là có những đợt đông kéo dài).

**Luật kết luận, chốt trước trong ADR-007:** chỉ được nói "giống thật" khi bán thực đạt **cả 7** ngưỡng **và** gần hold-out hơn hai nguồn đơn giản. Ngưỡng được ghi cứng trong code trước khi chạy.

### 5.2. Ba run so sánh (lượt `r2`, 19/11/2026)

Ba nguồn chạy lần lượt trên cùng hệ thống, mỗi nguồn 2.880 giây. Độ thực được đo ở **phía k6**, không ở log của Gateway như thiết kế ban đầu, vì log Gateway không ghi phiên nào của ai. Bước đăng nhập bị bỏ khỏi phép đo ở mọi nguồn, vì log Moodle không có bước này.

| Thước đo | Mức 1 | Mức 2 thuần | Bán thực | Hold-out |
| --- | --- | --- | --- | --- |
| Số phiên | 1.462 | 1.111 | 1.245 | 9.709 |
| KS D thao tác/phiên | 0,423 | 0,158 | **0,087** | |
| Lệch trung vị thao tác | +133% | **0%** | **0%** | trung vị 3 |
| KS D thời lượng | 0,684 | 0,288 | **0,099** | |
| Lệch trung vị thời lượng | −87% | −44% | −42% | trung vị 65 s |
| KS D think time | 0,962 | 0,118 | **0,075** | |
| Lệch trung vị think time | −89% | +20% | **0%** | trung vị 14 s |
| JSD tỉ lệ thao tác | 0,300 | 0,132 | **0,019** | |
| **Số ngưỡng đạt** (chữ đậm) | **0/7** | **1/7** | **6/7** | |
| *Pearson dáng giờ* | −0,02 | 0,68 | 0,96 | |
| *Đỉnh/trung bình* | 1,25 | 2,08 | 3,16 | 4,02 |
| *Index of dispersion* | 0,14 | 5,03 | 10,03 | 9,78 |
| *Hurst* | 0,30 | 0,99 | 0,98 | 0,97 |

- **Mức 1** đúng là máy bắn request: tải phẳng, gần như không nghỉ, phiên nào cũng dày thao tác.
- **Mức 2 thuần** đúng số thao tác ở giữa, nhưng sai hình dạng và sai loại việc.
- **Bán thực** có khoảng cách nhỏ nhất ở mọi thước đo. Nó trượt đúng một ngưỡng: trung vị thời lượng lệch −42%.

KS D thời lượng 0,099 chỉ dưới ngưỡng 0,001, nên **không dùng làm luận điểm**. Lần đo thử trước đó ra 0,101, tức là trượt. Chênh giữa 5/7 và 6/7 chỉ là dao động giữa hai lần chạy, không phải cải thiện.

### 5.3. Vì sao bán thực trượt v1, và vì sao v1 có vấn đề

Bán thực trượt có thể do hai nguyên nhân: bộ phát lại làm sai, hoặc dữ liệu vốn đã khác nhau. Để tách hai khả năng, nhóm chạy cùng bộ đo trên các cặp khác:

| So sánh | KS D thời lượng | Lệch trung vị thời lượng |
| --- | ---: | ---: |
| Run bán thực so với **chính kế hoạch** của nó | 0,020 | −3% |
| Kế hoạch so với hold-out | 0,088 | −40% |
| **Toàn bộ đoạn xây so với hold-out** (thật so với thật) | 0,064 | **−37%** |

1. **Bộ phát không có lỗi.** Run gần trùng kế hoạch.
2. **Hai nửa của chính log thật đã lệch −37%.** Nghĩa là nếu bê nguyên 60 ngày thật vào chấm, dữ liệu thật cũng trượt ngưỡng 10%. Thước mà hàng thật không qua thì không phân biệt được hàng tốt với hàng xấu.

**Vì sao trung vị nhảy xa trong khi hai đường phân phối gần nhau?** Vì rất ít phiên có độ dài ở vùng giữa. Xem số thật:

| Tỉ lệ phiên dài không quá | 41 giây | 65 giây |
| --- | ---: | ---: |
| Đoạn xây | **50,3%** (đã qua nửa) | |
| Hold-out | 44,6% | **50,1%** (giờ mới qua nửa) |

Tại mốc 41 giây, hai bên chỉ lệch khoảng 6 điểm phần trăm. Nhưng để hold-out đi nốt 5,5 điểm còn thiếu tới mức 50%, phải kéo từ 41 tới tận 65 giây. Một lệch nhỏ của cả đường vì thế thành một bước nhảy lớn của điểm giữa. Vùng giữa thưa vì phiên thật chia thành hai nhóm: nhóm vào rồi đi ngay (17–19% phiên có thời lượng bằng 0, chủ yếu là phiên chỉ có một thao tác) và nhóm ở lại lâu. Ngoài ra, 31 ngày cuối kỳ sát kỳ thi nên phiên dài hơn; đây là cách nhóm lý giải, không phải điều đã kiểm riêng.

**Hai lỗi của bộ đo đã sửa** sau lần chạy thử, không đụng tới ngưỡng. Một: phiên của mức 1 bị dồn thành 2 phiên vì đọc sai trường nhật ký k6. Hai: thời lượng phiên của run từng tính cả thời gian máy chủ xử lý, trong khi log chỉ tính khoảng nghỉ.

**Kết luận theo v1, giữ nguyên tới nay: chưa đạt.** ADR-007 cấm đổi ngưỡng sau khi xem số. Muốn đổi thì phải viết **phiên bản tiêu chí mới**, ghi lý do trước lần đo kế tiếp, và tiếp tục báo cáo tiêu chí cũ. Đó là việc của mục 6.

---

## 6. Task-07 tuần 15: tiêu chí độ thực v2, đăng ký trước

v1 hỏi: "lệch có nhỏ hơn một con số tự chọn không?". v2 hỏi: "lệch có **nhiều hơn mức các ngày thật vẫn lệch nhau** không?". Ngưỡng do dữ liệu quyết định, không do nhóm chọn. Tiêu chí được công bố **trước** khi chấm run nào.

### 6.1. Ví von: mẻ bánh của tiệm

Muốn kiểm một mẻ bánh có "giống bánh của tiệm" không:

- **v1** dùng thước cố định: cân nặng lệch dưới 10%. Nhưng hai mẻ bánh thật của chính tiệm đã lệch nhau 37%. Thước này đánh trượt cả bánh thật.
- **v2** cân 1.000 mẻ bánh thật để biết bánh thật thường lệch bao nhiêu. Mẻ mới đạt nếu nó không lệch hơn mức đó.

### 6.2. Cách chấm v2, từng bước

Định nghĩa đầy đủ ở [`workload-realism-criteria-v2`](../architecture/workload-realism-criteria-v2.md) mục 2. Vẫn 7 thước đo và hold-out như v1, thêm một chỉnh nhỏ: giờ của run được làm tròn xuống giây, vì log ghi theo giây. Riêng việc này đưa KS D think time của bán thực từ 0,075 về 0,029.

**Bước 1: xem ngày thật thường lệch bao nhiêu.** Rút ngẫu nhiên 1.000 nhóm, mỗi nhóm 4 ngày thật từ đoạn xây. Mỗi nhóm được dựng thành kế hoạch đúng như cách làm workload, lấy cùng số phiên với run đang chấm, rồi đo 7 khoảng cách tới hold-out. Ngày được rút phải cùng loại: `normal-mixed` rút trong 31 ngày có 204–576 phiên, `healthy-spike` rút trong 16 ngày có từ 576 phiên.

**Bước 2: xếp hạng nguồn cần chấm giữa 1.000 nhóm đó.** Với mỗi thước đo, hỏi: bao nhiêu phần nhóm ngày thật lệch **ít hơn** nguồn này? Nhóm lệch bằng thì tính một nửa. Hai ví dụ thật của bán thực:

- KS D thời lượng là 0,099. Có 490 trong 1.000 nhóm thật lệch ít hơn. Hạng = **0,490**, tức là nằm ngay giữa đám đông.
- Lệch trung vị thao tác là 0%. Không nhóm nào lệch ít hơn, 757 nhóm cũng lệch đúng 0%. Hạng = ½ × 757 ÷ 1.000 = **0,379**.

**Bước 3: lấy hạng xấu nhất làm điểm.** Một nguồn chỉ cần lạ ở một thước đo là điểm cao. Điểm 1,000 nghĩa là có thước đo mà nguồn này lệch hơn **mọi** nhóm ngày thật.

**Bước 4: so với ngưỡng `tau`.** Chấm chính 1.000 nhóm thật theo cùng cách, rồi lấy mức mà 95% nhóm thật nằm dưới. Mức đó là `tau`, khoảng 0,99. **Đạt khi điểm ≤ `tau`.**

Vì sao `tau` là 0,99 chứ không phải 0,95? Vì điểm là hạng **xấu nhất** trong 7 hạng. Một nhóm thật bình thường cũng dễ có một thước đo rơi vào vùng cao. Nếu đòi cả 7 hạng dưới 0,95 thì hơn 5% nhóm thật sẽ trượt oan.

**Áp cả bốn bước cho hai nguồn** (lượt `r2`, mỗi ô ghi khoảng cách rồi tới hạng):

| Thước đo | 95% nhóm ngày thật lệch không quá | Bán thực | Mức 2 thuần |
| --- | ---: | --- | --- |
| KS D thao tác | 0,160 | 0,087 → 0,450 | 0,158 → 0,939 |
| Trung vị thao tác | 33% | 0% → 0,379 | 0% → 0,387 |
| KS D thời lượng | 0,166 | 0,099 → **0,490** | 0,288 → **1,000** |
| Trung vị thời lượng | 65% | 42% → 0,416 | 43% → 0,451 |
| KS D think time | 0,053 | 0,029 → 0,349 | 0,118 → **1,000** |
| Trung vị think time | 14% | 0% → 0,204 | 21% → 0,997 |
| JSD | 0,092 | 0,019 → 0,154 | 0,132 → **1,000** |
| **Điểm / `tau`** | | **0,490 / 0,986: đạt** | **1,000 / 0,987: không đạt** |

Đây là câu trả lời cho "vì sao v1 trượt còn v2 đạt":

- **Dòng trung vị thời lượng** là dòng làm bán thực trượt v1. Ở đây ta thấy 95% nhóm ngày thật lệch trong khoảng tới 65%, và hơn một nửa số nhóm lệch bằng hoặc nhiều hơn mức 42% của bán thực. Lệch 42% là bình thường với dữ liệu này.
- **v2 không dễ dãi.** Mức 2 thuần cũng lệch 43% ở dòng đó và không bị trượt vì nó. Nó trượt ở ba thước đo khác, nơi nó lệch hơn cả 1.000 nhóm thật.

**Luật kết luận:** được viết "giống thật theo v2" chỉ khi bán thực đạt **và** có điểm thấp hơn cả hai nguồn đơn giản.

### 6.3. Đăng ký trước, và điều đã thú nhận

**Đăng ký trước** là công bố cách chấm trước khi thấy kết quả, để không thể chỉnh cho đẹp ([`02`](02-basic-concepts.md) mục 8.10). Tài liệu và mã chấm v2 được push ở commit `602230b`, ngày 19/11/2026 lúc 15:18, trước khi chấm bất kỳ run nào theo v2. Từ đó không sửa.

**Điều phải nói thẳng:** v2 được nghĩ ra **sau khi** biết v1 trượt. Vì vậy chấm lại ba run `r2` ở bảng trên chỉ là kiểm tra hợp lý. **Bằng chứng chính** phải là run chạy sau ngày đăng ký, trên nhóm ngày khác.

Ban đầu nhóm định đo dao động bằng cách chạy 3 run khác seed trên cùng kế hoạch. Cách này bị bỏ, vì đổi seed không đổi phiên (mục 3.3) nên ba run sẽ gần như trùng nhau. Dao động thật nằm ở **chọn ngày nào**, và v2 đo đúng thứ đó.

### 6.4. Kết quả

**Bằng chứng chính: 10 run train/validation của bộ dữ liệu**, chạy từ 23/11/2026, bốn ngày sau đăng ký. Chấm mọi run được giữ, không chọn:

| Profile | Run đạt v2 | Nhóm ngày đạt v2 | Run đạt v1 | Điểm v2 |
| --- | --- | --- | --- | --- |
| `normal-mixed` | 7/7 (3 khỏe, 4 có lỗi) | 2/2 | 0/7 | 0,386–0,687 |
| `healthy-spike` | 3/3 (khỏe) | 2/2 | 0/3 | 0,499–0,919 |
| **Tổng** | **10/10** | **4/4** | **0/10** | |

- **Mọi run trượt v1** ở trung vị thời lượng, đúng như chẩn đoán ở mục 5.3. Một số run trượt thêm một ngưỡng khác của v1.
- **Mười run không phải mười bằng chứng độc lập.** Phiên do ngày log quyết định, nên các run cùng kế hoạch gần như trùng nhau. Hai run train `normal-mixed` có 1.265/1.265 phiên cùng số thao tác. Số mẫu độc lập thật là **4 nhóm ngày**.
- **Run có lỗi vẫn đạt.** Lỗi chỉ ảnh hưởng một phần phiên. Rõ nhất là C6: `identity` bị dừng nên 213/1.160 phiên (18,4%) không đăng nhập được. Phần còn lại vẫn đạt với điểm 0,593.
- **Một điểm bất thường phải ghi:** ở nhóm validation `normal-mixed`, dáng đông vắng theo giờ chỉ giống hold-out 0,68, ngoài dải 0,74–0,97 của ngày thật. Nguyên nhân là 4 ngày được chọn, không phải bộ phát. Đại lượng này không có ngưỡng nên không làm run trượt.

**Hai nguồn đơn giản ở `healthy-spike`** được chạy bổ sung ngày 25/11/2026, vì lượt `r2` chỉ có `normal-mixed`. Luật được commit trước khi chạy (`53b9f9a`): cả hai phải có điểm trên 0,919, là điểm cao nhất của ba run bán thực. Kết quả: mức 1 và mức 2 thuần đều **1,000**. Điều kiện thỏa.

**Tập test: 22 run, chạy ngày 02–03/12/2026**, chấm theo bản đăng ký của kỳ thi cuối, cũng chấm hết không chọn:

| Nhóm run | Đạt v1 | Đạt v2 |
| --- | --- | --- |
| 6 run khỏe | 0/6 | 6/6 |
| 16 run lỗi | 0/16 | 15/16 |
| **Tổng** | **0/22** | **21/22** |

- **Điểm của 21 run đạt** nằm trong 0,646–0,948.
- **Run trượt duy nhất** là C2 lúc cao điểm (`test-c2-healthy-spike-r5`, điểm 1,000). Database của `course` bị làm chậm đúng lúc đông nhất, nên 1.734/3.747 phiên (46%) dừng sớm vì gặp quá nhiều lỗi. Phiên bị cắt ngắn thì tất nhiên không còn giống phiên thật. Điểm này đo tác động của lỗi lên người dùng, không đo chất lượng bộ phát. Run vẫn thuộc bộ dữ liệu, vì độ thực không phải điều kiện loại run.
- **Một giới hạn phát hiện sau:** kế hoạch test được dựng từ ngày riêng của tập test, nhưng vài ngày đã xuất hiện ở các lần chạy thử trước đó. 13 run `normal-mixed` có 2/4 ngày như vậy (30 và 43), 7 run `healthy-spike` có 1/4 (ngày 40). Chỉ hai run khỏe `normal-mixed` còn lại dùng toàn ngày chưa ai xem, và cả hai đạt v2. Xem [`19`](19-week-19-test-campaign-and-analysis.md) mục 2.5.

### 6.5. Kết luận được phép viết

- **Theo v1:** chưa đạt ở run nào. Không dùng cụm "giống thật" theo v1.
- **Theo v2:** được viết "traffic học viên bán thực `normal-mixed` giống thật theo tiêu chí v2", và câu tương tự cho `healthy-spike`.
- Kết luận **chỉ cho học viên**. Giảng viên, admin, job lịch là mô hình giả định.

### 6.6. Bốn giới hạn bắt buộc đi kèm

**1. Nghĩa của v2 với bán thực là hẹp.** Đây là giới hạn quan trọng nhất khi bảo vệ. Kế hoạch bán thực vốn đã là một nhóm ngày thật. Vì vậy v2 chỉ kiểm được hai điều: bộ phát giữ đúng hình dạng phiên, và nhóm ngày được chọn không bất thường. Với mức 1 và mức 2 thuần thì v2 là phép thử thật, vì hai nguồn này không lấy từ log; cả hai đều trượt.

v2 **không** chứng minh người học ở Perugia giống người dùng của LMS đề tài. Không phép đo nào trong đồ án trả lời được câu đó, vì LMS đề tài không có người dùng thật.

**2. Ít nhóm ngày độc lập.** Bộ train/validation chỉ có 2 nhóm ngày cho mỗi profile. Với `healthy-spike`, 8 ngày của hai nhóm chiếm một nửa trong 16 ngày dùng làm chuẩn, nên câu "nhóm ngày không bất thường" càng yếu.

**3. Một số ngày đã được xem trước khi đăng ký.** Mỗi nhóm `normal-mixed` có 1/4 ngày nằm trong kế hoạch đã đo ở `r2`. Ở `healthy-spike` là 2/4 ngày (train) và 1/4 ngày (validation). Tập test cũng gặp giới hạn này (mục 6.4).

**4. Điểm yếu riêng của từng profile.**

- `normal-mixed`: dáng theo giờ của nhóm validation nằm ngoài dải ngày thật. Phép so với hai nguồn đơn giản được chấm **sau khi** đã xem dữ liệu `r2`.
- `healthy-spike`: mỗi nguồn đơn giản chỉ có một run. Luật so được đặt sau khi biết điểm của bán thực, nhưng trước khi có số của nguồn đơn giản.

**Mẫu câu cho báo cáo:** *"Traffic học viên được phát lại từ log Moodle Unistudium 2022 (34.247 phiên, 95,2% số dòng ánh xạ được). Theo tiêu chí v2 đăng ký trước (commit `602230b`), traffic bán thực đạt ở 10/10 run train/validation (4/4 nhóm ngày) và 21/22 run test, còn hai nguồn giả lập đơn giản đều có điểm lệch tối đa 1,000. Theo ngưỡng cố định v1, không run nào đạt; ngưỡng trung vị thời lượng của v1 cũng đánh trượt hai nửa của chính log thật (−37%). Kết luận có nghĩa hẹp: bộ phát trung thành với phiên thật và các nhóm ngày được chọn không bất thường; nó không chứng minh hành vi trong log giống người dùng của LMS đề tài."*

---

## 7. Task-02 tuần 15: tìm sức chứa của hệ thống và đóng băng profile

Tải phải đủ cao để có tín hiệu, nhưng không được cao tới mức hệ thống tự ốm. Task này tăng dần số người vào hệ thống để tìm mức cao nhất mà nó còn "khỏe", rồi đặt hai profile dưới trần tính từ mức đó.

### 7.1. Vì sao cần biết sức chứa

Run khỏe phải **thật sự khỏe**. Nếu tải quá cao làm hệ thống tự chậm, thì cái "bình thường" mà AI học đã chứa sẵn sự cố. Khi đó báo động trên run khỏe không biết là đúng hay sai.

**`λ_knee`** (điểm gãy tải) là số phiên mới mỗi giây lớn nhất mà hệ thống còn đạt mọi tiêu chí khỏe. Giống đổ nước vào phễu nhanh dần: tốc độ cuối cùng chưa tràn là sức chứa. Thiết kế đặt trần theo nó:

- đỉnh của `normal-mixed` không quá **0,35 × `λ_knee`**;
- đỉnh của `healthy-spike` không quá **0,8 × `λ_knee`**.

Hai hệ số là **giả định**, chừa chỗ cho lúc có lỗi làm phiên kéo dài.

### 7.2. Cách đo

- Chỉ chạy học viên, dùng phiên thật của kế hoạch `normal-mixed`.
- Tốc độ vào giữ nguyên trong mỗi bậc 3 phút, bắt đầu 0,2 phiên/giây, mỗi bậc tăng 0,2.
- Mỗi bậc được chấm bằng đúng tiêu chí khỏe ở mục 4.2, bỏ 60 giây đầu bậc. Vi phạm nào cũng phải ghi nguyên nhân ở phía máy tạo tải hay phía hệ thống.

### 7.3. Kết quả (19/11/2026)

| Run | Dải đo | Phiên | Kết quả |
| --- | --- | ---: | --- |
| r1 | 0,2 → 5,0 phiên/giây, 25 bậc | 11.699 | LMS khỏe mọi bậc; Grafana vượt ngưỡng bộ nhớ |
| r2 | 4,0 → 5,6 phiên/giây, 9 bậc | 7.775 | **Cả 9 bậc khỏe**; Grafana cao nhất 74% |

Ở r1, vi phạm đầu tiên không phải của LMS mà của Grafana: dùng 93–99% của giới hạn 512 MiB, dù không ai mở dashboard. Nhóm nâng Grafana lên 768 MiB, **giữ nguyên tiêu chí**, rồi chạy r2.

**Kết quả là `λ_knee` ≥ 5,6, chỉ là cận dưới.** Ở bậc cao nhất, hệ thống chưa gãy: p95 vẫn 37–40 ms, CPU cả máy khoảng 11%. Thứ hết sức trước là **máy tạo tải**. k6 cần khoảng 4 GB RAM cho 1.260 người ảo, và RAM trống của máy còn 4,2–4,4 GB. Phễu chưa tràn nhưng vòi bơm đã hết cỡ. Muốn đo cao hơn phải có máy tạo tải riêng.

Sức chứa thật bằng hoặc cao hơn 5,6. Vì vậy trần tính từ 5,6 là trần **thận trọng**. Điều chưa biết là hệ thống gãy ở đâu và gãy kiểu gì.

**Giới hạn của phép đo:** các container của LMS không đặt giới hạn bộ nhớ, nên tiêu chí bộ nhớ thực tế chỉ có tác dụng với bộ công cụ quan sát.

### 7.4. Chốt mức tải và đóng băng profile

| Profile | Đỉnh kế hoạch (phiên/giây) | Trần | So với 5,6 | Kết quả |
| --- | ---: | ---: | ---: | --- |
| `normal-mixed` | 1,18 | 0,35 × 5,6 = **1,96** | 0,21 lần | đạt |
| `healthy-spike` | 4,3 | 0,8 × 5,6 = **4,48** | 0,77 lần | đạt |

`k` = 4 được giữ. `normal-mixed` còn dư nhiều, nhưng nhóm chỉ ghi lại chứ không tự tăng tải. Hai profile được đóng băng thành `normal-mixed@v1` và `healthy-spike@v1`: từ đây đổi nội dung tải là phải đổi phiên bản.

**Bộ dữ liệu dùng kế hoạch riêng cho từng tập**, mỗi tập lấy ngày log khác nhau ([`13`](13-week-14-15-faults-runner-pilot-dataset.md) mục 6.1). Đỉnh của từng kế hoạch so với trần:

| Tập | `normal-mixed` (trần 1,96) | `healthy-spike` (trần 4,48) |
| --- | ---: | ---: |
| train | 1,63 | 3,83 |
| validation | **2,43** (vượt) | 3,53 |
| test, nhóm 1 | 1,22 | 4,02 |

**Vì sao validation vượt trần mà vẫn dùng.** Hai ngày được chọn (6 và 13) cùng có đợt đăng nhập dồn khoảng 12 giờ, chồng lên nhau thành một đỉnh cao. Nếu đổi luật chọn ngày lúc này thì thành chỉnh theo kết quả. Nhóm giữ kế hoạch, với điều kiện run khỏe của nó phải đạt tiêu chí khỏe. Run đó đạt: p95 cao nhất 0,091 giây, bỏ ngang 0,47%. Đỉnh 2,43 chỉ kéo dài một phút và bằng 0,43 lần mức 5,6 đã đo là khỏe.

Tuần 19 có ngoại lệ tương tự: kế hoạch test nhóm 3 có đỉnh 1,98, vượt trần 1% ([`17`](17-week-19-freeze-and-preregistration.md) mục 3.1).

---

## 8. Những gì đã thay đổi so với thiết kế ban đầu

| Thiết kế ban đầu | Thực tế | Lý do |
| --- | --- | --- |
| Học viên là người ảo với xác suất tự đặt (mức 2) | Phát lại phiên thật (mức 2+) | Xác suất tự đặt không trả lời được "số này ở đâu ra" |
| Ước tính ánh xạ được 90,6% log | **95,2%** | Bảng ánh xạ chính thức đầy đủ hơn |
| Giờ bắt đầu phiên sinh theo Poisson | Giờ bắt đầu thật của log, độ mịn 30 giây | Đã có giờ thật; giữ được độ dồn cục |
| Đo độ thực trên log Gateway | Đo ở phía k6 | Log Gateway không phân biệt được phiên |
| Chỉ có ngưỡng v1 | v1 trượt; thêm v2 đăng ký trước; báo cả hai | Ngưỡng v1 đánh trượt cả dữ liệu thật |
| Mỗi người dùng một tài khoản cố định | Gán tài khoản theo phiên | Nén lịch làm 1.071 cặp phiên của cùng người chồng nhau |
| Tải mục tiêu 5–20 request/giây | Chốt bằng `λ_knee`: trung bình khoảng 4,8 và 17,8 request/giây | Trần tải phải dựa trên đo đạc |
| Số người ảo, nhịp nén, `k` chưa chốt | 48 phút, `k` = 4, 230 và 1.062 VU | Chạy thử tuần 14–15 |
| Có thể thêm profile cao điểm upload, AI | Không thêm | Run khỏe đã đủ upload và lời gọi AI, không báo nhầm |
| Cùng seed thì cùng chuỗi thao tác | Cùng seed thì cùng kế hoạch; chuỗi thao tác trùng 98,5% | Phần lệch là do thử lại sau lỗi mạng |
| Thẻ service 60 giây chỉ cho run C6 | Cho **mọi** run thí nghiệm | Run khỏe và run lỗi phải cùng cấu hình |

Vài tài liệu gốc vẫn còn câu theo thiết kế cũ, ví dụ `workload-design-v1` mục 7.7 (Poisson) và 10.4 (đo trên log Gateway). Khi gặp, lấy cột "Thực tế" làm đúng.

---

## 9. Nối với câu hỏi nghiên cứu và bằng chứng E1–E8

**Phần này đóng góp gì cho đồ án:**

- **Trả lời góp ý giữa kỳ.** Nhóm không dùng AI đóng vai người dùng mà phát lại hành vi thật, và có chứng minh: so ba nguồn với hold-out, chốt luật trước, báo cả kết quả trượt.
- **Là nền của mọi bằng chứng.** AI học "bình thường" từ run khỏe, và mọi run lỗi chạy trên nền tải này. Nếu tải là đồ chơi thì kết quả dễ bị thổi phồng. Fang và cộng sự (2025) cho thấy khi đổi sang tải theo hành vi, Top-1 trung bình của 11 phương pháp chỉ còn 0,21 ([`08`](08-ai-rca-design.md) mục 7.3).
- **E1 (phát hiện sự cố):** câu hỏi ban đầu là ngưỡng tĩnh có nhầm "đông người" với "sự cố" không. Kết quả tập test: cả bốn detector, kể cả ngưỡng tĩnh, có **0 báo động giả** trên 6 run khỏe (4,29 giờ), trong đó có 3 run `healthy-spike`. Vì vậy số liệu không phân biệt được các detector ở điểm này ([`20`](20-week-20-final-test-results.md) mục 2.1).
- **E2 (xếp hạng thủ phạm):** mỗi case có một run test đặt lỗi **đúng lúc cao điểm** của `healthy-spike`, tính từ chính kế hoạch phát lại.

**Câu hội đồng có thể hỏi**

1. **"Dữ liệu có thật không?"**
   Gợi ý: thật một phần, và em nói rõ phần nào. Ở học viên, chuỗi thao tác, nhịp nghỉ và giờ vào là của người thật, lấy từ log Moodle công khai của Đại học Perugia. Hệ thống nhận tải là LMS của đề tài, chạy trên máy của nhóm. Giảng viên, admin, job lịch là mô hình giả định. Sự cố do nhóm chủ động gây ra. Vì vậy đồ án gọi là "bán thực", không gọi là "thật".

2. **"Làm sao biết traffic giống người thật?"**
   Gợi ý: giữ kín 31 ngày cuối của log, rồi so ba nguồn traffic với phần đó bằng 7 thước đo. Bán thực có khoảng cách nhỏ nhất ở mọi thước đo, ví dụ JSD 0,019 so với 0,132 và 0,300. Theo tiêu chí v2 đăng ký trước, 10/10 run train/validation và 21/22 run test đạt; hai nguồn đơn giản đều lệch tối đa. Nói luôn giới hạn 1: phép đo cho thấy phát lại trung thành, không chứng minh sinh viên Perugia giống người dùng của LMS này.

3. **"Em trượt tiêu chí rồi đổi tiêu chí, có phải dời cột gôn không?"**
   Gợi ý: v1 không bị xóa, vẫn báo là trượt ở mọi run. Lý do thêm v2 có số: hai nửa của log thật lệch nhau −37%, nên ngưỡng 10% đánh trượt cả dữ liệu thật. v2 được công bố trước khi chấm, và bằng chứng chính là run chạy bốn ngày sau. Việc nghĩ ra v2 sau khi xem v1 được ghi thẳng trong tài liệu. v2 cũng không dễ dãi: hai nguồn đơn giản vẫn trượt.

4. **"Log của một trường ở Ý thì liên quan gì LMS của em?"**
   Gợi ý: đây đúng là giới hạn. Nhóm chọn vì đó là log LMS công khai duy nhất tìm được có giờ tới giây và cho dùng lại, và 95,2% số dòng đổi được sang API của LMS đề tài. Lựa chọn còn lại là tự đặt xác suất. Đo thực tế thì cách đó xa hành vi thật hơn: KS D think time 0,118 so với 0,029.

5. **"Dồn cả ngày vào 48 phút và chồng 4 ngày, có làm quá tải giả không?"**
   Gợi ý: chỉ nén giờ bắt đầu, nhịp thao tác của từng người giữ nguyên. Mức tải nằm dưới mức đã đo là hệ thống còn khỏe: `normal-mixed` bằng 0,21 lần, `healthy-spike` bằng 0,77 lần của 5,6 phiên/giây. Báo cáo luôn ghi tải đã khuếch đại 4 lần, và không nói nó đại diện cho quy mô người dùng thật nào.

6. **"Sao không sinh giờ đến bằng Poisson, hoặc cho AI đóng vai người dùng?"**
   Gợi ý: Poisson chỉ là xấp xỉ, trong khi đã có giờ thật, và giờ thật giữ được độ dồn cục (10,03 so với 9,78 của hold-out). AI đóng vai người thì chậm (khoảng 8 giây mỗi bước), không lặp lại được y hệt, và hành vi lệch người thật ([`research-defense/02`](research-defense/02-semi-real-data.md) mục 4).

---

## Tóm tắt

- **Bán thực:** học viên phát lại từ phiên thật của log Moodle Unistudium 2022; giảng viên, admin, job lịch là giả định.
- **Từ log tới kế hoạch:** 208.109 dòng, đổi được 95,2%, cắt thành 34.248 phiên. 60 ngày đầu để dựng, 31 ngày cuối giữ kín để kiểm. Chồng 4 ngày, nén một ngày còn 48 phút, chỉ nén giờ bắt đầu.
- **Phát lại:** một vòng lặp k6 là một phiên; giờ vào lấy đúng từ log; phiên vẫn phản ứng khi hệ thống lỗi. Đổi seed không đổi phiên được phát.
- **Hai profile khỏe:** chạy đủ 48 phút mới lộ lỗi hai phiên của cùng người chồng nhau; sửa bằng gán tài khoản theo phiên.
- **Độ thực theo v1:** bán thực 6/7, mức 2 thuần 1/7, mức 1 0/7, nên chưa đạt. Trượt ở trung vị thời lượng (−42%), trong khi hai nửa của log thật cũng lệch −37%.
- **Độ thực theo v2 (đăng ký trước):** 10/10 run train/validation và 21/22 run test đạt; v1 không run nào đạt. Hai nguồn đơn giản đều có điểm 1,000. Luôn kèm bốn giới hạn.
- **Mức tải:** `λ_knee` ≥ 5,6 phiên/giây (cận dưới, vì máy tạo tải hết sức trước). Trần 1,96 và 4,48; giữ `k` = 4; đóng băng hai profile `@v1`.

## Câu hỏi tự kiểm tra

1. Vì sao không dùng OULAD để phát lại phiên, dù nó lớn hơn log Unistudium?
   <details><summary>Đáp án</summary>OULAD chỉ có tổng click mỗi ngày của mỗi người, không có thời điểm trong ngày. Vì vậy không dựng được phiên: không biết người học vào lúc nào, làm gì, nghỉ bao lâu.</details>

2. Tỉ lệ 95,2% là tỉ lệ gì, và phần bị bỏ chủ yếu là gì?
   <details><summary>Đáp án</summary>Tỉ lệ số dòng log đổi được sang thao tác của LMS: 198.095/208.109. Phần bỏ là 10.014 dòng, trong đó 8.961 dòng là <code>access_prevented</code> (Moodle chặn truy cập). Còn lại là diễn đàn, nộp tệp… mà LMS đề tài không có.</details>

3. Hold-out là gì và vì sao không được dùng để chọn ngày hay chỉnh tham số?
   <details><summary>Đáp án</summary>31 ngày cuối của log (9.709 phiên) được giữ kín. Nếu dùng nó để chỉnh workload thì phép so cuối cùng chỉ cho thấy workload khớp với chính dữ liệu đã dùng để chỉnh, giống ôn thi bằng đề thi.</details>

4. Khi nén một ngày còn 48 phút, cái gì bị nén và cái gì giữ nguyên? Việc này gây ra lỗi gì?
   <details><summary>Đáp án</summary>Chỉ nén giờ bắt đầu phiên; thời gian nghỉ trong phiên giữ như log. Hệ quả: hai phiên của cùng một người có thể chạy chồng nhau (1.071 cặp ở <code>healthy-spike</code>), phiên này nộp mất bài quiz của phiên kia và gây lỗi 409. Sửa bằng gán tài khoản theo phiên.</details>

5. Vì sao chọn giờ bắt đầu thật của log thay vì sinh theo Poisson?
   <details><summary>Đáp án</summary>Poisson coi người dùng đến độc lập với nhau, chỉ là xấp xỉ. Ở đây đã có giờ thật nên giữ nó. Giờ thật giữ được độ dồn cục: index of dispersion của bán thực là 10,03, hold-out 9,78, trong khi đến ngẫu nhiên độc lập cho khoảng 1.</details>

6. Ở mức 2+, đổi <code>WORKLOAD_SEED</code> thì cái gì thay đổi? Điều này ảnh hưởng thế nào tới cách đếm số mẫu độc lập?
   <details><summary>Đáp án</summary>Chỉ tài khoản và độ kiên nhẫn đổi; phiên được phát vẫn lấy từ cùng kế hoạch. Vì vậy hai run cùng kế hoạch khác seed gần như trùng số đo. Số mẫu độc lập là số nhóm ngày (4), không phải số run (10).</details>

7. KS D thời lượng của bán thực là 0,099. Con số này đọc thế nào?
   <details><summary>Đáp án</summary>Chỗ hai phân phối xa nhau nhất là mốc 211 giây: 72,5% phiên của run ngắn hơn hoặc bằng mốc này, còn ở hold-out là 62,7%. Chênh khoảng 9,9 điểm phần trăm, tức D ≈ 0,099.</details>

8. Theo v1, bán thực trượt tiêu chí nào? Vì sao nhóm kết luận ngưỡng đó có vấn đề?
   <details><summary>Đáp án</summary>Trượt lệch trung vị thời lượng (−42%, ngưỡng 10%). Chính đoạn xây so với hold-out, tức dữ liệu thật so với dữ liệu thật, đã lệch −37%. Lý do là rất ít phiên có độ dài ở vùng giữa: hold-out đạt 44,6% ở mốc 41 giây nhưng phải tới 65 giây mới qua 50%. Một lệch nhỏ của cả đường làm điểm giữa nhảy xa.</details>

9. Tiêu chí v2 tính điểm thế nào và khi nào một nguồn "đạt"?
   <details><summary>Đáp án</summary>Rút 1.000 nhóm 4 ngày thật, đo mỗi nhóm lệch hold-out bao nhiêu. Với mỗi thước đo, hạng của nguồn là tỉ lệ nhóm thật lệch ít hơn nó (lệch bằng tính một nửa). Điểm là hạng xấu nhất trong 7 thước đo. Đạt khi điểm không quá <code>tau</code>, mức mà 95% nhóm thật nằm dưới (khoảng 0,99).</details>

10. Vì sao việc nghĩ ra v2 sau khi thấy v1 trượt không làm kết quả mất giá trị?
    <details><summary>Đáp án</summary>v1 không bị xóa, vẫn báo trượt. v2 được commit trước khi chấm bất kỳ run nào, và bằng chứng chính là các run chạy sau đó, chấm hết không chọn. Thiên lệch được ghi rõ. v2 vẫn đánh trượt hai nguồn đơn giản với điểm 1,000.</details>

11. Với traffic bán thực, đạt v2 chứng minh được gì và không chứng minh được gì?
    <details><summary>Đáp án</summary>Cho thấy bộ phát giữ đúng hình dạng phiên và nhóm ngày được chọn không bất thường ở 7 thước đo. Không chứng minh sinh viên Perugia giống người dùng của LMS đề tài.</details>

12. Trong 22 run test, vì sao có một run trượt v2, và vì sao vẫn giữ run đó?
    <details><summary>Đáp án</summary>Đó là C2 lúc cao điểm: database của <code>course</code> chậm làm 46% phiên học viên dừng sớm vì quá nhiều lỗi, nên hình dạng phiên khác hẳn phiên thật. Điểm này đo tác động của lỗi, không đo bộ phát. Độ thực không phải điều kiện loại run, và bỏ run sau khi xem số là chọn kết quả.</details>

13. <code>λ_knee</code> đo được bao nhiêu và vì sao chỉ là cận dưới?
    <details><summary>Đáp án</summary>≥ 5,6 phiên/giây. Ở bậc cao nhất, hệ thống vẫn khỏe (p95 37–40 ms, CPU máy khoảng 11%), nhưng k6 đã cần khoảng 4 GB RAM và máy gần hết RAM trống, nên không tăng tiếp được.</details>

14. Kế hoạch validation <code>normal-mixed</code> có đỉnh 2,43 phiên/giây, vượt trần 1,96. Nhóm xử lý thế nào và vì sao?
    <details><summary>Đáp án</summary>Giữ kế hoạch, vì đổi luật chọn ngày sau khi xem số là chỉnh theo kết quả. Đặt điều kiện run khỏe của kế hoạch này phải đạt tiêu chí khỏe, và nó đạt (p95 cao nhất 0,091 giây, bỏ ngang 0,47%). Đỉnh chỉ kéo dài một phút và bằng 0,43 lần mức 5,6 đã đo là khỏe.</details>
