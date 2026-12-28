# Kế hoạch đo E9 v1 — LLM chẩn đoán có và không có báo cáo của engine

> **Trạng thái:** **Nháp, chưa chốt, chưa chạy lượt nào.** Chỉ có hiệu lực khi [ADR-008](../adr/adr-008-refocus-on-diagnosis-support-v1.md) được chấp nhận và mục 9 đã điền đủ.
>
> **Vị trí:** nghiên cứu bổ sung, đề xuất ngày 28/12/2026, **sau khi** đã biết kết quả final test. Không thuộc [bản đăng ký trước](final-test-preregistration-v1.md) và không thuộc gói `final-results-v1`.

## 1. Câu hỏi và giả thuyết

**Câu hỏi:** khi LLM tìm nguyên nhân sự cố, đưa thêm báo cáo của engine có làm LLM tốn ít công hơn mà không giảm độ đúng không?

| Mã | Giả thuyết | Vai trò |
| --- | --- | --- |
| H9.1 | Khi đủ dữ liệu, LLM có báo cáo dùng **ít token hơn** để tới kết luận | **Chính, kiểm định** |
| H9.2 | Khi đủ dữ liệu, tỉ lệ đúng Top-1 của LLM khác nhau giữa có và không có báo cáo | Phụ, kiểm định |
| H9.3 | Khi báo cáo của engine sai, LLM bị kéo theo câu trả lời sai | Chỉ mô tả |

Chọn token làm thước đo chính vì nó tính cả phần đọc báo cáo và không phụ thuộc tốc độ mạng hay tải của nhà cung cấp. Giảm token chỉ được coi là có ích khi đọc **cùng** tỉ lệ đúng.

## 2. Các nhóm so sánh

| Nhóm | Được dùng |
| --- | --- |
| **A** | Công cụ truy vấn metric, trace, log |
| **B** | Như A, cộng báo cáo của engine, ghi rõ "đây là gợi ý, có thể sai" |
| Mốc tham chiếu | Kết quả đã có của engine và `base-manual-auto`, lấy từ gói, không chạy lại |

A và B dùng **cùng** mô hình, câu lệnh, công cụ, giới hạn và phần mô tả hệ thống. Khác biệt duy nhất là báo cáo của engine.

**Bảng chủ sở hữu tài nguyên phải đưa cho cả hai nhóm.** Ở C3, engine và `base-manual-auto` đúng nhờ bảng này (findings F1). Chỉ đưa cho B thì phép so sánh đo tác dụng của bảng, không phải của engine.

## 3. Dữ liệu

| Bộ | Sự cố | Dùng để |
| --- | --- | --- |
| Validation | 4 run lỗi (mỗi case một run) | Chạy thử, sửa câu lệnh và công cụ, ước lượng chi phí |
| Test, đủ dữ liệu (`rq4-full`) | 16 | H9.1, H9.2 |
| Test, còn 10% trace (`rq4-trace-keep10`) | 15 | H9.3 |

- Ở mức 10% trace chỉ có 15 sự cố, vì `test-c4-normal-mixed-r2` không có sự cố nào khớp nên không có báo cáo để đưa cho B. Trong 15 báo cáo, 3 báo cáo xếp sai hạng 1 (C3, lần lặp 3–5) ([báo cáo robustness](final-test-robustness-ablation-report-v1.md)).
- LLM đọc đúng dữ liệu mà engine đã đọc ở cùng điều kiện. Không chạy lại testbed.
- Dữ liệu thô không có trong Git. Người chạy phải có bản gốc và kiểm sha256 theo manifest trước khi dùng.

## 4. Chống lộ đáp án

Một lượt vi phạm bất kỳ điểm nào dưới đây là không hợp lệ.

1. **Ẩn tên run.** `run_id` như `test-c3-normal-mixed-r2` chứa tên lỗi. Đổi thành mã ngẫu nhiên ở mọi nơi LLM thấy: tên file, đường dẫn, nội dung báo cáo, thông báo lỗi. Bảng đối chiếu để ngoài thư mục LLM đọc được.
2. **Bỏ trường tiết lộ:** `run_id`, `case_id`, `scenario_id`, `fault_type`, ground truth, cấu hình gây lỗi, lịch bật và tắt lỗi.
3. **Cô lập.** Mỗi lượt là một phiên mới, không có bộ nhớ, không có web, không đọc được repo. LLM chỉ gọi được công cụ ở mục 5.
4. **Quét tự động** toàn bộ đầu vào, gồm báo cáo của engine, tìm các chuỗi cấm trước khi chạy.
5. **Repo công khai** nên mô hình có thể đã học tài liệu này. Ghi ngày cắt dữ liệu huấn luyện của mô hình và nêu đây là giới hạn.

## 5. Nhiệm vụ của LLM

- **Đầu vào:** triệu chứng và khoảng thời gian của sự cố (giống nhau ở A và B), sơ đồ service, bảng chủ sở hữu, danh sách 10 service ứng viên.
- **Công cụ chỉ đọc:** xem danh sách metric; truy vấn metric; tìm trace; xem một trace; tìm log. Mỗi kết quả có giới hạn độ dài như nhau ở hai nhóm.
- **Đầu ra:** một service là nguyên nhân gốc, hoặc `không xác định`; kèm bằng chứng đã dùng. `không xác định` tính là không đúng và được đếm riêng.
- **Giới hạn mỗi lượt:** số lần gọi công cụ, số token và thời gian (chốt ở mục 9). Chạm giới hạn mà chưa trả lời thì tính là không đúng, giữ nguyên số token đã dùng.

