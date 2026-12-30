# Kế hoạch làm Backend API và dashboard xem incident v1

> **Trạng thái:** đã làm nấc 0 đến nấc 4 ngày 30/12/2026 (task-11 tuần 23). Nấc 5 chưa làm. Bách yêu cầu làm luôn nấc 4 sau khi xem bản nấc 3, rồi yêu cầu thiết kế lại giao diện (mục 6 ghi bản hiện tại). Cách chạy và bảng địa chỉ API: [README của `incident-viewer`](../../../aiops-platform/training/evaluations/final-test-v1/incident-viewer/README.md).
>
> **Tên phần mềm:** `incident-viewer`.
>
> **Tài liệu liên quan:**
> - [mô tả đề tài](../description/Mo_ta_de_tai_DATN_260811_125322_day_du.md) mục 7 và 8: nơi hứa phần này;
> - [blueprint phân tích](../architecture/analysis-anomaly-rca-blueprint-v1.md) mục 21 (API) và 22 (giao diện): thiết kế gợi ý ban đầu;
> - [project-scope-v2](../direction/project-scope-v2.md): chỉ cần "Grafana + artifact/API tối thiểu", không làm dashboard framework riêng;
> - [kịch bản demo](../guides/demo-script-v1.md): nơi phần này sẽ được dùng.

## 0. Đọc nhanh

- **Làm gì:** một chương trình nhỏ chạy trên máy. Nó đọc các file JSON mà lệnh `analyze` đã ghi, đưa ra qua API, và hiện lên trang web để người trực xem sự cố, service bị nghi, bằng chứng.
- **Không làm gì:** không phát hiện, không xếp hạng, không giám sát trực tiếp. Mọi con số trên trang phải có sẵn trong file kết quả.
- **Không ảnh hưởng số liệu:** chỉ đọc, không sửa engine, không sửa gói `final-results-v1`.
- **Chỗ đặt code là điểm dễ sai nhất.** Đặt sai thư mục thì lệnh kiểm đóng băng báo lỗi (mục 3.2).
- **Làm theo nấc.** Xong nấc 3 là đã đủ lời hứa "Backend API và dashboard xem incident và bằng chứng". Nấc 4 thêm sơ đồ service và dòng thời gian.
- **Hạn hợp lý:** xong trước khi tập dượt và quay video demo (task-08 tuần 23). Trễ hơn thì video không có phần này.

```text
lệnh analyze ─► results/pipeline/<run>/<lần phân tích>/*.json ─► incident-viewer (API, chỉ đọc) ─► trang web trên 127.0.0.1
```

## 1. Vì sao cần và phải có gì

Mô tả đề tài mục 8 hứa "Backend API và dashboard hỗ trợ developer/SRE xem incident và bằng chứng". Mục 7 kể năm thứ dashboard hỗ trợ xem. Hiện kết quả chỉ có dạng JSON, `summary.md` và chữ trên terminal; Grafana chỉ hiện số liệu gốc.

| Mô tả đề tài đòi xem | Có sẵn dữ liệu ở | Màn hình | Nấc |
| --- | --- | --- | --- |
| Incident | `summary.json`, `incidents-fused.json` | Danh sách, đầu trang chi tiết | 3 |
| Root-cause candidates | `results/rca-engine/<run>/<incident>.json`, trường `ranking` | Bảng xếp hạng 10 service | 3 |
| Bằng chứng liên quan | Cùng file, trường `ranking[].evidence` | Thẻ bằng chứng | 3 |
| Service graph | `results/rca-engine/graphs/<run>/<incident>.json` | Sơ đồ service | 4 |
| Timeline | `incidents-fused.json` (`timeline`) và `anomalies-fused.parquet` | Dòng thời gian | 4 |

## 2. Phạm vi

**Làm:** API chỉ đọc; trang danh sách; trang chi tiết; dữ liệu mẫu trong Git để máy nào cũng mở được; test; cập nhật kịch bản demo và báo cáo.

**Không làm, và lý do:**

