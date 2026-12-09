# Hình vẽ tay của báo cáo

Hình không có trong gói `final-results-v1` (đề cương mục 4.3: H-arch, H-flow, H-pipeline, H-fault-timeline) đặt ở đây, **chỉ dạng TikZ**:

- Mỗi hình một file `<tên>.tex` chứa một môi trường `tikzpicture`; chương gọi bằng `\input{figures/<tên>}` trong `figure` của chương (chương đặt `caption`, `label` dạng `fig:<tên>`).
- Bộ quét số gõ tay của `thesis_sources.py check` bỏ qua nội dung `tikzpicture` **chỉ trong thư mục này** (tọa độ, kích thước); `tikzpicture` đặt thẳng trong chương vẫn bị quét. Vì vậy **không viết số kết quả trong hình**: số kết quả dùng macro của `generated/numbers.tex` (macro dùng được trong nhãn TikZ). Tham số vẽ (ví dụ thời điểm bật lỗi) lấy từ file nguồn ghi trong đề cương mục 4.3, không phải số kết quả; review hình đối chiếu với nguồn đó.
- Không dùng SVG hay ảnh vẽ bằng công cụ khác: `check` không kiểm được chữ và số trong đó.
