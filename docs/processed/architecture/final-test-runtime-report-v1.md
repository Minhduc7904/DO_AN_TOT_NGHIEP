# Runtime, tài nguyên và trade-off RQ5 trên test v1

> **Task:** `task-05_benchmark-runtime-and-resources` (tuần 20), [card](../plan/weekly/week-20_2026-12-13_to_2026-12-19/task-05_benchmark-runtime-and-resources.md).
>
> **Trạng thái:** viết ngày 07/12/2026. Số đo từ đợt benchmark 04:49Z–05:55Z ngày 07/12/2026 trên worktree freeze `599f9a0`, theo luật đo chốt ở card (commit `ccebbaf`) trước lần đo đầu tiên. Script, số đo thô và tóm tắt ở [`aiops-platform/training/evaluations/final-test-v1/runtime/`](../../../aiops-platform/training/evaluations/final-test-v1/runtime/README.md).
>
> **Tài liệu liên quan:**
> - [Evaluation protocol v1](evaluation-protocol-v1.md) mục 19 (ranh giới số đo hệ thống), 15.4 (E4).
> - [Bản đăng ký trước](final-test-preregistration-v1.md) mục 2.4 (E4).
> - Chất lượng RCA và chi phí E4 theo artifact: [final-test-rca-report-v1](final-test-rca-report-v1.md). Báo cáo đó không báo thời gian vì artifact tuần 19 đo lúc máy bận; báo cáo này thay phần thời gian.
>
> **Bảng:** mọi bảng chép nguyên văn từ `runtime/summary/tables/<id>.md`, nằm giữa marker `<!-- runtime-table:… -->`. `summarize.py --check` dựng lại bảng từ số đo thô và artifact, rồi so với tài liệu này (mục 8).

## 0. Đọc nhanh

- **Đo gì:** lệnh `analyze rq4-full` của thủ tục đã freeze trên 22 run test. Một lần khởi động, rồi 3 lần lặp × 22 run = 66 lần đo, trên máy không chạy container nào. Cả 66 lần đo đều đạt hai bước kiểm (mục 1.3): output trùng nội dung bản tham chiếu, nên số đo là thời gian của đúng phép tính đã cho kết quả ở báo cáo RCA.
- **Toàn lệnh:** trung vị 55,7 s wall-clock (51,6–69,5 s), peak RSS 3 074 MiB (3 000–3 533 MiB). Ba phần lớn nhất là kiểm chất lượng (`quality`, 21,2 s), trích feature (15,1 s) và bước RCA của BARO (14,8 s). Detector (0,70 s) và gom incident (0,06 s) nhỏ hơn nhiều.
- **RCA theo phương pháp, trên run có incident:**
  - BARO 14,8 s mỗi run, gần hết là dựng ma trận metric (14,6 s);
  - engine 1,29 s, Graph-aware simple 1,09 s;
  - `base-manual-auto` 0,35 s, SimpleRCA 0,26 s;
  - ba baseline điểm bất thường còn lại có trung vị dưới 0,1 s.
- **E4:** trung vị của mỗi incident matched `T_engine` 1,20 s (1,04–2,46 s), `T_base` của `base-manual-auto` 0,34 s (0,27–0,49 s), trên 16 incident. Cả hai đều kết luận đúng 16/16, nên không có nhóm kết luận sai. Không quy đổi thành thời gian của người.
- **Trade-off RQ5 (mục 6), chỉ mô tả:**
  - engine và `base-manual-auto` cùng đúng Top-1 16/16;
  - engine đọc nhiều modality nhất, có nhiều trường giải thích nhất ở hạng 1 và có bước RCA dài hơn `base-manual-auto` (trung vị 1,29 s so với 0,35 s mỗi run có incident, cùng ranh giới gồm I/O);
  - `base-manual-auto` là phương pháp duy nhất ghi nhật ký thao tác;
  - không phương pháp nào có bước fit riêng trên train.
- **Giới hạn chính** (mục 7): máy dùng chung (ứng dụng cá nhân mở, swap đầy; toàn lệnh lệch trung vị 1,5 % giữa 3 lần lặp), robust z và Isolation Forest không đo, `rca_runtime_per_incident` chỉ có ở 3 phương pháp, không có peak RSS từng bước, tiêu chí hai cột định tính chốt sau khi tác giả đã thấy E2.

## 1. Thiết lập đo

### 1.1. Lệnh, đầu vào, số lần