| Không làm | Lý do |
| --- | --- |
| Giám sát trực tiếp, cảnh báo | Pipeline chạy theo lô sau khi có telemetry. Nói "realtime" là sai |
| Nút chạy phân tích hoặc tiêm lỗi từ trang | Chạy bằng lệnh đã có; API chỉ đọc thì không thể làm hỏng kết quả |
| Đăng nhập, phân quyền, đưa lên mạng | Chỉ mở trên `127.0.0.1` |
| Cơ sở dữ liệu | Đọc thẳng file. Đọc 118 file `summary.json` mất khoảng 0,02 giây |
| Thư viện điều hướng, quản lý state, vẽ biểu đồ | Trang chỉ có hai màn hình và chỉ đọc. React cùng SVG là đủ |
| Vẽ lại biểu đồ metric, log, trace gốc | Grafana đã làm |

## 3. Thiết kế

### 3.1. Công nghệ

| Phần | Chọn | Lý do |
| --- | --- | --- |
| API | Python 3.12, FastAPI, uvicorn | Blueprint mục 4.1 đã nêu FastAPI khi cần giao diện |
| Đọc parquet | pyarrow | Chỉ dùng cho dòng thời gian ở nấc 4 |
| Trang web | React và TypeScript, build bằng Vite; hình vẽ bằng SVG trong component | Người phụ trách chọn ngày 30/12/2026. Build ra file tĩnh nên lúc chạy không cần Node |
| Môi trường | `pyproject.toml`, `uv.lock`, `package.json`, `pnpm-lock.yaml` **riêng** của `incident-viewer` | `aiops-platform/training/pyproject.toml` và `lms/` đã đóng băng, không được thêm thư viện vào đó |

### 3.2. Chỗ đặt code

```text
aiops-platform/training/evaluations/final-test-v1/incident-viewer/
```

Tên đường dẫn hơi dài và không đẹp, nhưng đây là lựa chọn đúng lúc này. Sau đóng băng, `freeze.mjs check` chỉ cho thêm file ở năm đường dẫn; trong đó chỉ `docs/` và `final-test-v1/` nhận file mới tùy ý. Đặt ở `aiops-platform/incident-viewer/` thì lệnh báo lỗi mãi mãi trên `main`, và Gate M6 cần lệnh này sạch.

`incident-viewer/` không nằm trong các thư mục mà `freeze_results.py` niêm phong, nên không làm gói `final-results-v1` báo file thừa.

```text
incident-viewer/
├── README.md
├── pyproject.toml, uv.lock
├── .gitignore                 # node_modules/ và !sample-data/**/results/ (xem mục 3.4, 4.3)
├── frontend/                  # mã nguồn giao diện
│   ├── package.json, pnpm-lock.yaml, vite.config.ts, tsconfig.json, index.html
│   └── src/
│       ├── main.tsx, api.ts
│       ├── pages/             # IncidentList.tsx, IncidentDetail.tsx
│       ├── components/        # Overview, RankingTable, EvidenceCard, ServiceGraph, Timeline, …
│       └── lib/               # format.mjs, topology.mjs, timeline.mjs và file .test.mjs đi kèm
├── incident_viewer/
│   ├── __main__.py            # đọc tham số dòng lệnh, chạy uvicorn
│   ├── store.py               # tìm và đọc file, kiểm sha256
│   ├── app.py                 # các địa chỉ API
│   └── static/                # bản build của frontend/, có commit
├── sample-data/<run_id>/<analysis_id>/…
├── scripts/copy_sample_data.py  # chép dữ liệu mẫu, so sha256 với pipeline-manifest.json
└── tests/                     # test_store.py, test_figures.py, test_api.py
```

### 3.3. Cách chạy

```bash
cd aiops-platform/training/evaluations/final-test-v1/incident-viewer

# Dữ liệu mẫu trong Git: máy nào cũng chạy được
uv run python -m incident_viewer --data-root sample-data

# Buổi demo: kết quả lệnh analyze vừa ghi
uv run python -m incident_viewer --data-root ../../../results/pipeline

# Toàn bộ final test (chỉ có trên máy đã chạy phân tích)
uv run python -m incident_viewer --data-root ~/DATN/final-analysis-v1/work/pipeline --analysis rq4-full
```

| Tham số | Mặc định | Nghĩa |
| --- | --- | --- |
| `--data-root` | `sample-data` | Thư mục có dạng `<run_id>/<analysis_id>/` |
| `--analysis` | `*` | Lọc lần phân tích. Final test có 7 biến thể mỗi run lỗi, nên cần `rq4-full` để không hiện lẫn |
| `--port` | `8088` | Không trùng cổng nào của LMS và observability |
| `--evaluation` | tắt | File chấm điểm, để hiện đối chiếu đáp án (mục 6.4) |

