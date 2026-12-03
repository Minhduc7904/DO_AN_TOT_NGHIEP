# Tuần 19: niêm phong cách chấm, đăng ký trước và chạy "kỳ thi thật"

> **File này giải thích gì:** những gì đã làm ở tuần 19 của plan, tính tới hết task-04 (cộng task-07 được thêm giữa tuần): hoàn tất code chấm trước khi niêm phong (task-01), soát nghi vấn lỗi engine ở C6 (task-02), bộ đề thi thật `dataset-v1` với 22 run và bản export trace v2 (task-03), runner tự kiểm trace sau export (task-07), và bản **đăng ký trước** cùng **freeze manifest** (task-04). Cuối file nói trạng thái task-05 (đang chạy campaign) và task-06 (chưa làm).
>
> **Nguồn gốc (canonical):**
>
> - [`../plan/weekly/week-19_2026-12-06_to_2026-12-12/weekly-overview.md`](../plan/weekly/week-19_2026-12-06_to_2026-12-12/weekly-overview.md) và các card task-01 → task-07
> - [`../architecture/final-test-preregistration-v1.md`](../architecture/final-test-preregistration-v1.md) (bản đăng ký trước, **đã đóng băng**)
> - [`../architecture/dataset-v1.md`](../architecture/dataset-v1.md), [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md) mục 6.3, 6.4, 8.6, 13
> - Code: [`../../../aiops-platform/experiments/freeze/`](../../../aiops-platform/experiments/freeze/) (`final-test-freeze-v1.json`, `freeze.mjs`, `final-analysis.sh`), [`../../../aiops-platform/experiments/README.md`](../../../aiops-platform/experiments/README.md) (mục kiểm trace sau export), `aiops-platform/training/evaluation/rca/variants.py`, `aiops-platform/training/evaluations/e3-pilot-dryrun-v1/README.md`, `aiops-platform/training/evaluations/trace-export-v2-pilot/`
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng. Riêng bản đăng ký trước và evaluation protocol đã **đóng băng** từ `599f9a0`: mọi thay đổi sau đó phải thành phiên bản mới.
>
> **Trạng thái tại:** 03/12/2026. Task-01, 02, 03, 07, 04 đã merge vào `main` ngày 02/12/2026 (sớm hơn lịch canonical 06/12–12/12); task-05 đang chạy; task-06 chưa làm.

Đọc trước: [`07-experiment-concepts.md`](07-experiment-concepts.md) mục 9 (campaign, chia dữ liệu), [`14-week-16-anomaly-detection.md`](14-week-16-anomaly-detection.md) (detector `fused`), [`15-week-17-graph-and-rca-baselines.md`](15-week-17-graph-and-rca-baselines.md) (các baseline), [`16-week-18-rca-engine-and-m4.md`](16-week-18-rca-engine-and-m4.md) (engine, biến thể E3).

---

## 0. Đọc nhanh trong một phút

Tuần 19 là lúc **niêm phong đề thi và barem chấm** trước khi thi thật. Đến tuần 18, mọi thứ cần cho phép chấm đã có (detector, engine, baseline, harness) và đã được chọn trên tập validation. Nếu bây giờ chạy run test, xem điểm, rồi quay lại chỉnh một chút cho đẹp, thì cả kết quả mất giá trị. Vì vậy trước run test đầu tiên phải:

1. **Viết nốt code chấm** còn thiếu (phép so ghép cặp cho E3, E5), để tuần 20 chỉ chạy lệnh, không viết code mới (task-01).
2. **Soát nghi vấn lỗi** của engine ở C6 trước khi khóa code (task-02: kết luận là đúng thiết kế, không sửa).
3. **Ra bộ đề thi thật**: 22 run, có run đặt lỗi đúng cao điểm tải, mỗi profile khỏe 3 run (task-03). Trong lúc đó phát hiện và sửa lỗi export trace ở cao điểm (export v2).
4. **Cho runner tự kiểm bài nộp**: export xong mà trace có vấn đề thì chờ rồi export lại một lần (task-07).
5. **Niêm phong**: một file máy đọc ghi dấu vân tay (sha256) của mọi cấu hình, code, dữ liệu; một bản **đăng ký trước** ghi giả thuyết, chỉ số, phép kiểm thống kê, tiêu chí đạt/không đạt (task-04). Thời điểm merge của PR này (`599f9a0`, 02/12/2026 18:12:52 +07:00) là mốc **`frozen_at`**: mọi run test phải bắt đầu sau mốc này.

```text
task-01 ─┐
task-02 ─┼─► task-07 ─► task-04 (freeze, 599f9a0) ─► task-05 (22 run, ~29 giờ máy) ─► task-06 (chạy pipeline + soát)
task-03 ─┘     (runner)      ↑ frozen_at                  đang chạy                         chưa làm
```

---

## 1. Task-01: viết nốt code chấm trước khi khóa (PR #135)

**Ý chính:** bản niêm phong ghim một commit "code phân tích". Code nào chưa có trước commit đó thì tuần 20 không được viết thêm. Vì vậy mọi phép so cần dùng ở tuần 20 phải có và đã được kiểm trước khi niêm phong.

Ba việc:

| Việc | Vì sao |
| --- | --- |
| Artifact chấm ghi **đường dẫn tương đối** thay vì đường dẫn tuyệt đối của máy chạy | Để người khác (hoặc máy khác) mở lại vẫn khớp; sha256 giữ nguyên |
| Lệnh chấm phát hiện lấy **trạng thái chất lượng từ chính dữ liệu được chấm** (tùy chọn `--quality-reports`) | Bản dữ liệu bị cắt bớt trace có chất lượng khác bản đầy đủ; nếu đọc phiếu chất lượng của bản đầy đủ thì bản cắt bớt "mượn" điểm chất lượng không phải của nó |
| Hai lệnh **so ghép cặp**: `compare-variants` và `compare-family` (config `rca-comparison.v1`) | Phép tính chính của E3 và E5 ở tuần 20 |

