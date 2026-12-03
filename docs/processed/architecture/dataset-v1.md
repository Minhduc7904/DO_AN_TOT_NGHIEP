# Dataset v1 (phần test cho campaign tuần 19)

> **Task:** `task-03_build-test-campaign-manifest` (tuần 19).
>
> **Trạng thái:** khai báo 02/12/2026 trước khi chạy (task-03); freeze 02/12/2026 (task-04, `frozen_at` 2026-12-02T18:12:52+07:00); campaign test chạy xong 03/12/2026 (task-05), 22/22 slot có run được nhận (mục 6). Run pilot cao điểm đã chạy, export trace sửa thành v2 (mục 4).
>
> **Tài liệu liên quan:** [dataset-v0](dataset-v0.md) (train, validation, luật chia ngày); [plan v0.4](../plan/plan-v0.4-24-weeks.md) tuần 19 mục 1–4 (chốt 25/11/2026); [evaluation-protocol-v1](evaluation-protocol-v1.md) mục 5.3, 5.4, 6.1.1 bảng F, 6.3, 8.6. Manifest máy đọc được: [`aiops-platform/experiments/datasets/dataset-v1.json`](../../../aiops-platform/experiments/datasets/dataset-v1.json) (`dataset-manifest.v1`), sinh bằng `aiops-platform/experiments/build-dataset-v1.mjs`; spec của 22 slot test ở `aiops-platform/experiments/specs/dataset-v1/`.

## 1. Phạm vi

`dataset-v1` chỉ thay **phần test** của dataset v0. Train và validation giữ nguyên từng byte: slot, `run_id`, kế hoạch phiên, luật chia ngày. `check-dataset.mjs` so lại với `dataset-v0.json` qua `supersedes` (sha256). `dataset-v0.json` không sửa, vì sha256 của nó nằm trong ledger chọn validation và lineage của config đã freeze (`detector-e1.v1`).

## 2. Slot test

| Nhóm | Slot | Profile, kế hoạch | Seed | Lịch fault (giây từ đầu run) |
| --- | --- | --- | --- | --- |
| Fault lần lặp 2–4 | C2, C3, C4, C6 × r2, r3, r4 (12 slot) | `normal-mixed`, kế hoạch test cũ (ngày 30, 43, 35, 28) | 3001, 3002, 3003 theo lần lặp | Mặc định: bật ở 1080; C2, C4 tới 1680, C3 tới 1980, C6 tới 1380 |
| Fault lần lặp 5, trùng cao điểm | C2, C3, C4, C6 × r5 (4 slot) | `healthy-spike`, kế hoạch spike test (ngày 40, 32, 45, 37), `align_peak` | 3004 | C2, C4: 1530–2130 (1.652 phiên bắt đầu trong cửa sổ); C3: 1200–2100 (2.354 phiên); C6: 1530–1830 (873 phiên) |
| Khỏe `normal-mixed` | 3 slot | nhóm 1 (kế hoạch cũ), nhóm 2, nhóm 3 | 3005, 3007, 3008 | — |
| Khỏe `healthy-spike` | 3 slot | kế hoạch spike test | 3006, 3009, 3010 | — |

- Lịch cao điểm tính bằng `buildSchedule` của `fault-schedule.mjs` (như `plan --align-peak`) trên kế hoạch spike test, ghi vào `fault_schedule` của slot; khớp lịch đã chốt ở plan v0.4. Runner tính lại cùng lịch khi chạy.
- **Phần trước fault (điểm còn mở ở protocol mục 27):** từ hết warm-up (360 s) tới lúc bật là 840 s ở C3 và 1.170 s ở C2, C4, C6 của slot cao điểm; 720 s ở slot mặc định. Mọi slot đủ cho đoạn tham chiếu đã chọn của SimpleRCA (`reference_seconds` 600) và BARO (`pre_seconds` 600) của `rca-e2.v1`.
- **Số phiên của cửa sổ C3 cao điểm (điểm còn mở ở protocol mục 27):** 2.354 phiên bắt đầu trong 900 s của cửa sổ 1200–2100, cửa sổ nhiều phiên nhất trong khoảng cho phép [360, 1380].
- Fault run cùng lần lặp dùng cùng seed (dataset v0 mục 3). Run khỏe mỗi run một seed. Run thay thế giữ seed của slot (protocol mục 8.6).

## 3. Kế hoạch `normal-mixed` mới

Luật (ghi trong `plan_rule` trước khi chạy): nhóm 4 ngày thứ 2 và thứ 3 theo khoảng cách tới trung vị của **nhóm ngày test** (trung vị 308,5 phiên/ngày, tính trên đủ 20 ngày), bỏ 4 ngày của kế hoạch `healthy-spike` test. Sinh bằng `build-replay-plan.mjs --source moodle --profile normal-mixed --k 4 --split test --group 2|3`. Nhóm 1 với cùng luật sinh lại đúng kế hoạch test cũ (sha256 trùng).