### 3.4. Quy tắc cho phần React

**Lúc viết giao diện** cần hai cửa sổ terminal. Sửa code là trang tự cập nhật:

```bash
uv run python -m incident_viewer --data-root sample-data   # cửa sổ 1: API ở cổng 8088
cd frontend && pnpm install && pnpm dev                    # cửa sổ 2: mở địa chỉ Vite in ra
```

**Lúc demo** chỉ chạy lệnh Python ở mục 3.3. FastAPI phục vụ luôn trang trong `incident_viewer/static/`, không chạy `pnpm dev`.

`vite.config.ts` cần hai chỗ khác mặc định:

```ts
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [react()],
  build: { outDir: '../incident_viewer/static', emptyOutDir: true },
  server: { host: '127.0.0.1', proxy: { '/api': 'http://127.0.0.1:8088' } },
});
```

1. **Commit cả bản build.** Máy khác mở được trang mà không cần cài Node. Sửa `frontend/` thì phải build lại rồi commit cùng nhau.
2. **`node_modules/` phải nằm trong `.gitignore` của `incident-viewer`.** `.gitignore` gốc chỉ chặn `node_modules` trong `lms/`. Chỗ này nặng hơn 100 MB, commit nhầm rất khó gỡ.
3. **Hàm định dạng và tính vị trí viết ở file `.mjs`,** không viết lẫn trong component. Nhờ vậy test của chúng là `*.test.mjs` và được CI chạy sẵn. `tsconfig.json` cần `allowJs: true` để TypeScript đọc được.
4. **Đổi màn hình bằng phần sau dấu `#`** của địa chỉ, ví dụ `#/<run_id>/<analysis_id>/<incident_id>`. Tải lại trang vẫn đúng chỗ, không cần thư viện điều hướng.
5. **Tailwind hoặc shadcn dùng được nhưng không bắt buộc.** Nếu dùng thì chọn ngay từ đầu nấc 3, không đổi giữa chừng.
6. **Ghi `packageManager` cùng bản với `lms/package.json`.**

Bộ khung này đã dựng thử ngoài repo ngày 30/12/2026 với React 19.3 và Vite 8.4: build được, build hai lần ra file giống hệt nhau, bản build 228 KB. Chưa thử phần nối với FastAPI.

## 4. Dữ liệu đầu vào

### 4.1. File nào dùng cho việc gì

Ba nguồn ở mục 3.3 có **cùng một cấu trúc**, nên chỉ cần viết một bộ đọc.

| File trong `<run_id>/<analysis_id>/` | Lấy gì |
| --- | --- |
| `pipeline-manifest.json` | `status`, `finished_at`. Chỉ hiện lần phân tích có `status = completed` |
| `summary.json` | Danh sách incident, top 3, hạng 1 của từng phương pháp, `quality_status` |
| `telemetry/features-w30/anomalies/incidents-fused.json` | Lúc bắt đầu, phát hiện, kết thúc; lý do mở sự cố; các mốc trạng thái |
| `results/rca-engine/<run_id>/<incident_id>.json` | Xếp hạng, năm thành phần điểm, cơ chế, đường lan truyền, bằng chứng |
| `results/rca-engine/<run_id>/manifest.json` | sha256 để kiểm file kết quả không bị sửa |
| `results/rca-engine/graphs/<run_id>/<incident_id>.json` | Sơ đồ service |
| `telemetry/features-w30/anomalies/anomalies-fused.parquet` | Điểm bất thường của 11 service theo cửa sổ 30 giây |

### 4.2. Những điều đã kiểm trên dữ liệu thật

Kiểm ngày 30/12/2026 trên 22 lần phân tích `rq4-full` của final test. Mỗi dòng kéo theo một yêu cầu cho code.