**So ghép cặp là gì.** Lấy cùng một run, chấm ở hai điều kiện (ví dụ dữ liệu đầy đủ và dữ liệu chỉ giữ 10% trace), rồi so. Vì là cùng run, khác biệt chỉ đến từ đúng một yếu tố đang thử. Giống cho cùng một học sinh làm cùng một đề hai lần, lần sau bị che bớt đề, xem điểm giảm bao nhiêu.

- `compare-variants`: **một phương pháp**, so bản đầy đủ (`rq4-full`) với một **họ biến thể khai báo trước**: họ `e3-telemetry` có 6 điều kiện quan sát thiếu, họ `e5-ablation` có 5 điều kiện bỏ bớt thành phần.
- `compare-family`: **hai phương pháp trong cùng một điều kiện**, ví dụ engine và `base-manual-auto` khi chỉ giữ 10% trace. Dùng cho giả thuyết chính E3 (mục 5).
- Luật "toàn trình" (end-to-end): run không phát hiện được incident, không có kết quả, hoặc kết luận "không đủ chứng cứ" đều **tính là trượt**, không được bỏ ra khỏi mẫu số.

**Không chạy trước trên validation.** Giả thuyết E3 phải viết **trước** khi thấy kết quả trên dữ liệu bị cắt bớt. Vì vậy task-01 chỉ chạy thử trên **một run pilot** (run C2 `pilot-c2-normal-mixed-s23-…`): 4 phương pháp × 6 biến thể = 48 bước, **48/48 chạy hết không lỗi**. Kết quả chạy thử:

- Ở mọi điều kiện, mọi phương pháp đặt đúng `course` lên hạng 1, **trừ** điều kiện bỏ toàn bộ metric (`rq4-drop-m`): detector `fused` không mở được incident nào nên mọi phương pháp trượt.
- `base-manual-auto` mở 3 trace + 2 metric. Khi bỏ toàn bộ trace (`rq4-drop-t`), nó lùi về xem dashboard độ trễ p95 và vẫn đúng sau 2 truy vấn metric.

Kết quả chạy thử này đã được **công bố trước** trong bản đăng ký (để không ai nói nhóm giấu điều đã biết). Lần chạy thử cũng bắt được một lỗi: `compare-variants` dừng khi một biến thể không có kết quả nào; đã sửa.

**Review** bằng agent riêng bắt 3 lỗi phải sửa (ví dụ: run vắng mặt ở biến thể bị tính trượt thay vì báo lỗi), đã sửa ở `3f67fc3`. Bằng chứng: chấm lại validation ra đúng số đã commit; test mới cho luật ghép cặp, họ hiệu chỉnh Holm, mức tối thiểu 7 cặp.

---

## 2. Task-02: vì sao điểm P của `identity` bằng 0 ở run demo C6 (PR #136)

**Bối cảnh.** Engine xếp hạng bằng `R(s) = 0,30·A + 0,20·T + 0,20·P + 0,20·E + 0,10·V` (chi tiết ở [`16`](16-week-18-rca-engine-and-m4.md)). **P** là "khớp hướng lan truyền": nghi phạm `s` được điểm P khi có triệu chứng ở service khác nằm **phía sau** `s` trên đồ thị và xuất hiện **sau** `s` theo thời gian. Ở run demo C6 (Gate M4), `identity` có P = 0; ở run validation C6 thì P = 1. Engine vẫn xếp `identity` hạng 1 (điểm 0,800) nhờ A, T, E, V. Câu hỏi: đây là **lỗi cài đặt** (phải sửa trước khi khóa code) hay **đúng thiết kế**?

**Luật đã ghi từ trước khi chấm validation.** Mỗi cửa sổ thời gian của `gateway` được quy theo tín hiệu mạnh nhất của nó (`top_key`). Nếu tín hiệu mạnh nhất là **cạnh gọi tới một ứng viên** (ví dụ độ trễ cạnh `gateway → identity`), cả cửa sổ đó được tính là bất thường **của ứng viên** (vào điểm A của nó), **không** còn là triệu chứng của `gateway`. Mục đích: không đếm một tín hiệu hai lần (vừa làm bằng chứng của nguyên nhân, vừa làm triệu chứng phía sau).

| Run | Cửa sổ `gateway` bất thường | Triệu chứng còn lại | P(`identity`) |
| --- | --- | --- | --- |
| Demo C6 | 4 cửa sổ, điểm 220–356; cả 4 có tín hiệu mạnh nhất là cạnh tới `identity` → quy hết về `identity` | không còn triệu chứng nào ở service khác | 0 (không có gì để "khớp hướng") |
| Validation C6 | Thêm 1 cửa sổ điểm rất thấp (2,91) với tín hiệu mạnh nhất là tỉ lệ log lỗi của chính `gateway` (không quy được) | `gateway` | 1 |

Ở validation, cửa sổ "may mắn" đó còn lệch `identity` đúng **15 giây**, bằng đúng biên cho phép của luật thời gian. Nghĩa là P = 1 ở validation là nhờ một chi tiết rất mong manh.

**Kết luận: đúng thiết kế, không sửa engine.** Code làm đúng luật đã ghi; tài liệu thiết kế (blueprint mục 12.5) không quy định cách quy cửa sổ `gateway`, nên đây là một quyết định cài đặt chứ không phải sai lệch. Đổi luật lúc này là **thay đổi thiết kế sau khi đã xem kết quả demo**, điều bị cấm; muốn đổi phải làm phiên bản engine mới và chọn lại trên validation. Một test mới cố định cả hai trường hợp (kể cả biên 15 giây).

**Hệ quả cần nhớ khi đọc kết quả tuần 20:**

