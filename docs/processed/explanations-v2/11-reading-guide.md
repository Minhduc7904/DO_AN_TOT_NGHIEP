# Lộ trình đọc tài liệu gốc (bản v2)

> **File này giải thích gì:** `docs/processed/` có rất nhiều tài liệu, trong đó nhiều bản đã cũ. File này chỉ ra bản nào **còn hiệu lực**, đọc theo thứ tự nào, và khi hai tài liệu nói khác nhau thì tin bản nào.
>
> **Nguồn gốc (canonical):** [`../../../README.md`](../../../README.md) (bảng "Tài liệu canonical"), [`../../../AGENTS.md`](../../../AGENTS.md), [`../plan/plan-v0.4-24-weeks.md`](../plan/plan-v0.4-24-weeks.md) (mục 10), [`../adr/adr-006-trim-project-scope-v1.md`](../adr/adr-006-trim-project-scope-v1.md), [`../architecture/system-overview-v1.md`](../architecture/system-overview-v1.md) (mục 9: chỗ tài liệu khác code).
>
> **Trạng thái:** viết 17/11/2026, cập nhật 03/12/2026 (tài liệu tuần 14–19). **Soát lại 28/12/2026** theo file có thật trên `main` tại `1385e19`: thêm tài liệu tuần 20–23, sửa thứ tự ưu tiên và lộ trình đọc.

---

## Đọc nhanh: cần gì thì mở gì

| Bạn cần | Mở trước | Rồi mở |
| --- | --- | --- |
| Con số kết quả để đưa vào báo cáo hoặc slide | [findings](../architecture/final-test-findings-v1.md) mục 0 và 2 | gói [`final-results-v1`](../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md) |
| Hiểu hệ thống hiện tại gồm những gì | [system-overview-v1](../architecture/system-overview-v1.md) | code mà nó dẫn tới |
| Biết điều gì đã hứa trước khi xem kết quả | [bản đăng ký trước](../architecture/final-test-preregistration-v1.md) | [freeze manifest](../../../aiops-platform/experiments/freeze/README.md) |
| Dựng lại hệ thống, kiểm lại kết quả | [runbook tái lập](../guides/reproducibility-runbook-v1.md) | [`06-stack-and-workflows-guide.md`](06-stack-and-workflows-guide.md) |
| Trình bày trước hội đồng | [kịch bản demo](../guides/demo-script-v1.md) | [`research-defense/`](research-defense/README.md) |
| Viết báo cáo | [đề cương](../plan/thesis-outline-v1.md) | [`docs/thesis/`](../../thesis/README.md) |
| Biết phải làm gì tiếp, ai làm | [tổng quan tuần 23](../plan/weekly/week-23_2027-01-03_to_2027-01-09/weekly-overview.md) | [plan v0.4](../plan/plan-v0.4-24-weeks.md) |

## 1. Quy tắc ưu tiên khi tài liệu mâu thuẫn

Nhiều tài liệu bị "cũ một nửa": đầu file có dòng cập nhật, nhưng đoạn chi tiết bên dưới chưa sửa. Vì vậy cần một thứ tự tin cậy cố định. Từ cao xuống thấp:

1. **Code trên `main` và artifact thật** (kết quả test, dữ liệu run, gói kết quả). Đây là sự thật về việc hệ thống *đang làm gì* và *đã đo được gì*.
2. **Bản đăng ký trước và freeze manifest** (02/12/2026). Bản đăng ký ghi cách chấm final test, viết trước khi có kết quả. Freeze manifest ghi mã băm của từng file cấu hình lúc đó. Cả hai đã khóa, không sửa nữa.
3. **ADR-007 và ADR-006** (17/11/2026). ADR là bản ghi một quyết định kiến trúc và lý do. Hai bản này mới nhất: workload bán thực cùng bộ bằng chứng E1–E8, và việc thu gọn phạm vi.
4. **Plan v0.4**: ai làm gì, khi nào.
5. **ADR-001 đến ADR-005**: các quyết định dựng testbed v2.
6. **Tài liệu kiến trúc và định hướng** bản còn hiệu lực: chi tiết thiết kế.
7. **Ghi chú giải thích** (folder này và folder cũ): chỉ để hiểu, không phải nguồn.

Ví dụ: README của Compose ghi Tempo giới hạn 512 MiB, file compose ghi 1536 MiB. Tin file compose, vì đó là thứ thật sự chạy (bậc 1 thắng bậc 6).

