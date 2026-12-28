# Giải thích đồ án, bản v2

Folder này giải thích lại toàn bộ đồ án bằng lời dễ hiểu, để **tự hiểu, viết báo cáo và bảo vệ**. Đây là tài liệu giải thích, không phải tài liệu gốc: khi cần con số hoặc quyết định chính xác, mở tài liệu gốc được dẫn ở đầu mỗi file.

**Trạng thái:** soát và viết lại toàn bộ ngày 28/12/2026, theo `main` ở `1385e19`. Nội dung tới hết tuần 22 và task đầu của tuần 23 trong plan v0.4.

**Khi các nguồn mâu thuẫn nhau**, tin theo thứ tự: code và kết quả đo thật → bản đăng ký trước và freeze manifest → ADR-007, ADR-006 → plan v0.4 → ADR-001 đến ADR-005 → tài liệu kiến trúc → ghi chú này. Chi tiết: [`11`](11-reading-guide.md) mục 1.

## Bắt đầu từ đâu

| Bạn cần | Đọc |
| --- | --- |
| Hiểu đồ án trong 10 phút | [`01`](01-project-overview.md) mục 0–3 và 7 |
| Chuẩn bị báo cáo tiến độ hoặc slide | [`18`](18-progress-summary-to-week-19.md), rồi [`20`](20-week-20-final-test-results.md) |
| Hiểu công cụ tìm nguyên nhân hoạt động ra sao | [`16`](16-week-18-rca-engine-and-m4.md) mục 1–3 |
| Trả lời "AI giúp gì khi thủ công vẫn tìm ra?" | [`08`](08-ai-rca-design.md) mục 7, [`20`](20-week-20-final-test-results.md), [`research-defense/`](research-defense/README.md) |
| Trả lời "dữ liệu có thật không?" | [`12`](12-week-13-15-semi-real-workload.md), [`research-defense/02`](research-defense/02-semi-real-data.md) |
| Hiểu một con số thống kê (p, Holm, khoảng tin cậy, MRR…) | [`02`](02-basic-concepts.md) Nhóm 8 |
| Gặp từ hoặc tên lạ | [`02`](02-basic-concepts.md) (khái niệm), [`10`](10-naming-cheatsheet.md) (tên trong code) |
| Tự dựng hệ thống (Gate R điều kiện 5) | [`06`](06-stack-and-workflows-guide.md), [runbook tái lập](../guides/reproducibility-runbook-v1.md) |

## Thứ tự đọc đầy đủ

```text
Nền tảng:     01 tổng quan → 02 khái niệm → 03 tái cấu trúc → 04 kiến trúc → 05 quan sát
              → 06 tự dựng stack
Thiết kế:     07 thuật ngữ thực nghiệm → 09 case và workload → 08 AI/RCA
Đã làm:       12 workload → 13 gây lỗi, dữ liệu → 14 phát hiện → 15 đồ thị, baseline → 16 engine
Thi thật:     17 niêm phong → 19 chạy thi → 20 kết quả → 21 phân tích lỗi → 22 bàn giao
Ôn lại:       18 tổng kết → research-defense/
```

Hai file 10 và 11 dùng để tra cứu, không cần đọc theo thứ tự. Thiếu thời gian thì đọc phần "Đọc nhanh trong một phút" ở đầu các file 12–17 và 19–22.

## Danh sách file

### Phần A. Nền tảng và thiết kế (01–11)

| File | Nội dung |
| --- | --- |
| [`01`](01-project-overview.md) Tổng quan | Bài toán, cách giải, diễn biến từ giữa kỳ tới nay, kết quả, việc còn lại |
| [`02`](02-basic-concepts.md) Khái niệm nền | Microservice, hàng đợi, token, telemetry, Docker; Nhóm 8 là thống kê và học máy |
| [`03`](03-refactor-v1-to-v2.md) Tái cấu trúc | Vì sao testbed đổi từ v1 sang v2, đổi những gì |
| [`04`](04-testbed-architecture.md) Kiến trúc testbed | 11 runtime, cách chúng gọi nhau, chỗ nào che hoặc làm muộn nguyên nhân |
| [`05`](05-observability.md) Quan sát | Hệ thống phát ra dữ liệu gì, đi đâu, đọc thế nào, thiếu gì |
| [`06`](06-stack-and-workflows-guide.md) Tự dựng stack | Từng bước dựng, giải thích W1–W7 kèm trace thật |
| [`07`](07-experiment-concepts.md) Thuật ngữ thực nghiệm | Workload, fault, ground truth, run, campaign, hold-out, đăng ký trước |
| [`08`](08-ai-rca-design.md) Thiết kế AI/RCA | Vì sao engine được thiết kế như vậy; baseline, cách chấm, RQ1–RQ6, E1–E8 |
| [`09`](09-cases-and-workload.md) Case và workload | Bảy case C1–C7, vì sao chọn bốn, bốn case đó ra kết quả gì; workload thiết kế và workload đã chạy |
| [`10`](10-naming-cheatsheet.md) Bảng tra tên | Tên service, dependency, queue, metric, mã lỗi, biến môi trường, config |
| [`11`](11-reading-guide.md) Lộ trình tài liệu gốc | Tài liệu gốc nào còn hiệu lực, tài liệu nào đã cũ |