- Ở C6, phép thử bỏ đồ thị (`e5-no-graph`) và câu hỏi RQ2 ("đồ thị có giúp không") **có thể không thấy khác biệt**, vì P vốn đã bằng 0. Điều này đã được công bố trước trong bản đăng ký (mục 7) và trong phần case study E8.
- Giả thuyết cũ "H2: đồ thị giúp tách nguyên nhân khỏi triệu chứng ở C6" ([`08`](08-ai-rca-design.md) mục 6) nay đáng ngờ.

---

## 3. Task-03: bộ đề thi thật `dataset-v1` và export trace v2 (PR #137)

### 3.1. 22 "chỗ ngồi" của kỳ thi thật

**Ý chính:** "slot" là một chỗ ngồi đã khai báo trước (case nào, lần lặp nào, profile tải nào, seed nào, lịch bật/tắt lỗi lúc nào); "run" là một lần chạy thật vào chỗ đó. Bộ đề mới nằm ở `aiops-platform/experiments/datasets/dataset-v1.json`, sinh bằng script `build-dataset-v1.mjs` (có chế độ `--check` để so file đã commit với bản sinh lại).

| Nhóm | Số slot | Profile tải | Seed | Lịch lỗi (giây tính từ đầu run) |
| --- | ---: | --- | --- | --- |
| Lỗi, lần lặp 2–4 của C2, C3, C4, C6 | 12 | `normal-mixed` (ngày học thường) | 3001, 3002, 3003 | Bật ở giây 1080; tắt ở 1680 (C2, C4), 1980 (C3), 1380 (C6) |
| Lỗi, lần lặp 5, **trùng cao điểm** | 4 | `healthy-spike` (ngày sát hạn quiz), đặt lỗi đúng đoạn đông nhất (`align_peak`) | 3004 | C2, C4: 1530–2130 (1.652 phiên học trong đoạn lỗi); C3: 1200–2100 (2.354 phiên); C6: 1530–1830 (873 phiên) |
| Khỏe `normal-mixed` | 3 | 3 kế hoạch phiên khác nhau | 3005, 3007, 3008 | — |
| Khỏe `healthy-spike` | 3 | cùng một kế hoạch | 3006, 3009, 3010 | — |

Tổng: **16 run có lỗi + 6 run khỏe = 22 run**. `K = 4` case, `R = 5` lần lặp (lần 1 đã dùng ở validation, lần 2–5 ở test). Tập train và validation **giữ nguyên từng byte** so với `dataset-v0` (kiểm bằng sha256 qua trường `supersedes`); file `dataset-v0.json` không bị sửa vì sha256 của nó đã nằm trong sổ chọn cấu hình.

**Vì sao đổi so với kế hoạch test cũ (quyết định 25/11/2026):**

- **Slot trùng cao điểm.** Bộ test cũ không có run nào đặt lỗi đúng cao điểm. Trên validation, cả 4 detector đều bắt được 4/4 lỗi, nhiều lựa chọn phải phân xử bằng luật hòa, nên kết quả test có nguy cơ "ai cũng điểm tối đa". Trên profile `normal-mixed`, lịch lỗi mặc định đã phủ gần hết đoạn đông nhất (459/483 phiên), nên "đặt đúng cao điểm" trên profile này gần như không đổi gì. Cao điểm thật nằm ở `healthy-spike`: đoạn 10 phút đông nhất có 1.659 phiên, khoảng **3,4 lần**. Vì vậy chuyển lần lặp 5 của mỗi case sang `healthy-spike`; không thêm run.
- **3 run khỏe mỗi profile thay vì 1.** Với 1 run mỗi profile chỉ có khoảng 1,4 giờ chạy khỏe; trên validation số báo động giả là 0–1 trong 3,54 giờ, mẫu số quá nhỏ nên khoảng tin cậy rất rộng. Thêm 4 run khỏe tốn thêm khoảng 5 giờ máy; campaign thành 22 run, khoảng **29 giờ máy**.

**Hai kế hoạch phiên `normal-mixed` mới.** Mỗi kế hoạch là 4 ngày log Moodle được chọn theo luật cố định (gần trung vị số phiên mỗi ngày của nhóm ngày test, 308,5 phiên/ngày).

| Kế hoạch | Ngày log | Số phiên | Đỉnh (phiên/giây) | Giới hạn 1,96 | Độ thực v2 |
| --- | --- | ---: | ---: | --- | --- |
| Nhóm 1 (kế hoạch cũ) | 30, 43, 35, 28 | 1.151 | 1,22 | đạt | đạt |
| Nhóm 2 | 58, 4, 23, 21 | 1.283 | 1,35 | đạt | đạt |
| Nhóm 3 | 55, 3, 34, 53 | 1.260 | **1,98** | **vượt 1%** | đạt |

Nhóm 3 vượt giới hạn tải một chút (giới hạn 1,96 phiên/giây chốt từ phép đo "điểm gãy tải" ở tuần 15). Nhóm **không đổi luật chọn ngày sau khi đã thấy số**, mà giữ kế hoạch như một **ngoại lệ có điều kiện**: run khỏe dùng nhóm 3 (`test-healthy-normal-mixed-3`) phải đạt tiêu chí "khỏe" (không tự sinh lỗi vì quá tải).

Script kiểm bộ đề `check-dataset.mjs` được bổ sung luật: case thiếu lần lặp, slot cao điểm không ở `healthy-spike`, hai run khỏe dùng chung seed, run test không dùng export trace v2, lịch lỗi thật khác lịch khai báo… đều là lỗi.

### 3.2. Lỗi export trace ở cao điểm và bản export v2

