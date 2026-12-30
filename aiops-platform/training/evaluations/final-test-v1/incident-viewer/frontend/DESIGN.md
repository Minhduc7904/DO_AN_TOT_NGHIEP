---
name: Incident viewer
description: Trang xem kết quả RCA, đọc được từ xa trên máy chiếu
colors:
  suspect: "#d92d20"
  suspect-deep: "#b42318"
  suspect-soft: "#fef1f0"
  action: "#4f4fc9"
  action-soft: "#ededfb"
  other-1: "#a3a3ec"
  other-2: "#6d6ddc"
  other-3: "#37379c"
  red-1: "#ef9a90"
  red-2: "#d9483b"
  red-3: "#8f170e"
  right: "#11693c"
  right-soft: "#e6f5ec"
  warm: "#7d4a00"
  warm-soft: "#fdf1da"
  ground: "#f6f7f9"
  card: "#ffffff"
  ink: "#1b1f2a"
  muted: "#4f5768"
  line: "#e0e3ea"
  line-strong: "#b4bac7"
  soft: "#eff1f5"
  side: "#1a1d29"
  side-active: "#343a55"
  side-text: "#c3c9d8"
typography:
  display:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "2rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  title:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 700
    lineHeight: 1.3
    letterSpacing: "-0.01em"
  figure:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 700
    lineHeight: 1.35
  body:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.45
  note:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
rounded:
  control: "8px"
  card: "10px"
spacing:
  gap: "1rem"
  card: "1.125rem 1.25rem"
components:
  card:
    backgroundColor: "{colors.card}"
    rounded: "{rounded.card}"
    padding: "1.125rem 1.25rem"
  button:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    height: "2.375rem"
  button-hover:
    backgroundColor: "{colors.soft}"
  suspect-node:
    backgroundColor: "{colors.suspect}"
    textColor: "{colors.card}"
    rounded: "{rounded.control}"
  side-item-active:
    backgroundColor: "{colors.side-active}"
    textColor: "{colors.card}"
    rounded: "{rounded.control}"
---

# Design System: Incident viewer

## Overview

**Creative North Star: "Bảng trực sự cố chiếu lên màn"**

Trang có dáng của một công cụ giám sát quen thuộc: thanh bên tối, thẻ trắng, bốn ô số, sơ đồ cạnh bảng xếp hạng. Người xem không phải học cách dùng, chỉ phải đọc kết luận. Mức hoàn thiện nhắm tới là Linear, Sentry và Datadog.

Người ngồi xa phải thấy được ba thứ mà không cần lại gần: tên service bị nghi, lý do, và số đo lúc sự cố. Mọi thứ khác nhỏ hơn, nhạt hơn, hoặc gấp lại.

**Key Characteristics:**

- Một câu kết luận to nhất trang, tên service bị nghi màu đỏ.
- Số đo nằm ngay trên mũi tên của sơ đồ, không nằm trong chú giải.
- Cỡ chữ vừa cho người ngồi trước máy; khi chiếu thì phóng to bằng trình duyệt.
- Phẳng: phân tách bằng viền và nền, gần như không có bóng.

## Colors

Nền trung tính, một màu đỏ cho điều cần nhìn và một màu tím xanh cho phần còn lại.

### Primary

