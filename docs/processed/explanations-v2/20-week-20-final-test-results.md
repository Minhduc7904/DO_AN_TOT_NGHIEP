# Tuần 20: đọc kết quả thi thật E1–E5, E8, đo thời gian chạy

> **File này giải thích gì:** kết quả của kỳ thi thật trên 22 run test. Mỗi bằng chứng (E1 đến E5, E8) được trình bày theo cùng một thứ tự: câu hỏi là gì, làm thế nào, ra số gì, đọc số đó ra sao, được nói gì và không được nói gì trước hội đồng. Đây là file nên đọc kỹ nhất trước khi bảo vệ.
>
> **Nguồn gốc (canonical):**
>
> - [Tổng quan tuần 20](../plan/weekly/week-20_2026-12-13_to_2026-12-19/weekly-overview.md) và 6 card trong cùng thư mục
> - Báo cáo kết quả: [`final-test-detection-report-v1`](../architecture/final-test-detection-report-v1.md), [`final-test-rca-report-v1`](../architecture/final-test-rca-report-v1.md), [`final-test-robustness-ablation-report-v1`](../architecture/final-test-robustness-ablation-report-v1.md), [`final-test-runtime-report-v1`](../architecture/final-test-runtime-report-v1.md), [`final-test-case-study-c6-v1`](../architecture/final-test-case-study-c6-v1.md)
> - Bản tổng hợp: [`final-test-findings-v1`](../architecture/final-test-findings-v1.md)
> - Luật đọc kết quả: [`final-test-preregistration-v1`](../architecture/final-test-preregistration-v1.md) mục 2, 3, 6, 7, 8
> - Bằng chứng: [`final-test-v1/`](../../../aiops-platform/training/evaluations/final-test-v1/README.md) (`report/`, `compare/`, `runtime/`, `case-study-c6/`)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái:** số liệu ngày 07/12/2026, cả 6 task đã merge (PR #145 → #150). Soát lại 28/12/2026; phần cơ chế đã cập nhật theo phân tích lỗi của tuần 21.

Đọc trước: [`19`](19-week-19-test-campaign-and-analysis.md) (22 run test được chạy và chấm thế nào), [`17`](17-week-19-freeze-and-preregistration.md) mục 5 (bản đăng ký trước). Khái niệm thống kê ở [`02`](02-basic-concepts.md) mục 8.4 đến 8.8.

---

## 0. Đọc nhanh trong một phút

Tuần 19 đã "cho thi" và "thu bài". Tuần 20 là **chấm và công bố điểm**, theo đúng barem đã niêm phong trước khi thi.

Bộ đề có 22 run test. Trong đó 16 run có lỗi: 4 loại lỗi (C2, C3, C4, C6), mỗi loại chạy 4 lần. 6 run còn lại chạy khỏe, không tiêm lỗi.

| Bằng chứng | Câu hỏi | Kết quả | Được kết luận gì |
| --- | --- | --- | --- |
| E1 | Có phát hiện được sự cố, và có báo nhầm không? | 16/16 run lỗi được phát hiện, 0 báo động giả trên 6 run khỏe, ở cả 4 detector | Chỉ mô tả, không có phép kiểm |
| E2 | Engine chỉ đúng service gốc nhiều hơn các cách khác không? | Engine 16/16; SimpleRCA 7/16; BARO 7/16; ngưỡng tĩnh và Max anomaly 12/16; `base-manual-auto` 16/16 | **Đạt** so với SimpleRCA và BARO. Không đủ bằng chứng so với ngưỡng tĩnh, Max anomaly |
| E3 | Khi thiếu trace, engine có đúng nhiều hơn `base-manual-auto` không? | Giữ 10% trace: 12 so với 11 run đúng. Mất hẳn trace: 11 so với 10 | Không đủ bằng chứng |
| E4 | Mỗi cách tốn bao nhiêu công chẩn đoán? | `base-manual-auto` mở 3–5 artifact; engine trả sẵn 2–5 bằng chứng | Chỉ mô tả |
| E5 | Bỏ từng phần của engine thì có sai nhiều hơn không? | Bỏ graph, hoặc chỉ dùng bằng chứng metric: trượt 4 run C3. Ba biến thể khác không đổi run nào | Không đủ bằng chứng ở cả 5 biến thể |
| E8 | Một ca cụ thể trông thế nào từ đầu tới cuối? | Case C6: `identity` hạng 1, 5 bằng chứng | Chỉ minh họa |

**Ba điều phải nói thẳng trước hội đồng:**

- Engine đúng 16/16, nhưng `base-manual-auto` (script mô phỏng cách người trực lần theo dashboard và trace) cũng đúng 16/16.
- Engine chỉ khác bốn baseline dựa trên điểm bất thường ở case C3. Ở đó nó đúng nhờ một luật mà `base-manual-auto` cũng có.
- C6 dễ hơn vẻ ngoài: một danh sách xếp hạng cố định, không nhìn dữ liệu, cũng đúng cả 4 run C6.

```text
artifact tuần 19 ─► task-01: script sinh bảng, hình ─► task-02 E1 ─► task-03 E2, E4 ─► task-04 E3, E5 ─► task-05 thời gian ─► task-06 case study C6
                     (thử trên dữ liệu dựng tay trước)                                                       (máy rảnh)
```

### 0.1. Cách đọc một phép kiểm trong file này

E2, E3, E5 đều so engine với một phương pháp khác trên cùng 16 run lỗi, và đều dùng cùng một cách tính. Hiểu cách tính này một lần là đọc được mọi bảng phía dưới.

**Bước 1: chỉ nhìn các run mà hai bên cho kết quả khác nhau.** Run mà cả hai cùng đúng, hoặc cùng sai, không cho biết bên nào hơn. Phần còn lại gọi là **cặp bất đồng**, đếm thành hai số:

- **b**: số run engine đúng, bên kia sai;
- **c**: số run engine sai, bên kia đúng.

Ví dụ engine so với SimpleRCA: engine đúng 16, SimpleRCA đúng 7 trong số đó. Vậy b = 9, c = 0.

**Bước 2: hỏi "tung đồng xu có ra được như vậy không?".** Giả sử hai phương pháp thật ra không khác nhau. Khi đó ở mỗi cặp bất đồng, bên nào đúng là chuyện 50/50, như tung đồng xu. **Giá trị p** là xác suất ra kết quả lệch ít nhất như đã thấy, nếu mọi thứ chỉ là tung đồng xu. p càng nhỏ thì lời giải thích "do may rủi" càng khó tin. Phép kiểm này tên là McNemar.

Khi mọi cặp nghiêng về một phía, p = 2 × 0,5ⁿ, với n là số cặp bất đồng. Số 2 đứng trước vì phép kiểm tính cả khả năng nghiêng hẳn về phía ngược lại.

| Số cặp, cùng một phía | p | Ý nghĩa |
| ---: | ---: | --- |
| 1 | 1,0000 | Tung một lần thì chắc chắn ra một mặt nào đó, không nói lên điều gì |
| 4 | 0,1250 | Cứ 8 lần "may rủi" thì có 1 lần ra như vậy |
| 7 | 0,0156 | |
| 9 | 0,0039 | Khoảng 4 lần trong 1.000 |

**Bước 3: phạt vì hỏi nhiều câu cùng lúc.** Mua càng nhiều vé số thì càng dễ trúng một vé. Tương tự, thử nhiều phép kiểm thì dễ có một cái "đạt" nhờ may. Phép hiệu chỉnh **Holm** nhân p lên để bù: p nhỏ nhất nhân với số phép kiểm trong họ, p kế tiếp nhân với số đó trừ 1, cứ thế. Kết quả là **p Holm**. "Họ" là nhóm phép kiểm đã khai trước là sẽ tính chung.

**Bước 4: kết luận.** Một giả thuyết **đạt** khi p Holm < 0,05 **và** b > c. Không đạt thì chỉ được viết đúng một câu: "không đủ bằng chứng để kết luận khác biệt".

Câu đó không có nghĩa là hai bên như nhau. Nó có nghĩa là 16 run này chưa đủ để phân biệt. Giống như cân một hạt gạo bằng cân sức khỏe: kim không nhúc nhích không chứng minh hạt gạo nặng 0 gam.

**Hệ quả quan trọng:** với 16 run, phép kiểm chỉ thấy được khác biệt lớn. Bản đăng ký đã tính trước số cặp bất đồng tối thiểu, tất cả phải cùng chiều, để một họ có thể đạt: họ E3 (2 phép kiểm) cần 7 cặp; họ E2 (4 phép kiểm) và E5 (5 phép kiểm) cần 8 cặp.

**ΔMRR và khoảng trong ngoặc vuông.** Nhiều bảng còn ghi chênh lệch MRR. MRR chấm cả vị trí: xếp đúng ở hạng 1 được 1 điểm, hạng 2 được 1/2, hạng 4 được 1/4, rồi lấy trung bình. Cặp số trong ngoặc vuông là khoảng tin cậy 95%. Khoảng này chỉ để mô tả kèm theo; đạt hay không quyết bằng p Holm.

---

## 1. Task-01: script sinh bảng và hình (PR #145)

**Vấn đề.** Kết quả nằm trong hàng chục file JSON. Chép tay ra báo cáo thì dễ sai, và người đọc có quyền nghi.

**Cách làm.** Viết script đọc JSON đã có rồi đổi cách trình bày thành bảng Markdown và hình SVG. Script không tính thống kê mới, không lấy mẫu lại, không gọi code của pipeline. Nó được viết và thử trên dữ liệu dựng tay (số giả, đúng khuôn) **trước** khi chạy trên kết quả thật, nên bố cục bảng không bị chọn theo kết quả.

Script có ba lệnh:

- `build` sinh bảng và hình;
- `check` dựng lại bảng từ JSON rồi so với bảng đang nằm trong tài liệu (giữa hai marker `<!-- table:… -->`);
- `verify` đọc lại từng ô từ đúng chỗ trong JSON nguồn.

Script dừng thay vì in khi dữ liệu khác điều nó giả định, ví dụ họ Holm khác bản đăng ký, hay b và c khác số đếm lại.

**Phạm vi bảo đảm.** Bảng kết quả E1–E5 và runtime có lệnh kiểm. Số nằm trong câu chữ và vài bảng viết tay (bảng đặt cạnh validation của báo cáo RCA, các bảng của case study) thì không. Mục "Tái lập" của mỗi báo cáo ghi rõ phần nào thuộc loại nào. Script có 68 test, phải chạy tay vì CI chỉ chạy thư mục `tests/` của project.

## 2. Task-02: phát hiện (E1) và độ thực của tải (PR #146)

### 2.1. E1: có phát hiện được sự cố không

**Câu hỏi.** Khi hệ thống có lỗi, detector (bộ phát hiện bất thường) có báo không, báo sau bao lâu? Khi hệ thống khỏe, nó có báo nhầm không?

**Làm thế nào.** Bốn detector đọc cùng một bộ số đo, theo từng cửa sổ 30 giây, bước 15 giây:

- **`fused`**: detector chính của đồ án. Nó chấm mức lệch so với lúc bình thường riêng cho metric, trace và log, rồi lấy trung bình ba điểm (loại nào không có dữ liệu thì bỏ ra khỏi trung bình).
- **Ngưỡng tĩnh `loose`**: cách làm phổ thông, đặt sẵn con số cố định, ví dụ p95 trên 2 giây hoặc tỉ lệ lỗi trên 10%.
- **Robust z**: đo mức lệch so với bình thường, vượt 5 thì báo ([`02`](02-basic-concepts.md) mục 8.2).
- **Isolation Forest**: mô hình học máy không giám sát, học trên các run khỏe ([`02`](02-basic-concepts.md) mục 8.3).

Phân tích chạy sau khi run kết thúc, trên dữ liệu đã lưu. Độ trễ vì vậy tính theo mốc thời gian của dữ liệu, không phải đo trên một hệ thống đang canh trực tiếp.

Cả bốn dùng chung một luật mở sự cố: phải có **4 cửa sổ liên tiếp** vượt ngưỡng thì mới mở một **incident** (một "hồ sơ sự cố").

**Ra số gì.**

| | Kết quả trên 22 run test |
| --- | --- |
| Run lỗi được phát hiện | 16/16, ở cả 4 detector |
| Báo động giả trên 6 run khỏe | 0, ở cả 4 detector, trên 4,29 giờ (gồm 0,5 giờ cao điểm) |
| Độ trễ của `fused` | 62–454 s, trung vị 81,8 s |
| Độ trễ theo case | C2 66–82 s; C6 62–68 s; C4 82–159 s; C3 149–454 s |
| Incident thừa trên run lỗi | 2 ở `fused`, ngưỡng tĩnh, robust z; 4 ở Isolation Forest |

Hai incident thừa chung của các detector là **incident trùng**: ở hai run C3, một đợt lỗi bị tách thành hai hồ sơ, và hồ sơ thứ hai bị tính là thừa. Chúng kéo precision từ 1 xuống 16/18 = 0,889. Chúng **không** tính là báo động giả, vì lúc đó hệ thống đang có lỗi thật. Hai incident còn lại của Isolation Forest thì khác: chúng mở khoảng 3,5 phút **trước** khi lỗi được bật, nên là báo động giả thật (0,157 lần mỗi giờ, tính trên 12,72 giờ không có lỗi).

**Đọc số đó ra sao.**

- *Vì sao độ trễ ít nhất cũng cỡ một phút?* Do luật 4 cửa sổ. Từ đầu cửa sổ thứ nhất tới cuối cửa sổ thứ tư là 75 giây, cộng 10 giây chờ dữ liệu về là 85 giây. Có run ngắn hơn 85 giây vì cửa sổ đầu tiên bắt đầu trước khi lỗi bật và đã chứa vài giây lỗi.
- *Vì sao C3 chậm nhất?* C3 làm chậm dịch vụ AI bên ngoài. Triệu chứng chỉ có khi có người gửi yêu cầu AI, mà yêu cầu AI đầu tiên có run tới giây 320 mới đến (file [`21`](21-week-21-error-analysis-and-freeze.md) mục 2).
- *Vì sao không so được `fused` với ngưỡng tĩnh?* Vì cả hai đều có 0 báo động giả trên run khỏe. Bản đăng ký kỳ vọng `fused` báo nhầm ít hơn ở cao điểm; không ai báo nhầm thì không có gì để so. Khác biệt duy nhất đo được là độ trễ ở 7/16 run, chênh 15–120 giây.
- *Khoảng tin cậy [0; 0] nghĩa là gì?* Bootstrap lấy lại mẫu từ 6 run đều bằng 0 thì luôn ra 0. Khoảng này **suy biến**: nó không nói rằng tỉ lệ báo nhầm thật bằng 0, chỉ nói rằng 4,29 giờ quan sát chưa thấy lần nào.

**Được nói:** "Trên 16 run lỗi của bốn case này, cả bốn detector đều phát hiện được; trên 4,29 giờ chạy khỏe không có báo động giả nào."

**Không được nói:** "`fused` tốt hơn ngưỡng tĩnh"; "detector học máy giảm báo động giả"; "hệ thống không bao giờ báo nhầm". E1 không có phép kiểm, và số liệu không phân biệt được các detector ở báo động giả.

### 2.2. Tải học viên có giống thật không

**Câu hỏi.** Traffic học viên chạy trong 22 run test có giống log Moodle thật không, theo tiêu chí đã đăng ký trước?

**Ra số gì.** Theo bộ tiêu chí cũ v1: 0/22 run đạt. Theo bộ v2, đăng ký ngày 19/11/2026: 21/22 run đạt, gồm cả 6 run khỏe.

**Đọc số đó ra sao.** Phải báo cả hai con số. v1 dùng ngưỡng cố định, và chính log thật cũng không qua được ngưỡng đó: so 60 ngày đầu với 31 ngày cuối của log, trung vị thời lượng phiên đã lệch 37%. v2 hỏi lại câu khác: tải của mình có lệch nhiều hơn mức hai nhóm ngày thật thường lệch nhau không. v2 được nghĩ ra sau khi thấy v1 trượt, nhưng đăng ký trước khi chạy các run này; chi tiết ở [`12`](12-week-13-15-semi-real-workload.md). Run trượt v2 là `test-c2-healthy-spike-r5`: chính lỗi C2 đúng lúc cao điểm làm 1.734/3.747 phiên (46%) dừng sớm, nên hình dạng phiên bị méo.

**Được nói:** "Traffic học viên đạt tiêu chí v2 ở 21/22 run test." Kết luận này chỉ cho **traffic học viên**; giảng viên, admin và job là mô phỏng.

**Không được nói:** "Hệ thống chạy với người dùng thật", hay chỉ nêu v2 mà giấu v1.

## 3. Task-03: khoanh vùng nguyên nhân (E2), chi phí (E4), độ ổn định (PR #147)

### 3.1. E2: engine có chỉ đúng service gốc không

**Câu hỏi.** Khi có đủ metric, trace và log, engine có xếp đúng service gây lỗi ở **hạng 1** nhiều hơn các phương pháp khác không?

**Làm thế nào.** Mọi phương pháp nhận cùng incident của detector `fused`, trên cùng 16 run lỗi, và xếp hạng cùng 10 service ứng viên. Đáp án là service bị tiêm lỗi. Đúng hạng 1 được tính là một run đúng (**Top-1**). Các phương pháp:

| Phương pháp | Cách nghĩ, bằng lời thường |
| --- | --- |
| **RCA engine** | Cộng điểm năm tiêu chí A, T, P, E, V: lệch mạnh, lệch sớm, giải thích được lỗi lan sang nơi khác, có bằng chứng ở lời gọi tới nó, nhiều loại dữ liệu cùng chỉ về nó |
| `base-manual-auto` | Script mô phỏng người trực: xem 2 ô dashboard, rồi mở từng trace lỗi hoặc chậm và lần theo nó, tới khi 3 trace cùng chỉ về một service |
| Ngưỡng tĩnh | Service nào vượt nhiều ngưỡng cố định nhất thì đứng đầu |
| Max anomaly / Earliest anomaly | Service lệch mạnh nhất / lệch sớm nhất |
| Graph-aware simple | Như Max anomaly, cộng thêm điểm lan truyền qua đồ thị gọi |
| SimpleRCA, BARO | Hai phương pháp lấy từ bài báo: đếm cảnh báo theo service; so chuỗi metric trước và sau lúc sự cố bắt đầu, metric nào lệch mạnh nhất thì service đó đứng đầu |
| Xếp hạng hằng / random | Hai mốc không nhìn dữ liệu: một danh sách cố định / xếp ngẫu nhiên |

Bốn phương pháp ngưỡng tĩnh, Max, Earliest, Graph-aware simple được gọi chung là **bốn baseline điểm bất thường**.

**Ra số gì.**

| Phương pháp | Đúng hạng 1 | MRR | Trượt ở đâu |
| --- | ---: | ---: | --- |
| RCA engine | 16/16 | 1,000 | |
| `base-manual-auto` | 16/16 | 1,000 | |
| Max anomaly | 12/16 | 0,844 | 4 run C3 |
| Graph-aware simple | 12/16 | 0,833 | 4 run C3 |
| Ngưỡng tĩnh | 12/16 | 0,775 | 4 run C3 |
| Earliest anomaly | 12/16 | 0,775 | 4 run C3 |
| BARO | 7/16 | 0,571 | 2 run C3, 3 run C4, 4 run C6 |
| SimpleRCA | 7/16 | 0,558 | 3 run C3, 2 run C4, 4 run C6 |
| Xếp hạng hằng | 4/16 | 0,486 | Chỉ đúng C6 |
| Random | 0/16 | 0,228 | |

Ở cả 4 run C3, bốn baseline điểm bất thường xếp `ai-worker` thay vì `ai`. `ai-worker` là nơi **nhìn thấy** sự chậm vì nó gọi nhà cung cấp AI; `ai` mới là service sở hữu phần phụ thuộc bị hỏng.

Bốn so sánh đã đăng ký (họ `e2-main`, 4 phép kiểm):

| Engine so với | b | c | p | p Holm | Chênh MRR [CI 95%] | Kết luận |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| SimpleRCA | 9 | 0 | 0,0039 | **0,0156** | +0,442 [+0,288; +0,563] | Đạt |
| BARO | 9 | 0 | 0,0039 | **0,0156** | +0,429 [+0,305; +0,545] | Đạt |
| Ngưỡng tĩnh | 4 | 0 | 0,1250 | 0,2500 | +0,225 [+0,225; +0,225] | Không đủ bằng chứng |
| Max anomaly | 4 | 0 | 0,1250 | 0,2500 | +0,156 [+0,135; +0,167] | Không đủ bằng chứng |

**Đọc số đó ra sao.**

- **Tính lại p Holm = 0,0156 bằng tay.** Có 9 cặp, tất cả nghiêng về engine: p = 2 × 0,5⁹ = 0,0039. Họ có 4 phép kiểm nên p nhỏ nhất nhân 4: 0,0039 × 4 = 0,0156. Số này nhỏ hơn 0,05 và b > c, nên đạt.
- **p Holm = 0,2500 đến từ đâu.** Hai p nhỏ đã chiếm hệ số 4 và 3. Phép kiểm thứ ba nhân 2: 0,1250 × 2 = 0,2500.
- **Vì sao hơn 4 run mà vẫn không đạt?** 4 cặp thì p đã là 0,1250, lớn hơn 0,05 ngay cả khi chưa phạt. Họ này cần ít nhất 8 cặp. Bốn baseline kia chỉ sai ở C3, mà C3 chỉ có 4 run, nên tối đa cũng chỉ có 4 cặp. Bản đăng ký đã ghi trước khả năng này.
- **Vì sao khoảng [+0,225; +0,225] lại là một điểm?** Ở cả 4 run C3, ngưỡng tĩnh xếp `ai` đúng hạng 10, còn các case khác luôn hạng 1. Lấy lại mẫu trong từng case thì lần nào cũng ra cùng một số. Đây là khoảng suy biến, không phải độ chính xác tuyệt đối.
- **MRR = 0,844 của Max anomaly đọc thế nào?** 12 run đúng hạng 1 được 12 điểm. Bốn run C3 xếp `ai` ở hạng 3, 3, 2, 3, được 1/3 + 1/3 + 1/2 + 1/3 = 1,5 điểm. Tổng (12 + 1,5)/16 = 0,844.

**So với `base-manual-auto` (chỉ mô tả).** b = c = 0: cả hai đúng 16/16, không có run nào bất đồng, nên không có dữ liệu để phân biệt. So sánh này được để ngoài họ kiểm định **từ trước khi thi**, vì ở validation và demo cả hai đều đã đúng 4/4. Giả thuyết có hướng với `base-manual-auto` được đặt ở E3.

**Được nói:** "Trên 16 run test, engine đúng Top-1 nhiều hơn SimpleRCA và BARO, đạt ý nghĩa thống kê theo phép kiểm đăng ký trước (p Holm 0,0156)." "So với ngưỡng tĩnh và Max anomaly, không đủ bằng chứng để kết luận khác biệt; khác biệt quan sát được nằm trọn ở case C3." "Engine và `base-manual-auto` cùng đúng 16/16."

**Không được nói:** "Engine tốt hơn mọi baseline"; "engine ngang (hoặc tương đương) làm thủ công"; "engine chính xác 100%" mà không kèm mẫu số và bốn case.

### 3.2. E4: chẩn đoán tốn bao nhiêu công

**Câu hỏi.** Để tới được kết luận, cách thủ công phải mở bao nhiêu thứ? Engine đưa sẵn bao nhiêu bằng chứng?

**Làm thế nào.** Với `base-manual-auto`, đếm số **artifact** phải mở, tức mỗi truy vấn dashboard hoặc mỗi trace là một. Với engine, đếm số bằng chứng đi kèm ứng viên hạng 1.

**Ra số gì.**

- `base-manual-auto` mở 3–5 artifact: luôn 2 truy vấn dashboard, thêm 1–3 trace, không mở log. Kết luận đúng có từ artifact thứ 3 ở cả 16 run, tức từ trace đầu tiên.
- Engine trả sẵn 5 bằng chứng ở mọi run C2, C4, C6. Ở C3 chỉ có 2–3, vì chỉ một service nhìn thấy triệu chứng.
- Thời gian **máy** cho mỗi incident, đo lại trên máy rảnh (mục 5): engine trung vị 1,20 giây, `base-manual-auto` 0,34 giây.

**Đọc số đó ra sao.** Hai con số đếm hai thứ khác nhau: một bên là thứ phải mở, một bên là bằng chứng đi kèm kết luận. Vì vậy không trừ hay chia cho nhau được. Thời gian máy cũng không phải thời gian người: `base-manual-auto` là script, không có phần đọc và suy nghĩ của người trực. Đồ án không đo người thật (E7 không làm).

**Được nói:** "Quy trình thủ công mô phỏng phải mở 3–5 artifact; engine trả kết luận kèm 2–5 bằng chứng đã gắn sẵn."

**Không được nói:** "Engine nhanh hơn người X lần", "engine giảm X% công sức".

### 3.3. Độ ổn định giữa các lần lặp

Engine, `base-manual-auto` và bốn baseline điểm bất thường cho cùng kết quả ở cả bốn lần lặp của mỗi case. SimpleRCA và BARO thì đổi:

- ở C3, cả hai lúc đúng lúc sai giữa các run chỉ khác **seed** (số khởi tạo ngẫu nhiên của tải);
- ở C4, SimpleRCA cũng vậy; BARO chỉ đúng ở lần lặp 5, là lần chạy lúc cao điểm.

Đây là mô tả, không có phép kiểm.

## 4. Task-04: chịu thiếu dữ liệu (E3) và bỏ từng phần của engine (E5) (PR #148)

### 4.1. E3: khi mất bớt dữ liệu thì sao

**Câu hỏi.** Hệ thống thật hiếm khi thu đủ dữ liệu. Khi chỉ còn 10% trace, hoặc mất hẳn trace, engine có đúng nhiều hơn `base-manual-auto` không? Đây là **giả thuyết chính** của đồ án: `base-manual-auto` sống nhờ trace, còn engine có thêm metric, log và đồ thị, nên kỳ vọng engine chịu được tốt hơn.

**Làm thế nào.** Không chạy lại hệ thống. Lấy đúng dữ liệu của 16 run đã có, xóa bớt một phần, rồi cho chạy lại từ bước phát hiện. Sáu cách xóa:

| Tên | Xóa gì |
| --- | --- |
| `keep50`, `keep10` | Chỉ giữ 50%, 10% số trace |
| `log-no-trace-id` | Log mất mã nối sang trace |
| `drop-m`, `drop-t`, `drop-l` | Mất hẳn metric, trace, log |

Hai điều kiện `keep10` và `drop-t` có phép kiểm. Bốn điều kiện còn lại chỉ mô tả.

**Ra số gì.** Hai giả thuyết đăng ký (họ `e3-engine-vs-manual`, 2 phép kiểm):

| Điều kiện | Engine đúng | `base-manual-auto` đúng | b | c | p Holm | Chênh MRR [CI 95%] |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `keep10` | 12/16 | 11/16 | 1 | 0 | 1,0000 | +0,094 [+0,062; +0,156] |
| `drop-t` | 11/16 | 10/16 | 1 | 0 | 1,0000 | +0,094 [+0,062; +0,156] |

**Đọc số đó ra sao: engine đúng thêm một run, sao vẫn "không đạt"?**

Vì chỉ có **một** run mà hai bên bất đồng. Một cặp bất đồng giống tung đồng xu đúng một lần: ra mặt nào cũng không chứng minh được đồng xu lệch. Tính ra p = 2 × 0,5¹ = 1. Muốn đạt, engine phải thắng ở ít nhất 7 run mà không thua run nào.

Phần đáng nói hơn là **15 run kia**. Ở `keep10`, cả hai cùng đúng 11 run và cùng trượt 4 run. Ở `drop-t`, cùng đúng 10 và cùng trượt 5. Mất trace thì hai cách gần như trượt cùng một chỗ, chủ yếu ở C3. Điều này ngược với hình dung ban đầu rằng engine sẽ còn chỗ dựa khác khi thiếu trace.

Hai run bất đồng cũng không phải bằng chứng cho độ bền. Phân tích tuần 21 cho thấy run ở `keep10` được giữ nhờ một tín hiệu nhỏ không thuộc lỗi, còn run ở `drop-t` là do cách `base-manual-auto` chọn ô dashboard (file [`21`](21-week-21-error-analysis-and-freeze.md) mục 2, 3).

*Khoảng tin cậy của ΔMRR không chứa số 0, sao không gọi là khác biệt?* Vì phép kiểm quyết định đã chốt trước là McNemar trên Top-1; ΔMRR chỉ là số kèm theo. Chênh lệch này chủ yếu do khi cả hai cùng trượt C3, engine xếp `ai` ở hạng 2 còn `base-manual-auto` ở hạng 4. Được mô tả điều đó, không được đổi nó thành kết luận.

**Phần mô tả: engine đúng bao nhiêu ở từng điều kiện** (đủ dữ liệu là 16/16):

| | `keep50` | `keep10` | `log-no-trace-id` | `drop-m` | `drop-t` | `drop-l` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Engine | 16 | 12 | 16 | 3 | 11 | 15 |
| `base-manual-auto` | 15 | 11 | 16 | 5 | 10 | 15 |

- **Mất metric (`drop-m`) hại nhất.** Phần lớn không phải lỗi của bước khoanh vùng: detector chỉ còn mở incident ở 5/16 run, vì mọi tín hiệu độ trễ đều nằm trong metric. Không có incident thì mọi phương pháp đều bị tính là trượt. Ở đây engine còn đúng ít hơn `base-manual-auto` 2 run C6, và phải nói ra điều này.
- **Mất log (`drop-l`) chỉ mất một run C4**, cũng là run detector không mở được incident khớp với lỗi.

**Được nói:** "Khi giữ 10% trace hoặc mất trace, không đủ bằng chứng để kết luận engine khác `base-manual-auto`. Cả hai cùng giảm và cùng trượt chủ yếu ở C3."

**Không được nói:** "Engine bền hơn khi thiếu dữ liệu"; "engine chịu mất trace tốt hơn một chút"; "mất metric làm giảm có ý nghĩa thống kê" (điều kiện đó chỉ mô tả).

### 4.2. E5: bỏ từng phần của engine

**Câu hỏi.** Mỗi thành phần của engine có đóng góp không? Cách hỏi này gọi là **ablation**: tháo một bộ phận ra rồi xem có hỏng không.

**Làm thế nào.** Giữ nguyên dữ liệu đầy đủ, chỉ tắt một phần của engine (hoặc thay detector), rồi so với bản đầy đủ. Ở đây b là số run bản đầy đủ đúng mà bản bị tháo sai.

**Ra số gì.** Họ `e5-ablation`, 5 phép kiểm:

| Biến thể | Tháo gì | Đúng | b | c | p Holm |
| --- | --- | ---: | ---: | ---: | ---: |
| `e5-no-graph` | Đồ thị phụ thuộc (P = 0) | 12/16 | 4 | 0 | 0,6250 |
| `e5-evidence-m` | Bằng chứng trace và log, chỉ giữ metric | 12/16 | 4 | 0 | 0,6250 |
| `e5-evidence-mt` | Bằng chứng log | 16/16 | 0 | 0 | 1,0000 |
| `e5-no-temporal` | Tiêu chí "lệch sớm" (T = 0) | 16/16 | 0 | 0 | 1,0000 |
| `e5-detector-robust-z` | Thay `fused` bằng robust z | 16/16 | 0 | 0 | 1,0000 |

**Đọc số đó ra sao.**

- p Holm = 0,6250 là 0,1250 (4 cặp) nhân 5 phép kiểm. Như E2, chỉ 4 run C3 thay đổi, dưới mức tối thiểu 8 cặp.
- Cả 4 run trượt của hai biến thể đầu đều là C3, và cùng một nguyên nhân. Ở C3, `ai` chỉ hơn `ai-worker` từ 0,107 đến 0,146 điểm, trong khi riêng thành phần P (đồ thị) đã góp 0,16 điểm cho `ai`. Tắt đồ thị thì mất P. Chỉ dùng bằng chứng metric thì engine cũng không được dùng P nữa, vì mũi tên đồ thị dựng từ trace. File [`21`](21-week-21-error-analysis-and-freeze.md) mục 2 tính từng con số.
- Ba biến thể không đổi gì **không** có nghĩa là log, thời gian hay `fused` vô ích. Nó chỉ nói rằng trên 16 run này, tháo chúng ra không đổi hạng 1.

**Được nói:** "Tắt đồ thị làm engine trượt cả 4 run C3 và không đổi ở C2, C4, C6; không đủ bằng chứng để kết luận khác biệt trên toàn bộ 16 run."

**Không được nói:** "Ablation chứng minh đồ thị là cần thiết"; "log không có tác dụng".

### 4.3. Phần chạy bù

Bản đăng ký yêu cầu báo b, c và khoảng tin cậy ở cả 4 điều kiện E3 mô tả, nhưng script đã niêm phong quên gọi lệnh so sánh cho chúng. Task-04 chạy bù đúng lệnh `compare-rca` đã niêm phong trên kết quả có sẵn, không đổi tập run hay cấu hình, và ghi đây là **sai lệch so với thủ tục**. Giá trị p in ra chỉ là mô tả.

### 4.4. Trả lời RQ1–RQ4

RQ là câu hỏi nghiên cứu. Cả bốn đều được trả lời "không đủ bằng chứng để kết luận khác biệt":

| Câu hỏi | Lấy từ | Phần mô tả được phép kèm |
| --- | --- | --- |
| RQ1: thêm loại dữ liệu có giúp không? | `e5-evidence-m`, `e5-evidence-mt` | Chỉ còn bằng chứng metric thì trượt 4 run C3; bỏ log không đổi run nào |
| RQ2: đồ thị phụ thuộc có giúp không? | `e5-no-graph` | Tắt thì trượt 4 run C3 |
| RQ3: thông tin thời gian có giúp không? | `e5-no-temporal` | Không đổi run nào |
| RQ4: engine có bền hơn khi thiếu dữ liệu không? | E3 | Mỗi điều kiện chênh đúng một run |

## 5. Task-05: thời gian chạy và trade-off RQ5 (PR #149)

**Câu hỏi.** Mỗi phương pháp tốn bao nhiêu thời gian máy, đọc bao nhiêu loại dữ liệu, và trả ra những gì? Đây là RQ5, chỉ mô tả.

**Vì sao phải đo lại.** Thời gian ghi trong kết quả tuần 19 đo lúc máy đang chạy việc khác. Task-05 chạy lại đúng lệnh phân tích của code đã niêm phong trên 22 run, khi máy không chạy container nào.

**Làm thế nào.** Luật đo được ghi vào card trước lần đo đầu tiên: một lần khởi động, rồi 3 vòng × 22 run theo thứ tự xoay, chỉ đo khi máy rảnh. Mỗi lần đo kiểm hai điều: dữ liệu đầu vào khớp sha256 đã ghi, và kết quả ra trùng bản đã niêm phong. Cả 67 lần đều đạt.

| Phần việc | Thời gian trung vị |
| --- | --- |
| Toàn bộ lệnh phân tích một run | 55,7 s, dùng khoảng 3,0 GiB RAM |
| Kiểm chất lượng dữ liệu / trích số đo theo cửa sổ | 21,2 s / 15,1 s |
| Detector / gom incident | 0,70 s / 0,06 s |
| Khoanh vùng, mỗi run | BARO 14,8 s; engine 1,29 s; Graph-aware simple 1,09 s; `base-manual-auto` 0,35 s; các cách còn lại dưới 0,3 s |

Phần nặng nằm ở kiểm chất lượng và trích số đo, không ở RCA. Trước đó còn phải lấy telemetry ra khỏi hệ thống; ở campaign bước này có trung vị 799 giây mỗi run.

**Trade-off, bằng lời.** Engine và `base-manual-auto` cùng đúng 16/16. Engine đọc nhiều loại dữ liệu nhất, và là phương pháp duy nhất trả ra cơ chế lỗi và điểm từng thành phần. `base-manual-auto` là phương pháp duy nhất ghi nhật ký thao tác. Không phương pháp nào học riêng trên dữ liệu train ở bước khoanh vùng. Đồ án chỉ đếm các trường giải thích **có mặt**, không chấm chất lượng lời giải thích.

**Giới hạn.**

- Máy dùng chung, swap gần đầy; toàn lệnh lệch trung vị 1,5% giữa 3 vòng.
- 1,20 s của engine và 0,34 s của `base-manual-auto` (E4) đo hai phạm vi đọc file khác nhau, nên chỉ tham khảo.
- Không đo thời gian của robust z và Isolation Forest. Chỉ 3 phương pháp ghi thời gian theo từng incident.

**Một lỗi thật do review bắt được.** Bảng E4 từng ra rỗng vì một vòng lặp đặt nhầm chỗ, mà lệnh `check` vẫn báo khớp, vì nó so tài liệu với bảng do chính đoạn code lỗi sinh ra. Sau đó script được thêm bước tự dừng khi thiếu dữ liệu.

## 6. Task-06: case study C6 (E8) (PR #150)

**Câu hỏi.** Với một sự cố cụ thể, chuỗi suy luận của engine trông thế nào, đặt cạnh đường lần thủ công? Case study minh họa bằng một run, không chứng minh.

**Làm thế nào.** Run được chọn **trước** khi thi: `test-c6-normal-mixed-r2`, run C6 đầu tiên. Lỗi: `identity` (service đăng nhập và cấp token) bị đóng băng 300 giây.

**Ra số gì.**

- **Phát hiện:** `fused` mở incident sau 67,4 giây.
- **Engine:** `identity` hạng 1 với điểm 1,000, vì cả năm thành phần đều bằng 1. Hạng 2 là `ai-worker`, 0,590. Cơ chế trả ra là `dependency_unavailable`, khớp loại lỗi. Năm bằng chứng kèm theo:
  - `identity` ngừng gửi telemetry;
  - 155 span lỗi khi `gateway` gọi `identity`;
  - 155 dòng log `dependency.failure`;
  - độ trễ p95 của lời gọi đó tăng vọt;
  - 115 span lỗi khi `gateway` xin token dịch vụ.
- **`base-manual-auto`:** 2 truy vấn dashboard rồi 3 trace; cả 3 trace chỉ về `identity`, nên đúng từ artifact thứ 3.
- **Khi thiếu dữ liệu:** ở `keep10` và `drop-t` cả hai vẫn đúng. Ở `drop-t` engine mất đồ thị nên P = 0, điểm còn 0,3 + 0,2 + 0,2 + 0,1 × 0,667 = 0,767.

**Đọc số đó ra sao.**

- *P = 1 hay P = 0?* P chấm việc ứng viên có giải thích được lỗi lan sang nơi khác không. Bản đăng ký cảnh báo P ở C6 có thể bằng 0. Ở run này P = 1, vì có hai triệu chứng không chỉ thẳng về `identity`: một cửa sổ của chính `gateway`, và lỗi xin token của `ai-worker`. Triệu chứng đầu được giải thích qua lời gọi trực tiếp (mũi tên **sync**), nằm đúng mép của khoảng lệch cho phép 15 giây. Triệu chứng sau được giải thích qua việc xin token (mũi tên **auth**), có khoảng lệch cho phép rộng hơn là 90 giây. Trên bốn run C6 của test, P = 1 ở ba run và 0 ở một run; cả bốn vẫn đúng hạng 1.
- *Nhận định "P mong manh" trước khi thi có đúng không?* Bản đăng ký viết P = 1 ở validation mong manh vì nằm đúng mép 15 giây. Case study nghi điều đó không đứng vững, vì đường auth 90 giây cũng cho cùng giá trị. Tuần 21 chạy lại có đo và xác nhận nghi ngờ này (file [`21`](21-week-21-error-analysis-and-freeze.md) mục 3).

**Được nói:** "Ở C6, engine trả về service gốc kèm cơ chế, năm bằng chứng từ cả ba loại dữ liệu và đường lan truyền."

**Không được nói:** "C6 chứng minh engine giỏi hơn". Danh sách xếp hạng cố định cũng đúng cả 4 run C6, và bốn baseline điểm bất thường cũng vậy. Giá trị của case study nằm ở chuỗi bằng chứng, không ở chuyện đúng hay sai.

---

## 7. Khác gì so với kế hoạch

| Kế hoạch | Thực tế | Vì sao |
| --- | --- | --- |
| Chỉ đọc kết quả, không chạy lại gì | Ba ngoại lệ: chạy bù `compare-rca` cho 4 điều kiện E3; chạy lại `analyze` để đo thời gian; case study dựng lại luật gán cửa sổ trong `windows.py` | Script niêm phong quên một lệnh; thời gian tuần 19 đo lúc máy bận; engine không ghi bảng cửa sổ |
| Thời gian E4 lấy từ kết quả tuần 19 | Lấy từ lần đo trên máy rảnh | Số cũ không đại diện |
| Tiêu chí hai cột định tính của RQ5 chốt trước khi biết E2 | Chốt sau khi đã thấy E2 | Task-03 merge trước. Tiêu chí chỉ dựa vào cấu hình và trường có trong output, để giảm khả năng chọn theo kết quả |
| Luật đo ghi "gồm khởi động Python" và "`T_base` không gồm đọc file" | Cả hai nhãn sai, đã sửa | Đọc lại code: các bước chạy trong cùng tiến trình, và cả hai phương pháp có đọc file trong khoảng đo |
| P của C6 có thể bằng 0; P = 1 ở validation mong manh | Run case study có P = 1; phần "mong manh vì mép 15 giây" không đứng vững | Còn đường auth với khoảng lệch 90 giây |
| Ngày log của test tách khỏi dữ liệu phát triển | 13 run trùng 2/4 ngày log với kế hoạch pilot; 7 run cao điểm trùng 1/4 ngày (ngày 40) | Phát hiện sau khi đã có output (tuần 19); nêu trong các báo cáo |

## 8. Bộ bằng chứng E1–E8 sau tuần 20

| | Trạng thái |
| --- | --- |
| E1 | Đã báo cáo, mô tả: 4 detector 16/16, 0 báo động giả trên run khỏe |
| E2 | Đã báo cáo: đạt với SimpleRCA, BARO; không đủ bằng chứng với ngưỡng tĩnh, Max anomaly |
| E3 | Đã báo cáo: không đủ bằng chứng ở cả hai giả thuyết; mô tả 6 điều kiện |
| E4 | Đã báo cáo, mô tả: số artifact, số bằng chứng, thời gian máy |
| E5 | Đã báo cáo: không biến thể nào đạt |
| E6 | Không làm. Đây là hạng mục Target (đối chứng trên bộ dữ liệu công khai RCAEval); ngày 09/12/2026 chốt dừng ở MVP |
| E7 | Không áp dụng (thử nghiệm với người, ra khỏi kế hoạch từ 19/11/2026) |
| E8 | Đã viết case study C6 trên run chọn trước |

Phân tích vì sao đúng, vì sao trượt ở file [`21`](21-week-21-error-analysis-and-freeze.md).

---

## Tóm tắt

- Phép kiểm chỉ dùng các run hai bên bất đồng. 9 cặp cùng chiều thì đạt; 4 cặp hoặc 1 cặp thì không, dù engine đúng nhiều hơn về số đếm.
- E1: cả 4 detector phát hiện 16/16 run lỗi, 0 báo động giả trên 4,29 giờ khỏe. Số liệu không phân biệt được các detector ở báo động giả.
- E2: engine 16/16. Đạt so với SimpleRCA và BARO. Không đủ bằng chứng so với ngưỡng tĩnh và Max anomaly, vì chỉ khác ở 4 run C3. `base-manual-auto` cũng 16/16.
- E3: giả thuyết chính không đạt. Mỗi điều kiện chỉ có một run bất đồng; hai cách trượt gần như cùng chỗ.
- E5: tắt đồ thị hoặc chỉ dùng bằng chứng metric làm trượt C3, không đủ bằng chứng trên toàn bộ.
- E4, E8 chỉ mô tả: `base-manual-auto` mở 3–5 artifact; engine trả sẵn 2–5 bằng chứng kèm cơ chế và đường lan truyền.
- Câu duy nhất được dùng khi không đạt: "không đủ bằng chứng để kết luận khác biệt". Không viết "ngang", "tương đương" hay "tốt hơn".

## Câu hỏi tự kiểm tra

1. E2 "không đủ bằng chứng" so với ngưỡng tĩnh dù engine đúng 16/16 còn ngưỡng tĩnh đúng 12/16. Vì sao?
   <details><summary>Đáp án</summary>Phép kiểm McNemar chỉ dùng các run mà hai bên bất đồng. Ở đây có 4 run (cả 4 là C3), nên p = 2 × 0,5⁴ = 0,1250, đã lớn hơn 0,05 trước khi phạt Holm. Họ 4 phép kiểm cần ít nhất 8 cặp cùng chiều. Theo luật đăng ký, chỉ được viết "không đủ bằng chứng để kết luận khác biệt".</details>

2. Engine và `base-manual-auto` cùng 16/16. Có được viết "hai cách ngang nhau" không?
   <details><summary>Đáp án</summary>Không. b = c = 0 nghĩa là không có run nào để phân biệt, không phải bằng chứng hai cách như nhau. Được viết "cả hai đúng 16/16 trên bốn case này". Bản đăng ký cấm viết "ngang" hay "tương đương".</details>

3. Vì sao thời gian E4 không lấy từ kết quả tuần 19?
   <details><summary>Đáp án</summary>Lúc đó máy đang chạy việc khác, có lúc hai việc chồng nhau. Task-05 chạy lại đúng lệnh phân tích của code niêm phong trên máy rảnh, kiểm output trùng bản cũ, rồi mới lấy thời gian. Đây là sai lệch về nguồn số đo, đã ghi.</details>

4. Task-04 chạy thêm `compare-rca` sau niêm phong. Vì sao không phải "sửa sau khi xem kết quả"?
   <details><summary>Đáp án</summary>Bản đăng ký đã yêu cầu báo b, c và khoảng tin cậy ở 4 điều kiện đó; chỉ có script quên gọi lệnh. Task-04 chạy đúng lệnh đã niêm phong trên kết quả có sẵn, không đổi tập run, phương pháp hay cấu hình, ghi là sai lệch, và coi p in ra chỉ là mô tả.</details>

5. Tắt đồ thị làm cả 4 run C3 trượt. Vì sao chưa được kết luận "đồ thị là cần thiết"?
   <details><summary>Đáp án</summary>Giả thuyết E5 không đạt (b = 4, p Holm 0,6250), nên trên toàn bộ 16 run chưa đủ bằng chứng. Khác biệt chỉ nằm ở một case, và case đó chỉ có một tín hiệu. Phần cơ chế thì giải thích được: ở C3 thành phần P giữ <code>ai</code> trên <code>ai-worker</code> (file 21 mục 2). Cơ chế quan sát được trên đúng các run đó là phân tích khám phá, không thay kết luận đăng ký.</details>

6. Mốc xếp hạng hằng đúng cả 4 run C6. Điều đó nói gì về case study C6?
   <details><summary>Đáp án</summary>Danh sách cố định đã đặt <code>identity</code> ở đầu, nên đúng hạng 1 ở C6 tự nó không chứng tỏ phương pháp dùng dữ liệu quan sát. Giá trị của case study nằm ở chuỗi bằng chứng, cơ chế và đường lan truyền mà engine trả ra.</details>

7. Bảng E4 của task-05 từng ra rỗng mà lệnh `check` vẫn báo khớp. Vì sao, và đã sửa thế nào?
   <details><summary>Đáp án</summary><code>check</code> so bảng trong tài liệu với bảng do chính script sinh ra, nên khi script sai thì cả hai cùng sai. Review độc lập tính lại từ số đo thô và phát hiện. Đã sửa vòng lặp, và thêm bước script tự dừng khi số lượng dữ liệu khác với số ghi trong chú thích bảng.</details>

8. Hội đồng hỏi: "E3 là giả thuyết chính mà không đạt. Vậy đề tài thất bại?"
   <details><summary>Đáp án</summary>Giả thuyết chính không được xác nhận, và nhóm báo đúng như vậy. Giả thuyết, phép kiểm và mức tối thiểu 7 cặp đều chốt trước khi thi, nên không đổi sau khi xem số. Kết quả vẫn cho thông tin: khi thiếu trace, engine và cách thủ công trượt gần như ở cùng các run, chủ yếu ở C3, vì cả hai đều cần trace để quy triệu chứng về đúng chủ. Kết quả đạt của đồ án nằm ở E2, so với SimpleRCA và BARO.</details>

9. Hội đồng hỏi: "0 báo động giả, vậy tỉ lệ báo nhầm của hệ thống bằng 0?"
   <details><summary>Đáp án</summary>Không. Chỉ quan sát được 0 lần trong 4,29 giờ, trên 6 run khỏe, trong đó 3 run cao điểm dùng chung một kế hoạch tải. Khoảng tin cậy [0; 0] là suy biến, vì lấy lại mẫu từ toàn số 0 thì luôn ra 0. Ngoài ra Isolation Forest có 2 incident mở trước khi lỗi bật ở hai run lỗi.</details>