**Vấn đề đã biết từ tuần 15.** Run pilot C2 trên cao điểm bị mất khoảng 31% trace khi export. Luật nhận run (protocol mục 6.1.1) chỉ nhận run lỗi có **độ phủ trace ≥ 0,98** (tải về được ít nhất 98% số trace cần) và không bỏ trace vì hết "ngân sách" tải. Cả 4 slot cao điểm đều có nguy cơ trượt luật này. Nhóm khai báo **trước khi chạy pilot** ba nhánh xử lý: đạt thì giữ; không đạt vì giới hạn tìm kiếm của Tempo thì sửa export; vẫn không đạt thì đổi luật và chấp nhận mẫu còn 12 run lỗi.

**Run pilot cao điểm** (`pilot-c2-healthy-spike-peak-s51-trace`, 02/12/2026, khoảng 1 giờ 42 phút, 50.770 request): ground truth hợp lệ, Gate M3 6/6. Nhưng export:

| Export | Lát thời gian bị cắt kết quả | Trace tải được | Độ phủ | Chất lượng |
| --- | ---: | ---: | ---: | --- |
| v1 (ngay sau run) | 290 | 35.697 | **0,703** | `partial`: bị loại khỏi các phép chấm dùng trace |
| v2 (khoảng 1,5 giờ sau run) | 0 (gọi lại 290 lát) | 50.648 | **0,998** | `pass` |

**Nguyên nhân, nói đơn giản.** Exporter hỏi Tempo (kho trace) theo từng lát thời gian, mỗi lần Tempo trả **tối đa 1.000 trace**. Ở C2 cao điểm, pool kết nối của `course` cạn, request treo hàng phút nên trace rất dài. Tempo trả mọi trace **chồng lên** lát thời gian, không chỉ trace bắt đầu trong lát: một lát 2 giây có tới 4.238 trace chồng lên, dù chỉ 111 trace bắt đầu trong lát đó. Giới hạn 1.000 cắt ngẫu nhiên một phần; lát 2 giây đã là nhỏ nhất nên chia nhỏ tiếp không giúp.

**Cách sửa (`tempo-export.v2`).** Khi lát nhỏ nhất vẫn chạm giới hạn 1.000, gọi lại đúng lát đó với giới hạn 20.000 rồi gộp kết quả; nếu lần gọi lại lỗi thì giữ kết quả lần đầu. Kiểm chứng: khi không chạm giới hạn, v2 cho kết quả trùng v1 (log trùng 123.183 dòng, metric trùng 2.083.658 mẫu); mọi trace v1 có trong v2; Tempo không bị khởi động lại vì hết bộ nhớ.

**Hai giới hạn đã công bố:**

- Bằng chứng v2 lấy từ lần export **1,5 giờ sau run**, còn trong campaign export chạy **ngay sau run** khi dữ liệu còn ở bộ nhớ của Tempo. Đây là lý do sinh ra task-07.
- Tập train và validation export bằng v1 (độ phủ 0,989–0,996), tập test bằng v2. Không export lại train/validation được vì Tempo chỉ giữ dữ liệu 24 giờ.

---

## 4. Task-07: runner tự kiểm trace ngay sau export (PR #138)

**Vấn đề.** Luật cũ "export lỗi thì export lại trong 24 giờ" không dùng được khi campaign chạy liền 22 run: run sau sẽ **reset stack** (xóa sạch dữ liệu) trước khi kịp export lại run trước.

**Cách làm.** Ngay sau bước kiểm chất lượng, runner tự **xếp bậc** bản export, **chỉ dựa trên thống kê của chính việc export** (không nhìn kết quả phát hiện hay RCA, để không thể "chọn bản cho điểm đẹp"):

| Bậc | Điều kiện | Hệ quả |
| --- | --- | --- |
| 3 | Metric hoặc log lỗi/rỗng | Run không được nhận |
| 2 | Trace lỗi/thiếu, hoặc độ phủ < 0,98 | Loại khỏi các phép chấm dùng trace |
| 1 | Chỉ còn vài lát tìm kiếm bị cắt | |
| 0 | Sạch | |

Bậc lớn hơn 0 thì runner **chờ 600 giây**, export lại **một lần**, rồi chọn theo luật viết sẵn: bậc thấp hơn thắng; cùng bậc thì độ phủ cao hơn thắng; hòa hoặc không so được thì **giữ bản đầu**. Bản không dùng vẫn được giữ trong thư mục `unused-export/`. Mọi run ghi kết quả kiểm vào `artifacts.trace_check`, sổ ledger ghi `trace_recheck`. Ở cao điểm, nếu phải export lại thì tốn thêm khoảng 10 phút chờ + 60–80 phút export.

**Phát hiện bất ngờ khi review.** Một lỗi có từ trước: runner ghi mốc "bắt đầu export" sớm hơn mốc mà exporter ghi, nên lệnh kiểm chống lộ đề `check-leakage` sẽ báo lỗi ở **mọi run test**. Sửa: lấy mốc **sớm nhất** trong hai nguồn. Mười run train/validation chỉ có một nguồn mốc nên không bị ảnh hưởng. Nếu không bắt được ở đây, lỗi này sẽ lộ ra giữa campaign.

---

## 5. Task-04: niêm phong và đăng ký trước (PR #139)

### 5.1. Freeze manifest: biên bản niêm phong máy đọc

**Ý chính:** file `aiops-platform/experiments/freeze/final-test-freeze-v1.json` liệt kê **15 nhóm** thứ bị khóa, mỗi thứ kèm đường dẫn, phiên bản và **sha256** (dấu vân tay của file: sửa một byte là dấu vân tay đổi). Lệnh `freeze.mjs check` so lại dấu vân tay và báo lỗi nếu có gì bị sửa.

