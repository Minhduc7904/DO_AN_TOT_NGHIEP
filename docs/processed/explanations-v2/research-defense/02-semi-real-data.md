# Dữ liệu bán thực: làm traffic giống người thật và chứng minh điều đó

> **File này giải thích gì:** vì sao traffic hoàn toàn do máy sinh dễ bị hội đồng bác, nhóm thay bằng traffic "bán thực" thế nào, và đo độ giống thật ra sao. File này là bản gọn để chuẩn bị phản biện; cách làm chi tiết và ví dụ tính tay ở [`../12`](../12-week-13-15-semi-real-workload.md).
>
> **Nguồn gốc (canonical):** [ADR-007](../../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md) mục 1–2; [workload-design-v1](../../architecture/workload-design-v1.md) mục 2.3, 13; [workload-realism-report-v1](../../architecture/workload-realism-report-v1.md); [workload-realism-criteria-v2](../../architecture/workload-realism-criteria-v2.md). Tài liệu ngoài: [references.md](references.md), bản chuẩn [literature-matrix-v1](../../plan/literature-matrix-v1.md).
>
> **Trạng thái:** thiết kế ngày 17/11/2026, làm ở tuần 14–15, đo trên tập test ngày 04/12/2026. Soát lại 28/12/2026: viết lại theo cách làm và kết quả thật.

---

## 1. Vấn đề: "dữ liệu do chính nhóm bịa ra"

Hình dung một bài thi lái xe mà đường thi do chính thí sinh vẽ: thẳng tắp, không có ngã tư. Lái tốt trên đường đó chẳng chứng minh được gì. Traffic giả lập cũng vậy:

- **Tải đều như máy đếm nhịp** làm "trạng thái bình thường" quá phẳng. Trên nền phẳng, phương pháp nào cũng dễ thấy sự cố.
- **Nghiên cứu đã chỉ ra điều này.** Các bộ dữ liệu cũ có tải rất nhỏ (bốn ví dụ trên hệ Train-Ticket: 0,14 đến 4,35 request/giây), và có bộ chỉ gọi tới một phần service. Khi chuyển sang bộ khó và thực tế hơn, nhiều phương pháp tụt mạnh (Fang và cs. 2025, `[L-Fang2025]`, https://arxiv.org/abs/2510.04711, file [`papers/2025-fang-rca-benchmark.pdf`](papers/2025-fang-rca-benchmark.pdf)). Khi trích phải nói bộ mới đổi **nhiều yếu tố cùng lúc**, không chỉ workload.
- **Mô phỏng hành vi vẫn là số tự đặt.** Người dùng ảo có tính cách và mục tiêu thì tốt hơn tải đều. Nhưng hội đồng hỏi "xác suất 0,45 này ở đâu ra?" thì chỉ trả lời được "giả định".

## 2. Giải pháp: dải bốn mức, học viên dùng phiên thật

| Mức | Là gì | Ví dụ đời thường | Dùng cho |
| --- | --- | --- | --- |
| 1 | Chuỗi request cố định, lặp lại | Diễn viên đọc đúng một kịch bản | Thử nhanh; **mốc giả lập đơn giản** để so |
| 2 | Người dùng ảo chọn bước tiếp theo theo xác suất | Diễn viên ứng biến theo tính cách nhân vật | Giảng viên, admin, job lịch |
| **2+** | **Phát lại phiên thật** từ log của một LMS thật | Chiếu lại băng ghi hình người thật | **Học viên**, nguồn traffic chính |
| 3 | AI agent đóng vai người dùng | Thuê diễn viên AI | **Không làm** (mục 4) |

"Bán thực" nghĩa là: phần học viên là thật, phần còn lại là mô phỏng.

### 2.1. Log Moodle thật lấy ở đâu

**Unistudium 2022** là log của nền tảng học trực tuyến Moodle ở Đại học Perugia (Ý), công khai trên Zenodo, giấy phép CC BY 4.0 (`[L-Unistudium]`, https://zenodo.org/records/13763175; README chép ở [`papers/2022-milani-unistudium-readme.txt`](papers/2022-milani-unistudium-readme.txt)). Nhóm tự kiểm trên file:

- 1.234 người học, 4 khóa, 91 ngày, 208.109 sự kiện thuộc 45 loại;
- mỗi sự kiện có **thời điểm tới từng giây**, nên dựng lại được từng phiên: người đó vào lúc nào, xem gì, nghỉ bao lâu.

Vì sao không dùng bộ khác: OULAD (`[L-OULAD]`) chỉ có tổng click theo ngày; EdNet chỉ cho dùng phi thương mại; KDD Cup 2015 không rõ giấy phép; MOOCCubeX quá lớn (một tệp 21 GB).

### 2.2. Ánh xạ "việc trên Moodle" sang "API của LMS đề tài"

Hai phần mềm khác nhau nhưng người học làm những việc giống nhau, nên mỗi loại sự kiện Moodle được đổi thành lời gọi API tương ứng. Ví dụ: xem một bài học thành cập nhật tiến độ bài học; bắt đầu làm quiz thành `POST /student/quizzes/:id/attempts`; ghi danh thành `POST /student/courses/:id/enrollments`.

**95,2%** số dòng log đổi được (198.095/208.109). Phần bị bỏ chủ yếu là 8.961 dòng Moodle chặn truy cập, và những thứ LMS đề tài không có như diễn đàn, nộp tệp. Bảng đầy đủ ở [`../12`](../12-week-13-15-semi-real-workload.md) mục 2.2.

### 2.3. Phát lại thế nào cho giống thật

- **Cắt phiên.** Một phiên là chuỗi thao tác của một người, kết thúc khi người đó nghỉ quá 30 phút. Có 34.248 phiên. Một nửa số phiên có không quá 3 thao tác và kéo dài không quá 46 giây: nhiều người vào xem nhanh rồi đi. Mô hình tự đặt khó nghĩ ra điều này.
- **Giờ bắt đầu phiên lấy đúng từ log**, với độ mịn 30 giây chạy. Ban đầu thiết kế định sinh ngẫu nhiên theo Poisson, tức coi mọi người đến độc lập với nhau. Nhóm bỏ cách đó, vì đã có giờ thật thì không cần đoán, và người thật đến dồn cục chứ không rải đều.
- **Nén lịch, không nén nhịp nghỉ.** Cả ngày 24 giờ được nén vào 48 phút chạy. Khoảng nghỉ giữa hai thao tác thì giữ như log (trung vị 15 giây), chỉ cắt trần ở 300 giây. Nếu nén cả khoảng nghỉ thì mỗi người sẽ bấm nhanh bất thường.
- **Chồng 4 ngày.** Một ngày thường sau khi nén chỉ được khoảng 0,9 request/giây, quá ít. Nhóm chồng 4 ngày log lên cùng một run, và luôn ghi rõ tải đã khuếch đại 4 lần. Tải đo được trên hai run khỏe là khoảng 4,8 request/giây ở ngày thường và 17,8 ở ngày cao điểm.
- **Ngày cao điểm cũng là ngày thật.** Ngày đông nhất trong log, trước hạn quiz, có 1.376 phiên, gấp 3,7 lần ngày trung bình.
- **Vẫn phản ứng như người.** Hệ thống chậm hoặc lỗi thì phiên thử lại, đăng nhập lại, hoặc bỏ ngang. Đây là chuỗi "hệ thống trả lời → người dùng đổi trạng thái" mà giảng viên gợi ý.

## 3. Chứng minh traffic giống thật

Nói "giống thật" thì phải đo. Cách làm gồm ba bước.

**Bước 1: giữ kín một phần log.** 60 ngày đầu dùng để xây. 31 ngày cuối (9.709 phiên), gọi là **hold-out**, không được dùng để chỉnh bất cứ thứ gì. Nó giống đề thi giữ kín: so với phần này mới biết giống thật, hay chỉ khớp với chính dữ liệu đã dùng để xây.

**Bước 2: đo bảy khoảng cách** giữa traffic và hold-out: số thao tác mỗi phiên, độ dài phiên, thời gian nghỉ (mỗi thứ đo bằng khoảng cách KS và độ lệch trung vị), và tỉ lệ các loại thao tác (đo bằng JSD). KS và JSD giải thích ở [`../02`](../02-basic-concepts.md) mục 8.9.

**Bước 3: chấm bằng hai thước.**

| Thước | Hỏi gì | Bán thực | Hai cách giả lập đơn giản |
| --- | --- | --- | --- |
| **v1**, chốt 17/11 | Cả bảy khoảng cách có dưới ngưỡng cố định không? | Lần đo đầu 6/7; 22 run test: **0/22** | Mức 2: 1/7; mức 1: 0/7 |
| **v2**, đăng ký 19/11 | Traffic có lệch **nhiều hơn mức các nhóm ngày thật thường lệch nhau** không? | Train, validation 10/10; test **21/22** | Đều không đạt |

**Vì sao có hai thước.** Bán thực trượt v1 ở độ dài phiên: trung vị lệch −42%. Nhưng khi đo 60 ngày đầu với 31 ngày cuối của **chính log thật**, trung vị cũng đã lệch −37%. Thước mà hàng thật không qua thì không phân biệt được hàng thật với hàng giả. Vì vậy nhóm lập v2, lấy mức dao động của dữ liệu thật làm ngưỡng.

**Vì sao không phải đổi thước cho đẹp.** Hội đồng sẽ hỏi câu này. Ba điểm trả lời:

1. v2 được công bố trong repo trước khi chạy các run dùng làm bằng chứng chính.
2. v1 vẫn được báo cáo nguyên, kèm kết quả trượt.
3. v2 không dễ dãi: hai cách giả lập đơn giản đều trượt, vì có khoảng cách lớn hơn cả 1.000 nhóm ngày thật đem so.

Và phải tự nói ra: v2 được **nghĩ ra sau khi** thấy v1 trượt.

**Run test duy nhất trượt v2** là C2 lúc cao điểm. Lỗi làm 46% phiên dừng sớm nên hình dạng phiên bị méo. Đó là tác động của lỗi, không phải của bộ phát.

**Câu được nói:** "Traffic học viên giống thật theo tiêu chí v2 đăng ký trước, ở 21/22 run test; theo ngưỡng cố định v1 thì không run nào đạt."

**Câu không được nói:** "hệ thống chạy với người dùng thật"; "traffic giống thật" mà không nói theo tiêu chí nào và chỉ cho học viên.

## 4. Vì sao không dùng AI agent đóng vai người dùng

Giảng viên gợi ý mức 3 là "AI agent đóng vai người dùng". Nghiên cứu 2025–2026 cho thấy dùng agent chạy trực tiếp làm nguồn tải thì không hợp:

- **Chậm:** UXAgent mất khoảng 8 giây cho mỗi bước (bản v2 của bài, `[L-UXAgent]`, https://arxiv.org/abs/2504.09407).
- **Lệch người thật:** agent đi thẳng tới mục tiêu, trung bình 6,05 thao tác mỗi phiên so với 15,96 của người thật (`[L-AgentAB]`, https://arxiv.org/abs/2504.09723).
- **Không lặp lại y hệt:** cài đặt được gọi là tất định vẫn cho kết quả khác nhau giữa các lần chạy (`[L-LLMNondet]`, https://arxiv.org/abs/2408.04667, file [`papers/2024-atil-llm-nondeterminism.pdf`](papers/2024-atil-llm-nondeterminism.pdf)). Khi đó hai run không còn so được với nhau.

Hướng gần nhất có dùng dữ liệu thật là SimGym của Shopify, dựng nhân vật từ chuỗi click thật (`[L-SimGym]`, https://arxiv.org/abs/2602.01443, file [`papers/2026-castelo-simgym.pdf`](papers/2026-castelo-simgym.pdf)).

ADR-007 từng để ngỏ một cách nhẹ hơn: dùng LLM viết sẵn nhân vật và nội dung **một lần**, lưu thành file rồi phát lại. Phần này ở mức mở rộng và **không làm**.

## 5. Giới hạn cần nói trước với hội đồng

- **Log của một trường Ý**, 4 khóa, năm 2022. Nó không đại diện cho mọi LMS, và không phép đo nào ở đây chứng minh người học ở đó giống người dùng LMS của đề tài.
- **Nghĩa của v2 với bán thực là hẹp.** Kế hoạch tải vốn đã là một nhóm ngày thật. Vì vậy v2 chỉ kiểm được hai điều: bộ phát giữ đúng hình dạng phiên, và nhóm ngày được chọn không bất thường.
- **Chỉ học viên là thật.** Giảng viên, admin, job lịch là giả định.
- **Một số ngày log trùng lúc phát triển.** 13 run test có 2/4 ngày, 7 run cao điểm có 1/4 ngày đã xuất hiện trong các run thử trước đó ([`../19`](../19-week-19-test-campaign-and-analysis.md) mục 2.5).
- **Giờ trong log đã bị dịch** và không ghi múi giờ, nên chỉ dùng hình dạng đông vắng, không dùng giờ tuyệt đối.
- **Tải đã khuếch đại 4 lần**, và 4,8% dòng log bị bỏ vì không có thao tác tương ứng.

---

## Tóm tắt

- Traffic hoàn toàn tự sinh dễ bị bác, vì workload đơn giản làm RCA trông giỏi hơn thật (`[L-Fang2025]`).
- Học viên là **phiên thật** phát lại từ log Moodle Unistudium 2022, bắt đầu đúng giờ trong log, 95,2% dòng log dùng được. Các vai khác là mô phỏng.
- So với phần log giữ kín: 21/22 run test đạt v2, 0/22 đạt v1. Luôn báo cả hai.
- Không dùng AI agent làm người dùng, có số dẫn chứng.

## Câu hỏi tự kiểm tra

1. Vì sao không phát lại OULAD dù nó lớn hơn nhiều?
   <details><summary>Đáp án</summary>OULAD chỉ có tổng số click mỗi ngày của mỗi người, không có thời điểm trong ngày, nên không dựng lại được phiên (vào lúc nào, làm gì, nghỉ bao lâu).</details>
2. Khi nén một ngày còn 48 phút, cái gì được giữ nguyên và vì sao?
   <details><summary>Đáp án</summary>Khoảng nghỉ giữa hai thao tác trong một phiên giữ như log (chỉ cắt trần 300 giây); chỉ lịch bắt đầu phiên bị nén. Nếu nén cả khoảng nghỉ, mỗi người sẽ thao tác nhanh bất thường, hành vi cá nhân bị méo.</details>
3. "Hold-out" để làm gì?
   <details><summary>Đáp án</summary>Là phần log không được dùng để chỉnh tham số, giống đề thi giữ kín. So traffic sinh ra với phần này mới biết traffic giống thật hay chỉ khớp với chính dữ liệu đã dùng để xây.</details>
4. Vì sao không dùng LLM agent chạy trực tiếp làm người dùng ảo?
   <details><summary>Đáp án</summary>Chậm (khoảng 8 giây mỗi bước), hành vi lệch người thật (6,05 so với 15,96 thao tác mỗi phiên) và không lặp lại được y hệt.</details>
5. Hội đồng hỏi: "v1 trượt thì em đổi sang v2 cho đạt, đúng không?"
   <details><summary>Đáp án</summary>v2 ra đời sau khi v1 trượt, và nhóm ghi rõ như vậy. Lý do đổi là một phép đo: hai phần của chính log thật cũng trượt ngưỡng trung vị của v1 (−37%). v2 được đăng ký trước các run dùng làm bằng chứng, v1 vẫn được báo cáo, và v2 vẫn đánh trượt cả hai cách giả lập đơn giản.</details>