Hai mẹo khi mở một tài liệu:

- Đầu file có dòng **"Cập nhật 17/11/2026 (ADR-006)"** hoặc **(ADR-007)** nghĩa là đoạn nào bên dưới trái với ADR đó thì theo ADR.
- Hai tài liệu khác nhau về **con số kết quả** thì chỉ tin gói `final-results-v1`. Mọi bảng trong báo cáo đều sinh hoặc trích từ gói này, và có lệnh kiểm.

## 2. Bảng tài liệu còn hiệu lực

### 2.1. Nhóm "vì sao, làm gì"

| Tài liệu | Nói gì | Nên đọc khi |
| --- | --- | --- |
| [`../description/Mo_ta_de_tai_DATN_260811_125322_day_du.md`](../description/Mo_ta_de_tai_DATN_260811_125322_day_du.md) | Mô tả đề tài đã đăng ký với khoa | Trước khi bảo vệ: để nói đúng tên và mục tiêu |
| [`../direction/khung-dinh-huong-tong-the-lms-microservice-ai-rca-v1.md`](../direction/khung-dinh-huong-tong-the-lms-microservice-ai-rca-v1.md) | Định hướng tổng thể: vì sao, làm gì, câu hỏi nghiên cứu | Muốn nhìn toàn cảnh học thuật |
| [`../direction/project-scope-v2.md`](../direction/project-scope-v2.md) | Phạm vi: MVP / Target / Stretch / ngoài phạm vi | Cần biết một hạng mục có bắt buộc không |
| [`../direction/research-questions-and-metrics-v2.md`](../direction/research-questions-and-metrics-v2.md) | RQ1–RQ6 và cách đo | Chuẩn bị phần đánh giá |
| [`../adr/adr-006-trim-project-scope-v1.md`](../adr/adr-006-trim-project-scope-v1.md) | Thu gọn phạm vi, đóng băng LMS, 4 case MVP, mỗi case 5 lần lặp (`R = 5`) | **Bắt buộc**, ngắn |
| [`../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md`](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md) | Workload bán thực (mức 2+ phát lại phiên Moodle thật), bộ bằng chứng E1–E8, đăng ký trước | **Bắt buộc** trước phần thực nghiệm |
| [`../direction/realism-and-ai-contribution-strategy-v1.md`](../direction/realism-and-ai-contribution-strategy-v1.md) | Phân tích gốc kèm tra cứu cho ADR-007 | Muốn biết vì sao chọn như vậy |

### 2.2. Nhóm "khi nào, ai làm"

| Tài liệu | Nói gì |
| --- | --- |
| [`../plan/plan-v0.4-24-weeks.md`](../plan/plan-v0.4-24-weeks.md) | **Kế hoạch hiện hành**: 24 tuần, Gate R, mốc M3–M6. Khác v0.3 ở tuần 13–21 (mục 0.1) |
| [`../plan/weekly/`](../plan/weekly/) tuần 13–23 | Tổng quan và card từng tuần: trạng thái task, quyết định đã chốt, bằng chứng. Tuần 23 là tuần đang mở |
| [`../plan/refactor/refactor-board-v1.md`](../plan/refactor/refactor-board-v1.md) | Nhật ký chi tiết các task tái cấu trúc R-01 → R-18 (đã đóng) |
| [`../plan/implementation-backlog-v1.md`](../plan/implementation-backlog-v1.md) | Chỉ còn dùng phần phân vai A = Đức, B = Bách; phần việc từ tuần 11 đã bị thay |

### 2.3. Nhóm testbed (backend)