### Phần B. Đã làm gì, đo được gì (12–22)

| File | Tuần plan | Nội dung |
| --- | --- | --- |
| [`12`](12-week-13-15-semi-real-workload.md) | 13–15 | Biến log Moodle thật thành tải; đo độ giống thật; sức chịu tải |
| [`13`](13-week-14-15-faults-runner-pilot-dataset.md) | 14–15 | Gây lỗi, đáp án, chống lộ đề, chạy thí nghiệm tự động, Gate M3 |
| [`14`](14-week-16-anomaly-detection.md) | 16 | Bốn detector, cửa sổ 30 giây, mở incident, chọn detector |
| [`15`](15-week-17-graph-and-rca-baselines.md) | 17 | Đồ thị phụ thuộc, bộ chấm, bảy baseline |
| [`16`](16-week-18-rca-engine-and-m4.md) | 18 | Engine năm thành phần điểm, bằng chứng, Gate M4 |
| [`17`](17-week-19-freeze-and-preregistration.md) | 19 | Niêm phong, đăng ký trước, bộ thi 22 lần chạy |
| [`19`](19-week-19-test-campaign-and-analysis.md) | 19 | Chạy thi, chạy và soát thủ tục chấm |
| [`20`](20-week-20-final-test-results.md) | 20 | **Kết quả thi thật** E1–E5, E8 |
| [`21`](21-week-21-error-analysis-and-freeze.md) | 21 | Vì sao trượt, giới hạn, Gate M5, đóng băng kết quả |
| [`22`](22-week-22-release-and-thesis-preparation.md) | 22–23 | Mốc phát hành, runbook, demo, chuẩn bị báo cáo |
| [`18`](18-progress-summary-to-week-19.md) | 13–23 | **Tổng kết tiến độ**, dàn ý slide, câu dễ bị hỏi |

### Phần C. Hỗ trợ

| Mục | Nội dung |
| --- | --- |
| [`research-defense/`](research-defense/README.md) | Nghiên cứu đứng sau ADR-007, câu hỏi phản biện, tài liệu tham khảo |
| [`document-code-mismatches.md`](document-code-mismatches.md) | Danh sách chỗ tài liệu lệch code phát hiện khi viết bộ này (mục 1–49) |
| [`reading-schedule-and-progress-report.md`](reading-schedule-and-progress-report.md) | Lịch đọc cả bộ từ 28 tới 30/12/2026, câu tự kiểm tra, khung báo cáo tiến độ 6–7 phút |

## Quy ước chung

- Mỗi file có phần đọc nhanh hoặc tóm tắt, và **Câu hỏi tự kiểm tra** ở cuối. Đáp án ẩn, bấm để mở.
- Kết quả nghiên cứu ghi nguồn dạng "tên + năm + link" kèm khóa `[L-…]` của [`literature-matrix-v1`](../plan/literature-matrix-v1.md), để dùng lại khi viết báo cáo.
- Phép kiểm không đạt luôn viết là **"không đủ bằng chứng để kết luận khác biệt"**. Không viết "ngang nhau", "tương đương" hay "tốt hơn".
- Folder cũ [`weekly-explanations/`](../weekly-explanations/) viết cho testbed v1 (tuần 1–10), giữ làm lịch sử. File cũ nào còn dùng được: [`11`](11-reading-guide.md) mục 5.

## Lịch sử cập nhật

| Ngày | Nội dung |
| --- | --- |
| 17/11/2026 | Viết file 01–11 và `research-defense/` sau tái cấu trúc |
| 03/12/2026 | Thêm file 12–18 cho tuần 13 tới đầu tuần 19 |
| 04/12/2026 | Thêm file 19 (thi thật và soát) |
| 07/12/2026 | Thêm file 20 (kết quả) và 21 (phân tích lỗi, đóng băng) |
| 09/12/2026 | Thêm file 22 (mốc phát hành, chuẩn bị báo cáo) |
| 28/12/2026 | Soát và viết lại toàn bộ cho dễ hiểu: đưa kết quả thật vào thân bài thay cho các banner "Cập nhật"; thêm Nhóm 8 (thống kê, học máy) vào file 02; tách danh sách chỗ lệch ra file riêng |
| 28/12/2026 | Thêm lộ trình đọc và khung báo cáo tiến độ |

Danh sách chỗ lệch trước đây nằm ở cuối README này. Tài liệu nào ghi "README mục 35" thì xem mục 35 của [`document-code-mismatches.md`](document-code-mismatches.md); số mục giữ nguyên.
