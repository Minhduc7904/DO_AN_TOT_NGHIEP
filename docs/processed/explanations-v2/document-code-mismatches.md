# Chỗ tài liệu lệch code, phát hiện khi viết bộ giải thích

> **File này giải thích gì:** khi viết bộ giải thích, tác giả đọc kỹ cả tài liệu gốc lẫn code và ghi lại những chỗ hai bên không khớp. File này liệt kê từng chỗ, bản nào đúng và đã xử lý chưa. Dùng để tra khi thấy hai tài liệu nói khác nhau.
>
> **Nguồn liên quan:** danh sách chính thức về chỗ thiết kế khác code tại mốc phát hành là [`system-overview-v1`](../architecture/system-overview-v1.md) mục 9; danh sách sai lệch của phần thi thật là [findings](../architecture/final-test-findings-v1.md) mục 7.
>
> **Trạng thái tại:** tách ra từ README ngày 28/12/2026, **giữ nguyên số mục 1–49** vì tài liệu khác có trỏ tới. Mục nào còn mở được ghi rõ.

## Còn mở tới nay

Phần lớn các mục dưới đây đã xử lý. Những mục chưa sửa đều không làm sai kết quả, và phần nằm trong code hoặc tài liệu đã đóng băng thì không được sửa nữa:

| Mục | Tóm tắt | Vì sao để nguyên |
| --- | --- | --- |
| 9 | `notification-worker` ghi tên hàng đợi theo service khác | Code đã đóng băng |
| 25–28, 32, 33 | Tài liệu thiết kế, kế hoạch và một docstring còn ghi quyết định cũ | Chưa sửa; chỉ gây nhầm khi đọc |
| 34, 37 | Đường dẫn tuyệt đối tới worktree cũ; cờ "bẩn" của lần demo | Đã đóng băng, đã công bố hoặc giải thích |
| 39, 43, 49 | Câu tóm tắt chưa đúng trong bản đăng ký và findings | Tài liệu đã niêm phong; đính chính ghi ở nơi khác |
| 47, 48 | README của Compose ghi sai RAM của Tempo; một cờ của script demo hỏng | Nằm ngoài đường dẫn được sửa sau freeze |

## Nhóm 1 — Ảnh hưởng tới thiết kế thí nghiệm và cách chấm