| Kế hoạch | Ngày (phiên/ngày) | Phiên | Thao tác | Đỉnh (phiên/s, ô 60 s) | Giới hạn 0,35 × λ_knee | Độ thực v2 mức kế hoạch |
| --- | --- | ---: | ---: | ---: | --- | --- |
| `moodle-normal-mixed-k4-test-v1` (nhóm 1) | 30 (309), 43 (308), 35 (269), 28 (265) | 1.151 | 5.305 | 1,22 | ≤ 1,96: đạt | đạt (điểm 0,646, `tau` 0,988) |
| `moodle-normal-mixed-k4-test-g2-v1` | 58 (232), 4 (226), 23 (407), 21 (418) | 1.283 | 5.489 | 1,35 | ≤ 1,96: đạt | đạt (0,774; 0,986) |
| `moodle-normal-mixed-k4-test-g3-v1` | 55 (169), 3 (159), 34 (461), 53 (471) | 1.260 | 6.393 | **1,98** | ≤ 1,96: **trượt 1%** | đạt (0,952; 0,987) |

- 12 ngày test chưa dùng trước đây; sau task này còn 4 (ngày 7, 1, 57, 27). Không trùng ngày với train, validation hay kế hoạch test khác (`check-dataset.mjs`).
- **Ngoại lệ mức tải của nhóm 3:** đỉnh 1,98 phiên/s vượt 1,96 trong một ô 60 s. Xử lý như ngoại lệ của validation `normal-mixed` ([dataset-v0](dataset-v0.md) mục 2): giữ kế hoạch, không đổi luật chọn ngày sau khi xem số; `λ_knee` ≥ 5,6 là cận dưới. Điều kiện kèm theo: run khỏe `test-healthy-normal-mixed-3` phải đạt tiêu chí khỏe (workload-design-v1 mục 8.4); trượt thì ghi và xử lý theo protocol mục 8.6.
- **Độ thực mức kế hoạch** chấm bằng `validate-realism.mjs --plan` (tiêu chí v2, [workload-realism-criteria-v2](workload-realism-criteria-v2.md)): phiên lấy thẳng từ file kế hoạch, so với tham chiếu dựng từ hold-out. Cả ba kế hoạch đạt v2; nhóm 3 có tỉ số đỉnh/trung bình 7,09 so với 4,02 của tham chiếu (v2 không dùng đại lượng này). Độ thực của run test vẫn chấm trên run thật ở task-06.

## 4. Export trace ở cao điểm

Protocol mục 6.1.1 bảng F chỉ nhận fault run có độ phủ ứng viên ≥ 0,98 và `dropped_by_budget` = 0; điều kiện "full" của E3 cũng vậy. Pilot `c2-spike` tuần 15 (ngân sách 20.000) bỏ 14.828/34.828 trace ứng viên vì ngân sách, độ phủ 0,687, 291 lần chạm giới hạn tìm kiếm của Tempo. Ngân sách nay là 60.000 (`ebbae7f`). Luật quyết định khai báo ở card task-03 trước khi chạy pilot:

- đạt với export hiện tại: giữ nguyên;
- không đạt vì giới hạn tìm kiếm của Tempo: sửa export, kiểm lại trên chính run pilot trước khi stack bị reset, chứng minh trùng code cũ khi không chạm giới hạn, ghi version export;
- vẫn không đạt: đổi luật eligibility trước freeze (bump version), 4 slot cao điểm chỉ dùng variant không có trace, mẫu E2 M+T+L và E3 còn 12 fault run.

### 4.1. Run pilot

`pilot-c2-healthy-spike-peak-s51-trace` (02/12/2026, split `pilot`, seed 51, kế hoạch `healthy-spike` pilot, C2 `align_peak`, spec `aiops-platform/experiments/specs/trace-peak/`, commit `e281627`, ledger). Kế hoạch pilot `moodle-healthy-spike-k4-v1` dựng trước luật chia ngày (ngày 40, 46, 39, 26), có chung ngày 40 với kế hoạch spike test; run pilot chỉ dùng để quyết cách export (thống kê export, không nhìn kết quả phát hiện hay RCA), không thuộc dataset. Runner thoát 0; gate thực thi đạt, ground truth `valid`; Gate M3 (`verify-raw-ground-truth.mjs`) đạt 6/6 kiểm (latency `course-postgres` trung bình 1,0 ms → 105,6 s, lệch đầu tiên 5 s sau `fault_start`; trung vị span Tempo 0,57 ms → 66,4 s).

