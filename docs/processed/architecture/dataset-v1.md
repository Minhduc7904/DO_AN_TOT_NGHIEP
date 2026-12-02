# Dataset v1 (phần test cho campaign tuần 19)

> **Task:** `task-03_build-test-campaign-manifest` (tuần 19).
>
> **Trạng thái:** 02/12/2026, khai báo trước khi chạy; chờ freeze (task-04) và campaign (task-05). Chưa có run test nào. Run pilot cao điểm đã chạy, export trace sửa thành v2 (mục 4).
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

Kết quả 02/12/2026 (đủ file kế hoạch của ba split, `--runs-dir` trỏ tới artifact của 10 run train/validation): không lỗi, không cảnh báo, 10/10 run được nhận (`validation-healthy-healthy-spike` chỉ dùng mẫu trace, `sampled`); `check-leakage` với `dataset-v0.json`, `dataset-v0-w30.json`, `dataset-v0-w60.json` không lỗi; `pending` chỉ có "test chưa chạy: 22/22 slot". `--require-complete` chỉ đạt sau campaign.