**1. Đoán cố định cũng đạt Top-3 = 75%.** Bốn case có bốn đáp án khác nhau. Một phương pháp luôn trả về cùng ba service, không nhìn dữ liệu, vẫn trúng Top-3 ở 3/4 case (Top-1 là 1/4). ADR-006 lại lấy lý do "đoán cố định đạt khoảng 71%" để loại phương án 7 case, trong khi phương án được chọn cũng không khá hơn ở điểm này. *Đã xử lý:* ADR-006 có đính chính (PR #74); ADR-007 chốt Top-1 và MRR là chỉ số chính, luôn báo kèm mốc ngẫu nhiên và mốc đoán cố định.

**2. Ở C3, nhà cung cấp AI tính cho service nào?** Luật của `base-manual-auto` ban đầu không nói `ai-llm-provider` quy về `ai` (đáp án) hay để nguyên cho `ai-worker` (tiến trình gọi nó). Chi tiết này quyết định baseline đúng hay sai, nên phải chốt trước khi thi, để engine không thắng nhờ quy ước. *Đã giải quyết (tuần 17):* engine và baseline dùng chung một bảng quy về chủ sở hữu, `owner-map.v1`; `ai-llm-provider` thuộc `ai`. Xem [`15`](15-week-17-graph-and-rca-baselines.md).

**3. C2 bản mới thiếu mã lỗi và đích gây lỗi.** Nhiều tài liệu còn mô tả C2 theo cơ chế cũ "export CSV giữ kết nối database". *Đã giải quyết (tuần 14):* fault manifest khai báo C2 là chèn trễ giữa `course` và `course-postgres`. Xem [`13`](13-week-14-15-faults-runner-pilot-dataset.md).

**4. Job AI quá hạn không tự chuyển trạng thái.** Mỗi job AI có một thời hạn giữ chỗ (lease). Tài liệu viết như thể hết hạn là job tự thành `WORKER_INTERRUPTED`. Trong code, việc đó chỉ xảy ra khi message của job được giao **lại**, ví dụ worker chết giữa chừng; không có tiến trình quét định kỳ. Vì vậy thời điểm trạng thái này xuất hiện không trùng lúc hết hạn. *Đã sửa tài liệu* (PR #74); code giữ nguyên.

**5. Một mắt xích im lặng ở C4.** Khi đồng bộ danh sách tệp mà gặp tệp chưa sẵn sàng, job ghi `PARTIAL_FAILED` vào database nhưng **không** tạo span lỗi hay log, và không tự chạy lại. Đây là đặc điểm của code, giữ nguyên.

**6. Job dọn media không có sẵn khi khởi động.** Admin phải tạo qua API. Kịch bản tải mức 1 tự tạo job này. Sau khi chạy thử, chuỗi job dọn bị bỏ khỏi mô tả C4.

**6b. Cơ chế thật của C4 khác tài liệu.** Tệp kẹt ở `PENDING` không bị coi là "không dùng" mà bị coi là **upload bỏ dở**: quá 15 phút chờ upload cộng 15 phút ân hạn thì chuyển `FAILED` và bị xóa. *Đã sửa tài liệu* (PR #74).

**6c. Ở C3, AI chậm chưa chắc làm job chết.** Tài liệu ban đầu mô tả job thành `WORKER_INTERRUPTED`. Thực tế với độ trễ đã chốt (thêm 30–35 giây, dưới giới hạn 240 giây), job chỉ chậm và vẫn hoàn tất. *Đã sửa tài liệu và đo lại* (PR #74, #75, pilot tuần 15).

**7. Trace nhiễu do thăm dò sức khỏe.** Docker hỏi `/ready` của 10/11 runtime mỗi 5 giây, mỗi lần tạo một trace và một dòng log. `scheduler-worker` thì không có span gốc cho mỗi lần chạy job. *Đã xử lý ở bước xuất dữ liệu* (PR #77 lọc các trace này); code của LMS giữ nguyên.

## Nhóm 2 — Tài liệu sai hoặc cũ

Đã sửa trong [PR #74](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/74) (17/11/2026), trừ mục 9 (lỗi code, còn mở) và mục 20 (không phải lỗi). Giữ lại để hiểu vì sao từng phải sửa.

| # | Tài liệu từng ghi | Đúng theo code |
| --- | --- | --- |
| 8 | Tệp media đọc công khai với `Cache-Control: no-store` | `public, max-age=300` |
| 9 | Tên hàng đợi trong telemetry theo quy ước `<service.name>-rabbitmq` | **Còn mở.** `notification-worker` gửi command với tên cứng `notification-rabbitmq` (`outbox-relay.service.ts`) |
| 10 | 12 runtime | 11 |
| 11 | Đoán ngẫu nhiên đúng Top-1 = 1/11, Top-3 = 3/11 | Có 10 ứng viên, nên là 1/10 và 3/10 |
| 12 | Lúc nói bốn loại cạnh, lúc dùng thêm `auth` như loại riêng | Cần gọi thống nhất |
| 13 | Chỉ gateway lấy token; `notification-worker` chỉ nhận command | 6 runtime lấy token; `notification-worker` cũng gửi command |
| 14 | Mọi worker đều lấy token | `media-worker` không lấy token |
| 15 | Hai tên cho cùng một thành phần gốc của lỗi FB | Thống nhất `notification-worker-rabbitmq` |
| 16 | RabbitMQ có vhost riêng cho LMS | Dùng vhost mặc định `/` |
| 17 | Mã trong `passthroughStatuses` "không tính vào breaker" | Code tính là thành công và đặt lại bộ đếm; hiện chưa service nào dùng |
| 18 | README gốc: "bảy service (Auth, Student, …)" | `identity` đã thay `auth` và `student` |
| 19 | MinIO console ở cổng 9001; lệnh kiểm `identity` "qua Gateway" | Không có console; lệnh đó gọi thẳng cổng 3001. Bảng cổng: [`06`](06-stack-and-workflows-guide.md) mục A4 |
| 19b | Fault matrix và service catalogue v2 tả C2 theo cơ chế cũ | Đã thêm ghi chú trỏ sang ADR-006 |
| 19c | Bảng refactor ghi R-05 "chưa có PR" | Có, ở PR #61; R-16, R-17 là PR #71, #70 |
| 20 | Cùng một lời gọi, bên gọi ghi `:courseId`, bên nhận ghi `:course_id` | Không phải lỗi. Khi ghép hai đầu phải dựa vào quan hệ cha con của span, không so chuỗi |

## Nhóm 3 — Phát hiện kỹ thuật tuần 13 (đã đo)

| # | Phát hiện | Ảnh hưởng | Chi tiết |
| --- | --- | --- | --- |
| 21 | Khi một runtime bị đóng băng, bộ thu thập vẫn phát lại giá trị cuối cùng thêm khoảng 5 phút | "Có số liệu" không có nghĩa là "còn sống". Phải xem bộ đếm CPU có còn tăng không | [`05`](05-observability.md) mục 10.1 |
| 22 | 4 worker chỉ có log của lệnh thăm dò sức khỏe | Lọc phần đó đi thì worker không còn log nào để dùng | [`05`](05-observability.md) mục 10.2 |
| 23 | Bộ đếm lỗi xuất hiện lần đầu giữa cửa sổ thì hàm `increase()` của Prometheus có thể trả 0 | Dễ bỏ sót đợt lỗi đầu tiên. Pipeline đặc trưng đã xử lý từ tuần 14 | [`05`](05-observability.md) mục 10.3 |
| 24 | Client upload thẳng lên MinIO, không qua proxy chèn trễ | C4 chỉ làm chậm được phía server của `media` và `media-worker` | [`09`](09-cases-and-workload.md) mục 2.3 |

## Nhóm 4 — Phát hiện khi viết phần B (từ 03/12/2026)

### Tài liệu thiết kế và hồ sơ chưa cập nhật

| # | Tài liệu ghi | Thực tế |
| --- | --- | --- |
| 25 | `workload-design-v1` mục 7.7: giờ bắt đầu phiên theo Poisson | Dùng giờ bắt đầu thật của log, độ phân giải 30 giây (quyết định 18/11) |
| 26 | `workload-design-v1` mục 10.4: đo trên log gateway | Đo ở phía client k6, vì log gateway không biết request thuộc phiên nào |
| 27 | Card task-05 tuần 14: token sống 60 giây chỉ bật cho C6 | Bật cho **mọi** lần chạy thí nghiệm |
| 28 | Plan v0.4: task-05 tuần 13 là PR #79 | PR #81 |
| 29 | 6/7 card tuần 14 "Hoàn thành" nhưng chưa tick DoD | Thiếu bước ghi nhận |
| 30 | Card task-04 tuần 19 "Chờ review" | PR #139 đã merge. *Đã sửa* (PR #141) |
| 31 | Card task-06 tuần 19 ghi kết quả ở `evaluations/test-v1/` | Ở `evaluations/final-test-v1/`, theo freeze manifest. *Đã làm theo* (PR #142) |
| 32 | `detection-validation-report-v1` và docstring `lifecycle.py`: gộp incident theo thời gian chỉ là tạm | Quyết định tuần 17 (PR #114): **giữ** cách này; đồ thị chỉ dùng để xếp hạng |
| 33 | Tổng quan tuần 16 "Đang thực hiện" | 6/6 task đã merge; chỉ còn Gate R điều kiện 5 |
| 34 | `detector-e1-v1.json` ghi đường dẫn tuyệt đối tới worktree cũ | Không sai số; đã công bố trước trong bản đăng ký (điểm 13) |
| 36 | Tổng quan tuần 18: trọng số loại cạnh "chọn trên validation" | Là **luật cố định** khai báo trước (protocol mục 6.1.5) |
| 37 | Ledger của 4 lần demo M4 ghi `code_dirty = true`, manifest ghi `dirty = false` | File log nằm ở gốc thư mục làm Git thấy "bẩn"; code không đổi. Nên chuẩn bị câu trả lời nếu bị hỏi |
| 38 | Card task-06 tuần 19: "không chạy E3/E5" | Script đã niêm phong chạy E1–E5 trong một khối, tách ra phải sửa script. Task-06 chạy trọn nhưng không đọc kết quả |

### Liên quan tới kết quả thi thật

**35. Ngày log của bộ thi trùng một phần với dữ liệu phát triển.** Kế hoạch tải thường của bộ thi (nhóm 1) dùng log các ngày 30, 43, 35, 28. Trong đó ngày 30 và 43 cũng có trong kế hoạch tải đã dùng cho các lần chạy thử, tức dữ liệu dùng khi phát triển engine. Kế hoạch cao điểm trùng một ngày (ngày 40). Hệ quả: 13 lần thi nhóm 1 và 7 lần thi cao điểm có nền tải không hoàn toàn mới. Bộ phát hiện không học từ các ngày này, nhưng mức ảnh hưởng tới engine chưa đo được. Điểm này không có trong 15 điểm công bố trước, nên được ghi là sai lệch D14 và nêu ở các báo cáo phát hiện, RCA, robustness và case study.

**39. "P = 1 của C6 mong manh" là nhận định sai một phần.** Báo cáo validation và bản đăng ký viết rằng điểm P của `identity` ở C6 bằng 1 chỉ vì vừa khít dung sai 15 giây. Thực ra còn một mũi tên khác, loại xác thực, có dung sai 90 giây và cho cùng giá trị 1. Vì vậy phần "vừa khít biên" không đứng vững (PR #150, #155; findings D10). Tài liệu đã niêm phong nên không sửa.

**40. Nhãn sai trong luật đo thời gian.** Card ghi thời gian "gồm khởi động Python" và "không gồm đọc file"; cả hai đều sai. *Đã sửa nhãn* (PR #149), số đo không đổi.

**41. Script chấm quên bốn phép so.** Bản đăng ký đòi báo số liệu cho cả 6 điều kiện của E3, nhưng script đã niêm phong chỉ gọi lệnh cho 2. *Đã chạy bù* đúng lệnh cũ (PR #148), ghi là sai lệch D1; các giá trị p đó chỉ để mô tả.

**42. Cách kiểm file của case study.** Danh mục mã băm không gồm đáp án và dữ liệu bất thường, nên hai loại này được kiểm bằng mã băm ghi trong kết quả đã commit (sai lệch nhỏ D8, PR #150).

**43. Bản đăng ký viết ở C3 engine đúng "nhờ E, không do đồ thị".** Câu này tóm tắt sai báo cáo validation, vốn ghi rõ C3 cần **cả E lẫn P** (P là phần dùng đồ thị). Bỏ P thì `ai` còn khoảng 0,44, thấp hơn 0,50 của `ai-worker`. Ghi là sai lệch tài liệu D9.

**44. SimpleRCA so số thực không có dung sai.** Một chuỗi số "đứng yên" có thể lệch nhau ở chữ số cuối, làm baseline này báo động thừa (25/628 cảnh báo). Đã đo: không đổi đúng sai ở Top-1 hay Top-3 trong cả 7 điều kiện. Ghi là sai lệch D12, không chạy lại.

**45. Card task-04 tuần 21 ghi "không chạy lại gì"**, nhưng để kiểm mục 44 phải phát lại SimpleRCA 82 lần. Ghi là sai lệch D13.

**46. Case study C6 gọi sai loại mũi tên.** Đường mà engine ghi lại là mũi tên gọi đồng bộ, không phải mũi tên xác thực. *Đã sửa* (PR #155).

**47. RAM của Tempo.** `docker-compose/README.md` ghi 512 MiB; đúng là 1536 MiB từ 20/11/2026. File 05, 06, 08 của folder này đã sửa.

**48. Cờ `--export` của `demo_analyze.sh` không dùng được**, vì tìm file ở sai thư mục. [Kịch bản demo](../guides/demo-script-v1.md) không dùng cờ này.

**49. Findings mục 3, đoạn RQ1, ghi "F2, F4"; đúng là "F2, F6".** [Đề cương báo cáo](../plan/thesis-outline-v1.md) mục 3 đã trích đúng.
