# Task tuần: Chạy campaign test

## Thông tin chung

| Trường | Nội dung |
| --- | --- |
| Mã task | `task-05_run-test-campaign` |
| Tuần | `week-19_2026-12-06_to_2026-12-12` |
| Trạng thái | Hoàn thành |
| Người phụ trách | Bách |
| Collaborator | Không có |
| Ưu tiên | Cao |
| Hạn dự kiến | 10/12/2026 |
| Nhánh thực hiện | `feat/week-19/task-05-run-test-campaign` |

## Yêu cầu và phạm vi

### Cần thực hiện

- Chạy 22 slot của manifest test đã freeze (task-03, task-04) bằng runner thí nghiệm, tuần tự, từ checkout/worktree sạch tại đúng merge commit freeze (không chạy trên HEAD của nhánh task-05, vì nhánh này có commit card và ledger); `code_dirty` = false; log ghi ngoài thư mục repo.
- Slot cao điểm có độ phủ trace thấp vì lỗi có hệ thống: không rerun. Runner tự export lại một lần trong run (`trace-recheck`, task-07); bản được giữ vẫn không đạt thì loại variant có trace theo luật nhận run. Xếp một slot cao điểm chạy đầu và xem `artifacts.trace_check`, `stats.traces` của run đó trước khi chạy tiếp.
- Mỗi run: gate thực thi, `RunGroundTruth`, quality, `verify-raw-ground-truth` (đối chiếu ground truth với dữ liệu thô của backend như Gate M3).
- Ledger: mọi run (kể cả hỏng) giữ trong `aiops-platform/experiments/ledger.jsonl`; run hỏng thay theo protocol mục 8.6, cùng seed, `replacement_for_run_id`, ghi lý do. Spec run thay ghi ngoài Git (`runs/replacement-specs/`) để checkout freeze vẫn sạch, chép vào `specs/dataset-v1/replacements/` sau campaign (bản đăng ký trước mục 5).
- Trước run đầu tiên và sau campaign: `freeze.mjs check` (README của `aiops-platform/experiments/freeze/`); ghi `frozen_at` (merge commit freeze) vào card này.
- `check-dataset.mjs --require-complete` trên manifest test sau khi xong.
- Ghi thời gian, image ID, sự cố vào tài liệu dataset (như dataset-v0 mục 6).

### Không thực hiện

- Không phân tích hay chấm kết quả (task-06, tuần 20); không đổi config, workload, fault hay code sau `frozen_at` (chỉ sửa bug hạ tầng rõ ràng theo mục 6.4, 8.6, có version).
- Không rerun run đã đạt gate vì kết quả xấu.

## Đầu vào và phụ thuộc

- Tài liệu/task cần có trước: task-04 đã merge.
- Người hoặc phần việc cần phối hợp: task-06 phân tích run đã xong trong lúc chờ (một lệnh nặng mỗi lúc).
- Rủi ro/giả định: khoảng 29 giờ máy; kiểm `free -h` trước mỗi run (runner từ chối dưới 4.000 MB); máy cần dừng service ngoài đồ án như checklist môi trường sạch mục 1.

## Sản phẩm kỳ vọng

| Sản phẩm | Loại | Vị trí hoặc link dự kiến |
| --- | --- | --- |
| Ledger campaign | Data | `aiops-platform/experiments/ledger.jsonl` |
| Manifest test với `run_id` từng slot | Data | `aiops-platform/experiments/datasets/` |
| Kết quả campaign (bảng slot, sự cố) | Docs | tài liệu dataset test |
| Thư mục run (export, ground truth; ngoài Git) | Data | `aiops-platform/experiments/runs/` |

## Definition of Done

- [x] 22/22 slot có run đạt gate thực thi, ground truth `valid`, quality `pass` hoặc `partial` với lý do được nhận; hoặc slot thiếu ghi lý do theo mục 8.6.
- [x] Mọi run chạy trên merge commit freeze, `code_dirty` = false; `run.started` đầu tiên sau `frozen_at`.
- [x] `verify-raw-ground-truth` đạt ở mọi fault run giữ slot; `check-dataset.mjs --require-complete` không lỗi.

## Liên kết hồ sơ thực hiện