| Tài liệu | Nói gì |
| --- | --- |
| [`../architecture/system-overview-v1.md`](../architecture/system-overview-v1.md) | **Điểm vào mới nhất** (08/12/2026): cả hệ thống như lúc chạy final test, dẫn tới code từng phần; mục 9 liệt kê 18 chỗ tài liệu cũ khác code |
| [`../architecture/backend-microservice-testbed-blueprint-v2.md`](../architecture/backend-microservice-testbed-blueprint-v2.md) | Blueprint backend: phạm vi, topology, yêu cầu workload/fault/observability, kiến trúc code |
| [`../architecture/service-catalogue-and-topology-v2.md`](../architecture/service-catalogue-and-topology-v2.md) | Danh mục 11 runtime, đồ thị phụ thuộc, cạnh `e01–e29`, candidate set, W1–W7 |
| [`../architecture/http-and-event-contracts-v2.md`](../architecture/http-and-event-contracts-v2.md) | Mọi API và command (rất dài, dùng để tra) |
| [`../architecture/dependency-resilience-policy-v2.md`](../architecture/dependency-resilience-policy-v2.md) | Timeout, circuit breaker, retry, token, cách quy đổi lỗi, dependency identity |
| [`../architecture/data-ownership-and-fault-matrix-v2.md`](../architecture/data-ownership-and-fault-matrix-v2.md) | Dữ liệu thuộc ai, ma trận lỗi FA–FH |
| [`../adr/`](../adr/) ADR-001 → ADR-005 | Các quyết định của đợt tái cấu trúc |

### 2.4. Nhóm AI/RCA và đánh giá

Tài liệu thiết kế, đọc để biết "vì sao làm như vậy":

| Tài liệu | Nói gì |
| --- | --- |
| [`../architecture/analysis-anomaly-rca-blueprint-v1.md`](../architecture/analysis-anomaly-rca-blueprint-v1.md) | Blueprint AI/RCA: dữ liệu, feature, detector, incident, graph, xếp hạng, bằng chứng. Rất dài (khoảng 145 KB), dùng để tra |
| [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md) | Quy chế "thi": chia dữ liệu, chống lộ đề, chấm điểm. Rất dài (khoảng 240 KB), dùng để tra |
| [`../architecture/telemetry-and-ground-truth-schema-v1.md`](../architecture/telemetry-and-ground-truth-schema-v1.md) | Telemetry và phiếu đáp án `RunGroundTruth` phải có những trường nào |
| [`../architecture/telemetry-data-dictionary-v2.md`](../architecture/telemetry-data-dictionary-v2.md) | Tên cột, kiểu, đơn vị thật của file export; báo cáo chất lượng dữ liệu |
| [`../architecture/complex-case-catalogue-and-rca-result-v0.md`](../architecture/complex-case-catalogue-and-rca-result-v0.md) | Tín hiệu có thật của testbed, case C1–C7, schema kết quả RCA |
| [`../architecture/workload-design-v1.md`](../architecture/workload-design-v1.md) | Thiết kế workload mức 1, 2, 2+ và 3 |
| [`../plan/literature-matrix-v1.md`](../plan/literature-matrix-v1.md) | **Danh mục tài liệu tham khảo** (khóa `[L-…]`, trích dẫn, URL, giấy phép); [v0](../plan/literature-matrix-v0.md) giữ phân tích chi tiết L1–L12 |
| [`research-defense/`](research-defense/README.md) | Giải thích dễ hiểu phần nghiên cứu cho phản biện, kèm PDF |

Báo cáo đo được trong lúc phát triển (tuần 14–19), theo thứ tự thời gian:

| Tài liệu | Nói gì | Tuần |
| --- | --- | --- |
| [`workload-realism-report-v1.md`](../architecture/workload-realism-report-v1.md), [`workload-realism-criteria-v2.md`](../architecture/workload-realism-criteria-v2.md) | Workload giống log thật tới mức nào; tiêu chí v2 đăng ký trước | 14–15 |
| [`fault-pilot-report-v1.md`](../architecture/fault-pilot-report-v1.md) | Pilot 4 case MVP: cường độ lỗi đã chốt, triệu chứng và độ trễ đo thật | 15 |
| [`dataset-v0.md`](../architecture/dataset-v0.md) | Các run train và validation, luật chia ngày log | 15 |
| [`detection-validation-report-v1.md`](../architecture/detection-validation-report-v1.md) | Chọn detector và luật incident trên validation | 16 |
| [`rca-baseline-validation-report-v1.md`](../architecture/rca-baseline-validation-report-v1.md) | Chọn cấu hình 7 baseline RCA trên validation | 17 |
| [`rca-engine-validation-report-v1.md`](../architecture/rca-engine-validation-report-v1.md) | Chọn cấu hình engine trên validation | 18 |
| [`rca-mvp-pilot-report-v1.md`](../architecture/rca-mvp-pilot-report-v1.md) | Demo Gate M4 trên 4 run mới từ môi trường sạch | 18 |
| [`dataset-v1.md`](../architecture/dataset-v1.md) | Bộ đề final test 22 run | 19 |

