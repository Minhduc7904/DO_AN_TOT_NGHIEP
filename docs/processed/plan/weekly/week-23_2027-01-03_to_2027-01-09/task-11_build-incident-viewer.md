# Task tuần: API và trang web xem sự cố

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-11_build-incident-viewer` |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Trạng thái | Chờ review |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Trung bình |
| Hạn dự kiến | Trước task-08 |
| Nhánh thực hiện | `feat/week-23/task-11-build-incident-viewer` |

## Yêu cầu và phạm vi

### Cần thực hiện

[Mô tả đề tài](../../../description/Mo_ta_de_tai_DATN_260811_125322_day_du.md) mục 8 hứa "Backend API và dashboard hỗ trợ developer/SRE xem incident và bằng chứng". Phần này chưa có. Làm nấc 0 đến nấc 4 của [kế hoạch incident viewer](../../incident-viewer-plan-v1.md):

- API chỉ đọc trên các file mà lệnh `analyze` đã ghi;
- trang danh sách sự cố, có bộ lọc theo service;
- trang của một sự cố, đọc từ trên xuống: Kết luận, Diễn biến, Chi tiết service, Phương pháp khác, Nguồn dữ liệu;
- dữ liệu mẫu trong Git để máy nào cũng mở được;
- test và README.

### Không thực hiện

- Không sửa engine, cấu hình, gói `final-results-v1`. Không tính lại điểm hay hạng.
- Không giám sát trực tiếp, không có nút chạy phân tích hay tiêm lỗi.
- Kịch bản demo, mục trong báo cáo, slide (nấc 5): làm ở task-08, task-03, task-07.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: [kế hoạch incident viewer](../../incident-viewer-plan-v1.md); output pipeline của final test (ngoài Git, chỉ cần khi chép dữ liệu mẫu).
- Người hoặc phần việc cần phối hợp: không.
- Rủi ro/giả định: code phải nằm trong `final-test-v1/` vì `freeze.mjs check` chỉ cho thêm file ở đó và ở `docs/`. CI không chạy `pytest`, kiểm kiểu và build của phần này nên phải chạy tay.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| API và trang web | Code | [`final-test-v1/incident-viewer/`](../../../../../aiops-platform/training/evaluations/final-test-v1/incident-viewer/README.md) |
| Kế hoạch | Docs | [`incident-viewer-plan-v1.md`](../../incident-viewer-plan-v1.md) |

## Definition of Done

- [x] Trang mở được chỉ bằng một lệnh Python, không cần Node, không có yêu cầu nào ra ngoài máy.
- [x] Năm sự cố mẫu khớp bảng nghiệm thu mục 9.2 của kế hoạch; toàn bộ final test ra 22 lần phân tích, 18 sự cố, 6 lần không có sự cố.
- [x] Sơ đồ và dòng thời gian vẽ đúng ở cả 18 sự cố: số mũi tên lỗi lan khớp đường lan truyền engine ghi, đoạn engine dùng khớp `window` của file kết quả.
- [x] Test Python, test hàm định dạng, kiểm kiểu, build và `ruff` đều đạt; build lại không đổi file nào trong `static/`.
- [x] `freeze.mjs check --allow-test-runs` và `freeze_results.py check --hashes-only` không lỗi.
- [x] Review độc lập: mọi must-fix đã sửa, gồm cả nấc 4.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#172](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/172).
- Kết quả review: agent review độc lập (30/12/2026). Vòng 1 có 4 must-fix về câu chữ và số trên trang, đã sửa; vòng 2 không còn must-fix. Vòng 3 (nấc 4) có 2 must-fix về câu chữ, đã sửa và tự đối chiếu lại với code engine. Vòng 4 (bản thiết kế lại) có 3 must-fix: một câu giải thích điểm sai với C6, service đang chọn bị mang sang phần khác, tiêu đề Đường lan nói như thể lỗi chỉ lan theo một đường; đã sửa. Vòng 5 thử lại đúng các ca đó: không còn must-fix, các góp ý nhỏ đã sửa. Vòng 6 (bản dựng lại bằng skill impeccable) có hai agent: agent duyệt thiết kế nêu 8 điểm, agent duyệt code nêu 10 điểm, nặng nhất là trang trắng xoá khi đổi số hàng của hình diễn biến; tất cả đã sửa và chạy lại đúng các ca đó. Chờ Bách.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 30/12/2026 — lập card, làm nấc 0 đến nấc 3, mở PR #172; làm thêm nấc 4, rồi thiết kế lại giao diện theo yêu cầu của Bách. Bản tách thành năm màn bị chê xấu và mất cái nhìn chung, nên dựng lại thành một trang bằng skill impeccable; Bách chọn hướng "Quen thuộc" trong các bản phác.
- Ghi chú/tồn đọng: nấc 5 của kế hoạch. Chưa thử khi ngắt mạng thật và trên máy khác; nên thử ở task-08.