| Export | Truy vấn tìm kiếm | Lát chạm giới hạn | Gọi lại | Trace ứng viên không nhiễu | `dropped_by_budget` | Độ phủ ứng viên | Quality | Variant có trace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Runner, export v1 (ngay sau run) | 663 | 290 | — | 35.697 | 0 | **0,703** | `partial` (`truncated_modality:traces`) | bị loại |
| Export v2, cùng cửa sổ (bắt đầu 07:20:57Z, ≈ 1,5 giờ sau run) | 953 | 0 | 290 | 50.648 | 0 | **0,998** | `pass` | `full` |

Request k6 của run: 50.770.

**Nguyên nhân:** ở cao điểm, C2 làm cạn pool `course`; request treo tới hàng phút nên trace dài. Tìm kiếm của Tempo trả mọi trace **chồng** lên lát thời gian, không chỉ trace bắt đầu trong lát: một lát 2 s lúc 05:32:00Z có 4.238 trace chồng lên, chỉ 111 trace bắt đầu trong lát (trace sớm nhất bắt đầu 140 s trước). Giới hạn 1.000 kết quả cắt một tập con bất kỳ, và lát 2 s là lát nhỏ nhất nên chia đôi không giúp. Chạy lại riêng phần tìm kiếm của v1 trên cùng cửa sổ cho 34.731 trace (0,684), khác lần đầu, vì tập bị cắt không cố định.

**Quyết định (nhánh 2 của luật): sửa export.** Export trace v2 (`tempo-export.v2`, `telemetry/adapters/tempo.py`): lát nhỏ nhất vẫn chạm `search_limit` (1.000) thì gọi lại đúng lát đó với `max_search_limit` (20.000) và hợp kết quả hai lần gọi; lời gọi lại lỗi thì giữ kết quả lần đầu (như v1), tính là lát vẫn bị cắt và ghi lỗi gốc vào `error_samples`. `search_limit_hit` chỉ còn đếm lát vẫn bị cắt, số lần gọi lại ghi ở `search_limit_retries`; version ghi ở `export_config.tempo.export_version`, suy từ cấu hình (manifest export không có trường này là v1). Runner dùng mặc định của CLI nên campaign test export bằng v2; `check-dataset.mjs` báo lỗi khi run test của `dataset-v1` có export khác v2. Bằng chứng (số đo, script) ở [`evaluations/trace-export-v2-pilot`](../../../aiops-platform/training/evaluations/trace-export-v2-pilot/README.md).

**Trùng code cũ khi không chạm giới hạn:**

- Code: v2 chỉ thêm một lời gọi sau khi lát nhỏ nhất chạm giới hạn; lát khác đi đúng đường của v1. Test `test_search_bisects_when_limit_hit_and_filters_noise` kiểm mọi truy vấn chỉ dùng `limit` 1.000 và không gọi lại khi lát nhỏ nhất không chạm giới hạn; ba test mới cho nhánh gọi lại, nhánh vẫn chạm `max_search_limit`, và `max_search_limit` ≤ `search_limit` (hành vi v1).
- Dữ liệu trên run pilot: cùng cửa sổ (`time_start`, `time_end` trùng); log trùng số dòng (123.183); metric trùng số mẫu (2.083.658), và trùng giá trị (số mẫu, tổng theo đoạn) tới mốc export của runner bắt đầu truy vấn (`query_started_at` 05:53:57Z); 26 s cuối khác vì export của runner truy vấn trước `time_end`, phần này feature đã cắt theo `query_started_at` (`windows_cut`). Mọi trace của export v1 (35.697) có trong export v2 (50.648); không lỗi tải, `aborted` = false. Container Tempo kiểm lúc export v2 đang chạy: `RestartCount` 0, `OOMKilled` false. Export v2 trên run này chạy bằng bản trước review (chưa hợp kết quả hai lần gọi); việc hợp chỉ có thể thêm trace, và ở run này tập v1 đã nằm trong tập v2.
- Run `normal-mixed`: export v1 ngay sau run chạm giới hạn 16 lần và thiếu 6–9 trace (≤ 0,08%) so với export chạy muộn hơn không chạm giới hạn ([rca-mvp-pilot-report-v1](rca-mvp-pilot-report-v1.md) mục 5). Với run test `normal-mixed`, v2 chỉ khác v1 ở phần này.

