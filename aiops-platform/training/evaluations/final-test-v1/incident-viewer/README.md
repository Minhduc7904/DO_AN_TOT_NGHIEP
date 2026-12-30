# Incident viewer

Trang web trên máy cục bộ để xem sự cố, service bị nghi, sơ đồ lỗi lan, diễn biến theo thời gian và bằng chứng. Nó đọc các file mà lệnh `aiops-training analyze` đã ghi.

- **Chỉ đọc.** Không phát hiện, không xếp hạng lại, không sửa file kết quả.
- **Không giám sát trực tiếp.** Có kết quả phân tích mới thì tải lại trang là thấy.
- **Chỉ mở trên `127.0.0.1`.** Không cần mạng khi đã cài xong thư viện Python.

Lý do đặt code ở thư mục này và thiết kế đầy đủ: [kế hoạch](../../../../../docs/processed/plan/incident-viewer-plan-v1.md).

## Chạy

Cần `uv`. Không cần Node, vì bản build của trang đã có trong Git.

```bash
cd aiops-platform/training/evaluations/final-test-v1/incident-viewer

uv run python -m incident_viewer                                          # dữ liệu mẫu
uv run python -m incident_viewer --data-root ../../../results/pipeline    # kết quả vừa phân tích
uv run python -m incident_viewer --data-root <thư mục pipeline> --analysis rq4-full
```

Mở `http://127.0.0.1:8088`. Dừng bằng `Ctrl+C`.

| Tham số | Mặc định | Nghĩa |
| --- | --- | --- |
| `--data-root` | `sample-data/` | Thư mục có dạng `<run_id>/<analysis_id>/` |
| `--analysis` | `*` | Chỉ hiện lần phân tích có tên khớp. Final test có nhiều biến thể mỗi run nên cần `rq4-full` |
| `--port` | `8088` | Cổng |
| `--evaluation` | tắt | File chấm điểm, ví dụ `../rca/rq4-full/rca-engine.json`. Bật thì trang chi tiết hiện thêm khung "Đối chiếu thí nghiệm" |

## API

Chỉ có `GET`. `{key}` là `{run_id}/{analysis_id}/{incident_id}`: cùng một `incident_id` có mặt ở nhiều lần phân tích nên phải đủ ba phần.

| Địa chỉ | Trả về |
| --- | --- |
| `/api/v1/system/health` | Số lần phân tích, số incident, số lần không đọc được, số lần chưa hoàn tất |
| `/api/v1/analyses` | Các lần phân tích, gồm cả lần không có incident |
| `/api/v1/incidents` | Danh sách incident, mới nhất trước. Lọc bằng `run_id`, `service` |
| `/api/v1/incidents/{key}` | Chi tiết: xếp hạng, thành phần điểm, trọng số, phương pháp khác, `integrity` |
| `/api/v1/incidents/{key}/evidence` | Bằng chứng. Lọc bằng `service` |
| `/api/v1/incidents/{key}/graph` | Service, hạ tầng và lời gọi đo được trong 10 phút trước lúc phát hiện. 404 `graph_not_found` khi lần phân tích không dựng đồ thị (biến thể bỏ trace) |
| `/api/v1/incidents/{key}/timeline` | Điểm bất thường của từng service theo cửa sổ 30 giây, từ 5 phút trước lúc bắt đầu tới 2 phút sau lúc hết |
| `/api/v1/incidents/{key}/result` | Nguyên văn file `RcaIncidentResult`, đúng từng byte |

Mô tả đầy đủ các trường: `/openapi.json`. Trang `/docs` của FastAPI đã tắt vì nó tải giao diện từ Internet.

Lỗi luôn có dạng `{"code": "...", "message": "..."}`. Trường không có dữ liệu trả `null`.

`integrity` so sha256 của file kết quả với mã ghi lúc phân tích xong: `ok` là khớp, `mismatch` là file đã bị sửa, `unverified` là không có mã để so. File đồ thị và file điểm bất thường cũng được so với `pipeline-manifest.json`; lệch thì trả lỗi `file_changed` và trang không vẽ hình đó.

## Đọc trang cho đúng

