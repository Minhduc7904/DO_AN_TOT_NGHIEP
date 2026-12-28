# Lộ trình đọc explanations-v2 và báo cáo tiến độ

**Thời gian:** từ chiều thứ 2 (28/12/2026) tới chiều thứ 4 (30/12/2026). Tối thứ 4 báo cáo.

**Nguyên tắc:** hiểu đồ án làm về cái gì trước, rồi tới kết quả, cuối cùng mới tới chi tiết từng tuần.

**Cách dùng file này**

- Đọc từ trên xuống, xong mục nào tích mục đó.
- Số phút là thời gian đọc thuần, tính từ số từ của từng mục (150–250 từ/phút, phần lướt 500–600). Nên cộng thêm khoảng một phần ba cho nghỉ và ghi chú.
- Khung giờ chỉ là gợi ý, dời được. Thứ tự thì nên giữ.
- Với file chi tiết (12 trở đi): đọc phần "Đọc nhanh" trước, rồi thử trả lời "Câu hỏi tự kiểm tra" ở cuối file. Câu nào không trả lời được thì đọc kỹ mục đó.

---

## 1. Sáu ý phải nắm trước khi đọc bất cứ thứ gì

1. **Bài toán.** Trong microservice, nơi *thấy* lỗi thường không phải nơi *gây* lỗi. Ví dụ case C3: nhà cung cấp AI trả lời chậm. Mọi triệu chứng hiện ở `ai-worker` vì nó là nơi gọi ra ngoài. Đáp án đúng lại là `ai`, vì kết nối đó thuộc trách nhiệm của `ai`.
2. **Vật thí nghiệm.** Một LMS thu gọn gồm 7 service và 4 worker, phát ra metric, trace và log. LMS không phải sản phẩm chính; nó được xây để có chỗ mà thử.
3. **Cách thử.** Cho người dùng giả lập chạy như thật, rồi cố tình gây một lỗi. Vì tự gây lỗi nên biết chắc đáp án để chấm.
4. **Bước phát hiện.** Detector học "bình thường trông thế nào" từ các lần chạy khỏe, rồi báo khi hệ thống lệch đi. Phần học máy nằm ở đây: Isolation Forest là mô hình học máy không giám sát, còn `fused` (detector chính) dùng thống kê.
5. **Bước tìm nguyên nhân.** Engine chấm điểm 10 service theo 5 tiêu chí rồi xếp hạng nghi phạm, kèm bằng chứng. Đây là công thức cộng điểm, không phải học máy.
6. **Cách chứng minh.** So engine với các phương pháp khác trên cùng bộ lỗi. Cấu hình, giả thuyết và cách chấm được khóa trước khi chạy.

```text
người dùng giả lập + lỗi cố ý ─> LMS ─> metric, trace, log ─> detector: có sự cố không?
                                                                  └─> engine: ai là thủ phạm?
                                                                        └─> so với đáp án
```

---

## 2. Lịch đọc

### Thứ 2 chiều — Nền tảng (đọc khoảng 2 giờ, gợi ý 13:30–16:30)

- [ ] [`01`](01-project-overview.md) mục 0–3 và 7 — 8 phút. Đề tài trong một câu, vì sao khó, hai phần lớn của đồ án.
- [ ] [`02`](02-basic-concepts.md) Nhóm 1–7 — 20 phút. Microservice, hàng đợi, token, metric/trace/log. Khái niệm đã biết thì bỏ qua.
- [ ] [`04`](04-testbed-architecture.md) mục 1, 2, 8 — 25 phút. 11 runtime làm gì, và những thứ khiến nguyên nhân bị che.
- [ ] [`07`](07-experiment-concepts.md) — 28 phút. Cả thí nghiệm được ví như một kỳ thi.
- [ ] [`09`](09-cases-and-workload.md) mục 0–2 — 18 phút. Bốn lỗi C2, C3, C4, C6 và thủ phạm của từng lỗi.
- [ ] [`08`](08-ai-rca-design.md) mục 1–3 — 17 phút. Dây chuyền xử lý, và chỗ nào thật sự là học máy.
- [ ] [`01`](01-project-overview.md) mục 4–6 — 10 phút. Đồ án đã đi qua những giai đoạn nào.

