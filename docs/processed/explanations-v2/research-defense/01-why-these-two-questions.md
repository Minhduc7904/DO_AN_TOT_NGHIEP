# Vì sao hai câu hỏi này quyết định kết quả phản biện

> **File này giải thích gì:** giảng viên góp ý gì ở buổi giữa kỳ, và vì sao "AI có đóng góp thật không" cùng "dữ liệu có thật không" là hai câu hội đồng chắc chắn hỏi. File cũng cho thấy hai câu này gắn với nhau, nhóm chọn hướng trả lời nào, và tới nay đã trả lời được tới đâu.
>
> **Nguồn gốc:**
>
> - [plan-v0.3 mục 0](../../plan/plan-v0.3-24-weeks.md) (ghi lại góp ý giữa kỳ)
> - [ADR-006](../../adr/adr-006-trim-project-scope-v1.md) (vai trò "hỗ trợ", `base-manual-auto`, bốn case MVP)
> - [ADR-007](../../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md) (quyết định: workload bán thực, bộ bằng chứng E1–E8)
> - [realism-and-ai-contribution-strategy-v1](../../direction/realism-and-ai-contribution-strategy-v1.md) (đề xuất gốc kèm tra cứu)
> - Tài liệu ngoài: xem [references.md](references.md); PDF ở [papers/](papers/README.md)
>
> **Trạng thái:** bối cảnh ngày 17/11/2026; mục 4 và 5 cập nhật theo kết quả ngày 07/12/2026. Soát lại 28/12/2026.

Quy ước trong cả bộ: **"Nghiên cứu nói"** là điều đã có trong bài báo, kèm nguồn. **"Đồ án rút ra"** là cách nhóm áp dụng, chưa được ai ngoài nhóm kiểm chứng.

**Từ dùng trong file này:** **RCA** (root cause analysis) là tìm nguyên nhân gốc của sự cố. **Baseline** là phương pháp đơn giản hoặc đã có, dùng làm mốc so. **Top-1**, **Top-3** là tỉ lệ sự cố mà nguyên nhân đúng nằm ở vị trí số một, hoặc trong ba vị trí đầu ([`../02`](../02-basic-concepts.md) mục 8.5). **QPS** là số request mỗi giây.

---

## 1. Giảng viên đã góp ý gì

Sau báo cáo giữa kỳ (sau tuần 10), giảng viên hướng dẫn nêu hai yêu cầu (ghi trong plan-v0.3 mục 0):

1. **"Truy vết thủ công vẫn tìm ra nguyên nhân, vậy AI/ML giúp gì?"** Phải chứng minh áp dụng ML/AI giúp chẩn đoán **hiệu quả hơn hoặc nhanh hơn** truy vết thủ công.
2. **"Traffic giả lập phải gần hành vi người dùng thật"**, không phải k6 bắn request đơn thuần. Gợi ý ba mức:
   - mức 1: giả lập chuỗi request;
   - mức 2: mô phỏng hành vi (User Profile → Goal → Behavior Model → Next Action → System Response → Update User State → Next Action);
   - mức 3: AI agent đóng vai người dùng.

   Kèm một câu quan trọng: **làm hướng khác thì phải chứng minh được**.

Bách nhấn mạnh thêm cho yêu cầu 2: dữ liệu phải **trông thực tế**, không được giả lập hoàn toàn.

## 2. Vì sao đây là hai điểm quyết định

### 2.1. Câu hỏi về AI: nếu không trả lời được thì phần AI thành "thừa"

Tên đề tài có chữ "dựa trên **học máy**". Nếu một người, hoặc một luật đơn giản, cũng tìm ra nguyên nhân y như vậy, thì hội đồng có quyền hỏi phần AI để làm gì. Rà soát của nhóm hồi tháng 11 cho thấy rủi ro này **có thật** trên hệ thống thử:

- **Trace nối xuyên cả hàng đợi.** Ở C2, C3, C4, đoạn chậm do nguyên nhân gây ra nằm ngay trong trace. Một kỹ sư, hoặc một luật "đi theo đoạn chậm sâu nhất", rất có thể tìm đúng. [ADR-006](../../adr/adr-006-trim-project-scope-v1.md) đã tự thừa nhận điều này, và kết quả thi sau đó xác nhận: script mô phỏng cách làm thủ công đúng 16/16.
- **Chấm bằng Top-3 thì quá dễ.** Bốn loại lỗi có bốn nguyên nhân khác nhau (`course`, `ai`, `media`, `identity`). Một danh sách cố định, không nhìn dữ liệu, chứa ba trong bốn tên đó đã đạt Top-3 = 75%, dù Top-1 chỉ 25%.
- **Đoán bừa cũng có điểm.** Với 10 service ứng viên, đoán ngẫu nhiên có Top-1 khoảng 1/10 và Top-3 khoảng 3/10.