Các nhóm bị khóa: protocol và bản đăng ký; bộ đề (dataset-v1, spec từng run); case (`K = 4`, `R = 5`, slot cao điểm); workload (tham số, file phiên Moodle, 4 kế hoạch test, luật seed, luật chọn ngày); fault manifest; tập ứng viên; feature; detector; RCA; biến thể suy giảm E3; luật nhận run; cách chấm; môi trường Python (`pyproject.toml`, `uv.lock`); thử nghiệm người (ghi "không áp dụng"); định dạng kết quả. Có thêm danh sách 5 file **cố ý không khóa** kèm lý do (ví dụ config phát triển của detector).

**Cấu hình chính đã khóa:**

| Phần | Phiên bản | Giá trị chính |
| --- | --- | --- |
| Feature | feature v1, bộ lọc nhiễu `noise.v1` | Cửa sổ **30 giây**, bước 15 giây |
| Detector | `detector-e1.v1` | `fused` (gộp 3 nguồn, trọng số 1/3), ngưỡng 1,7691 (phân vị 99,9% trên run khỏe); ngưỡng tĩnh `loose`; robust z-score ngưỡng 5; Isolation Forest ngưỡng 0,78, 200 cây |
| Incident | `incident-e1.v1` | Mở khi vượt ngưỡng 4 cửa sổ liên tiếp; gộp nếu cách nhau ≤ 300 giây; đóng sau 3 cửa sổ hồi; được báo trễ tối đa 30 + 3 × 15 = **75 giây** |
| RCA engine | `rca-engine.v1` | A 0,30; T 0,20; P 0,20; E 0,20; V 0,10; đường lan dài tối đa 2 bước |
| Baseline | `rca-e2.v1` | `base-manual-auto` (trace "chậm" khi ≥ 1000 ms, mở tối đa 10 trace); SimpleRCA (k-sigma 2, đoạn tham chiếu 600 giây); BARO (600 giây); Graph-aware simple; Max/Earliest anomaly; ngưỡng tĩnh |
| Chấm | `detection-evaluation.v1`, `rca-evaluation.v1`, `rca-comparison.v1` | Bootstrap 10.000 lần, seed cố định; McNemar exact hai phía; hiệu chỉnh Holm |
| Suy giảm E3 | `degradation.v1` | Giữ 50% hoặc 10% trace (giữ/bỏ cả trace), log mất `trace_id`, bỏ hẳn metric/trace/log; seed 20261201 |
| Export | `tempo-export.v2` + kiểm trace sau export (chờ 600 giây) | |

### 5.2. Kiểm hai pha: sau niêm phong chỉ được ghi bài làm

- `analysis_code_commit` = `7bf5194` (code phân tích cuối cùng, sau task-01, 02, 03, 07).
- `frozen_at` = merge commit của PR freeze, `599f9a0`.
- **Pha A** (`7bf5194` → `599f9a0`): chỉ được sửa `docs/` và thư mục `freeze/`.
- **Pha B** (sau `599f9a0`): chỉ được ghi thêm sổ ledger, gắn `run_id` vào bộ đề, ghi kết quả chấm vào `training/evaluations/final-test-v1/`, thêm spec run thay. **Sửa code hay cấu hình là lỗi.**
- Bản đăng ký và protocol là **tài liệu đóng băng**: sửa sau freeze là lỗi; thay đổi bắt buộc phải thành `final-test-preregistration-v2` và báo cáo như một sai lệch.
- Run test chỉ hợp lệ khi chạy trên code sạch (`code_dirty = false`) và `code_commit` đúng commit freeze. Vì vậy campaign chạy từ một checkout riêng tại đúng `599f9a0` (trên máy là worktree `~/DATN/wt-frozen-final-test-v1`), không chạy trên nhánh task-05 (nhánh đó có commit cập nhật card và ledger).

Hình dung: pha A như in đề xong chỉ được in thêm trang hướng dẫn; pha B như đã phát đề, chỉ được ghi bài làm và chấm, không được sửa đề hay barem.

**Cấm sau freeze** (protocol mục 6.4): đổi ngưỡng, trọng số, feature, tập ứng viên, cửa sổ, luật incident, tỉ lệ suy giảm, luật baseline, giả thuyết, họ kiểm định, một phía/hai phía, tập run. Nếu gặp **lỗi cài đặt rõ ràng**: ghi lỗi, tăng version, không ghi đè kết quả cũ, chạy lại **toàn bộ** phần bị ảnh hưởng, báo như sai lệch.

### 5.3. Bản đăng ký trước: hỏi gì, kiểm thế nào, khi nào nói "đạt"

| | Kỳ vọng | Chỉ số chính | Phép kiểm | Họ hiệu chỉnh |
| --- | --- | --- | --- | --- |
| **E1** phát hiện | Chỉ **mô tả**: `fused` đặt cạnh ngưỡng tĩnh `loose`, không kết luận "tốt hơn" hay "ngang" | Báo động giả mỗi giờ trên 6 run khỏe (gộp, theo profile, đoạn cao điểm); độ trễ phát hiện | Không kiểm định; khoảng tin cậy bootstrap | — |
| **E2** khoanh vùng | Top-1 toàn trình của engine **cao hơn** từng baseline trong họ | Top-1, MRR toàn trình | McNemar exact hai phía; khoảng tin cậy của chênh lệch MRR | `e2-main`, 4 phép so: ngưỡng tĩnh, Max anomaly, SimpleRCA, BARO |
| **E3** quan sát thiếu (**giả thuyết chính**) | Khi chỉ giữ 10% trace (`rq4-trace-keep10`) và khi mất hẳn trace (`rq4-drop-t`), Top-1 của engine **cao hơn `base-manual-auto`** | Top-1 toàn trình; chênh lệch so với bản đầy đủ | McNemar exact hai phía | `e3-engine-vs-manual`, 2 phép so |
| **E4** chi phí | Không đặt hướng | Số thứ `base-manual-auto` phải mở so với số bằng chứng engine trả ở hạng 1 | Chỉ mô tả | — |
| **E5** ablation | Bản đầy đủ của engine **cao hơn** từng bản bỏ bớt | Chênh lệch Top-1, MRR | McNemar exact hai phía | `e5-ablation`, 5 phép so: chỉ bằng chứng metric, metric + trace, bỏ đồ thị, bỏ thời gian, thay detector bằng robust z |