Số trong nhóm báo cáo này là số **validation hoặc pilot**, dùng để chọn cấu hình. Khi nói về kết quả của đồ án, dùng số ở mục 2.6.

### 2.5. Nhóm hướng dẫn vận hành

| Tài liệu | Nói gì |
| --- | --- |
| [`../guides/reproducibility-runbook-v1.md`](../guides/reproducibility-runbook-v1.md) | **Tái lập** ba mức: kiểm lại kết quả, dựng hệ thống và chạy một run, chạy lại phân tích |
| [`../guides/demo-script-v1.md`](../guides/demo-script-v1.md) | Kịch bản demo 13 phút: C6 chính, C2 dự phòng, giới hạn phải nói ra |
| [`../guides/m4-clean-environment-checklist-v1.md`](../guides/m4-clean-environment-checklist-v1.md) | Hồ sơ lần dựng sạch cho Gate M4 (01/12/2026); làm việc mới thì dùng runbook |
| [`../../../docker-compose/README.md`](../../../docker-compose/README.md) | Dựng stack, reset/seed, regression, smoke observability |
| [`../../../lms/README.md`](../../../lms/README.md) | Toolchain (Node, pnpm), lệnh test |
| [`../../../aiops-platform/observability/README.md`](../../../aiops-platform/observability/README.md) | Bộ quan sát: cổng, mật khẩu Grafana, metric hàng đợi |
| [`../../../lms/packages/observability/README.md`](../../../lms/packages/observability/README.md) | Metric, nhãn, định dạng log của LMS |
| [`../guides/seed-data-guide.md`](../guides/seed-data-guide.md) | Nạp dữ liệu mẫu số lượng lớn |
| [`../../../postman/README.md`](../../../postman/README.md) | Bộ request Postman/newman |
| README của [`experiments/`](../../../aiops-platform/experiments/README.md), [`faults/`](../../../aiops-platform/faults/README.md), [`load/`](../../../aiops-platform/load/README.md), [`training/`](../../../aiops-platform/training/README.md) | Cách chạy runner, lớp gây lỗi, workload, pipeline phân tích |

### 2.6. Nhóm final test: kết quả đã đóng băng (tuần 19–21)

Đây là nhóm quan trọng nhất khi bảo vệ. Nếu chỉ đọc được một file, đọc findings.

| Tài liệu | Nói gì |
| --- | --- |
| [`final-test-findings-v1.md`](../architecture/final-test-findings-v1.md) | **Bản tổng hợp**: kết quả E1–E5, trả lời RQ1–RQ6, 36 giới hạn, 15 sai lệch, Gate M5. Mục 0 là bản đọc nhanh |
| [`final-test-preregistration-v1.md`](../architecture/final-test-preregistration-v1.md) | **Bản đăng ký trước** (đã khóa): giả thuyết, phép kiểm, tiêu chí, 15 điều công bố trước |
| [`final-test-sanity-check-v1.md`](../architecture/final-test-sanity-check-v1.md) | Soát dữ liệu trước khi xem kết quả: đủ run, chất lượng, đáp án, lộ đề |
| [`final-test-detection-report-v1.md`](../architecture/final-test-detection-report-v1.md) | E1: phát hiện bất thường; độ thực của workload test |
| [`final-test-rca-report-v1.md`](../architecture/final-test-rca-report-v1.md) | E2: bảng chính RCA; E4: chi phí chẩn đoán |
| [`final-test-robustness-ablation-report-v1.md`](../architecture/final-test-robustness-ablation-report-v1.md) | E3: khi thiếu dữ liệu quan sát; E5: bỏ từng phần của engine |
| [`final-test-runtime-report-v1.md`](../architecture/final-test-runtime-report-v1.md) | Thời gian chạy, tài nguyên, RQ5 |
| [`final-test-case-study-c6-v1.md`](../architecture/final-test-case-study-c6-v1.md) | E8: đi chi tiết một run C6 |
| [`final-test-error-analysis-c3-v1.md`](../architecture/final-test-error-analysis-c3-v1.md), [`final-test-error-analysis-c2-c4-c6-v1.md`](../architecture/final-test-error-analysis-c2-c4-c6-v1.md) | "Chữa bài": vì sao đúng, vì sao trượt. Chỉ là phân tích khám phá |
| [Gói `final-results-v1`](../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md) | **Nguồn duy nhất** của số liệu, bảng, hình trong báo cáo; có mã băm từng file và lệnh kiểm |
| [`experiments/freeze/`](../../../aiops-platform/experiments/freeze/README.md) | Freeze manifest máy đọc, script kiểm, thủ tục phân tích |

