# Câu hỏi phản biện có thể gặp và gợi ý trả lời

> **File này giải thích gì:** các câu hội đồng dễ hỏi về hai điểm quyết định (AI đóng góp gì, dữ liệu có thật không), kèm câu trả lời dùng kết quả thật. Mỗi câu gồm phần trả lời ngắn để nói, và khi cần thì phần "nếu hỏi tiếp". Câu nào có từ bị cấm dùng thì ghi rõ.
>
> **Nguồn gốc:** kết quả ở [`final-test-findings-v1`](../../architecture/final-test-findings-v1.md); [ADR-007](../../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md); [02-semi-real-data.md](02-semi-real-data.md), [03-proving-ai-contribution.md](03-proving-ai-contribution.md), [references.md](references.md).
>
> **Trạng thái:** kết quả ngày 07/12/2026. Soát lại 28/12/2026: điền số thật, sửa các câu trả lời viết trước khi có kết quả, thêm câu 13 đến 20. Câu hỏi về cách tính từng con số ở phần tự kiểm tra của [`../20`](../20-week-20-final-test-results.md) và [`../21`](../21-week-21-error-analysis-and-freeze.md).

**Hai quy tắc khi trả lời:**

1. Phép so không đạt thì chỉ nói "không đủ bằng chứng để kết luận khác biệt". Không nói "ngang", "tương đương", "bằng nhau", "tốt hơn một chút".
2. Nói điểm yếu trước khi bị hỏi. Mọi điểm yếu dưới đây đã được ghi trong tài liệu, nên nói ra là chủ động, không phải thú nhận.

Tên dùng nhiều: **engine** là chương trình xếp hạng nguyên nhân của đồ án; **`base-manual-auto`** là script mô phỏng người trực lần trace bằng tay; **C2, C3, C4, C6** là bốn loại lỗi được thử; **Top-1** là chỉ đúng nguyên nhân ở vị trí số một.

---

## A. Về đóng góp của AI/RCA

**1. "Truy vết thủ công vẫn tìm ra nguyên nhân, vậy AI để làm gì?"**

Đúng là khi có đủ dữ liệu, lần trace cẩn thận thường đủ. Nghiên cứu cũng cho thấy luật đơn giản rất mạnh (Pham và cs. 2024, `[L-Pham2024ASE]`; Fang và cs. 2025, `[L-Fang2025]`). Trên bài thi của em, script mô phỏng cách làm thủ công đúng 16/16 sự cố, engine cũng đúng 16/16.

Đóng góp của em là ba thứ. Một, dây chuyền tự động từ đầu tới cuối: từ dữ liệu đã thu, tự phát hiện sự cố, tự chỉ ra service gốc, kèm bằng chứng và cơ chế, không cần ai mở dashboard. Hai, trên cùng dữ liệu, engine đúng nhiều hơn hai phương pháp đã công bố là SimpleRCA và BARO, 16 so với 7 trên 16 sự cố, đạt theo phép kiểm đăng ký trước. Ba, một phép đánh giá kiểm lại được, trong đó phần không đạt cũng được công bố.

*Nếu hỏi tiếp "vậy engine có hơn thủ công không?":* không đủ bằng chứng để kết luận khác biệt, cả khi đủ dữ liệu lẫn khi thiếu trace.

**2. "Baseline thủ công là do nhóm tự viết, sao biết không cố tình làm yếu?"**

Kết quả tự trả lời: baseline đó đúng 16/16. Nó được dùng cùng luật quy lỗi về chủ sở hữu mà engine dùng, được lần qua cả hàng đợi và bước xác thực, và cấu hình được khóa trước khi thi. Ngoài ra bảng chính có hai phương pháp do người khác công bố là SimpleRCA và BARO (`[L-BARO]`). Với BARO, em chạy lại trên 90 case công khai và ra đúng số trong bài báo.

**3. "Kết quả có phải chỉ đúng trên hệ thống do nhóm tự dựng và tự gây lỗi?"**

Đây là giới hạn thật. Engine được phát triển trên chính bốn loại lỗi này, nên bài thi chỉ cho thấy kết quả **lặp lại được trên run mới**, không cho thấy engine xử lý được loại lỗi mới. Em giảm rủi ro bằng ba cách: khóa giả thuyết và cấu hình trước khi thi, dùng phiên người học thật từ log công khai, và so với baseline đã công bố. Chạy engine trên bộ dữ liệu công khai RCAEval (`[L-RCAEval]`) là phần mở rộng em **chưa làm**; mới chỉ dùng bộ đó để kiểm rằng BARO được cài đúng.