| Sự thật | Yêu cầu |
| --- | --- |
| 24 trong 26 `incident_id` xuất hiện ở nhiều lần phân tích | Địa chỉ phải gồm đủ `run_id`, `analysis_id`, `incident_id`. **Không dùng được** `/incidents/{id}` như blueprint gợi ý |
| 18 incident trên 16 run lỗi; hai run C3 có hai incident | Không giả định mỗi run một incident |
| 6 run khỏe không có incident nào | Phải có câu "Không phát hiện sự cố", không để trang trắng |
| 3/18 kết quả có `propagation_path` rỗng | Ghi "Engine không suy ra được đường lan truyền", không tự vẽ |
| 144 file kết quả đều khớp sha256 trong `manifest.json` | Kiểm lúc đọc; lệch thì cảnh báo |
| Điểm luôn bằng tổng có trọng số của A, T, P, E, V (180/180 dòng) | Vẽ được thanh điểm chia năm phần, và dùng làm test |
| 148/247 bằng chứng có `stance = refutes` | Tách rõ "ủng hộ" và "phản bác" |
| Đồ thị có 90 cạnh "tài nguyên dùng chung" chỉ có trong thiết kế, và khoảng 40 cạnh đo được | Mặc định ẩn cạnh thiết kế, nếu không sẽ rối |

### 4.3. Dữ liệu mẫu trong Git

Chép năm lần phân tích `rq4-full`, chỉ những file trang đang đọc (39 file, khoảng 0,9 MB, gồm `anomalies-fused.parquet` và đồ thị của `rca-engine` cho nấc 4). Lệnh chép là `scripts/copy_sample_data.py`:

| Run | Vì sao chọn |
| --- | --- |
| `test-c2-normal-mixed-s3001-…` | Ca dễ, triệu chứng trùng nguyên nhân |
| `test-c3-normal-mixed-s3001-…` | Triệu chứng ở `ai-worker`, nguyên nhân ở `ai`; có hai incident |
| `test-c4-normal-mixed-s3002-…` | Triệu chứng ở `gateway`, nguyên nhân ở `media` |
| `test-c6-normal-mixed-s3003-…` | Đường lan truyền rỗng |
| `test-healthy-normal-mixed-s3005-…` | Không có incident |

- **Bẫy `.gitignore`:** `aiops-platform/training/.gitignore` bỏ qua mọi thư mục `results/`, nên dữ liệu mẫu sẽ **âm thầm không được commit**. Thêm `!sample-data/**/results/` vào `.gitignore` của `incident-viewer`. Cách này đã thử và chạy đúng.
- Repo đang công khai. Đã quét các file JSON của 22 lần phân tích, không thấy chuỗi giống mật khẩu, token, email hay đường dẫn thư mục cá nhân. Đã quét lại các file JSON được commit, kết quả như trên.

## 5. API

Tất cả là `GET`, trả JSON, gốc `/api/v1`. Đặt `{key}` = `{run_id}/{analysis_id}/{incident_id}`.

| Địa chỉ | Trả gì | Nấc |
| --- | --- | --- |
| `/system/health` | `status`, số lần phân tích đọc được | 2 |
| `/analyses` | Các lần phân tích, kể cả lần không có incident | 2 |
| `/incidents` | Danh sách incident, mới nhất trước; lọc theo `run_id`, `service` | 2 |
| `/incidents/{key}` | Dữ liệu gộp cho đầu trang chi tiết | 2 |
| `/incidents/{key}/result` | **Đúng nguyên văn** file `RcaIncidentResult` | 2 |
| `/incidents/{key}/evidence` | Bằng chứng, lọc theo `service` | 2 |
| `/incidents/{key}/graph` | Nút và cạnh đã rút gọn | 4 |
| `/incidents/{key}/timeline` | Điểm bất thường theo service, theo từng cửa sổ 30 giây | 4 |

Khác blueprint mục 21.2: bỏ `/services/...` và `POST /evaluations`. Trang không cần chúng, và API này chỉ đọc.

Ví dụ `/incidents/{key}` với sự cố C3, số lấy từ file thật:

```json
{
  "run_id": "test-c3-normal-mixed-s3001-20261202t195552z",
  "analysis_id": "rq4-full",
  "incident_id": "inc-45e0b0b58573964a",
  "estimated_start_time": "2026-12-02T20:16:00Z",
  "detected_at": "2026-12-02T20:17:10Z",
  "resolved_at": "2026-12-02T20:21:25Z",
  "symptom": { "service": "ai-worker", "signal": "edge.duration_p95", "entity": "ai-worker|ai-llm-provider" },
  "verdict": "ranked",
  "top1": {
    "service": "ai",
    "component": "ai-llm-provider",
    "score": 0.600280133,
    "mechanism": "dependency_latency",
    "propagation_path": ["ai", "ai-worker"]
  },
  "top1_by_method": { "rca-engine": "ai", "base-manual-auto": "ai", "simplerca": "media", "baro": "ai" },
  "quality_status": "pass",
  "integrity": "ok"
}
```