Code và cấu hình đã đóng băng từ 02/12/2026: sau mốc đó chỉ `docs/` và vài đường dẫn chứa kết quả được đổi. Gói kết quả đóng băng ở tuần 21: muốn đổi thì phải ra `final-results-v2` kèm lý do, không sửa đè.

### 2.7. Nhóm bàn giao và báo cáo đồ án (tuần 22–23)

| Tài liệu | Nói gì |
| --- | --- |
| [`system-release-baseline-v1.md`](../architecture/system-release-baseline-v1.md) | Mốc phát hành: phiên bản image, công cụ, file nằm ngoài Git, luật sửa sau mốc |
| [`thesis-outline-v1.md`](../plan/thesis-outline-v1.md) | Đề cương từng chương, mỗi mục ghi nguồn; mục 5 là bảng số liệu dùng trong văn bản |
| [`docs/thesis/`](../../thesis/README.md) | Nguồn LaTeX của báo cáo. Có khung, 61 bảng, 9 hình và macro số liệu sinh từ gói; **các chương chưa viết** (tới 09/12/2026) |
| [Tổng quan tuần 23](../plan/weekly/week-23_2027-01-03_to_2027-01-09/weekly-overview.md) | 10 task còn lại: viết chương, slide, tập demo, Gate M6 |

Báo cáo không gõ số bằng tay. Số trong văn bản lấy từ `docs/thesis/generated/numbers.tex`, và `docs/thesis/tools/thesis_sources.py check` báo lỗi khi gặp số gõ tay.

## 3. Thứ tự đọc đề xuất cho Bách

Mỗi bước: đọc **ghi chú giải thích** (folder này) trước cho dễ hiểu, rồi mới mở **tài liệu gốc** khi cần chi tiết hoặc con số chính xác.

**Lộ trình ngắn, khi sắp bảo vệ:** [`01`](01-project-overview.md) → [`20`](20-week-20-final-test-results.md) → [`21`](21-week-21-error-analysis-and-freeze.md) → findings mục 0–3 và 6 → [`research-defense/04`](research-defense/04-defense-qa.md) → kịch bản demo. Gặp từ lạ thì tra [`02`](02-basic-concepts.md); thống kê ở Nhóm 8 của file đó.

**Lộ trình đầy đủ:**

