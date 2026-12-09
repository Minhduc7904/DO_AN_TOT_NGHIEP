# Giải thích đồ án, bản v2 (sau tái cấu trúc)

Folder này là **ghi chú cá nhân của Bách** để hiểu lại toàn bộ đề tài sau đợt tái cấu trúc testbed (tuần 11–12 theo plan), theo dõi những gì đã làm từ tuần 13 tới tuần 19, chuẩn bị báo cáo tiến độ và bảo vệ. Mọi file viết bằng tiếng Việt, dễ hiểu, hạn chế thuật ngữ tiếng Anh nâng cao.

- Folder nằm trong repo (từ task-06 tuần 13), nên nội dung phải khớp code và tài liệu gốc.
- Đây là tài liệu **giải thích lại**, không phải tài liệu gốc. Khi cần con số hoặc quyết định chính xác, mở tài liệu gốc được dẫn ở đầu mỗi file. Thứ tự tin cậy: code + test thật > bản đăng ký trước và freeze manifest (từ 02/12/2026) > ADR-007 và ADR-006 > plan v0.4 > ADR-001→005 > tài liệu kiến trúc > ghi chú này (chi tiết ở [`11-reading-guide.md`](11-reading-guide.md) mục 1).
- **Trạng thái của folder: 09/12/2026.** `main` ở `05de2ea` (merge PR #165, task-06 tuần 22). Đã xong phần việc tuần 13 → tuần 22 của plan v0.4: campaign test 22/22 slot, chạy thủ tục chấm, soát, **đọc kết quả E1–E5, E8** (tuần 20), **phân tích lỗi, Gate M5 và đóng băng gói kết quả** (tuần 21), **mốc phát hành, runbook, kịch bản demo, chuẩn bị báo cáo LaTeX** (tuần 22). File 01–11 viết ngày 17/11/2026 (đã thêm banner "Cập nhật 03/12/2026" ở chỗ lỗi thời); file 12–18 viết ngày 03/12/2026, file 19 viết ngày 04/12/2026, file 20 và 21 viết ngày 07/12/2026 (18, 01 cập nhật cùng ngày), file 22 viết ngày 09/12/2026 (18, 01, 05 cập nhật cùng ngày).

## Bộ này gồm hai phần

| Phần | File | Trả lời câu hỏi |
| --- | --- | --- |
| **A. Nền tảng và thiết kế** (viết 17/11) | 01 → 11 | Đề tài là gì, testbed v2 thế nào, dữ liệu quan sát ra sao, thuật ngữ thực nghiệm, thiết kế AI/RCA, case và workload **theo thiết kế** |
| **B. Đã làm gì, đo được gì** (viết 03–09/12) | 12 → 22 | Từng giai đoạn tuần 13 → 22: đã cài gì, quyết định vì sao, số đo thật, kết quả thi thật, khác thiết kế chỗ nào, điểm yếu; tổng kết tiến độ |

## Có gì mới ngày 09/12/2026, sau khi đóng tuần 22 (quyết định của Bách, bảng task tuần 23)

| Thay đổi | Đọc ở |
| --- | --- |
| Bách chọn **viết thân các chương trước bằng LaTeX trung tính, ghép mẫu của trường sau** (thay quyết định 08/12 "chương viết khi có mẫu") và **slide bảo vệ làm bằng PowerPoint**. Bảng task tuần 23 (10 task): khung LaTeX, bốn task viết chương, phụ lục và tóm tắt, review toàn bộ, slide và Q&A, tập dượt demo và video, Gate M6 và phát hành v1.0 | [Overview tuần 23](../plan/weekly/week-23_2027-01-03_to_2027-01-09/weekly-overview.md) |

## Có gì mới ngày 09/12/2026 (tuần 22 xong)

| Thay đổi | Đọc ở |
| --- | --- |
| Thêm file [`22`](22-week-22-release-and-thesis-preparation.md): **mốc phát hành** hệ thống và lệnh kiểm, **runbook** tái lập ba mức (mức 1, 2 đã chạy trên clone sạch), **kịch bản demo** 13 phút, **tài liệu hệ thống hợp nhất**, **đề cương báo cáo**, trích dẫn và **công cụ số liệu LaTeX** | [`22`](22-week-22-release-and-thesis-preparation.md) |
| [`18`](18-progress-summary-to-week-19.md) thêm banner sau tuần 22; mục 3 (M6), 10 | [`18`](18-progress-summary-to-week-19.md) |
| [`01`](01-project-overview.md) mục 6 sửa "vị trí hiện tại" | [`01`](01-project-overview.md) |
| [`05`](05-observability.md), [`06`](06-stack-and-workflows-guide.md), [`08`](08-ai-rca-design.md) sửa giới hạn RAM của Tempo (lúc viết 512 MiB → nay 1536 MiB), theo [system-overview-v1](../architecture/system-overview-v1.md) mục 9 dòng 1 | [`05`](05-observability.md) mục 4, 8 (G5), 10.4; [`06`](06-stack-and-workflows-guide.md) D2, phần H; [`08`](08-ai-rca-design.md) mục 2.1 |
| Nhóm 4 bên dưới: thêm mục 47–49 | Cuối file |

## Có gì mới ngày 08/12/2026 (quyết định của Bách, bảng task tuần 22)

| Thay đổi | Đọc ở |
| --- | --- |
| Bách xác nhận Gate M5 đạt; không gửi Đức review protocol và bản đăng ký (L19 giữ là giới hạn); Gate R điều kiện 5 làm khi hoàn thiện đồ án; báo cáo đồ án viết bằng LaTeX từ đầu | [Overview tuần 22](../plan/weekly/week-22_2026-12-27_to_2027-01-02/weekly-overview.md), [`21`](21-week-21-error-analysis-and-freeze.md), [`18`](18-progress-summary-to-week-19.md), [`01`](01-project-overview.md) |

## Có gì mới ngày 07/12/2026 (tuần 21 xong)

| Thay đổi | Đọc ở |
| --- | --- |
| Thêm file [`21`](21-week-21-error-analysis-and-freeze.md): **phân tích lỗi** bằng phát lại có đo (C3; C2, C4, C6 và suy giảm), dấu hiệu lỗi cài đặt ở SimpleRCA, findings và limitations, **Gate M5** (đạt theo kiểm của task-04, Bách xác nhận ngày 08/12/2026), gói kết quả đóng băng `final-results-v1` | [`21`](21-week-21-error-analysis-and-freeze.md) |
| [`18`](18-progress-summary-to-week-19.md) thêm banner sau tuần 21; mục 7, 9 (điểm 4), 10, 11 | [`18`](18-progress-summary-to-week-19.md) |
| [`01`](01-project-overview.md) mục 6 sửa "vị trí hiện tại"; [`20`](20-week-20-final-test-results.md) câu hỏi 5 và mục 8 trỏ sang file 21 | [`01`](01-project-overview.md), [`20`](20-week-20-final-test-results.md) |
| Nhóm 4 bên dưới: đóng mục 39; thêm mục 43–46 | Cuối file |

## Có gì mới ngày 07/12/2026 (tuần 20 xong)

| Thay đổi | Đọc ở |
| --- | --- |
| Thêm file [`20`](20-week-20-final-test-results.md): **kết quả thi thật** E1–E5, E8, thời gian chạy và RQ5, cách đọc "không đủ bằng chứng" | [`20`](20-week-20-final-test-results.md) |
| [`18`](18-progress-summary-to-week-19.md) thêm banner cập nhật sau tuần 20; mục 7 (E1–E8), 9 (rủi ro), 10 (việc tiếp theo) theo kết quả test | [`18`](18-progress-summary-to-week-19.md) |
| [`01`](01-project-overview.md) mục 6 sửa "vị trí hiện tại" | [`01`](01-project-overview.md) mục 6 |
| Nhóm 4 bên dưới: cập nhật mục 35; thêm mục 39–42 | Cuối file |

## Có gì mới ngày 04/12/2026 (tuần 19 xong)

| Thay đổi | Đọc ở |
| --- | --- |
| Thêm file [`19`](19-week-19-test-campaign-and-analysis.md): campaign test 22 run (task-05) và chạy thủ tục chấm, soát (task-06) | [`19`](19-week-19-test-campaign-and-analysis.md) |
| [`17`](17-week-19-freeze-and-preregistration.md) mục 6 thành tóm tắt, trỏ sang file 19 | [`17`](17-week-19-freeze-and-preregistration.md) mục 6 |
| [`18`](18-progress-summary-to-week-19.md) cập nhật tới hết tuần 19: 69 PR, mốc campaign, độ thực 22 run test, việc tuần 20 | [`18`](18-progress-summary-to-week-19.md) |
| [`01`](01-project-overview.md) mục 6 sửa "vị trí hiện tại" | [`01`](01-project-overview.md) mục 6 |
| Nhóm 4 bên dưới: cập nhật mục 30, 31, 35; thêm mục 38 | Cuối file |

## Có gì mới từ ngày 03/12/2026 (đọc trước nếu đã đọc bản 17/11)

| Thay đổi | Đọc ở |
| --- | --- |
| Thêm 7 file mới 12 → 18 cho tuần 13 → tuần 19 (task 1–4, 7) | Bảng file bên dưới |
| **Tổng kết tiến độ** cho buổi báo cáo: dòng thời gian, mốc, số liệu chính, trạng thái E1–E8, rủi ro, dàn ý slide | [`18`](18-progress-summary-to-week-19.md) |
| Banner "Cập nhật 03/12/2026" ở đầu [`07`](07-experiment-concepts.md), [`08`](08-ai-rca-design.md), [`09`](09-cases-and-workload.md): bảng "ghi ở file này → thực tế" | Đầu mỗi file |
| [`01`](01-project-overview.md) thêm mục 5.8 (tuần 14 → 19) và sửa "vị trí hiện tại" | [`01`](01-project-overview.md) mục 5.8, 6 |
| [`11`](11-reading-guide.md) thêm các tài liệu gốc mới (báo cáo pilot, validation, dataset, bản đăng ký trước) | [`11`](11-reading-guide.md) mục 2.4 |
| [`10`](10-naming-cheatsheet.md) thêm tên mới của runner, pipeline, config đã khóa, biến thể E3/E5 | [`10`](10-naming-cheatsheet.md) mục 9c |
| `research-defense/` thêm banner cập nhật theo bản đăng ký trước | [`research-defense/README.md`](research-defense/README.md) |

## Danh sách file

### Phần A. Nền tảng và thiết kế

| File | Nội dung | Khi nào đọc |
| --- | --- | --- |
| [`01-project-overview.md`](01-project-overview.md) | Đề tài, hai phần lớn, góp ý giữa kỳ, ADR-006, ADR-007, plan v0.4, Gate R, tuần 13, **mục 5.8: tuần 14 → 19 tóm tắt** | **Đọc đầu tiên** |
| [`02-basic-concepts.md`](02-basic-concepts.md) | Khái niệm nền: microservice, worker, API, database, RabbitMQ, outbox, timeout, circuit breaker, token, trace/metric/log, Docker | Khi gặp từ lạ |
| [`03-refactor-v1-to-v2.md`](03-refactor-v1-to-v2.md) | Testbed v1 → v2: vì sao đổi, Đức đã làm gì (ADR-001→005, R-01→R-18), Bách thu gọn gì (ADR-006), bảng tên cũ → mới, Gate R | Muốn hiểu đợt refactor |
| [`04-testbed-architecture.md`](04-testbed-architecture.md) | Kiến trúc testbed v2: 11 runtime, hạ tầng, xác thực, gọi đồng bộ/bất đồng bộ, đồ thị phụ thuộc, các cơ chế che hoặc làm muộn nguyên nhân | Hiểu "vật thí nghiệm" |
| [`05-observability.md`](05-observability.md) | Testbed phát ra dữ liệu gì, đi đâu, đọc thế nào, giới hạn với RCA; export và kiểm chất lượng của tuần 13 | Trước phần dữ liệu |
| [`06-stack-and-workflows-guide.md`](06-stack-and-workflows-guide.md) | Tự dựng stack từng bước + giải thích W1–W7 kèm trace thật; phần J: chạy fault, k6 mức 1, export | **Gate R, điều kiện 5** (vẫn mở) |
| [`07-experiment-concepts.md`](07-experiment-concepts.md) | Thuật ngữ thực nghiệm: telemetry, workload, fault, ground truth, run, campaign, window; workload bán thực, hold-out, E1–E8, đăng ký trước | Trước phần B |
| [`08-ai-rca-design.md`](08-ai-rca-design.md) | **Thiết kế ban đầu** của AI/RCA: dây chuyền, phần nào là học máy, baseline, cách chấm, RQ1–RQ6, E1–E8 | Hiểu "vì sao" của engine |
| [`09-cases-and-workload.md`](09-cases-and-workload.md) | Case C1–C7 và workload **theo thiết kế** | Hiểu các case |
| [`10-naming-cheatsheet.md`](10-naming-cheatsheet.md) | Bảng tra tên: `service.name`, `dependency_identity`, queue, metric, mã lỗi, biến môi trường; tên của `faults/`, `load/`, `training/`, `experiments/` | Tra cứu |
| [`11-reading-guide.md`](11-reading-guide.md) | Lộ trình đọc tài liệu gốc, tài liệu nào đã cũ, thứ tự ưu tiên khi tài liệu mâu thuẫn | Khi cần mở tài liệu gốc |

### Phần B. Đã làm gì, đo được gì (tuần 13 → 21)

| File | Tuần plan | Nội dung |
| --- | --- | --- |
| [`12-week-13-15-semi-real-workload.md`](12-week-13-15-semi-real-workload.md) | 13–15 | Workload bán thực đã làm: log Moodle → phiên, phát lại phiên học viên thật, mức 2 cho giảng viên/admin/job, profile khỏe, kiểm chứng độ thực v1/v2, điểm gãy tải |
| [`13-week-14-15-faults-runner-pilot-dataset.md`](13-week-14-15-faults-runner-pilot-dataset.md) | 14–15 | Fault manifest, `RunGroundTruth`, feature v0/v1 chống lộ đề, runner thí nghiệm, pilot 4 case, dataset v0, Gate M3 |
| [`14-week-16-anomaly-detection.md`](14-week-16-anomaly-detection.md) | 16 | 4 detector, cửa sổ 30 giây, vòng đời incident, bộ chấm phát hiện, chọn detector trên validation, E1 sơ bộ |
| [`15-week-17-graph-and-rca-baselines.md`](15-week-17-graph-and-rca-baselines.md) | 17 | Đồ thị phụ thuộc động, bộ chấm RCA, 7 baseline (`base-manual-auto`, SimpleRCA, BARO…), chọn baseline trên validation |
| [`16-week-18-rca-engine-and-m4.md`](16-week-18-rca-engine-and-m4.md) | 18 | Engine 5 thành phần điểm, bằng chứng, chọn engine, biến thể suy giảm E3, pipeline một lệnh, Gate M4 |
| [`17-week-19-freeze-and-preregistration.md`](17-week-19-freeze-and-preregistration.md) | 19 | Code chấm E3/E5, soát P = 0 ở C6, `dataset-v1` 22 run, export trace v2, runner tự kiểm trace, niêm phong và đăng ký trước, campaign |
| [`19-week-19-test-campaign-and-analysis.md`](19-week-19-test-campaign-and-analysis.md) | 19 | Campaign test 22 run (sự cố Tempo 400, run bị ngắt và luật 8.6, tiêu chí khỏe), chạy `final-analysis.sh`, soát ground truth, chất lượng, lộ đề, độ thực; sự cố chồng tiến trình và cách chứng minh output không đổi |
| [`20-week-20-final-test-results.md`](20-week-20-final-test-results.md) | 20 | **Kết quả thi thật:** script sinh bảng, E1 phát hiện, E2 khoanh vùng, E4 chi phí, E3 suy giảm, E5 bỏ từng phần, thời gian chạy và RQ5, case study C6; khác kế hoạch chỗ nào |
| [`21-week-21-error-analysis-and-freeze.md`](21-week-21-error-analysis-and-freeze.md) | 21 | **Chữa bài:** phát lại có đo, vì sao C3 đúng và các lần trượt khi suy giảm, lỗi số học ở SimpleRCA, findings và 36 giới hạn, Gate M5, gói kết quả đóng băng `final-results-v1` và luật sau đóng băng |
| [`22-week-22-release-and-thesis-preparation.md`](22-week-22-release-and-thesis-preparation.md) | 22 | **Chuẩn bị bàn giao:** mốc phát hành và luật sau mốc, runbook ba mức, kịch bản demo và giới hạn của C6, tài liệu hệ thống hợp nhất, đề cương báo cáo theo RQ ba tầng, macro số liệu và lệnh `check` |
| [`18-progress-summary-to-week-19.md`](18-progress-summary-to-week-19.md) | 13–22 | **Tổng kết tiến độ** cho báo cáo: dòng thời gian, mốc, số liệu, E1–E8, rủi ro, dàn ý slide, câu dễ bị hỏi |
| [`research-defense/`](research-defense/README.md) | — | Phần nghiên cứu đứng sau ADR-007 kèm tài liệu tham khảo, cho phản biện |

Mỗi file kết thúc bằng **Tóm tắt** và **Câu hỏi tự kiểm tra** (đáp án ẩn, bấm để mở). Chỗ nào nhắc tới kết quả nghiên cứu đều ghi nguồn dạng "tên ngắn + năm + link" kèm khóa `[L-…]` của [`../plan/literature-matrix-v1.md`](../plan/literature-matrix-v1.md), để dùng lại khi viết báo cáo.

## Thứ tự đọc đề xuất

**Cần báo cáo tiến độ gấp** (khoảng 1–2 giờ):

```text
18 tổng kết tiến độ → 20 (kết quả thi thật) → 21, 22 phần "Đọc nhanh trong một phút" → 01 mục 1–3 và 5.8 → 17, 19 (tuần 19) → lướt 12–16 phần "Đọc nhanh trong một phút"
```

**Đọc đầy đủ để hiểu và bảo vệ** (theo đúng thứ tự công việc):

```text
Phần A (nền):   01 tổng quan → 02 khái niệm → 03 refactor → 04 kiến trúc → 05 quan sát
                → 06 tự dựng stack + W1–W7 (Gate R, điều kiện 5)
                → 07 thuật ngữ thực nghiệm → 09 case + workload (thiết kế) → 08 AI/RCA (thiết kế)
Phần B (đã làm): 12 workload → 13 lỗi, runner, pilot, dataset → 14 phát hiện → 15 graph + baseline
                → 16 engine + M4 → 17 niêm phong + đăng ký trước → 19 campaign + soát → 20 kết quả thi thật
                → 21 chữa bài + đóng băng → 22 mốc phát hành, demo, chuẩn bị báo cáo → 18 tổng kết
Phản biện:      research-defense/ (đọc sau 17, vì một số kỳ vọng ở đó đã được thay bằng bản đăng ký trước)
Tra cứu:        10 bảng tên, 11 lộ trình tài liệu gốc
```

Mẹo: ở phần B, mỗi file có mục "Những gì đã thay đổi so với thiết kế ban đầu". Đọc mục đó sau khi đọc file thiết kế tương ứng ở phần A (07, 08, 09) sẽ thấy rõ cái gì giữ, cái gì đổi và vì sao.

## Quan hệ với folder cũ `weekly-explanations/`

Folder cũ viết cho **testbed v1** (tuần 1–10). Nội dung còn đúng đã được chuyển và cập nhật sang đây; phần còn lại giữ làm lịch sử. Bảng chi tiết "file cũ nào còn dùng được" ở [`11-reading-guide.md`](11-reading-guide.md) mục 5.

## Điểm lệch giữa tài liệu và code phát hiện khi viết bộ này

Khi đọc kỹ tài liệu gốc và code để viết (17/11/2026), phát hiện các chỗ lệch dưới đây. **Cập nhật 03/12/2026:** cột "Trạng thái" đã được soát lại theo `main` tại `599f9a0`. Ghi chú trong folder này **theo code**. Phần lớn đã được sửa trong tài liệu gốc ở [PR #74](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/74) (merge 17/11/2026); cột "Trạng thái" cho biết mục nào **còn mở**.

### Nhóm 1 — Ảnh hưởng trực tiếp tới thiết kế thí nghiệm và đánh giá

| # | Điểm lệch | Vì sao quan trọng | Trạng thái |
| --- | --- | --- | --- |
| 1 | Với 4 case MVP, mỗi case một `root_cause_service` khác nhau, một bảng xếp hạng **cố định** (luôn trả cùng 3 service) đã đạt Top-3 = 75% (Top-1 = 25%). ADR-006 mục "Phương án đã loại" lại lấy lý do "xếp hạng hằng đạt Top-3 khoảng 71%" để bỏ phương án 7 case | Top-3 vẫn "bão hòa"; cần nhấn mạnh Top-1, MRR, so sánh với baseline trên cùng run, hoặc báo cáo kèm baseline xếp hạng cố định | **Đã xử lý**: ADR-006 có đính chính (PR #74); ADR-007 chốt Top-1 và MRR là chỉ số chính, luôn kèm mốc random và xếp hạng hằng |
| 2 | Luật `base-manual-auto` ("kết luận service sở hữu span lỗi/chậm sâu nhất") chưa nói ở C3 thì `ai-llm-provider` quy về `ai` (đáp án) hay để nguyên `ai-worker` (process gọi provider) | Ở C3 chi tiết này quyết định baseline đúng hay sai; phải chốt **trước** khi chạy campaign để engine không "thắng nhờ quy ước" | **Đã giải quyết** (tuần 17): `base-manual-auto` dùng chung bảng quy về chủ sở hữu `owner-map.v1` với engine, `ai-llm-provider` → `ai`; là luật cố định khai báo trước validation, đã khóa trong `rca-e2.v1`. Xem [`15`](15-week-17-graph-and-rca-baselines.md) |
| 3 | C2 bản viết lại (chèn trễ `course` → `course-postgres`) chưa có `scenario_id`, mã fault, `fault_target`, `fault_target_kind`; nhiều tài liệu vẫn mô tả C2 theo cơ chế cũ "export CSV giữ kết nối" | Việc của tuần 14 (manifest gây lỗi) | **Đã giải quyết phần manifest** (tuần 14): `fault-manifest-v1/v2` có C2 = FC, `dependency_latency`, `course`/`course-postgres`; đoạn chi tiết C2 trong catalogue case cần kiểm riêng. Xem [`13`](13-week-14-15-faults-runner-pilot-dataset.md) |
| 4 | Job AI quá hạn "giữ chỗ" (lease) chỉ được chuyển `FAILED/WORKER_INTERRUPTED` khi command của nó được giao **lại** (ví dụ worker chết giữa chừng, RabbitMQ giao lại cho lần thử sau): `run-job.use-case.ts` gọi `failIfInterrupted` khi không giành được job. Không có tiến trình quét định kỳ. Tài liệu (resilience policy v2, contracts v2) mô tả như thể job quá lease tự chuyển trạng thái | Thời điểm `WORKER_INTERRUPTED` xuất hiện phụ thuộc lúc command được giao lại, không phải lúc hết lease: ảnh hưởng triệu chứng và ground truth của **C3** | **Đã sửa tài liệu** (PR #74); hành vi code giữ nguyên (LMS đóng băng) |
| 5 | Đồng bộ usage markdown gặp media chưa `READY` thì job đánh dấu `PARTIAL_FAILED` trong `media_db`, **không có span lỗi, không có log**, và không tự chạy lại khi media `READY` sau đó | Là mắt xích "im lặng" của **C4** | Đặc điểm của code, giữ nguyên; RCA phải tính tới |
| 6 | Khi stack khởi động **chưa có** job `MEDIA_UNUSED_CLEANUP`; admin phải tạo qua API. Trên stack thường thời gian giữ tối thiểu là 1 giờ | Kịch bản C4 phải tự tạo job và chọn thời gian giữ | Vẫn đúng; k6 mức 1 tự tạo job ở bước `setup()` (PR #76). Sau pilot tuần 15, chuỗi job dọn media **bị bỏ khỏi mô tả C4** |
| 6b | Cơ chế thật của **C4** khác catalogue: media kẹt `PENDING` không đi nhánh "không dùng" mà bị coi là **upload bỏ dở** khi quá hạn upload (`MEDIA_UPLOAD_EXPIRES_SECONDS=900`) cộng ân hạn 15 phút → `FAILED UPLOAD_ABANDONED`, xóa object. Nhánh "media `READY` không có usage" giữ mặc định 168 giờ (`cleanup-media.use-case.ts`) | Thiết kế kịch bản và ground truth của C4 phải theo nhánh này | **Đã sửa tài liệu** (catalogue case, PR #74) |
| 6c | Ở **C3**, provider LLM **chậm** (dưới 240 giây mỗi lượt, lease được gia hạn mỗi lượt) hoặc **lỗi** thì job thường kết thúc `FAILED` kèm mã lỗi của lời gọi, chưa chắc thành `WORKER_INTERRUPTED` như catalogue mô tả | Phải chọn tham số stub sao cho ra đúng triệu chứng mong muốn, và ghi đúng vào ground truth | **Đã sửa tài liệu** (PR #74), **đã đo** ở tuần 13 (PR #75) và **đã chốt sau pilot** (tuần 15): C3 dùng trễ 30 ± 5 giây trong 900 giây, dưới timeout 240 giây, nên job chậm nhưng vẫn hoàn tất. Xem [`13`](13-week-14-15-faults-runner-pilot-dataset.md) |
| 7 | `scheduler-worker` không có span gốc cho mỗi lần chạy job; 10/11 runtime bị Docker thăm dò `/ready` mỗi 5 giây, mỗi lần tạo một trace và một access log (README observability chỉ nói bỏ qua `/health`); dashboard RED cũng chỉ loại `/health` | Trace/metric nhiễu; luật lọc nhiễu của RCA engine phải tính tới `/ready` | README đã sửa (PR #74); code giữ nguyên. Export tuần 13 lọc trace probe và trace thăm dò DB của `scheduler-worker` theo tên span gốc (PR #77) |

### Nhóm 2 — Tài liệu sai hoặc cũ

> Đã sửa trong [PR #74](https://github.com/Minhduc7904/DO_AN_TOT_NGHIEP/pull/74) (17/11/2026), **trừ mục 9** (lỗi code, cần PR code riêng; **03/12/2026 vẫn còn mở**, code `outbox-relay.service.ts` chưa đổi; ghi ở [telemetry-data-dictionary-v2](../architecture/telemetry-data-dictionary-v2.md) mục 10) và **mục 20** (không phải lỗi). Cột "Đúng theo code" giữ lại để hiểu vì sao từng phải sửa.

| # | Chỗ sai (trước PR #74) | Đúng theo code |
| --- | --- | --- |
| 8 | ADR-006 quyết định 1.2 và `http-and-event-contracts-v2.md` §1.1 ghi media đọc công khai với `Cache-Control: no-store` | `stream-media.ts` đặt `public, max-age=300` (cả trước và sau R-18) |
| 9 | **Còn mở.** `notification-worker` phát command qua outbox relay với identity cứng `notification-rabbitmq` (`outbox-relay.service.ts`), trái quy ước "`<service.name>-rabbitmq`" | Span PRODUCER của worker có `service_name=notification-worker` nhưng `dependency_identity=notification-rabbitmq`. LMS đóng băng nhưng đây là sửa telemetry nên ADR-006 cho phép |
| 10 | `aiops-platform/observability/README.md` và `backend-microservice-testbed-blueprint-v2.md` (phần RED) ghi 12 runtime; `analysis-anomaly-rca-blueprint-v1.md` ghi "12 giá trị canonical" của `service.name` | 11 runtime |
| 11 | `evaluation-protocol-v1.md` ghi xếp hạng ngẫu nhiên Top-1 = 1/11, Top-3 = 3/11 | Candidate set 10 → 1/10, 3/10 |
| 12 | Analysis blueprint lúc nói "bốn loại cạnh" (không có `auth`), lúc lại dùng `auth` như loại cạnh riêng | Cần thống nhất |
| 13 | Catalogue v2: cạnh `e26` (lấy token) chỉ ghi gateway là bên gọi; `notification-worker` chỉ ghi là consumer | 6 runtime lấy token (gateway, course, media, notification-worker, scheduler-worker, ai-worker); `notification-worker` cũng phát command |
| 14 | Catalogue case ghi "gateway và mọi worker" lấy token | `media-worker` không lấy token |
| 15 | Thành phần gốc của FB: catalogue ghi `notification-rabbitmq`, fault matrix ghi `notification-worker-rabbitmq` | Nay thống nhất `notification-worker-rabbitmq` |
| 16 | Fault matrix ghi RabbitMQ có "vhost riêng cho LMS" | Compose dùng vhost mặc định `/` |
| 17 | Resilience policy v2: mã trong `passthroughStatuses` "không tính vào breaker" | Code gọi `breaker.onSuccess()` (đặt lại bộ đếm); hiện chưa service nào dùng tùy chọn này |
| 18 | `README.md` gốc, mục Quick Start: "bảy service (Auth, Student, …)"; đoạn cuối nói plan v0.2 chưa cập nhật | Identity thay Auth + Student; plan hiện hành nay là v0.4 |
| 19 | `docker-compose/README.md`: "MinIO console 9001"; "Kiểm tra Identity (qua Gateway)" nhưng lệnh gọi thẳng cổng 3001; danh sách cổng cần trống thiếu nhiều cổng | Image MinIO đang dùng không có console; xem bảng cổng ở [`06`](06-stack-and-workflows-guide.md) mục A4 |
| 19b | `data-ownership-and-fault-matrix-v2.md` và `service-catalogue-and-topology-v2.md` vẫn tả FC/C2 là "export CSV giữ kết nối" và **không có** banner ADR-006 | Nay đã có banner ADR-006 |
| 19c | `refactor-board-v1.md` ghi R-05/R-05b "chưa có PR" | Git có PR #61 chứa commit R-05; R-16/R-17 tương ứng PR #71/#70 |
| 20 | Hai đầu của cùng một cạnh đặt tên tham số khác nhau: `:courseId` (bên gọi) và `:course_id` (bên nhận) | Không phải lỗi, nhưng RCA engine ghép hai đầu phải dựa vào quan hệ cha–con của span, không so khớp chuỗi |

### Nhóm 3 — Phát hiện kỹ thuật tuần 13 (đã đo; PR đã merge ngày 17/11/2026)

| # | Phát hiện | Ảnh hưởng | Chi tiết |
| --- | --- | --- | --- |
| 21 | Khi runtime ngừng (`docker pause`), OTel Collector vẫn xuất giá trị cuối của mọi series thêm khoảng 5 phút: Prometheus vẫn có mẫu mỗi 5 giây nhưng giá trị đứng yên | C6 và feature: "có mẫu" không có nghĩa là "còn sống"; phải xem bộ đếm `process_cpu_time_seconds_total` có tăng không | [`05`](05-observability.md) mục 10.1 |
| 22 | 4 worker không có log nào ngoài access log của probe; sau khi lọc probe, log của worker là `not_instrumented` | Modality log không giúp được gì ở phía worker | [`05`](05-observability.md) mục 10.2 |
| 23 | Bộ đếm lỗi xuất hiện lần đầu giữa cửa sổ là series mới; `increase()`/`rate()` của Prometheus bỏ mẫu đầu, có thể trả 0 cho đợt lỗi đầu | Feature pipeline phải đọc giá trị thô, coi giá trị trước đó là 0. **Đã xử lý** trong feature pipeline v0 (tuần 14) | [`05`](05-observability.md) mục 10.3 |
| 24 | Upload trực tiếp từ client lên MinIO (URL ký sẵn) **không đi qua proxy** chèn trễ | C4 chỉ chèn được lỗi ở phía server của `media` và `media-worker` | [`09`](09-cases-and-workload.md) mục 2.3 |

### Nhóm 4 — Chỗ lệch phát hiện khi viết phần B (03/12/2026)

Các chỗ dưới đây là **tài liệu gốc tự mâu thuẫn hoặc hồ sơ chưa cập nhật**; ghi chú phần B viết theo code và theo bản đã khóa. Không chỗ nào làm sai kết quả, nhưng nên sửa trước khi viết báo cáo cuối.

| # | Chỗ lệch | Đúng theo code / bản đã khóa |
| --- | --- | --- |
| 25 | `workload-design-v1.md` mục 7.7 vẫn ghi giờ bắt đầu phiên "theo Poisson" | Dùng **giờ bắt đầu thật của log**, độ phân giải 30 giây (quyết định 18/11, task-02 tuần 14) |
| 26 | `workload-design-v1.md` mục 10.4 ghi "đo trên log gateway" | Đo phía client (nhật ký k6), vì log gateway không có định danh phiên |
| 27 | Card task-05 tuần 14 ghi TTL token 60 giây "chỉ bật cho run C6" | Lớp fault đặt TTL 60 giây cho **mọi** run thí nghiệm |
| 28 | `plan-v0.4` (phần tuần 13) còn ghi task-05 là PR #79 | PR #81 |
| 29 | 6/7 card tuần 14 để "Hoàn thành" nhưng chưa tick ô DoD | Cần tick hoặc ghi bằng chứng |
| 30 | Card task-04 tuần 19 và tổng quan tuần 19 vẫn ghi "Chờ review", DoD 4–5 chưa tick | PR #139 đã merge (`599f9a0`); thiếu bước ghi nhận hậu kiểm. **Đã sửa** (vào `main` cùng PR #141) |
| 31 | Card task-06 tuần 19 ghi thư mục kết quả `evaluations/test-v1/` | Freeze manifest chỉ cho ghi ở `evaluations/final-test-v1/` (pha B); làm task-06 phải theo freeze manifest. **Đã làm theo** (PR #142; card và báo cáo sanity check ghi lý do) |
| 32 | `detection-validation-report-v1.md` mục 9 (giới hạn cuối) và docstring `incident/lifecycle.py` còn ghi gộp incident theo thời gian là "tạm, tuần 17 thay bằng graph" | Quyết định tuần 17 (PR #114): **giữ** gộp chỉ theo thời gian; graph chỉ dùng cho xếp hạng |
| 33 | Tổng quan tuần 16 trên `main` vẫn ghi "Đang thực hiện" dù 6/6 task đã merge | Chỉ còn Gate R điều kiện 5 mở |
| 34 | `detector-e1-v1.json` ghi đường dẫn tuyệt đối tới worktree cũ trong `lineage` | Đã công bố trong bản đăng ký trước (điểm 13); không làm sai số |
| 35 | `workload-realism-report-v1.md` (giới hạn "một số ngày đã được xem trước") chỉ nêu ngày đã xem rơi vào nhóm train/validation | Kế hoạch test `normal-mixed` nhóm 1 (ngày 30, 43, 35, 28) cũng chứa **ngày 30 và 43** của kế hoạch `moodle-normal-mixed-k4-v1` đã chấm độ thực ở `r2`. Không ảnh hưởng detector hay RCA (chúng không học từ ngày test), nhưng câu "ngày chưa ai xem" khi chấm độ thực tập test chỉ đúng với 2/4 ngày của nhóm này. Chưa thấy điểm này trong 15 điểm công bố trước; nên ghi khi viết kết quả độ thực ở task-06 (phát hiện khi viết file 12, cần Bách xác nhận). **Cập nhật 04/12:** đã kiểm lại và ghi vào [sanity check](../architecture/final-test-sanity-check-v1.md) mục 6 (hậu kiểm sau PR #142). Điểm này rộng hơn độ thực: `moodle-normal-mixed-k4-v1` cũng là nền tải mặc định của run pilot (phát triển engine, chạy thử E3) và demo M4, nên 13 run test nhóm 1 phát lại một phần phiên đã có trong dữ liệu phát triển. Spike test chung ngày 40 với `moodle-healthy-spike-k4-v1` (bản đăng ký điểm 10 đã nêu ở góc export). Tuần 20 phải nêu khi viết kết quả độ thực và E2–E5. **Cập nhật 07/12:** đã nêu ở mọi báo cáo kết quả tuần 20 (phát hiện, RCA, robustness và ablation, case study); mức ảnh hưởng vẫn chưa đo |
| 36 | Tổng quan tuần 18, mục "Quyết định đã chốt", ghi trọng số, `max_path_length`, `edge_type_prior` "vẫn chọn trên validation" | Task-04 tuần 18 và protocol mục 6.1.5: `edge_type_prior` là **luật cố định** khai báo trước, ghi là sai lệch có lý do |
| 37 | Ledger của 4 run demo M4 ghi `code_dirty = true`, còn `pipeline-manifest.json` ghi `dirty = false` | Tài liệu gốc giải thích: file log nằm ở gốc clone làm Git thấy "bẩn"; code thật không đổi. Nên chuẩn bị câu trả lời nếu hội đồng hỏi |
| 38 | Card task-06 tuần 19 ghi "không chạy E3/E5" | `final-analysis.sh` đã niêm phong chạy E1–E5 trong một khối; tách ra phải sửa script sau niêm phong. Task-06 chạy trọn, không đọc kết quả; bản đăng ký mục 5 điểm 5 cũng viết "khi task-06 tổng hợp E1–E5" (PR #142) |
| 39 | `rca-engine-validation-report-v1` mục 4.1 và bản đăng ký mục 7 điểm 2 ghi P(`identity`) = 1 ở validation C6 "mong manh vì nằm đúng biên dung sai 15 s" | Theo code đã niêm phong, mọi cạnh auth `u → identity` thành mũi tên `identity → u` với dung sai 90 s, và báo cáo validation ghi graph có cạnh auth `gateway → identity`; nên phần "đúng biên 15 s" không đứng vững. Dựng lại từ code khi viết case study C6 (PR #150); không sửa tài liệu đã niêm phong. **Đã kiểm (07/12, PR #155):** phát lại run validation cho đường engine ghi là mũi tên sync, mũi tên auth hòa cùng giá trị 1; suy theo luật của code thì P = 1 không phụ thuộc biên 15 s (phần "nếu sync không đạt" là suy luận, không phải một lần chạy) |
| 40 | Card task-05 tuần 20, luật đo mục 5: các bước "gồm khởi động Python"; `T_base_seconds` "không gồm I/O" | `analyze` chạy mọi lệnh trong cùng tiến trình (không khởi động lại Python); engine và `base-manual-auto` có đọc file trong khoảng đo. **Đã sửa nhãn** trong báo cáo runtime và card (PR #149); ranh giới và số đo không đổi |
| 41 | `final-analysis.sh` đã niêm phong không gọi `compare-rca` cho 4 điều kiện E3 ngoài họ giả thuyết, dù bản đăng ký mục 2.3 đòi b, c, CI | **Đã chạy bù** đúng lệnh đã niêm phong (`compare/e3-remaining/`, PR #148), ghi là sai lệch so với thủ tục; p chỉ là mô tả |
| 42 | Card task-06 tuần 20 ghi mọi file chép phải khớp `predictions-sha256.json` | Index đó chỉ băm thư mục `results/`; ground truth và anomaly được kiểm với sha256 trong lineage của artifact đã commit. **Đã ghi** là sai lệch nhỏ (PR #150) |
| 43 | Bản đăng ký mục 2.5 ghi ở C3 engine đúng "nhờ thành phần E, không do graph" | Báo cáo validation mục 4 đã tính C3 phụ thuộc **cả E lẫn P** (bỏ P thì `ai` còn 0,44, dưới 0,50 của `ai-worker`). Phát lại run validation C3 (PR #154) cho cùng P = 0,8 và biên 0,100 như test; con số 0,44 là phép tính của báo cáo validation (`e5-no-graph` không phát lại được trên validation). Không sửa bản đăng ký đã niêm phong; ghi là sai lệch tài liệu (findings D9) và thêm dòng trỏ ở báo cáo robustness mục 4 |
| 44 | Baseline SimpleRCA (`metric_alert`) so sánh số thực không dung sai trong luật 2σ | Chuỗi "đứng yên" khác ở chữ số cuối có độ lệch chuẩn cỡ 1e-19 nên cửa sổ bình thường cũng thành cảnh báo (25/628). Không đổi đúng/sai Top-1, Top-3 ở 7 điều kiện; ghi là sai lệch đã đo, không chạy lại (findings D12; PR #155, #156) |
| 45 | Card task-04 tuần 21 ghi "không chạy lại gì" | Để kiểm điều kiện của mục 44, task-04 phát lại SimpleRCA 82 lần ở 6 điều kiện E3 (code niêm phong, trùng prediction); ghi là lệch so với card (findings D13) |
| 46 | Case study C6 (PR #150) viết triệu chứng `gateway` "được giải thích qua mũi tên auth" | Đường engine ghi lại là mũi tên **sync**; mũi tên auth hòa cùng giá trị. **Đã sửa** case study mục 0, 3.3, 8 (PR #155) |
| 47 | `docker-compose/README.md` mục xử lý sự cố và các file [`05`](05-observability.md), [`06`](06-stack-and-workflows-guide.md), [`08`](08-ai-rca-design.md) ghi Tempo giới hạn 512 MiB | 1536 MiB từ 20/11/2026 (`aiops-platform/observability/compose.yaml`). **File 05, 06, 08 đã sửa** (09/12/2026); README ngoài `docs/` không sửa được sau freeze, ghi ở [system-overview-v1](../architecture/system-overview-v1.md) mục 9 |
| 48 | `aiops-platform/training/scripts/demo_analyze.sh --export` đọc `<run>/k6-summary.json` | Runner ghi ở `<run>/workload/`. Không sửa (code sau freeze); [kịch bản demo](../guides/demo-script-v1.md) không dùng cờ này (system-overview mục 9 dòng 17) |
| 49 | Findings mục 3, đoạn RQ1, ghi "F2, F4" | F2 đúng; F4 phải là F6 (run C4 trượt ở `drop-t`, `drop-l` do detector và luật gộp incident). Findings thuộc gói nên không sửa; [đề cương](../plan/thesis-outline-v1.md) mục 3 trích "F2; F6" |