**Quy tắc:**

1. **Thiếu thì trả `null`,** không trả chuỗi rỗng hay số 0.
2. **Lỗi có dạng cố định:** `{"code": "incident_not_found", "message": "…"}`. Không tìm thấy là 404; file hỏng là 500 kèm mã riêng, và lỗi gốc phải được ghi vào log.
3. **`integrity`** là `ok`, `mismatch` hoặc `unverified`. Lệch sha256 thì vẫn trả dữ liệu nhưng trang phải hiện cảnh báo.
4. **Một lần phân tích hỏng không làm hỏng cả danh sách:** bỏ qua, ghi log, và báo số lần bị bỏ qua ở `/system/health`.
5. **Đọc lại thư mục mỗi lần gọi,** không giữ bộ nhớ đệm. Nhờ vậy vừa chạy `analyze` xong, tải lại trang là thấy.

## 6. Giao diện

Tình huống chính là **chiếu lên màn khi bảo vệ**: người làm đồ án bấm, hội đồng ngồi xa nhìn lên. Ý đầu tiên phải thấy là "nghi service nào, vì sao". Bách chọn kiểu trang giám sát quen thuộc: thanh bên tối, thẻ trắng, bốn ô số, sơ đồ cạnh bảng xếp hạng, diễn biến ở dưới. Ba nguyên tắc:

- **Kết luận đứng đầu và to nhất.** Hình và số bên dưới giải thích cho nó.
- **Đủ tính năng trên một trang.** Phần ít dùng được gấp lại, không bỏ và không tách sang màn khác.
- **Màu đỏ dành cho service bị nghi ngờ số 1, hướng lỗi lan từ nó và số đo lúc sự cố.** Màu tím xanh dành cho service khác và những thứ bấm được.

Hai bản trước không dùng nữa: bản đầu dồn mọi thứ vào một trang không có thứ bậc nên rối; bản hai tách thành năm màn nên bấm nhiều mà vẫn khó nhìn.

### 6.1. Danh sách

Thanh bên lọc theo service bị nghi và ghi mỗi service bị nghi bao nhiêu lần. Phía trên bảng có bốn ô số, tính theo bộ lọc. Mỗi dòng của bảng: lúc phát hiện, service bị nghi, điểm, dấu hiệu, nơi thấy đầu tiên, phát hiện sau bao lâu, chất lượng dữ liệu. Dòng xếp theo ngày, mới nhất trước. Cuối trang có mục gấp lại ghi các lần phân tích không phát hiện sự cố. Mở một sự cố rồi quay lại thì về đúng chỗ cũ, giữ bộ lọc.

### 6.2. Một sự cố

| Thứ tự | Phần | Nội dung |
| ---: | --- | --- |
| 1 | Kết luận | Tiêu đề nêu service bị nghi và lý do; một câu số đo; bốn ô số (điểm, phát hiện sau bao lâu, số service bất thường, so với đáp án); sơ đồ; bảng xếp hạng |
| 2 | Diễn biến | Điểm bất thường theo cửa sổ 30 giây, với vạch và giờ của "bắt đầu" (ước lượng), "phát hiện", "xác nhận hết"; mặc định chỉ hiện service có bất thường, bấm để xem đủ 11 |
| 3 | Chi tiết service | Bằng chứng, bấm để xem mã trace và câu gốc; năm phần của điểm, kèm lý do khi điểm trông trái với bằng chứng; lời gọi vào, ra |
| 4 | Phương pháp khác | Các phương pháp khác nghi service nào |
| 5 | Nguồn dữ liệu | Chất lượng dữ liệu, file gốc, mã của lần chạy |

**Sơ đồ có hai chế độ.** "Liên quan" (mặc định) chỉ vẽ service có vai trò trong sự cố và ghi số đo ngay trên mũi tên: lúc bình thường và lúc sự cố. "Cả hệ thống" vẽ đủ 11 service.