- Code: worktree `~/DATN/wt-frozen-final-test-v1`, detached tại merge commit freeze `599f9a08f1ee998ffcf60f830a30b72f5c905fc0`, môi trường `uv sync --frozen --group baro`. `freeze.mjs check --allow-test-runs --require-external` trước đợt đo không lỗi (`raw/freeze-check.json`).
- Lệnh cho mỗi run, từ `aiops-platform/training` của worktree freeze, bọc bằng `/usr/bin/time -v`:

  ```bash
  uv run --frozen aiops-training analyze --telemetry ~/DATN/final-analysis-v1/work/runs/<run>/telemetry \
    --with-baselines --out-root ~/DATN/runtime-bench-v1/out/<lần> --analysis-id rq4-full
  ```

  `analyze` tự ghi vào `<out-root>/<run>/rq4-full/`. Đây là đúng lệnh `rq4-full` của `final-analysis.sh prepare`. Đầu vào là bản chép artifact campaign của task-06 tuần 19.
- Thứ tự: một lần khởi động (run đầu của lần 1, không tính), rồi 3 lần lặp × 22 run. Lần 1 theo tên run tăng dần; lần 2 và lần 3 xoay vòng 7 và 14 vị trí. Cả đợt chạy tuần tự trong một unit `systemd-run --user`.
- Không lần đo nào bị bỏ (`summary.json`: `missing` rỗng).

### 1.2. Máy và điều kiện "máy rảnh"

- CPU Intel Core i5-12400 (12 luồng), RAM 15 GiB, swap 4 GiB, Ubuntu 24.04.5 (kernel 7.0.0-43), Python 3.12.3, uv 0.12.5, GNU time 1.9 (`raw/machine.txt`).
- Trước mỗi lần đo, script ghi load average, `free -h`, 10 tiến trình dùng CPU cao nhất và số container Docker (`raw/rep<k>/<run>/env.txt`):
  - container Docker đang chạy: 0 ở cả 66 lần;
  - load average 1 phút: 1,17–1,98, dưới ngưỡng 2,0 của luật đo. 58 lần đo bắt đầu ngay; 7 lần chờ 15 s, 1 lần chờ 45 s;
  - RAM available 8,1–8,9 GiB; swap đã dùng gần hết 4 GiB ở cả 66 lần, do các ứng dụng đang mở (mục 7).
- Ứng dụng cá nhân (IDE, trình duyệt, Discord) không tắt, đúng như luật đo cho phép.

### 1.3. Kiểm cùng một phép tính

