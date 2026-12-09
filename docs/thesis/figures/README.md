# Hình vẽ tay của báo cáo

Hình không có trong gói `final-results-v1` (đề cương mục 4.3: H-arch, H-flow, H-pipeline, H-fault-timeline) đặt ở đây, kèm nguồn:

- TikZ: file `<tên>.tex` chứa một môi trường `tikzpicture`, chương gọi bằng `\input{figures/<tên>}`. Bộ quét số gõ tay bỏ qua nội dung `tikzpicture` (tọa độ, kích thước); vì vậy **không viết số kết quả trong hình**, số kết quả dùng macro của `generated/numbers.tex` (macro dùng được trong nhãn TikZ).
- SVG: file nguồn `<tên>.svg` và bản `<tên>.pdf` đổi bằng `rsvg-convert -f pdf` (cùng công cụ với `thesis_sources.py figures`).

Tham số vẽ (ví dụ thời điểm bật lỗi) lấy từ file nguồn ghi trong đề cương mục 4.3, không phải số kết quả.
