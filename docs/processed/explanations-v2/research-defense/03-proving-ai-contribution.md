# AI/RCA đóng góp gì: đã đo thế nào, ra sao, và được nói tới đâu

> **File này giải thích gì:** trả lời câu hỏi của giảng viên "truy vết thủ công vẫn tìm ra, vậy AI giúp gì?". File đi từ điều các bài báo nói, tới tám bằng chứng E1–E8 của đồ án, tới kết quả thật trên 22 run test. Phần quan trọng nhất là mục 2: lập luận nào đứng được trên số liệu, lập luận nào phải bỏ.
>
> **Nguồn gốc (canonical):** kết quả ở [`final-test-findings-v1`](../../architecture/final-test-findings-v1.md); cách chấm ở [`final-test-preregistration-v1`](../../architecture/final-test-preregistration-v1.md); quyết định ở [ADR-007](../../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md) mục 3–5 và [ADR-006](../../adr/adr-006-trim-project-scope-v1.md) mục 2–3; tài liệu ngoài ở [references.md](references.md). Giải thích từng con số: [`../20`](../20-week-20-final-test-results.md) và [`../21`](../21-week-21-error-analysis-and-freeze.md).
>
> **Trạng thái:** thiết kế phép đo ngày 17/11/2026; kết quả ngày 07/12/2026. Soát lại 28/12/2026: viết lại theo kết quả thật.

**Từ dùng nhiều trong file này:**

- **Engine**: chương trình của đồ án, xếp hạng service nào là nguyên nhân gốc.
- **`base-manual-auto`**: script mô phỏng cách một người trực làm bằng tay, xem dashboard rồi lần theo trace. Đây là đối thủ đại diện cho "truy vết thủ công".
- **Top-1**: tỉ lệ sự cố mà phương pháp chỉ đúng nguyên nhân ở vị trí số một.
- **Baseline**: phương pháp đơn giản hoặc đã có, dùng làm mốc so.
- **C2, C3, C4, C6**: bốn loại lỗi được thử. Nguyên nhân gốc lần lượt là `course`, `ai`, `media`, `identity`.

---

## 1. Điều nghiên cứu nói: đừng hứa "AI thắng mọi case"

Trước khi thiết kế phép đo, nhóm đọc xem các phương pháp phân tích nguyên nhân (RCA) hiện có mạnh tới đâu. Ba điều rút ra:

- **Không phương pháp nào thắng mọi lúc.** Pham và cs. đánh giá 21 phương pháp RCA và kết luận "no method stands out in all situations"; nhiều phương pháp suy luận nhân quả cho kết quả gần như chọn ngẫu nhiên (ASE 2024, `[L-Pham2024ASE]`, https://arxiv.org/abs/2408.13729, file [`papers/2024-pham-causal-rca-how-far.pdf`](papers/2024-pham-causal-rca-how-far.pdf)).
- **Luật đơn giản có khi hơn phương pháp phức tạp.** SimpleRCA chỉ đếm số cảnh báo của từng service. Vậy mà nó có Top-1 cao hơn phương pháp hiện đại tương ứng ở 7/11 bộ dữ liệu cũ, thấp hơn ở 4/11 (Fang và cs. 2025, `[L-Fang2025]`, https://arxiv.org/abs/2510.04711, file [`papers/2025-fang-rca-benchmark.pdf`](papers/2025-fang-rca-benchmark.pdf)).
- **Điều này áp vào chính đồ án.** Ở C2, C3, C4, đoạn chậm do nguyên nhân gây ra nằm ngay trong trace. Ai lần theo trace cũng có thể tìm ra. Vì vậy ngay từ tháng 11 nhóm đã dự đoán: khi dữ liệu đầy đủ, engine nhiều khả năng **không tách được** khỏi `base-manual-auto`.

Dự đoán đó đã xảy ra: trên tập test cả hai cùng đúng 16/16. Nếu trước đó nhóm hứa "AI thắng" thì giờ cả báo cáo mất tin cậy. Vì đã nói trước, nó thành một kết quả bình thường.

## 2. Lập luận trung tâm

**Ban đầu (17/11/2026)** nhóm kỳ vọng engine có giá trị ở bốn chỗ: phát hiện sự cố trong nhiễu của tải thật, giữ độ chính xác khi thiếu dữ liệu, giảm công sức chẩn đoán, và chạy tự động, ổn định. Sau khi thi, đối chiếu từng chỗ với số liệu:

| Kỳ vọng | Đo bằng | Số liệu cho phép nói gì |
| --- | --- | --- |
| Phát hiện tốt trong nhiễu | E1 | Phát hiện 16/16, không báo nhầm lần nào trên 6 run khỏe. **Nhưng** ngưỡng tĩnh cũng vậy, nên không có số liệu cho thấy học máy hơn |
| Bền khi thiếu dữ liệu | E3 | **Không xác nhận được.** Không đủ bằng chứng để kết luận khác biệt với `base-manual-auto` |
| Giảm công sức | E4 | Chỉ mô tả: thủ công mở 3–5 thứ, engine đưa sẵn 2–5 bằng chứng. Không đo người thật |
| Tự động, ổn định | E2, E8 | Đúng 16/16, bốn lần lặp mỗi case cho cùng kết quả. `base-manual-auto` cũng ổn định như vậy |

**Lập luận dùng khi bảo vệ**, chỉ gồm những câu số liệu đỡ được:

> Khi quan sát đầy đủ, quy trình lần trace có kỷ luật đã đủ tìm ra nguyên nhân của cả bốn loại lỗi, và nhóm báo cáo đúng như vậy. Đóng góp của đồ án là: (1) một dây chuyền **tự động từ đầu tới cuối**, từ dữ liệu quan sát tới sự cố, tới service gốc kèm bằng chứng và cơ chế, đúng 16/16 sự cố trên bốn case; (2) trên cùng dữ liệu, engine đúng Top-1 nhiều hơn hai phương pháp **đã công bố** là SimpleRCA và BARO, đạt theo phép kiểm đăng ký trước; (3) một phép đánh giá **công bằng và kiểm lại được**, trong đó giả thuyết chính không đạt vẫn được công bố, và từng chỗ trượt có cơ chế giải thích.

**Vì sao điểm (1) vẫn có nghĩa khi `base-manual-auto` cũng đúng 16/16?** Vì `base-manual-auto` không tự tìm ra sự cố. Nó nhận sự cố do detector của đồ án mở, rồi mới lần. Cả phần phát hiện, gom sự cố, và luật quy lỗi về chủ sở hữu đều là sản phẩm của đồ án. Bản thân `base-manual-auto` cũng do nhóm viết lại thành chương trình để so cho công bằng.

**Tự động không có nghĩa là thời gian thực.** Dây chuyền chạy sau khi run kết thúc, trên dữ liệu đã lưu. Nó chưa phải một hệ thống cảnh báo đang canh trực tiếp.

**Ba điều không được nói:** engine tốt hơn làm thủ công; engine bền hơn khi thiếu dữ liệu; học máy giảm báo động giả so với ngưỡng cố định.

**Hướng trình bày đang đề xuất** ([ADR-008](../../adr/adr-008-refocus-on-diagnosis-support-v1.md), 28/12/2026, chờ xác nhận): hệ thống là công cụ **hỗ trợ**, không đua với người trực. Câu hỏi đổi từ "ai đúng hơn?" sang "có đỡ tốn công hơn không?". Câu hỏi này hiện **chưa có số liệu trả lời**: E4 chỉ mô tả và chưa đo người nào. Thí nghiệm bổ sung E9 (LLM tự tìm nguyên nhân, có và không có báo cáo của engine) được thiết kế để trả lời một phần, nhưng chỉ cho LLM, không cho người.

## 3. Tám bằng chứng E1–E8

Mỗi bằng chứng trả lời một câu hỏi khác nhau. Bảng dưới là bản tóm tắt; mỗi dòng được giải thích đủ (làm thế nào, đọc số ra sao, được nói gì) ở file [`20`](../20-week-20-final-test-results.md).

| # | Câu hỏi | Kết quả trên tập test | Trạng thái |
| --- | --- | --- | --- |
| **E1** | Có phát hiện được sự cố, có báo nhầm không? | 4 detector đều 16/16; 0 báo động giả trên 4,29 giờ khỏe | Chỉ mô tả |
| **E2** | Engine có chỉ đúng nguyên nhân nhiều hơn các cách khác không? | Engine 16/16. Đạt so với SimpleRCA (7/16) và BARO (7/16). Không đủ bằng chứng so với ngưỡng tĩnh và Max anomaly (12/16) | Đạt 2/4 |
| **E3** | Khi thiếu trace, engine có hơn `base-manual-auto` không? | Còn 10% trace: 12 so với 11. Mất trace: 11 so với 10 | **Giả thuyết chính, không đạt** |
| **E4** | Chẩn đoán tốn bao nhiêu công? | Thủ công mở 3–5 thứ; engine đưa sẵn 2–5 bằng chứng | Chỉ mô tả |
| **E5** | Từng phần của engine có đóng góp không? | Tắt đồ thị hoặc chỉ dùng bằng chứng metric: trượt cả 4 run C3 | Không biến thể nào đạt |
| **E6** | Chạy engine trên bộ dữ liệu công khai RCAEval | Không làm | Hướng phát triển |
| **E7** | Thử nghiệm với người thật | Không áp dụng, rút khỏi kế hoạch 19/11/2026 | Giới hạn |
| **E8** | Một ca cụ thể trông thế nào? | C6: `identity` hạng 1, kèm cơ chế và 5 bằng chứng | Chỉ minh họa |

**E1: kỳ vọng và thực tế.** Ngưỡng cố định giống chuông báo cháy chỉnh một mức cho cả ngày lẫn đêm. Nhóm kỳ vọng giờ cao điểm nó sẽ kêu nhầm, còn detector học "bình thường trông thế nào" thì không. Thực tế không detector nào báo nhầm trên run khỏe, kể cả lúc cao điểm, nên phép so này không có gì để phân biệt. Đây là khả năng bản đăng ký đã nêu trước.

**E2: vì sao chọn SimpleRCA và BARO.** Nếu chỉ so với đối thủ tự viết thì dễ bị nghi là dựng đối thủ yếu. SimpleRCA đến từ `[L-Fang2025]`. BARO đến từ Pham và cs., FSE 2024 (`[L-BARO]`, https://arxiv.org/abs/2405.09330, file [`papers/2024-pham-baro.pdf`](papers/2024-pham-baro.pdf)). Để chắc là dùng BARO đúng, nhóm chạy lại nó trên 90 case của bộ công khai RE2-TT và ra đúng số đã công bố (AC@1 0,667, tức đúng hạng 1 ở hai phần ba số case).

**Engine khác các baseline ở đâu.** So với bốn baseline điểm bất thường, engine chỉ khác ở C3. Ở đó triệu chứng hiện ở `ai-worker`, còn nguyên nhân là tài nguyên thuộc `ai`. Baseline chọn nơi bất thường nhất nên chọn sai; engine có luật quy lỗi về chủ sở hữu nên chọn đúng. `base-manual-auto` cũng có luật này và cũng đúng.

**E3: vì sao là giả thuyết chính, và vì sao không đạt.** Cách thủ công sống nhờ trace, còn engine có thêm metric, log và đồ thị, nên nhóm kỳ vọng engine chịu mất trace tốt hơn. Thực tế mỗi điều kiện chỉ có **một** run hai bên khác nhau, trong khi cần ít nhất bảy. Hai bên trượt gần như ở cùng các run, chủ yếu C3: engine cũng cần trace để dựng mũi tên đồ thị giữ `ai` ở trên. Tuần 21 còn cho thấy run khác biệt duy nhất ở mỗi điều kiện đến từ một chi tiết riêng, không phải từ độ bền ([`21`](../21-week-21-error-analysis-and-freeze.md) mục 2.3, 3.3).

**E6 và E7 không làm, vì sao.** E6 là phần mở rộng "nếu kịp"; ngày 09/12/2026 Bách chốt dừng ở MVP. Hệ quả là chưa có số nào của engine trên bộ dữ liệu của người khác. E7 cần người tham gia chưa biết hệ thống, và nhóm không có. Hệ quả là không nói được engine giúp người nhanh hơn bao nhiêu.

**Mỗi case có một run lúc cao điểm.** Bốn trong 16 run lỗi đặt lỗi trùng đoạn đông người dùng nhất, để kiểm xem tải cao có che mất sự cố không. Engine đúng cả bốn.

### 3.1. Phần "học máy" nằm ở đâu

Tên đề tài có chữ "dựa trên học máy", nên câu này gần như chắc chắn bị hỏi. Trả lời đúng mức:

- **Phần học là phát hiện bất thường, học không giám sát.** Máy chỉ xem dữ liệu của 4 run khỏe để biết "bình thường trông thế nào". Isolation Forest là mô hình học máy đúng nghĩa. Detector chính `fused` dùng thống kê bền (trung vị và độ lệch) tính từ chính 4 run đó.
- **Phần xếp hạng nguyên nhân không học.** Đó là công thức cộng năm điểm có trọng số khai báo trước. Lý do: chỉ có bốn loại lỗi, một mô hình học có nhãn sẽ dễ học thuộc đáp án thay vì học cách suy luận.
- **Số liệu không cho thấy học máy hơn ngưỡng tĩnh.** Cả bốn detector phát hiện 16/16. Isolation Forest còn mở hai sự cố trước khi lỗi bật. Phải nói thẳng điều này.

Chi tiết ở [`../14`](../14-week-16-anomaly-detection.md) mục 2 và [`../08`](../08-ai-rca-design.md) mục 3.

## 4. Thống kê dễ hiểu

Tập test có 4 case × 4 lần = **16 sự cố**. Mẫu nhỏ thì mỗi con số phải kèm câu "chắc tới đâu". Đồ án dùng bốn công cụ; giải thích từ đầu ở [`../02`](../02-basic-concepts.md) mục 8.5 đến 8.8, và một ví dụ tính trọn ở [`../20`](../20-week-20-final-test-results.md) mục 0.1.

- **McNemar** quyết định đạt hay không. Nó chỉ nhìn những sự cố mà một bên đúng, bên kia sai. So với SimpleRCA có 9 sự cố như vậy, cả 9 nghiêng về engine; nếu hai bên thật ra không khác nhau thì khả năng ra như vậy chỉ khoảng 4 phần nghìn. So với `base-manual-auto` ở E3 chỉ có 1 sự cố, nên không nói lên điều gì.
- **Holm** phạt vì hỏi nhiều câu cùng lúc. 4 phần nghìn nhân 4 phép so thành p = 0,0156, vẫn dưới 0,05 nên đạt.
- **MRR** chấm cả vị trí: đúng hạng 1 được 1 điểm, hạng 2 được 0,5, hạng 3 được 0,33. Nhờ vậy phân biệt được "suýt đúng" với "sai hẳn".
- **Khoảng tin cậy bootstrap** cho biết con số dao động cỡ nào nếu rút lại 16 sự cố. Nó chỉ để mô tả kèm theo, không quyết định đạt hay không.

**Hai mốc không nhìn dữ liệu.** Bốn case có bốn nguyên nhân khác nhau, nên một danh sách cố định cũng đạt Top-3 = 75%. Vì vậy Top-3 không phải chỉ số chính, và mọi bảng đều in kèm mốc xếp hạng hằng (Top-1 4/16, tức chỉ đúng C6) và mốc ngẫu nhiên (0/16).

**Một điểm yếu phải tự nói ra.** Phép kiểm giả định 16 sự cố độc lập. Thực tế 12 run dùng chung một kế hoạch tải, nên giá trị p có thể đẹp hơn thực tế.

## 5. Đăng ký trước (pre-registration)

Ngày 02/12/2026, trước run test đầu tiên, nhóm khóa vào repo: các giả thuyết, cấu hình của engine và mọi baseline, phép kiểm, mức tối thiểu để đạt, và 15 điểm phải công bố trước (chủ yếu là điểm yếu đã biết). Từ đó không đổi. Việc này giống nộp phong bì dán kín cách chấm trước khi mở đề: không ai có thể nói nhóm chỉnh phép đo cho đẹp kết quả.

**Bằng chứng rõ nhất là kết quả.** Giả thuyết chính E3 không đạt, và nó được công bố đúng như vậy. Nếu nhóm chọn phép đo sau khi xem số thì đã không chọn phép này.

**Có 15 sai lệch so với thủ tục**, tất cả được ghi lại; không cái nào đổi giả thuyết, phép kiểm, cấu hình hay tập run ([`21`](../21-week-21-error-analysis-and-freeze.md) mục 4.3).

## 6. Không tách được, hoặc thua, thì nói gì

| Tình huống đã xảy ra | Nói thế nào |
| --- | --- |
| Engine và `base-manual-auto` cùng 16/16 | "Cả hai đúng 16/16; không có run nào để phân biệt." Nêu rằng đã dự đoán trước, dẫn `[L-Pham2024ASE]`, `[L-Fang2025]` |
| E3 không đạt | "Không đủ bằng chứng để kết luận khác biệt." Rồi nói cơ chế: cả hai đều cần trace để xử lý C3 |
| Không đủ bằng chứng so với ngưỡng tĩnh, Max anomaly | "Khác biệt nằm trọn ở 4 run C3; họ phép kiểm cần ít nhất 8" |
| Mất metric, engine đúng 3 run, `base-manual-auto` đúng 5 | Nói thẳng engine đúng ít hơn 2 run C6 ở điều kiện này, và đây là phần mô tả |
| Học máy không giảm báo động giả so với ngưỡng tĩnh | "Không detector nào báo nhầm trên run khỏe nên phép so không phân biệt được" |

**Từ cấm:** "ngang", "tương đương", "bằng nhau", "tốt hơn một chút". Không đủ bằng chứng nghĩa là chưa biết, không phải đã chứng minh hai bên như nhau.

---

## Tóm tắt

- Nghiên cứu cho thấy baseline đơn giản rất mạnh, nên nhóm không hứa thắng mọi case và đã dự đoán trước việc không tách được khỏi cách thủ công khi dữ liệu đầy đủ.
- Đứng được trên số liệu: dây chuyền tự động đúng 16/16 trên bốn case; đạt so với SimpleRCA và BARO; phép đánh giá đăng ký trước, công bố cả phần không đạt.
- Không đứng được: hơn cách thủ công, bền hơn khi thiếu dữ liệu, học máy giảm báo động giả.
- Học máy nằm ở khâu phát hiện, học không giám sát từ 4 run khỏe. Khâu xếp hạng không học.
- E6, E7 không làm: chưa có số trên dữ liệu của người khác và chưa có thử nghiệm với người.

## Câu hỏi tự kiểm tra

1. Vì sao nhóm không lập luận "người không tìm ra, AI tìm ra"?
   <details><summary>Đáp án</summary>Vì không đúng. Trace nối xuyên các service, và ở nhiều case đoạn chậm do nguyên nhân nằm ngay trong trace. Trên tập test, quy trình thủ công mô phỏng đúng 16/16. Lập luận đứng được là: dây chuyền tự động từ phát hiện tới nguyên nhân kèm bằng chứng, và đúng nhiều hơn hai phương pháp đã công bố trên cùng dữ liệu.</details>
2. E1 được kỳ vọng nối hai góp ý của giảng viên thế nào, và thực tế ra sao?
   <details><summary>Đáp án</summary>Kỳ vọng: tải thật có cao điểm, chuông ngưỡng cố định sẽ báo nhầm lúc đông, còn detector học từ dữ liệu khỏe thì không. Thực tế: cả bốn detector có 0 báo động giả trên 6 run khỏe, nên không có gì để so. Bản đăng ký đã nêu trước khả năng này và đặt E1 chỉ là mô tả.</details>
3. McNemar khác so sánh hai tỉ lệ đúng thông thường ở điểm nào?
   <details><summary>Đáp án</summary>Hai phương pháp chạy trên cùng 16 sự cố, nên McNemar chỉ dùng những sự cố một bên đúng, bên kia sai. Sự cố mà cả hai cùng đúng hoặc cùng sai không cho biết bên nào hơn.</details>
4. Vì sao Top-3 không phải chỉ số chính?
   <details><summary>Đáp án</summary>Bốn case có bốn nguyên nhân khác nhau, nên một danh sách cố định đã đạt Top-3 = 75% mà không cần nhìn dữ liệu. Top-1 và MRR phân biệt tốt hơn.</details>
5. Hội đồng hỏi: "Script thủ công cũng đúng 16/16. Vậy bỏ engine đi, dùng script cho nhẹ?"
   <details><summary>Đáp án</summary>Trên bốn case này, nếu chỉ cần tên service gốc và có đủ trace, script đó là lựa chọn hợp lý; số liệu không cho phép nói engine đúng hơn. Khác biệt mô tả được là đầu ra: engine trả cơ chế lỗi, điểm từng thành phần và bằng chứng từ nhiều loại dữ liệu; script trả service và nhật ký các bước. Script chạy nhanh hơn. Cả hai đều cần phần phát hiện và gom sự cố của đồ án. Việc chỉ ra khi nào luật đơn giản đã đủ cũng là một kết quả của đồ án.</details>
6. Hội đồng hỏi: "BARO công bố đúng 67%, sao ở đây chỉ 7/16? Cài sai à?"
   <details><summary>Đáp án</summary>Nhóm đã chạy BARO trên 90 case công khai RE2-TT và ra đúng 0,667, thứ hạng trùng chương trình gốc ở cả 90 case. Trên hệ thống của đồ án, bốn loại lỗi khác với bộ đó; ví dụ C6 làm service im lặng và C3 chỉ lộ ở một lời gọi. BARO chỉ dùng metric. Vì sao một số cột độ trễ không có mặt trong điểm của BARO thì chưa giải thích được hết, và nhóm ghi là giới hạn (L23).</details>