| Bước | Ghi chú giải thích | Tài liệu gốc tương ứng | Mục tiêu |
| --- | --- | --- | --- |
| 1 | [`01-project-overview.md`](01-project-overview.md) | ADR-006, ADR-007, plan v0.4 mục 0 và 4 | Biết đề tài đang ở đâu |
| 2 | [`02-basic-concepts.md`](02-basic-concepts.md) | (không cần) | Nắm từ vựng |
| 3 | [`03-refactor-v1-to-v2.md`](03-refactor-v1-to-v2.md) | ADR-001 → ADR-005, refactor board | Hiểu testbed đã đổi gì |
| 4 | [`04-testbed-architecture.md`](04-testbed-architecture.md) | system-overview-v1 mục 2, blueprint v2, catalogue v2 | Hiểu testbed hiện hành |
| 5 | [`05-observability.md`](05-observability.md) | `lms/packages/observability/README.md` | Biết dữ liệu nào có, dữ liệu nào thiếu |
| 6 | [`06-stack-and-workflows-guide.md`](06-stack-and-workflows-guide.md) | `docker-compose/README.md`, runbook | **Tự dựng stack, tự giải thích W1–W7 (Gate R, điều kiện 5, vẫn mở)** |
| 7 | [`07-experiment-concepts.md`](07-experiment-concepts.md) | telemetry schema v1, evaluation protocol v1 | Hiểu "kỳ thi" của engine |
| 8 | [`09-cases-and-workload.md`](09-cases-and-workload.md) | catalogue case, ADR-007 | Các case và workload theo thiết kế |
| 9 | [`08-ai-rca-design.md`](08-ai-rca-design.md) | analysis blueprint v1, research questions v2 | Engine theo thiết kế |
| 10 | [`12-week-13-15-semi-real-workload.md`](12-week-13-15-semi-real-workload.md) | workload-design-v1, workload-realism-report-v1, criteria v2 | Workload bán thực đã làm |
| 11 | [`13-week-14-15-faults-runner-pilot-dataset.md`](13-week-14-15-faults-runner-pilot-dataset.md) | fault-pilot-report-v1, dataset-v0, protocol mục 6.1 | Lỗi, runner, pilot, dataset |
| 12 | [`14-week-16-anomaly-detection.md`](14-week-16-anomaly-detection.md) | detection-validation-report-v1 | Phát hiện bất thường |
| 13 | [`15-week-17-graph-and-rca-baselines.md`](15-week-17-graph-and-rca-baselines.md) | rca-baseline-validation-report-v1 | Graph và baseline |
| 14 | [`16-week-18-rca-engine-and-m4.md`](16-week-18-rca-engine-and-m4.md) | rca-engine-validation-report-v1, rca-mvp-pilot-report-v1 | Engine và M4 |
| 15 | [`17-week-19-freeze-and-preregistration.md`](17-week-19-freeze-and-preregistration.md) | final-test-preregistration-v1, dataset-v1, freeze manifest | Niêm phong, đăng ký trước |
| 16 | [`19-week-19-test-campaign-and-analysis.md`](19-week-19-test-campaign-and-analysis.md) | final-test-sanity-check-v1 | Chạy 22 run test và soát dữ liệu |
| 17 | [`20-week-20-final-test-results.md`](20-week-20-final-test-results.md) | 5 báo cáo tuần 20 (mục 2.6) | **Kết quả thi thật** |
| 18 | [`21-week-21-error-analysis-and-freeze.md`](21-week-21-error-analysis-and-freeze.md) | 2 báo cáo error analysis, findings, results-freeze | Vì sao đúng, vì sao trượt, giới hạn |
| 19 | [`22-week-22-release-and-thesis-preparation.md`](22-week-22-release-and-thesis-preparation.md) | release baseline, runbook, demo script, system-overview, đề cương | Bàn giao và chuẩn bị báo cáo |
| 20 | [`18-progress-summary-to-week-19.md`](18-progress-summary-to-week-19.md) | các tổng quan tuần 13–22 | Tổng kết tiến độ |
| — | [`10-naming-cheatsheet.md`](10-naming-cheatsheet.md) | | Tra tên khi đọc trace/metric |

Hai chỗ thứ tự không theo số file. Bước 8 (file 09) đứng trước bước 9 (file 08), vì phải biết case nào thì mới hiểu engine cần làm gì. File 18 đứng cuối, vì nó tổng kết cả tuần 13–22 dù tên file ghi tuần 19.

## 4. Những tài liệu không cần đọc (đã cũ)

| Tài liệu | Vì sao bỏ qua |
| --- | --- |
| `../architecture/backend_microservice_testbed_blueprint.md` (tên có dấu gạch dưới) | Blueprint testbed **v1**, thay bằng `backend-microservice-testbed-blueprint-v2.md` |
| `../architecture/analysis-anomaly-rca-blueprint.md` (không có `-v1`) | Blueprint AI **v0**, thay bằng bản `-v1` |
| `../architecture/` bản `-v1` đã có `-v2`: `http-and-event-contracts`, `service-catalogue-and-topology`, `dependency-resilience-policy`, `data-ownership-and-fault-matrix` | Bản trước refactor |
| `../architecture/evaluation-protocol-v0.md`, `telemetry-and-ground-truth-schema-v0.md` | Thay bằng bản `-v1` |
| `../direction/project-scope-v1.md`, `research-questions-and-metrics-v1.md`, `khung_dinh_huong_tong_the_lms_microservice_ai_rca.md` | Bản trước refactor |
| `../plan/plan-v0.1-20-weeks.md`, `plan-v0.2-24-weeks.md`, `plan-v0.3-24-weeks.md` | Thay bằng plan v0.4 (v0.2 vẫn đúng cho tuần 1–10; v0.3 đúng cho tuần 11–12) |
| `../adr/adr-002-ai-primary-root-cause-analysis-v1.md` quyết định 1–3 | Đã bị ADR-006 thay |
| `../plan/weekly/` tuần 2–10, `../../../workspace/*/week-0*` | Hồ sơ lịch sử của testbed v1, chỉ đọc khi cần bằng chứng tiến độ cũ |