### Thứ 2 tối — Phần lõi (đọc khoảng 1 giờ 10, gợi ý 19:30–21:15)

- [ ] [`16`](16-week-18-rca-engine-and-m4.md) mục 0–3 — 33 phút. Năm điểm A, T, P, E, V. Đọc kỹ mục 3.0: đi trọn case C3.
- [ ] [`02`](02-basic-concepts.md) Nhóm 8 — 29 phút. Top-1, MRR, giá trị p, Holm, baseline, đăng ký trước.
- [ ] [`20`](20-week-20-final-test-results.md) mục 0 — 6 phút. Bảng kết quả và cách đọc một phép kiểm.
- [ ] Trả lời miệng câu 1–5 ở phần 3.

### Thứ 3 sáng — Kết quả (đọc khoảng 1 giờ 25, gợi ý 8:30–10:45)

- [ ] [`20`](20-week-20-final-test-results.md) mục 1–8 — 31 phút. Chú ý các đoạn "Được nói" và "Không được nói".
- [ ] [`21`](21-week-21-error-analysis-and-freeze.md) — 26 phút. Vì sao đúng, vì sao trượt, tám giới hạn dễ bị hỏi.
- [ ] [`18`](18-progress-summary-to-week-19.md) — 27 phút. Tổng kết tiến độ, gần nhất với nội dung sẽ báo cáo.
- [ ] Trả lời miệng câu 6–9 ở phần 3.

> **Xong tới đây là đủ để báo cáo.** Phần sau giúp hiểu sâu và trả lời câu hỏi chắc hơn.

### Thứ 3 chiều — Chi tiết: tải, gây lỗi, phát hiện (đọc khoảng 1 giờ 55, gợi ý 13:30–16:30)

- [ ] [`12`](12-week-13-15-semi-real-workload.md) — 34 phút. Biến log Moodle thật thành tải, đo độ giống thật.
- [ ] [`13`](13-week-14-15-faults-runner-pilot-dataset.md) — 35 phút. Gây lỗi, đáp án, chống lộ đề, chạy tự động.
- [ ] [`14`](14-week-16-anomaly-detection.md) — 43 phút. Bốn detector, cửa sổ 30 giây, khi nào mở sự cố.

### Thứ 3 tối — Chi tiết: baseline, niêm phong (đọc khoảng 1 giờ, gợi ý 19:30–21:15)

- [ ] [`15`](15-week-17-graph-and-rca-baselines.md) — 33 phút. Đồ thị phụ thuộc, bảy baseline, vì sao cách thủ công mạnh.
- [ ] [`17`](17-week-19-freeze-and-preregistration.md) — 24 phút. Khóa cấu hình và đăng ký giả thuyết trước khi thi.
- [ ] Nói thử lần 1 theo phần 4, có bấm giờ.

### Thứ 4 sáng — Lấp chỗ trống (đọc khoảng 1 giờ 25, gợi ý 8:30–10:45)

- [ ] [`16`](16-week-18-rca-engine-and-m4.md) mục 4–11 — 26 phút.
- [ ] [`19`](19-week-19-test-campaign-and-analysis.md) — 12 phút.
- [ ] [`22`](22-week-22-release-and-thesis-preparation.md) — 12 phút.
- [ ] [`08`](08-ai-rca-design.md) mục 4–8 — 19 phút.
- [ ] [`research-defense/04`](research-defense/04-defense-qa.md) — 14 phút. 20 câu phản biện kèm gợi ý trả lời; đọc thành tiếng.

### Thứ 4 chiều — Đọc nốt và tập nói (đọc khoảng 1 giờ 45, gợi ý 13:00–15:30)

- [ ] [`04`](04-testbed-architecture.md) mục 3–7, 9 — 11 phút.
- [ ] [`05`](05-observability.md) — 24 phút.
- [ ] [`09`](09-cases-and-workload.md) mục 3–6 — 10 phút.
- [ ] [`03`](03-refactor-v1-to-v2.md) — 21 phút.
- [ ] Lướt [`06`](06-stack-and-workflows-guide.md) — 17 phút. Đây là tài liệu thực hành; đọc kỹ khi tự dựng hệ thống.
- [ ] Lướt [`10`](10-naming-cheatsheet.md), [`11`](11-reading-guide.md), [`document-code-mismatches`](document-code-mismatches.md) — 12 phút. Tài liệu tra cứu, chỉ cần biết trong đó có gì.
- [ ] Lướt `research-defense/` [`01`](research-defense/01-why-these-two-questions.md), [`02`](research-defense/02-semi-real-data.md), [`03`](research-defense/03-proving-ai-contribution.md) — 12 phút.