- **Bước 1** (trước đợt đo): 2 601 file của `~/DATN/final-analysis-v1/work` khớp sha256 trong `final-test-v1/pipeline/predictions-sha256.json`, không thiếu, không lệch (`raw/index-check.json`).
- **Bước 2** (mỗi lần đo): `verify_output.py` so output của lần đo với `work/pipeline/<run>/rq4-full/` bằng `compare()` của `analysis/compare_rerun.py` tuần 19. Cả 67 lần, gồm lần khởi động, đạt. Hai ngoại lệ được chấp nhận ghi ở [README runtime](../../../aiops-platform/training/evaluations/final-test-v1/runtime/README.md#bước-kiểm-2):
  - trường còn khác chỉ là số đo của chính lần chạy (`T_base_seconds`, `matrix_seconds`, `max_rss_mb`);
  - bản tham chiếu có thêm đúng 7 file do vòng `detect` riêng của `final-analysis.sh` sinh sau `analyze`.
- Hai lần chạy đầu của script dừng giữa chừng vì lỗi của script, không phải của pipeline. Cả hai đều bị bỏ, và cả đợt chạy lại từ đầu (README runtime, mục "Sự cố"). Số đo trong báo cáo chỉ đến từ lần chạy thứ ba, liền mạch.

### 1.4. Ranh giới số đo (protocol mục 19.1)

- `analyze` gọi từng lệnh `aiops-training` **trong cùng tiến trình** và đo bằng `perf_counter` (`_cli` của `pipeline/analyze.py`). Vì vậy số của từng bước gồm đọc/ghi file và import lần đầu của lệnh, nhưng không gồm khởi động trình thông dịch.
- Toàn lệnh (wall-clock của GNU time) gồm thêm khởi động `uv` và Python.
- `rca_runtime_per_incident` là `T_base_seconds` trong `timings.jsonl`: `perf_counter` quanh phần RCA của một incident. Chỉ RCA engine, `base-manual-auto` và BARO ghi file này. I/O trong khoảng đo khác nhau giữa ba phương pháp (bảng ở mục 3).
- **Sửa mô tả của luật đo.** Mục 5 của luật đo ghi "gồm khởi động Python" cho các bước và `includes_io` = không cho `rca_runtime_per_incident`. Đọc lại code cho thấy hai mô tả này sai:
  - các bước không gồm khởi động trình thông dịch;
  - `T_base_seconds` của engine và `base-manual-auto` có đọc file input bên trong khoảng đo.

  Ranh giới đo và số đo không đổi; chỉ nhãn được sửa theo code (ghi ở card).

## 2. Thời gian theo bước

<!-- runtime-table:stages -->
**Thời gian theo bước chung (giây; 66 lần đo = 22 run × 3 lần lặp)**

| Bước | includes_io | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- | --- |
| Toàn lệnh `analyze` (wall-clock, GNU time) | có | 66 | 56,872 | 55,660 | 51,630 | 69,530 |
| `quality` (báo riêng) | có | 66 | 21,486 | 21,183 | 20,116 | 24,089 |
| `feature_extraction_time` (`features`) | có | 66 | 15,420 | 15,072 | 14,235 | 18,014 |
| `detector_inference_time` (`apply_baseline` + 2 × `detect`) | có | 66 | 0,707 | 0,700 | 0,659 | 0,843 |
| `incident_correlation_time` (`incidents`) | có | 66 | 0,063 | 0,057 | 0,053 | 0,091 |

- Mỗi bước là `perf_counter` quanh một lệnh `aiops-training` mà `analyze` gọi trong cùng tiến trình (`steps[].seconds` của `pipeline-manifest.json`): gồm đọc/ghi file và import lần đầu của lệnh, không gồm khởi động trình thông dịch.
- Toàn lệnh gồm thêm khởi động `uv` và Python, chép đầu vào, các bước RCA (bảng sau) và ghi manifest, tóm tắt.
- Nguồn: `raw/rep<k>/<run>/pipeline-manifest.json`, `time-v.txt`; giá trị thô ở `summary/raw-values.csv`.
<!-- /runtime-table:stages -->

- Trên mọi run, kiểm chất lượng và trích feature chiếm khoảng 2/3 thời gian toàn lệnh. Hai bước này đọc toàn bộ telemetry của run.
- Max của toàn lệnh (69,5 s) rơi vào `test-c3-healthy-spike-s3004` (lần lặp 1), run có telemetry lớn và 2 incident. Max của bước `quality` (24,1 s) rơi vào `test-c2-healthy-spike-s3004`, run có telemetry lớn nhất (13,3 MiB, mục 5). Giá trị từng lần đo ở `summary/raw-values.csv`.

<!-- runtime-table:rca-steps -->
**Thời gian bước RCA theo phương pháp (giây, gồm I/O; 48 lần đo trên run có incident)**

| Phương pháp | count | mean | median | min | max | median khi không có incident (18 lần đo) |
| --- | --- | --- | --- | --- | --- | --- |
| RCA engine | 48 | 1,770 | 1,286 | 1,077 | 5,486 | 0,065 |
| Ngưỡng tĩnh | 48 | 0,067 | 0,066 | 0,062 | 0,099 | 0,077 |
| Max anomaly | 48 | 0,084 | 0,089 | 0,064 | 0,128 | 0,065 |
| SimpleRCA | 48 | 0,360 | 0,256 | 0,186 | 1,324 | 0,006 |
| BARO | 48 | 14,849 | 14,770 | 14,152 | 16,077 | 14,611 |
| base-manual-auto | 48 | 0,425 | 0,352 | 0,275 | 1,286 | 0,011 |
| Earliest anomaly | 48 | 0,074 | 0,067 | 0,063 | 0,109 | 0,063 |
| Graph-aware simple | 48 | 1,504 | 1,087 | 0,945 | 4,370 | 0,062 |

- Một số mỗi lần đo: tổng thời gian lệnh của phương pháp cho mọi incident của run (16 run fault: 14 run 1 incident, 2 run C3 2 incident). Bốn baseline điểm bất thường chạy qua `rca-baselines --baseline <tên>`.
- Cột cuối: 6 run khỏe không có incident. Lệnh đọc input và incident record rỗng rồi thoát; BARO vẫn dựng ma trận metric trước khi xét incident.
- Lệnh chạy trong tiến trình của `analyze` (không khởi động trình thông dịch mới); lệnh đầu tiên dùng một thư viện chịu thời gian import của thư viện đó.
- Nguồn: `steps[].seconds` của `pipeline-manifest.json`.
<!-- /runtime-table:rca-steps -->

- Hai run C3 có 2 incident, nên bước RCA của engine và Graph-aware simple ở hai run này dài gấp khoảng hai lần. Đó là phần max (5,49 s và 4,37 s ở run `test-c3-healthy-spike-s3004`).
- Thời gian bước của BARO gần như không đổi giữa run có và không có incident: lệnh dựng ma trận metric trước khi xét incident (mục 3).

## 3. Thời gian RCA mỗi incident

<!-- runtime-table:per-incident -->
**`rca_runtime_per_incident` (giây)**

| Phương pháp | includes_io | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- | --- |
| RCA engine | đọc một phần input | 54 | 1,519 | 1,224 | 1,024 | 2,807 |
| base-manual-auto | đọc input | 54 | 0,370 | 0,345 | 0,264 | 0,729 |
| BARO | không | 54 | 0,0352 | 0,0338 | 0,0259 | 0,0639 |
| BARO: dựng ma trận metric, một lần mỗi run (`matrix_seconds`) | đọc input | 48 | 14,702 | 14,613 | 14,009 | 15,930 |

- Mỗi giá trị là `T_base_seconds` của một incident trong một lần lặp (18 incident × 3 lần lặp): `perf_counter` quanh phần RCA của incident; không gồm đọc config, incident record và ghi kết quả.
- I/O trong khoảng đo, theo code tại `599f9a0`: engine nạp span, log và bảng z trước vòng incident nhưng dựng graph từ `spans.parquet` và đọc `edge_windows_z.parquet` bên trong (`compute_components`); base-manual-auto đọc `metrics.parquet`, `spans.parquet`, `logs.parquet` bên trong (`run_manual`); BARO xếp hạng trên ma trận đã có trong bộ nhớ.
- BARO dựng ma trận từ `metrics.parquet` một lần mỗi run, trước vòng incident (`matrix_seconds`; chỉ ghi ở 16 run có incident × 3 lần lặp). Run không có incident vẫn dựng ma trận (bảng bước RCA). Năm phương pháp còn lại không ghi `timings.jsonl` tại `599f9a0`.
- Nguồn: `raw/rep<k>/<run>/timings/<phương pháp>.jsonl`.
<!-- /runtime-table:per-incident -->

- Các giá trị lớn nhất của engine (2,3–2,8 s) thuộc các run healthy-spike C2, C3, C4. Các run này có `spans.parquet` lớn hơn run normal-mixed (khoảng 9,3 MiB), và engine dựng graph từ file này trong khoảng đo; đây là liên hệ quan sát được, chưa tách riêng nguyên nhân.
- Ba con số không cùng ranh giới I/O, nên không so trực tiếp. Muốn so thời gian của mọi phương pháp trên cùng ranh giới, dùng thời gian bước ở mục 2 (cùng ranh giới, gồm I/O).

## 4. Thời gian E4

<!-- runtime-table:e4-time -->
**Thời gian E4 mỗi incident matched (giây; trung vị 3 lần lặp của mỗi incident)**

| Đại lượng | Nhóm | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- | --- |
| `T_engine` (RCA engine) | mọi incident | 16 | 1,4344 | 1,1968 | 1,0416 | 2,4624 |
| `T_engine` (RCA engine) | kết luận đúng | 16 | 1,4344 | 1,1968 | 1,0416 | 2,4624 |
| `T_engine` (RCA engine) | kết luận sai | 0 | không | không | không | không |
| `T_base` (base-manual-auto) | mọi incident | 16 | 0,3468 | 0,3416 | 0,2681 | 0,4861 |
| `T_base` (base-manual-auto) | kết luận đúng | 16 | 0,3468 | 0,3416 | 0,2681 | 0,4861 |
| `T_base` (base-manual-auto) | kết luận sai | 0 | không | không | không | không |

- 16 incident matched của tập run RCA (`matched_incident_id` trong `rca/rq4-full/rca-engine.json`), mỗi incident 3 lần lặp.
- Đúng/sai lấy từ artifact đã freeze: `end_to_end_top1_hit` (engine), `diagnosis_cost.conclusion_correct` (base-manual-auto). Cả hai đúng 16/16 nên nhóm sai rỗng.
- Không quy đổi thành thời gian của người (bản đăng ký mục 2.4). Giá trị từng lần lặp ở `e4.<phương pháp>.per_incident` của `summary/summary.json`.
<!-- /runtime-table:e4-time -->

- Bản đăng ký mục 2.4 định báo `T_engine` và `T_base` từ artifact; báo cáo RCA thay số đó bằng số đo trên máy rảnh của task này vì artifact đo lúc máy bận. Định nghĩa không đổi: `T_engine` là `T_base_seconds` của lệnh `rca-engine` cho incident matched, `T_base` là `T_base_seconds` của `base-manual-auto` cho cùng incident.
- Hai số không cùng ranh giới I/O (mục 3), và cả hai là thời gian máy, không phải thời gian chẩn đoán của người.
- Theo protocol mục 19.4, bảng chỉ mô tả, không kiểm định.

## 5. Tài nguyên và kích thước artifact

<!-- runtime-table:resources -->
**Tài nguyên của toàn lệnh `analyze` (66 lần đo; GNU time 1.9)**

| Đại lượng | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- |
| Peak RSS (MiB) | 66 | 3 145,9 | 3 074,4 | 3 000,3 | 3 532,9 |
| CPU user (giây) | 66 | 62,52 | 61,31 | 57,04 | 75,90 |
| CPU system (giây) | 66 | 7,81 | 7,76 | 6,75 | 9,48 |
| Major page fault | 66 | 91 | 8 | 0 | 2 392 |
| Load average 1 phút trước khi đo | 66 | 1,51 | 1,49 | 1,17 | 1,98 |

- Peak RSS là `Maximum resident set size` của tiến trình lớn nhất trong cây tiến trình mà GNU time chờ; CPU user + system gồm mọi tiến trình con. Không có peak RSS từng lệnh con.
- Nguồn: `raw/rep<k>/<run>/time-v.txt`, `env.txt`.
<!-- /runtime-table:resources -->

- 18 lần đo không có major page fault nào; trung vị 8, lớn nhất 2 392 (`test-c3-healthy-spike-s3004`, lần lặp 1). Major page fault là lần đọc trang từ đĩa (trang của file hoặc trang đã bị đẩy ra swap); GNU time không tách hai loại, nên không biết tiến trình đo có bị swap hay không.

<!-- runtime-table:sizes -->
**Kích thước artifact theo run (MiB; lần lặp 1)**

| Phần | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- |
| Đầu vào: thư mục telemetry của run (gồm feature của campaign) | 22 | 7,315 | 5,048 | 3,906 | 13,280 |
| Output `rq4-full`: tổng | 22 | 7,817 | 5,593 | 4,423 | 13,852 |
| Output: telemetry chép từ đầu vào (trừ feature mới) | 22 | 7,175 | 4,909 | 3,777 | 13,133 |
| Output: feature 30 s | 22 | 0,357 | 0,350 | 0,326 | 0,394 |
| Output: anomaly và incident | 22 | 0,086 | 0,086 | 0,077 | 0,102 |
| Output: kết quả RCA engine | 16 | 0,099 | 0,090 | 0,079 | 0,181 |
| Output: kết quả Ngưỡng tĩnh | 16 | 0,007 | 0,006 | 0,006 | 0,012 |
| Output: kết quả Max anomaly | 16 | 0,007 | 0,007 | 0,006 | 0,012 |
| Output: kết quả SimpleRCA | 16 | 0,017 | 0,016 | 0,013 | 0,034 |
| Output: kết quả BARO | 16 | 0,018 | 0,016 | 0,015 | 0,033 |
| Output: kết quả base-manual-auto | 16 | 0,007 | 0,006 | 0,006 | 0,012 |
| Output: kết quả Earliest anomaly | 16 | 0,007 | 0,007 | 0,006 | 0,012 |
| Output: kết quả Graph-aware simple | 16 | 0,082 | 0,076 | 0,063 | 0,151 |

- Số byte của file thật (protocol mục 19.3). Kết quả RCA chỉ có ở 16 run có incident; run khỏe không có thư mục `results/`.
- Output trùng nội dung bản tham chiếu `work/pipeline/<run>/rq4-full/` (bước kiểm 2), nên kích thước không đổi giữa các lần lặp.
- Nguồn: `raw/rep1/<run>/sizes.json`.
<!-- /runtime-table:sizes -->

- Output `rq4-full` của một run gồm chủ yếu bản chép telemetry đầu vào (trung vị 4,9 MiB trên tổng 5,6 MiB). Feature, anomaly, incident và kết quả của 8 phương pháp cộng lại dưới 1 MiB mỗi run.
- Kết quả của engine và Graph-aware simple lớn hơn các baseline khác, vì hai phương pháp ghi thêm graph của mỗi incident (`graphs/`). Kết quả engine còn ghi điểm và lý do của mọi candidate ở `diagnostics`.

<!-- runtime-table:export -->
**`telemetry_query_export_time` (giây; 22 run, campaign test)**

| Đại lượng | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- |
| Bước `export` của runner | 22 | 858,1 | 799,2 | 58,1 | 3 772,5 |

- `finished_at − started_at` của `steps.export` trong `run-manifest.json` của campaign: truy vấn Prometheus, Tempo, Loki và ghi Parquet lúc stack còn chạy. Không đo lại trên máy rảnh; không cộng vào thời gian phân tích.
- Nguồn: `~/DATN/final-analysis-v1/work/runs/<run>/run-manifest.json` (bản chép artifact campaign); từng run ở `telemetry_query_export_seconds.per_run` của `summary/summary.json`.
<!-- /runtime-table:export -->

- Thời gian export thay đổi rất rộng giữa các run: 58–71 s ở 5 run healthy-spike, 3 773 s và 2 188 s ở hai run healthy-spike còn lại (C2, C6), 636–1 086 s ở 15 run normal-mixed.
- Báo cáo này không phân tích nguyên nhân chênh lệch. Số này đo lúc stack còn chạy, có lúc trùng với việc khác trên máy, nên chỉ cho biết bậc độ lớn của bước export ở campaign test.

## 6. Trade-off RQ5

RQ5 (plan v0.4): trade-off giữa chất lượng, runtime, độ phức tạp và khả năng giải thích. Bảng dưới chỉ mô tả, không thuộc giả thuyết đăng ký nào. Tiêu chí của hai cột định tính đã chốt trong card trước lần đo (mục 7, sai lệch về thời điểm chốt).

<!-- runtime-table:tradeoff -->
**Trade-off RQ5 theo phương pháp RCA (mô tả, không thuộc giả thuyết đăng ký)**

| Phương pháp | Top-1 end-to-end | MRR end-to-end | `rca_runtime_per_incident` trung vị (giây) | Bước RCA trung vị mỗi run có incident (giây, gồm I/O) | Tham số đã chọn (lá `overrides`) | Modality đọc trực tiếp | Fit riêng trên train | Trường giải thích của hạng 1 (trên incident matched) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RCA engine | 16/16 | 1,000 | 1,2240 | 1,286 | 6 | điểm fused, z-score feature, trace, log, graph (từ trace) | không | evidence 16/16; đường lan truyền 13/16; mechanism 16/16; điểm thành phần 16/16 |
| Ngưỡng tĩnh | 12/16 | 0,775 | không ghi | 0,066 | 0 | điểm ngưỡng tĩnh | không | evidence 16/16 |
| Max anomaly | 12/16 | 0,844 | không ghi | 0,089 | 0 | điểm fused | không | evidence 16/16 |
| SimpleRCA | 7/16 | 0,558 | không ghi | 0,256 | 3 | feature metric, trace, log | không | evidence 16/16 |
| BARO | 7/16 | 0,571 | 0,0338 | 14,770 | 2 | metric | không | evidence 16/16 |
| base-manual-auto | 16/16 | 1,000 | 0,3452 | 0,352 | 3 | metric, trace, log | không | evidence 16/16; nhật ký thao tác 16/16 |
| Earliest anomaly | 12/16 | 0,775 | không ghi | 0,067 | 0 | điểm fused | không | evidence 16/16 |
| Graph-aware simple | 12/16 | 0,833 | không ghi | 1,087 | 2 | điểm fused, graph (từ trace) | không | evidence 16/16; đường lan truyền 7/16 |

- Chất lượng: `summary.end_to_end` của `rca/rq4-full/<phương pháp>.json` (n = 16 eligible fault run), cùng nguồn với bảng `e2-methods` của báo cáo RCA.
- Runtime: `T_base_seconds` (chỉ 3 phương pháp ghi) và `steps[].seconds` của bước RCA (48 lần đo trên 16 run có incident).
- Tham số: số giá trị lá trong `overrides` của khối phương pháp ở `configs/rca-engine-v1.json` (engine) hoặc `configs/rca-e2-v1.json` (baseline). Tham số cố định trong file config riêng của mỗi phương pháp không được đếm.
- Modality và fit: đọc từ code tại `599f9a0` (ghi nguồn ở `MODALITY` của `summarize.py`). Điểm fused và z-score dùng baseline chung fit trên train của detector; không phương pháp nào có bước fit riêng.
- Giải thích: số `RcaIncidentResult` (trên 16 incident matched) có trường không rỗng: `ranking[0].evidence`, `propagation_path`, `mechanism`, `components`, và `operation_log`. Chỉ đếm trường có mặt, không chấm chất lượng giải thích.
<!-- /runtime-table:tradeoff -->

Đọc bảng:

- **Chất lượng** chép từ artifact `rq4-full`, trùng bảng `e2-methods` của [báo cáo RCA](final-test-rca-report-v1.md#22-top-1-top-3-mrr-của-mọi-phương-pháp-và-mốc). Kiểm định ghép cặp của E2 nằm ở báo cáo đó; bảng này không thêm kết luận nào về khác biệt chất lượng.
- **Runtime:**
  - trên cùng ranh giới (bước RCA, gồm I/O), engine và Graph-aware simple khoảng 1–1,3 s mỗi run có incident; BARO khoảng 14,8 s; các baseline còn lại dưới 0,4 s;
  - các bước chung trước RCA (kiểm chất lượng, feature, detector, incident) mất khoảng 37 s mỗi run; bước RCA của 7 phương pháp dưới 1,3 s (trung vị), của BARO 14,8 s.
- **Độ phức tạp:**
  - Số tham số chỉ đếm giá trị đã chọn trên validation (`overrides`): engine có 6 (5 trọng số và `max_path_length`). BARO đếm 2 (`pre_seconds`, `post_seconds`), nhưng luật của tập ứng viên đặt đoạn sau bằng đoạn trước, nên thực chất chỉ một giá trị được chọn.
  - Engine còn nhiều tham số cố định trong `rca-engine-dev-v1.json` (luật evidence, graph, tie-break), và các baseline cũng có tham số cố định trong config riêng. Cách đếm chỉ `overrides` hẹp hơn tiêu chí (a) đã chốt (đếm mọi giá trị lá của khối phương pháp trừ trường định danh): các trường còn lại của khối là định danh, lineage hoặc lặp lại `overrides` (ghi ở card, mục sửa mô tả). Tham số cố định trong config riêng không được đếm, nên cột này đánh giá thấp độ phức tạp cấu hình của mọi phương pháp.
  - Về modality: engine đọc nhiều modality nhất (điểm bất thường, z-score, trace, log, graph). BARO chỉ đọc metric; ba baseline điểm bất thường chỉ đọc điểm của detector.
- **Khả năng giải thích:**
  - mọi phương pháp đều có evidence ở hạng 1;
  - chỉ engine có `mechanism` và điểm thành phần;
  - engine và Graph-aware simple có đường lan truyền ở một phần incident (13/16 và 7/16);
  - chỉ `base-manual-auto` có nhật ký thao tác.

  Cột này chỉ đếm trường có mặt, không đánh giá evidence có đúng hay hữu ích không.
- **Tóm lại**, ở dạng mô tả:
  - so với `base-manual-auto`, engine có bước RCA dài hơn (trung vị 1,29 s so với 0,35 s mỗi run có incident, cùng ranh giới) và đọc thêm điểm bất thường, z-score và graph; output của engine có thêm `mechanism`, điểm thành phần và đường lan truyền;
  - về chất lượng end-to-end, engine và `base-manual-auto` cùng đúng 16/16 run test, không có cặp bất đồng; theo bản đăng ký mục 2.2, đây là "không đủ bằng chứng để kết luận khác biệt", không phải "bằng";
  - trên các baseline còn lại, chênh lệch Top-1 xem kết luận E2 ở báo cáo RCA.

## 7. Giới hạn

- **Máy dùng chung.**
  - Ứng dụng cá nhân vẫn mở; swap 4 GiB gần đầy suốt đợt đo; load average trước khi đo 1,2–2,0.
  - Số đo là mô tả cho máy này, không tổng quát cho máy khác.

  Bảng dưới cho biết tải nền và swap làm số đo dao động bao nhiêu giữa 3 lần lặp của cùng một run:

<!-- runtime-table:stability -->
**Độ ổn định giữa 3 lần lặp của cùng một run**

| Đại lượng | Số run hoặc lần đo | median | max |
| --- | --- | --- | --- |
| Toàn lệnh `analyze` (wall-clock) | 22 | 1,5 % | 6,3 % |
| `quality` | 22 | 2,9 % | 9,3 % |
| `feature_extraction_time` | 22 | 3,2 % | 8,8 % |
| Bước RCA: RCA engine | 16 | 6,3 % | 45,3 % |
| Bước RCA: base-manual-auto | 16 | 7,9 % | 21,4 % |
| Bước RCA: BARO | 16 | 3,9 % | 7,2 % |
| Toàn lệnh / trung vị của run, lần đo có ≥ 100 major page fault | 16 | 1,000 | 1,043 |
| Toàn lệnh / trung vị của run, lần đo có < 100 major page fault | 50 | 1,000 | 1,059 |

- Sáu dòng đầu: với mỗi run, (max − min) / trung vị của 3 lần lặp, theo phần trăm; cột median và max lấy trên các run. Bước RCA chỉ tính 16 run có incident.
- Hai dòng cuối: thời gian toàn lệnh của từng lần đo chia cho trung vị 3 lần lặp của run đó (cột thứ hai là số lần đo), tách theo số major page fault của lần đo (`time-v.txt`).
- Chỉ cho biết mức dao động giữa các lần lặp; không có lần đo đối chứng khi swap trống, nên không tách được phần chậm đều do tải nền.
- Nguồn: `summary/raw-values.csv`.
<!-- /runtime-table:stability -->

  - **Toàn lệnh và các bước dài ổn định:** toàn lệnh lệch trung vị 1,5 % giữa 3 lần lặp, tối đa 6,3 %; `quality` và trích feature lệch tối đa khoảng 9 %. Nếu swap gây chậm thất thường thì các lần lặp sẽ lệch nhau nhiều hơn mức này.
  - **Lần đo phải đọc đĩa nhiều không chậm hơn:** 16 lần đo có ít nhất 100 major page fault có thời gian toàn lệnh bằng trung vị của run (tỉ lệ trung vị 1,000, tối đa 1,043), như 50 lần đo còn lại (1,000, tối đa 1,059).
  - **Bước RCA ngắn dao động nhiều hơn:** bước này chỉ khoảng 0,3–1,3 s, nên vài trăm ms chậm đã thành phần trăm lớn.
    - Mức 45,3 % của engine đến từ một lần lặp: `test-c4-normal-mixed-s3001` lần 3 mất 1,74 s, so với 1,19 s và 1,20 s ở hai lần kia.
    - Các bảng ở mục 2–4 dùng trung vị, nên một lần chậm như vậy ít ảnh hưởng.
  - **Phần chưa biết:** không có lần đo đối chứng khi swap trống. Nếu máy chật bộ nhớ làm mọi lần đo chậm đều nhau, 3 lần lặp sẽ không lộ ra điều đó. Vì vậy con số tuyệt đối chỉ đúng cho máy và điều kiện này. Thứ tự giữa các phương pháp khó bị đổi, vì chênh lệch giữa chúng lớn hơn nhiều so với mức dao động trên.
  - **Peak RSS** là bộ nhớ chính tiến trình đo dùng, nên swap của ứng dụng khác không làm sai con số khoảng 3,0 GiB.
- **Robust z và Isolation Forest không đo.** `analyze` chỉ chạy detector fused và static; hai detector này là bước riêng của thủ tục. RQ5 vì vậy chỉ so phương pháp RCA và các bước chung của pipeline.
- **`rca_runtime_per_incident` chỉ có ở 3 phương pháp.** Năm phương pháp còn lại không ghi `timings.jsonl` tại `599f9a0`, và sau freeze không sửa code. Ba số có sẵn cũng không cùng ranh giới I/O (mục 3).
- **Không có peak RSS từng bước.** GNU time chỉ đo cả lệnh; `max_rss_mb` mà một số lệnh in ra là peak RSS của cả tiến trình `analyze` tới lúc đó, không phải của riêng lệnh đó.
- **`telemetry_query_export_time` không đo lại** (mục 5): số lấy từ campaign, đo lúc stack chạy.
- **Tiêu chí hai cột định tính chốt sau khi đã thấy E2.** Card yêu cầu chốt trước khi task-03 merge, nhưng task-03 đã merge (PR #147) trước khi task này bắt đầu, và người viết luật đã đọc kết quả E2.
  - Để giảm chọn tiêu chí theo kết quả, tiêu chí chỉ dùng config đã freeze, đối số lệnh và trường có trong output, không dùng Top-1, MRR hay đúng/sai của run nào.
  - Việc đếm tham số theo `overrides` bỏ qua tham số cố định (mục 6).
- **Mô tả ranh giới trong luật đo có hai chỗ sai** (mục 1.4). Đã sửa nhãn theo code; ranh giới và số đo không đổi.

## 8. Tái lập

Từ thư mục `aiops-platform/training/evaluations/final-test-v1/runtime/` của nhánh này:

```bash
# Đo lại (cần worktree freeze, ~/DATN/final-analysis-v1/work, máy rảnh; khoảng 70 phút)
systemd-run --user --unit=w20-runtime-bench --collect --setenv=RAW=$PWD/raw \
  --setenv=PATH=$PATH --setenv=HOME=$HOME --working-directory=$PWD bash $PWD/bench.sh

# Tổng hợp lại từ raw/ và artifact đã freeze
python3 summarize.py

# Kiểm bảng trong báo cáo này khớp số đo thô
python3 summarize.py --check ../../../../../docs/processed/architecture/final-test-runtime-report-v1.md
```

- `summarize.py` chỉ dùng thư viện chuẩn của Python. Nó đọc `raw/`, các artifact `rca/rq4-full/*.json`, config đã freeze và `~/DATN/final-analysis-v1/work` (prediction tham chiếu cho cột giải thích, `run-manifest.json` cho thời gian export).
- Mọi `verify.json` trong `raw/` đã được chạy lại bằng bản `verify_output.py` hiện tại trước khi tổng hợp.