**4. "16 sự cố có đủ để kết luận không?"**

Đủ để thấy khác biệt lớn, không đủ để thấy khác biệt nhỏ. Mức tối thiểu tính ra được từ công thức. Phép so chỉ đạt khi có đủ nhiều sự cố mà engine đúng còn đối thủ sai, và không có chiều ngược lại: ít nhất 8 trong 16 khi so với các baseline, ít nhất 7 ở giả thuyết chính. So với SimpleRCA và BARO có 9, nên đạt. Ở giả thuyết chính chỉ có 1, nên không đạt.

*Nói thêm:* 16 run không hoàn toàn độc lập, vì 12 run dùng chung một kế hoạch tải. Giá trị p vì thế có thể đẹp hơn thực tế.

**5. "Vì sao không dùng LLM/agent để chẩn đoán cho hiện đại?"**

Đưa LLM **vào trong hệ thống** nằm ngoài phạm vi đã chốt (ADR-006). Lý do: LLM trả lời không lặp lại y hệt giữa các lần chạy (`[L-LLMNondet]`), nên khó kiểm và khó khóa trước khi thi; và cần tài nguyên vượt máy của đề tài. Engine dùng công thức cộng điểm, nên mỗi kết luận tính lại được bằng tay.

*Nếu cần dẫn số:* trên hai bộ đề công khai dành cho LLM, kết quả còn thấp. OpenRCA: mô hình tốt nhất trong bài giải đúng 11,34% sự cố (`[L-OpenRCA]`, https://iclr.cc/virtual/2025/poster/32093). ITBench: agent giải được 11,4% tình huống vận hành (`[L-ITBench]`, https://proceedings.mlr.press/v267/jha25a.html). Phải nói kèm hai điều: đây là số lúc bài công bố năm 2025, mô hình mới hơn đã đạt cao hơn; và đề của họ khác đề của em, nên không so trực tiếp với 16/16 được. Bản arXiv đầu tiên của ITBench ghi 13,8%; dùng số 11,4% của bản chính thức.

*Nếu hỏi tiếp "giờ LLM tự trace được, cần gì engine?":* đây là câu hỏi đúng và em **chưa có số liệu** để trả lời. Nhóm đã viết kế hoạch đo (E9): cho cùng một LLM tìm nguyên nhân, một bên có báo cáo của engine, một bên không, rồi so số token và tỉ lệ đúng. Kế hoạch đang là đề xuất ([ADR-008](../../adr/adr-008-refocus-on-diagnosis-support-v1.md)), chưa chạy. Khi đã có kết quả thì thay đoạn này bằng số thật.

**6. "Top-3 đạt 75% có phải tốt không?"**

Chưa chắc. Bốn loại lỗi có bốn nguyên nhân khác nhau, nên một danh sách cố định, không nhìn dữ liệu, cũng có Top-3 = 75%. Vì vậy chỉ số chính là Top-1 và MRR, và mọi bảng đều in kèm mốc xếp hạng cố định (Top-1 4/16) và mốc ngẫu nhiên (0/16).

**7. "Có người thật dùng thử không?"**

Không. Em không có người tham gia chưa biết hệ thống, nên phần này rút khỏi kế hoạch trước khi thi. Vì vậy em **không** nói engine giúp người nhanh hơn bao nhiêu. Số liệu gần nhất chỉ là mô tả: quy trình thủ công mô phỏng phải mở 3–5 thứ (biểu đồ, trace), còn engine đưa sẵn 2–5 bằng chứng cùng kết luận. Hai con số này đếm hai thứ khác nhau, không trừ cho nhau được.

## B. Về dữ liệu

**8. "Dữ liệu này có thật không hay nhóm tự bịa?"**

Bán thực, tức một phần thật một phần dựng:

- **Thật:** phiên của học viên, phát lại từ log Moodle công khai Unistudium 2022 (1.234 người, 208.109 sự kiện, giấy phép CC BY 4.0, `[L-Unistudium]`). 95,2% dòng log chuyển được sang thao tác trên LMS của em.
- **Mô phỏng:** giảng viên, admin và job lịch, vì không có log công khai cho các vai này.
- **Dựng có kiểm soát:** hệ thống LMS và các lỗi. Phải tự gây lỗi thì mới có đáp án chắc chắn để chấm.

**9. "Sao biết traffic sinh ra giống thật?"**

Em giữ kín 31 ngày cuối của log, rồi so traffic với phần đó. Có hai thước, và em báo cả hai:

- **Thước cũ (v1)**, ngưỡng cố định đặt từ đầu: 0/22 run test đạt. Nhưng chính hai nửa của log thật so với nhau cũng không qua thước này.
- **Thước mới (v2)**, đăng ký trước khi chạy: traffic lệch với log thật có nhiều hơn mức các nhóm ngày thật thường lệch nhau không? 21/22 run test đạt. Run trượt là vì lỗi C2 làm 46% phiên dừng sớm. Hai cách giả lập đơn giản đều trượt thước này.

*Phải nói kèm:* v2 được nghĩ ra sau khi thấy v1 trượt. Nó chứng minh bộ phát trung thành với phiên thật và nhóm ngày được chọn không bất thường, chỉ cho học viên. Nó không chứng minh người học ở Ý giống người dùng LMS của em.

**10. "Log của trường Ý năm 2022 thì liên quan gì LMS của em?"**

Em không nói hai nơi giống nhau. Em dùng log này để traffic có những tính chất khó tự nghĩ ra: phiên rất ngắn xen vài phiên rất dài, khoảng nghỉ không đều, người vào dồn cục, và ngày sát hạn quiz đông gấp 3,7 lần ngày trung bình. Đây là log LMS công khai duy nhất em tìm được vừa tải tự do, vừa ghi tới giây, vừa cho dùng lại. Giới hạn: một trường, 4 khóa, và tải đã được khuếch đại bằng cách chồng 4 ngày.

**11. "Giảng viên gợi ý AI agent đóng vai người dùng, sao không làm?"**

Em chọn hướng khác là phát lại phiên thật, và chứng minh bằng phép đo ở câu 9. Agent chạy trực tiếp có ba vấn đề, đều có số trong bài báo:

- chậm: khoảng 8 giây mỗi bước (bản v2 của UXAgent, `[L-UXAgent]`);
- lệch người thật: 6,05 so với 15,96 thao tác mỗi phiên (`[L-AgentAB]`);
- không lặp lại được y hệt (`[L-LLMNondet]`).

Phương án nhẹ hơn, dùng LLM viết sẵn nhân vật và nội dung một lần, là phần mở rộng và cũng **chưa làm**.

**12. "Tải mấy request mỗi giây có thực tế không?"**

Đo trên hai run khỏe thử ngày 19/11/2026: trung bình khoảng 4,8 request/giây ở ngày thường và 17,8 ở ngày cao điểm, sau khi chồng 4 ngày log. Để so: Fang và cs. (`[L-Fang2025]`) dùng 16,47 request/giây cho bộ dữ liệu mới của họ, và nêu bốn bộ cũ trên hệ Train-Ticket chỉ có 0,14 đến 4,35. Đừng nói "mọi bộ cũ", vì cùng bài đó có bộ tới 61,63.

## C. Về kết quả thi thật

**13. "Giả thuyết chính không đạt. Vậy đề tài thất bại?"**

Giả thuyết chính không được xác nhận, và em báo đúng như vậy. Em kỳ vọng khi thiếu trace, engine sẽ đúng nhiều hơn cách thủ công. Kết quả: còn 10% trace thì 12 so với 11, mất hẳn trace thì 11 so với 10. Mỗi bên chỉ khác một run, trong khi cần bảy.

Kết quả này vẫn cho biết một điều: engine cũng dựa vào trace nhiều hơn em nghĩ. Ở C3, thứ giữ đáp án đúng là một mũi tên trong đồ thị, dựng từ chỉ 1–3 trace. Phần đạt của đồ án nằm ở phép so với SimpleRCA và BARO.

**14. "Engine đúng 16/16, có phải 100% chính xác?"**

16/16 là trên bốn loại lỗi mà engine đã được phát triển cùng, trong một hệ thống, trên một máy. Em chỉ nói "đúng 16/16 trên bốn case này". Khi thiếu dữ liệu nó có trượt: mất metric thì chỉ còn đúng 3/16.

**15. "Học máy trong đề tài nằm ở đâu, và nó có hơn ngưỡng cố định không?"**

Nằm ở khâu phát hiện bất thường. Máy học "bình thường trông thế nào" từ 4 run khỏe, không cần nhãn lỗi. Khâu xếp hạng nguyên nhân là công thức cộng điểm, không học, vì chỉ có bốn loại lỗi thì mô hình học có nhãn sẽ dễ học thuộc đáp án.

Về câu hơn hay không: cả bốn detector, gồm ngưỡng cố định, phát hiện 16/16 và không báo nhầm trên 6 run khỏe. Số liệu không phân biệt được chúng. Isolation Forest, mô hình học máy thuần nhất, còn mở hai sự cố trước khi lỗi bật.

**16. "Làm sao tin nhóm không chỉnh cho đẹp?"**

Cấu hình, giả thuyết, phép kiểm được khóa bằng dấu vân tay sha256 lúc 18:12 ngày 02/12/2026; run test đầu tiên chạy lúc 18:42. Mỗi run ghi lại nó chạy trên đúng bản đã khóa. Run hỏng cũng nằm trong sổ. Sau khi chấm, 1.321 file kết quả được khóa thành một gói. Và nếu có chỉnh cho đẹp thì giả thuyết chính đã không trượt.

**17. "Vì sao C3 khó?"**

Vì nơi thấy triệu chứng khác nơi có nguyên nhân. Nhà cung cấp AI bị chậm, chỉ `ai-worker` gọi nó, nên mọi dấu hiệu nằm ở `ai-worker`. Nhưng nhà cung cấp đó là tài nguyên của `ai`. Bốn baseline điểm bất thường chọn nơi lệch nhất nên chọn sai cả 4 run. Engine đúng nhờ tra bảng chủ sở hữu và nhờ đồ thị; `base-manual-auto` cũng đúng nhờ cùng bảng đó.

**18. "Điểm yếu lớn nhất của đồ án là gì?"**

Chọn hai hoặc ba trong số này để nói:

- Bài thi dùng đúng bốn loại lỗi mà engine được phát triển cùng, và chưa thử trên dữ liệu của người khác.
- 16 run, không độc lập hoàn toàn; chỉ thấy được khác biệt lớn.
- Một phần tải của bài thi trùng ngày log với lúc phát triển (13 run trùng 2/4 ngày, 7 run trùng 1/4 ngày). Phát hiện sau khi đã chạy, ghi là sai lệch, chưa đo được ảnh hưởng.
- Detector gần như mù với lỗi chỉ gây chậm khi mất metric.
- Bản đăng ký chưa có người thứ hai trong nhóm xác nhận.

**19. "Áp dụng cho hệ thống khác thì cần gì?"**

Cần bốn thứ: hệ thống phát metric, trace, log theo chuẩn OpenTelemetry; danh sách service ứng viên; bảng ghi tài nguyên nào thuộc service nào; và vài run khỏe để học mức bình thường. Đây là suy luận từ thiết kế. Em **chưa thử** trên hệ thống nào khác, nên không hứa độ chính xác sẽ giữ nguyên.

**20. "Hệ thống này có chạy cảnh báo thời gian thực không?"**

Chưa. Mọi phân tích chạy **sau khi run kết thúc**, trên dữ liệu đã lưu ra file. Cách tính thì vẫn như đang chạy trực tiếp: mỗi cửa sổ chỉ dùng dữ liệu tới lúc cửa sổ đó đóng, cộng thêm 10 giây chờ. Vì vậy "phát hiện sau 81,8 giây" là tính theo mốc thời gian của dữ liệu, không phải đo trên một hệ thống đang canh. Muốn chạy thật thì phải làm thêm phần đọc dữ liệu liên tục.

---

## Tóm tắt

- Nói được: dây chuyền tự động đúng 16/16 trên bốn case; đạt so với SimpleRCA và BARO; đánh giá đăng ký trước, công bố cả phần không đạt; traffic học viên là phiên thật.
- Không nói được: hơn thủ công, bền hơn khi thiếu dữ liệu, học máy giảm báo động giả, giúp người nhanh hơn X phút.
- Phần chưa làm (RCAEval, thử với người, LLM viết nhân vật, thử với LLM chẩn đoán) thì nói là chưa làm.
- Kết quả trên LLM, nếu sau này có, không được nói thành kết quả trên người.