**Từ 15:30:** dừng đọc mới. Ôn [`18`](18-progress-summary-to-week-19.md) mục 5.6, 9, 12, rồi nói thử 2–3 lần.

### Nếu bị trễ

1. Bỏ trước: `06`, `10`, `11`, `document-code-mismatches`, `research-defense/01–03`.
2. Bỏ tiếp: `03`, `05`, phần còn lại của `04` và `09`.
3. Với `12`–`17`, `19`, `22`: chỉ đọc "Đọc nhanh" và "Tóm tắt".
4. **Không bỏ:** toàn bộ thứ 2 và sáng thứ 3.

---

## 3. Tự kiểm tra

Trả lời miệng trước, rồi mới mở đáp án.

### Tối thứ 2: nền tảng

**1. Vì sao tìm nguyên nhân sự cố trong microservice lại khó?**
<details><summary>Đáp án</summary>Lỗi lan từ nơi này sang nơi khác, nên nơi "kêu" to nhất thường không phải thủ phạm. Có lỗi đến muộn do việc chạy nền hoặc do cache. Có lỗi rải rác, mỗi service lỗi một lúc. Dữ liệu lại quá nhiều để lục tay. (<code>01</code> mục 2, <code>04</code> mục 8)</details>

**2. Metric, trace và log khác nhau thế nào?**
<details><summary>Đáp án</summary>Metric là số đo theo thời gian, ví dụ độ trễ hay tỉ lệ lỗi. Trace là hành trình của một request qua các service. Log là dòng ghi lại một sự kiện cụ thể. (<code>02</code> Nhóm 6)</details>

**3. Một lần chạy thí nghiệm gồm những gì, và đáp án lấy từ đâu?**
<details><summary>Đáp án</summary>Đặt lại dữ liệu, cho tải chạy 48 phút: khởi động, chạy khỏe, bật lỗi ở giây 1.080, giữ lỗi 300–900 giây tùy case, rồi hồi phục. Sau đó xuất telemetry để phân tích. Đáp án được ghi theo chính lệnh bật lỗi, không suy từ telemetry, và engine không được đọc. (<code>07</code>)</details>

**4. Bốn lỗi là gì, thủ phạm là service nào?**
<details><summary>Đáp án</summary>
C2: database của <code>course</code> chậm thêm 200 ms, thủ phạm <code>course</code>.<br>
C3: nhà cung cấp AI chậm thêm 30–35 giây, thủ phạm <code>ai</code>.<br>
C4: kho tệp MinIO chậm thêm 300 ms, thủ phạm <code>media</code>.<br>
C6: <code>identity</code> bị đóng băng 300 giây, thủ phạm <code>identity</code>. (<code>09</code> mục 2)</details>

**5. A, T, P, E, V hỏi gì về một service?**
<details><summary>Đáp án</summary>
A (0,30): nó bất thường tới đâu?<br>
T (0,20): nó có dấu hiệu lạ sớm không?<br>
P (0,20): nếu nó là thủ phạm thì có giải thích được triệu chứng ở service khác không?<br>
E (0,20): kết nối, tài nguyên thuộc về nó có hỏng không?<br>
V (0,10): bao nhiêu loại dữ liệu cùng xác nhận? (<code>16</code> mục 3)</details>

### Trưa thứ 3: kết quả

**6. Engine đúng 16/16, ngưỡng tĩnh đúng 12/16. Sao vẫn chưa kết luận được là engine hơn?**
<details><summary>Đáp án</summary>Phép kiểm chỉ tính các lần chạy mà hai bên cho kết quả khác nhau. Ở đây chỉ có 4 lần, đều là C3, nên p sau hiệu chỉnh là 0,25. Cần ít nhất 8 lần cùng chiều mới đạt. (<code>20</code> mục 3)</details>

