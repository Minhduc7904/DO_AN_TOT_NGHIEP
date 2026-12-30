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
| `--evaluation` | tắt | File chấm điểm, ví dụ `../rca/rq4-full/rca-engine.json`. Bật thì mỗi sự cố có ô "So với đáp án", cho biết nghi ngờ đúng hay sai |

## Đọc một sự cố

Trang đầu là danh sách; bấm một dòng để mở sự cố. Thanh bên trái của danh sách lọc theo service bị nghi. Mỗi sự cố là một trang, đọc từ trên xuống; thanh bên trái nhảy thẳng tới từng phần.

| Phần | Trả lời câu hỏi |
| --- | --- |
| Kết luận | Nghi service nào, vì sao? Có tiêu đề, một câu số đo, bốn ô số, sơ đồ các service liên quan và bảng xếp hạng |
| Diễn biến | Từng service bất thường lúc nào? |
| Chi tiết service | Bằng chứng nào, điểm tính ra sao? Đổi service để xem vì sao nó đứng sau |
| Phương pháp khác | Các phương pháp khác nghi service nào? |
| Nguồn dữ liệu | Chất lượng dữ liệu, file gốc, mã của lần chạy |

Khi chiếu lên màn lớn, phóng to trình duyệt lên 125–150% (`Ctrl` và `+`) để người ngồi xa đọc được; bố cục tự đổi theo.

Bấm một service ở sơ đồ hoặc bảng xếp hạng thì phần Chi tiết đổi theo. Tên service nằm ở cuối địa chỉ (`…/<incident_id>/course`), nên có thể mở thẳng khi demo và nút lùi của trình duyệt chạy đúng.

**Màu đỏ dành cho service bị nghi ngờ số 1, hướng lỗi lan từ nó và số đo lúc sự cố.** Màu tím xanh dành cho service khác và những thứ bấm được.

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
- **Mũi tên đỏ dày là hướng lỗi lan, mũi tên mảnh là hướng gọi.** Với lời gọi HTTP, hai hướng này ngược nhau. Chữ trên mũi tên mảnh là số đo của lời gọi đó: lúc bình thường ở trên, lúc sự cố ở dưới.
- **Sơ đồ có hai chế độ.** "Liên quan" chỉ vẽ service bị nghi, thành phần bị nghi, service trên đường lan, nơi thấy triệu chứng đầu tiên và service có bất thường. "Cả hệ thống" vẽ đủ 11 service.
- **Engine chỉ ghi một đường lan,** là đường góp nhiều nhất vào phần P của điểm. Service nằm ngoài đường đó vẫn có thể bị ảnh hưởng. Đường lan và số lời gọi chỉ tính tới lúc phát hiện; trên sơ đồ cả hệ thống, service bất thường sau đó được ghi "bất thường về sau". `gateway` thường nằm ngoài vì engine tính lời gọi bất thường của nó cho service được gọi.
- **Có điểm mà không có bằng chứng, hoặc ngược lại,** là chuyện bình thường. Trang ghi lý do ngay dưới năm câu hỏi của phần tính điểm.
- **Sơ đồ chỉ vẽ lời gọi engine tính.** Ở chế độ "Cả hệ thống", tên service chữ mờ nghĩa là trong 10 phút đó service không có lời gọi nghiệp vụ nào; lời gọi thăm dò định kỳ (như `scheduler-worker` hỏi cơ sở dữ liệu) đã bị engine lọc. Ở biến thể bỏ bớt dữ liệu, lý do cũng có thể là thiếu dữ liệu. Hạ tầng chỉ hiện khi là thành phần bị nghi.
- **Trên dòng thời gian, engine chỉ chấm điểm bằng đoạn nền xám:** từ 1 phút trước lúc bắt đầu tới lúc phát hiện. Phần còn lại hiện thêm cho người đọc.
- **Hình diễn biến mặc định chỉ có service bị nghi và service có bất thường.** Bấm "Cả 11 service" để xem đủ. Chỉ ô vượt ngưỡng mới được tô.
- **Service bị nghi có thể không có ô đậm nào.** Hình ghi kết nối chậm ở bên gọi, còn engine tìm bằng chứng cho bên sở hữu đầu kia. Ở C3, ô đậm nằm ở `ai-worker`, còn engine nghi `ai` vì `ai` sở hữu kết nối tới `ai-llm-provider`.
- **"Điểm bất thường gấp 47 lần ngưỡng" không phải chậm hơn 47 lần.** Điểm này đo mức lệch so với lúc bình thường, lấy trung bình các nguồn có dữ liệu trong metric, trace, log, rồi chia cho ngưỡng. Tín hiệu nêu kèm là tín hiệu mạnh nhất lúc đó; riêng nó thường lệch hơn điểm trung bình. Vì vậy ô "dưới ngưỡng" vẫn có thể có một tín hiệu vượt ngưỡng.
- **Độ trễ p95 hiện theo khoảng,** ví dụ "5–10 s". Metric chỉ đếm số lời gọi rơi vào từng khoảng. Con số lẻ trong file (như 9,7 s) là nội suy, có khi gần gấp đôi thời gian thật, nên trang không hiện nó như số đo. Thời gian ở dòng trace là số đo thật.
- **Triệu chứng ở một kết nối thuộc về bên gọi.** "`ai-worker` gọi `ai-llm-provider`" nghĩa là đầu `ai-llm-provider` chậm, còn `ai-worker` là nơi nhìn thấy.
- **Ô bất thường nằm trước vạch "bắt đầu" hoặc sau vạch "xác nhận hết"** là ô lẻ, chưa đủ để mở sự cố, hoặc thuộc sự cố kề bên. Muốn mở sự cố phải có 4 cửa sổ vượt ngưỡng ở cùng một tín hiệu, hai lần vượt cách nhau không quá 2 phút.
- **"Xác nhận hết" muộn hơn lúc lỗi thật sự dứt.** Hệ thống chờ đủ số cửa sổ sạch rồi mới xác nhận.
- **"Đạt, có lưu ý" không nhất thiết là thiếu dữ liệu,** hãy đọc lý do ghi cạnh nó (phần Nguồn dữ liệu, hoặc cuối danh sách với lần phân tích không có sự cố). Ở C6, lý do chính là lỗi đã tạo làm `identity` ngừng gửi số liệu.
- **`run_id` chứa tên tình huống lỗi** nên chỉ hiện khi mở mục "Mã của lần chạy" ở phần Nguồn dữ liệu; thanh địa chỉ của trình duyệt cũng có nó. Engine không dùng tên này.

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
cd frontend && pnpm test && pnpm build              # hàm tính toán và câu chữ, kiểu TypeScript, build
cd ../../../.. && uv run ruff check . && uv run ruff format --check .   # từ aiops-platform/training
```

CI chỉ chạy sẵn `ruff` và `*.test.mjs`. `pytest`, kiểm kiểu và build phải chạy tay, vì thêm bước CI là sửa `.github/`, ngoài các đường dẫn được đổi sau đóng băng.

Chữ dùng font Inter (SIL Open Font License 1.1), icon dùng Lucide (ISC). Giấy phép của chúng và của React nằm trong `incident_viewer/static/`.

Quy ước hình thức (màu, cỡ chữ, thành phần) ghi ở [`frontend/DESIGN.md`](frontend/DESIGN.md); người dùng và mục đích của trang ghi ở [`frontend/PRODUCT.md`](frontend/PRODUCT.md). Đọc cả hai trước khi sửa giao diện.