Chỉ mô tả, không kiểm định: `base-manual-auto` trên dữ liệu đầy đủ, Earliest anomaly, Graph-aware simple, ngẫu nhiên, xếp hạng hằng (mốc tính bằng công thức: Top-1 0,1; Top-3 0,3; MRR khoảng 0,293). E3 ở 4 điều kiện còn lại (giữ 50% trace, log mất `trace_id`, bỏ metric, bỏ log) cũng chỉ mô tả.

**Vì sao E3 thành giả thuyết chính.** Bách muốn chứng minh pipeline hơn cách người tự truy vết. Nhưng khi telemetry đầy đủ, validation và demo cho thấy `base-manual-auto` (mô phỏng SRE làm đúng quy trình) **đúng 4/4** chỉ với 3–5 thứ phải mở, vì trace nối xuyên RabbitMQ. Nên luận điểm được chia ba vế:

1. "Ngang quy trình thủ công khi đủ telemetry": đọc ở E2, mô tả.
2. "Vượt quy trình thủ công khi quan sát thiếu": **E3, có hướng, có kiểm định**. Thắng hay thua đều báo cáo.
3. "Tiết kiệm thời gian": E4 (số thứ phải mở) và mô tả định tính (phần phân tích khoảng 1 phút sau khi có telemetry; riêng export ở demo mất thêm 11–15 phút); **không** tuyên bố "nhanh hơn người X lần".

**Khi nào nói "đạt".** Mức ý nghĩa 0,05 cho mỗi họ. Một giả thuyết **đạt** khi p sau hiệu chỉnh Holm < 0,05 **và** chiều khớp kỳ vọng: số run engine đúng mà bên kia sai (b) **lớn hơn** chiều ngược lại (c). Có ý nghĩa nhưng ngược chiều thì báo là ngược chiều, không giấu. Nếu p ≥ 0,05 thì **bắt buộc** viết "không đủ bằng chứng để kết luận khác biệt", kèm n, b, c, p thô, p Holm, khoảng tin cậy; **cấm** viết "ngang", "tương đương", "bằng".

**Mẫu nhỏ thì cần bao nhiêu cặp bất đồng.** Với McNemar exact, khi mọi cặp bất đồng cùng chiều thì p = 2 × 0,5ⁿ. Kết hợp với Holm:

| Họ | Số phép so | Ngưỡng p nhỏ nhất | Cần tối thiểu bao nhiêu cặp bất đồng cùng chiều |
| --- | ---: | ---: | ---: |
| E3 | 2 | 0,025 | 7 (6 cặp cho p = 0,031, chưa đủ) |
| E2 | 4 | 0,0125 | 8 |
| E5 | 5 | 0,01 | 8 |

Hệ quả nói trước: E3 chỉ "đạt" nếu engine đúng mà `base-manual-auto` sai ở khoảng **gần nửa** số run lỗi. Với E2, trên validation engine chỉ khác các baseline ở C3, nên từ C3 có tối đa 4 cặp bất đồng, dưới mức 8: họ E2 **có thể không đạt dù engine thắng ở C3**.

**Tập run dùng để chấm** được chọn máy móc: các slot lỗi được nhận và có trace đầy đủ, theo output của `check-dataset.mjs` (lệnh `final-analysis.sh rca-runs`). E1 dùng mọi run được nhận, kể cả run lỗi bị loại phần trace.

**Run hỏng** (protocol mục 8.6): chỉ được thay khi gate thực thi hoặc chất lượng hỏng, **không bao giờ vì kết quả xấu**; run thay có `run_id` mới, ghi `replacement_for_run_id`, **cùng seed**; không lấy run pilot/demo/validation để bù.

**Kiểm độ thực của tải** chấm trên cả 22 run bằng hai bộ tiêu chí v1 và v2 (xem [`12`](12-week-13-15-semi-real-workload.md)); không đạt thì vẫn giữ run và báo đúng số. Đã biết trước: trên 10 run train/validation, 0/10 đạt v1 và 10/10 đạt v2.

### 5.4. Mười lăm điểm công bố trước

Bản đăng ký liệt kê những gì nhóm **đã biết** trước khi thi, để không ai nói nhóm giấu. Nổi bật:

1. Đã xem kết quả chạy thử E3 trên một run pilot C2 (mục 1).
2. P của `identity` ở C6 có thể bằng 0 (mục 2).
3. Train/validation export trace bằng v1, test bằng v2 (mục 3.2).
4. Kế hoạch phiên nhóm 3 vượt giới hạn tải 1% (mục 3.1).
5. 3 run khỏe `healthy-spike` dùng cùng một kế hoạch phiên, nên báo động giả mỗi giờ của chúng không độc lập theo ngày.
6. Validation nhỏ (4 run lỗi).
7. Kết quả demo Gate M4: engine 4/4, `base-manual-auto` 4/4, Graph-aware/Max/Earliest/ngưỡng tĩnh 3/4, SimpleRCA 2/4, BARO 1/4.
8. Ở C3, engine đúng nhờ **một tín hiệu duy nhất** ở `ai-worker`.
9. **16 run lỗi không độc lập như con số gợi ý**: 12 run `normal-mixed` dùng cùng kế hoạch phiên và cùng lịch lỗi, chỉ khác seed; 4 run cao điểm cùng kế hoạch và cùng seed 3004. Vì vậy p và khoảng tin cậy có thể lạc quan hơn thực tế.

### 5.5. E6, E7, E8