**Ngoại lệ: ba file mang `-v0` nhưng vẫn dùng**, vì chưa có bản nào thay hoặc bản sau chỉ bổ sung:

- `complex-case-catalogue-and-rca-result-v0.md`: danh mục case C1–C7 duy nhất. Triệu chứng của C2, C3, C4, C6 thì đọc theo `fault-pilot-report-v1.md`, vì pilot đã sửa vài mô tả cũ.
- `dataset-v0.md`: mô tả run train và validation. `dataset-v1.md` thêm phần test, không thay phần này.
- `literature-matrix-v0.md`: phân tích chi tiết L1–L12 mà bản v1 dẫn lại.

## 5. Folder giải thích cũ `weekly-explanations/` còn dùng được gì

Folder cũ viết cho testbed **v1**. Một phần còn đúng vì là khái niệm chung, phần lớn chỉ còn giá trị lịch sử:

| File cũ | Còn dùng? | Ghi chú |
| --- | --- | --- |
| `week-01` … `week-04` | Có, để hiểu lịch sử | Chuẩn bị, chọn đề tài, chốt phạm vi, thiết kế trên giấy. Tư duy vẫn đúng; tên service đã đổi |
| `week-05` | Một phần | Nền tảng repo, Compose, OpenTelemetry, CI: ý tưởng đúng, chi tiết đã đổi (pnpm, observability tách ra `aiops-platform/`) |
| `week-06` … `week-09` | Không: code v1 | Gateway/Auth/Course/Enrollment/Submission/Grading đã bị gỡ hoặc viết lại. Đoạn giải thích khái niệm (timeout, retry, outbox, high cardinality) đã được đưa vào [`02-basic-concepts.md`](02-basic-concepts.md) |
| `experiment-concepts.md` | Có, đã có bản mới | Bản mới: [`07-experiment-concepts.md`](07-experiment-concepts.md) |
| `ai-rca-design-docs-explained.md` | Một phần: ý tưởng còn đúng | Viết theo blueprint v0; bản mới theo blueprint v1 + ADR-006: [`08-ai-rca-design.md`](08-ai-rca-design.md) |
| `testbed-design-docs-explained.md` | Không: topology v1 | Bản mới: [`04-testbed-architecture.md`](04-testbed-architecture.md) |
| `identity-naming-cheatsheet.md` | Không: tên v1 | Bản mới: [`10-naming-cheatsheet.md`](10-naming-cheatsheet.md) |
| `progress-report-week-10/` | Không, trừ `week-10-observability.md` | Kịch bản báo cáo giữa kỳ và giải thích service v1. Phần observability đã cập nhật ở [`05-observability.md`](05-observability.md) |
| `reading-guide.md` | Không | Thay bằng file này |

## 6. Tài liệu còn hiệu lực nhưng cũ một phần

Những file dưới đây vẫn phải dùng, nhưng có vài đoạn đã lỗi thời. Các README nằm ngoài `docs/` không được sửa nữa sau khi đóng băng, nên chỗ sai được ghi lại thay vì chữa.

| Tài liệu | Đoạn đã cũ | Sự thật hiện tại |
| --- | --- | --- |
| [`../../../README.md`](../../../README.md) | Nói `faults/`, `load/`, `training/` còn ở PR | Đã có trên `main` |
| [`docker-compose/README.md`](../../../docker-compose/README.md) | Mục Thí nghiệm nói PR chưa merge; Tempo 512 MiB | Đã merge; Tempo 1536 MiB |
| README của [`load/`](../../../aiops-platform/load/README.md) và [`training/`](../../../aiops-platform/training/README.md) | Bảng trạng thái dừng ở tuần 14 và tuần 17 | Các phần đó đã làm xong; tiến độ xem tổng quan tuần |
| [`dependency-resilience-policy-v2.md`](../architecture/dependency-resilience-policy-v2.md) | Tên metric thiếu hậu tố | Prometheus dùng `…_total`, `…_seconds_*` (data dictionary v2) |
| [`workload-design-v1.md`](../architecture/workload-design-v1.md) | Mọi fault run chạy `normal-mixed` | Mỗi case có một run test trên `healthy-spike` (dataset-v1) |
| [`complex-case-catalogue-and-rca-result-v0.md`](../architecture/complex-case-catalogue-and-rca-result-v0.md) | C4 có chuỗi "job dọn xóa ảnh" | Không lộ ở pilot, đã bỏ khỏi C4 (pilot report mục 3) |

