# Tổng quan đề tài: đang làm gì, tới đâu, sắp làm gì

> **File này giải thích gì:** bức tranh toàn cảnh của đồ án: bài toán là gì, giải bằng cách nào, chuyện gì đã xảy ra từ báo cáo giữa kỳ tới nay, kết quả ra sao, còn phải làm gì. Đọc file này đầu tiên; các file khác đi sâu vào từng phần.
>
> **Nguồn gốc (canonical):**
>
> - [`../description/Mo_ta_de_tai_DATN_260811_125322_day_du.md`](../description/Mo_ta_de_tai_DATN_260811_125322_day_du.md) (mô tả đề tài đã đăng ký)
> - [`../direction/project-scope-v2.md`](../direction/project-scope-v2.md), [`../direction/khung-dinh-huong-tong-the-lms-microservice-ai-rca-v1.md`](../direction/khung-dinh-huong-tong-the-lms-microservice-ai-rca-v1.md)
> - [`../adr/adr-006-trim-project-scope-v1.md`](../adr/adr-006-trim-project-scope-v1.md), [`../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md`](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md)
> - [`../plan/plan-v0.4-24-weeks.md`](../plan/plan-v0.4-24-weeks.md) (thay [`plan-v0.3`](../plan/plan-v0.3-24-weeks.md), giữ làm lịch sử), các tổng quan tuần trong [`../plan/weekly/`](../plan/weekly/)
> - [`../architecture/final-test-findings-v1.md`](../architecture/final-test-findings-v1.md) (kết quả cuối)
> - [`../../../README.md`](../../../README.md)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng; khi tài liệu gốc mâu thuẫn nhau thì ADR-007, ADR-006 và plan-v0.4 được ưu tiên.
>
> **Trạng thái tại:** soát và viết lại 28/12/2026 theo `main` ở `1385e19`. Bản đầu viết 17/11/2026.

---

## 0. Đọc nhanh trong một phút

- **Bài toán.** Khi một hệ thống gồm nhiều service gặp sự cố, chỗ báo lỗi thường không phải chỗ hỏng. Đồ án xây một công cụ tự phát hiện sự cố, xếp hạng service đáng nghi nhất và đưa kèm bằng chứng, để người trực chẩn đoán.
- **Cách làm.** Dựng một hệ thống học trực tuyến nhỏ để làm vật thí nghiệm, cho người dùng mô phỏng vào dùng, cố tình làm hỏng một chỗ đã biết trước, rồi xem công cụ có chỉ đúng chỗ đó không.
- **Kết quả trên 22 lần chạy thi thật** (16 lần có lỗi, 6 lần khỏe): phát hiện đủ 16/16 lỗi, không báo động giả ở lần chạy khỏe nào; công cụ xếp đúng thủ phạm ở vị trí số 1 cả 16/16 lần.
- **Điều phải nói thẳng.** Quy trình mô phỏng cách kỹ sư tự truy vết (`base-manual-auto`) cũng đúng 16/16. Vì vậy đồ án **không** kết luận được công cụ hơn cách thủ công. Đồ án kết luận được là công cụ hơn hai phương pháp đã công bố (SimpleRCA và BARO) trên bộ thử này.
- **Hiện trạng 28/12/2026.** Phần kỹ thuật và phần đánh giá đã xong, kết quả đã đóng băng. Việc còn lại là viết báo cáo, làm slide, tập demo và bàn giao.

## 1. Đề tài trong một câu

> **Xây dựng hệ thống phát hiện bất thường và hỗ trợ phân tích nguyên nhân sự cố trong kiến trúc microservice dựa trên dữ liệu observability và học máy.**

Nói đời thường: khi một hệ thống gồm nhiều service gặp sự cố (trang web chậm, báo lỗi), đồ án xây một "trợ lý" tự động:

1. **phát hiện** có chuyện bất thường, từ lúc nào;
2. **khoanh vùng** service nào nhiều khả năng là thủ phạm, xếp hạng các nghi phạm;
3. **đưa bằng chứng** (metric, trace, log nào cho thấy điều đó)

để **người vận hành** chẩn đoán nhanh và chắc hơn. Chữ quan trọng là **"hỗ trợ"**: trợ lý không thay con người ra quyết định cuối cùng.

Việc thứ hai, tìm nguyên nhân gốc, trong tiếng Anh gọi là *root cause analysis*, viết tắt **RCA**. Phần mềm làm việc này trong đồ án gọi là **RCA engine**, từ đây gọi tắt là *engine*. Metric, trace và log là ba loại dữ liệu theo dõi hệ thống, gọi chung là **telemetry** (giải thích ở [`02`](02-basic-concepts.md) mục 6.1).

## 2. Vì sao bài toán này khó

Hình dung một bệnh viện có 11 khoa liên thông với nhau. Bệnh nhân (người dùng) chỉ thấy "khám mãi không xong". Nguyên nhân có thể ở phòng xét nghiệm, ở kho thuốc, hay ở quầy cấp thẻ. Triệu chứng hiện ra ở một nơi, nguyên nhân nằm ở nơi khác:

- **Lỗi lan truyền.** Một service chậm làm những service gọi nó chậm theo. Nơi "kêu" to nhất thường **không phải** thủ phạm.
- **Lỗi đến muộn.** Với việc chạy nền, người dùng đã nhận "OK" từ lâu, vài phút sau sự cố mới lộ ra.
- **Lỗi rải rác.** Khi `identity` (nơi cấp "thẻ ra vào" cho các service) ngừng, các service khác không lỗi cùng lúc. Mỗi nơi lỗi vào lúc thẻ của nó hết hạn.
- **Dữ liệu quá nhiều.** Chỉ một lần chạy thử hai phút đã có 152.608 điểm metric, 8.943 đoạn trace và 1.649 dòng log. Người lục tay tốn thời gian và dễ bỏ sót.

Ví dụ thật trong đồ án (case C3): nhà cung cấp AI bên ngoài trả lời chậm. Service kêu to nhất là `ai-worker`, vì chính nó gọi ra ngoài và phải chờ. Nhưng phần kết nối tới nhà cung cấp thuộc trách nhiệm của service `ai`, nên đáp án đúng là `ai`. Bốn phương pháp chỉ dựa vào điểm bất thường của từng service đều trả lời sai cả 4 lần chạy case này.

## 3. Cách nhóm giải bài toán: hai phần lớn