Service đang chọn nằm trong địa chỉ, nên nút lùi của trình duyệt chạy đúng và mở thẳng được khi demo.

### 6.3. Quy tắc hiển thị

Các quy tắc này để trang không nói quá những gì engine biết.

1. **Dùng chữ "nghi ngờ số 1",** không dùng "nguyên nhân là". Engine xếp hạng, không chứng minh.
2. **Điểm không phải xác suất.** Không hiện dạng phần trăm. Có một dòng chú thích năm thành phần:

   | Ký hiệu | Nghĩa ngắn | Trọng số |
   | --- | --- | ---: |
   | A | s bất thường tới đâu, so với người bất thường nhất? | 0,30 |
   | T | s có dấu hiệu **sớm** không? | 0,20 |
   | P | Nếu s là thủ phạm, triệu chứng ở **các service khác** có nằm đúng phía lỗi sẽ lan tới không? | 0,20 |
   | E | Các kết nối **thuộc về** s có hỏng không? | 0,20 |
   | V | Bằng chứng từ ba nguồn metric, trace, log mạnh tới đâu? | 0,10 |

   Trong bảng, `s` là service đang xét. Câu chữ lấy từ [giải thích thiết kế RCA](../explanations-v2/08-ai-rca-design.md). Trọng số đọc từ trường `model.parameters.ranker.weights` của file kết quả, không gõ tay vào code giao diện.
3. **Đổi số cho dễ đọc.** Câu `summary` trong file có dạng "10 (z 1e+03)", khó hiểu. Dựng lại từ `value`, `baseline.median` và đơn vị. Độ trễ p95 là số nội suy trong một khoảng của histogram, nên hiện cả khoảng ("5–10 s", "không quá 5 ms"), không hiện số lẻ. Mốc 10 giây là mức cao nhất nên ghi "từ 10 s trở lên".
4. **Tín hiệu dưới ngưỡng** không được trình bày như bằng chứng: câu dẫn nói rõ chúng đều dưới ngưỡng; nếu service có cả hai loại thì chúng nằm ở danh sách riêng. Nguồn không có dữ liệu thì không hiện con số engine ghi cho nguồn đó.
5. **`insufficient_evidence`** hiện thành "Engine không đủ bằng chứng để nghi ngờ service nào", không phải lỗi trang.
6. **Hai loại mũi tên khác nhau trên sơ đồ.** Nét mảnh là lời gọi, từ bên gọi tới bên được gọi; nét đỏ dày là "lỗi lan từ đâu tới đâu". Với lời gọi HTTP, hai chiều này **ngược nhau**: `gateway` gọi `identity`, còn lỗi lan từ `identity` sang `gateway`. Phải có chú giải. Engine chỉ ghi một đường lan nên tiêu đề viết "Lỗi lan rõ nhất từ… sang…", không viết như thể lỗi chỉ lan tới đó.
7. **Sơ đồ cả hệ thống** gồm 11 service và các cạnh đo được giữa chúng; chỉ thêm hạ tầng nào là `component` của nghi ngờ số 1. Vị trí nút cố định để lần nào mở cũng giống nhau.
8. **Diễn biến** có một hàng cho mỗi service, ô càng đậm thì càng vượt xa ngưỡng, có vạch "bắt đầu", "phát hiện" và "xác nhận hết" kèm giờ. Lúc bắt đầu do engine ước lượng nên ghi "khoảng". Đoạn engine dùng để chấm điểm có nền xám, từ 1 phút trước lúc bắt đầu tới lúc phát hiện. Dưới ngưỡng hoặc không có điểm thì không tô; trỏ vào ô sẽ biết là trường hợp nào.
9. **Giờ hiện theo UTC** và ghi rõ chữ UTC, để khớp với log và báo cáo.
10. **`run_id` chứa tên case** (`test-c3-…`), tức là lộ đáp án. Trong trang chỉ để ở mục "Mã của lần chạy" của phần Nguồn dữ liệu, phải bấm mới hiện (thanh địa chỉ của trình duyệt vẫn có). Khi demo cần nói rõ: engine không dùng `run_id` để xếp hạng.

### 6.4. Đối chiếu đáp án

