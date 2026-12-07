# Task tuần: Benchmark runtime, tài nguyên và trade-off RQ5

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-05_benchmark-runtime-and-resources` |
| Tuần | `week-20_2026-12-13_to_2026-12-19` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 18/12/2026 |
| Nhánh thực hiện | `feat/week-20/task-05-benchmark-runtime-and-resources` |

## Yêu cầu và phạm vi

### Cần thực hiện

Plan v0.4 tuần 20 có "runtime/resource benchmark" (phần A) và RQ5 "trade-off chất lượng, runtime, độ phức tạp, khả năng giải thích" (phần B). Thời gian trong artifact của tuần 19 đo lúc máy bận (có hai lần chạy chồng việc), không dùng ([README final-test-v1](../../../../../aiops-platform/training/evaluations/final-test-v1/README.md)); task này đo lại khi máy rảnh.

- **Luật đo, ghi vào card trước lần đo đầu tiên** (sau đó không đổi; đổi thì ghi lý do và đo lại toàn bộ):
  - code: worktree freeze `~/DATN/wt-frozen-final-test-v1` (commit `599f9a0`), môi trường `uv sync --group baro`, config đã freeze;
  - đầu vào: artifact đầy đủ của 22 run test; đúng lệnh của thủ tục (`final-analysis.sh`): `aiops-training analyze --telemetry <artifact> --with-baselines --out-root <thư mục ngoài Git> --analysis-id rq4-full`. `analyze` chỉ dựng anomaly `fused`, `static` và incident của `fused`; robust z và Isolation Forest là bước riêng, không đo, nên RQ5 chỉ so phương pháp RCA và các bước chung của pipeline (ghi là giới hạn);
  - số lần: một lần khởi động cho cả đợt (run đầu tiên, không tính), rồi 3 lần lặp mỗi run; thứ tự run xoay vòng giữa các lần lặp;
  - "máy rảnh": stack Docker của đồ án đã dừng, không lệnh nặng nào khác của đồ án chạy, một tiến trình đo mỗi lúc (`systemd-run --user`); trước mỗi lần đo ghi `uptime` (load average), `free -h`, danh sách tiến trình dùng CPU cao nhất; chỉ đo khi load average 1 phút dưới ngưỡng ghi trong luật đo;
  - ranh giới thời gian theo protocol mục 19.1: `feature_extraction_time`, `detector_inference_time`, `incident_correlation_time`, `rca_runtime_per_incident` từng phương pháp; lấy từ số đo monotonic mà pipeline đã ghi (`steps` của `pipeline-manifest.json`, `timings.jsonl` của lệnh RCA) và ghi rõ số đo nào gồm I/O (`includes_io`); kèm wall-clock toàn lệnh;
  - tài nguyên (mục 19.2): peak RSS và thời gian CPU của từng lệnh, đo bằng một công cụ ghi rõ tên và version (ví dụ `/usr/bin/time -v`); kích thước artifact (mục 19.3) trên file thật;
  - `telemetry_query_export_time`: đọc từ manifest export của runner ở campaign (đo lúc stack chạy, bản chất của bước export), báo riêng, không trộn với thời gian phân tích;
  - **tiêu chí hai cột định tính của bảng trade-off** (độ phức tạp, khả năng giải thích; xem dưới) ghi cùng lúc với luật đo, trước khi task-03 merge, để không chọn tiêu chí sau khi đã thấy E2.
- **Kiểm cùng một phép tính** (hai bước, vì index sha256 băm file thô có mốc thời gian):
  1. thư mục làm việc `~/DATN/final-analysis-v1/work` khớp `final-test-v1/pipeline/predictions-sha256.json` (toàn vẹn của bản tham chiếu);
  2. output của mỗi lần đo trùng nội dung file tương ứng trong `work/pipeline/<run>/rq4-full/` sau khi bỏ trường thời gian và ID theo mốc thời gian, bằng cách của `analysis/compare_rerun.py` tuần 19.
  Lệch thì dừng, ghi lại, không báo thời gian của lần đó.
- **Thời gian của E4** (thay số đo lúc máy bận, sai lệch so với bản đăng ký mục 2.4 do task-03 ghi): `T_engine` (`timings.jsonl` của lệnh engine, incident matched) và `T_base` (`T_base_seconds` của `diagnosis_cost` của `base-manual-auto`) từng incident của tập run RCA, count, mean, median, min, max, run kết luận đúng và sai báo riêng như `summarize_cost`; không quy đổi thành thời gian của người.
- **Báo cáo (mô tả, mục 19.4):** giá trị thô từng run, từng lần lặp; count, mean, median, min, max theo bước và theo phương pháp; không kiểm định, không viết "nhanh hơn X lần" giữa phương pháp hay so với người.
- **Bảng trade-off RQ5** (mô tả theo plan v0.4 tuần 20, không thuộc giả thuyết đăng ký) theo phương pháp RCA: chất lượng (Top-1, MRR end-to-end từ báo cáo task-03), runtime trung vị mỗi incident, độ phức tạp (số tham số của config đã freeze, modality cần, có bước fit trên train hay không), khả năng giải thích (output có evidence, đường lan truyền, lý do hay chỉ có thứ hạng; đọc từ schema `RcaIncidentResult` và artifact). Tiêu chí hai cột định tính đã ghi cùng luật đo.
- Script đo và tổng hợp đặt trong `aiops-platform/training/evaluations/final-test-v1/runtime/`; raw values giữ trong repo để audit (trừ prediction).

### Không thực hiện

- Không tối ưu code hay đổi config để chạy nhanh hơn (sau freeze).
- Không đo trên artifact suy giảm hay biến thể E5 (RQ5 so phương pháp trên artifact đầy đủ).
- Không so với thời gian của người (E7 không áp dụng; bản đăng ký mục 2.4, 8).

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: phần đo không cần task nào (worktree freeze, artifact run test, prediction ở `~/DATN/final-analysis-v1/work`); bảng trade-off cần task-03 đã merge.
- Người hoặc phần việc cần phối hợp: task-03 (cột chất lượng). Không chạy cùng lúc với test, build của task khác hay chạy thử trên Windows.
- Rủi ro/giả định: máy có ứng dụng cá nhân đang mở, không kiểm soát được; số đo là mô tả cho máy này (ghi cấu hình máy: CPU, RAM, OS, version Python). Dừng stack Docker của đồ án được; dừng dịch vụ ngoài đồ án phải hỏi Bách từng lần.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Luật đo (trong card, trước khi đo) | Docs | Card này, mục "Cập nhật tiến độ" |
| Script đo, kiểm output, tổng hợp; raw values và bảng tóm tắt | Code / Data | `aiops-platform/training/evaluations/final-test-v1/runtime/` |
| Báo cáo runtime, tài nguyên và trade-off RQ5 | Docs | `docs/processed/architecture/final-test-runtime-report-v1.md` |

## Definition of Done

- [ ] Luật đo và tiêu chí hai cột định tính được commit trước commit đầu tiên chứa số đo (`ccebbaf`, đạt). Phần "trước khi task-03 merge" không đạt: sai lệch ghi ở mục "Cập nhật tiến độ".
- [x] 22 run × 3 lần lặp có số đo, hoặc lần thiếu được ghi lý do; bước kiểm 1 (index sha256) đạt và mọi lần được báo đạt bước kiểm 2 (trùng nội dung).
- [x] Có bảng thời gian E4 (`T_engine`, `T_base` từng incident, count/mean/median/min/max, đúng/sai tách riêng) và kích thước artifact (protocol mục 19.3).
- [x] Bảng theo bước và phương pháp có count, mean, median, min, max; raw values trong repo; tải máy trước mỗi lần đo được ghi.
- [x] Bảng trade-off RQ5 có đủ bốn cột; cột chất lượng khớp báo cáo task-03; báo cáo `final-test-runtime-report-v1.md` có các bảng trên và giới hạn (máy dùng chung, robust z và Isolation Forest không đo).
- [x] `freeze.mjs check --allow-test-runs` không lỗi trên nhánh.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#149](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/149).
- Kết quả review: review độc lập bằng agent (opus, high), 2 vòng. Vòng 1: 1 must-fix (bảng E4 rỗng do vòng gom đặt nhầm chỗ) và 6 should-fix (kiểm đủ dữ liệu trong `summarize.py`, bỏ phép trừ hai số khác ranh giới I/O, ghi cách đếm tiêu chí (a) và ngoại lệ bước kiểm 2 vào card, nêu BARO là phần lớn thứ ba, sửa `--out-root`), đã sửa. Vòng 2: không còn vấn đề. Sau review, theo yêu cầu của Bách, thêm bảng độ ổn định giữa 3 lần lặp (commit `5a43886`). Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). CI GitHub đạt trước khi merge. PR #149 được merge ngày 07/12/2026 theo chỉ thị của Bách ("tôi là Bách, merge #149") bằng merge commit `8987035`; card chuyển `Hoàn thành` trên nhánh task-06.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 07/12/2026 — đã merge PR #149 (merge commit `8987035dda65b47b32be15a5899296aa9926bb23`). Trước đó cùng ngày — đo xong (lần khởi động và 66 lần đo, 04:49Z–05:55Z, không lần nào bị bỏ; cả 67 lần đạt bước kiểm 2), tổng hợp và viết báo cáo [final-test-runtime-report-v1](../../../architecture/final-test-runtime-report-v1.md).
- 07/12/2026 — chốt luật đo và tiêu chí hai cột định tính (mục dưới), commit trước mọi số đo.
- Hai lần chạy đầu của `bench.sh` dừng giữa chừng vì lỗi của script (chép `timings.jsonl` không có; `sizes.py` với run khỏe không có `results/`); cả hai bị bỏ và cả đợt chạy lại từ đầu, giữ đúng một lần khởi động ([README runtime](../../../../../aiops-platform/training/evaluations/final-test-v1/runtime/README.md), mục "Sự cố").
- Ghi chú/tồn đọng: **sai lệch so với card.** Card yêu cầu chốt tiêu chí hai cột định tính trước khi task-03 merge. Task-03 đã merge (PR #147) trước khi task này bắt đầu, và người viết luật đã đọc kết quả E2 khi viết task-03. Để không chọn tiêu chí theo kết quả, hai tiêu chí dưới chỉ dựa vào config đã freeze, đối số lệnh và các trường có trong output, không dùng Top-1/MRR hay đúng/sai của run nào.

### Luật đo (chốt 07/12/2026, trước lần đo đầu tiên)

1. **Code và môi trường:** worktree freeze `~/DATN/wt-frozen-final-test-v1` (detached tại `599f9a0`), môi trường đã `uv sync --frozen --group baro`, config đã freeze. Trước đợt đo chạy `freeze.mjs check --allow-test-runs --require-external` (phải không lỗi).
2. **Đầu vào và lệnh:** 22 run test ở `~/DATN/final-analysis-v1/work/runs/<run>/telemetry` (bản chép artifact của task-06 tuần 19). Từ `aiops-platform/training` của worktree freeze: `uv run --frozen aiops-training analyze --telemetry <đầu vào> --with-baselines --out-root ~/DATN/runtime-bench-v1/out/<lần>/ --analysis-id rq4-full`, đúng lệnh `rq4-full` của `final-analysis.sh prepare`. Robust z và Isolation Forest là bước riêng của thủ tục, không đo.
3. **Số lần và thứ tự:** 1 lần khởi động (run đầu của thứ tự lần 1, không tính), rồi 3 lần lặp × 22 run = 66 lần đo. Lần 1 theo tên run tăng dần; lần 2 xoay vòng 7 vị trí; lần 3 xoay vòng 14 vị trí.
4. **Máy rảnh:**
   - không container Docker nào chạy (`docker info` báo `ContainersRunning` = 0);
   - không lệnh nặng nào khác của đồ án; cả đợt chạy tuần tự trong một unit `systemd-run --user`, một lệnh đo mỗi lúc;
   - trước mỗi lần đo ghi `uptime`, `free -h` và 10 tiến trình dùng CPU cao nhất (`ps -eo pid,pcpu,pmem,comm --sort=-pcpu`);
   - chỉ bắt đầu khi load average 1 phút dưới 2,0 (1/6 số core của máy); chờ và kiểm lại mỗi 15 s, tối đa 15 phút; quá thì bỏ lần đo đó và ghi lý do;
   - ứng dụng cá nhân (VS Code, trình duyệt, Discord) không tắt: ghi là giới hạn.
5. **Ranh giới thời gian** (protocol mục 19.1), đọc từ `steps[].seconds` của `pipeline-manifest.json`. Mỗi số là wall-clock của một lệnh con, gồm khởi động Python và I/O đọc/ghi file (`includes_io` = có):
   - `feature_extraction_time` = bước `features`;
   - `detector_inference_time` = `apply_baseline` + hai bước `detect` (`fused`, `static`);
   - `incident_correlation_time` = bước `incidents`;
   - thời gian RCA theo phương pháp = bước của phương pháp (`rca-engine`; 4 lệnh `rca-baselines` phân biệt bằng `--baseline`; `base-manual-auto`; `simplerca`; `baro`), gồm mọi incident của run;
   - `rca_runtime_per_incident` = `T_base_seconds` trong `timings.jsonl` của phương pháp: `perf_counter` quanh phần RCA của một incident, trong tiến trình, không gồm khởi động và ghi file (`includes_io` = không, theo code tại `599f9a0`). BARO báo thêm `matrix_seconds`;
   - bước `quality` báo riêng; wall-clock toàn lệnh từ `/usr/bin/time`.
6. **Tài nguyên** (mục 19.2, 19.3):
   - GNU time 1.9 (`/usr/bin/time -v`, gói Ubuntu `time` 1.9-0.2build1) bọc lệnh `uv run … analyze`: `Maximum resident set size` (peak RSS của tiến trình lớn nhất trong cây đã được chờ), `User time` + `System time` (gồm tiến trình con);
   - peak RSS từng lệnh con không đo được nếu không sửa code: ghi là giới hạn;
   - kích thước artifact: số byte của telemetry đầu vào và của output `rq4-full` theo phần (telemetry, features, anomalies, incidents, results theo phương pháp).
7. **`telemetry_query_export_time`:** `finished_at − started_at` của `steps.export` trong `run-manifest.json` của campaign (bản chép ở `work/runs/<run>/`), đo lúc stack chạy; báo riêng, không trộn với thời gian phân tích.
8. **Kiểm cùng một phép tính:**
   - bước 1: trước đợt đo, `work/` khớp `final-test-v1/pipeline/predictions-sha256.json`;
   - bước 2: sau mỗi lần đo, output trùng nội dung `work/pipeline/<run>/rq4-full/`, bỏ trường thời gian và ID theo mốc thời gian, bằng `differing()`/`volatile()` của `final-test-v1/analysis/compare_rerun.py`;
   - lệch thì dừng phần đó, ghi lại, không báo thời gian của lần đó.
9. **Thời gian E4:**
   - `T_engine` = `T_base_seconds` của `rca-engine` cho incident matched (`matched_incident_id` trong `final-test-v1/rca/rq4-full/rca-engine.json`);
   - `T_base` = `T_base_seconds` của `base-manual-auto` cho cùng incident;
   - đúng/sai lấy từ artifact đã freeze (`end_to_end_top1_hit`, `diagnosis_cost.conclusion_correct`);
   - báo từng lần lặp và trung vị của 3 lần mỗi incident; không quy đổi thành thời gian của người.
10. **Thống kê:** giá trị thô từng run, từng lần lặp; count, mean, median, min, max theo bước và theo phương pháp; không kiểm định, không viết "nhanh hơn X lần".

### Tiêu chí hai cột định tính của bảng trade-off RQ5 (chốt cùng luật đo)

- **Độ phức tạp:**
  - (a) số tham số = số giá trị lá (số, chuỗi, bool) trong khối config của phương pháp ở file đã freeze (`rca-engine-v1.json` cho engine; khối của phương pháp trong `rca-e2-v1.json` cho baseline), không đếm trường định danh (`version`, `name`, `description`, `config_ref`, sha256);
  - (b) modality phương pháp đọc trực tiếp (metric, trace, log, graph), theo đối số lệnh trong `pipeline-manifest.json` và định nghĩa ở protocol mục 6.1.4, 15.2;
  - (c) phương pháp có bước fit trên train riêng hay không, ngoài detector chung mà mọi phương pháp cùng dùng.
- **Khả năng giải thích:** trên mọi `RcaIncidentResult` của phương pháp cho incident matched ở `rq4-full`, đếm số kết quả có:
  - `ranking[0].evidence` không rỗng;
  - `ranking[0].propagation_path` không rỗng;
  - `ranking[0].mechanism` khác null;
  - `ranking[0].components` (điểm thành phần);
  - `operation_log` (nhật ký thao tác).
  Chỉ báo trường nào có, không chấm điểm.

### Sửa mô tả của luật đo (07/12/2026, sau đợt đo)

Đọc lại code tại `599f9a0` khi viết báo cáo cho thấy hai mô tả ở mục 5 sai. Ranh giới đo (lấy số nào từ đâu) và số đo không đổi; chỉ nhãn được sửa trong báo cáo:
- `analyze` gọi từng lệnh trong cùng tiến trình (`_cli` của `pipeline/analyze.py`), nên `steps[].seconds` gồm I/O và import lần đầu của lệnh nhưng **không** gồm khởi động Python;
- `T_base_seconds` của engine (dựng graph từ `spans.parquet`, đọc `edge_windows_z.parquet` trong `compute_components`) và của `base-manual-auto` (đọc metric, span, log trong `run_manual`) **có** đọc file input trong khoảng đo; BARO không (`matrix_seconds`, ghi một lần mỗi run trước vòng incident, mới là phần đọc `metrics.parquet`).

Tiêu chí (a) được đếm hẹp hơn chữ đã chốt: chỉ đếm giá trị lá trong `overrides`. Các trường còn lại của khối phương pháp (`config`, `combination_id`, `tie_rank`, `cli_flags`, `analyst_kind`, `evaluation_artifact`, `selection`) là định danh, lineage hoặc lặp lại `overrides` (`cli_flags`), không phải tham số; chữ đã chốt chỉ liệt kê một phần các trường định danh. Báo cáo ghi cách đếm này và việc tham số cố định trong config riêng không được đếm.

Bước kiểm 2 (mục 8) được làm rõ sau lần khởi động của lần chạy thứ hai (commit `5d0b104`, trước lần chạy thứ ba mà mọi số đo lấy từ đó): output chỉ được khác bản tham chiếu ở trường số đo của chính lần chạy (`T_base_seconds`, `matrix_seconds`, `max_rss_mb`) và ở đúng 7 file mà vòng `detect` riêng của `final-analysis.sh` sinh sau `analyze` (bản tham chiếu có, lần đo không có). Không ngoại lệ nào chạm prediction hay kết quả RCA ([README runtime](../../../../../aiops-platform/training/evaluations/final-test-v1/runtime/README.md#bước-kiểm-2)).

Tiêu chí (b) modality được đọc từ code của từng lệnh thay vì chỉ từ đối số trong `pipeline-manifest.json`, vì đối số chỉ cho thư mục (`--telemetry`), không cho file nào được đọc.