**Giới hạn của bằng chứng:** export v2 chạy khoảng 1,5 giờ sau run; campaign export ngay sau run, lúc dữ liệu còn ở ingester của Tempo (giới hạn bộ nhớ 1,5 GiB, từng OOM ở 512 MiB và 1 GiB). Đường export ngay sau run bằng v2 chưa được thử. Xử lý: runner tự kiểm export ngay sau bước `quality` và export lại một lần trước khi run sau reset stack, chọn bản theo luật khai báo trước, chỉ dựa trên thống kê export (bước `trace-recheck`, task-07 tuần 19, [experiments README](../../../aiops-platform/experiments/README.md)); task-05 xếp một slot cao điểm chạy đầu và xem thống kê export của run đó trước khi chạy tiếp. Feature cắt cửa sổ theo mốc sớm nhất (lần export đầu), nên run có bản export lại bị cắt đuôi như mọi run khác.

**Sai lệch có lý do:** train và validation (dataset v0) export bằng v1, test export bằng v2. Không export lại train/validation (đã quá retention 24 giờ của Tempo). Ảnh hưởng tới config đã freeze bị giới hạn: độ phủ v1 của các run đó là 0,989–0,996 (dataset-v0 mục 6); detector không dùng số đếm tuyệt đối từ trace (protocol mục 6.1.1 bảng F, luật nhận run `partial`, hệ quả (c)). Task-04 ghi sai lệch này vào bản freeze.

Luật cho task-05: slot cao điểm có độ phủ trace thấp vì lỗi có hệ thống thì không rerun. Runner đã tự export lại một lần trong run (`trace-recheck`); bản được giữ vẫn không đạt thì loại variant có trace theo luật nhận run (protocol mục 6.1.1 bảng F); cách áp vào phân tích (tập run RCA chung cho E2–E5, E1 vẫn nhận run) ở [bản đăng ký trước](final-test-preregistration-v1.md) mục 1.1.

## 5. Kiểm tra

```bash
node aiops-platform/experiments/build-dataset-v1.mjs --check      # manifest và spec khớp bản sinh lại
node aiops-platform/experiments/check-dataset.mjs aiops-platform/experiments/datasets/dataset-v1.json
```

Từ task-03, với `dataset-manifest.v1` `check-dataset.mjs` còn báo lỗi khi: case thiếu lần lặp 2..R, slot test trùng cao điểm không ở `healthy-spike`, run khỏe dùng chung seed (với nhau hoặc với fault run); và khi có `--runs-dir`, run test có export trace khác `tempo-export.v2` hoặc lịch `fault.scheduled` trong `faults.jsonl` khác `fault_schedule` của slot. `aiops-training check-leakage --dataset dataset-v1.json` nhận baseline fit trên `dataset-v0` qua `supersedes` (sha256 khớp, phần train giống hệt).

Kết quả 02/12/2026 (đủ file kế hoạch của ba split, `--runs-dir` trỏ tới artifact của 10 run train/validation): không lỗi, không cảnh báo, 10/10 run được nhận (`validation-healthy-healthy-spike` chỉ dùng mẫu trace, `sampled`); `check-leakage` với `dataset-v0.json`, `dataset-v0-w30.json`, `dataset-v0-w60.json` không lỗi; `pending` chỉ có "test chưa chạy: 22/22 slot". `--require-complete` chỉ đạt sau campaign; kết quả sau campaign ở mục 6.4.

## 6. Kết quả campaign test (task-05)

