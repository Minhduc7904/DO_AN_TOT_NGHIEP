# Tổng quan tuần 17 — Dependency graph và RCA baselines

## Thông tin tuần

| Trường | Nội dung |
| --- | --- |
| Tuần | `week-17_2026-11-22_to_2026-11-28` |
| Nguồn plan canonical | [Plan v0.4 — Tuần 17](../../plan-v0.4-24-weeks.md#tuần-17--dependency-graph-và-rca-baselines) |
| Mục tiêu tuần | Dynamic dependency graph từ trace (cạnh sync, async, xác thực, hạ tầng) kèm graph validation với catalogue v2; RCA harness Top-1/Top-3/MRR có mốc constant/random; baseline nội bộ Max anomaly, Earliest anomaly, Graph-aware simple và baseline ngưỡng tĩnh; `base-manual-auto` có nhật ký thao tác cho E4; SimpleRCA và BARO; khai báo tập ứng viên RCA trước validation; kết quả RCA baseline trên validation |
| Trạng thái tuần | Hoàn thành phần task (01/12/2026) — bảng task lập ngày 25/11/2026; bắt đầu ngày 30/11/2026; task-01 hoàn thành (PR #115, `476c7f6`), task-02 hoàn thành (PR #116, `26e5d27`), task-03 hoàn thành (PR #117, `8ef3df3`), task-04 hoàn thành (PR #118, `7b15e2f`), task-05 hoàn thành (PR #119, `c5a661b`), task-06 hoàn thành (PR #120, `cafa5fc`), task-07 hoàn thành (PR #121, `6229cd6`), task-08 hoàn thành (PR #122, `051fc01`); Gate R điều kiện 5 vẫn mở. Hạn task-06 đến task-08 (02–05/12/2026) chồng lên tuần 18 canonical |

> Tuần canonical là 22/11/2026–28/11/2026. Bảng được lập ngày 25/11/2026, ngay sau khi tuần 16 xong phần task; hạn task bên dưới là mốc bù tiến độ. Theo quyết định của Bách (19/11/2026), phạm vi MVP làm đầy đủ, không áp dụng phương án nén lịch của plan v0.4 mục 9 chỉ vì trễ lịch.

> **Gate R điều kiện 5 vẫn mở (25/11/2026).** Điều kiện 5 (Bách tự dựng stack theo README và giải thích W1–W7) chưa có bằng chứng trên `main`; ngoại lệ của tuần 13–16 vẫn chưa đóng. Điều kiện này kiểm chứng hiểu biết của người thực hiện, không thay đổi testbed hay pipeline phân tích, nên không chặn task tuần 17.

## Danh sách task

| Mã task | Task | Người phụ trách | Collaborator | Ưu tiên | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| [task-01_build-dynamic-dependency-graph](task-01_build-dynamic-dependency-graph.md) | Dynamic graph theo run/cửa sổ từ trace (sync, async, dependency, auth) cộng cạnh thiết kế (shared-resource, `scheduler → scheduler-worker`), bảng quy về chủ sở hữu, graph artifact có version; graph validation với catalogue v2 | Bách | Không có | Cao | Hoàn thành |
| [task-02_build-rca-evaluation-harness](task-02_build-rca-evaluation-harness.md) | Đọc và kiểm `RcaIncidentResult`, `service-candidates.v1`, ghép với incident matched; Top-1/Top-3/MRR/Average Rank, coverage, end-to-end; mốc constant/random | Bách | Không có | Cao | Hoàn thành |
| [task-03_build-internal-rca-baselines](task-03_build-internal-rca-baselines.md) | Max anomaly, Earliest anomaly, Graph-aware simple (chỉ cạnh sync) và baseline ngưỡng tĩnh; xuất `RcaIncidentResult` từ incident và điểm bất thường | Bách | Không có | Cao | Hoàn thành |
| [task-04_build-base-manual-auto](task-04_build-base-manual-auto.md) | `base-manual-auto` theo ADR-006 mục 3.2 trên artifact đã export, nhật ký thao tác đếm trace/PromQL/LogQL cho E4 | Bách | Không có | Cao | Hoàn thành |
| [task-05_build-simplerca-baseline](task-05_build-simplerca-baseline.md) | SimpleRCA (Fang et al. 2025) theo protocol mục 15.2.1, ghi chỗ khác bài gốc | Bách | Không có | Cao | Hoàn thành |
| [task-06_build-baro-baseline](task-06_build-baro-baseline.md) | BARO qua RCAEval (MIT): adapter `metrics.parquet`, kiểm adapter trên một phần RE2 trước khi dùng trên testbed | Bách | Không có | Cao | Hoàn thành |
| [task-07_declare-rca-candidates-v1](task-07_declare-rca-candidates-v1.md) | Khai báo trước validation: detector nuôi RCA, không gian tham số của các baseline, luật chọn và luật hòa, policy điểm thiếu | Bách | Không có | Cao | Hoàn thành |
| [task-08_select-rca-baselines-on-validation](task-08_select-rca-baselines-on-validation.md) | Chạy mọi RCA baseline và mốc tham chiếu trên validation theo luật của task-07, freeze `rca_config_version`, báo cáo kết quả và error analysis | Bách | Không có | Cao | Hoàn thành |

> Khi đọc tiến độ project-wide, chỉ coi hàng có trạng thái `Hoàn thành` trên nhánh canonical là hoàn thành; trạng thái đã finalization trên task branch chưa thay thế nguồn này.

## Phụ thuộc, rủi ro và quyết định

- Phụ thuộc:
  - Đầu vào từ tuần 16 trên `main`: config đã freeze `detector-e1.v1` và `incident-e1.v1`, incident record và anomalies của validation (task-06 tuần 16), evaluation harness phát hiện (task-04 tuần 16), dataset v0 và export telemetry 10 run (tuần 15).
  - Task-01 và task-02 làm song song trước. Task-03 cần graph của task-01 và schema/harness của task-02. Task-04, task-05, task-06 cần schema của task-02.
  - Task-07 viết khi interface và tham số của task-03 đến task-06 đã rõ. Nó phải nằm trên `main` **trước mọi lần chấm RCA trên validation** (protocol mục 6.1.2: không gian ứng viên commit trước lần chạy validation đầu tiên dùng nó).
  - Task-08 cần task-01 đến task-07.
- Rủi ro:
  - **Baseline mạnh, ít chỗ cho ranker đề xuất (ghi 30/11/2026, số đo trên 4 fault run pilot, chỉ kiểm code):** `base-manual-auto` Top-1 4/4; Max anomaly, Graph-aware simple Top-1 3/4, Top-3 4/4; Earliest anomaly, ngưỡng tĩnh, SimpleRCA Top-1 3/4; BARO (chỉ metric) Top-1 1/4, Top-3 4/4. **Xác nhận trên validation (task-08):** `base-manual-auto` 4/4 ở cả 8 tổ hợp; bốn baseline dựa trên điểm bất thường và SimpleRCA 3/4; BARO 2/4. Lý do: bốn case MVP có lỗi nằm ngay ở service gốc và span lỗi/chậm của nguyên nhân nằm trong trace (protocol mục 15.1, ADR-007). Mọi baseline dựa trên điểm bất thường trượt C3 vì `ai-worker` đứng trên `ai` (owner-level đúng). Hướng cho tuần 18: ranker nhắm vào phân biệt owner (C3), telemetry suy giảm (RQ4/E3), chất lượng evidence và lời giải thích; báo cáo nguyên trạng nếu baseline ngang engine.
  - **Validation rất nhỏ cho RCA:** 4 fault run, một mỗi case; Top-1 chỉ có 5 mức (0/4 tới 4/4). Bộ case MVP có bốn root cause khác nhau (`course`, `ai`, `media`, `identity`) nên ranking hằng tốt nhất đạt 25% Top-1 và 75% Top-3 (protocol mục 18.4). Validation chỉ dùng để chọn; nhiều tổ hợp sẽ hòa và luật hòa khai báo trước quyết định.
  - **Đánh giá RCA phụ thuộc phát hiện:** chỉ incident matched mới có RCA; ở validation, 4 detector E1 đều khớp 4/4 nên chưa thấy tác động, nhưng end-to-end trên test phải dùng semantic miss (mục 18.6).
  - **Owner khác `service.name`:** bằng chứng C3 nằm ở `ai-worker` trong khi ground truth ghi `ai`, C4 ở `media-worker`/`gateway → media` trong khi ground truth ghi `media` (blueprint mục 11.3). Bảng quy về chủ sở hữu ảnh hưởng trực tiếp tới Top-1.
  - **Graph thiếu cạnh:** `scheduler → scheduler-worker` không cùng trace; cạnh xác thực tần suất thấp; trace validation `healthy-spike` là mẫu 52,5%; vòng `course → ai → course` (protocol mục 11).
  - **BARO và RCAEval:** đã xử lý ở task-06: nhóm dependency tùy chọn; RE2-TT chỉ đọc phần cần bằng HTTP Range (67 MB nén thay vì 2,8 GB); BARO một run testbed tốn RSS khoảng 2 GB (đọc cả `metrics.parquet`).
  - **Mô tả SimpleRCA chưa đối chiếu từng dòng với mã tác giả** (protocol mục 15.2.1): bản cài phải ghi chỗ khác bài gốc.
- Quyết định cần chốt: không còn mục nào trong phạm vi tuần 17.
- Quyết định đã chốt:
  - **Luật "nhánh lỗi/chậm" của `base-manual-auto`, trường `operation_log` và rủi ro baseline mạnh** (Bách giao agent quyết theo best practice, chốt ngày 30/11/2026):
    - Giữ luật đi theo nhánh lỗi/chậm (`dominant_fraction`) để "sâu nhất" của protocol mục 15.2 không dừng ở span vượt ngưỡng nông nhất; ghi ở protocol mục 15.2, không gian chọn ở task-07.
    - Giữ `operation_log` là trường thêm của `RcaIncidentResult` v0, không bump phiên bản schema; ghi ở catalogue case mục 5.2.
    - Ghi rủi ro baseline mạnh (dưới đây) làm đầu vào cho bảng task tuần 18; không đổi case hay baseline để tạo khoảng cách.
  - **Giữ tương quan incident theo thời gian** của `incident-e1.v1`; graph chỉ dùng cho RCA. Bách giao agent chọn theo best practice, chốt ngày 25/11/2026. Lý do:
    - **Cô lập đóng góp của graph cho RQ2.** Protocol mục 11 yêu cầu so sánh severity-only với graph-aware trên **cùng incident artifact**, chỉ thay phần graph. Nếu incident đã gộp theo graph thì phía "severity-only" cũng nhận incident do graph quyết định, nên không còn tách được đóng góp của graph.
    - **Campaign có đúng một fault mỗi run.** Lợi ích chính của gộp theo graph là tách các incident độc lập xảy ra cùng lúc, mà kịch bản này không có. Trên validation, mỗi fault run cho đúng một incident ở cả 4 detector (detection-validation-report-v1 mục 7).
    - **Graph thiếu cạnh có thể tách nhầm một fault.** Cạnh xác thực tần suất thấp và `scheduler → scheduler-worker` không cùng trace, nên gộp theo graph có nguy cơ tách một fault thành nhiều incident (C6: lỗi `*-identity-token` lộ muộn theo TTL).
    - **Config đã freeze sau khi chọn trên validation.** Đổi phải ra `incident-e1` phiên bản mới và chọn lại bước 2a, tốn thêm lần chấm validation mà không có bằng chứng lợi ích.

    Độ lệch so với blueprint mục 10.3 được ghi ở chính mục đó. Gộp theo graph là hướng mở rộng khi có kịch bản nhiều fault đồng thời.
  - **Giữ `detector-e1.v1`, không ra `detection-candidates.v3` cho Isolation Forest**; báo trần điểm thành giới hạn và thành một phát hiện của E1. Bách giao agent chọn theo best practice, chốt ngày 25/11/2026. Lý do (số đo trên 4 run train khỏe, cửa sổ 30 s):
    - **Ngưỡng theo service không sửa được gốc vấn đề.**
      - Điểm Isolation Forest bão hòa: điểm của `course` trên train lớn nhất là 0,746, đã gặp ở 2 cửa sổ khỏe. Trong fault C2 trên validation, `course` cũng chỉ đạt 0,746.
      - Ngưỡng nào bắt được cửa sổ fault của `course` thì cũng bắt các cửa sổ khỏe đạt cùng điểm. Phân vị 99,9% theo service của `course` bằng đúng 0,746 nên vẫn không vượt được; phân vị thấp hơn thì vượt được, nhưng cũng vượt ở các cửa sổ khỏe đạt cùng điểm.
      - Model của `scheduler` suy biến: điểm luôn 0,5 ở cả 676 cửa sổ train.
    - **Chọn lại sau khi đã xem kết quả làm tăng rủi ro khớp vào 6 run validation**, trong khi lợi ích không rõ (Isolation Forest vẫn khớp 4/4 qua `gateway` và `ai-worker`).
    - **Đây là kết quả đúng nghĩa của E1:** detector học máy dựa trên cô lập điểm bị giới hạn khi đặc trưng train gần hằng và ít dữ liệu. Báo cáo kèm bảng trần điểm theo service (tính trên train, không cần test), để người đọc biết service nào Isolation Forest không thể báo.
  - **Cách dùng BARO trên testbed** (Bách giao agent quyết theo best practice, chốt ngày 30/11/2026, task-06):
    - Thời điểm chia là `estimated_start_time` của incident; đoạn sau chỉ tới `detected_at` trừ độ trễ thu thập metric, vì baseline phân tích ở `detected_at` (protocol mục 15.4). Đoạn trước bỏ warmup và khoảng incident trước như SimpleRCA, để hai baseline của E2 cùng luật tham chiếu.
    - Ma trận giữ mọi metric testbed export (service, dependency theo bên gọi, hàng đợi theo worker) theo luật quy về service của protocol mục 15.2.1; không chọn nhóm metric theo kết quả. Hệ quả (cột hằng bị bỏ, số cột lệch, đổ lỗi cho bên gọi) ghi thành giới hạn, không chỉnh.
    - Chạy đủ 90 case RE2-TT thay vì một phần (rẻ: 67 MB nén, 19 s), nên bước 1 của E6 đã xong; phần còn lại của E6 vẫn là Target.
    - Phép kiểm RE2 đặt ở gói `evaluation` vì nó đọc đáp án của RE2; gói `rca` vẫn không đọc ground truth (test kiểm import).
  - **Tập ứng viên baseline RCA `rca-candidates.v1`** (Bách giao agent quyết theo best practice, chốt ngày 30/11/2026, task-07; protocol mục 6.1.4):
    - Detector nuôi RCA là fused của `detector-e1.v1` (cùng incident với engine, mục 15.2.1), không chọn theo kết quả phát hiện.
    - Lookback 60 s chung cho mọi baseline để chỉ phần xếp hạng khác nhau; thủ tục của `base-manual-auto`, luật P95 và từ khóa của SimpleRCA cố định thay vì chọn, vì validation chỉ 4 run.
    - 27 tổ hợp; luật hòa đưa về mặc định hoặc tổ hợp lệch ít tham số nhất. Chọn theo end-to-end (mục 18.6), không theo chi phí E4.
  - Giai đoạn tự bắt kịp: mọi task do Bách phụ trách, không collaborator; review/merge theo ngoại lệ Bách xác nhận (plan v0.4 mục 0.1, dòng "Nhân sự").
  - Không chạm split test: campaign tuần 19, RCA chính thức đo trên test ở tuần 20.
  - Proposed ranker "Hướng 1", evidence aggregation và pipeline một lệnh làm ở tuần 18; E6 (RCAEval RE2 đầy đủ) là Target, chỉ bắt đầu khi M4 đúng hạn. Tuần này đã chạy BARO trên đủ 90 case RE2-TT để kiểm adapter và tái lập số công bố (bước 1 của E6, task-06); engine trên RCAEval chưa chạy.
  - Thử nghiệm người (E7) là Target, không làm.
  - Tồn đọng mang từ tuần 16:
    - Trần điểm Isolation Forest theo service: đã chốt giữ thành giới hạn (ở trên).
    - Bộ ngưỡng tĩnh `loose` vượt triệu chứng C2/C4 với biên hẹp; delay C3 phụ thuộc lúc job AI đến (detection-validation-report-v1 mục 8.3, 9).
    - Export chờ tới `time_end` + 10 s; C2 ở cao điểm `healthy-spike` làm cạn pool `course` (từ tuần 15).
    - Chạy thử trên Windows (tuần 17–18).
    - Gate R điều kiện 5.

## Thứ tự thực hiện đề xuất

1. Task-01 và task-02 song song.
2. Task-03 khi graph và schema đã có; task-04, task-05 song song sau task-02; task-06 (cài RCAEval, kiểm RE2) chạy riêng vì nặng RAM.
3. Task-07: khai báo, merge vào `main`.
4. Task-08: chấm validation theo task-07, freeze config, báo cáo.

## Tiêu chí kết thúc tuần

- [x] Các task ưu tiên cao có trạng thái và bằng chứng được cập nhật.
- [x] Các task hoàn thành đã liên kết đến PR và bằng chứng DoD.
- [x] Mọi lần chấm RCA trên validation chạy trên commit đã có tập ứng viên RCA của task-07 và được ghi trong ledger chấm validation. Ledger `evaluations/rca-validation-v1/ledger.jsonl`; lần chấm đầu tiên 11:32 UTC ngày 30/11/2026, sau merge commit `6229cd6` của PR #121 (task-08).
- [ ] Gate R điều kiện 5 có bằng chứng của Bách (đóng ngoại lệ của tuần 13–17).
- [x] Tồn đọng và việc chuyển sang tuần 18 đã được ghi rõ:
  - Proposed ranker "Hướng 1", evidence aggregation và pipeline một lệnh (plan tuần 18). Đầu vào từ task-08: baseline mạnh trên validation (`base-manual-auto` 4/4 ở cả 8 tổ hợp); bốn baseline dựa trên điểm bất thường trượt C3 vì `ai-worker` đứng trên `ai`. Ranker nhắm vào phân biệt owner, telemetry suy giảm (RQ4/E3), chất lượng evidence và lời giải thích; báo cáo nguyên trạng nếu baseline ngang engine.
  - Config baseline RCA đã freeze `configs/rca-e2-v1.json` dùng nguyên cho bảng E2 trên test (tuần 20); không chọn lại.
  - Mang tiếp từ tuần 15–16: export chờ tới `time_end` + 10 s; C2 ở cao điểm `healthy-spike` làm cạn pool `course`; bộ ngưỡng tĩnh `loose` biên hẹp ở C2/C4; chạy thử trên Windows (tuần 18); Gate R điều kiện 5.
