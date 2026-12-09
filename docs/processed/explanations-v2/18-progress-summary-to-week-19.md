# Tổng kết tiến độ tới tuần 19 (dùng cho báo cáo tiến độ)

> **File này giải thích gì:** bức tranh gọn của toàn bộ công việc từ sau báo cáo giữa kỳ tới hết tuần 19: đã làm gì, theo thứ tự nào, đạt mốc nào, số liệu chính là gì, hai góp ý giữa kỳ đã được trả lời tới đâu, còn gì sắp làm. Cuối file có dàn ý gợi ý cho buổi báo cáo tiến độ và các câu dễ bị hỏi. Chi tiết từng phần nằm ở các file [`12`](12-week-13-15-semi-real-workload.md) → [`17`](17-week-19-freeze-and-preregistration.md), [`19`](19-week-19-test-campaign-and-analysis.md).
>
> **Nguồn gốc (canonical):** [`../plan/plan-v0.4-24-weeks.md`](../plan/plan-v0.4-24-weeks.md), tổng quan tuần 13–19 trong [`../plan/weekly/`](../plan/weekly/), lịch sử merge của `main` (PR #73 → #142), [`../architecture/final-test-preregistration-v1.md`](../architecture/final-test-preregistration-v1.md), các báo cáo `workload-realism-report-v1`, `fault-pilot-report-v1`, `dataset-v0`, `detection-validation-report-v1`, `rca-baseline-validation-report-v1`, `rca-engine-validation-report-v1`, `rca-mvp-pilot-report-v1`, `dataset-v1`, `final-test-sanity-check-v1` trong [`../architecture/`](../architecture/).
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** 04/12/2026. `main` ở `156a330` (merge PR #142). Tuần 19 xong phần task: campaign test 22/22 slot (task-05) và chạy thủ tục chấm, soát (task-06). Artifact kết quả test đã sinh nhưng **chưa được đọc**: tuần 20 mới đọc và viết bảng. Mọi con số kết quả dưới đây là của pilot, validation hoặc demo; số của tập test chỉ có số đo vận hành và soát (độ phủ trace, độ thực, tiêu chí khỏe).
>
> **Cập nhật 07/12/2026 (sau tuần 20):** kết quả thi thật đã đọc và viết theo luật đăng ký (PR #145–#150); chi tiết ở [`20`](20-week-20-final-test-results.md). Mục 7 (E1–E8), 9 (rủi ro) và 10 (việc tiếp theo) đã cập nhật theo kết quả test. Các mục khác giữ ảnh chụp tới hết tuần 19; số "ngang 4/4" ở mục 1, 5 là của validation và demo, **không** phải kết quả test. Kết quả test, viết đúng câu chữ đăng ký:
> - E1: 4 detector 16/16, 0 báo động giả trên run khỏe; chỉ mô tả.
> - E2: engine 16/16; **đạt** so với SimpleRCA và BARO; **không đủ bằng chứng để kết luận khác biệt** so với ngưỡng tĩnh và Max anomaly (chỉ khác ở 4 run C3). `base-manual-auto` cũng 16/16.
> - E3, E5: không giả thuyết nào đạt.
> - E4: `base-manual-auto` mở 3–5 artifact; engine trả sẵn 2–5 evidence; thời gian máy mỗi incident (trung vị) của engine 1,20 s, của `base-manual-auto` 0,34 s.
>
> **Cập nhật 07/12/2026 (sau tuần 21):** phân tích lỗi, findings, Gate M5 và đóng băng gói kết quả đã xong (PR #153–#157); chi tiết ở [`21`](21-week-21-error-analysis-and-freeze.md). Gate M5 **đạt theo kiểm của task-04**, Bách xác nhận ngày 08/12/2026 (bổ sung 08/12). Từ giờ số liệu cho báo cáo chỉ lấy từ gói `final-results-v1`. Mục 7, 9, 10, 11 cập nhật theo tuần 21.
>
> **Cập nhật 09/12/2026 (sau tuần 22):** mốc phát hành hệ thống, runbook tái lập, kịch bản demo, tài liệu hệ thống hợp nhất, đề cương báo cáo và công cụ số liệu LaTeX đã xong (PR #160–#165); chi tiết ở [`22`](22-week-22-release-and-thesis-preparation.md). Mục 3 (M6) và 10 cập nhật theo tuần 22. Khi làm slide, mọi số lấy từ gói `final-results-v1`; kịch bản demo 13 phút ở [`demo-script-v1`](../guides/demo-script-v1.md).

---

## 1. Một trang tóm tắt

- **Đề tài:** phát hiện bất thường và **hỗ trợ** phân tích nguyên nhân sự cố trong hệ thống microservice, dựa trên telemetry (metric, trace, log) và học máy. Testbed là một LMS thu gọn (7 service + 4 worker) chỉ dùng làm vật thí nghiệm.
- **Từ 17/11 tới 04/12/2026**, Bách làm một mình (giai đoạn tự bắt kịp) toàn bộ phần việc của tuần 13 → tuần 19 trong plan v0.4: **69 PR** (#73 → #142, trừ #79 đã được thay bằng #81) đã merge vào `main`.
- **Đã có trọn một dây chuyền chạy được bằng lệnh:** tạo tải bán thực từ log Moodle thật → gây lỗi có đáp án → chạy thí nghiệm tự động → export telemetry → kiểm chất lượng → tính feature → phát hiện bất thường → mở incident → dựng đồ thị phụ thuộc → xếp hạng nghi phạm kèm bằng chứng → chấm điểm so với đáp án và với 7 baseline.
- **Các mốc:** Gate M3 (workload, lỗi, dataset v0) đạt; Gate M4 (pipeline một lệnh, demo trên 4 run mới từ môi trường sạch) đạt; **niêm phong và đăng ký trước** xong ngày 02/12/2026 (`599f9a0`); **campaign test 22/22 slot** xong ngày 03/12 và thủ tục chấm đã chạy ngày 04/12. Gate R còn điều kiện 5 (Bách tự dựng stack và giải thích W1–W7), không chặn campaign.
- **Số liệu chính (validation và demo, chưa phải kết quả test):** detector bắt 4/4 lỗi trên validation và demo, không báo động giả ở demo; engine xếp đúng nguyên nhân hạng 1 ở 4/4 run validation và 4/4 run demo, **ngang** baseline mô phỏng kỹ sư `base-manual-auto` (cũng 4/4); SimpleRCA 2/4, BARO 1/4 ở demo.
- **Luận điểm đã đăng ký trước:** khi telemetry đầy đủ, quy trình thủ công đã đủ tìm ra nguyên nhân (báo trung thực); engine có giá trị khi **quan sát bị thiếu** (giả thuyết chính E3: chỉ còn 10% trace hoặc mất hẳn trace), cộng với tính tự động và số thứ phải mở (E4).
- **Đã xong ở cuối tuần 19:** 22 run test (khoảng 29 giờ máy, 22/22 slot đạt, giữ đủ trace), thủ tục chấm đã niêm phong chạy trọn, soát ground truth, chất lượng, lộ đề đều đạt. **Tiếp theo (tuần 20):** đọc artifact E1–E5 và viết bảng theo đúng luật báo cáo đã đăng ký.

## 2. Dòng thời gian: tuần trong plan và ngày làm thật

"Tuần trong plan" là thứ tự công việc; ngày làm thật trễ hơn lịch ban đầu vì phải bắt kịp sau đợt tái cấu trúc, nhưng tới 02/12 đã đuổi kịp và làm sớm phần tuần 19 (lịch canonical 06/12–12/12).

| Tuần plan | Ngày làm thật | PR | Kết quả chính | Đọc |
| --- | --- | --- | --- | --- |
| (16 lịch) | 17/11 | #73, #74 | ADR-006 thu gọn phạm vi, plan v0.3, sửa telemetry; sửa tài liệu lệch code | [`03`](03-refactor-v1-to-v2.md) |
| 13 | 17/11 | #75–#78, #80, #81 | Proxy chèn trễ + LLM stub; k6 mức 1; export telemetry ra Parquet; từ điển dữ liệu + kiểm chất lượng; ADR-007 (workload bán thực, E1–E8), plan v0.4 | [`01`](01-project-overview.md) mục 5.5–5.7, [`12`](12-week-13-15-semi-real-workload.md) |
| 14 | 18–19/11 | #82–#91 | Công cụ log Moodle → phiên học; k6 phát lại phiên học viên (mức 2+); workload giảng viên/admin/job (mức 2) và 2 profile khỏe; kiểm chứng độ thực v1; fault manifest; `RunGroundTruth`; feature v0 | [`12`](12-week-13-15-semi-real-workload.md), [`13`](13-week-14-15-faults-runner-pilot-dataset.md) |
| 15 | 19–25/11 | #92–#101, #108 | Runner thí nghiệm một lệnh; điểm gãy tải và đóng băng profile; pilot 4 case; dataset v0; feature v1 chống lộ đề; protocol sau pilot; độ thực v2; **Gate M3** | [`12`](12-week-13-15-semi-real-workload.md), [`13`](13-week-14-15-faults-runner-pilot-dataset.md) |
| 16 | 25/11 | #102–#107, #109–#111 | 4 detector; cửa sổ 30 giây; vòng đời incident; bộ chấm phát hiện; khai báo ứng viên và chọn detector trên validation (E1 sơ bộ) | [`14`](14-week-16-anomaly-detection.md) |
| 17 | 25/11–01/12 | #112–#123 | Quyết định detector; cập nhật kế hoạch campaign test; đồ thị phụ thuộc động; bộ chấm RCA; 7 baseline (gồm `base-manual-auto`, SimpleRCA, BARO); chọn baseline trên validation | [`15`](15-week-17-graph-and-rca-baselines.md) |
| 18 | 01–02/12 | #124–#133 | 5 thành phần điểm A/T/P/E/V; gộp bằng chứng; ranker; chọn engine trên validation; 6 biến thể suy giảm E3; pipeline một lệnh; **Gate M4** và pilot report | [`16`](16-week-18-rca-engine-and-m4.md) |
| 19 (task 1–4, 7) | 02/12 | #134–#139 | Hoàn tất code chấm E3/E5; soát P = 0 ở C6; `dataset-v1` 22 run + export trace v2; runner tự kiểm trace; **freeze + đăng ký trước** | [`17`](17-week-19-freeze-and-preregistration.md) |
| (tài liệu) | 03/12 | #140 | Bộ giải thích explanations-v2 tới task-04 tuần 19 | README |
| 19 (task 5–6) | 02–04/12 | #141, #142 | Campaign 22 run (22/22 slot, Gate M3 16/16); chạy `final-analysis.sh`, soát ground truth, chất lượng, lộ đề, độ thực | [`19`](19-week-19-test-campaign-and-analysis.md) |

Sổ ledger: run test đầu tiên bắt đầu 02/12 lúc 18:42 (giờ Việt Nam), **sau** mốc niêm phong 18:12; run cuối xong 03/12 lúc 23:54. Ledger có 23 run test (22 run giữ slot, 1 run bị ngắt đã thay theo luật 8.6).

## 3. Các mốc (gate) và trạng thái

| Mốc | Kiểm điều gì | Trạng thái |
| --- | --- | --- |
| **Gate R** (cuối tuần 12 plan) | Testbed v2 ổn định, đóng băng, tài liệu nhất quán, Bách tự dựng và giải thích được W1–W7 | 5/6 điều kiện; **điều kiện 5 còn mở**. Được ngoại lệ qua từng tuần vì nó kiểm hiểu biết của người làm, không đổi testbed. Lần chạy checklist môi trường sạch ở tuần 18 do agent làm nên **không** tính cho điều kiện này |
| **Gate M3** (cuối tuần 15) | Workload, 4 case tái lập được, ground truth, dataset v0 | **Đạt** (PR #96). Làm theo ngoại lệ một người: 4 run chạy từ worktree sạch, đáp án đối chiếu bằng một script độc lập về code (`verify-raw-ground-truth.mjs`) |
| **Gate M4** (cuối tuần 18) | Một lệnh từ `run_id` ra xếp hạng + bằng chứng; demo trên run mới | **Đạt** (PR #132): 4 run demo từ clone sạch (5 giờ 12 phút), phát hiện 4/4, engine xếp đúng 4/4 |
| **Freeze** (tuần 19) | Mọi cấu hình, code, giả thuyết bị khóa trước run test đầu tiên | **Xong**: `frozen_at` = `599f9a0` (02/12/2026 18:12:52 giờ Việt Nam) |
| **Campaign test và soát** (tuần 19) | 22 run sau `frozen_at` trên đúng commit niêm phong; thủ tục chấm đã khóa; soát ground truth, chất lượng, lộ đề | **Xong** (PR #141, #142): 22/22 slot, Gate M3 16/16, soát đạt |
| **M5** (cuối tuần 21) | Kết quả đánh giá, kết luận | **Cập nhật 07/12, xác nhận 08/12:** đạt theo kiểm của task-04 tuần 21, Bách xác nhận ngày 08/12/2026 (file 21) |
| **M6** (tuần 23) | Bàn giao: một người dựng mới và demo theo tài liệu, người kia kiểm claim, số liệu, khả năng tái lập | Chưa tới. **Tuần 22 đã chuẩn bị** (file 22): mốc phát hành có lệnh kiểm, runbook mức 1 và 2 chạy được trên clone sạch (cùng máy, do agent, không tính cho gate), kịch bản demo đã chạy thử phần lệnh; buổi tập có bấm giờ và video ở tuần 23 |

## 4. Hệ thống đã có, nhìn từ trên xuống

```text
log Moodle thật (Unistudium 2022)
  └─ công cụ cắt phiên → kế hoạch phát lại (4 ngày log / run)          [load/tools]
        └─ k6: học viên phát lại phiên thật (mức 2+) + giảng viên/admin/job (mức 2)   [load]
             │
fault-schedule (bật/tắt lỗi theo giờ UTC thật, có thể đặt trùng cao điểm) [faults]
             │
runner: reset + seed → k6 → bật/tắt lỗi → gate → export → kiểm chất lượng
        → RunGroundTruth → feature → ledger                              [experiments]
             │
aiops-training analyze (một lệnh, 15 bước):                            [training]
   feature 30s/15s → 4 detector → incident → graph động
   → engine R(s)=0,30A+0,20T+0,20P+0,20E+0,10V → RcaIncidentResult (+ 7 baseline)
             │
bộ chấm: phát hiện (precision, recall, báo động giả/giờ, độ trễ)
         RCA (Top-1, Top-3, MRR toàn trình; bootstrap; McNemar; Holm)
         so ghép cặp E3/E5
```

Mọi bước có version, cấu hình có sha256, và từ 02/12 đã bị khóa bằng freeze manifest.

## 5. Số liệu chính tính tới nay

> Đây là số của **pilot, validation, demo**. Validation chỉ có 4 run lỗi, nên các số này dùng để **chọn cấu hình**, không phải kết quả cuối. Kết quả cuối là của 22 run test: đã chấm (artifact ở `evaluations/final-test-v1/`) nhưng chưa đọc, tuần 20 viết bảng.

### 5.1. Workload bán thực (góp ý giữa kỳ thứ hai)

| Hạng mục | Số liệu |
| --- | --- |
| Log Moodle Unistudium 2022 | 1.234 người, 208.109 sự kiện, 91 ngày; **95,2%** số dòng ánh xạ được sang API của LMS |
| Phiên học | 34.247 phiên có thao tác; đoạn xây 24.538 phiên, đoạn giữ kín (hold-out, ngày 60–90) 9.709 phiên |
| Kiểm chứng độ thực v1 (ngưỡng cứng JSD/KS/trung vị) | Bán thực đạt **6/7** tiêu chí; mức 2 thuần 1/7; mức 1 0/7. Tiêu chí trượt duy nhất của bán thực (thời lượng phiên) cũng trượt khi so hai nửa của chính log thật |
| Kiểm chứng độ thực v2 (so với dao động giữa các nhóm ngày thật, đăng ký trước) | **10/10** run train/validation đạt v2 (0/10 đạt v1) → được viết "giống thật theo v2" kèm 4 giới hạn |
| Độ thực trên 22 run test (task-06, theo bản đăng ký mục 4) | v2 **21/22** (run khỏe 6/6, run lỗi 15/16), v1 0/22. Run trượt là C2 cao điểm: lỗi làm 46% phiên học viên dừng sớm. Giới hạn mới: kế hoạch test nhóm 1 có 2/4 ngày đã xem ở `r2`, kế hoạch spike test có 1/4 ngày đã xem |
| Điểm gãy tải | LMS chưa gãy tới ít nhất 5,6 phiên/giây (cận dưới; thứ gãy trước là công cụ đo); profile `normal-mixed` đỉnh 1,18, `healthy-spike` đỉnh 4,3 phiên/giây, nằm dưới giới hạn an toàn |

### 5.2. Bốn case lỗi sau pilot

| Case | Gây lỗi | Đáp án | Điều đo được khác thiết kế ban đầu |
| --- | --- | --- | --- |
| C2 | Chèn trễ 200 ms giữa `course` và PostgreSQL | `course` | Lộ sau khoảng 10 giây; trùng cao điểm thì cạn pool, 75–81% request lỗi 504 |
| C3 | LLM stub chậm 30 ± 5 giây, kéo dài 900 giây | `ai` | Job vẫn **hoàn tất** (không `FAILED`, không `WORKER_INTERRUPTED`); triệu chứng chỉ lộ khi có job AI đến (độ trễ 275–305 giây) |
| C4 | Chèn trễ 300 ms giữa `media` và MinIO | `media` | Bỏ chuỗi "job dọn media xóa tệp" khỏi mô tả; triệu chứng ngoài đường request là `media-worker` tạo thumbnail chậm (100–155 giây) |
| C6 | `docker pause identity` 300 giây, token dịch vụ sống 60 giây | `identity` | Khoảng yên lặng thật chỉ **10–20 giây** (không phải 70–74 giây như lần smoke cũ) |

### 5.3. Phát hiện bất thường (validation, 4 run lỗi + run khỏe)

- Cả 4 detector (ngưỡng tĩnh, robust z, Isolation Forest, `fused`) bắt **4/4** lỗi; không ai báo động giả trong đoạn cao điểm.
- Isolation Forest có 1 báo động giả (0,28 lần/giờ). Phát hiện phụ: Isolation Forest có "trần điểm" theo service (ví dụ `scheduler` luôn 0,5), nên vài service không thể bị nó báo.
- Độ trễ phát hiện: C2 61–76 giây, C6 63–78 giây, C4 117 giây, C3 737 giây (vì phải chờ job AI đến).
- Đã khóa: `fused` (trọng số bằng nhau, ngưỡng phân vị 99,9%), cửa sổ 30 giây, mở incident sau 4 cửa sổ liên tiếp, được báo trễ tối đa 75 giây.

### 5.4. Khoanh vùng nguyên nhân (Top-1 trên 4 run lỗi)

| Phương pháp | Validation | Demo M4 |
| --- | ---: | ---: |
| **Engine đề xuất** | **4/4** | **4/4** |
| `base-manual-auto` (mô phỏng kỹ sư, 3–5 thứ phải mở, chạy 0,26–0,38 giây) | 4/4 | 4/4 |
| Max anomaly, Earliest anomaly, Graph-aware simple, ngưỡng tĩnh | 3/4 | 3/4 |
| SimpleRCA (Fang 2025) | 3/4 | 2/4 |
| BARO (Pham 2024) | 2/4 | 1/4 |
| Xếp hạng hằng / ngẫu nhiên | 1/4 / 0/4 | — |

Điểm yếu nói thẳng: engine chỉ khác các baseline dựa trên điểm bất thường ở **C3**, và thắng C3 nhờ bảng quy về chủ sở hữu (`ai-worker` → `ai`) với **một tín hiệu duy nhất**, cách biệt điểm chỉ 0,10. Ở demo C6, thành phần P (khớp hướng lan truyền) bằng 0; đã soát và kết luận đúng thiết kế (file [`17`](17-week-19-freeze-and-preregistration.md) mục 2).

### 5.5. Hạ tầng thí nghiệm

- Một run 48 phút tải + reset/export, tổng khoảng 1 giờ (run cao điểm tới khoảng 2,3 giờ).
- Pipeline phân tích khoảng 1 phút sau khi có telemetry; export từ kho mất 11–15 phút (demo).
- Chạy lại 8 tổ hợp đã khóa trên validation: 64/64 kết quả **trùng từng byte** (tái lập được).
- BARO tái lập đúng số đã công bố trên benchmark RCAEval RE2-TT (90 case, độ chính xác hạng 1 là 0,667), chứng tỏ cài đặt BARO đúng.
- Campaign test: 22 run tuần tự khoảng 29 giờ máy; export trace độ phủ 0,991–0,998; runner tự export lại 5 run cao điểm khi Tempo trả lỗi.
- Thủ tục chấm trên 22 run: phần `prepare` khoảng 2 giờ 15 phút (118 lần `analyze`), chấm E1–E5 khoảng 2 phút; đo lúc máy bận, chỉ để tham khảo vận hành, không dùng cho RQ5/E4. Chạy lại một run và chấm lại cho kết quả chấm trùng (chỉ khác số đo thời gian, bộ nhớ và sha256 suy từ manifest).

## 6. Hai góp ý giữa kỳ đã được trả lời tới đâu

| Góp ý | Đã làm | Còn chờ |
| --- | --- | --- |
| **"Traffic phải giống người dùng thật"** | Học viên dùng **phiên thật** phát lại từ log Moodle (mức 2+), giảng viên/admin/job dùng mô hình hành vi (mức 2), mức 1 giữ làm mốc. Kiểm chứng bằng hold-out, so ba nguồn tải: bán thực gần log thật nhất (6/7 so với 1/7 và 0/7). Tiêu chí v2 đăng ký trước, 10/10 run đạt | Đã kiểm trên 22 run test: v2 21/22, run khỏe 6/6 (task-06). Mức 3 (AI agent đóng vai người dùng) chỉ làm dạng offline, là Stretch, chưa làm |
| **"Thủ công vẫn tìm ra, AI giúp gì?"** | Không hứa "AI thắng mọi case" (nghiên cứu cho thấy baseline đơn giản rất mạnh). So với 7 baseline, trong đó 2 baseline đã công bố. Validation xác nhận: khi đủ telemetry, `base-manual-auto` cũng đúng 4/4. Vì vậy giả thuyết chính được **đăng ký trước** là E3: engine hơn quy trình thủ công khi quan sát thiếu | **Tuần 20:** trên artifact đầy đủ cả hai 16/16 (không có cặp bất đồng); giả thuyết chính E3 không đạt (b = 1, c = 0); E4 mô tả; case study C6 ([`20`](20-week-20-final-test-results.md)) |

## 7. Bộ bằng chứng E1–E8: trạng thái

| | Nội dung | Mức | Đã có | Cách báo cáo (đã đăng ký) |
| --- | --- | --- | --- | --- |
| E1 | Detector học máy vs ngưỡng tĩnh dưới tải bán thực | MVP | Bộ chấm, cấu hình đã khóa, số validation | Chỉ mô tả, có khoảng tin cậy |
| E2 | Bảng chính: engine vs các baseline | MVP | 7 baseline, bộ chấm, số validation/demo | McNemar, họ 4 phép so (ngưỡng tĩnh, Max anomaly, SimpleRCA, BARO) |
| E3 | Quan sát thiếu (6 biến thể) | MVP | Bộ biến đổi, phép so ghép cặp, chạy thử trên 1 run pilot | **Giả thuyết chính**: engine > `base-manual-auto` ở 10% trace và mất trace |
| E4 | Chi phí chẩn đoán | MVP | Đếm thứ phải mở của `base-manual-auto` (3–5) | Chỉ mô tả |
| E5 | Ablation 5 điều kiện | MVP | 4 config ablation + engine trên robust z | McNemar, họ 5 phép so |
| E6 | Benchmark công khai RCAEval | Target | Tái lập BARO (0,667) | Ngoài giả thuyết; chạy engine trên RCAEval chưa làm |
| E7 | Thử nghiệm người | — | **Không áp dụng** (không tìm được người tham gia hợp lệ) | Ghi là giới hạn |
| E8 | Case study C6 | MVP | Run đã chọn trước: `test-c6-normal-mixed-r2` | Mô tả |

Sau tuần 19: artifact chấm E1–E5 trên 22 run test đã sinh với lineage `599f9a0` (task-06), chưa đọc; chi tiết ở [`19`](19-week-19-test-campaign-and-analysis.md) mục 4.

**Sau tuần 20 (07/12/2026):** E1–E5 và E8 đã báo cáo. E2 đạt ở 2/4 phép so (SimpleRCA, BARO); E3 và E5 không đạt; E1, E4 mô tả; E6 không làm ở tuần 21 (Target); E8 case study C6 đã viết. Bảng đầy đủ ở [`20`](20-week-20-final-test-results.md) mục 8.

**Sau tuần 21 (07/12/2026):** các lần trượt của E2, E3, E5 đã có cơ chế hoặc ghi rõ chỗ chưa kiểm được (findings mục 5.2); bằng chứng là phát lại có đo hoặc đo trực tiếp dữ liệu đã niêm phong. Gate M5 đạt theo kiểm của task-04, Bách xác nhận ngày 08/12/2026; mọi bằng chứng đóng băng trong gói `final-results-v1`. Bảng ở [`21`](21-week-21-error-analysis-and-freeze.md) mục 7.

## 8. Những quyết định và thay đổi lớn so với kế hoạch

- **Không nén lịch** (Bách quyết 19/11/2026): MVP làm đầy đủ, giữ `R = 5`, không cắt case.
- **E7 ra khỏi kế hoạch** (19/11, xác nhận 02/12).
- **Lịch bắt đầu phiên theo giờ thật của log** thay cho mô hình Poisson (18/11), để giữ đúng nhịp thật.
- **Tiêu chí độ thực v2** (so với dao động tự nhiên của log thật), vì ngưỡng cứng v1 trượt ngay cả khi so hai nửa của log thật.
- **Cửa sổ 30 giây** thay cho 60 giây, vì C2, C6 lộ sau 10–20 giây; cửa sổ dài làm loãng triệu chứng.
- **Mô tả lại C3, C4** theo số đo pilot (C3 job vẫn hoàn tất; C4 bỏ chuỗi job dọn media).
- **Gộp incident chỉ theo thời gian**, đồ thị chỉ dùng cho bước xếp hạng (để so có/không đồ thị trên cùng incident).
- **Luật quy về chủ sở hữu dùng chung** cho engine và `base-manual-auto` (C3: `ai-llm-provider` → `ai`), để engine không thắng nhờ quy ước.
- **Bộ test mới `dataset-v1`**: lần lặp 5 của mỗi case đặt lỗi trùng cao điểm `healthy-spike`; 3 run khỏe mỗi profile.
- **E3 thành giả thuyết chính** của luận điểm "engine hơn thủ công".
- **Task-06 chạy trọn thủ tục E1–E5** (card ghi không chạy E3/E5): script niêm phong là một khối, tách ra phải sửa sau niêm phong; kết quả để tuần 20 đọc.

## 9. Điểm yếu và rủi ro sẽ nói thẳng

1. **Mẫu nhỏ và không độc lập:** 16 run lỗi test, nhiều run dùng cùng kế hoạch phiên và lịch lỗi; p và khoảng tin cậy có thể lạc quan. Đã công bố trước.
2. **Lực kiểm định thấp:** E3 cần ít nhất 7 cặp bất đồng cùng chiều, E2 và E5 cần 8. Không đạt thì viết "không đủ bằng chứng", không viết "ngang".
3. **Engine chưa tách được khỏi các baseline mạnh khi đủ telemetry** (validation và demo đều 4/4 như `base-manual-auto`). **Trên test (tuần 20):** engine và `base-manual-auto` cùng 16/16, không có cặp bất đồng; so với ngưỡng tĩnh và Max anomaly chỉ khác ở C3, không đủ bằng chứng; giả thuyết chính E3 không đạt (b = 1, c = 0).
4. **C3 dựa vào một tín hiệu duy nhất**; **P của C6 có thể bằng 0**, nên phép thử "bỏ đồ thị" ở C6 có thể không thấy khác biệt. **Trên test:** tắt đồ thị không đổi C6 nhưng làm trượt cả 4 run C3; ở run case study C6, P = 1. **Tuần 21 đã kiểm** ([`21`](21-week-21-error-analysis-and-freeze.md) mục 2, 3): C3 đúng nhờ cả E lẫn P (không khác validation; bản đăng ký tóm tắt sai), biên của engine ở C3 là một mũi tên dựng từ 1–3 trace; P = 1 của C6 ở validation không phụ thuộc biên 15 s.
5. **Tự ra đề, tự chấm:** giảm bằng đăng ký trước, baseline đã công bố, tái lập BARO trên RCAEval; vẫn là giới hạn.
6. **Không có thử nghiệm người** (E7), nên không so được thời gian với người thật; chỉ có E4 và mô tả định tính.
7. **Gate R điều kiện 5** vẫn mở.
8. **Vận hành:** campaign đã xong (một run bị ngắt, thay theo luật 8.6). Ở task-06 có hai lần chạy chồng việc; đã chạy lại và chứng minh output không đổi, nhưng thời gian đo được không dùng cho RQ5.
9. **Ngày log trùng dữ liệu phát triển:** kế hoạch test nhóm 1 có 2/4 ngày trùng kế hoạch `moodle-normal-mixed-k4-v1`, vừa đã chấm độ thực ở `r2`, vừa là nền tải của run pilot phát triển engine, chạy thử E3 và demo M4; spike test có 1/4 ngày trùng. Detector và baseline không fit trên ngày test, nhưng nền tải của 13 run test không hoàn toàn mới; mức ảnh hưởng chưa đo. Phần nhóm 1 chưa có trong 15 điểm công bố trước, phải nêu khi viết kết quả ([sanity check](../architecture/final-test-sanity-check-v1.md) mục 6).

## 10. Việc tiếp theo

| Khi nào | Việc |
| --- | --- |
| Tuần 20 | **Đã xong 07/12/2026** (PR #145–#150): đọc artifact, E1–E5, E8, benchmark thời gian chạy; xem [`20`](20-week-20-final-test-results.md) |
| Tuần 21 (M5) | **Đã xong 07/12/2026** (PR #153–#157): phát lại có đo, error analysis, findings và limitations, Gate M5 (đạt theo kiểm của task-04), gói `final-results-v1`; xem [`21`](21-week-21-error-analysis-and-freeze.md). E6, C1, C5, C7 không làm |
| Tuần 22 | **Đã xong phần task 09/12/2026** (PR #160–#165): mốc phát hành, runbook, kịch bản demo, tài liệu hệ thống, đề cương báo cáo, trích dẫn, công cụ số liệu; xem [`22`](22-week-22-release-and-thesis-preparation.md). Các chương báo cáo dời tới khi có mẫu LaTeX |
| Tuần 23 (M6) | Viết các chương khi có mẫu, review chéo báo cáo, slide, buổi tập có bấm giờ và video demo, Gate M6, tag `v1.0` (chờ Bách đồng ý) |
| Tuần 24 | Dự phòng |
| Khi hoàn thiện đồ án (Bách quyết 08/12/2026) | Gate R điều kiện 5: Bách tự dựng stack theo [`06`](06-stack-and-workflows-guide.md) và tự giải thích W1–W7 |

## 11. Gợi ý dàn ý buổi báo cáo tiến độ (khoảng 12 slide)

1. **Nhắc lại đề tài và hai góp ý giữa kỳ** (1 slide).
2. **Lộ trình đã đi**: bảng mục 2 rút gọn, nhấn 69 PR, các mốc đã đạt (M3, M4, freeze, campaign test).
3. **Kiến trúc dây chuyền**: sơ đồ mục 4.
4. **Workload bán thực**: log Moodle → phiên → phát lại; số 95,2%; ba nguồn tải so với hold-out (6/7, 1/7, 0/7); vì sao có tiêu chí v2.
5. **Bốn case lỗi và điều pilot dạy**: bảng mục 5.2 (đặc biệt C6 10–20 giây, C3 job vẫn hoàn tất).
6. **Chống lộ đề**: chia theo run, fit chỉ trên run khỏe, cắt dữ liệu theo độ trễ thu thập, `check-leakage`.
7. **Phát hiện bất thường**: 4 detector, cửa sổ 30 giây, số validation mục 5.3.
8. **Khoanh vùng nguyên nhân**: 5 thành phần điểm (ví von "thám tử"), bảng mục 5.4, nói thẳng chỗ ngang `base-manual-auto`.
9. **Vì sao E3 là giả thuyết chính**: thực tế production lấy mẫu trace; khi chỉ còn 10% trace hoặc mất trace, quy trình thủ công dựa trace gặp khó.
10. **Niêm phong và đăng ký trước**: freeze manifest, kiểm hai pha, tiêu chí đạt/không đạt, 15 điểm công bố trước.
11. **Kết quả thi thật và sắp tới**: 22/22 slot, soát đạt (file 19); kết quả E1–E5, E8 (file 20): E2 đạt với SimpleRCA, BARO; E3, E5 không đạt; phân tích lỗi, Gate M5 và đóng băng kết quả (file 21); tuần 22–23.
12. **Rủi ro và điểm yếu**: mục 9 rút gọn.

## 12. Câu dễ bị hỏi trong buổi báo cáo

1. **"Engine có hơn cách thủ công không?"** Khi telemetry đầy đủ thì chưa: trên validation và demo cả hai cùng đúng 4/4, vì trace đã nối xuyên hàng đợi và quy trình thủ công mô phỏng kỹ sư làm đúng bài. Nhóm đã đăng ký trước giả thuyết rằng engine hơn khi quan sát bị thiếu (E3). **Kết quả test (tuần 20):** trên artifact đầy đủ cả hai đúng 16/16; ở 10% trace và mất trace, b = 1, c = 0, nên không đủ bằng chứng để kết luận khác biệt; hai cách trượt gần như ở cùng các run (chủ yếu C3). Báo đúng như vậy.
2. **"Sao chắc không chỉnh cấu hình sau khi thấy điểm?"** Mọi cấu hình, code phân tích, giả thuyết đã khóa bằng sha256 trước run test đầu tiên; script kiểm được freeze; run test phải chạy trên đúng commit freeze; sổ ledger chỉ ghi thêm.
3. **"Traffic có thật không?"** Phiên học viên là phiên thật trong log Moodle công khai; đã so với phần log giữ kín, bán thực gần log thật nhất trong ba nguồn tải; ghi rõ giới hạn (một trường, 4 khóa, đã khuếch đại tải).
4. **"Phần học máy ở đâu?"** Detector không giám sát (Isolation Forest, thống kê robust) học "bình thường" từ run khỏe; ngưỡng và trọng số chọn trên validation theo danh sách ứng viên khai báo trước. Không học có nhãn vì chỉ có 20 run lỗi với 4 đáp án (dễ học thuộc) và quy chế cấm dùng run test để học.
5. **"16 run có đủ kết luận không?"** Không đủ cho kết luận mạnh; mọi số kèm khoảng tin cậy, kiểm định có hiệu chỉnh, và đã tính trước số cặp bất đồng tối thiểu. Không đạt thì nói "không đủ bằng chứng".
6. **"Sao bỏ thử nghiệm người?"** Không tìm được người tham gia hợp lệ (người chưa biết testbed) trước mốc niêm phong; ghi là giới hạn, bù một phần bằng E4.

---

## Tóm tắt

- Từ 17/11 tới 04/12/2026 đã làm xong phần việc tuần 13 → tuần 19 của plan, 69 PR; đạt Gate M3, Gate M4, niêm phong (`599f9a0`) và campaign test 22/22 slot.
- Có trọn dây chuyền: tải bán thực từ log Moodle → gây lỗi có đáp án → runner → export, kiểm chất lượng → feature → detector → incident → graph → engine + 7 baseline → bộ chấm.
- Số validation/demo: phát hiện 4/4; engine 4/4 ngang `base-manual-auto` 4/4; SimpleRCA, BARO thấp hơn. Đây là số để chọn cấu hình, chưa phải kết quả cuối.
- Giả thuyết chính đã đăng ký: E3 (engine hơn thủ công khi quan sát thiếu). E1, E4 chỉ mô tả; E7 không áp dụng.
- Campaign 22 run xong, thủ tục chấm đã chạy và soát đạt; artifact E1–E5 chưa đọc. Tuần 20 đọc và viết bảng theo luật đã đăng ký.

## Câu hỏi tự kiểm tra

1. Những mốc nào đã đạt tính tới 04/12/2026, và mốc nào còn điều kiện mở?
   <details><summary>Đáp án</summary>Gate M3, Gate M4, freeze (niêm phong, <code>599f9a0</code>) và campaign test cùng phần soát (22/22 slot). Gate R còn điều kiện 5 (Bách tự dựng stack và giải thích W1–W7).</details>

2. Vì sao số 4/4 của engine trên validation chưa được coi là kết quả?
   <details><summary>Đáp án</summary>Validation chỉ có 4 run lỗi và đã được dùng để chọn cấu hình; kết quả chính thức phải đo trên tập test chưa dùng, sau khi đã niêm phong.</details>

3. Vì sao giả thuyết chính lại là E3 chứ không phải E2?
   <details><summary>Đáp án</summary>Vì khi telemetry đầy đủ, <code>base-manual-auto</code> đã đúng 4/4; lợi thế có lý do để kỳ vọng nằm ở lúc quan sát thiếu (trace bị lấy mẫu hoặc mất), giống thực tế production.</details>

4. Hai góp ý giữa kỳ đã được trả lời bằng những bằng chứng nào?
   <details><summary>Đáp án</summary>Traffic: phiên học viên thật từ log Moodle, kiểm chứng hold-out so ba nguồn tải và tiêu chí v2 đăng ký trước. AI giúp gì: không hứa thắng mọi case; bảng chính với 7 baseline (2 baseline đã công bố), giả thuyết E3 đăng ký trước, E4 đếm thứ phải mở, E5 ablation, E8 case study.</details>

5. Kể ba điểm yếu phải nói trước trong buổi báo cáo.
   <details><summary>Đáp án</summary>Mẫu nhỏ và không độc lập; engine chưa tách được khỏi <code>base-manual-auto</code> khi đủ telemetry; C3 dựa vào một tín hiệu và P của C6 có thể bằng 0; không có thử nghiệm người.</details>