## 6. Số lượt chạy

| Phần | Phép tính | Số lượt |
| --- | --- | --- |
| Đủ dữ liệu | 16 sự cố × 2 nhóm × 3 lần | 96 |
| Còn 10% trace | 15 sự cố × 2 nhóm × 3 lần | 90 |
| **Tổng cho một mô hình** | | **186** |

- Chạy 3 lần vì LLM có thể trả lời khác nhau giữa các lần (`[L-LLMNondet]`).
- Trộn ngẫu nhiên thứ tự A và B bằng seed đã chốt, không chạy hết A rồi mới tới B.
- Thiếu thời gian hoặc kinh phí thì bỏ phần 10% trace trước. Khi đó không được kết luận gì về lúc engine sai.

## 7. Thước đo

| Thước đo | Cách tính | Vai trò |
| --- | --- | --- |
| **Token** | Token vào cộng token ra của cả lượt, gồm báo cáo của engine; ghi riêng token đọc từ bộ nhớ đệm | Chính |
| **Đúng Top-1** | Service trả lời trùng `root_cause_service`; chấm bằng script sau khi mọi lượt đã xong | Phụ |
| Số lần truy vấn | Số lần gọi công cụ | Mô tả |
| Thời gian | Từ lúc gửi câu hỏi tới lúc có câu trả lời | Mô tả |
| Bị kéo theo | Ở báo cáo sai: số lượt B trả lời đúng service sai mà báo cáo nêu, đặt cạnh số lượt A cùng trả lời như vậy | Mô tả |
| Ổn định | Số sự cố mà 3 lần cho cùng câu trả lời | Mô tả |

Thời gian của B báo hai số: chỉ LLM, và LLM **cộng thời gian engine tạo báo cáo** ([báo cáo runtime](final-test-runtime-report-v1.md)). Không so thời gian của LLM với thời gian của người.

## 8. Phân tích

- **Đơn vị là sự cố (n = 16), không phải lượt chạy.** Ba lần lặp gộp thành một giá trị: trung vị với token; đa số với đúng/sai.
- **H9.1:** Wilcoxon signed-rank ghép cặp, hai phía, α = 0,05; kèm trung vị của tỉ lệ B/A và khoảng tin cậy bootstrap 95%.
- **H9.2:** McNemar exact, hai phía, α = 0,05. Với 16 sự cố, phép kiểm này chỉ thấy được khác biệt lớn.
- **H9.3** và mọi kết quả ở mức 10% trace: bảng theo từng sự cố, không kiểm định.
- Luôn báo cả bốn case riêng.

| Kết quả | Được viết |
| --- | --- |
| H9.1 đạt và B không đúng ít hơn A | "Trên 16 sự cố này, với mô hình này, báo cáo của engine làm LLM dùng ít token hơn" |
| H9.1 đạt nhưng B đúng ít hơn A | Nêu cả hai số, không viết là có ích |
| H9.1 không đạt | "Không đủ bằng chứng để kết luận khác biệt" |

**Không được viết:** "giúp kỹ sư nhanh hơn"; "LLM tương đương con người"; "engine hơn LLM nói chung".

### Giới hạn đã biết trước

- Khi đủ dữ liệu, engine đúng 16/16 và B có thể chỉ chép lại hạng 1. Vì vậy phải đọc cùng phần báo cáo sai (H9.3).
- Bốn loại lỗi là bốn loại mà engine được phát triển cùng. LLM cũng có thể đúng gần hết, khi đó độ đúng không phân biệt được hai nhóm.
- 16 run không hoàn toàn độc lập, vì có run dùng chung kế hoạch tải.
- Chỉ có 3 báo cáo sai, đều thuộc C3.
- Kết quả gắn với một phiên bản mô hình. Nhà cung cấp có thể đổi hoặc gỡ mô hình, nên phải lưu toàn bộ bản ghi của mỗi lượt.

## 9. Phải điền trước khi chạy trên test

- [ ] Tên và phiên bản chính xác của mô hình; ngày cắt dữ liệu huấn luyện; tham số gọi.
- [ ] Câu lệnh, mô tả công cụ và phần mô tả hệ thống, kèm sha256.
- [ ] Giới hạn token, số lần gọi công cụ và thời gian mỗi lượt.
- [ ] Seed trộn thứ tự.
- [ ] Mẫu báo cáo của engine đưa cho B, đã qua quét chuỗi cấm.
- [ ] Kết quả chạy thử trên 4 run validation và chi phí ước tính cho 186 lượt.
- [ ] Mức chi phí tối đa được duyệt.
- [ ] Người chạy, người duyệt, ngày và commit chốt.

Sau khi chốt, không sửa câu lệnh hay công cụ theo kết quả test. Lượt lỗi kỹ thuật (mất mạng, nhà cung cấp báo lỗi) được chạy lại và ghi trong nhật ký; lượt trả lời sai **không** được chạy lại.

## 10. Nơi lưu và an toàn

- Script, cấu hình, nhật ký và kết quả tổng hợp: `docs/thesis/llm-study/`, tạo khi bắt đầu làm. Không thêm file vào `aiops-platform/` hay gói `final-results-v1`.
- Không commit khóa API. Khóa đọc từ biến môi trường.
- Dữ liệu gửi cho nhà cung cấp LLM phải được quét token, mật khẩu, email và thông tin cá nhân trước.
- Số của E9 trong báo cáo cần nguồn macro riêng; `thesis_sources.py` hiện chỉ đọc gói `final-results-v1`.