Campaign chạy từ 02/12/2026 11:42Z đến 03/12/2026 16:54Z trên một máy, mỗi lúc một run, sau `frozen_at` (2026-12-02T18:12:52+07:00 = 11:12:52Z, merge commit `599f9a0` của PR #139). Runner chạy từ worktree sạch của merge commit freeze (detached), không chạy từ nhánh task-05. Một script điều phối ngoài repo:

- trước run đầu của mỗi đợt, kiểm HEAD là commit freeze và chạy `freeze.mjs check --allow-test-runs --require-external`; lỗi thì script thoát (mã 3) trước khi chạy slot nào. Kết quả check chỉ còn bản của đợt cuối (`test_runs` 13, không lỗi) vì file bị ghi đè ở mỗi đợt; việc slot đầu của mỗi đợt đã chạy là bằng chứng check đạt;
- với mỗi slot, chạy runner (`--confirm-reset aiops-lms`), rồi chạy `verify-raw-ground-truth.mjs` ngay sau fault run, trước khi run sau reset stack;
- ghi `artifacts.trace_check`, `stats.traces` và image của stack.

Script, log điều phối, bảng image và phần chấm tiêu chí khỏe lưu ở [`training/evaluations/final-test-v1/campaign/`](../../../aiops-platform/training/evaluations/final-test-v1/campaign/README.md).

Thứ tự chạy: `test-c2-healthy-spike-r5` trước (xem thống kê export ở cao điểm rồi mới chạy tiếp, mục 4.1), ba slot cao điểm còn lại, 12 slot `normal-mixed`, 6 run khỏe.

**Kết quả: 22/22 slot có run giữ slot đạt** gate thực thi `pass`, `RunGroundTruth` `valid`, chất lượng `pass` hoặc `partial` với lý do được nhận. Theo `eligibility.v1`, cả 22 run đều được nhận và giữ đủ trace (`trace_variants` = `full`). Tập run RCA chung cho E2–E5 (bản đăng ký trước mục 1.1) vì vậy có đủ 16 fault run.

- **Nguồn gốc:** mọi run (kể cả run bị ngắt ở mục 6.2) có `code.commit` = `599f9a08f1ee998ffcf60f830a30b72f5c905fc0` và `code.dirty` = false. `run.started` đầu tiên lúc 11:42:34Z, sau `frozen_at`.
- **Export trace:** bản export được giữ của mọi run dùng `tempo-export.v2`, `dropped_by_budget` = 0, `search_limit_hit` = 0, không có `fetch_errors`, `not_found`, `parse_errors`, không `aborted`. Độ phủ ứng viên từ 0,991 đến 0,998.
- **Gate M3:** `verify-raw-ground-truth` đạt ở 16/16 fault run giữ slot.
- **Lý do `partial`** (đều thuộc loại được nhận ở protocol mục 6.1.1 bảng F):
  - `telemetry_silent:identity` ở bốn run C6. Khoảng im lặng bắt đầu từ −0,04 s đến +4,96 s so với `fault_start` và kết thúc từ +9,95 s đến +14,94 s so với `fault_end`, nằm trong biên −5 s/+30 s của `eligibility.v1`.
  - `duplicates` ở `test-c3-healthy-spike-r5` (1/88.526 dòng log trùng) và `test-healthy-normal-mixed-1` (1/27.030 dòng). Metric và span không trùng.
- **Tiêu chí khỏe** (workload-design-v1 mục 8.4): 6/6 run khỏe đạt, kể cả `test-healthy-normal-mixed-3` (điều kiện của ngoại lệ mức tải nhóm 3, mục 3). Chấm trước mọi output phân tích; cách chấm và giới hạn ở mục 6.5.
- **Lời gọi lại của export v2** (`search_limit_retries`, bản được giữ): 284 ở `test-c2-healthy-spike-r5` (export v1 sẽ bị cắt ở run này, mục 4.1), 16 ở `test-c6-healthy-spike-r5`, 12–16 ở run `normal-mixed`, 0 ở 5 bản export lại.

| Slot | `run_id` | Bắt đầu, thời lượng (phút, làm tròn xuống) | Gate thực thi / chất lượng / ground truth | Lý do `partial` | Gate M3 | Export trace được giữ | Độ phủ ứng viên | Trace (eligibility.v1) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `test-c2-normal-mixed-r2` | `test-c2-normal-mixed-s3001-20261202t185200z` | 02/12 18:52Z, 63 phút | `pass` / `pass` / `valid` | — | đạt | lần 1 | 0,991 | đủ |
| `test-c3-normal-mixed-r2` | `test-c3-normal-mixed-s3001-20261202t195552z` | 02/12 19:55Z, 62 phút | `pass` / `pass` / `valid` | — | đạt | lần 1 | 0,992 | đủ |
| `test-c4-normal-mixed-r2` | `test-c4-normal-mixed-s3001-20261202t205807z` | 02/12 20:58Z, 63 phút | `pass` / `pass` / `valid` | — | đạt | lần 1 | 0,991 | đủ |
| `test-c6-normal-mixed-r2` | `test-c6-normal-mixed-s3001-20261202t220113z` | 02/12 22:01Z, 62 phút | `pass` / `partial` / `valid` | `telemetry_silent:identity` | đạt | lần 1 | 0,991 | đủ |
| `test-c2-normal-mixed-r3` | `test-c2-normal-mixed-s3002-20261202t230347z` | 02/12 23:03Z, 65 phút | `pass` / `pass` / `valid` | — | đạt | lần 1 | 0,991 | đủ |
| `test-c3-normal-mixed-r3` | `test-c3-normal-mixed-s3002-20261203t000856z` | 03/12 00:08Z, 63 phút | `pass` / `pass` / `valid` | — | đạt | lần 1 | 0,991 | đủ |
| `test-c4-normal-mixed-r3` | `test-c4-normal-mixed-s3002-20261203t011237z` | 03/12 01:12Z, 65 phút | `pass` / `pass` / `valid` | — | đạt | lần 1 | 0,991 | đủ |
| `test-c6-normal-mixed-r3` | `test-c6-normal-mixed-s3002-20261203t021746z` | 03/12 02:17Z, 61 phút | `pass` / `partial` / `valid` | `telemetry_silent:identity` | đạt | lần 1 | 0,991 | đủ |
| `test-c2-normal-mixed-r4` | `test-c2-normal-mixed-s3003-20261203t033850z` | 03/12 03:38Z, 63 phút | `pass` / `pass` / `valid` | — | đạt | lần 1 | 0,993 | đủ |
| `test-c3-normal-mixed-r4` | `test-c3-normal-mixed-s3003-20261203t044250z` | 03/12 04:42Z, 66 phút | `pass` / `pass` / `valid` | — | đạt | lần 1 | 0,993 | đủ |
| `test-c4-normal-mixed-r4` | `test-c4-normal-mixed-s3003-20261203t054856z` | 03/12 05:48Z, 68 phút | `pass` / `pass` / `valid` | — | đạt | lần 1 | 0,993 | đủ |
| `test-c6-normal-mixed-r4` | `test-c6-normal-mixed-s3003-20261203t065726z` | 03/12 06:57Z, 61 phút | `pass` / `partial` / `valid` | `telemetry_silent:identity` | đạt | lần 1 | 0,992 | đủ |
| `test-c2-healthy-spike-r5` | `test-c2-healthy-spike-s3004-20261202t114234z` | 02/12 11:42Z, 114 phút | `pass` / `pass` / `valid` | — | đạt | lần 1 | 0,998 | đủ |
| `test-c3-healthy-spike-r5` | `test-c3-healthy-spike-s3004-20261202t133659z` | 02/12 13:36Z, 115 phút | `pass` / `partial` / `valid` | `duplicates` | đạt | lần 2 | 0,997 | đủ |
| `test-c4-healthy-spike-r5` | `test-c4-healthy-spike-s3004-20261202t153210z` | 02/12 15:32Z, 111 phút | `pass` / `pass` / `valid` | — | đạt | lần 2 | 0,997 | đủ |
| `test-c6-healthy-spike-r5` | `test-c6-healthy-spike-s3004-20261202t172330z` | 02/12 17:23Z, 87 phút | `pass` / `partial` / `valid` | `telemetry_silent:identity` | đạt | lần 1 | 0,997 | đủ |
| `test-healthy-normal-mixed-1` | `test-healthy-normal-mixed-s3005-20261203t075830z` | 03/12 07:58Z, 63 phút | `pass` / `partial` / `valid` | `duplicates` | — | lần 1 | 0,993 | đủ |
| `test-healthy-normal-mixed-2` | `test-healthy-normal-mixed-s3007-20261203t090225z` | 03/12 09:02Z, 68 phút | `pass` / `pass` / `valid` | — | — | lần 1 | 0,991 | đủ |
| `test-healthy-normal-mixed-3` | `test-healthy-normal-mixed-s3008-20261203t101026z` | 03/12 10:10Z, 67 phút | `pass` / `pass` / `valid` | — | — | lần 1 | 0,993 | đủ |
| `test-healthy-healthy-spike-1` | `test-healthy-healthy-spike-s3006-20261203t111804z` | 03/12 11:18Z, 113 phút | `pass` / `pass` / `valid` | — | — | lần 2 | 0,997 | đủ |
| `test-healthy-healthy-spike-2` | `test-healthy-healthy-spike-s3009-20261203t131143z` | 03/12 13:11Z, 109 phút | `pass` / `pass` / `valid` | — | — | lần 2 | 0,997 | đủ |
| `test-healthy-healthy-spike-3` | `test-healthy-healthy-spike-s3010-20261203t150051z` | 03/12 15:00Z, 113 phút | `pass` / `pass` / `valid` | — | — | lần 2 | 0,997 | đủ |

"Export trace được giữ": "lần 1" là export ngay sau run. "lần 2" là bản export lại của bước `trace-recheck` (mục 6.1).

### 6.1. Export trace lần đầu lỗi ở run `healthy-spike`

Ở 5/7 run dùng kế hoạch `healthy-spike` (`test-c3-healthy-spike-r5`, `test-c4-healthy-spike-r5` và ba run khỏe `healthy-spike`), export ngay sau run có modality trace là `error`: một lời gọi tìm kiếm với `limit` 1.000, trên một lát đã chia nhỏ (2–13 s), nhận `HTTP 400` từ Tempo (`TempoError: search …: HTTP 400`). Export bỏ cả modality trace, quality là `fail` (`missing_modality:traces`). Metric và log của các bản này có cùng số dòng với bản được giữ.

**Vị trí lát lỗi:** cả 5 lát nằm trong 22 s cuối của cửa sổ export (từ 1 s sau tới 22 s trước `time_end`), sau khi workload đã kết thúc, và bắt đầu sau lúc export bắt đầu truy vấn (`query_started_at`) từ 6 đến 25 s. Đây không phải đoạn đỉnh tải. Vùng này nằm trong phần đuôi mà feature vẫn cắt (mục 4.1, `windows_cut`). Ở run `normal-mixed`, các lát cuối không chạm `search_limit` nên không bị chia tới lát 2 s.

**Nguyên nhân trực tiếp (log của Tempo):** container Tempo của run cuối (`test-healthy-healthy-spike-3`) còn log. Lúc 15:52:20Z, lời gọi cho lát 15:51:50–15:51:52Z được Tempo ghi là `/api/search?start=1796313110&end=1796313110&limit=1000` (đầu và cuối trùng nhau), `status=400`, `response_size=0`. Trước đó 4 s, lời gọi lại với `limit` 20.000 cho lát 15:51:46–15:51:48Z cũng bị 400 theo cùng kiểu (lỗi của lời gọi lại được nuốt, như thiết kế v2). Đó là 2 lần `status=400` duy nhất trong log của container này. Vì sao Tempo đưa `end` về bằng `start` với lát vừa kết thúc khoảng 30 s chưa kiểm; giả thuyết là phần cắt khoảng truy vấn của query-frontend cho dữ liệu còn ở ingester. Log Tempo của bốn run trước đã mất khi stack bị reset. Container Tempo của run cuối có `RestartCount` 0, `OOMKilled` false.

**Xử lý:** bước `trace-recheck` (task-07) xếp bản đầu vào hạng 2, chờ 600 s rồi export lại trên cùng cửa sổ. Cả 5 bản export lại không lỗi (hạng 0, độ phủ 0,997) và được giữ; bản đầu nằm ở `unused-export/` của run. Mốc cắt feature là mốc sớm nhất, ở các run này là `steps.export.started_at` của runner (`query_started_at_source` = `run_manifest`), sớm hơn `query_started_at` của bản đầu khoảng 1 s. `test-c2-healthy-spike-r5` và `test-c6-healthy-spike-r5` không lỗi ở lần đầu.

**Không sửa code sau freeze** (protocol mục 6.4): luật chọn bản export đã khai báo trước (task-07) và chỉ dựa trên thống kê export. Cải tiến cho sau nghiên cứu: ghi nội dung phản hồi lỗi; không gửi lát kết thúc sau lúc bắt đầu truy vấn, hoặc gọi lại khi gặp 400 ở lát cuối.

### 6.2. Run không giữ slot

| `run_id` | Kết quả | Nguyên nhân | Xử lý |
| --- | --- | --- | --- |
| `test-c2-normal-mixed-s3003-20261203t031910z` | `aborted` lúc 03:36:56Z (`k6_exit_128`, `k6_summary_missing`, `fault_schedule_exit_130`); không có `RunGroundTruth` | Phiên terminal điều khiển campaign bị đóng, runner và các tiến trình con bị dừng bằng tín hiệu (`runner.log` ghi k6 thoát do SIGTERM, lịch fault thoát 130). Workload đã chạy 1.015 s; fault **chưa bật** (`fault.aborted`, `activated` false; lịch bật ở giây 1.080). Runner dọn fault và LLM giả lập trước khi thoát. | Thay bằng `test-c2-normal-mixed-s3003-20261203t033850z`, spec [`replacements/test-c2-normal-mixed-r4-rep1.json`](../../../aiops-platform/experiments/specs/dataset-v1/replacements/test-c2-normal-mixed-r4-rep1.json): cùng seed và cấu hình slot, `replacement_for_run_id`. Run bị ngắt ghi trong `replaced_run_ids` của slot. |

- **Đúng mục 8.6:** run bị ngắt fail gate thực thi, và quyết định thay đưa ra trước khi có export hay kết quả nào. Run này đã có workload, nên được thay theo đúng thủ tục (`replacement_for_run_id`, `replaced_run_ids`), không theo luật "hỏng trước khi có workload" của dataset-v0 mục 6.2.
- **k6 không dừng êm:** k6 thoát ngay, không ghi tóm tắt (`k6_summary_missing`), nên không có `RunGroundTruth`. Thiết kế dừng êm (`docker stop -t 90` để k6 kịp ghi tóm tắt) không áp dụng khi cả nhóm tiến trình bị dừng cùng lúc.
- **Sai lệch vận hành:** experiments/README dặn chạy dataset trong `tmux`/`screen`; ba đợt đầu chạy như tiến trình con của phiên điều khiển. Từ run thay trở đi, script chạy tách khỏi phiên (`setsid nohup`).
- **Không ảnh hưởng run khác:** các run đã xong lưu artifact ở thư mục riêng. Mỗi run reset stack (`down --volumes`, `up --build`) và seed lại dữ liệu trước workload; preflight của runner từ chối chạy khi còn container k6 (`runningK6`), và run thay đã qua preflight.

### 6.3. Image của stack

Runner build lại stack ở mỗi run (`up --build`) từ worktree freeze. Image ID của 16 image build tại chỗ khác nhau giữa các run. Ở cả 22 run, mỗi image này chỉ có một giá trị `Created` (01/12/2026) và một giá trị `Size`, phù hợp với việc mọi layer lấy từ build cache; ID đổi có lẽ do metadata của lần build (chưa so từng layer, image cũ đã bị thay ở mỗi run). Bảy image kéo từ registry, ghim tag (Postgres, RabbitMQ, MinIO, MinIO client, Mailpit, Node, Toxiproxy), giữ nguyên ID. ID theo từng slot ở `campaign/images-summary.json`.

### 6.4. Kiểm sau campaign

- `check-dataset.mjs dataset-v1.json --require-complete --runs-dir <runs của worktree freeze> --load-dir <load của worktree freeze>`: không lỗi, `pending` rỗng, 22/22 run test được nhận (`full`). Có 10 cảnh báo, chỉ là "không có artifact" của run train/validation, vì các run này nằm ở worktree khác.
- `freeze.mjs check --allow-test-runs`:
  - trên nhánh task-05: không lỗi, `test_runs` 23. Cảnh báo: `dataset-v1.json` đã gắn run (phần khai báo trùng bản freeze), tài liệu sửa sau freeze, file ngoài Git không có trên worktree này.
  - trên worktree freeze, thêm `--require-external`: không lỗi, không cảnh báo.

### 6.5. Tiêu chí khỏe của run khỏe test

Campaign không chạy kèm `load/tools/sample-docker-stats.mjs` (experiments/README yêu cầu), và Prometheus của mỗi run bị xóa khi run sau reset stack, nên `health-check.mjs` không chạy được. Chấm lại bằng `evaluateHealth` của `load/tools/health.mjs` (code đã freeze) với tín hiệu dựng lại từ artifact của run (`campaign/healthy_signals.py`, `campaign/healthy-criteria.mjs`), ngày 04/12/2026, trước mọi output phát hiện hay RCA trên run test:

- p95 Gateway theo cửa sổ 60 s: tính lại từ `http_server_request_duration_seconds_bucket` trong `metrics.parquet` như truy vấn của `health-check.mjs` (không ngoại suy như `increase` của Prometheus);
- phản hồi ngoài mong đợi, phiên bỏ ngang, `unexpected_status`, `dropped_iterations`: từ `actions.jsonl`, `sessions.jsonl`, `k6-summary.json`, như `health-check.mjs`;
- CPU: `process_cpu_time_seconds_total` của 11 service LMS (cửa sổ 60 s), thay cho `docker stats`; không có CPU của Postgres, RabbitMQ, MinIO và stack observability;
- bộ nhớ: **không chấm được** phần trăm giới hạn. Container LMS không đặt giới hạn bộ nhớ nên tiêu chí này vốn chỉ có tác dụng với container observability (workload-design-v1 mục 8.4). Chỉ kiểm restart (bộ đếm CPU của instance giảm) và khoảng im lặng của telemetry (quality report).

| Run | Pha | p95 Gateway lớn nhất (ngưỡng) | Phản hồi ngoài mong đợi | Phiên bỏ ngang | `dropped_iterations` / `unexpected_status` | CPU service LMS lớn nhất | Restart / im lặng | Kết quả |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `test-healthy-normal-mixed-1` | `normal` | 0,091 s (1 s) | 0,04% | 0,16% | 0 / 0 | 7,5% một core | không / không | đạt |
| `test-healthy-normal-mixed-2` | `normal` | 0,097 s (1 s) | 0,11% | 0,29% | 0 / 0 | 7,4% một core | không / không | đạt |
| `test-healthy-normal-mixed-3` | `normal` | 0,115 s (1 s) | 0,07% | 0,15% | 0 / 0 | 8,3% một core | không / không | đạt |
| `test-healthy-healthy-spike-1` | `deadline` | 0,077 s (2 s) | 0,06% | 0,00% | 0 / 0 | 14,3% một core | không / không | đạt |
| `test-healthy-healthy-spike-2` | `deadline` | 0,067 s (2 s) | 0,08% | 0,05% | 0 / 0 | 14,9% một core | không / không | đạt |
| `test-healthy-healthy-spike-3` | `deadline` | 0,067 s (2 s) | 0,09% | 0,05% | 0 / 0 | 15,3% một core | không / không | đạt |

Ngưỡng: phản hồi ngoài mong đợi < 0,5%, phiên bỏ ngang < 1%, `dropped_iterations` và `unexpected_status` bằng 0, CPU không > 80% kéo dài quá 60 s. Sai lệch so với cách chấm đã định (không có `docker stats`, p95 tính lại từ export) được ghi ở đây; mọi tiêu chí còn chấm được đều cách ngưỡng xa.
