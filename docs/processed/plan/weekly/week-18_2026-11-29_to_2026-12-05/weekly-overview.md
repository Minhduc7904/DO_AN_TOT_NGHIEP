# Tổng quan tuần 18 — Proposed ranker, evidence và pipeline một lệnh

## Thông tin tuần

| Trường | Nội dung |
| --- | --- |
| Tuần | `week-18_2026-11-29_to_2026-12-05` |
| Nguồn plan canonical | [Plan v0.4 — Tuần 18](../../plan-v0.4-24-weeks.md#tuần-18--proposed-ranker-evidence-và-pipeline-một-lệnh) |
| Mục tiêu tuần | RCA engine "Hướng 1": năm thành phần điểm A/T/P/E/V trên graph v2, evidence aggregation, `verdict` `insufficient_evidence`, xuất `RcaIncidentResult`; khai báo tập ứng viên của engine trước validation rồi chọn và freeze trọng số/ngưỡng trên validation; phép biến đổi quan sát suy giảm E3 để kiểm khả thi trước freeze tuần 19; CLI một lệnh `run_id` → telemetry → incident → Top-3 + evidence, kèm các baseline đã freeze (định nghĩa M4, plan v0.4 mục mốc); demo end-to-end 4 case và pilot report (Gate M4) |
| Trạng thái tuần | Hoàn thành phần task (02/12/2026) — bảng task lập ngày 01/12/2026 (PR #124), sau khi tuần 17 xong phần task (PR #115–#122, hậu kiểm PR #123); task-01 hoàn thành (PR #125, `361974a`); task-02 hoàn thành (PR #126, `902bfe0`); task-03 hoàn thành (PR #127, `e32e1ea`); task-04 hoàn thành (PR #128, `000a67d`); task-05 hoàn thành (PR #129, `a453b9d`); task-06 hoàn thành (PR #130, `e2b04b5`); task-07 hoàn thành (PR #131, `f87f392`); task-08 hoàn thành (PR #132, `f25ceba`); Gate R điều kiện 5 vẫn mở |

> Tuần canonical là 29/11/2026–05/12/2026. Bảng được lập ngày 01/12/2026; hạn task bên dưới là mốc bù tiến độ. Theo quyết định của Bách (19/11/2026), phạm vi MVP làm đầy đủ, không áp dụng phương án nén lịch của plan v0.4 mục 9 chỉ vì trễ lịch.

> **Gate R điều kiện 5 vẫn mở (01/12/2026).** Điều kiện 5 (Bách tự dựng stack theo README và giải thích W1–W7) chưa có bằng chứng trên `main`; ngoại lệ của tuần 13–17 vẫn chưa đóng. Điều kiện này kiểm chứng hiểu biết của người thực hiện, không thay đổi testbed hay pipeline phân tích, nên không chặn task tuần 18. Điều kiện này không thuộc task nào của tuần 18. Nếu Bách tự thực hiện checklist môi trường sạch của task-08, lần chạy đó có thể dùng làm một phần bằng chứng.

## Danh sách task

| Mã task | Task | Người phụ trách | Collaborator | Ưu tiên | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| [task-01_build-rca-score-components](task-01_build-rca-score-components.md) | Thành phần điểm A, T, P, E của engine trên graph v2: lan truyền theo từng loại cạnh (sync, async, auth, shared-resource), quy về owner, có vòng; phát triển và kiểm chỉ trên run pilot | Bách | Không có | Cao | Hoàn thành |
| [task-02_build-evidence-aggregation](task-02_build-evidence-aggregation.md) | Evidence extraction metric/trace/log, chuẩn hóa theo modality, chống trùng, truy ngược được; thành phần V có chiết khấu khi thiếu telemetry; `mechanism` và `propagation_path` | Bách | Không có | Cao | Hoàn thành |
| [task-03_build-linear-ranker](task-03_build-linear-ranker.md) | Ranker "Hướng 1" R(s) = Σ wᵢ·thành phần, tie-break, `verdict` `insufficient_evidence`, xuất `RcaIncidentResult`; lệnh `rca-engine`; công tắc thành phần và modality cho ablation tuần 20 | Bách | Không có | Cao | Hoàn thành |
| [task-04_declare-rca-candidates-v2](task-04_declare-rca-candidates-v2.md) | Khai báo trước validation: trọng số, `max_path_length`, `edge_type_prior`, ngưỡng `insufficient_evidence` của engine, luật chọn và luật hòa (`rca-candidates.v2`) | Bách | Không có | Cao | Hoàn thành |
| [task-05_select-rca-engine-on-validation](task-05_select-rca-engine-on-validation.md) | Chấm engine trên validation theo task-04, freeze config engine, đặt cạnh baseline đã freeze, error analysis | Bách | Không có | Cao | Hoàn thành |
| [task-06_build-degradation-transforms](task-06_build-degradation-transforms.md) | `degradation.v1` của E3: giữ 50%/10% trace theo cả trace, log mất `trace_id`, mất một modality; artifact dẫn xuất có lineage và báo cáo chất lượng mới; kiểm khả thi trên pilot, rồi trên validation sau khi task-04 đã merge | Bách | Không có | Cao | Hoàn thành |
| [task-07_build-one-command-pipeline](task-07_build-one-command-pipeline.md) | CLI một lệnh từ `run_id` (tự export từ stack, hoặc đọc artifact đã export) → quality → feature → detector → incident → graph → engine và các baseline đã freeze → Top-3 + evidence; manifest cấp lần chạy; xử lý thiếu telemetry | Bách | Không có | Cao | Hoàn thành |
| [task-08_run-m4-demo-and-pilot-report](task-08_run-m4-demo-and-pilot-report.md) | Demo end-to-end 4 case trên run demo mới chạy từ môi trường sạch theo checklist, engine đặt cạnh baseline; pilot report ghi cả case thành công lẫn thất bại; bằng chứng Gate M4 | Bách | Không có | Cao | Hoàn thành |

> Khi đọc tiến độ project-wide, chỉ coi hàng có trạng thái `Hoàn thành` trên nhánh canonical là hoàn thành; trạng thái đã finalization trên task branch chưa thay thế nguồn này.

## Phụ thuộc, rủi ro và quyết định

- Phụ thuộc:
  - Đầu vào từ tuần 16–17 trên `main`:
    - config đã freeze `detector-e1.v1`, `incident-e1.v1`, `rca-e2.v1`;
    - incident record và anomalies fused của validation;
    - graph v2 (blueprint mục 11, config `graph.v1`) và bảng chủ sở hữu `owner-map.v1`;
    - harness RCA (`rca-evaluation.v1`), schema `RcaIncidentResult`, ledger chấm validation;
    - export telemetry của 10 run dataset v0 và các run pilot tuần 15.
  - Task-01 và task-02 làm song song. Task-01 sở hữu phần duyệt đường trên graph (`max_path_length`, vòng, không đếm trùng); task-02 dùng lại cho `propagation_path`. Task-03 cần cả hai.
  - Task-04 viết khi interface và tham số của task-03 đã rõ. Nó phải nằm trên `main` **trước mọi lần chấm engine trên validation** (protocol mục 6.1.2, dòng "RCA weight của proposed ranker … còn mở: tuần 18").
  - Task-05 cần task-01 đến task-04.
  - Task-06 độc lập với engine, chỉ cần export và quality report hiện có. Task-06 sở hữu contract `filtered_by_degradation` và phần mở rộng `TelemetryQualityReport`; task-02 test bằng fixture dựng tay theo contract đó. Kiểm khả thi trên pilot trước; phần trên validation chạy sau khi task-04 đã merge, để kết quả trên validation suy giảm không ảnh hưởng thiết kế engine.
  - Task-07 bắt đầu ngay sau task-03 với config engine dev, đổi sang config đã freeze khi task-05 xong; dùng lại chuỗi bước của runner thí nghiệm (export → quality → feature), không cài chuỗi thứ hai.
  - Task-08 cần task-05 và task-07.
- Rủi ro:
  - **Baseline mạnh** (đã ghi ở tuần 17): trên validation `base-manual-auto` Top-1 4/4 ở cả 8 tổ hợp; Max anomaly, Graph-aware simple, Earliest anomaly, ngưỡng tĩnh, SimpleRCA 3/4; BARO 2/4. Engine khó vượt về Top-1 trên quan sát đầy đủ. Giá trị cần chứng minh nằm ở E3 (quan sát suy giảm), E4 (chi phí), chất lượng evidence và tính tự động; nếu engine ngang hoặc thua baseline thì báo cáo nguyên trạng (plan v0.4 mục rủi ro "AI không vượt baseline thủ công").
  - **Chọn trên validation đã biết kết quả baseline.** Kết quả baseline trên 4 fault run validation và lỗi chung ở C3 (`ai-worker` đứng trên `ai`) đã công bố trước khi engine được thiết kế. Task-01 đến task-03 chỉ phát triển và kiểm trên run pilot; task-04 phải ghi phần công bố này; không thêm luật riêng cho một case.
  - **Validation rất nhỏ:** 4 fault run, Top-1 chỉ có 5 mức; năm trọng số và các ngưỡng không thể tune tự do. Không gian chọn phải nhỏ, có luật hòa đưa về trọng số tham chiếu của blueprint mục 12.4.
  - **`insufficient_evidence` khó chọn trên validation:** mọi run validation có incident đều là fault run (run khỏe không có incident trên fused, detection-validation-report-v1 mục 7), nên ngưỡng nào làm engine từ chối thì chỉ có thể làm giảm Top-1. Train cũng gần như không có incident fused (q 99,9% cho 0 incident/giờ, protocol mục 6.1.3), nên căn cứ đặt ngưỡng thực chất là pilot, vốn là dữ liệu phát triển. Báo cáo tỷ lệ từ chối và độ đúng khi `ranked` (blueprint mục 12.8).
  - **Cạnh async, auth, shared-resource chưa kiểm chứng** (blueprint mục 12.5 "đề xuất, chưa kiểm chứng"); `scheduler → scheduler-worker` không cùng trace; vòng `course → ai → course`.
  - **Telemetry trên stack chỉ giữ 24 giờ** (protocol mục 14): pipeline một lệnh không export lại được run cũ. Run pilot và dataset chỉ chạy lại từ artifact đã export; demo Gate M4 cần run mới.
  - **Công tắc ablation phải tắt đúng phần:** `temporal_consistency` nằm trong P (blueprint mục 12.5) và graph nằm trong cả P lẫn `propagation_path`; công tắc RQ2/RQ3 phải định nghĩa rõ tắt những gì (protocol mục 11, 12: chỉ phần graph/temporal thay đổi).
  - **RAM:** chạy stack + một run demo + pipeline cùng lúc; mỗi lần chỉ một lệnh nặng (`free -h` trước khi chạy).
- Quyết định cần chốt: không còn mục nào trong phạm vi tuần 18 (các mục dưới đã chốt).
- Quyết định đã chốt (Bách giao agent quyết theo best practice, chốt ngày 01/12/2026):
  - **Phát triển engine chỉ trên run pilot; validation dùng đúng một lần qua tập ứng viên khai báo trước.** Lý do: kết quả baseline trên validation đã được xem; nếu dùng validation để thiết kế công thức thì phép chọn trên validation không còn ý nghĩa. Unit test dùng dữ liệu dựng tay; chạy thử end-to-end dùng bản sao run pilot (như task-03 đến task-06 tuần 17).
  - **Ngưỡng `insufficient_evidence` là deterministic baseline khai báo trước, không chọn theo Top-1** (lý do ở mục rủi ro). Protocol mục 9.2 cho phép chọn "trên validation hoặc theo deterministic baseline đã predeclare"; đây là sai lệch so với blueprint mục 12.8, 17.6 (`<validation-selected>`) và protocol mục 6.1.2, task-04 ghi sai lệch ở protocol mục 6.1.5 và chú thích ở blueprint. Ví dụ luật: không candidate nào có evidence ngoài `gateway`; modality cần cho cơ chế đang nghi bị thiếu theo `telemetry_quality`. Giá trị lấy từ pilot và được công bố là dữ liệu phát triển. Trọng số, `max_path_length`, `edge_type_prior` vẫn chọn trên validation như plan.
  - **Kéo phép biến đổi E3 (`degradation.v1`) lên tuần 18** (task-06), dù plan v0.4 đặt phép chạy E3 ở tuần 20. Protocol mục 6.3 đưa cấu hình E3 vào manifest freeze tuần 19; mục 6.2 và 13.1 yêu cầu kiểm implementation correctness, lineage và feasibility **trước** freeze; tuần 19 đã kín campaign 22 run. Không đổi scope: E3 là MVP; task chỉ dời sớm phần cài đặt.
  - **Demo Gate M4 trên 4 run demo mới**, mỗi case một run: split `pilot` của runner (seed 1–999 chưa dùng), `run_id` tiền tố `demo-` đặt tường minh, `fault-manifest-v2.json`; không thuộc dataset. Lý do:
    - plan v0.4 Gate M4 (giai đoạn tự bắt kịp) yêu cầu chạy lại từ môi trường sạch;
    - telemetry run cũ đã hết retention; với run mới, pipeline tự export từ stack vào thư mục riêng (không đọc bản export của runner), nên bước `run_id` → telemetry được kiểm thật và đối chiếu được với bản export của runner;
    - run demo nằm ngoài dữ liệu phát triển (pilot) và ngoài validation của engine.

    Khoảng 5 giờ máy, chạy tuần tự.
  - **Chi tiết cài `degradation.v1` (task-06):**
    - Một seed cố định 20261201 (ngày khai báo) cho mọi run và biến thể; giữ trace khi `u = sha256("<seed>:<trace_id>")/2^64 < keep_ratio`, nên tập giữ 10% là tập con của tập giữ 50%.
    - `transformation_type` dùng đúng tên `degradation_type` của protocol mục 13.1 (`trace_keep`, `log_trace_context_drop`, `modality_drop`) thay cho tên đề xuất ở schema mục 6.1, để chỉ có một bộ tên.
    - Log trỏ tới trace đã bỏ được đánh dấu bằng cờ `trace_dropped_by_degradation` trong `quality_flags` (cột có sẵn cho cờ theo bản ghi); mọi cột khác giữ nguyên.
    - `telemetry_quality_version` giữ `telemetry-quality.v1`: phần thêm (khối `degradation`, trạng thái `filtered_by_degradation`, `sampled_or_dropped`) chỉ xuất hiện ở report của artifact suy giảm; report của artifact đầy đủ giữ nguyên từng byte trừ `generated_at` (đã đối chiếu code cũ và mới), nên config đã chọn trên validation không bị ảnh hưởng.
    - Consumer chưa chịu được modality vắng mặt (review task-06): `rca-engine` và Graph-aware simple dừng vì dựng graph cần `metrics.parquet`/`spans.parquet`; `base-manual-auto` và BARO dừng khi thiếu file; SimpleRCA dừng khi thiếu trace và có thể gắn `trace_id` của trace đã bỏ vào cảnh báo log. Giao cho task-07 (phạm vi "xử lý thiếu telemetry"), phải xong trước freeze tuần 19; chỉ sửa đường xử lý file vắng mặt, không đổi hành vi trên artifact đầy đủ, ghi là sai lệch có lý do.
  - **Không bắt đầu E6 (Target) trong tuần 18:** điều kiện "chỉ khi M4 đúng hạn" dự kiến không đạt (task-08 hạn 06/12/2026, sau ngày kết thúc tuần canonical 05/12/2026). Bước 1 của E6 (BARO trên 90 case RE2-TT) đã làm ở task-06 tuần 17; adapter engine cho RCAEval để lại tuần 21 nếu còn thời gian.
  - **Hướng 2 (ranker học) không làm** (Stretch, ADR-006).
  - Giai đoạn tự bắt kịp: mọi task do Bách phụ trách, không collaborator; review bằng agent riêng, merge theo ngoại lệ Bách xác nhận (plan v0.4 mục 0.1, dòng "Nhân sự").
  - Không chạm split test: campaign tuần 19, RCA chính thức đo trên test ở tuần 20.
  - Tồn đọng mang từ tuần 15–17:
    - Export chờ tới `time_end` + 10 s; C2 ở cao điểm `healthy-spike` làm cạn pool `course` (từ tuần 15).
    - Bộ ngưỡng tĩnh `loose` vượt triệu chứng C2/C4 với biên hẹp; delay C3 phụ thuộc lúc job AI đến (detection-validation-report-v1 mục 8.3, 9).
    - Chạy thử trên Windows (dời từ tuần 17).
    - Gate R điều kiện 5.

## Thứ tự thực hiện đề xuất

1. Task-01 và task-02 song song (cùng đọc artifact pilot); task-06 phần cài đặt và kiểm trên pilot chen vào khi RAM rảnh.
2. Task-03 khi đã có thành phần điểm và evidence; chạy thử trên run pilot.
3. Task-04: khai báo, merge vào `main`. Task-07 bắt đầu song song với config engine dev.
4. Task-05: chấm validation theo task-04, freeze config engine, báo cáo. Task-06 phần kiểm khả thi trên validation.
5. Task-07 đổi sang config đã freeze.
6. Task-08: chạy 4 run demo từ môi trường sạch, pilot report, bằng chứng Gate M4.

## Tiêu chí kết thúc tuần

- [x] Các task ưu tiên cao có trạng thái và bằng chứng được cập nhật.
- [x] Các task hoàn thành đã liên kết đến PR và bằng chứng DoD.
- [x] Mọi lần chấm engine trên validation chạy trên commit đã có `rca-candidates.v2` và được ghi trong ledger chấm validation. Ledger `evaluations/rca-engine-validation-v1/ledger.jsonl`; `setup` 04:55:31 UTC sau merge `000a67d` (task-05).
- [x] Gate M4 có bằng chứng (demo 4 case có engine cạnh baseline, pilot report có case thành công và thất bại), ghi ngoại lệ giai đoạn tự bắt kịp. Bằng chứng (task-08): 4 run demo mới (C2, C3, C4, C6; split `pilot`, seed 41) chạy ngày 01/12/2026 từ clone sạch ở commit `46b4ff2` theo [checklist môi trường sạch](../../../guides/m4-clean-environment-checklist-v1.md) (commit 11:24 UTC, trước run đầu 11:40 UTC); mỗi run `completed`, gate thực thi `pass`, ground truth `valid`; `aiops-training analyze` tự export từ stack, ra incident, Top-3, evidence của engine và 7 baseline đã freeze (`evaluations/m4-demo-v1/`). [Pilot report](../../../architecture/rca-mvp-pilot-report-v1.md): engine Top-1 4/4, ngang `base-manual-auto`; case thất bại của baseline (C3 với bốn baseline điểm bất thường, SimpleRCA ở C3/C6, BARO ở C3/C4/C6) có nguyên nhân. **Ngoại lệ giai đoạn tự bắt kịp:** thay "A chạy case do B chọn, B chạy case do A chọn" bằng chạy lại từ môi trường sạch; case do chính người làm chọn và trùng kịch bản phát triển engine, nên demo không phải số đánh giá.
- [ ] Gate R điều kiện 5 có bằng chứng của Bách (đóng ngoại lệ từ tuần 13). Không thuộc task nào; chưa có, chuyển tuần 19 (mục dưới). Lần chạy checklist môi trường sạch của task-08 do agent thực hiện theo ủy quyền nên không tính.
- [x] Tồn đọng và việc chuyển sang tuần 19 (freeze protocol, đăng ký trước, campaign test) đã được ghi rõ:
  - Freeze và đăng ký trước (plan v0.4 tuần 19, ADR-007 mục 4): config đã freeze `detector-e1.v1`, `incident-e1.v1`, `rca-e2.v1`, config engine của task-05 (`configs/rca-engine-v1.json`) và `degradation.v1` (task-06, đã kiểm khả thi trên pilot và validation) vào manifest freeze; giả thuyết E1–E5, CI bootstrap, McNemar exact commit trước run test đầu tiên. Không chọn lại config nào trên test.
  - Campaign test: pipeline `aiops-training analyze` (task-07) và runner đã chạy end-to-end trên 4 run demo; hai điểm phải chốt trước khi chạy đã ghi ở plan v0.4 tuần 19 (ngân sách export trace ở cao điểm `healthy-spike`; C2 làm cạn pool `course` là triệu chứng kỳ vọng). Demo cho thấy export trace của runner chạm giới hạn tìm kiếm của Tempo (pipeline export được thêm 6–9 trace mỗi run, [pilot report](../../../architecture/rca-mvp-pilot-report-v1.md)); xem lại khi chốt ngân sách trace.
  - Từ task-08: build lại mọi image có `build` trong `compose.full.yaml` + `compose.faults.yaml` (README đã sửa); ghi log ngoài clone để ledger không ghi `code_dirty`.
  - Harness đánh giá trước tuần 20: evaluation artifact còn đường dẫn tuyệt đối của config (từ task-05); `detection.json` lấy trạng thái quality từ gate của runner.
  - Điểm yếu của engine từ validation và demo (pilot report): ở C3 engine đúng nhờ tín hiệu `ai-worker` được quy về owner `ai`; ở C6 thành phần P bằng 0. Không sửa engine hay config đã freeze theo kết quả demo; báo cáo nguyên trạng ở E2–E4.
  - Mang tiếp từ tuần 15–17: export chờ tới `time_end` + 10 s; bộ ngưỡng tĩnh `loose` biên hẹp ở C2/C4; chạy thử trên Windows; Gate R điều kiện 5 (Bách tự dựng stack theo README và giải thích W1–W7).