Mặc định **tắt**, vì người trực thật không có đáp án. Bật bằng `--evaluation ../rca/rq4-full/rca-engine.json`; khi đó ô số thứ tư, "So với đáp án", cho biết nghi ngờ đúng hay sai. Trang đọc `ground_truth_service` theo đúng `run_id` và `matched_incident_id`. Hai incident không thuộc tập chấm thì ghi "không được chấm", không ghi đúng hay sai.

## 7. An toàn

- Chỉ nghe trên `127.0.0.1`. Không bật CORS.
- `run_id`, `analysis_id`, `incident_id` từ địa chỉ web phải **khớp với danh sách đã quét**; không ghép thẳng vào đường dẫn file. Có test với `..`.
- Chữ lấy từ log và trace là dữ liệu không tin cậy. React tự vô hiệu hóa HTML trong chữ, nên chỉ cần **không dùng** `dangerouslySetInnerHTML`.
- Không tải gì từ Internet: font và icon cài thành gói để Vite đóng vào bản build, không dùng link Google Fonts hay CDN. Trang `/docs` có sẵn của FastAPI tải giao diện từ CDN nên sẽ hỏng khi mất mạng: tắt nó, giữ `/openapi.json` và ghi bảng địa chỉ trong README.

## 8. Các nấc thực hiện

| Nấc | Việc | Xong khi |
| --- | --- | --- |
| 0 | Ghi quyết định và mở thẻ task tuần 23. Ngày 09/12/2026 đã chốt "dừng ở MVP, không làm Target". Phần này không phải Target mà là kết quả đã hứa trong mô tả đề tài, nên cần ghi rõ lý do thêm việc | Có thẻ task, có người phụ trách |
| 1 | `store.py`, dữ liệu mẫu, test đọc file | Đọc đúng năm lần phân tích mẫu; `git status` thấy đủ file trong `sample-data/**/results/` |
| 2 | `app.py`: các địa chỉ API của nấc 2 | Test API đạt; `/result` trùng từng byte với file gốc |
| **3** | Dựng `frontend/`; trang danh sách và chi tiết: xếp hạng, bằng chứng, phương pháp khác; commit bản build | Trang mở được chỉ bằng lệnh Python; đi hết bảng nghiệm thu mục 9.2 bằng mắt. **Từ đây đã đủ lời hứa ở mục 8 của mô tả đề tài** |
| 4 | Sơ đồ service và dòng thời gian | Đủ năm thứ ở mục 7 của mô tả đề tài |
| 5 | Cập nhật kịch bản demo, báo cáo, slide | Mục 10 |

**Luật dừng:** viết báo cáo vẫn là việc chính của tuần 23. Đến lúc bắt đầu task-08 (tập dượt demo) mà nấc 3 chưa xong thì demo theo kịch bản cũ. Tuần 24 là tuần dự phòng, không dùng để làm tiếp.

## 9. Kiểm thử và nghiệm thu

### 9.1. Test tự động

| Test | Kiểm gì |
| --- | --- |
| Đọc file | Năm lần phân tích mẫu ra 5 incident; run khỏe ra 0 |
| Trùng mã | Cùng `incident_id` ở hai `analysis_id` trả về hai kết quả riêng |
| Toàn vẹn | Sửa một byte trong bản sao tạm thì `integrity` thành `mismatch` |
| File hỏng | Một `summary.json` hỏng: danh sách vẫn trả các lần khác, `/system/health` báo 1 lần bị bỏ qua |
| Địa chỉ xấu | `..`, mã không tồn tại: trả 404, không đọc file ngoài thư mục |
| Điểm | Tổng có trọng số của A, T, P, E, V khớp `score` ở mọi dòng |
| Chỉ đọc | `POST`, `PUT`, `DELETE` trả 405 |
| Hàm trong `frontend/src/lib/` | `null`, mốc 10 giây, đường lan truyền rỗng |

**Cái nào CI chạy sẵn:**

- `ruff check .` và `ruff format --check .` trong `aiops-platform/training` quét cả thư mục này, nên code phải đạt, dòng tối đa 100 ký tự.
- Mọi file `*.test.mjs` dưới `aiops-platform/` được CI chạy tự động, nhưng CI **không cài gói npm** của phần này. File test chỉ được dùng `node:test` và hàm trong `lib/`, không import React.
- `pytest` của CI chỉ chạy `training/tests`, nên **test Python của phần này không được CI chạy**; kiểm kiểu và build của React cũng vậy. Thêm bước CI thì phải sửa `.github/`, ngoài đường dẫn được phép. Vì vậy chạy tay và dán kết quả vào PR.

