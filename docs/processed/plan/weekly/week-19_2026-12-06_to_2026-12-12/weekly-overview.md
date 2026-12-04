# Tổng quan tuần 19 — Freeze protocol và campaign chính

## Thông tin tuần

| Trường | Nội dung |
| --- | --- |
| Tuần | `week-19_2026-12-06_to_2026-12-12` |
| Nguồn plan canonical | [Plan v0.4 — Tuần 19](../../plan-v0.4-24-weeks.md#tuần-19--freeze-protocol-và-campaign-chính) |
| Mục tiêu tuần | Hoàn tất phần còn thiếu của code phân tích trước freeze (harness đánh giá, soát lỗi engine ở C6); manifest test phiên bản mới (22 run, slot cao điểm `healthy-spike`, 3 run khỏe mỗi profile); freeze protocol và **đăng ký trước** giả thuyết E1–E5, cấu hình detector/RCA/baseline/E3, cách tính CI và kiểm định, commit trước run test đầu tiên; chạy campaign test; chạy pipeline trên toàn bộ run test và sanity check ground truth, chất lượng dữ liệu, leakage |
| Trạng thái tuần | Hoàn thành phần task (04/12/2026) — bảng task lập ngày 02/12/2026 (PR #134), sau khi tuần 18 xong phần task (PR #125–#132, hậu kiểm PR #133); task-01 hoàn thành (PR #135, `baa7284`); task-02 hoàn thành (PR #136, `c16a947`); task-03 hoàn thành (PR #137, `1842ea8`); task-07 (thêm ngày 02/12/2026) hoàn thành (PR #138, `7bf5194`); task-04 hoàn thành (PR #139, merge commit `599f9a0`, `frozen_at` 2026-12-02T18:12:52+07:00); task-05 hoàn thành (PR #141, `f836721`; 22/22 slot được nhận); task-06 hoàn thành (PR #142, `156a330`); Gate R điều kiện 5 vẫn mở |

> Tuần canonical là 06/12/2026–12/12/2026. Bảng được lập ngày 02/12/2026; task-01 đến task-03 được bắt đầu sớm. Hạn task là mốc dự kiến. Theo quyết định của Bách (19/11/2026), phạm vi MVP làm đầy đủ, không áp dụng phương án nén lịch của plan v0.4 mục 9 chỉ vì trễ lịch.

> **Gate R điều kiện 5 vẫn mở (02/12/2026).** Bách tự dựng stack theo README và giải thích W1–W7; Bách sẽ làm khi có thời gian (xác nhận ngày 02/12/2026). Điều kiện này kiểm chứng hiểu biết của người thực hiện, không thay đổi testbed hay pipeline, nên không chặn freeze hay campaign. Không thuộc task nào của tuần 19.

## Danh sách task

| Mã task | Task | Người phụ trách | Collaborator | Ưu tiên | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| [task-01_finish-evaluation-harness-before-freeze](task-01_finish-evaluation-harness-before-freeze.md) | Sửa tồn đọng harness (đường dẫn config tuyệt đối, nguồn trạng thái quality của `detection.json`); thêm phép so ghép cặp giữa biến thể phân tích (E3, E5) và giữa phương pháp trong cùng điều kiện, để code phân tích đủ trước freeze | Bách | Không có | Cao | Hoàn thành |
| [task-02_audit-engine-propagation-on-c6](task-02_audit-engine-propagation-on-c6.md) | Soát vì sao thành phần P của engine bằng 0 ở run demo C6 (validation P = 1): lỗi cài đặt thì sửa và chấm lại validation theo đúng `rca-candidates.v2`; đúng thiết kế thì ghi lại | Bách | Không có | Cao | Hoàn thành |
| [task-03_build-test-campaign-manifest](task-03_build-test-campaign-manifest.md) | Manifest test phiên bản mới: 2 kế hoạch `normal-mixed` thêm, 22 slot (fault lần lặp 2–5, lần lặp 5 trên cao điểm `healthy-spike`; 3 run khỏe mỗi profile), spec, `check-dataset`; chốt xử lý export trace ở cao điểm bằng một run pilot | Bách | Không có | Cao | Hoàn thành |
| [task-04_freeze-protocol-and-preregister](task-04_freeze-protocol-and-preregister.md) | Final-test freeze manifest (protocol mục 6.3) và bản đăng ký trước: giả thuyết E1–E5, config đã freeze kèm sha256, CI và kiểm định, commit phân tích; `frozen_at` trước run test đầu tiên | Bách | Không có | Cao | Hoàn thành |
| [task-05_run-test-campaign](task-05_run-test-campaign.md) | Chạy 22 run test theo manifest đã freeze, tuần tự; ledger; run hỏng chỉ thay theo protocol mục 8.6 | Bách | Không có | Cao | Hoàn thành |
| [task-06_analyze-test-runs-and-sanity-check](task-06_analyze-test-runs-and-sanity-check.md) | Chạy pipeline đã freeze (engine và mọi baseline) trên toàn bộ run test, sinh evaluation artifact phát hiện và RCA trên artifact đầy đủ; sanity check ground truth, chất lượng, leakage | Bách | Không có | Cao | Hoàn thành |
| [task-07_add-runner-trace-export-recheck](task-07_add-runner-trace-export-recheck.md) | Runner tự kiểm trace ngay sau export, export lại một lần khi lỗi export có hệ thống, chọn bản theo luật khai báo trước; thêm ngày 02/12/2026, làm trước task-04 | Bách | Không có | Cao | Hoàn thành |

> Khi đọc tiến độ project-wide, chỉ coi hàng có trạng thái `Hoàn thành` trên nhánh canonical là hoàn thành; trạng thái đã finalization trên task branch chưa thay thế nguồn này.

## Phụ thuộc, rủi ro và quyết định

- Phụ thuộc:
  - Đầu vào từ tuần 15–18 trên `main`:
    - config đã freeze `detector-e1.v1`, `incident-e1.v1`, `rca-e2.v1`, `rca-engine.v1` (`configs/rca-engine-v1.json`), `degradation.v1`;
    - harness phát hiện và RCA (`detection-evaluation.v1`, `rca-evaluation.v1`, `stats.py` có bootstrap, McNemar exact, Holm);
    - pipeline `aiops-training analyze`, runner thí nghiệm, `dataset-v0.json`, kế hoạch phiên theo split;
    - kết quả kiểm chứng độ thực v2 (workload-realism-report-v1 mục 11–12).
  - Task-01, task-02, task-03 độc lập, làm song song (task-03 có một run pilot khoảng 1,3 giờ máy; không chạy cùng lúc với lệnh nặng khác).
  - Task-04 cần task-01, task-02, task-03, task-07 đã merge: commit phân tích và mọi config phải ở dạng cuối trước `frozen_at`.
  - Task-05 cần task-04 đã merge (`frozen_at` trước run test đầu tiên).
  - Task-06 cần task-05; có thể bắt đầu trên các run đã xong trong lúc campaign chạy, miễn mỗi lúc một lệnh nặng.
- Rủi ro:
  - **Export trace ở cao điểm `healthy-spike`:** run pilot `c2-spike` (tuần 15, ngân sách 20.000) bỏ 14.828/34.828 trace ứng viên vì ngân sách, độ phủ ứng viên 0,687, 291 lần chạm giới hạn kết quả tìm kiếm của Tempo. Ngân sách nay là 60.000 (`ebbae7f`), nên chỗ nghẽn còn lại có thể là giới hạn tìm kiếm. Protocol mục 6.1.1 bảng F chỉ nhận fault run có độ phủ ≥ 0,98 và `dropped_by_budget` = 0; 4 slot fault lần lặp 5 đều ở cao điểm. Task-03 đo bằng một run pilot và chốt theo luật ghi trong card (giữ, sửa export, hoặc đổi luật và chấp nhận mẫu còn 12 fault run).
  - **Sửa engine sau khi đã xem demo:** task-02 chỉ sửa khi có lỗi cài đặt rõ (code làm khác blueprint/contract), không đổi công thức, trọng số hay luật; mọi sửa phải chấm lại validation với đúng tập ứng viên đã khai báo và ghi lại.
  - **Campaign dài:** 22 run khoảng 29 giờ máy, chạy tuần tự; telemetry chỉ giữ 24 giờ trên stack, mỗi run export ngay trong runner. Mất điện hoặc hết RAM giữa chừng làm hỏng run: run hỏng giữ nguyên trong ledger, thay theo mục 8.6 cùng seed.
  - **Tune trên test:** sau `frozen_at` không đổi threshold, weight, feature, candidate set, window, luật baseline hay tỉ lệ E3 (protocol mục 6.4); chỉ sửa bug cài đặt rõ ràng, bump version và chạy lại toàn bộ phần bị ảnh hưởng.
  - **RAM:** campaign chiếm máy nhiều giờ; mọi lệnh nặng khác chờ giữa hai run hoặc sau campaign (`free -h` trước khi chạy).
- Quyết định cần chốt: không còn mục nào trong phạm vi tuần 19 ngoài các mục giao cho task (xử lý trace ở cao điểm: task-03; nội dung giả thuyết: task-04).
- Quyết định đã chốt (Bách giao agent quyết theo best practice, chốt ngày 02/12/2026):
  - **Luận điểm chính của đồ án và giả thuyết E3 trong bản đăng ký trước.** Bách muốn chứng minh pipeline hơn việc người tự kiểm và truy vết thủ công. Với telemetry đầy đủ, validation và demo cho thấy `base-manual-auto` (mô phỏng SRE làm đúng quy trình) đúng 4/4 chỉ với 3–5 artifact, vì trace nối xuyên RabbitMQ (protocol mục 15.1). Vì vậy:
    - vế "ngang quy trình thủ công khi đủ telemetry" kiểm bằng E2;
    - vế "vượt quy trình thủ công khi quan sát thiếu" là **giả thuyết E3 đăng ký trước**: ở `rq4-trace-keep10` và `rq4-drop-t`, Top-1 end-to-end của engine cao hơn `base-manual-auto` (McNemar exact, Holm), kèm bootstrap CI của chênh lệch MRR; thắng hay thua đều báo cáo;
    - vế "tiết kiệm thời gian" báo bằng E4 (số artifact) và mô tả định tính: pipeline tự động, phần phân tích khoảng 1 phút sau khi có telemetry (export từ backend mất thêm 11–15 phút ở demo, pilot report mục 2); không tuyên bố "nhanh hơn người X lần".
    - E3 kiểm McNemar exact hai phía, họ Holm m = 2 (hai điều kiện); với 16 fault run lực kiểm định thấp, không đạt ý nghĩa thì báo mô tả.
  - **E7 giữ ngoài kế hoạch.** Bách xác nhận ngày 02/12/2026 chưa tìm được người tham gia hợp lệ (người không biết testbed). Freeze manifest ghi "không áp dụng" như protocol mục 6.3. Muốn khôi phục phải có người hợp lệ và ghi quyết định mới **trước** `frozen_at`; sau freeze thì không thêm.
  - **Code phân tích đủ trước freeze.** Freeze manifest ghim commit phân tích; phép so ghép cặp của E3/E5 (tuần 20) cài ở task-01 và kiểm trên artifact dựng tay và run pilot (không chạy trên biến thể suy giảm của validation trước khi đăng ký), để giả thuyết E3 có công thức cụ thể khi đăng ký và tuần 20 chỉ chạy lệnh, không viết code chấm mới.
  - **Không thêm case hay biến thể case (Target)** trong tuần 19: cần injector, pilot và validation mới trước freeze; giữ 4 case MVP.
  - **Runner tự kiểm trace sau export (task-07, thêm ngày 02/12/2026).** Task-03 sửa export trace thành v2 nhưng bằng chứng lấy từ export chạy 1,5 giờ sau run; campaign chạy liền 22 run nên run sau reset stack trước khi kịp export lại. Bách chọn sửa runner trước freeze: export đầu có vấn đề trace do lỗi export có hệ thống thì runner chờ, export lại một lần, chọn bản theo luật khai báo trước (chỉ dựa trên thống kê export). Là thay đổi code nên làm trước task-04.
  - **Không chỉnh engine theo kết quả demo hay test.** Điểm yếu đã biết (C3 chỉ có một tín hiệu quy về `ai`; C6 P = 0) báo cáo nguyên trạng; riêng C6 P = 0 được soát xem có phải lỗi cài đặt (task-02).
  - Giai đoạn tự bắt kịp: mọi task do Bách phụ trách, không collaborator; review bằng agent riêng, merge theo ngoại lệ Bách xác nhận (plan v0.4 mục 0.1, dòng "Nhân sự").
  - Tồn đọng mang từ tuần 15–18:
    - Export chờ tới `time_end` + 10 s; export ngay sau run chạm giới hạn tìm kiếm của Tempo (pilot report mục 5).
    - Bộ ngưỡng tĩnh `loose` biên hẹp ở C2/C4; delay C3 phụ thuộc lúc job AI đến.
    - Chạy thử trên Windows: dời sau campaign (máy bận campaign).
    - Gate R điều kiện 5 (Bách).

## Thứ tự thực hiện đề xuất

1. Task-01, task-02 song song; task-03 chạy run pilot cao điểm khi RAM rảnh.
2. Task-07 (runner tự kiểm trace sau export) rồi task-04 khi task-01, task-02, task-03, task-07 đã merge: commit bản freeze và đăng ký trước, merge vào `main`.
3. Task-05: chạy campaign 22 run.
4. Task-06: chạy pipeline và sanity check trên từng run khi run xong, tổng hợp khi đủ 22 run.

## Tiêu chí kết thúc tuần

- [x] Các task ưu tiên cao có trạng thái và bằng chứng được cập nhật.
- [x] Các task hoàn thành đã liên kết đến PR và bằng chứng DoD.
- [x] `frozen_at` (merge commit của PR freeze) có trước `run.started` của run test đầu tiên trong ledger; script sha256 của freeze manifest khớp `main`. `frozen_at` 2026-12-02T11:12:52Z (`599f9a0`); run test đầu tiên `run.started` 11:42:34Z; mọi run test có `code_commit` = `599f9a0`, `code_dirty` = false; `freeze.mjs check --allow-test-runs` không lỗi trên `main` sau task-06, cả với bản `freeze.mjs` của commit freeze ([dataset-v1](../../../architecture/dataset-v1.md) mục 6.4, [sanity check](../../../architecture/final-test-sanity-check-v1.md) mục 2).
- [x] Đủ 22 slot test có run đạt gate, hoặc slot thiếu được ghi lý do theo protocol mục 8.6. 22/22 slot, một run bị ngắt được thay theo 8.6 cùng seed (task-05, dataset-v1 mục 6.2).
- [x] Pipeline đã chạy trên mọi run giữ slot, có evaluation artifact phát hiện và RCA trên artifact đầy đủ và báo cáo sanity check. `final-analysis.sh` chạy trọn trên checkout freeze (118/118 `analyze`, tập run RCA 16 fault run, E1–E5 `--final-test`); [sanity check](../../../architecture/final-test-sanity-check-v1.md) đạt ground truth, chất lượng, pipeline, leakage, khung artifact; độ thực v2 21/22 (task-06).
- [ ] Gate R điều kiện 5 có bằng chứng của Bách (đóng ngoại lệ từ tuần 13). Không thuộc task nào; chưa có, chuyển tuần 20.
- [x] Tồn đọng và việc chuyển sang tuần 20 (RQ1–RQ6, E1–E5, E8) đã được ghi rõ:
  - **Kết quả E1–E5:** evaluation artifact đã sinh và kiểm khung ở `training/evaluations/final-test-v1/` (task-06) nhưng chưa đọc. Tuần 20 đọc và viết bảng theo đúng luật báo cáo của bản đăng ký (mục 1.3, 2, 6), không chạy lại thủ tục, không viết code chấm mới. Case study C6 (E8) dùng run chọn trước `test-c6-normal-mixed-r2`. Prediction đầy đủ ở `~/DATN/final-analysis-v1/work` (ngoài Git; sha256 ở `final-test-v1/pipeline/predictions-sha256.json`).
  - **Thời gian chạy (RQ5/E4):** thời gian trong artifact đo lúc máy bận (có hai lần chạy chồng việc ở task-06), không dùng; benchmark runtime chạy lại trên máy rảnh.
  - **Ngày log trùng dữ liệu đã xem hoặc dữ liệu phát triển** ([sanity check](../../../architecture/final-test-sanity-check-v1.md) mục 6, hậu kiểm 04/12):
    - kế hoạch test nhóm 1 chung ngày 30, 43 với `moodle-normal-mixed-k4-v1` (đã chấm độ thực ở `r2`, và là nền tải của run pilot phát triển engine, chạy thử E3, demo M4);
    - spike test chung ngày 40 với `moodle-healthy-spike-k4-v1`.
    - Detector và baseline không fit trên ngày test, nhưng nền tải của 13 run nhóm 1 trùng một phần dữ liệu phát triển; mức ảnh hưởng chưa đo. Phần nhóm 1 chưa có trong 15 điểm công bố trước (ngày 40 có ở điểm 10, góc export). Tuần 20 phải nêu khi viết kết quả độ thực và E2–E5.
  - **Từ task-05:** cơ chế khiến Tempo nhận lát cuối với `start` = `end` chưa kiểm; cải tiến export (ghi nội dung phản hồi lỗi, không gửi lát sau lúc bắt đầu truy vấn) để sau nghiên cứu. Tiêu chí khỏe phần bộ nhớ không chấm được; campaign sau phải chạy kèm `sample-docker-stats.mjs`.
  - **Vận hành:** việc dài chạy bằng `systemd-run --user`; không chạy hai lệnh nặng cùng lúc, kiểm tiến trình cũ đã dừng trước khi chạy lại (task-06 mục 1).
  - Mang tiếp từ tuần 15–18: export chờ tới `time_end` + 10 s; bộ ngưỡng tĩnh `loose` biên hẹp ở C2/C4; chạy thử trên Windows (dời sau campaign, nay máy đã rảnh); Gate R điều kiện 5.
