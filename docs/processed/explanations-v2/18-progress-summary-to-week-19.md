# Tổng kết tiến độ (dùng cho báo cáo tiến độ và ôn bảo vệ)

> **File này giải thích gì:** bản gọn của toàn bộ công việc từ sau báo cáo giữa kỳ tới nay: đã làm gì, đạt mốc nào, số liệu chính, hai góp ý giữa kỳ được trả lời tới đâu, điểm yếu và việc còn lại. Cuối file có dàn ý slide và các câu dễ bị hỏi. Chi tiết từng phần nằm ở file [`12`](12-week-13-15-semi-real-workload.md) → [`17`](17-week-19-freeze-and-preregistration.md) và [`19`](19-week-19-test-campaign-and-analysis.md) → [`22`](22-week-22-release-and-thesis-preparation.md).
>
> **Nguồn gốc (canonical):** [`../plan/plan-v0.4-24-weeks.md`](../plan/plan-v0.4-24-weeks.md), tổng quan tuần 13–23 trong [`../plan/weekly/`](../plan/weekly/), lịch sử merge của `main` (PR #73 → #168), [bản đăng ký trước](../architecture/final-test-preregistration-v1.md), [findings](../architecture/final-test-findings-v1.md) (kết quả, giới hạn, sai lệch), các báo cáo validation và pilot trong [`../architecture/`](../architecture/).
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng. Khi làm slide hay báo cáo, số liệu kết quả chỉ lấy từ gói đã đóng băng [`final-results-v1`](../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md).
>
> **Trạng thái tại:** soát và viết lại 28/12/2026 theo `main` ở `1385e19`. Tên file giữ `to-week-19` vì nhiều tài liệu khác đang trỏ tới, nhưng nội dung đã tới tuần 23.

---

## 1. Một trang tóm tắt

- **Đề tài:** phát hiện bất thường và **hỗ trợ** phân tích nguyên nhân sự cố trong hệ thống microservice, dựa trên telemetry (metric, trace, log) và học máy. Vật thí nghiệm là một LMS thu gọn (7 service + 4 worker).
- **Khối lượng:** từ 17/11 tới 09/12/2026, Bách làm một mình phần việc tuần 13 → 22 và mở đầu tuần 23. Có **95 PR** đã vào `main` (#73 → #168, trừ #79 bị merge nhầm vào nhánh khác và được thay bằng #81).
- **Đã có trọn một dây chuyền chạy bằng lệnh**, từ tạo tải và gây lỗi tới xếp hạng nghi phạm và chấm điểm (sơ đồ mục 4).
- **Các mốc:** Gate M3, M4, M5 đạt. Gate R còn điều kiện 5 (Bách tự dựng stack và giải thích W1–W7). Gate M6 là mốc bàn giao, thuộc tuần 23.
- **Kết quả thi thật** trên 22 lần chạy (16 lần có lỗi, 6 lần khỏe):
  - phát hiện 16/16 lỗi, 0 báo động giả trên lần chạy khỏe;
  - engine xếp đúng thủ phạm ở hạng 1 trong 16/16 lần, **đạt** so với hai phương pháp đã công bố SimpleRCA và BARO (mỗi phương pháp 7/16);
  - quy trình thủ công mô phỏng `base-manual-auto` cũng đúng 16/16;
  - giả thuyết chính (engine hơn cách thủ công khi thiếu trace) **không đạt**: chỉ khác nhau 1 lần chạy, không đủ bằng chứng để kết luận khác biệt.
- **Việc còn lại:** 9 task của tuần 23, chủ yếu là viết báo cáo, slide, tập demo và Gate M6.

## 2. Dòng thời gian: tuần trong plan và ngày làm thật

"Tuần trong plan" là thứ tự công việc, không phải tuần theo lịch. Phần việc này bắt đầu trễ vì phải chờ đợt tái cấu trúc testbed. Tới 02/12 công việc đã đuổi kịp lịch và từ đó làm sớm hơn lịch.

| Tuần plan | Ngày làm thật | PR | Kết quả chính | Đọc |
| --- | --- | --- | --- | --- |
| 11–12 (đóng) | 17/11 | #73, #74 | Thu gọn phạm vi (ADR-006), plan v0.3, sửa telemetry, sửa tài liệu lệch code | [`03`](03-refactor-v1-to-v2.md) |
| 13 | 17/11 | #75–#78, #80, #81 | Công cụ gây lỗi, tải mức 1, xuất telemetry, kiểm chất lượng dữ liệu; ADR-007, plan v0.4 | [`01`](01-project-overview.md) mục 5.5–5.7 |
| 14 | 18–19/11 | #82–#91 | Phát lại phiên học viên thật; so độ giống thật lần 1; khai báo lỗi và đáp án; bảng đặc trưng đầu tiên | [`12`](12-week-13-15-semi-real-workload.md), [`13`](13-week-14-15-faults-runner-pilot-dataset.md) |
| 15 | 19–25/11 | #92–#101, #108 | Chạy thí nghiệm bằng một lệnh; chạy thử 4 case; bộ dữ liệu đầu tiên; so độ giống thật lần 2; **Gate M3** | [`12`](12-week-13-15-semi-real-workload.md), [`13`](13-week-14-15-faults-runner-pilot-dataset.md) |
| 16 | 25/11 | #102–#107, #109–#111 | 4 bộ phát hiện (detector), luật mở incident, chọn detector trên validation | [`14`](14-week-16-anomaly-detection.md) |
| 17 | 25/11–01/12 | #112–#123 | Đồ thị phụ thuộc giữa các service; 7 baseline; chọn cấu hình baseline trên validation | [`15`](15-week-17-graph-and-rca-baselines.md) |
| 18 | 01–02/12 | #124–#133 | Engine 5 thành phần điểm kèm bằng chứng; 6 kiểu làm thiếu dữ liệu; phân tích bằng một lệnh; **Gate M4** | [`16`](16-week-18-rca-engine-and-m4.md) |
| 19 | 02–04/12 | #134–#143 | **Niêm phong và đăng ký trước**; 22 lần thi thật; chạy và soát thủ tục chấm | [`17`](17-week-19-freeze-and-preregistration.md), [`19`](19-week-19-test-campaign-and-analysis.md) |
| 20 | 04–07/12 | #144–#150, #152 | Đọc kết quả E1–E5, E8; đo thời gian chạy | [`20`](20-week-20-final-test-results.md) |
| 21 | 07/12 | #151, #153–#158 | Phân tích lỗi; findings; **Gate M5**; đóng băng gói kết quả | [`21`](21-week-21-error-analysis-and-freeze.md) |
| 22 | 08–09/12 | #159–#166 | Mốc phát hành, runbook tái lập, kịch bản demo, tài liệu hệ thống, đề cương báo cáo | [`22`](22-week-22-release-and-thesis-preparation.md) |
| 23 (đang làm) | 09/12 | #167, #168 | Bảng task; khung báo cáo LaTeX | [`22`](22-week-22-release-and-thesis-preparation.md) mục 8 |

**Thứ tự thời gian của lần thi thật** là điều hội đồng có thể kiểm: niêm phong lúc 18:12 ngày 02/12/2026 (giờ Việt Nam), lần thi đầu tiên bắt đầu lúc 18:42 cùng ngày, lần cuối xong lúc 23:54 ngày 03/12. Sổ ghi chép (ledger) có 23 lần chạy thi: 22 lần được tính, và 1 lần bị ngắt giữa chừng trước khi lỗi được bật nên phải chạy thay theo luật đã định trước.

## 3. Các mốc (gate) và trạng thái

| Mốc | Kiểm điều gì | Trạng thái |
| --- | --- | --- |
| **Gate R** (cuối tuần 12) | Testbed v2 ổn định, đóng băng, tài liệu nhất quán; Bách tự dựng được và giải thích được W1–W7 | 5/6 điều kiện. **Điều kiện 5 còn mở** |
| **Gate M3** (cuối tuần 15) | Có workload, 4 case tái lập được, đáp án tin được, bộ dữ liệu đầu tiên | **Đạt** (PR #96) |
| **Gate M4** (cuối tuần 18) | Một lệnh ra xếp hạng kèm bằng chứng; demo trên lần chạy mới | **Đạt** (PR #132) |
| **Niêm phong** (tuần 19) | Mọi cấu hình, code, giả thuyết bị khóa trước lần thi đầu tiên | **Xong**, commit `599f9a0` (PR #139) |
| **Thi thật và soát** (tuần 19) | Đủ 22 lần chạy trên đúng commit niêm phong; đáp án, chất lượng dữ liệu và chống lộ đề đều đạt | **Xong** (PR #141, #142) |
| **Gate M5** (cuối tuần 21) | Mọi câu hỏi nghiên cứu có câu trả lời mà không cần thêm tính năng | **Đạt** (PR #156), Bách xác nhận 08/12/2026 |
| **Gate M6** (tuần 23) | Dựng lại hệ thống từ tài liệu và demo được; kiểm mọi khẳng định, số liệu, khả năng tái lập | **Chưa làm** |

Ba điều cần nói rõ khi bị hỏi:

- **M5 "đạt" không có nghĩa là các giả thuyết đạt.** Gate này chỉ đòi kết quả đủ để trả lời. Nhiều câu trả lời là "không đủ bằng chứng để kết luận khác biệt".
- **Làm theo ngoại lệ một người.** Plan yêu cầu hai người kiểm chéo ở M3 và M4. Thay vào đó, các lần chạy được làm lại từ môi trường sạch, và đáp án được đối chiếu bằng một script viết độc lập.
- **Các lần dựng do agent chạy không tính** cho điều kiện 5 của Gate R hay cho Gate M6. Hai việc này Bách phải tự làm.

## 4. Hệ thống đã có, nhìn từ trên xuống

```text
log Moodle thật (Unistudium 2022)
  └─ công cụ cắt phiên → kế hoạch phát lại (4 ngày log / lần chạy)     [load/tools]
        └─ k6: học viên phát lại phiên thật + giảng viên/admin/job     [load]
             │
lịch gây lỗi (bật/tắt theo giờ, có thể đặt trùng cao điểm tải)         [faults]
             │
runner: đặt lại dữ liệu → chạy tải → bật/tắt lỗi → kiểm → xuất telemetry
        → kiểm chất lượng → ghi đáp án → tính đặc trưng → ghi sổ       [experiments]
             │
aiops-training analyze (một lệnh, 15 bước):                            [training]
   đặc trưng theo cửa sổ 30 giây → detector → incident → đồ thị phụ thuộc
   → engine: R(s) = 0,30A + 0,20T + 0,20P + 0,20E + 0,10V  (và 7 baseline)
             │
bộ chấm: phát hiện (bắt được bao nhiêu, báo giả bao nhiêu, trễ bao lâu)
         nguyên nhân (Top-1, Top-3, MRR; khoảng tin cậy; phép kiểm ghép cặp)
```

Công thức `R(s)` là điểm nghi ngờ của service `s`. Năm chữ cái trả lời năm câu hỏi về service đó:

- **A**: nó bất thường tới đâu?
- **T**: nó có bất thường sớm không?
- **P**: nếu nó là thủ phạm thì có giải thích được triệu chứng ở các service khác không?
- **E**: các kết nối và tài nguyên nó chịu trách nhiệm có hỏng không?
- **V**: có bao nhiêu loại dữ liệu cùng xác nhận?

Cách tính từng chữ, kèm ví dụ: [`16`](16-week-18-rca-engine-and-m4.md) mục 3. Top-1, MRR, khoảng tin cậy và phép kiểm: [`02`](02-basic-concepts.md) mục 8.5–8.8.

## 5. Số liệu chính

> Đồ án có hai loại số. Số ở **mục 5.1–5.5** đo lúc phát triển (chạy thử, validation, demo) và dùng để **chọn cấu hình**. Số ở **mục 5.6** là kết quả thi thật và là số duy nhất dùng để **kết luận**. Đừng trộn hai loại trên cùng một slide.

### 5.1. Workload bán thực (góp ý giữa kỳ thứ hai)

| Hạng mục | Số liệu |
| --- | --- |
| Log Moodle Unistudium 2022 | 1.234 người, 208.109 sự kiện, 91 ngày |
| Tỉ lệ dòng log chuyển được thành thao tác trên LMS | **95,2%** |
| Phiên học cắt được | 34.247; trong đó 24.538 để xây tải và 9.709 giữ kín để so (hold-out, ngày 60–90) |
| Đạt tiêu chí độ thực v1 | Bán thực 6/7, mô hình hành vi thuần 1/7, tải mức 1 0/7 |
| Đạt tiêu chí độ thực v2 | 10/10 lần chạy train và validation; **21/22** lần thi |
| Sức chịu tải của LMS | Chưa gãy tới ít nhất 5,6 phiên/giây; đỉnh tải dùng trong thí nghiệm là 1,18 và 4,3 phiên/giây |

**Vì sao có hai bộ tiêu chí?** Tiêu chí v1 dùng ngưỡng cứng đặt trước. Tiêu chí duy nhất bán thực trượt là thời lượng phiên. Khi kiểm lại, hai nửa của chính log thật so với nhau cũng trượt tiêu chí này, nghĩa là ngưỡng đặt chặt hơn dao động tự nhiên. Tiêu chí v2 vì vậy hỏi câu khác: "độ lệch có nằm trong khoảng dao động thường thấy giữa các nhóm ngày thật không?". V2 được đăng ký trước khi chấm các lần chạy của bộ dữ liệu. Kết quả theo v1 vẫn báo đủ.

### 5.2. Bốn case lỗi sau khi chạy thử

| Case | Gây lỗi | Đáp án | Điều đo được khác hình dung ban đầu |
| --- | --- | --- | --- |
| C2 | Chèn trễ 200 ms giữa `course` và PostgreSQL | `course` | Lộ sau khoảng 10 giây. Khi trùng cao điểm thì cạn kết nối database, 75–81% request lỗi 504 |
| C3 | Nhà cung cấp AI trả lời chậm thêm 30–35 giây, trong 900 giây | `ai` | Job AI vẫn **hoàn tất**, chỉ chậm. Triệu chứng chỉ lộ khi có job AI đến, nên có thể mất 275–305 giây |
| C4 | Chèn trễ 300 ms giữa `media` và MinIO | `media` | Phần "job dọn dẹp xóa mất tệp" không xảy ra như hình dung, nên bị bỏ khỏi mô tả |
| C6 | Đóng băng `identity` 300 giây; thẻ dịch vụ sống 60 giây | `identity` | Đăng nhập lỗi ngay, còn gateway chỉ lỗi xin thẻ sau **10–20 giây** (khoảng yên lặng), ngắn hơn mức 70–74 giây của lần thử nhanh ban đầu |

### 5.3. Phát hiện bất thường (validation: 4 lần chạy lỗi và 2 lần chạy khỏe)

- Cả 4 detector (ngưỡng tĩnh, robust z, Isolation Forest, và bản gộp `fused`) bắt **4/4** lỗi.
- Isolation Forest có 1 báo động giả trong 3,54 giờ khỏe; ba detector kia không có.
- Độ trễ phát hiện: C2 61–76 giây, C6 63–78 giây, C4 117 giây, C3 737 giây (vì phải chờ job AI đến).
- Cấu hình được khóa: `fused`, cửa sổ 30 giây, mở incident sau 4 cửa sổ liên tiếp vượt ngưỡng.

### 5.4. Khoanh vùng nguyên nhân lúc phát triển (đúng hạng 1 trên 4 lần chạy lỗi)

| Phương pháp | Validation | Demo M4 |
| --- | ---: | ---: |
| **Engine đề xuất** | **4/4** | **4/4** |
| `base-manual-auto` (mô phỏng kỹ sư truy vết) | 4/4 | 4/4 |
| Max anomaly, Earliest anomaly, Graph-aware simple, ngưỡng tĩnh | 3/4 | 3/4 |
| SimpleRCA | 3/4 | 2/4 |
| BARO | 2/4 | 1/4 |

### 5.5. Hạ tầng thí nghiệm

- Một lần chạy gồm 48 phút tải, cộng đặt lại dữ liệu và xuất telemetry, tổng khoảng 1 giờ. Lần chạy cao điểm có thể tới khoảng 2,3 giờ.
- 22 lần thi chạy nối tiếp nhau, khoảng 29 giờ máy.
- Chạy lại 8 tổ hợp đã khóa trên validation: 64/64 kết quả **trùng từng byte**, tức kết quả tái lập được.
- Bản cài BARO của đồ án ra đúng số đã công bố trên benchmark công khai RCAEval (90 case, độ chính xác hạng 1 là 0,667). Vì vậy khi BARO kém ở đây, lý do không phải là cài sai.

### 5.6. Kết quả thi thật (22 lần chạy)

| Bằng chứng | Kết quả | Được kết luận gì |
| --- | --- | --- |
| **E1** phát hiện | Cả 4 detector: 16/16 lỗi, 0 báo động giả trong 4,29 giờ khỏe. Độ trễ của `fused`: 62–454 giây, C3 chậm nhất | Chỉ mô tả. Không phân biệt được detector học máy với ngưỡng tĩnh |
| **E2** so với SimpleRCA, BARO | Engine 16/16, hai phương pháp kia cùng 7/16 | **Đạt** (p sau hiệu chỉnh 0,0156) |
| **E2** so với ngưỡng tĩnh, Max anomaly | Engine 16/16, hai phương pháp kia 12/16; khác nhau đúng ở 4 lần chạy C3 | Không đủ bằng chứng để kết luận khác biệt (0,2500) |
| **E3** thiếu dữ liệu, so với `base-manual-auto` | Còn 10% trace: 12/16 và 11/16. Mất trace: 11/16 và 10/16 | Không đủ bằng chứng để kết luận khác biệt (1,0000) |
| **E4** chi phí chẩn đoán | `base-manual-auto` mở 3–5 thứ. Engine kèm sẵn 2–5 bằng chứng. Thời gian máy trung vị mỗi incident: 0,34 giây và 1,20 giây | Chỉ mô tả |
| **E5** bỏ từng phần của engine | Bỏ đồ thị, hoặc chỉ dùng bằng chứng metric: trượt cả 4 lần C3. Ba biến thể khác không đổi gì | Không đủ bằng chứng để kết luận khác biệt (0,6250; 1,0000) |
| **E8** case study C6 | Engine xếp `identity` hạng 1 kèm 5 bằng chứng | Chỉ mô tả, một lần chạy |

Con số trong ngoặc là giá trị p đã hiệu chỉnh vì kiểm nhiều giả thuyết cùng lúc; phải dưới 0,05 mới đạt. Ví dụ tính tay: [`02`](02-basic-concepts.md) mục 8.7, 8.8. Đọc kỹ từng kết quả: [`20`](20-week-20-final-test-results.md).

## 6. Hai góp ý giữa kỳ đã được trả lời tới đâu

**Góp ý "traffic phải giống người dùng thật": trả lời được, có giới hạn.** Học viên dùng phiên thật phát lại từ log Moodle; giảng viên, admin và job lịch dùng mô hình hành vi. Độ giống thật được đo bằng cách so với phần log giữ kín, và 21/22 lần thi đạt tiêu chí v2. Giới hạn: chỉ kiểm phần học viên; log của một trường, 4 khóa học. Mức 3 (AI agent đóng vai người dùng) không làm, kèm lý do ở [`01`](01-project-overview.md) mục 5.6.

**Góp ý "thủ công vẫn tìm ra, AI giúp gì": trả lời được một phần, và phải nói thật phần không chứng minh được.**

- Nhóm đoán trước rằng khi dữ liệu đầy đủ, cách thủ công cũng tìm ra. Kết quả đúng như vậy: 16/16.
- Nhóm đăng ký giả thuyết rằng engine hơn khi thiếu trace. Giả thuyết này **không đạt**.
- Điều chứng minh được: engine hơn SimpleRCA và BARO trên bộ thử này, chạy tự động bằng một lệnh, và trả kèm bằng chứng mở lại được.

## 7. Bộ bằng chứng E1–E8: trạng thái

| | Nội dung | Mức | Cách báo cáo đã đăng ký | Trạng thái cuối |
| --- | --- | --- | --- | --- |
| E1 | Detector học máy và ngưỡng tĩnh dưới tải bán thực | MVP | Chỉ mô tả | Đã báo cáo |
| E2 | Engine so với các baseline | MVP | Kiểm 4 phép so | Đạt 2/4 (SimpleRCA, BARO) |
| E3 | Quan sát thiếu, 6 kiểu | MVP | Kiểm 2 phép so, **giả thuyết chính** | Không đạt |
| E4 | Chi phí chẩn đoán | MVP | Chỉ mô tả | Đã báo cáo |
| E5 | Bỏ từng phần của engine, 5 biến thể | MVP | Kiểm 5 phép so | Không đạt |
| E6 | Chạy trên benchmark công khai RCAEval | Target | Ngoài giả thuyết | **Không làm** (quyết định dừng ở MVP, 09/12). Mới tái lập BARO |
| E7 | Thử nghiệm với người thật | Target | — | **Không áp dụng**, không tìm được người tham gia hợp lệ |
| E8 | Case study C6 | MVP | Mô tả, chọn trước lần chạy `test-c6-normal-mixed-r2` | Đã viết |

"Không đạt" luôn viết ra là "không đủ bằng chứng để kết luận khác biệt". Các lần trượt đã được phân tích cơ chế ở [`21`](21-week-21-error-analysis-and-freeze.md); chỗ nào chưa kiểm được thì ghi rõ là chưa.

## 8. Những quyết định và thay đổi lớn so với kế hoạch

| Quyết định | Vì sao |
| --- | --- |
| **Không nén lịch** (19/11) | Phần MVP phải đủ, giữ 5 lần chạy mỗi case |
| **Bỏ E7** (19/11, xác nhận 02/12) | Không tìm được người tham gia chưa biết testbed |
| **Giờ bắt đầu phiên lấy từ log** thay cho mô hình ngẫu nhiên Poisson (18/11) | Giữ đúng nhịp dồn dập của người thật |
| **Thêm tiêu chí độ thực v2** | Ngưỡng v1 chặt hơn dao động của chính log thật |
| **Cửa sổ 30 giây** thay cho 60 giây | C2, C6 lộ sau 10–20 giây; cửa sổ dài làm loãng triệu chứng |
| **Mô tả lại C3, C4** | Chạy thử cho thấy hành vi thật khác hình dung |
| **Gộp incident chỉ theo thời gian**, đồ thị chỉ dùng khi xếp hạng | Để so "có đồ thị" và "không đồ thị" trên cùng một incident |
| **Dùng chung luật quy về chủ sở hữu** cho engine và `base-manual-auto` | Để engine không thắng chỉ nhờ quy ước (ở C3, nhà cung cấp AI thuộc `ai`) |
| **Lần lặp thứ 5 của mỗi case đặt lỗi trùng cao điểm tải** | Khó hơn và gần thực tế hơn |
| **Không đuổi theo ý nghĩa thống kê** (08/12) | Chạy thêm hoặc đổi phép kiểm sau khi thấy số thì kết quả không còn đáng tin |
| **Dừng ở MVP** (09/12) | Viết báo cáo gấp hơn mục mở rộng |

## 9. Điểm yếu và rủi ro sẽ nói thẳng

Danh sách đầy đủ gồm 36 giới hạn (L1–L36) và 16 mục sai lệch, ghi chú (D1–D16) ở [findings](../architecture/final-test-findings-v1.md) mục 6, 7. Dưới đây là những điểm quan trọng nhất.

1. **Mẫu nhỏ và không độc lập.** Có 16 lần chạy lỗi, trong đó 12 lần dùng cùng một kế hoạch tải và lịch lỗi, chỉ khác seed. Vì vậy các con số thống kê có thể lạc quan hơn thực tế.
2. **Chỉ thấy được khác biệt lớn.** Để đạt, E3 cần ít nhất 7 lần khác nhau cùng một chiều trong 16 lần, E2 và E5 cần 8. Khác biệt nhỏ hơn mà có thật thì bộ thử này không phát hiện được.
3. **Chưa tách được engine khỏi cách thủ công.** Khi dữ liệu đầy đủ, cả hai đúng 16/16. So với ngưỡng tĩnh và Max anomaly, engine chỉ khác ở C3.
4. **C3 dựa vào một tín hiệu duy nhất.** Tín hiệu đó là độ trễ khi `ai-worker` gọi nhà cung cấp AI. Engine đưa `ai` lên trên nhờ hai thứ: luật quy về chủ sở hữu (mà `base-manual-auto` cũng dùng) và một mũi tên trong đồ thị dựng từ chỉ 1–3 trace. Mất mũi tên đó là engine trượt.
5. **Tự ra đề, tự chấm.** Giảm bớt bằng đăng ký trước, dùng baseline đã công bố và tái lập BARO trên RCAEval, nhưng vẫn là giới hạn. Engine cũng được phát triển trên chính bốn case này, nên kết quả chưa nói gì về loại lỗi khác.
6. **Không có thử nghiệm với người.** `base-manual-auto` là một quy trình tự động, không phải kỹ sư thật. Không được nói engine tiết kiệm bao nhiêu phút cho người.
7. **Gate R điều kiện 5 vẫn mở**, và quy chế chấm chưa có thành viên thứ hai xác nhận.
8. **Một baseline có dấu hiệu lỗi cài đặt.** SimpleRCA so sánh số thực mà không có dung sai, nên sinh một số cảnh báo thừa. Nhóm đã đo: không đổi đúng sai ở lần chạy nào, nên ghi thành sai lệch và không chạy lại.
9. **Ngày log trùng dữ liệu phát triển.** 13 lần thi dùng kế hoạch có 2/4 ngày log trùng với lúc phát triển engine; 7 lần cao điểm trùng 1/4 ngày. Phát hiện sau khi đã chạy, nên không có trong danh sách công bố trước. Mức ảnh hưởng chưa đo.

## 10. Việc tiếp theo

Theo lịch, tuần 23 là 03/01–09/01/2027, tuần 24 (dự phòng) là 10/01–16/01/2027.

| Task tuần 23 | Việc | Cần Bách làm trực tiếp? |
| --- | --- | --- |
| 01 | Khung LaTeX, bảng và hình sinh từ gói kết quả | Đã merge (PR #168) |
| 02 → 05 | Viết mở đầu, chương 1 → 6 | Đọc và duyệt |
| 10 | Phụ lục và tóm tắt | Đọc và duyệt |
| 06 | Review toàn bộ, biên dịch bản hoàn chỉnh | Đọc và duyệt; đưa mẫu của trường nếu có |
| 07 | Slide PowerPoint và bộ hỏi đáp | Đọc và duyệt |
| 08 | Tập demo có bấm giờ, quay video dự phòng | **Có** |
| 09 | Gate M6, ghi chú phát hành, tag `v1.0` | **Có** (dựng lại hệ thống, demo, đồng ý tạo tag) |

Gate R điều kiện 5 có thể làm chung lần dựng của Gate M6: một lần dựng phục vụ cả hai.

## 11. Gợi ý dàn ý buổi báo cáo tiến độ (khoảng 12 slide)

1. **Đề tài và hai góp ý giữa kỳ.**
2. **Lộ trình đã đi**: bảng mục 2 rút gọn, các mốc M3, M4, M5.
3. **Kiến trúc dây chuyền**: sơ đồ mục 4.
4. **Workload bán thực**: log Moodle → phiên → phát lại; so ba nguồn tải (6/7, 1/7, 0/7); vì sao có tiêu chí v2.
5. **Bốn case lỗi**: bảng mục 5.2.
6. **Chống lộ đề**: chia dữ liệu theo lần chạy, bộ phát hiện chỉ học từ lần chạy khỏe, engine không đọc được đáp án.
7. **Phát hiện bất thường**: 4 detector, cửa sổ 30 giây.
8. **Engine**: 5 thành phần điểm, đi trọn một ví dụ C6.
9. **Niêm phong và đăng ký trước**: khóa lúc 18:12, thi lúc 18:42.
10. **Kết quả thi thật**: bảng mục 5.6. Nói cả chỗ đạt lẫn chỗ không đạt.
11. **Vì sao trượt**: C3 và một tín hiệu duy nhất; mất metric thì bộ phát hiện mù với lỗi chỉ gây chậm.
12. **Điểm yếu và việc còn lại**: mục 9, 10.

## 12. Câu dễ bị hỏi trong buổi báo cáo

1. **"Engine có hơn cách thủ công không?"** Chưa kết luận được. Khi dữ liệu đầy đủ, cả hai đúng 16/16. Khi chỉ còn 10% trace hoặc mất trace, engine đúng nhiều hơn đúng một lần chạy, trong khi cần ít nhất 7 lần mới đủ bằng chứng. Phân tích thêm cho thấy một lần đó cũng không phải dấu hiệu engine bền hơn có hệ thống. Cái nhóm kết luận được là engine hơn SimpleRCA và BARO trên bộ thử này.
2. **"Sao chắc không chỉnh cấu hình sau khi thấy điểm?"** Mọi cấu hình, code phân tích và giả thuyết được khóa bằng mã băm sha256 trước lần thi đầu tiên. Mỗi lần thi phải chạy trên đúng commit đã khóa. Sổ ghi chép chỉ được thêm, không được sửa. Bằng chứng rõ nhất: giả thuyết chính không đạt và vẫn được báo như vậy.
3. **"Traffic có thật không?"** Phiên của học viên là phiên thật trong log Moodle công khai. Nhóm so với phần log giữ kín, và bán thực gần log thật nhất trong ba nguồn tải. Giới hạn: một trường, 4 khóa học, tải đã được khuếch đại.
4. **"Phần học máy ở đâu?"** Ở bộ phát hiện. Nó học "thế nào là bình thường" từ lần chạy khỏe, không cần nhãn lỗi. Bước xếp hạng là công thức có trọng số, không học từ nhãn, vì chỉ có 20 lần chạy lỗi với 4 đáp án: mô hình học có nhãn sẽ dễ học thuộc đáp án.
5. **"16 lần chạy có đủ kết luận không?"** Đủ để thấy khác biệt lớn như với SimpleRCA và BARO. Không đủ để thấy khác biệt nhỏ. Nhóm đã tính trước điều này và viết trong bản đăng ký.
6. **"Sao bỏ thử nghiệm người?"** Không tìm được người tham gia chưa biết testbed trước mốc niêm phong. Đây là giới hạn; E4 chỉ bù một phần.
7. **"Bỏ đồ thị thì engine trượt C3. Vậy đồ thị quan trọng?"** Trên bộ thử này, đồ thị quyết định C3 nhưng không đổi kết quả của ba case kia. Bốn lần trượt cùng một case chưa đủ để kết luận chung.

---

## Tóm tắt

- Từ 17/11 tới 09/12/2026: 95 PR, xong tuần 13 → 22 của plan và task đầu của tuần 23. Gate M3, M4, M5 đạt.
- Có trọn dây chuyền từ tải bán thực và gây lỗi có đáp án tới phát hiện, xếp hạng nghi phạm, bằng chứng và chấm điểm.
- Kết quả thi thật: phát hiện 16/16; engine đúng 16/16, đạt so với SimpleRCA và BARO; chưa đủ bằng chứng để phân biệt với ngưỡng tĩnh, Max anomaly và cách thủ công.
- Giả thuyết chính E3 không đạt và được báo đúng như vậy.
- Còn lại: báo cáo, slide, tập demo, Gate M6, và Gate R điều kiện 5.

## Câu hỏi tự kiểm tra

1. Những mốc nào đã đạt, và mốc nào còn mở?
   <details><summary>Đáp án</summary>Đạt: Gate M3, M4, M5, niêm phong (<code>599f9a0</code>) và 22 lần thi thật. Còn mở: Gate R điều kiện 5 (Bách tự dựng stack và giải thích W1–W7) và Gate M6 (bàn giao, tuần 23).</details>

2. Vì sao số 4/4 của engine trên validation không được coi là kết quả?
   <details><summary>Đáp án</summary>Validation chỉ có 4 lần chạy lỗi và đã được dùng để chọn cấu hình. Kết quả phải đo trên bộ thi chưa dùng để chọn gì, sau khi đã niêm phong: 16/16.</details>

3. Vì sao giả thuyết chính là E3 chứ không phải E2, và nó ra sao?
   <details><summary>Đáp án</summary>Khi dữ liệu đầy đủ, <code>base-manual-auto</code> đã đúng 4/4 ở validation, nên khó mong thấy khác biệt. Chỗ có lý do để kỳ vọng là lúc thiếu trace, vì cách thủ công dựa nhiều vào trace. Kết quả: ở cả hai điều kiện chỉ có 1 lần chạy khác nhau, không đủ bằng chứng để kết luận khác biệt.</details>

4. Hai góp ý giữa kỳ đã được trả lời bằng bằng chứng nào?
   <details><summary>Đáp án</summary>Traffic: phiên học viên thật từ log Moodle, so với phần log giữ kín, 21/22 lần thi đạt tiêu chí v2. AI giúp gì: E2 đạt so với hai phương pháp đã công bố; E3 không đạt; E4 và E8 mô tả số thứ phải mở và chuỗi bằng chứng. Không nói "engine hơn cách thủ công".</details>

5. Kể ba điểm yếu phải nói trước trong buổi báo cáo.
   <details><summary>Đáp án</summary>Chọn trong mục 9, ví dụ: mẫu nhỏ và không độc lập; C3 dựa vào một tín hiệu duy nhất; không có thử nghiệm với người; một phần ngày log trùng dữ liệu phát triển.</details>