- **"Nghi ngờ số 1" không phải "nguyên nhân đã chứng minh".** Engine xếp hạng, người trực kết luận.
- **Điểm không phải xác suất.** Nó là tổng có trọng số của năm mức A, T, P, E, V.
- **Mũi tên là hướng lỗi lan.** Với lời gọi HTTP, hướng này ngược với hướng gọi.
- **Sơ đồ chỉ vẽ lời gọi engine tính.** "Không có lời gọi" nghĩa là trong 10 phút đó service không có lời gọi nghiệp vụ nào; lời gọi thăm dò định kỳ (như `scheduler-worker` hỏi cơ sở dữ liệu) đã bị engine lọc. Ở biến thể bỏ bớt dữ liệu, lý do cũng có thể là thiếu dữ liệu. Hạ tầng chỉ hiện khi là thành phần bị nghi.
- **Trên dòng thời gian, chỉ các ô cao được engine dùng để chấm điểm:** từ 1 phút trước lúc bắt đầu tới lúc phát hiện. Ô thấp hiện thêm cho người đọc.
- **Service bị nghi có thể không có ô đậm nào.** Bảng màu ghi kết nối chậm ở bên gọi, còn engine tìm bằng chứng cho bên sở hữu đầu kia. Ở C3, ô đậm nằm ở `ai-worker`, còn engine nghi `ai` vì `ai` sở hữu kết nối tới `ai-llm-provider`.
- **"Điểm bất thường gấp 47 lần ngưỡng" không phải chậm hơn 47 lần.** Điểm này đo mức lệch so với lúc bình thường, lấy trung bình các nguồn có dữ liệu trong metric, trace, log, rồi chia cho ngưỡng. Tín hiệu nêu kèm là tín hiệu mạnh nhất lúc đó; riêng nó thường lệch hơn điểm trung bình. Vì vậy ô "dưới ngưỡng" vẫn có thể có một tín hiệu vượt ngưỡng.
- **Độ trễ p95 hiện theo khoảng,** ví dụ "5–10 s". Metric chỉ đếm số lời gọi rơi vào từng khoảng. Con số lẻ trong file (như 9,7 s) là nội suy, có khi gần gấp đôi thời gian thật, nên trang không hiện nó như số đo. Thời gian ở dòng trace là số đo thật.
- **Triệu chứng ở một kết nối thuộc về bên gọi.** "Kết nối `ai-llm-provider`, gọi từ `ai-worker`" nghĩa là đầu `ai-llm-provider` chậm, còn `ai-worker` là nơi nhìn thấy.
- **"Xác nhận đã hết" muộn hơn lúc lỗi thật sự dứt.** Hệ thống chờ đủ số cửa sổ sạch rồi mới xác nhận.
- **"Đạt, có lưu ý" không nhất thiết là thiếu dữ liệu,** hãy đọc lý do ghi cạnh nó (trang chi tiết, hoặc danh sách với lần phân tích không có sự cố). Ở C6, lý do chính là lỗi đã tạo làm `identity` ngừng gửi số liệu.
- **`run_id` chứa tên tình huống lỗi** nên trong trang chỉ hiện ở mục "Nguồn" cuối trang; thanh địa chỉ của trình duyệt cũng có nó. Engine không dùng tên này.

## Dữ liệu mẫu

`sample-data/` có năm lần phân tích `rq4-full` của final test: bốn run lỗi (C2, C3, C4, C6) và một run khỏe. Chép bằng lệnh dưới; lệnh dừng nếu sha256 của file khác với `pipeline-manifest.json`.

```bash
uv run python scripts/copy_sample_data.py --source ~/DATN/final-analysis-v1/work/pipeline
```

## Sửa giao diện

Cần Node 22 trở lên và pnpm. Mở hai cửa sổ terminal:

```bash
uv run python -m incident_viewer                    # cửa sổ 1: API
cd frontend && pnpm install && pnpm dev             # cửa sổ 2: trang tự cập nhật khi sửa
```

Sửa xong thì build lại rồi commit cùng nhau, vì `incident_viewer/static/` là bản build:

```bash
cd frontend && pnpm install --frozen-lockfile && pnpm test && pnpm build
```

## Kiểm

```bash
uv run pytest                                       # đọc file và API
cd frontend && pnpm test && pnpm build              # hàm định dạng, sơ đồ, dòng thời gian, kiểu TypeScript, build
cd ../../../.. && uv run ruff check . && uv run ruff format --check .   # từ aiops-platform/training
```

CI chỉ chạy sẵn `ruff` và `*.test.mjs`. `pytest`, kiểm kiểu và build phải chạy tay, vì thêm bước CI là sửa `.github/`, ngoài các đường dẫn được đổi sau đóng băng.

Chữ Việt dùng font Be Vietnam Pro (SIL Open Font License 1.1). Giấy phép của font và của React nằm trong `incident_viewer/static/`.
