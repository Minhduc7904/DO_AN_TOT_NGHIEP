# ADR-008 — Đặt trọng tâm vào hỗ trợ chẩn đoán và thêm nghiên cứu bổ sung với LLM

| Trường | Nội dung |
| --- | --- |
| Trạng thái | **Đề xuất** — chờ Bách và giảng viên hướng dẫn xác nhận. Chưa được chấp nhận thì các quyết định cũ vẫn có hiệu lực |
| Ngày đề xuất | 28/12/2026 (tuần 22 theo lịch) |
| Bổ sung cho | [ADR-007](adr-007-semi-real-workload-and-ai-evidence-v1.md) (thêm bằng chứng E9); [ADR-006](adr-006-trim-project-scope-v1.md) mục 3 (đối chứng thủ công) |
| Thay thế một phần nếu được chấp nhận | ADR-006 mục 5, chỉ riêng câu "agent LLM ngoài phạm vi" và chỉ khi LLM là đối tượng thí nghiệm; quyết định "dừng ở MVP" ngày 09/12/2026 trong [overview tuần 23](../plan/weekly/week-23_2027-01-03_to_2027-01-09/weekly-overview.md), chỉ cho E9 |
| Kế hoạch đo | [llm-diagnosis-study-protocol-v1](../architecture/llm-diagnosis-study-protocol-v1.md) |

## Bối cảnh

1. **Giả thuyết chính (E3) không đạt.** Khi thiếu trace, không đủ bằng chứng để kết luận khác biệt giữa engine và `base-manual-auto` ([findings](../architecture/final-test-findings-v1.md)). Khi đủ dữ liệu, cả hai cùng đúng 16/16. Số liệu hiện có không trả lời được câu "engine giúp ích gì cho người chẩn đoán".
2. **RQ6 đã hỏi về thời gian và công sức chẩn đoán từ trước**, nhưng phần đo với người (E7) ra khỏi kế hoạch ngày 19/11/2026 vì không có người tham gia hợp lệ. E4 chỉ đếm số thứ phải mở và chỉ là mô tả.
3. **Con người vẫn tìm được phần lớn nguyên nhân, nhưng tốn công.** Zhou và cs. (`[L-Zhou2021]`) tái hiện 22 lỗi microservice: người tham gia không xử lý được 2 lỗi trong giới hạn thời gian của nghiên cứu; khảo sát công nghiệp trong cùng bài cho thấy thời gian xử lý tăng theo số microservice liên quan. Vì vậy câu hỏi hợp lý là "đỡ tốn công bao nhiêu", không phải "con người có tìm ra không".
4. **Người vận hành ngày càng giao việc truy vết cho LLM.** Kết quả công bố cho thấy việc này còn khó: mô hình tốt nhất trong bài OpenRCA giải đúng 11,34% sự cố (`[L-OpenRCA]`, số lúc công bố năm 2025). KRCA (`[L-KRCA]`) là một hệ thống công nghiệp dùng agent LLM và báo cáo giảm thời gian chẩn đoán, đo trước và sau khi triển khai. Đề của các bài này khác testbed của đồ án, nên không so số trực tiếp được.

## Quyết định đề xuất

### 1. Trọng tâm trình bày

- Hệ thống là **công cụ hỗ trợ chẩn đoán**, không phải đối thủ của người vận hành. Điều này khớp tên đề tài đã đăng ký ("hỗ trợ phân tích nguyên nhân sự cố").
- **RQ6 là câu hỏi trọng tâm** của phần mở đầu, thảo luận và kết luận. RQ1–RQ5 giữ nguyên nội dung và kết quả.
- Không đổi tên đề tài.

### 2. Thêm bằng chứng E9: LLM chẩn đoán có và không có báo cáo của engine

> Khi dùng LLM để tìm nguyên nhân sự cố, đưa thêm báo cáo của engine có làm LLM tốn ít công hơn mà không giảm độ đúng không?

- **A:** LLM tự truy vấn metric, trace, log.
- **B:** như A, có thêm báo cáo của engine.
- Kết quả đã có của engine và `base-manual-auto` là mốc tham chiếu.

LLM ở đây là **đối tượng thí nghiệm**. Không đưa LLM vào engine, không làm MCP server, không thêm tính năng LLM vào sản phẩm.

### 3. E9 là nghiên cứu bổ sung, đặt ra sau khi đã biết kết quả

- Báo cáo ghi rõ: E9 được đề xuất ngày 28/12/2026, sau khi gói `final-results-v1` đã khóa. E9 không thuộc bản đăng ký trước của final test.
- Kế hoạch đo của E9 phải được chốt **trước lượt chạy LLM đầu tiên trên run test**.
- E9 không thay thế và không làm mờ kết quả E3. Chương kết quả vẫn nêu E3 không đạt.
- Kết quả E9 được báo cáo dù engine có ích, không có ích hay gây hại.

### 4. Không gọi LLM là "con người"

- E9 đo LLM. Không suy ra "giúp kỹ sư nhanh hơn" từ E9.
- E7 vẫn ở trạng thái không làm, chuyển vào hướng phát triển.

### 5. Không chạm phần đã khóa

- Không sửa protocol, bản đăng ký trước, dataset, engine hay file nào trong gói `final-results-v1`.
- Kết quả, script và cấu hình của E9 nằm ngoài gói, ở `docs/thesis/llm-study/`. Sau freeze, `freeze.mjs` chỉ cho đổi một số đường dẫn, trong đó có `docs/`.

## Hệ quả

| Nếu | Thì |
| --- | --- |
| Được chấp nhận | Bách giao task cho E9, chốt protocol, chạy thử trên validation rồi mới chạy test. Báo cáo có thêm một mục riêng cho E9 |
| Chỉ chấp nhận mục 1 | Viết báo cáo với RQ6 làm trọng tâm; E9 vào hướng phát triển |
| Không được chấp nhận | Hoàn tác các ghi chú trỏ về ADR này; phạm vi giữ như ADR-006 và ADR-007 |

**Chi phí và rủi ro:** cần dữ liệu thô của các run (không có trong Git), cần viết công cụ truy vấn cho LLM, tốn tiền gọi mô hình, và lấy thời gian của việc viết báo cáo. E9 trễ thì cắt E9, không lùi báo cáo.

## Phương án đã cân nhắc

- **Giữ nguyên cách trình bày:** không trả lời được câu "vậy hệ thống giúp gì".
- **Khôi phục E7 với người thật:** đo đúng đối tượng hơn, nhưng vẫn chưa có người tham gia hợp lệ.
- **Thêm lỗi khó hơn cho tới khi engine thắng:** chọn đề theo kết quả mong muốn, làm mất giá trị của đánh giá.
- **Dùng LLM và gọi đó là "truy vết thủ công":** sai đối tượng đo.

## Cần xác nhận

- [ ] Bách đồng ý trọng tâm mới (mục 1).
- [ ] Bách đồng ý làm E9 và ngoại lệ với quyết định "dừng ở MVP" (mục 2).
- [ ] Giảng viên hướng dẫn đồng ý với mục 1 và 2.
