# Task tuần: Benchmark runtime, tài nguyên và trade-off RQ5

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-05_benchmark-runtime-and-resources` |
| Tuần | `week-20_2026-12-13_to_2026-12-19` |
| Trạng thái | Đang thực hiện |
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

- [ ] Luật đo và tiêu chí hai cột định tính được commit trước commit đầu tiên chứa số đo và trước khi task-03 merge.
- [ ] 22 run × 3 lần lặp có số đo, hoặc lần thiếu được ghi lý do; bước kiểm 1 (index sha256) đạt và mọi lần được báo đạt bước kiểm 2 (trùng nội dung).
- [ ] Có bảng thời gian E4 (`T_engine`, `T_base` từng incident, count/mean/median/min/max, đúng/sai tách riêng) và kích thước artifact (protocol mục 19.3).
- [ ] Bảng theo bước và phương pháp có count, mean, median, min, max; raw values trong repo; tải máy trước mỗi lần đo được ghi.
- [ ] Bảng trade-off RQ5 có đủ bốn cột; cột chất lượng khớp báo cáo task-03; báo cáo `final-test-runtime-report-v1.md` có các bảng trên và giới hạn (máy dùng chung, robust z và Isolation Forest không đo).
- [ ] `freeze.mjs check --allow-test-runs` không lỗi trên nhánh.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: Chưa tạo.
- Kết quả review: Chưa review.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 04/12/2026 — lập card.
- Ghi chú/tồn đọng: Chưa có.