Danh sách chính thức 18 chỗ tài liệu khác code, kèm dòng code đúng: [system-overview-v1](../architecture/system-overview-v1.md) mục 9. Các chỗ lệch nhỏ hơn, phát hiện khi viết bộ giải thích này: [`document-code-mismatches.md`](document-code-mismatches.md).

## Tóm tắt

- Thứ tự tin cậy: code và artifact thật > bản đăng ký trước, freeze manifest > ADR-007, ADR-006 > plan v0.4 > ADR-001→005 > tài liệu kiến trúc > ghi chú giải thích.
- Con số kết quả chỉ lấy từ gói `final-results-v1`; đọc hiểu qua `final-test-findings-v1`.
- Muốn hiểu hệ thống hiện tại, vào từ `system-overview-v1`; blueprint và protocol rất dài, chỉ dùng để tra.
- Số trong báo cáo validation và pilot (tuần 14–18) dùng để chọn cấu hình, không phải kết quả của đồ án.
- Bỏ qua: blueprint tên có dấu gạch dưới, bản cũ đã có bản mới cùng chủ đề, plan v0.1–v0.3, hồ sơ tuần 2–10. Ba file `-v0` vẫn dùng: danh mục case, dataset-v0, literature-matrix-v0.
- Đọc ghi chú trong folder này trước, mở tài liệu gốc khi cần số liệu chính xác.

## Câu hỏi tự kiểm tra

1. Trong `evaluation-protocol-v1.md` còn đoạn nhắc "`R = 3` mỗi case", ADR-006 ghi `R = 5`. Theo cái nào?
   <details><summary>Đáp án</summary>Theo ADR-006 (<code>R = 5</code>: 1 run validation và 4 run test mỗi case). <code>R = 3</code> là đề xuất ban đầu, được giữ lại làm lịch sử; protocol cũng ghi rõ đã chốt 5.</details>

2. Muốn biết `course` có những endpoint nội bộ nào thì mở tài liệu nào?
   <details><summary>Đáp án</summary><code>http-and-event-contracts-v2.md</code> (hoặc code trong <code>lms/contracts/src/http/</code>); bảng tra nhanh ở <code>04-testbed-architecture.md</code>.</details>

3. `backend_microservice_testbed_blueprint.md` và `backend-microservice-testbed-blueprint-v2.md` khác nhau thế nào?
   <details><summary>Đáp án</summary>Bản có dấu gạch dưới là blueprint testbed v1 (trước refactor), chỉ còn giá trị lịch sử; bản <code>-v2</code> là blueprint canonical hiện hành.</details>

4. Vì sao code + kết quả test đứng trên cả ADR-006 trong thứ tự tin cậy?
   <details><summary>Đáp án</summary>ADR nói hệ thống <i>nên</i> thế nào; code và kết quả đo cho biết hệ thống <i>đang</i> thế nào. Khi mô tả hành vi thực tế (tên span, giá trị mặc định, cổng…) thì code là sự thật; nếu code trái với quyết định trong ADR thì đó là lỗi cần sửa, không phải lý do để tin tài liệu.</details>

5. Báo cáo validation tuần 18 và báo cáo final test tuần 20 cùng có Top-1 của engine. Trước hội đồng thì dẫn số nào?
   <details><summary>Đáp án</summary>Số của final test. Validation là bộ dữ liệu đã dùng để chọn cấu hình, nên số ở đó không còn khách quan. Final test chạy sau khi mọi thứ đã khóa.</details>

6. Hội đồng hỏi: "Làm sao biết các bảng trong báo cáo không bị sửa tay?"
   <details><summary>Đáp án</summary>Mọi bảng và số lấy từ gói <code>final-results-v1</code>, có mã băm sha256 từng file. Runbook mức 1 kiểm lại mã băm và so các bảng với gói, mất dưới một phút và không cần Docker.</details>

7. Vì sao biết `docker-compose/README.md` ghi sai giới hạn Tempo mà không sửa?
   <details><summary>Đáp án</summary>File đó nằm ngoài <code>docs/</code>. Sau khi đóng băng, chỉ <code>docs/</code> và vài đường dẫn đã liệt kê được sửa, để chứng minh hệ thống không đổi sau khi xem kết quả. Chỗ sai được ghi ở system-overview mục 9.</details>