- **E7 (thử nghiệm người): không áp dụng.** Đã đưa ra khỏi kế hoạch từ 19/11/2026; ngày 02/12/2026 Bách xác nhận chưa tìm được người tham gia hợp lệ (người không biết testbed). Muốn khôi phục phải quyết **trước** `frozen_at`; nay đã quá mốc.
- **E6 (RCAEval): Target, ngoài giả thuyết.** Đã tái lập được số của BARO trên 90 case RE2-TT (độ chính xác hạng 1 là 0,667) để chắc bộ đọc dữ liệu đúng; chạy engine trên RCAEval chưa làm.
- **E8 (case study C6): MVP, mô tả.** Slot được chọn trước là `test-c6-normal-mixed-r2`; phải ghi rõ P của C6 có thể bằng 0.

### 5.6. Chạy thử thủ tục phân tích

`final-analysis.sh` gồm ba bước `prepare` (mỗi run: chạy pipeline kèm mọi baseline; run lỗi thêm 6 biến thể suy giảm, 4 cấu hình E5, engine trên incident robust z) → `rca-runs` (chọn tập run) → `evaluate --final-test` (chấm và kiểm định). Đã chạy trọn trên 2 run lỗi pilot (C2, C6) và 1 run khỏe pilot, thoát 0. Chạy thử bắt được: BARO cần cài nhóm thư viện riêng (`uv sync --group baro`), model Isolation Forest cần file thông tin đi kèm.

Review ba lượt bằng agent riêng; lượt cuối không còn lỗi phải sửa.

---

## 6. Task-05 và task-06: đang chạy và sắp làm

### 6.1. Task-05: chạy 22 run (đang chạy)

- Chạy **tuần tự** 22 slot từ checkout sạch tại `599f9a0`; mỗi run khoảng 1,2–1,5 giờ, run `healthy-spike` tới khoảng 2,3 giờ; tổng khoảng **29 giờ máy**.
- **Một slot cao điểm chạy đầu tiên**, xem kết quả kiểm trace (`artifacts.trace_check`) của nó trước khi chạy tiếp.
- Sau mỗi run: gate thực thi, `RunGroundTruth`, phiếu chất lượng, `verify-raw-ground-truth` (Gate M3; phải chạy trước run sau vì reset sẽ xóa dữ liệu).
- Mọi run, kể cả run hỏng, nằm lại trong sổ `ledger.jsonl` (chỉ ghi thêm, không xóa). Run hỏng thay theo mục 8.6, cùng seed.
- `freeze.mjs check` trước run đầu và sau campaign; `check-dataset.mjs --require-complete` khi xong; kiểm `free -h` trước mỗi run (runner từ chối khi RAM trống dưới 4.000 MB).
- **Không** phân tích, không đổi cấu hình, không chạy lại run đã đạt gate chỉ vì kết quả xấu.

### 6.2. Task-06: chạy pipeline và soát (chưa làm)

- Chạy pipeline đã khóa (engine và mọi baseline) trên từng run test; chấm phát hiện và RCA trên **dữ liệu đầy đủ**.
- Soát: ground truth (mọi run lỗi `valid`, Gate M3 đạt, run khỏe không có lỗi), chất lượng (lý do `partial` thuộc loại được nhận; trace ở 4 slot cao điểm), lộ đề (pipeline không đọc đáp án, baseline z fit trên train, không cấu hình nào chọn sau `frozen_at`, ngày log không trùng giữa các tập), độ thực tải của 22 run.
- **Không** chạy E3/E5 và không viết bảng kết quả RQ: đó là việc tuần 20.
- Điểm cần để ý: card task-06 ghi thư mục kết quả `evaluations/test-v1/`, nhưng freeze manifest cho phép ghi ở `evaluations/final-test-v1/`. Khi làm task-06 phải theo freeze manifest (pha B chỉ cho ghi đúng đường dẫn đó).

### 6.3. Ghi nhận trạng thái hồ sơ

Trên `main` (03/12/2026), card task-04 và tổng quan tuần 19 vẫn ghi task-04 "Chờ review", hai mục DoD cuối chưa tick, dù PR #139 đã merge (`599f9a0`). Tức là bước ghi nhận hậu kiểm sau merge của task-04 chưa vào `main`. Khi báo cáo tiến độ nên nói "task-04 đã merge", và nhớ bổ sung hồ sơ.

---

## Tóm tắt

- Tuần 19 khóa mọi thứ trước khi thi thật. Mốc `frozen_at` = merge `599f9a0` (02/12/2026); mọi run test phải bắt đầu sau mốc này, trên đúng commit đó, code sạch.
- Task-01 viết nốt phép so ghép cặp E3/E5 (`compare-variants`, `compare-family`); chỉ chạy thử trên một run pilot, kết quả đã công bố trước.
- Task-02: P = 0 của `identity` ở C6 là đúng luật đã ghi (cửa sổ `gateway` quy về ứng viên), không sửa engine; hệ quả là phép thử đồ thị ở C6 có thể không thấy khác biệt.
- Task-03: `dataset-v1` có 22 run (16 lỗi, trong đó 4 trùng cao điểm `healthy-spike`; 6 khỏe, 3 mỗi profile). Export trace v2 sửa lỗi giới hạn 1.000 kết quả của Tempo ở cao điểm (độ phủ 0,703 → 0,998).
- Task-07: runner tự xếp bậc bản export, có vấn đề thì chờ 10 phút và export lại một lần, chọn theo luật viết sẵn.
- Task-04: freeze manifest 15 nhóm có sha256, kiểm hai pha; bản đăng ký trước: E1, E4 chỉ mô tả; E2 họ 4 baseline; **E3 là giả thuyết chính** (engine hơn `base-manual-auto` khi chỉ còn 10% trace hoặc mất trace); E5 họ 5 ablation; McNemar exact hai phía, Holm; p ≥ 0,05 thì viết "không đủ bằng chứng", cấm viết "ngang".
- Đã công bố trước 15 điểm yếu/điều đã biết, nổi bật: 16 run lỗi không độc lập; E7 không áp dụng.
- Task-05 đang chạy 22 run (khoảng 29 giờ máy); task-06 sẽ chạy pipeline và soát, chưa phân tích kết quả.

