# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Người làm đồ án mở trang trên máy chiếu trong buổi bảo vệ, vừa bấm vừa nói; hội đồng ngồi xa và nhìn lên màn chiếu. Việc cần làm: cho hội đồng thấy engine nghi service nào và vì sao, trên kết quả thật.

Người xem thứ hai: người đọc kỹ từng sự cố trên laptop.

## Product Purpose

Hiện kết quả phân tích nguyên nhân gốc (RCA) đã chạy xong của hệ thống LMS thử nghiệm: danh sách sự cố, service bị nghi số 1, bằng chứng, đường lỗi lan, diễn biến theo thời gian, xếp hạng, so với phương pháp khác và với đáp án thí nghiệm. Thành công là mở một sự cố ra, người xem nói lại được engine nghi service nào và vì sao.

## Positioning

Engine không chỉ nêu tên service: nó đi từ triệu chứng ở nơi gọi về service sở hữu chỗ hỏng, và mỗi nghi ngờ đều kèm số đo lúc bình thường, số đo lúc sự cố và cách tính điểm.

## Operating Context

Chạy trên máy cá nhân, không cần mạng, đọc file kết quả có sẵn. Màn chiếu thường mất tương phản và chữ nhỏ không đọc được từ xa.

## Capabilities and Constraints

- Không giám sát trực tiếp, không gọi là "realtime".
- Viết "nghi ngờ", không viết "nguyên nhân là". Điểm dùng để xếp hạng, không phải xác suất, không đổi ra phần trăm.
- Mười service được xếp hạng; gateway không được xếp hạng.
- Đường lan là một đường rõ nhất do engine suy ra, service khác vẫn có thể bị ảnh hưởng.
- Độ trễ p95 chỉ biết theo khoảng.
- Phải giữ đủ tính năng: danh sách và lọc, bằng chứng, điểm từng phần, sơ đồ service, dòng thời gian, xếp hạng, lời gọi, phương pháp khác, đáp án thí nghiệm, nguồn dữ liệu.
- React, TypeScript, Vite; không tải gì từ ngoài máy.
- Chữ tiếng Việt, câu ngắn, từ thường dùng.

## Evidence on Hand

18 sự cố thật của lần phân tích `rq4-full`: 6 nghi ai, 4 course, 4 identity, 4 media. Hai sự cố không được ghép với lỗi đã tạo nên không chấm đúng sai. Không có sự cố nào mà engine trả "không đủ bằng chứng"; không dựng số liệu giả.

## Product Principles

- Kết luận và lý do đứng trước, hình và số liệu đỡ cho nó.
- Mỗi lúc chỉ một chỗ nổi nhất; chi tiết mở ra khi cần, không bị cắt bỏ.
- Hình phải tự nói được ý chính, không bắt người xem đọc chú giải trước.
- Không nói quá những gì engine biết.

## Accessibility & Inclusion

Dùng được bằng bàn phím; chữ thường tương phản từ 4,5:1; thông tin không chỉ dựa vào màu.