Ví dụ đời thường: một bài kiểm tra trắc nghiệm mà đáp án luôn là A, B hoặc C thì học sinh tô bừa ba ô đầu cũng được điểm cao. Muốn biết ai giỏi, phải đổi cách chấm (Top-1, MRR) và đổi đề (khó hơn, giống thật hơn).

### 2.2. Câu hỏi về dữ liệu: nếu dữ liệu "tự bịa" thì kết quả không ai tin

Nhóm tự viết hệ thống, tự gây lỗi, tự sinh traffic, tự chấm điểm. Hội đồng dễ nghi "tự ra đề tự chấm": traffic được sinh sao cho AI dễ thắng.

Trước ADR-007, nghi ngờ đó có cơ sở, vì traffic của đồ án **100% do máy sinh**. Mức 1 là các chuỗi request cố định. Mức 2 có người dùng ảo biết chọn bước tiếp theo, nhưng xác suất chọn bước, mức kiên nhẫn, đường đông vắng theo giờ đều là "giả định của đề tài". Bộ dữ liệu thật duy nhất lúc đó là OULAD, chỉ có tổng số click **theo ngày**, nên không dựng lại được một phiên làm việc.

Ví dụ đời thường: diễn tập phòng cháy mà người đóng vai nạn nhân đi thành hàng thẳng tắp, đúng giờ, không ai hoảng loạn. Đội cứu hỏa "xuất sắc" trong buổi diễn tập đó chưa nói lên được gì về một đám cháy thật.

## 3. Hai câu hỏi thực ra là một

**Ý chính:** nếu dữ liệu quá đơn giản thì phương pháp nào trông cũng giỏi, nên phép thử AI không đáng tin. Muốn trả lời câu hỏi 1 thì phải trả lời câu hỏi 2 trước.

