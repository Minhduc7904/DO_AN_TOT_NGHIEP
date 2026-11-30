# Task tuần: Baseline đã công bố BARO qua RCAEval

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-06_build-baro-baseline` |
| Tuần | `week-17_2026-11-22_to_2026-11-28` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 02/12/2026 (mốc bù tiến độ) |
| Nhánh thực hiện | `feat/week-17/task-06-build-baro-baseline` |

## Yêu cầu và phạm vi

### Cần thực hiện

Theo [evaluation-protocol-v1](../../../architecture/evaluation-protocol-v1.md) mục 15.2.1 (BARO; Pham, Ha, Zhang, FSE 2024, [arXiv 2405.09330](https://arxiv.org/abs/2405.09330), `[L-BARO]`) và mục 15.7:

- **Dùng mã BARO trong RCAEval** (MIT, [GitHub](https://github.com/phamquiluan/RCAEval), `[L-RCAEval]`), ghim phiên bản. Cài trong nhóm dependency tùy chọn để không làm nặng môi trường chính. Ghi license và nguồn.
- **Adapter:** đọc `metrics.parquet` của export thành ma trận chuỗi thời gian theo service, đúng định dạng RCAEval cần. Chỉ dùng metric như bản gốc; "multi-source BARO" của RCAEval chỉ là diagnostic.
- **Kiểm adapter trước khi dùng trên testbed** (protocol mục 15.2.1):
  - Chọn vài case RE2-TT. Chạy BARO qua hai đường: loader gốc của RCAEval, và chuyển metric của case sang định dạng `metrics.parquet` của testbed rồi đi qua adapter. Hai đường phải cho cùng ranking.
  - So với số công bố (BARO trên RE2-TT: AC@1 0,67; AC@3 0,82; Avg@5 0,80, protocol mục 15.7 bước 1) chỉ có nghĩa trên đủ 90 case RE2-TT. Đây là bước 1 của E6 (Target): chỉ chạy nếu RAM/thời gian cho phép, và lệch lớn thì dừng, sửa môi trường/adapter trước khi dùng (mục 15.7). Không chạy đủ thì ghi là chưa tái lập số công bố.
- **Đầu ra:** `RcaIncidentResult`, `analyst_kind = baro_baseline`, ranking đủ 10 candidate. Điểm service là điểm lớn nhất trong các metric của service; cửa sổ do detector khai báo.
- **Tham số:** giữ mặc định của RCAEval. Không gian chọn (độ dài dữ liệu trước/sau ∈ {5, 10} phút) khai báo lại ở task-07.
- Số đo thời gian/RAM của BARO trên một run testbed và trên phần RE2 đã chạy.

### Không thực hiện

- Không làm E6 đầy đủ (Target, chỉ khi M4 đúng hạn).
- Không sửa thuật toán BARO; khác biệt do adapter phải ghi rõ.
- Không chọn tham số trên validation (task-08), không chấm test.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: schema và harness (task-02), `metrics.parquet` của export (PR #77), incident record của tuần 16.
- Người hoặc phần việc cần phối hợp: task-07 khai báo không gian tham số.
- Rủi ro/giả định:
  - RCAEval có nhiều dependency và RE2 lớn. Chỉ tải phần cần, kiểm `free -h` trước, mỗi lúc một lệnh nặng.
  - Nếu kết quả trên phần RE2 lệch xa số công bố thì ghi lại, kiểm adapter trước khi dùng trên testbed; không chỉnh tham số để khớp số.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Adapter BARO, lệnh chạy, test | Code | `aiops-platform/training/src/aiops_training/rca/` |
| Kết quả kiểm trên phần RE2 so với số công bố | Docs | README `aiops-platform/training` hoặc protocol mục 15.2.1 |

## Definition of Done

- [x] RCAEval được ghim phiên bản trong nhóm dependency tùy chọn; license và nguồn có ghi.
- [x] Adapter có test trên ma trận metric dựng tay (service thiếu metric, cửa sổ ngắn).
- [x] Trên các case RE2-TT đã chọn, BARO qua loader gốc của RCAEval và qua adapter `metrics.parquet` cho cùng ranking.
- [x] Trạng thái tái lập số công bố trên RE2-TT được ghi: đã chạy đủ 90 case kèm AC@1/AC@3/Avg@5, hoặc chưa chạy kèm lý do.
- [x] Xuất `RcaIncidentResult` hợp lệ trên run pilot; số đo thời gian/RAM có ghi; test, lint đạt.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: [#120](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/120).
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Code đã review bằng agent riêng có chạy thử trên RCAEval và dữ liệu pilot; must-fix và should-fix đã sửa trong PR (xem mô tả PR). CI GitHub đạt trước khi merge. PR #120 được Bách (người phụ trách) merge ngày 30/11/2026 (merge commit `cafa5fc`) trước khi finalization; card chuyển `Hoàn thành` bằng commit ghi nhận hậu kiểm trên nhánh task-07.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 30/11/2026 — đã merge PR #120 (`cafa5fc`); ghi nhận hậu kiểm, chuyển Hoàn thành. Trước đó cùng ngày — cài xong `rca/baro.py`, config `baro.v1`, lệnh `baro` và `baro-re2-check` (README `aiops-platform/training`, mục *BARO*; protocol mục 15.2.1, 15.7 bước 1):
  - RCAEval 1.12.3 (MIT) trong nhóm dependency tùy chọn `baro`, ghim phiên bản và sha256 wheel; test kiểm config khớp `pyproject.toml`/`uv.lock`. CI cài nhóm này; thiếu nhóm thì test cần RCAEval/pandas tự bỏ qua.
  - Adapter dựng ma trận lưới 5 s từ `metrics.parquet` bằng hàm của feature pipeline (counter, histogram, gauge, `noise.v1`), tiền xử lý đúng `process()` của `main.py`, gọi `baro()` nguyên bản; điểm service = max metric. `inject_time` = `estimated_start_time`, đoạn sau chỉ tới `detected_at − 10 s`, đoạn trước bỏ warmup và incident trước.
  - Đủ 90 case RE2-TT: `main.py` gốc và đường adapter cho ranking metric giống hệt 90/90; AC@1 0,667, AC@3 0,822, Avg@5 0,80, khớp số công bố (0,67; 0,82; 0,80), Avg@5 theo lỗi khớp README RCAEval. Báo cáo và sha256 từng file ở `evaluations/baro-re2-check-v1/`. Chi phí BARO trên RE2: 0,2 s/case, RSS 0,23 GB.
  - Chạy thử trên bản sao 5 run pilot: Top-1 0,25, Top-3 1,0, MRR 0,583 (C2 đúng; C3 `scheduler-worker` trên `ai`, C4 `media-worker` trên `media`, C6 `identity` hạng 3). Mỗi run dựng ma trận 16–18 s, mỗi incident 0,2 s, RSS 1,7–2,0 GB. Pilot chỉ để kiểm code; chưa chạy validation (task-08).
  - Test 23 ca BARO (tổng 336 test), ruff sạch.
- Ghi chú/tồn đọng: không gian chọn `pre_seconds` ∈ {300, 600} khai báo ở task-07. Giới hạn của cách dựng ma trận (cột hằng bị `drop_constant` bỏ, số cột lệch giữa service, cột dependency đổ lỗi cho bên gọi) ghi ở `known_limitations`; không sửa thuật toán để bù.