**7. Giả thuyết chính là gì, và vì sao không đạt?**
<details><summary>Đáp án</summary>Giả thuyết: khi thiếu trace, engine đúng nhiều hơn cách thủ công mô phỏng. Kết quả: còn 10% trace thì 12 so với 11, mất hẳn trace thì 11 so với 10. Mỗi điều kiện chỉ khác một lần chạy, trong khi cần 7. (<code>20</code> mục 4)</details>

**8. Vì sao engine đúng ở C3, và vì sao kết quả đó mong manh?**
<details><summary>Đáp án</summary>Đúng nhờ hai thứ: bảng ghi tài nguyên nào thuộc service nào (cách thủ công cũng dùng), và một mũi tên trong đồ thị phụ thuộc. Mũi tên đó dựng từ chỉ 1–3 trace, nên bớt trace là mất và engine trượt. (<code>21</code> mục 2)</details>

**9. Học máy nằm ở đâu trong đồ án?**
<details><summary>Đáp án</summary>Ở bước phát hiện, học không giám sát từ 4 lần chạy khỏe. Bước xếp hạng nguyên nhân là công thức cộng điểm, vì chỉ có 20 lần chạy lỗi với 4 đáp án: mô hình học có nhãn dễ học thuộc đáp án. (<code>08</code> mục 3)</details>

---

## 4. Khung báo cáo 6–7 phút

| # | Ý | Thời lượng | Nội dung nói |
| --- | --- | --- | --- |
| 1 | Đề tài | 30 giây | Phát hiện bất thường và hỗ trợ tìm nguyên nhân sự cố trong hệ thống microservice, dựa trên metric, trace, log và học máy. |
| 2 | Đã làm được | 1 phút | Có trọn dây chuyền: tạo tải, gây lỗi, phát hiện, xếp hạng nguyên nhân, chấm điểm. Gate M3, M4, M5 đã đạt. Kết quả đã đóng băng. |
| 3 | Cách đánh giá | 1 phút | 22 lần chạy: 16 có lỗi (4 loại, mỗi loại 4 lần) và 6 khỏe. Phiên học viên phát lại từ log Moodle thật. Cấu hình và giả thuyết khóa trước khi chạy. |
| 4 | Kết quả | 2 phút | Xem bảng dưới. |
| 5 | Hạn chế | 1 phút | Mẫu nhỏ. Mới thử 4 loại lỗi mà engine được phát triển cùng. Chưa thử với người thật. |
| 6 | Còn lại | 1 phút | Viết các chương báo cáo, slide, tập demo, Gate M6, và điều kiện 5 của Gate R (tự dựng hệ thống). Kế hoạch: tuần 03–09/01/2027, dự phòng 10–16/01/2027. |

**Cần xin ý kiến giảng viên** (nói sau ý 6, khoảng 30 giây): nhóm muốn lấy câu hỏi "hệ thống giúp chẩn đoán đỡ tốn công tới đâu" làm trọng tâm, giữ nguyên kết quả giả thuyết chính không đạt, và làm thêm một thí nghiệm nhỏ cho LLM tìm nguyên nhân khi có và không có báo cáo của engine. Hỏi rõ hai điều: có đồng ý đổi trọng tâm không, và có nên làm thí nghiệm này không. Nội dung: [ADR-008](../adr/adr-008-refocus-on-diagnosis-support-v1.md).

**Số liệu cho ý 4**

| Nội dung | Kết quả | Được kết luận gì |
| --- | --- | --- |
| Phát hiện lỗi | 16/16, không báo giả trên 6 lần chạy khỏe | Chỉ mô tả |
| Engine chỉ đúng nguyên nhân | 16/16 | |
| So với SimpleRCA, BARO | Mỗi phương pháp 7/16 | **Engine hơn**, có ý nghĩa thống kê (p = 0,0156) |
| So với ngưỡng tĩnh, Max anomaly | Mỗi phương pháp 12/16 | Không đủ bằng chứng để kết luận khác biệt |
| So với cách thủ công mô phỏng, đủ dữ liệu | Cũng 16/16 | Chỉ mô tả |
| So với cách thủ công mô phỏng, thiếu trace (**giả thuyết chính**) | 12 so với 11; 11 so với 10 | **Không đạt**: không đủ bằng chứng để kết luận khác biệt |

**Không nói:** "ngang nhau", "tương đương", "tốt hơn một chút", "chính xác 100%", "giúp người nhanh hơn X lần".