## Câu hỏi tự kiểm tra

1. Vì sao code chấm E3/E5 phải viết xong **trước** khi niêm phong, dù tới tuần 20 mới dùng?
   <details><summary>Đáp án</summary>Freeze manifest ghim một commit code phân tích; sau freeze chỉ được ghi bài làm và kết quả, không được viết code chấm mới. Hơn nữa giả thuyết E3 phải có công thức cụ thể lúc đăng ký, nên phép so phải tồn tại trước.</details>

2. Vì sao task-01 chỉ chạy thử chuỗi E3 trên một run pilot mà không chạy trên validation?
   <details><summary>Đáp án</summary>Giả thuyết E3 phải viết trước khi thấy kết quả trên dữ liệu bị cắt bớt. Chạy trên validation rồi mới viết giả thuyết thì giả thuyết có thể bị "nắn" theo kết quả. Một run pilot đủ để kiểm code chạy đúng; kết quả của nó cũng được công bố trước.</details>

3. P của `identity` ở run demo C6 bằng 0 vì sao, và vì sao không sửa?
   <details><summary>Đáp án</summary>Cả 4 cửa sổ bất thường của <code>gateway</code> có tín hiệu mạnh nhất là cạnh tới <code>identity</code>, nên theo luật chúng được quy về <code>identity</code>, không còn triệu chứng nào ở service khác để "khớp hướng". Code làm đúng luật đã ghi trước khi chấm validation; đổi luật là đổi thiết kế sau khi xem demo, phải làm phiên bản mới và chọn lại trên validation.</details>

4. `dataset-v1` có bao nhiêu run, chia thế nào, và vì sao lần lặp 5 chuyển sang `healthy-spike`?
   <details><summary>Đáp án</summary>22 run: 16 lỗi (C2, C3, C4, C6 × lần lặp 2–5) và 6 khỏe (3 mỗi profile). Lần lặp 5 chuyển sang <code>healthy-spike</code> vì cao điểm thật chỉ có ở profile này (đoạn đông nhất khoảng 3,4 lần <code>normal-mixed</code>); trên <code>normal-mixed</code> lịch lỗi mặc định đã gần trùng đoạn đông nhất nên "đặt đúng cao điểm" không đổi gì.</details>

5. Vì sao export v1 mất gần 30% trace ở cao điểm C2, và v2 sửa thế nào?
   <details><summary>Đáp án</summary>Tempo trả tối đa 1.000 trace mỗi lần tìm và trả mọi trace chồng lên lát thời gian; ở C2 cao điểm request treo lâu nên một lát 2 giây có hơn 4.000 trace chồng lên, bị cắt ngẫu nhiên. V2 gọi lại đúng lát bị cắt với giới hạn 20.000 rồi gộp kết quả.</details>

6. Runner chọn giữa bản export đầu và bản export lại dựa trên gì? Vì sao không dựa trên kết quả RCA?
   <details><summary>Đáp án</summary>Dựa trên bậc (0–3) tính từ thống kê export (lỗi, rỗng, độ phủ, lát bị cắt), rồi độ phủ; hòa thì giữ bản đầu. Nếu dựa vào kết quả RCA thì có thể chọn bản cho điểm đẹp, tức là "chọn bài làm theo đáp án".</details>

7. Pha A và pha B của kiểm freeze khác nhau thế nào?
   <details><summary>Đáp án</summary>Pha A (từ commit code phân tích tới commit freeze) chỉ cho sửa <code>docs/</code> và thư mục freeze. Pha B (sau freeze) chỉ cho ghi thêm ledger, gắn <code>run_id</code>, ghi kết quả chấm và spec run thay. Sửa code hay cấu hình ở pha B là lỗi.</details>

8. Giả thuyết chính E3 nói gì, và cần ít nhất bao nhiêu cặp bất đồng cùng chiều để "đạt"?
   <details><summary>Đáp án</summary>Khi chỉ giữ 10% trace và khi mất hẳn trace, Top-1 toàn trình của engine cao hơn <code>base-manual-auto</code>. Họ có 2 phép so, Holm đòi p nhỏ nhất < 0,025, nên cần ít nhất 7 cặp bất đồng cùng chiều (p = 2 × 0,5⁷ ≈ 0,016).</details>

9. Nếu E2 cho p = 0,2 thì báo cáo viết thế nào?
   <details><summary>Đáp án</summary>"Không đủ bằng chứng để kết luận khác biệt", kèm n, b, c, p thô, p sau Holm và khoảng tin cậy. Không được viết "engine ngang baseline".</details>

10. Vì sao 16 run lỗi "không độc lập như con số gợi ý", và điều đó ảnh hưởng gì?
    <details><summary>Đáp án</summary>12 run <code>normal-mixed</code> dùng cùng kế hoạch phiên và cùng lịch lỗi, chỉ khác seed; 4 run cao điểm cùng kế hoạch và cùng seed. Các run giống nhau hơn một mẫu ngẫu nhiên thật, nên p và khoảng tin cậy có thể lạc quan; nhóm đã công bố điều này trước.</details>

11. Khi một run test hỏng gate, được làm gì và không được làm gì?
    <details><summary>Đáp án</summary>Được chạy run thay với <code>run_id</code> mới, ghi <code>replacement_for_run_id</code>, cùng seed; run hỏng vẫn nằm trong ledger. Không được thay run vì kết quả xấu, không lấy run pilot/demo/validation để bù.</details>