**Nghiên cứu nói** — Fang và cs. (2025) [L-Fang2025] ([arXiv 2510.04711](https://arxiv.org/abs/2510.04711), PDF [`papers/2025-fang-rca-benchmark.pdf`](papers/2025-fang-rca-benchmark.pdf), bản v2; đã đăng ở FSE 2026):

- Các bộ dữ liệu đánh giá RCA phổ biến có workload "ở mức đồ chơi" (*toy level*). Bài đưa bốn ví dụ trên hệ Train-Ticket: Nezha-TT 0,14 request/giây (QPS), Eadro-TT 0,25, RE2-TT 4,35, RE3-TT 1,34 (mục 6.1.2). Request của RE2-TT chỉ chạm 27/69 service (39%) (Bảng 1 và mục 6.1.2).
- Một luật rất đơn giản, **SimpleRCA** (đếm cảnh báo của từng service, service nhiều cảnh báo nhất đứng đầu), có Top@1 cao hơn phương pháp hiện đại nhất (SOTA) tương ứng ở **7/11** bộ dữ liệu cũ, thấp hơn ở 4/11 (Bảng 2; tự đếm từ bảng). Kết luận của tác giả: các bộ hiện có "potentially overstating model effectiveness" (có thể thổi phồng hiệu quả mô hình).
- Khi chuyển sang bộ mới, khó và thực tế hơn (workload theo máy trạng thái 16,47 QPS, phủ 42/50 service = 84%, độ sâu gọi tối đa 7, 1.430 case lỗi đã kiểm có tác động tới người dùng), Top@1 trung bình của 11 phương pháp chỉ còn **0,21**, cao nhất 0,37; Nezha từ 0,87 (trên bộ Nezha-TT) còn **0,04** (Bảng 5).

**Lưu ý khi trích (quan trọng):** bộ mới của Fang thay đổi **nhiều thứ cùng lúc** (cường độ và độ đa dạng workload, độ sâu gọi, loại lỗi, cách lọc case). Không được nói "chỉ vì workload mà Nezha tụt từ 0,87 xuống 0,04". Câu đúng: "khi đánh giá trên dữ liệu khó và giống thật hơn, trong đó workload động là một thành phần, độ chính xác của các phương pháp giảm mạnh".

**Đồ án rút ra:**

```text
Dữ liệu càng giống thật
   → hệ thống càng "ồn" (cao điểm trước hạn quiz, người dùng thử lại, bỏ ngang…)
   → luật đơn giản và ngưỡng cố định càng dễ báo nhầm hoặc chỉ sai chỗ
   → chỗ AI có giá trị mới hiện ra và đo được
   → phép đánh giá mới trung thực
```

Nói cách khác, làm dữ liệu thật hơn **không phải để** trang trí, mà để phép thử AI có ý nghĩa.

**Chuỗi suy luận trên là kỳ vọng, không phải kết quả.** Trên bài thi của đồ án, bước "ngưỡng cố định càng dễ báo nhầm" **không xảy ra**: ngưỡng tĩnh có 0 báo động giả trên 6 run khỏe, kể cả lúc cao điểm, y như detector học từ dữ liệu. Bước "dễ chỉ sai chỗ" thì có thấy ở C3, nơi bốn baseline điểm bất thường chỉ nhầm `ai-worker`.

Ví dụ đời thường: chuông báo cháy chỉnh **một mức ngưỡng cố định** cho cả ngày lẫn đêm. Ban đêm bếp tắt, ngưỡng đó ổn. Giờ nấu cơm trưa, khói bếp vượt ngưỡng, chuông kêu suốt (báo động giả). Muốn biết một máy báo cháy "thông minh" có hơn chuông thường không, phải thử trong **một ngày có bữa trưa thật**, chứ không phải trong căn bếp lúc nửa đêm.

## 4. Nhóm đã chốt hướng trả lời nào (ADR-007, 17/11/2026)

**Dữ liệu.** Traffic của **học viên** là phát lại phiên thật từ log Moodle công khai (Unistudium 2022). Traffic của giảng viên, admin và job lịch do mô hình sinh, vì không có dữ liệu công khai cho các vai này. Cách trộn này gọi là **bán thực**. Để chứng minh, nhóm so traffic sinh ra với phần log **giữ kín, không dùng để xây**, và so với hai cách giả lập đơn giản. Chi tiết ở [02-semi-real-data.md](02-semi-real-data.md).

**AI.** Không hứa "AI thắng mọi case". Nhóm lập bộ tám bằng chứng E1–E8, so với cả baseline đã công bố (SimpleRCA, BARO), và đăng ký trước cách chấm. Chi tiết ở [03-proving-ai-contribution.md](03-proving-ai-contribution.md).

### 4.1. Ánh xạ sang ba mức của giảng viên

| Mức giảng viên gợi ý | Đồ án làm gì | Vì sao |
| --- | --- | --- |
| 1 — chuỗi request | Có. Dùng để thử nhanh và làm **mốc giả lập đơn giản** khi chứng minh độ thực | Cần một mốc "kiểu benchmark cũ" để so |
| 2 — mô phỏng hành vi | Có, nhưng **chỉ** cho giảng viên, admin, job lịch (W2, W5, W6, W7 và phía giảng viên của W4) | Không có log công khai cho các vai này |
| (thêm) 2+ — phát lại phiên thật | **Nguồn chính** cho học viên (W1, W3, W4 phía học viên) | Đây là phần "không giả lập hoàn toàn" |
| 3 — AI agent đóng vai người | **Không làm.** ADR-007 chỉ để ngỏ dạng nhẹ (LLM viết sẵn nhân vật một lần) ở mức mở rộng, và phần đó cũng không làm | Agent chạy trực tiếp thì chậm (khoảng 8 giây mỗi bước), không lặp lại y hệt, hành vi lệch người thật; số dẫn chứng ở [02](02-semi-real-data.md) mục 4 |

"Làm hướng khác thì phải chứng minh được": mức 2+ là hướng khác so với ba mức gợi ý, nên đồ án phải có **phép kiểm chứng định lượng** (hold-out, ba nguồn so sánh, ngưỡng chốt trước). Mức 3 không làm đầy đủ thì phải có **lập luận có trích dẫn**, không chỉ một câu "khó tái lập".

## 5. Tới nay đã trả lời được tới đâu

Hồi 17/11/2026, hai câu hỏi này mới có thiết kế, chưa có số nào. Từ 02/12 đến 08/12/2026, bài thi 22 run đã chạy, chấm và đóng băng. Hiện trạng:

| Câu hỏi | Đã có bằng chứng | Chưa có |
| --- | --- | --- |
| Dữ liệu có thật không? | Học viên là phiên thật; 21/22 run test đạt tiêu chí v2 đăng ký trước | 0/22 đạt ngưỡng cố định v1; giảng viên, admin, job vẫn là giả định |
| AI đóng góp gì? | Dây chuyền tự động đúng 16/16; đạt so với SimpleRCA và BARO | Không đủ bằng chứng hơn cách thủ công, cả khi thiếu trace; chưa thử trên dữ liệu của người khác hay với người thật |

Yêu cầu ban đầu của giảng viên là "chứng minh hiệu quả hơn hoặc nhanh hơn truy vết thủ công". Phải nói thẳng: trên bốn case này, **số liệu không chứng minh được điều đó**. Điều chứng minh được là engine đúng nhiều hơn hai phương pháp tự động đã công bố, và quy trình từ phát hiện tới nguyên nhân chạy được tự động. Cách trình bày ở [03](03-proving-ai-contribution.md) mục 2.

---

## Tóm tắt

- Hai góp ý của giảng viên: chứng minh AI giúp chẩn đoán tốt hơn/nhanh hơn thủ công; traffic phải gần người dùng thật (gợi ý ba mức, làm khác thì phải chứng minh).
- Rủi ro có thật và nhóm biết trước: đoạn chậm nằm ngay trong trace, nên cách thủ công cũng tìm ra; danh sách cố định đã đạt Top-3 = 75%.
- Nghiên cứu (Fang 2025) cho thấy dữ liệu đơn giản làm RCA trông giỏi hơn thực tế. SimpleRCA có Top-1 cao hơn phương pháp hiện đại tương ứng ở 7/11 bộ cũ, thấp hơn ở 4/11. Trên bộ mới khó hơn, 11 phương pháp chỉ còn trung bình 0,21.
- Vì vậy dữ liệu thật hơn là điều kiện để phép thử AI có ý nghĩa.
- Kết quả: phần dữ liệu có bằng chứng kèm giới hạn; phần AI đạt so với hai phương pháp đã công bố, không đủ bằng chứng so với cách thủ công.

## Câu hỏi tự kiểm tra

1. Vì sao chỉ số Top-3 không đủ để chứng minh engine giỏi trên bốn case MVP?

<details><summary>Đáp án</summary>
Bốn case có bốn nguyên nhân khác nhau, nên một bảng xếp hạng cố định chứa ba trong bốn service đó đã đạt Top-3 = 75% mà không cần nhìn dữ liệu. Phải dùng Top-1 và MRR, và luôn đặt cạnh mốc ngẫu nhiên và mốc xếp hạng cố định.
</details>

2. Fang 2025 cho thấy điều gì về workload của các benchmark RCA cũ? Khi trích cần tránh nói quá ở điểm nào?

<details><summary>Đáp án</summary>
Workload "mức đồ chơi" (ví dụ trên Train-Ticket: 0,14–4,35 QPS) và phủ ít service (RE2-TT 27/69). Không được nói Nezha tụt từ 0,87 xuống 0,04 "chỉ vì workload", vì bộ mới của Fang thay đổi nhiều yếu tố cùng lúc (workload, độ sâu gọi, loại lỗi, cách lọc case).
</details>

3. Giải thích bằng ví dụ chuông báo cháy vì sao dữ liệu thật là điều kiện để đánh giá AI.

<details><summary>Đáp án</summary>
Ngưỡng cố định chỉ lộ điểm yếu khi có "khói bếp" hợp lệ (cao điểm tải thật). Thử trong căn bếp lúc nửa đêm (tải phẳng) thì không phân biệt được chuông thường với máy thông minh. Lưu ý: ở đồ án này, thử cả lúc cao điểm mà ngưỡng cố định vẫn không báo nhầm, nên ví dụ này nói về cách thiết kế phép thử, không nói về kết quả.
</details>

4. "Mức 2+" khác mức 2 ở đâu, và vì sao mức 2 vẫn được giữ?

<details><summary>Đáp án</summary>
Mức 2+ phát lại phiên thật của học viên lấy từ log Moodle; mức 2 sinh hành vi từ máy trạng thái có xác suất do nhóm đặt. Mức 2 vẫn giữ cho giảng viên, admin và job lịch vì không có log công khai cho các vai này.
</details>

5. Câu "làm hướng khác thì phải chứng minh được" ràng buộc đồ án những gì?

<details><summary>Đáp án</summary>
Với mức 2+: phải có phép kiểm chứng định lượng (so với log hold-out, so với hai cách giả lập đơn giản, ngưỡng chốt trước). Với mức 3 không làm: phải có lập luận kèm số liệu từ nghiên cứu (tốc độ, độ lệch hành vi, kết quả không lặp lại y hệt), không chỉ một câu khẳng định.
</details>

6. Giảng viên yêu cầu chứng minh AI "hiệu quả hơn hoặc nhanh hơn" thủ công. Đồ án đã chứng minh được chưa?

<details><summary>Đáp án</summary>
Chưa. Trên 16 run lỗi, engine và script thủ công cùng đúng 16/16; khi thiếu trace, giả thuyết engine đúng nhiều hơn không đạt; và không có thử nghiệm với người để đo nhanh hay chậm. Điều chứng minh được là engine đúng nhiều hơn SimpleRCA và BARO trên cùng dữ liệu, trong một dây chuyền tự động từ phát hiện tới nguyên nhân.
</details>