```text
┌──────────────────────── PHẦN 1: TESTBED (môi trường thí nghiệm) ────────────────────────┐
│  LMS thu gọn (7 service + 4 worker)  ← workload: người dùng mô phỏng                    │
│                                        ← cố tình gây lỗi (fault injection) có đáp án    │
│        │ phát telemetry: metric + trace + log (OpenTelemetry)                           │
└────────┼─────────────────────────────────────────────────────────────────────────────────┘
         ▼
┌──────────────────────── PHẦN 2: AI/RCA ENGINE (sản phẩm chính) ─────────────────────────┐
│  chia cửa sổ thời gian → tính đặc trưng → chấm điểm bất thường → mở incident            │
│  → dựng đồ thị phụ thuộc → xếp hạng nghi phạm + bằng chứng                              │
│        │                                                                                │
│        ▼  so với đáp án (ground truth) và với các cách khác → trả lời RQ1–RQ6           │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Phần 1, testbed**: một hệ thống quản lý học tập (LMS) thu gọn, xây **chỉ để làm vật thí nghiệm**. LMS không phải sản phẩm chính. Nó cần đủ phức tạp để sự cố lan truyền thật, và phải **tái lập được**: chạy lại cùng điều kiện thì ra cùng kiểu kết quả. Chi tiết: [`04`](04-testbed-architecture.md), [`05`](05-observability.md), [`06`](06-stack-and-workflows-guide.md).
- **Phần 2, AI/RCA engine**: đọc telemetry, phát hiện sự cố và xếp hạng nghi phạm. Đây là **phần chính** của đề tài. Chi tiết: thiết kế ở [`08`](08-ai-rca-design.md), bản đã cài ở [`14`](14-week-16-anomaly-detection.md) → [`16`](16-week-18-rca-engine-and-m4.md).
- **RQ1–RQ6** trong hình là sáu câu hỏi nghiên cứu của đồ án, liệt kê ở [`08`](08-ai-rca-design.md) mục 6.
- **Cầu nối giữa hai phần** là **thí nghiệm có kiểm soát**: chạy workload, gây một lỗi đã biết trước đáp án, thu telemetry, cho engine "làm bài", rồi chấm điểm. Chi tiết: [`07`](07-experiment-concepts.md), [`09`](09-cases-and-workload.md), [`13`](13-week-14-15-faults-runner-pilot-dataset.md).

**Đi trọn một ví dụ thật** (run `test-c6-normal-mixed-r2`, file [`20`](20-week-20-final-test-results.md) mục 6):

1. Người dùng mô phỏng đang học bình thường. Lớp gây lỗi "đóng băng" container `identity` trong 300 giây. Đáp án được ghi lại: thủ phạm là `identity`.
2. Các service khác xin thẻ từ `identity` không được, nên bắt đầu báo lỗi hết giờ chờ.
3. Sau 67,4 giây, bộ phát hiện thấy đủ dấu hiệu và mở một **incident** (một hồ sơ sự cố).
4. Engine chấm điểm 10 service rồi xếp `identity` hạng 1. Nó kèm 5 bằng chứng, ví dụ: `identity` im lặng, không gửi số liệu nữa; các lời gọi từ `gateway` tới `identity` đều lỗi.
5. Bộ chấm so với đáp án: đúng.

## 4. Hai thành viên và vai trò

| Ký hiệu trong plan | Người | Vai trò chính |
| --- | --- | --- |
| **A** | Đức | Backend/Platform: testbed, hạ tầng, workload, cơ chế gây lỗi |
| **B** | Bách | AI/Diagnosis: dữ liệu, detector, RCA engine, đánh giá |

Từ 17/11/2026, Bách làm một mình cả hai vai để bắt kịp tiến độ, từ việc dọn repo, thu gọn phạm vi tới hết phần việc hiện nay. Plan v0.4 mục 0.1 gọi đây là "giai đoạn tự bắt kịp".

Hệ quả cần nhớ khi bảo vệ: những bước mà plan yêu cầu hai người (một người làm, một người kiểm) được làm bằng cách chạy lại từ môi trường sạch theo checklist và dùng agent review độc lập, rồi ghi là ngoại lệ. Quy chế chấm và bản đăng ký trước cũng chưa được Đức xác nhận. Đây là một giới hạn đã ghi trong báo cáo (mã L19 trong [findings](../architecture/final-test-findings-v1.md)).

## 5. Chuyện gì đã xảy ra: từ báo cáo giữa kỳ tới hôm nay

### 5.1. Báo cáo giữa kỳ (sau tuần 10)

Tới tuần 10, nhóm có testbed **v1** (6 service và gateway) và bộ quan sát hoàn chỉnh. Giảng viên hướng dẫn góp ý **hai điểm**. Hai điểm này định hình toàn bộ phần việc về sau:

1. **"Truy vết thủ công vẫn tìm ra nguyên nhân, vậy AI/ML giúp gì?"** Phải chứng minh dùng ML/AI giúp chẩn đoán **hiệu quả hơn** hoặc **nhanh hơn**.
2. **"Traffic giả lập phải giống người dùng thật"**, không chỉ dùng công cụ k6 bắn request đều đều. Giảng viên gợi ý ba mức:
   - **Mức 1**, giả lập chuỗi request: đăng nhập → xem khóa học → mở bài học → làm bài → nộp bài.
   - **Mức 2**, giả lập hành vi: mỗi người dùng ảo có hồ sơ, mục tiêu, và chọn hành động tiếp theo tùy phản hồi của hệ thống.
   - **Mức 3**, AI agent đóng vai người dùng. Giảng viên lưu ý: nếu làm hướng khác thì phải chứng minh được.

Nhóm trả lời ra sao: xem mục 7.

### 5.2. Đợt tái cấu trúc (refactor) của Đức

Testbed v1 quá đơn giản: sự cố ít lan truyền, nên khó cho thấy giá trị của công cụ. Đức dựng lại thành **v2** gồm 7 service và 4 worker. Bản này có thêm việc chạy nền qua hàng đợi RabbitMQ, lưu tệp ở MinIO, gửi email, gọi nhà cung cấp AI, và cơ chế "thẻ ra vào" giữa các service. Kèm theo là 5 quyết định kiến trúc (ADR-001 → ADR-005; ADR là văn bản ghi một quyết định kiến trúc và lý do). Chi tiết: [`03`](03-refactor-v1-to-v2.md).

### 5.3. Bách thu gọn phạm vi (ADR-006, 17/11/2026)

Tới tuần 16, testbed v2 đã xong nhưng **phần AI chưa có dòng code nào**, trong khi danh sách việc lại dài thêm (tính năng LMS mới, agent LLM, mô hình xếp hạng học có nhãn, 7 case lỗi). ADR-006 cắt lại cho vừa sức:

| Quyết định | Nội dung ngắn |
| --- | --- |
| Đóng băng LMS | Không thêm tính năng; chỉ nhận thay đổi phục vụ telemetry, gây lỗi, workload |
| Vai trò engine | **Hỗ trợ** người vận hành (đúng tên đề tài), không "tự kết luận thay người" |
| Phần học máy | Bộ phát hiện **không giám sát**: học "thế nào là bình thường" từ các lần chạy khỏe, không cần nhãn lỗi |
| Đối chứng với thủ công | Có một baseline mô phỏng quy trình kỹ sư tự truy vết, tên `base-manual-auto` |
| Bộ case | **C2, C3, C4, C6**, mỗi case **5 lần chạy** (1 lần để chọn cấu hình, 4 lần để thi) |
| Ngoài phạm vi | MCP server và agent LLM |

Bốn case MVP, mỗi case làm hỏng một chỗ:

| Case | Làm hỏng gì | Đáp án |
| --- | --- | --- |
| C2 | Chèn trễ giữa `course` và database của nó | `course` |
| C3 | Nhà cung cấp AI trả lời chậm | `ai` |
| C4 | Chèn trễ giữa `media` và kho tệp MinIO | `media` |
| C6 | Đóng băng `identity` | `identity` |

### 5.4. Plan v0.3 và Gate R

Plan v0.3 viết lại lộ trình 24 tuần. Tuần 1–10 giữ nguyên, tuần 11–12 dành cho tái cấu trúc, tuần 13–23 là kế hoạch mới, tuần 24 để dự phòng. Tái cấu trúc kết thúc bằng **Gate R**. *Gate* (cổng) là một mốc kiểm tra có điều kiện rõ ràng; Gate R kiểm testbed đã ổn định để làm thí nghiệm.

| # | Điều kiện của Gate R | Trạng thái |
| --- | --- | --- |
| 1 | Tài liệu v2 nhất quán với nhau và với code | Đạt |
| 2 | LMS đóng băng trên `main` | Đạt |
| 3 | Test hồi quy, Postman, smoke đạt trên stack sạch; CI xanh | Đạt. Lúc xét (17/11), CI trên GitHub không chạy được vì tài khoản chủ repo vướng thanh toán, nên kết luận dựa trên lần chạy ở máy. Nay CI đã chạy lại, lượt ngày 28/12/2026 xanh |
| 4 | Telemetry đủ cho RCA | Đạt |
| 5 | **Bách tự dựng stack từ máy sạch và giải thích được W1–W7** | **Còn mở** |
| 6 | Việc tồn của bản v1 đã đóng | Đạt |

Theo plan, Gate R chưa đạt thì không làm tiếp. Bách quyết định cho ngoại lệ: điều kiện 5 kiểm **hiểu biết của người làm**, không làm testbed thay đổi, nên không ảnh hưởng tới dữ liệu thí nghiệm. Theo quyết định ngày 08/12/2026, điều kiện này làm khi hoàn thiện đồ án. Tài liệu để làm: [`06`](06-stack-and-workflows-guide.md) và [runbook tái lập](../guides/reproducibility-runbook-v1.md). Các lần dựng do agent chạy **không** tính.

### 5.5. Tuần 13 đã làm gì (17/11/2026)

Tuần 13 dựng các công cụ nền cho thí nghiệm. Cả 6 task đã merge.

| Task | Làm gì | Kết quả đo được | PR |
| --- | --- | --- | --- |
| 01 | Tài liệu thiết kế workload | — | #78 |
| 02 | Tải mức 1 bằng k6, đi đủ 7 luồng nghiệp vụ W1–W7 | Chạy 2 phút: 737 request, 0 lỗi ngoài mong đợi | #76 |
| 03 | Công cụ gây lỗi: proxy chèn trễ, nhà cung cấp AI giả chỉnh được độ trễ và lỗi | Chèn 200 ms thì request `course` từ khoảng 2 ms lên khoảng 204 ms | #75 |
| 04 | Xuất telemetry của một lần chạy ra file để phân tích | 152.608 điểm metric, 8.943 span, 1.649 log trong 82 giây | #77 |
| 05 | Từ điển dữ liệu và lệnh kiểm chất lượng dữ liệu | Dừng thử `scheduler` 70 giây thì lệnh gắn đúng cờ "service này im lặng" | #81 |
| 06 | ADR-007, plan v0.4, bộ ghi chú này | — | #80 |

Cách tự chạy: [`06`](06-stack-and-workflows-guide.md) phần J. Các phát hiện kỹ thuật: [`05`](05-observability.md) mục 10.

### 5.6. ADR-007: workload bán thực và bộ bằng chứng (17/11/2026)

Làm xong tuần 13, Bách rà lại hai góp ý giữa kỳ và thấy câu trả lời còn yếu:

- **Dữ liệu vẫn giả lập 100%.** Mức 2 đã thiết kế, nhưng các xác suất hành vi là "giả định của đề tài". Bộ dữ liệu công khai đang tham khảo (OULAD, `[L-OULAD]`, https://pmc.ncbi.nlm.nih.gov/articles/PMC5704676/) chỉ có tổng số click **theo ngày**, không dựng lại được một phiên học.
- **Baseline đơn giản rất mạnh.** Một đánh giá 21 phương pháp RCA kết luận không phương pháp nào nổi bật ở mọi tình huống (Pham et al. 2024, `[L-Pham2024ASE]`, https://arxiv.org/abs/2408.13729). Một luật chỉ đếm cảnh báo theo service, tên SimpleRCA, thắng các phương pháp mới nhất trên 7/11 bộ dữ liệu (Fang et al. 2025, `[L-Fang2025]`, https://arxiv.org/abs/2510.04711). Nghĩa là nếu chỉ so độ chính xác khi dữ liệu đầy đủ, engine nhiều khả năng không hơn được cách đơn giản.
- **Tải "đồ chơi" làm RCA trông giỏi hơn thật.** Cũng bài Fang et al. 2025: khi chuyển sang bộ thử khó và thực tế hơn, độ chính xác trung bình của 11 phương pháp chỉ còn 0,21.

ADR-007 quyết định bốn việc:

1. **Dùng phiên học thật cho học viên.** Phát lại phiên của học viên thật từ log Moodle công khai (Unistudium 2022, `[L-Unistudium]`, https://zenodo.org/records/13763175; 1.234 người, 208.109 sự kiện, 91 ngày). Nhóm gọi đây là **mức 2+** hay *bán thực*: thứ tự thao tác và thời gian dừng giữa các thao tác là thật, còn hệ thống nhận request là LMS của đồ án. Giảng viên, admin và job lịch không có log công khai nên vẫn dùng mức 2.
2. **Phải kiểm chứng "giống thật" bằng số.** Giữ lại một phần log không đụng tới (gọi là **hold-out**), rồi so tải sinh ra với phần đó.
3. **Trả lời "AI giúp gì" bằng tám bằng chứng, đánh số E1–E8** (bảng dưới), có so với hai phương pháp đã công bố là SimpleRCA và BARO.
4. **Đăng ký trước.** Viết và khóa giả thuyết, cách tính, tiêu chuẩn đạt **trước** khi chạy bộ thi, để không ai chỉnh luật sau khi thấy điểm.

| | Câu hỏi của từng bằng chứng | Có làm không |
| --- | --- | --- |
| E1 | Phát hiện sự cố dưới tải bán thực tốt tới đâu? | Có, chỉ mô tả |
| E2 | Engine có chỉ đúng thủ phạm hơn các baseline không? | Có |
| E3 | Khi dữ liệu quan sát bị thiếu, engine có giữ được hơn cách thủ công không? | Có, là giả thuyết chính |
| E4 | Phải mở bao nhiêu thứ để ra kết luận? | Có, chỉ mô tả |
| E5 | Bỏ từng phần của engine thì kết quả đổi ra sao? | Có |
| E6 | Chạy engine trên bộ benchmark công khai RCAEval | Không, quyết định dừng ở MVP (09/12/2026) |
| E7 | Thử với người thật | Không, không tìm được người tham gia hợp lệ (19/11/2026) |
| E8 | Kể kỹ một trường hợp (C6) | Có, chỉ mô tả |
| E9 | Cho LLM tìm nguyên nhân, có và không có báo cáo của engine | **Mới đề xuất** ([ADR-008](../adr/adr-008-refocus-on-diagnosis-support-v1.md), 28/12/2026), chưa chạy |

**Vì sao không cho AI agent đóng vai người dùng** (mức 3)? Agent chậm, khoảng 8 giây mỗi bước (`[L-UXAgent]`, https://arxiv.org/abs/2504.09407). Hành vi lệch người thật, 6,05 so với 15,96 thao tác mỗi phiên (`[L-AgentAB]`, https://arxiv.org/abs/2504.09723). Kết quả mỗi lần một khác ngay cả khi đặt temperature 0 (`[L-LLMNondet]`, https://arxiv.org/abs/2408.04667), nên thí nghiệm không tái lập được. Lập luận đầy đủ: [`research-defense/`](research-defense/README.md).

### 5.7. Plan v0.4 thay plan v0.3

Plan v0.4 (17/11/2026) giữ nguyên khung 24 tuần, Gate R và các mốc M3–M6. Nó chỉ đổi nội dung cho khớp ADR-007:

| Tuần | Đổi gì so với plan v0.3 |
| --- | --- |
| 14 | Học viên dùng phiên thật (mức 2+) thay cho mô hình hành vi; thêm phép so với hold-out |
| 15 | Thêm lần chạy có lỗi **trùng cao điểm tải** |
| 16 | Thêm E1 |
| 17 | Thêm hai baseline đã công bố SimpleRCA, BARO; đếm số thứ phải mở cho E4 |
| 19 | Thêm đăng ký trước |
| 20 | Câu hỏi về độ bền đổi từ "bỏ 50% trace" thành E3 với 6 kiểu thiếu dữ liệu; thêm E4, E8 |

### 5.8. Từ 18/11 tới 09/12/2026: tuần 14 → tuần 23 đã làm gì

Sau tuần 13, Bách làm liền các tuần tiếp theo của plan. Mỗi tuần có một bảng task, mỗi task một PR, agent riêng review rồi mới merge. "Tuần plan" là thứ tự công việc, không phải tuần theo lịch.

| Tuần plan | Ngày làm | Làm được gì | Chi tiết |
| --- | --- | --- | --- |
| 14 | 18–19/11 | Biến log Moodle thành phiên học phát lại được; so độ giống thật lần 1; khai báo cách gây lỗi và cách ghi đáp án | [`12`](12-week-13-15-semi-real-workload.md), [`13`](13-week-14-15-faults-runner-pilot-dataset.md) |
| 15 | 19–25/11 | Chạy thí nghiệm bằng một lệnh; chạy thử 4 case; bộ dữ liệu đầu tiên; **Gate M3 đạt** | [`12`](12-week-13-15-semi-real-workload.md), [`13`](13-week-14-15-faults-runner-pilot-dataset.md) |
| 16 | 25/11 | 4 bộ phát hiện bất thường, chọn bộ `fused` | [`14`](14-week-16-anomaly-detection.md) |
| 17 | 25/11–01/12 | Đồ thị phụ thuộc giữa các service; 7 baseline để so | [`15`](15-week-17-graph-and-rca-baselines.md) |
| 18 | 01–02/12 | Engine 5 thành phần điểm; phân tích bằng một lệnh; **Gate M4 đạt** | [`16`](16-week-18-rca-engine-and-m4.md) |
| 19 | 02–04/12 | **Niêm phong và đăng ký trước** (02/12); chạy 22 lần thi thật; chạy thủ tục chấm | [`17`](17-week-19-freeze-and-preregistration.md), [`19`](19-week-19-test-campaign-and-analysis.md) |
| 20 | 07/12 | Đọc kết quả thi thật | [`20`](20-week-20-final-test-results.md) |
| 21 | 07/12 | Phân tích vì sao trượt; **Gate M5 đạt**; đóng băng gói kết quả | [`21`](21-week-21-error-analysis-and-freeze.md) |
| 22 | 08–09/12 | Mốc phát hành, hướng dẫn tái lập, kịch bản demo, đề cương báo cáo | [`22`](22-week-22-release-and-thesis-preparation.md) |
| 23 (đang làm) | 09/12 | Khung báo cáo LaTeX (task-01) | [`22`](22-week-22-release-and-thesis-preparation.md) mục 8 |

Bốn quyết định lớn trong giai đoạn này:

- **Không nén lịch** (19/11): phần MVP làm đầy đủ, giữ 5 lần chạy mỗi case.
- **Bỏ thử nghiệm với người (E7)** (19/11): không tìm được người tham gia hợp lệ. Ghi là giới hạn của đồ án.
- **Không đuổi theo ý nghĩa thống kê** (08/12): kết quả "không đủ bằng chứng" được báo đúng như vậy, không chạy thêm hay đổi phép kiểm sau khi đã thấy số.
- **Dừng ở MVP** (09/12): không làm mục mở rộng nào, kể cả E6. Viết báo cáo là việc gấp hơn.

## 6. Lộ trình từ đây tới cuối kỳ

Tuần 1 bắt đầu ngày 02/08/2026.

| Tuần | Ngày theo lịch | Việc chính theo plan v0.4 | Mốc | Trạng thái 28/12/2026 |
| --- | --- | --- | --- | --- |
| 13 | 25/10 – 31/10 | Công cụ nền: workload, gây lỗi, xuất telemetry | | Xong |
| 14 | 01/11 – 07/11 | Workload bán thực, đáp án, đặc trưng | | Xong |
| 15 | 08/11 – 14/11 | Chạy thí nghiệm tự động, chạy thử, dữ liệu | **M3** | Đạt |
| 16 | 15/11 – 21/11 | Bộ phát hiện và mở incident | | Xong |
| 17 | 22/11 – 28/11 | Đồ thị phụ thuộc, các baseline | | Xong |
| 18 | 29/11 – 05/12 | Engine, phân tích bằng một lệnh | **M4** | Đạt |
| 19 | 06/12 – 12/12 | Đăng ký trước, thi thật | | Xong |
| 20 | 13/12 – 19/12 | Đọc kết quả | | Xong |
| 21 | 20/12 – 26/12 | Phân tích lỗi, kết luận | **M5** | Đạt (Bách xác nhận 08/12) |
| 22 | 27/12 – 02/01 | Chốt hệ thống, chuẩn bị báo cáo | | Xong |
| 23 | 03/01 – 09/01 | Báo cáo, slide, demo, bàn giao | **M6** | 1/10 task đã merge |
| 24 | 10/01 – 16/01 | Dự phòng | | Chưa tới |

**Vị trí hiện tại (28/12/2026).** Theo lịch đang là tuần 22, còn công việc đã sang tuần 23, tức sớm hơn plan khoảng một tuần. Ngày 09/12 khoảng cách này là ba tuần, nhưng từ đó tới nay trên `main` không có thay đổi mới.

Việc còn lại của tuần 23, theo [bảng task](../plan/weekly/week-23_2027-01-03_to_2027-01-09/weekly-overview.md):

1. Viết các chương, phụ lục và tóm tắt của báo cáo (task-02 → 05, task-10). Khung LaTeX đã có, nhưng các chương đang trống. Thân bài viết trước bằng định dạng trung tính, ghép mẫu của trường sau.
2. Review và biên dịch bản hoàn chỉnh (task-06).
3. Slide PowerPoint và bộ câu hỏi đáp (task-07).
4. Tập demo có bấm giờ, quay video dự phòng (task-08). Cần Bách làm trực tiếp.
5. **Gate M6**: Bách tự dựng lại hệ thống theo hướng dẫn và demo, kiểm lại mọi khẳng định và số liệu; sau đó gắn tag `v1.0` nếu Bách đồng ý (task-09). Điều kiện 5 của Gate R có thể làm chung lần dựng này.

**Nếu thiếu thời gian**, plan v0.4 mục 9 liệt kê thứ không bao giờ được cắt: Gate R, chất lượng đáp án, cách chia dữ liệu chống "lộ đề", so với `base-manual-auto` và ít nhất một baseline đã công bố, kiểm chứng độ thực của workload, và đăng ký trước. Các mục này trừ điều kiện 5 của Gate R đều đã xong.

## 7. Trả lời góp ý giữa kỳ: ý chính

Phần này viết theo **kết quả thi thật**. Chi tiết: [`20`](20-week-20-final-test-results.md), [`08`](08-ai-rca-design.md) mục 7 và [`research-defense/`](research-defense/README.md).

### 7.1. "Thủ công vẫn tìm ra, vậy AI giúp gì?"

Nhóm **không** nói "người không tìm ra được", vì ở nhiều case dấu vết của nguyên nhân nằm ngay trong trace. Nhóm cũng **không** nói "AI thắng". Trước khi thi, nhóm đăng ký giả thuyết rằng engine sẽ hơn cách thủ công khi dữ liệu quan sát bị thiếu. Kết quả:

| Câu hỏi | Kết quả trên 16 lần chạy có lỗi | Được kết luận gì |
| --- | --- | --- |
| Engine so với SimpleRCA và BARO (E2) | 16/16 so với 7/16 và 7/16 | **Đạt**: engine chỉ đúng nhiều hơn |
| Engine so với ngưỡng tĩnh và "ai bất thường nhất" (E2) | 16/16 so với 12/16; cả 4 lần khác nhau đều là case C3 | Không đủ bằng chứng để kết luận khác biệt |
| Engine so với cách thủ công mô phỏng, dữ liệu đầy đủ | 16/16 và 16/16 | Không có lần nào khác nhau để phân biệt |
| Như trên, chỉ còn 10% trace (E3) | 12/16 so với 11/16 | Không đủ bằng chứng để kết luận khác biệt |
| Như trên, mất hẳn trace (E3) | 11/16 so với 10/16 | Không đủ bằng chứng để kết luận khác biệt |

**"Không đủ bằng chứng" nghĩa là gì?** Hai cách chỉ khác nhau ở một lần chạy trong 16. Một lần có thể là tình cờ. Theo cách tính đã đăng ký, phải có ít nhất 7 lần khác nhau cùng nghiêng về engine thì mới được kết luận ở E3. Câu này cũng **không** có nghĩa "hai cách như nhau": bộ thử quá nhỏ để nói theo hướng nào. Giải thích từng bước: [`02`](02-basic-concepts.md) mục 8.7 và 8.8.

Vậy engine đóng góp gì? Những điều nói được, kèm giới hạn:

- **Tự động từ đầu tới cuối.** Từ telemetry ra hồ sơ sự cố, xếp hạng và bằng chứng bằng một lệnh.
- **Hơn hai phương pháp đã công bố** trên bộ thử này.
- **Trả sẵn bằng chứng.** Engine kèm 2–5 bằng chứng ở hạng 1, có thể mở lại để kiểm. Quy trình thủ công mô phỏng phải mở 3–5 thứ (biểu đồ, trace) mới ra kết luận. Hai con số đếm hai thứ khác nhau, nên không đổi thành "tiết kiệm bao nhiêu phút" được.
- **Biết rõ điểm yếu.** Phân tích lỗi (file [`21`](21-week-21-error-analysis-and-freeze.md)) chỉ ra ở C3 engine đúng nhờ một tín hiệu duy nhất và một luật mà `base-manual-auto` cũng dùng. C3 vì vậy không phải bằng chứng năng lực riêng của engine.

### 7.2. "Traffic phải giống người dùng thật"

- **Học viên dùng phiên thật**, phát lại từ log Moodle; 95,2% số dòng log chuyển được thành thao tác trên LMS của đồ án.
- **So với phần log giữ kín**, tải bán thực đạt 6/7 tiêu chí đặt trước, mô hình hành vi thuần đạt 1/7, tải mức 1 đạt 0/7.
- **Tiêu chí thứ bảy trượt vì nó quá chặt**: hai nửa của chính log thật so với nhau cũng trượt. Nhóm lập bộ tiêu chí thứ hai, so độ lệch với mức dao động tự nhiên của log thật, và đăng ký trước khi chấm. Trên bộ thi, 21/22 lần chạy đạt. Lần trượt là do chính lỗi được gây ra làm 46% phiên học dừng sớm.
- **Giới hạn:** chỉ traffic học viên được kiểm chứng; log lấy từ một trường với 4 khóa học; tải đã được khuếch đại bằng cách chồng nhiều ngày; một phần ngày log của bộ thi trùng với dữ liệu lúc phát triển.

Chi tiết: [`12`](12-week-13-15-semi-real-workload.md).

---

## Tóm tắt

- Đề tài: phát hiện bất thường và **hỗ trợ** tìm nguyên nhân sự cố trong microservice, dựa trên telemetry và học máy.
- Hai phần: **testbed** (LMS v2, 7 service + 4 worker, chỉ là vật thí nghiệm) và **AI/RCA engine** (phần chính).
- Hai góp ý giữa kỳ dẫn tới ADR-006 (thu gọn phạm vi, 4 case, 5 lần chạy mỗi case) và ADR-007 (phiên học viên thật từ log Moodle, tám bằng chứng E1–E8, đăng ký trước).
- Kết quả thi thật: phát hiện 16/16, 0 báo động giả trên lần chạy khỏe; engine đúng hạng 1 ở 16/16, đạt so với SimpleRCA và BARO; không đủ bằng chứng để kết luận khác biệt với ngưỡng tĩnh, với "ai bất thường nhất", và với cách thủ công khi thiếu trace.
- Gate M3, M4, M5 đạt. Gate R còn điều kiện 5 (Bách tự dựng stack và giải thích W1–W7). Gate M6 thuộc tuần 23.
- Ngày 28/12/2026: còn 9 task của tuần 23, chủ yếu là viết báo cáo, slide, tập demo và bàn giao.

## Câu hỏi tự kiểm tra

1. Vì sao LMS chỉ là "vật thí nghiệm" mà không phải sản phẩm chính?
   <details><summary>Đáp án</summary>Đề tài là phát hiện bất thường và hỗ trợ RCA. LMS chỉ cung cấp một hệ thống microservice thật để tạo tải, telemetry, sự cố lan truyền và đáp án có kiểm soát. Sản phẩm chính là engine và kết quả đánh giá của nó.</details>

2. Chữ "hỗ trợ" trong tên đề tài ảnh hưởng gì tới thiết kế?
   <details><summary>Đáp án</summary>Engine đưa ra xếp hạng nghi phạm kèm bằng chứng để người vận hành quyết định, không tự kết luận thay người. ADR-006 dùng chữ này để thay cách nói "AI là bên truy vết chính" của ADR-002.</details>

3. Hội đồng hỏi "engine có hơn cách thủ công không?", trả lời thế nào?
   <details><summary>Đáp án</summary>Khi dữ liệu đầy đủ, cả hai đều đúng 16/16 nên không có lần nào để phân biệt. Khi chỉ còn 10% trace hoặc mất trace, engine đúng nhiều hơn một lần chạy, chưa đủ bằng chứng để kết luận khác biệt. Điều kết luận được là engine đúng nhiều hơn SimpleRCA và BARO trên bộ thử này. Không nói "engine hơn thủ công", cũng không nói "hai cách như nhau".</details>

4. Gate R là gì, và vì sao vẫn làm tiếp khi mới đạt 5/6?
   <details><summary>Đáp án</summary>Là mốc cuối tuần 12 của plan, xác nhận testbed v2 ổn định và đóng băng (6 điều kiện). Điều kiện 5 còn thiếu kiểm hiểu biết của người làm (tự dựng stack và giải thích W1–W7), không làm testbed hay dữ liệu thay đổi. Bách cho ngoại lệ có ghi lý do và sẽ làm khi hoàn thiện đồ án.</details>

5. Kể 4 case MVP và vì sao mỗi case lặp 5 lần.
   <details><summary>Đáp án</summary>C2 (database của <code>course</code> chậm), C3 (nhà cung cấp AI chậm), C4 (kho tệp của <code>media</code> chậm), C6 (<code>identity</code> ngừng). Lặp 5 lần (1 validation, 4 test) để có đủ lần chấm cho mỗi case và thấy được kết quả dao động ra sao. Phương án 7 case × 3 lần chỉ cho 2 lần test mỗi case.</details>

6. Mức 2+ khác mức 2 ở đâu, và vì sao chỉ học viên dùng mức 2+?
   <details><summary>Đáp án</summary>Mức 2 sinh hành vi từ mô hình với xác suất do đề tài tự đặt. Mức 2+ phát lại phiên thật của học viên từ log Moodle: thứ tự thao tác và thời gian dừng lấy từ log. Học viên có log công khai đủ chi tiết; giảng viên, admin và job lịch thì không, nên vẫn dùng mức 2.</details>

7. "Đăng ký trước" chống được điều gì?
   <details><summary>Đáp án</summary>Chống việc chỉnh cấu hình, đổi phép tính hoặc đổi giả thuyết sau khi thấy điểm. Mọi thứ được khóa ngày 02/12/2026 lúc 18:12, trước lần thi đầu tiên lúc 18:42 cùng ngày. Nhờ vậy, khi giả thuyết chính E3 không đạt, nhóm báo đúng là không đạt.</details>

8. Những thứ gì tuyệt đối không được cắt khi thiếu thời gian?
   <details><summary>Đáp án</summary>Theo plan v0.4 mục 9: Gate R, chất lượng đáp án, cách chia dữ liệu chống lộ đề, baseline <code>base-manual-auto</code> cùng ít nhất một baseline đã công bố, kiểm chứng độ thực của workload, và đăng ký trước.</details>