- Input workspace: Không tạo (giai đoạn tự bắt kịp; bằng chứng nằm trong PR).
- Output workspace: Không tạo.
- Pull request: #141.
- Kết quả review: Không có GitHub `APPROVED` (giai đoạn tự bắt kịp). Review độc lập bằng agent: 1 must-fix (tiêu chí khỏe), 4 should-fix, nit; đã sửa (xem PR #141). CI GitHub đạt trước khi merge. PR #141 được Bách (người phụ trách) merge ngày 04/12/2026 bằng merge commit `f836721`; card chuyển `Hoàn thành` trên nhánh task-06.

> URL/số PR và `Chờ review` phải được commit/push vào PR head trước review. Thành viên còn lại phải gửi `APPROVED` hợp lệ trên GitHub; sau đó người phụ trách finalization metadata, ghi `Hoàn thành` trên chính branch/PR và tự merge task của mình. Card chỉ canonically hoàn thành khi commit đó vào nhánh canonical; xem [vòng đời task canonical](../../../rules/git-and-pull-request-rules.md#vòng-đời-task-canonical).

## Cập nhật tiến độ

- Cập nhật gần nhất: 04/12/2026 — đã merge PR #141 (merge commit `f8367215461bd2e2cca63e2ad6f2ade81de2d091`). Trước đó cùng ngày, sửa theo review độc lập (agent):
  - Must-fix: tiêu chí khỏe của 6 run khỏe là điều kiện của dataset (`test-healthy-normal-mixed-3` là điều kiện ngoại lệ mức tải nhóm 3) nên chấm ngay ở task-05, trước mọi output phân tích: 6/6 đạt. Campaign không lấy mẫu `docker stats` và Prometheus đã bị reset, nên chấm bằng `evaluateHealth` đã freeze với tín hiệu dựng lại từ export; phần bộ nhớ không chấm được (dataset-v1 mục 6.5).
  - Should-fix: vị trí lát lỗi và nguyên nhân trực tiếp của `HTTP 400` từ log Tempo (mục 6.1); bằng chứng campaign (script, log, bảng image, tiêu chí khỏe) lưu ở `training/evaluations/final-test-v1/campaign/`; mục 6.2 ghi đúng tín hiệu dừng, k6 không dừng êm, sai lệch vận hành (không chạy trong `tmux`); mục 6.3 bớt khẳng định.
- Cập nhật 03/12/2026, campaign xong:
  - Thời gian chạy: 02/12/2026 11:42Z đến 03/12/2026 16:54Z, tuần tự. Mọi run trên merge commit freeze `599f9a0`, `code.dirty` = false; `run.started` đầu tiên sau `frozen_at`.
  - **22/22 slot có run được nhận**, tất cả giữ đủ trace (`full`); tập run RCA có đủ 16 fault run. Gate M3 đạt 16/16. Bảng slot và sự cố ở [dataset-v1](../../../architecture/dataset-v1.md) mục 6.
  - Export trace lần đầu bị `HTTP 400` từ Tempo ở 5/7 run `healthy-spike`, ở lát cuối cửa sổ (sau khi workload kết thúc). `trace-recheck` (task-07) export lại sau 600 s, cả 5 lần đều đạt (độ phủ 0,997). Không sửa code sau freeze (dataset-v1 mục 6.1).
  - Một run bị ngắt (`test-c2-normal-mixed-s3003-20261203t031910z`, `aborted`, fault chưa bật): phiên điều khiển bị đóng. Đã thay theo mục 8.6, spec ở `specs/dataset-v1/replacements/`, ghi trong `replaced_run_ids`; từ đó script chạy bằng `setsid nohup` (dataset-v1 mục 6.2).
  - `check-dataset.mjs --require-complete` không lỗi; `freeze.mjs check --allow-test-runs` không lỗi (nhánh này và worktree freeze với `--require-external`).
  - Ledger 46 dòng mới (23 run test), `run_id` của 22 slot test gắn vào `dataset-v1.json` (phần khai báo trùng bản freeze).
- Cập nhật 02/12/2026: chuẩn bị xong, chờ Bách cho chạy (Bách chọn "chuẩn bị, chạy sau"):
  - `frozen_at` = 2026-12-02T18:12:52+07:00 (merge commit `599f9a08f1ee998ffcf60f830a30b72f5c905fc0`, PR #139).
  - Worktree sạch của commit freeze: `~/DATN/wt-frozen-final-test-v1` (detached); file ngoài Git (file phiên, kế hoạch, model IForest), `docker-compose/.env` (bằng `.env.example`), `uv sync --frozen --group baro`, `pnpm install --frozen-lockfile` của `lms`; `git status` sạch; `freeze.mjs check --require-external` không lỗi.
  - Script điều phối ngoài repo `~/DATN/campaign-final-test-v1/run-campaign.sh` (log ở `logs/`): kiểm HEAD = commit freeze và `freeze.mjs check` trước; mỗi slot chạy runner, `verify-raw-ground-truth` ngay sau fault run, ghi `trace_check`, `stats.traces`, image của stack vào `logs/campaign.jsonl`.
  - Thứ tự: `test-c2-healthy-spike-r5` trước (kiểm export ở cao điểm rồi mới chạy tiếp), 3 slot cao điểm còn lại, 12 slot `normal-mixed`, 6 run khỏe.
  - Trước khi chạy phải dừng service ngoài đồ án: dev server Next.js của FE-AI-Key-Management đang giữ port 3000.
- Ghi chú/tồn đọng:
  - Cơ chế bên trong Tempo khiến lát cuối thành `start` = `end` chưa kiểm; cải tiến export (ghi nội dung phản hồi lỗi, không gửi lát sau lúc bắt đầu truy vấn) để sau nghiên cứu.