- **Đỏ nghi ngờ** (#d92d20): service bị nghi số 1 ở mọi hình, hướng lỗi lan, thanh điểm của nó. Bản đậm (#b42318) cho chữ đỏ trên nền trắng: số đo lúc sự cố.

### Secondary

- **Tím xanh** (#4f4fc9): liên kết, mục mở rộng, viền của thứ đang chọn. Dải ba mức (#a3a3ec, #6d6ddc, #37379c) là mức bất thường của service khác; mức giữa cũng là thanh điểm của chúng.

### Tertiary

- **Xanh lá** (#11693c trên #e6f5ec): chỉ ở ô "So với đáp án" khi nghi đúng.
- **Nâu vàng** (#7d4a00 trên #fdf1da): cảnh báo về dữ liệu.

### Neutral

- **Than xanh** (#1a1d29): thanh bên. **Xám nền** (#f6f7f9): nền trang. **Mực** (#1b1f2a) và **xám chữ** (#4f5768): chữ chính và chữ phụ.

### Named Rules

**The Một Màu Đỏ Rule.** Đỏ chỉ dành cho service bị nghi số 1, hướng lỗi lan từ nó, số đo lúc sự cố, và lỗi thật (nghi sai, file bị sửa). Không dùng đỏ để trang trí hay để nhấn nút.

**The Không Chỉ Màu Rule.** Màu nào mang nghĩa cũng phải có chữ, dấu hoặc hình đi kèm: "nghi ngờ số 1", dấu tích, nét gạch chéo cho lúc ngừng gửi số liệu.

**The Dải Màu Đã Kiểm Rule.** Hai dải ba mức đã qua bộ kiểm màu của skill `dataviz`. Đổi màu thì phải kiểm lại, không ước lượng bằng mắt.

## Typography

**Display / Body Font:** Inter (dự phòng system-ui), ba độ đậm 400, 600, 700, đóng gói sẵn cả bộ chữ tiếng Việt. Không dùng chữ đơn cách trừ mã trace, mã sha256 và lệnh.

### Hierarchy

- **Display** (700, 2rem, 1.2): câu kết luận.
- **Title** (700, 1.25rem, 1.3): tên thẻ.
- **Figure** (700, 1.25rem): số trong bốn ô. Phải nhỏ hơn câu kết luận thấy rõ.
- **Body** (400, 1rem, 1.45): chữ thường. Câu số đo dưới kết luận là 1.125rem.
- **Note** (400, 0.9375rem): dòng phụ, chú giải.

### Named Rules

**The Phóng To Khi Chiếu Rule.** Cỡ gốc là 15 px, 16 px từ 1700 px và ở màn từ 1000 px trở xuống. Không tự phình chữ theo bề ngang màn: Bách thấy to quá khi ngồi trước máy. Mọi kích thước viết bằng rem để phóng to bằng trình duyệt vẫn đúng bố cục; chữ trong hình diễn biến giữ cỡ gần cỡ gốc nhờ `useWidth`.

**The Tên Không Gãy Rule.** Tên service có gạch nối (`course-postgres`) không được ngắt đôi ở câu kết luận (lớp `.whole`).

## Layout

Hai cột: thanh bên 15rem đứng yên, nội dung tối đa 108rem. Các thẻ cách nhau đều 1rem. Sơ đồ và xếp hạng chia 2,3 : 1 để số trên mũi tên đủ to. Dưới 1180 px mọi cặp cột xếp chồng; dưới 1000 px thanh bên thành thanh trên cùng; dưới 720 px sơ đồ rút gọn xếp dọc và bảng danh sách thành từng khối.

Sơ đồ rút gọn có từ hai service liên quan trở xuống thì vẽ to hơn (lớp `.focus-roomy`), vì khung còn thừa chỗ.

## Elevation & Depth

Phẳng. Tách lớp bằng nền xám, thẻ trắng và viền 1px (#e0e3ea). Bóng duy nhất là ở nút đang chọn của ô chuyển chế độ (`0 1px 3px rgb(27 31 42 / 22%)`).

## Shapes

Góc bo nhẹ: thẻ 10px, nút và hộp service 8px. Viền nét đứt màu đỏ là thành phần bị nghi. Trên sơ đồ: nét liền là gọi trực tiếp, nét đứt là qua hàng đợi, nét chấm là xác thực hoặc sở hữu, nét đỏ 6px là lỗi lan.

## Components

### Buttons

Nền trắng, viền #b4bac7, cao 2.375rem; rê vào thì nền #eff1f5. Hết danh sách thì nút mờ đi nhưng giữ chỗ. Nút chỉ có icon phải có tên cho trình đọc màn hình.

### Cards

Nền trắng, viền 1px, bo 10px, đệm 1.125rem 1.25rem. Không đặt thẻ trong thẻ. Tên thẻ nêu luôn điều cần biết khi có thể ("Lỗi lan rõ nhất từ media sang ai-worker").

### Navigation

Thanh bên tối. Trang sự cố: nhảy tới từng phần và đánh dấu phần đang đọc. Trang danh sách: lọc theo service, có số lượng. Nhảy tới phần nào thì tiêu điểm bàn phím vào tiêu đề phần đó.

### Mục mở rộng

Chữ tím xanh, mũi tên Lucide xuống ở cuối, quay lên khi mở. Chi tiết ít dùng để ở đây thay vì bỏ đi.

### Sơ đồ rút gọn (đặc trưng)

Service bị nghi là khối đỏ đặc cao bằng cả chồng service bên phải, nên mọi mũi tên nằm ngang. Chữ trên mũi tên: dòng xám là lúc bình thường, dòng đỏ đậm là lúc sự cố. Vệt đỏ "lỗi lan" tự vẽ ra một lần khi mở; đó là chuyển động duy nhất của trang và tắt khi người dùng chọn giảm chuyển động.

### Dải diễn biến (đặc trưng)

Mỗi service một hàng, chỉ tô ô vượt ngưỡng và các ô kề nhau liền thành dải. Đoạn engine dùng để chấm điểm có nền xám và dấu ngoặc nối với dòng chú thích. Ba mốc có giờ ngay dưới tên; mốc do engine ước lượng ghi "khoảng".

## Do's and Don'ts

### Do:

- **Do** để câu số đo ngay dưới kết luận nói về đúng thành phần nêu trong kết luận.
- **Do** viết "nghi ngờ", "điểm", "lỗi lan rõ nhất"; quy tắc câu chữ đầy đủ ở `PRODUCT.md`.
- **Do** thử ở 1280, 1440, 1536 (màn 1920 phóng to 125%), 1920, 768 và 375 px với cả sự cố một, hai và ba service liên quan.
- **Do** dùng icon Lucide cho mọi icon.

### Don't:

- **Don't** thêm chữ nhỏ viết hoa phía trên tiêu đề, vạch màu một bên thẻ, hay ký tự Unicode thay cho icon.
- **Don't** đổi điểm ra phần trăm hoặc vẽ vòng tiến độ: điểm không phải xác suất.
- **Don't** tải phông, icon hay ảnh từ Internet; trang phải chạy khi không có mạng.
- **Don't** dùng tên service làm ví dụ trong chú giải: "ai gọi ai" bị đọc thành service `ai` gọi chính nó.
- **Don't** thêm một thẻ mới ngang hàng khi có thể đặt nó vào mục mở rộng.