### 9.2. Bảng nghiệm thu bằng mắt

Mở từng sự cố mẫu, so với các số này (đọc từ file kết quả ngày 30/12/2026):

| Sự cố | Triệu chứng | Nghi ngờ số 1 | Điểm | Đường lan truyền | SimpleRCA | BARO |
| --- | --- | --- | ---: | --- | --- | --- |
| C2 s3001 `inc-716c…` | `course` | `course` | 0,967 | `course ⇒ ai-worker` | `course` | `course` |
| C3 s3001 `inc-45e0…` | `ai-worker` | `ai` | 0,600 | `ai ⇒ ai-worker` | `media` | `ai` |
| C3 s3001 `inc-9582…` | `ai-worker` | `ai` | 0,600 | `ai ⇒ ai-worker` | `course` | `scheduler` |
| C4 s3002 `inc-0343…` | `gateway` | `media` | 0,931 | `media ⇒ ai-worker` | `media-worker` | `ai-worker` |
| C6 s3003 `inc-6a49…` | `gateway` | `identity` | 0,800 | không có | `course` | `course` |

Với toàn bộ final test (`--analysis rq4-full`): 22 lần phân tích, 18 incident, 6 lần không có sự cố.

### 9.3. Kiểm trước khi mở PR

```bash
node aiops-platform/experiments/freeze/freeze.mjs check --allow-test-runs --ledger aiops-platform/experiments/ledger.jsonl
```

Kết quả phải là `"errors": []`. Kiểm bản build đã commit đúng với mã nguồn: vào `frontend/`, chạy `pnpm install --frozen-lockfile && pnpm build`, sau đó `git status` không được hiện file nào đổi. Chạy thêm `freeze_results.py check --hashes-only` để chắc gói kết quả còn nguyên, và mở trang một lần khi đã ngắt mạng.

## 10. Dùng trong demo và báo cáo

**Demo.** Trang thay phần đọc JSON trên terminal ở bước B4; các bước khác giữ nguyên:

1. B3 vẫn chạy `scripts/demo_analyze.sh` trước hội đồng (khoảng 65 giây).
2. Tải lại trang, sự cố vừa phân tích hiện ở đầu danh sách. Mở chi tiết, đi từ nghi ngờ số 1 tới bằng chứng.
3. Chép `trace_id` từ thẻ bằng chứng, mở trong Grafana để cho thấy bằng chứng có thật.
4. **Dự phòng:** trang lỗi thì quay lại lệnh B4 cũ; phân tích lỗi thì mở trang với `sample-data`.

**Báo cáo.** Thêm một mục ngắn ở chương 2 (thiết kế hệ thống): sơ đồ luồng, bảng địa chỉ API, một ảnh chụp màn hình chi tiết. Câu nên dùng: "Giao diện đọc kết quả sau khi pipeline chạy xong, không giám sát trực tiếp." Không kể phần này là đóng góp nghiên cứu.

## 11. Rủi ro và việc cần chốt

| Rủi ro | Cách xử lý |
| --- | --- |
| Lấn thời gian viết báo cáo | Luật dừng ở mục 8 |
| Sửa giao diện mà quên build lại, lúc demo hiện bản cũ | Bước kiểm bản build ở mục 9.3 |
| Trang hiện số khác báo cáo | API trả nguyên văn file; không tính lại; bảng nghiệm thu 9.2 |
| Hội đồng tưởng hệ thống chạy trực tiếp | Dòng chữ cố định ở thanh bên: "Kết quả đã phân tích xong, không giám sát trực tiếp" |
| Hội đồng hỏi vì sao code nằm trong `final-test-v1/` | Trả lời: để giữ được phép kiểm đóng băng của final test |

| Cần chốt | Đề xuất |
| --- | --- |
| Có hiện đáp án khi demo không? | Không bật trên trang. Đối chiếu ở bước B5 bằng lệnh như cũ, để thấy rõ engine không đọc đáp án |
| Có đóng gói Docker không? | Không. Thêm service vào Compose phải sửa file đã đóng băng |
