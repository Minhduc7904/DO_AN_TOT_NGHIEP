# Tuần 19: niêm phong cách chấm, đăng ký trước và chạy "kỳ thi thật"

> **File này giải thích gì:** trước khi chạy 22 run thi thật, nhóm phải khóa hết code, cấu hình và cách chấm, rồi viết ra trước mình kỳ vọng gì và khi nào được nói "đạt". File này giải thích việc khóa đó, bộ đề thi `dataset-v1`, và phần thống kê của bản **đăng ký trước** bằng lời thường (mục 5.3). Việc chạy 22 run và chấm nằm ở file [`19`](19-week-19-test-campaign-and-analysis.md); mục 6 dưới đây chỉ tóm tắt.
>
> **Nguồn gốc (canonical):**
>
> - [`../plan/weekly/week-19_2026-12-06_to_2026-12-12/weekly-overview.md`](../plan/weekly/week-19_2026-12-06_to_2026-12-12/weekly-overview.md) và các card task-01 → task-07
> - [`../architecture/final-test-preregistration-v1.md`](../architecture/final-test-preregistration-v1.md) (bản đăng ký trước, **đã đóng băng**)
> - [`../architecture/dataset-v1.md`](../architecture/dataset-v1.md), [`../architecture/evaluation-protocol-v1.md`](../architecture/evaluation-protocol-v1.md) mục 6.3, 6.4, 8.6, 13
> - Code: [`../../../aiops-platform/experiments/freeze/`](../../../aiops-platform/experiments/freeze/) (`final-test-freeze-v1.json`, `freeze.mjs`, `final-analysis.sh`), [`../../../aiops-platform/experiments/README.md`](../../../aiops-platform/experiments/README.md) (mục kiểm trace sau export), `aiops-platform/training/src/aiops_training/evaluation/rca/variants.py`
> - Bằng chứng: `aiops-platform/training/evaluations/e3-pilot-dryrun-v1/README.md`, `aiops-platform/training/evaluations/trace-export-v2-pilot/`
> - Điều phát hiện sau khi có kết quả: [`../architecture/final-test-findings-v1.md`](../architecture/final-test-findings-v1.md) mục 6, 7
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng. Riêng bản đăng ký trước và evaluation protocol đã **đóng băng** từ `599f9a0`: mọi thay đổi sau đó phải thành phiên bản mới.
>
> **Trạng thái tại:** 04/12/2026. Soát lại 28/12/2026: viết lại phần thống kê, sửa nhận định về P ở C6, thêm kết quả ở chỗ cần. Cả 7 task của tuần đã merge (task-01, 02, 03, 07, 04 ngày 02/12; task-05 và 06 ngày 04/12), sớm hơn lịch canonical 06/12–12/12.

Đọc trước: [`02-basic-concepts.md`](02-basic-concepts.md) mục 8.5–8.8 (Top-1, khoảng tin cậy, giá trị p, Holm) và 8.10 (đăng ký trước, niêm phong); [`07-experiment-concepts.md`](07-experiment-concepts.md) mục 9 (campaign, chia dữ liệu); [`15-week-17-graph-and-rca-baselines.md`](15-week-17-graph-and-rca-baselines.md) (các baseline); [`16-week-18-rca-engine-and-m4.md`](16-week-18-rca-engine-and-m4.md) (engine, biến thể E3).

---

## 0. Đọc nhanh trong một phút

Tuần 19 là lúc **niêm phong đề thi và barem chấm** trước khi thi thật. Đến tuần 18, mọi thứ cần cho phép chấm đã có và đã được chọn trên tập validation. Nếu bây giờ chạy run test, xem điểm, rồi quay lại chỉnh một chút cho đẹp, thì cả kết quả mất giá trị. Vì vậy trước run test đầu tiên phải làm xong năm việc:

1. **Viết nốt code chấm** còn thiếu cho E3 và E5, để tuần 20 chỉ chạy lệnh, không viết code mới (task-01).
2. **Soát một nghi vấn lỗi** của engine ở C6 trước khi khóa code (task-02). Kết luận: đúng thiết kế, không sửa.
3. **Ra bộ đề thi thật**: 22 run, trong đó có run đặt lỗi đúng cao điểm tải (task-03). Trong lúc đó phát hiện và sửa một lỗi làm mất trace khi export ở cao điểm.
4. **Cho runner tự kiểm bài nộp**: export xong mà trace có vấn đề thì chờ rồi export lại một lần (task-07).
5. **Niêm phong và đăng ký trước** (task-04). Một file máy đọc ghi dấu vân tay (sha256) của cấu hình, code và dữ liệu. Một tài liệu ghi giả thuyết, chỉ số, phép kiểm và tiêu chí đạt.

Thời điểm merge của PR niêm phong là mốc **`frozen_at`**: commit `599f9a0`, 02/12/2026 18:12:52 (+07:00). Mọi run test phải bắt đầu sau mốc này. Run test đầu tiên bắt đầu 18:42:34 cùng ngày, tức gần 30 phút sau.

```text
task-01 ─┐
task-02 ─┼─► task-07 ─► task-04 (freeze, 599f9a0) ─► task-05 (22 run, ~29 giờ máy) ─► task-06 (chạy pipeline + soát)
task-03 ─┘     (runner)      ↑ frozen_at                  xong, PR #141                     xong, PR #142 (file 19)
```

---

## 1. Task-01: viết nốt code chấm trước khi khóa (PR #135)

**Ý chính:** bản niêm phong ghim một commit "code phân tích". Sau đó không được viết thêm code chấm. Vì vậy mọi phép so cần ở tuần 20 phải có và đã được kiểm trước khi niêm phong.

Ba việc:

| Việc | Vì sao |
| --- | --- |
| Kết quả chấm ghi **đường dẫn tương đối** thay vì đường dẫn của máy chạy | Để mở ở máy khác vẫn khớp |
| Chấm phát hiện lấy **trạng thái chất lượng từ chính dữ liệu được chấm** (`--quality-reports`) | Bản bị cắt bớt trace có chất lượng khác bản đầy đủ, không được "mượn" phiếu của bản đầy đủ |
| Hai lệnh **so ghép cặp**: `compare-variants` và `compare-family` | Phép tính chính của E3 và E5 |

**So ghép cặp là gì.** Lấy cùng một run, chấm ở hai điều kiện (ví dụ dữ liệu đầy đủ, và dữ liệu chỉ giữ 10% trace), rồi so. Vì là cùng run, khác biệt chỉ đến từ đúng một yếu tố đang thử. Giống cho cùng một học sinh làm cùng một đề hai lần, lần sau bị che bớt đề.

- `compare-variants` so **một phương pháp với chính nó** ở các điều kiện khác nhau. Danh sách điều kiện khai báo trước thành hai họ: `e3-telemetry` (6 cách làm thiếu dữ liệu) và `e5-ablation` (5 cách tắt bớt một phần của engine).
- `compare-family` so **hai phương pháp trong cùng một điều kiện**, ví dụ engine và `base-manual-auto` khi chỉ giữ 10% trace. Dùng cho giả thuyết chính E3 (mục 5.3).
- Cả hai chấm **toàn trình** (end-to-end): run không phát hiện được sự cố, không có kết quả, hoặc trả lời "không đủ chứng cứ" đều **tính là trượt**, không được bỏ ra khỏi mẫu số.

**Vì sao không chạy thử trên validation.** Giả thuyết E3 phải viết **trước** khi thấy kết quả trên dữ liệu bị làm thiếu, nếu không người viết có thể "nắn" giả thuyết theo kết quả. Vì vậy task-01 chỉ chạy thử trên **một run pilot** (C2, `pilot-c2-normal-mixed-s23-…`), với 4 phương pháp ở 7 điều kiện (đầy đủ và 6 biến thể). Cả chuỗi gồm 48 lệnh, **48/48 chạy hết không lỗi**. Kết quả:

- Ở mọi điều kiện, cả 4 phương pháp đặt đúng `course` lên hạng 1, **trừ** khi bỏ toàn bộ metric (`rq4-drop-m`). Lúc đó detector `fused` không mở được sự cố nào nên mọi phương pháp trượt.
- Khi bỏ toàn bộ trace (`rq4-drop-t`), `base-manual-auto` lùi về xem dashboard độ trễ p95 và vẫn đúng.

Kết quả chạy thử này được **công bố trước** trong bản đăng ký, để không ai nói nhóm giấu điều đã biết.

**Lỗi bắt được:** `compare-variants` dừng khi một biến thể không có kết quả nào (sửa ở `0cbe6c5`). Review bắt 3 lỗi phải sửa, ví dụ run vắng mặt bị tính trượt thay vì báo lỗi (sửa ở `3f67fc3`). Chấm lại validation bằng code mới ra đúng số đã commit.

---

## 2. Task-02: vì sao điểm P của `identity` bằng 0 ở run demo C6 (PR #136)

**Câu hỏi.** P là điểm "nếu service này là thủ phạm thì có giải thích được triệu chứng của service khác không" (file [`16`](16-week-18-rca-engine-and-m4.md) mục 3.3). Ở C6, root cause là `identity`. Engine cho `identity` P = 1 ở run validation nhưng P = 0 ở run demo. Nó vẫn xếp `identity` hạng 1 cả hai lần, nhờ bốn điểm còn lại. Trước khi khóa code phải biết: đây là **lỗi cài đặt** hay **đúng thiết kế**?

**Luật gây ra khác biệt.** Triệu chứng ở C6 lộ ra tại `gateway`. Với mỗi cửa sổ thời gian của `gateway`, engine nhìn tín hiệu mạnh nhất (`top_key`). Nếu đó là lời gọi tới một ứng viên, ví dụ độ trễ `gateway → identity`, cả cửa sổ được tính là bất thường **của ứng viên**, không còn là triệu chứng của `gateway`. Ý định của luật là không đếm một tín hiệu hai lần, vừa làm bằng chứng của nguyên nhân vừa làm triệu chứng phía sau.

| Run | Cửa sổ `gateway` vượt ngưỡng | Còn ai là nạn nhân? | P(`identity`) |
| --- | --- | --- | ---: |
| Demo C6 | 4 cửa sổ, điểm 220–356; tín hiệu mạnh nhất đều là lời gọi tới `identity` | Không còn ai | 0 |
| Validation C6 | Như trên, thêm 1 cửa sổ điểm 2,91 mà tín hiệu mạnh nhất là log lỗi của chính `gateway` | `gateway` | 1 |

Vậy ở demo, P = 0 không có nghĩa "đồ thị nói `identity` vô can". Nó có nghĩa là không còn triệu chứng nào để kiểm.

**Kết luận: đúng thiết kế, không sửa engine.** Code làm đúng luật đã ghi trong config trước khi chấm validation. Blueprint mục 12.5 không quy định cách tính cửa sổ `gateway`, nên đây là một quyết định cài đặt. Đổi luật lúc này là **đổi thiết kế sau khi đã xem kết quả demo**; muốn đổi phải làm phiên bản engine mới và chọn lại trên validation. Báo cáo cũng ghi thẳng một nhược điểm: ở C6 lý do "đếm hai lần" không thật sự xảy ra, vì A của `identity` đến từ im lặng. Một test mới cố định cả hai trường hợp.

**Một nhận định của tuần này về sau bị sửa.** Báo cáo tuần 19 và bản đăng ký viết rằng P = 1 ở validation còn mong manh vì `identity` lệch `gateway` đúng 15 giây, sát mép dung sai thời gian. Tuần 21 phát lại run này và thấy phần đó không đứng vững: giữa `identity` và `gateway` còn một mũi tên xác thực với dung sai 90 giây, cho cùng giá trị 1. Điều còn đúng là P phụ thuộc vào việc có một cửa sổ `gateway` như ở validation hay không. Tài liệu đã niêm phong không sửa; điểm này ghi thành sai lệch D10 trong findings.

**Hệ quả khi đọc kết quả tuần 20:**

- Nhóm báo trước rằng ở C6, phép thử tắt đồ thị (`e5-no-graph`) **có thể không thấy khác biệt**. Trên test đúng như vậy: tắt đồ thị không đổi hạng 1 ở run C6 nào; nó chỉ làm trượt 4 run C3.
- Giả thuyết cũ "đồ thị giúp tách nguyên nhân khỏi triệu chứng ở C6" (H2, [`08`](08-ai-rca-design.md) mục 6) vì vậy không được dữ liệu này ủng hộ.
- Ở run C6 được chọn làm case study, P = 1 (file [`20`](20-week-20-final-test-results.md) mục 6).

---

## 3. Task-03: bộ đề thi thật `dataset-v1` và export trace v2 (PR #137)

### 3.1. 22 "chỗ ngồi" của kỳ thi thật

**Ý chính:** "slot" là một chỗ ngồi đã khai báo trước: case nào, lần lặp nào, kiểu tải nào, seed nào, bật tắt lỗi lúc nào. "Run" là một lần chạy thật vào chỗ đó. Bộ đề nằm ở `aiops-platform/experiments/datasets/dataset-v1.json`.

| Nhóm | Số slot | Kiểu tải | Seed | Lịch lỗi (giây tính từ đầu run) |
| --- | ---: | --- | --- | --- |
| Lỗi, lần lặp 2–4 của C2, C3, C4, C6 | 12 | `normal-mixed` (ngày học thường) | 3001, 3002, 3003 | Bật ở 1080; tắt ở 1680 (C2, C4), 1980 (C3), 1380 (C6) |
| Lỗi, lần lặp 5, **trùng cao điểm** | 4 | `healthy-spike` (ngày sát hạn quiz) | 3004 | C2, C4: 1530–2130; C3: 1200–2100; C6: 1530–1830 |
| Khỏe `normal-mixed` | 3 | 3 kế hoạch phiên khác nhau | 3005, 3007, 3008 | — |
| Khỏe `healthy-spike` | 3 | Cùng một kế hoạch | 3006, 3009, 3010 | — |

Tổng: **16 run lỗi + 6 run khỏe = 22 run**. Có 4 case (`K = 4`), mỗi case 5 lần lặp (`R = 5`): lần 1 đã dùng ở validation, lần 2–5 ở test. Phần train và validation **giữ nguyên từng byte** so với `dataset-v0`.

**Vì sao đổi so với kế hoạch test cũ (quyết định 25/11/2026):**

- **Thêm slot trùng cao điểm.** Bộ test cũ không có run nào đặt lỗi đúng lúc đông nhất. Trên validation cả 4 detector đều bắt được 4/4 lỗi, nên bài thi có nguy cơ quá dễ. Cao điểm thật nằm ở `healthy-spike`: 10 phút đông nhất có 1.659 phiên học, khoảng **3,4 lần** 10 phút đông nhất của `normal-mixed` (483 phiên). Trên `normal-mixed`, lịch lỗi mặc định vốn đã phủ 459/483 phiên đó, nên đặt lại lịch gần như không đổi gì. Vì vậy lần lặp 5 của mỗi case chuyển sang `healthy-spike`; tổng số run lỗi không tăng.
- **3 run khỏe mỗi kiểu tải thay vì 1.** Run khỏe dùng để đo báo động giả. Với 1 run mỗi kiểu chỉ có khoảng 1,4 giờ quan sát, trong khi trên validation cả 3,54 giờ chỉ có 0–1 báo động giả. Đo ngắn như vậy thì không nói được gì. Thêm 4 run tốn khoảng 5 giờ máy; cả campaign khoảng **29 giờ máy**.

**Ba kế hoạch phiên `normal-mixed`.** Mỗi kế hoạch là 4 ngày log Moodle, chọn theo luật cố định: gần trung vị số phiên mỗi ngày của nhóm ngày test (308,5 phiên/ngày).

| Kế hoạch | Ngày log | Số phiên | Đỉnh (phiên/giây) | So với giới hạn 1,96 | Độ thực v2 |
| --- | --- | ---: | ---: | --- | --- |
| Nhóm 1 (kế hoạch cũ, dùng cho 12 run lỗi và 1 run khỏe) | 30, 43, 35, 28 | 1.151 | 1,22 | Đạt | Đạt |
| Nhóm 2 (1 run khỏe) | 58, 4, 23, 21 | 1.283 | 1,35 | Đạt | Đạt |
| Nhóm 3 (1 run khỏe) | 55, 3, 34, 53 | 1.260 | **1,98** | **Vượt 1%** | Đạt |

Nhóm 3 vượt giới hạn tải một chút (giới hạn chốt từ phép đo "điểm gãy tải" ở tuần 15). Nhóm **không đổi luật chọn ngày sau khi đã thấy số**. Thay vào đó giữ kế hoạch như một **ngoại lệ có điều kiện**: run khỏe dùng nó (`test-healthy-normal-mixed-3`) phải đạt tiêu chí "khỏe", tức không tự sinh lỗi vì quá tải. Run này về sau đạt (file [`19`](19-week-19-test-campaign-and-analysis.md) mục 1.2).

Script `check-dataset.mjs` kiểm bộ đề và báo lỗi khi thiếu lần lặp, slot cao điểm sai kiểu tải, hai run khỏe chung seed, run test không dùng export v2, hoặc lịch lỗi thật khác lịch khai báo.

### 3.2. Lỗi export trace ở cao điểm và bản export v2

**Vấn đề.** Ở tuần 15, một run pilot C2 lúc cao điểm mất khoảng 31% trace khi export. Luật nhận run (protocol mục 6.1.1) đòi run lỗi có **độ phủ trace ≥ 0,98**, tức tải về được ít nhất 98% số trace cần. Cả 4 slot cao điểm đều có nguy cơ trượt. Nhóm viết **trước khi chạy thử** ba nhánh xử lý: đạt thì giữ; không đạt vì giới hạn tìm kiếm của Tempo thì sửa export; vẫn không đạt thì đổi luật và chấp nhận còn 12 run lỗi.

**Kết quả chạy thử** (`pilot-c2-healthy-spike-peak-s51-trace`, 02/12/2026, 50.770 request):

| Export | Lát thời gian bị cắt kết quả | Trace tải được | Độ phủ | Kết luận |
| --- | ---: | ---: | ---: | --- |
| v1 (ngay sau run) | 290 | 35.697 | **0,703** | Loại khỏi các phép chấm dùng trace |
| v2 (khoảng 1,5 giờ sau run) | 0 (gọi lại 290 lát) | 50.648 | **0,998** | Đạt |

**Nguyên nhân.** Chương trình export hỏi Tempo (kho trace) theo từng lát thời gian, và mỗi lần Tempo trả **tối đa 1.000 trace**. Ở C2 lúc cao điểm, `course` cạn kết nối tới database, request treo hàng phút nên trace rất dài. Mà Tempo trả mọi trace **chồng lên** lát thời gian, không chỉ trace bắt đầu trong lát. Một lát 2 giây có tới 4.238 trace chồng lên, dù chỉ 111 trace bắt đầu trong đó. Giới hạn 1.000 cắt mất phần còn lại, và lát 2 giây đã là nhỏ nhất nên chia nhỏ tiếp không giúp.

**Cách sửa (`tempo-export.v2`).** Khi lát nhỏ nhất vẫn chạm giới hạn 1.000, gọi lại đúng lát đó với giới hạn 20.000 rồi gộp kết quả. Lát không chạm giới hạn thì đi đúng đường cũ của v1. Kiểm trên run pilot: mọi trace của v1 có trong v2, metric và log của hai bản trùng số bản ghi.

**Hai giới hạn đã công bố:**

- Bằng chứng v2 lấy từ lần export **1,5 giờ sau run**, còn trong campaign export chạy **ngay sau run**, khi dữ liệu còn ở bộ nhớ của Tempo. Đây là lý do sinh ra task-07.
- Train và validation export bằng v1 (độ phủ 0,989–0,996), test bằng v2. Không export lại được, vì Tempo chỉ giữ dữ liệu 24 giờ.

---

## 4. Task-07: runner tự kiểm trace ngay sau export (PR #138)

**Vấn đề.** Luật cũ là "export lỗi thì export lại trong 24 giờ". Luật này không dùng được khi campaign chạy liền 22 run, vì run sau sẽ **reset stack** (xóa sạch dữ liệu) trước khi kịp export lại run trước.

**Cách làm.** Ngay sau bước kiểm chất lượng, runner tự **xếp bậc** bản export. Nó **chỉ dựa trên thống kê của chính việc export**, không nhìn kết quả phát hiện hay RCA, để không thể "chọn bản cho điểm đẹp":

| Bậc | Điều kiện | Hệ quả |
| ---: | --- | --- |
| 3 | Metric hoặc log lỗi/rỗng | Run không được nhận |
| 2 | Trace lỗi/thiếu, hoặc độ phủ < 0,98 | Loại khỏi các phép chấm dùng trace |
| 1 | Chỉ còn vài lát tìm kiếm bị cắt | Vẫn dùng được, nhưng nên thử lại |
| 0 | Sạch | Không làm gì thêm |

Bậc lớn hơn 0 thì runner **chờ 600 giây** rồi export lại **một lần**. Bản có bậc thấp hơn thắng; cùng bậc thì độ phủ cao hơn thắng; hòa hoặc không so được thì **giữ bản đầu**. Bản không dùng vẫn được giữ trong `unused-export/`, và mọi run ghi kết quả kiểm vào `artifacts.trace_check`. Ở cao điểm, mỗi lần export lại tốn thêm khoảng 10 phút chờ và 60–80 phút export.

Bước này đã cứu campaign: 5 run `healthy-spike` lỗi export lần đầu và đều sạch ở lần hai (file [`19`](19-week-19-test-campaign-and-analysis.md) mục 1.3).

**Phát hiện khi review.** Có một lỗi từ trước: runner và chương trình export ghi hai mốc "bắt đầu export" lệch nhau, nên lệnh kiểm lộ đề `check-leakage` sẽ báo lỗi ở **mọi run test**. Sửa bằng cách lấy mốc **sớm nhất** trong hai nguồn. Nếu không bắt được ở đây, lỗi này sẽ lộ ra giữa campaign.

---

## 5. Task-04: niêm phong và đăng ký trước (PR #139)

### 5.1. Freeze manifest: biên bản niêm phong máy đọc

**Ý chính:** file `aiops-platform/experiments/freeze/final-test-freeze-v1.json` liệt kê những thứ bị khóa, mỗi file kèm phiên bản và **sha256**. Sha256 là dấu vân tay của file: sửa một byte là nó đổi. Lệnh `freeze.mjs check` so lại dấu vân tay và báo lỗi nếu có gì bị sửa.

**15 nhóm bị khóa:** protocol và bản đăng ký; bộ đề; case; workload; fault manifest; tập ứng viên; feature; detector và incident; RCA; biến thể suy giảm E3; luật nhận run; cách chấm; môi trường Python; thử nghiệm người (ghi "không áp dụng"); định dạng kết quả. Có thêm 5 file **cố ý không khóa** kèm lý do, ví dụ config phát triển của detector.

**Cấu hình chính đã khóa:**

| Phần | Phiên bản | Giá trị chính |
| --- | --- | --- |
| Feature | feature v1, `noise.v1` | Cửa sổ **30 giây**, bước 15 giây |
| Detector chính | `detector-e1.v1` | `fused`: gộp 3 nguồn, trọng số 1/3, ngưỡng 1,7691 |
| Detector để so | `detector-e1.v1` | Ngưỡng tĩnh `loose`; robust z ngưỡng 5; Isolation Forest ngưỡng 0,78, 200 cây |
| Incident | `incident-e1.v1` | Mở sau 4 cửa sổ vượt ngưỡng liên tiếp; gộp nếu cách nhau ≤ 300 giây; đóng sau 3 cửa sổ hồi; khi chấm, sự cố mở muộn tối đa 75 giây sau khi tắt lỗi vẫn tính là khớp |
| RCA engine | `rca-engine.v1` | A 0,30; T 0,20; P 0,20; E 0,20; V 0,10; đường lan tối đa 2 bước |
| Baseline RCA | `rca-e2.v1` | `base-manual-auto` (trace chậm khi ≥ 1000 ms, mở tối đa 10 trace); SimpleRCA (`k_sigma` 2); BARO; Graph-aware simple; Max/Earliest anomaly; ngưỡng tĩnh |
| Chấm | `detection-evaluation.v1`, `rca-evaluation.v1`, `rca-comparison.v1` | Bootstrap 10.000 lần, seed cố định; McNemar exact hai phía; Holm |
| Suy giảm E3 | `degradation.v1` | 6 biến thể, seed 20261201 |
| Export | `tempo-export.v2` | Kèm bước tự kiểm ở mục 4 |

### 5.2. Kiểm hai pha: sau niêm phong chỉ được ghi bài làm

Pha A như in đề xong chỉ được in thêm trang hướng dẫn. Pha B như đã phát đề: chỉ được ghi bài làm và chấm, không được sửa đề hay barem.

| Pha | Từ đâu tới đâu | Được sửa gì |
| --- | --- | --- |
| A | `7bf5194` (code phân tích cuối cùng) → `599f9a0` (commit niêm phong) | `docs/` và thư mục `freeze/` |
| B | Sau `599f9a0` | Ghi ledger, gắn `run_id` vào bộ đề, ghi kết quả vào `evaluations/final-test-v1/`, thêm spec run thay, tài liệu khác. **Sửa code hay cấu hình là lỗi** |

Hai luật đi kèm:

- Bản đăng ký và protocol là **tài liệu đóng băng**. Thay đổi bắt buộc phải thành `final-test-preregistration-v2` và báo như một sai lệch.
- Run test chỉ hợp lệ khi chạy từ đúng commit `599f9a0` với code không có sửa dở (`code_dirty = false`). Vì vậy campaign chạy từ một bản checkout riêng (worktree `~/DATN/wt-frozen-final-test-v1`), không chạy trên nhánh đang làm việc.

**Cấm sau niêm phong** (protocol mục 6.4): đổi ngưỡng, trọng số, feature, tập ứng viên, cửa sổ, luật incident, tỉ lệ suy giảm, luật baseline, giả thuyết, họ kiểm định, một phía/hai phía, tập run. Nếu gặp **lỗi cài đặt rõ ràng** thì ghi lỗi, tăng version, không ghi đè kết quả cũ, chạy lại **toàn bộ** phần bị ảnh hưởng, báo như sai lệch.

### 5.3. Bản đăng ký trước: hỏi gì, kiểm thế nào, khi nào nói "đạt"

**Vì sao phải viết trước.** Có hàng chục cách cắt số liệu. Nếu xem kết quả rồi mới chọn câu hỏi, gần như luôn tìm được một góc nhìn "engine thắng". Đăng ký trước chặn điều đó: câu hỏi, chỉ số, phép kiểm và điều kiện "đạt" được viết ra và khóa lại khi chưa ai thấy bài làm.

**Hỏi gì:**

| | Câu hỏi | Kỳ vọng viết trước | Cách kết luận |
| --- | --- | --- | --- |
| **E1** phát hiện | `fused` so với ngưỡng tĩnh: báo động giả mỗi giờ và độ trễ phát hiện? | Báo động giả không nhiều hơn, bỏ sót không nhiều hơn | Chỉ mô tả |
| **E2** khoanh vùng | Khi dữ liệu đầy đủ, engine có đúng nhiều hơn 4 baseline không? | Có | Kiểm định, 4 phép so |
| **E3** dữ liệu bị thiếu (**giả thuyết chính**) | Khi chỉ còn 10% trace (`rq4-trace-keep10`) hoặc mất hẳn trace (`rq4-drop-t`), engine có đúng nhiều hơn `base-manual-auto` không? | Có | Kiểm định, 2 phép so |
| **E4** chi phí | `base-manual-auto` phải mở bao nhiêu thứ, engine trả sẵn bao nhiêu bằng chứng? | Không đặt | Chỉ mô tả |
| **E5** ablation | Tắt từng phần của engine thì có kém đi không? | Có | Kiểm định, 5 phép so |

"Đúng" ở E2, E3, E5 là **Top-1 toàn trình**: đáp án đứng hạng 1, và mọi trường hợp không ra kết quả tính là trượt.

- 4 baseline của E2 là ngưỡng tĩnh, Max anomaly, SimpleRCA và BARO. `base-manual-auto` trên dữ liệu đầy đủ chỉ mô tả, vì validation không cho lý do nào để kỳ vọng engine hơn.
- 5 phép tắt của E5 là: chỉ dùng bằng chứng metric; dùng metric và trace; bỏ đồ thị; bỏ thời gian; thay detector bằng robust z.
- 4 điều kiện còn lại của E3 (giữ 50% trace, log mất `trace_id`, bỏ metric, bỏ log) cũng chỉ mô tả.

**Vì sao E3 thành giả thuyết chính.** Bách muốn chứng minh pipeline hơn cách người tự truy vết. Nhưng khi telemetry đầy đủ, `base-manual-auto` (chương trình làm đúng quy trình của kỹ sư trực) đã đúng 4/4 ở validation và demo, chỉ với 3–5 thứ phải mở. Nó làm được vậy vì trace nối liền cả qua RabbitMQ. Muốn thấy khác biệt thì phải nhìn vào chỗ quy trình đó yếu: nó đi theo trace, còn engine dùng cả metric, log và đồ thị. Nên câu hỏi có hướng được đặt ở tình huống **thiếu trace**. Phần "tiết kiệm thời gian" chỉ báo mô tả ở E4, không tuyên bố "nhanh hơn người X lần".

**Kiểm thế nào: bốn bước.** Khái niệm nền ở [`02`](02-basic-concepts.md) mục 8.7 và 8.8. Dưới đây đi bằng số thật của E2, là kết quả có sau ở tuần 20.

*Bước 1: chỉ đếm những run mà hai bên khác nhau.* Mỗi run chấm cả hai phương pháp. Run cả hai cùng đúng hoặc cùng sai không nói ai hơn ai. Chỉ hai loại còn lại có thông tin, gọi là **cặp bất đồng**:

- **b** = số run engine đúng, bên kia sai;
- **c** = số run bên kia đúng, engine sai.

Engine so với BARO trên 16 run: cả hai đúng 7, engine đúng còn BARO sai 9, ngược lại 0. Vậy b = 9, c = 0.

*Bước 2: hỏi xem kết quả đó có thể do may không.* Giả sử hai phương pháp thật ra như nhau. Khi đó mỗi cặp bất đồng giống một lần tung đồng xu: nghiêng về bên nào cũng 50%. Nếu có n cặp và **tất cả** nghiêng về một phía, xác suất gặp chuyện này do may là p = 2 × 0,5ⁿ. Số 2 có mặt vì phép kiểm **hai phía**: nó tính cả trường hợp tất cả nghiêng về phía ngược lại. Đây là McNemar exact.

| Số cặp, tất cả cùng chiều | 1 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| p | 1 | 0,125 | 0,063 | 0,031 | 0,016 | 0,0078 | 0,0039 |

p càng nhỏ thì cách giải thích "do may" càng khó tin. Với BARO, p = 0,0039.

*Bước 3: phạt vì hỏi nhiều câu cùng lúc.* Hỏi càng nhiều câu thì càng dễ có một câu "trúng" do may. Các phép so cùng trả lời một câu hỏi được gom thành một **họ**, và luật Holm nhân p lên theo số phép so. Xếp p từ nhỏ tới lớn; p nhỏ nhất nhân với số phép so m, p kế tiếp nhân m − 1, cứ thế; p sau Holm không được nhỏ hơn p sau Holm đứng trước nó. Họ E2 có 4 phép so:

| Phép so | b | c | p | Nhân với | p Holm |
| --- | ---: | ---: | ---: | ---: | ---: |
| SimpleRCA | 9 | 0 | 0,0039 | 4 | 0,0156 |
| BARO | 9 | 0 | 0,0039 | 3 | 0,0117, nâng lên 0,0156 |
| Ngưỡng tĩnh | 4 | 0 | 0,125 | 2 | 0,25 |
| Max anomaly | 4 | 0 | 0,125 | 1 | 0,125, nâng lên 0,25 |

*Bước 4: kết luận.* Một giả thuyết **đạt** khi có đủ hai điều: p Holm < 0,05 **và** b > c, tức nghiêng đúng chiều đã viết trước. Hai dòng đầu đạt. Hai dòng sau thì không, dù engine đúng thêm 4 run và không thua run nào: 4 cặp là quá ít để loại trừ may rủi.

Đạt ý nghĩa nhưng ngược chiều thì báo là ngược chiều, không giấu.

**Cần bao nhiêu cặp bất đồng.** Từ công thức trên tính được trước, khi chưa có kết quả, rằng mỗi họ cần tối thiểu bao nhiêu cặp cùng chiều:

| Họ | Số phép so m | Thiếu một cặp thì | Vừa đủ | Cần tối thiểu |
| --- | ---: | --- | --- | ---: |
| E3 (`e3-engine-vs-manual`) | 2 | 6 cặp: 0,031 × 2 = 0,063 | 7 cặp: 0,0156 × 2 = 0,031 | **7** |
| E2 (`e2-main`) | 4 | 7 cặp: 0,0156 × 4 = 0,063 | 8 cặp: 0,0078 × 4 = 0,031 | **8** |
| E5 (`e5-ablation`) | 5 | 7 cặp: 0,0156 × 5 = 0,078 | 8 cặp: 0,0078 × 5 = 0,039 | **8** |

Bản đăng ký viết cùng luật này theo cách khác: giữ nguyên p và chia ngưỡng, tức p nhỏ nhất phải dưới 0,05/m (0,025 ở E3; 0,0125 ở E2; 0,01 ở E5). Hai cách cho cùng kết luận.

Đây là số cho phép so mạnh nhất trong họ. Có cặp ngược chiều thì cần nhiều hơn: ở E3, 8 cặp thuận và 1 cặp ngược cho p ≈ 0,039, nhân 2 vẫn quá 0,05.

Bảng này báo trước hai điều, và cả hai đã xảy ra:

- **E3 rất khó đạt.** Với 16 run lỗi, engine phải đúng mà `base-manual-auto` sai ở gần nửa số run. Kết quả thật là b = 1, c = 0 ở cả hai điều kiện, nên p = 2 × 0,5 = 1.
- **E2 có thể không đạt dù engine thắng ở C3.** Trên validation, engine chỉ khác phần lớn baseline ở C3, mà test chỉ có 4 run C3, dưới mức 8. Đó đúng là chuyện của ngưỡng tĩnh và Max anomaly.

E5 cũng không phép so nào đạt: bỏ đồ thị có b = 4, c = 0, p = 0,125, p Holm 0,625. Kết quả đầy đủ ở file [`20`](20-week-20-final-test-results.md) mục 3 và 4.

**Không đạt thì được viết gì.** Khi p Holm ≥ 0,05, câu duy nhất được dùng là **"không đủ bằng chứng để kết luận khác biệt"**, kèm số run, b, c, p, p Holm và khoảng tin cậy. **Cấm** viết "ngang", "tương đương", "bằng". Lý do: phép kiểm không thấy khác biệt có thể vì không có khác biệt, cũng có thể vì mẫu quá nhỏ để thấy. Giống nhìn qua ống nhòm mờ mà không thấy chim: không kết luận được là không có chim.

**Khoảng tin cậy đi kèm** ([`02`](02-basic-concepts.md) mục 8.6). Ngoài đúng/sai, nhóm báo chênh lệch MRR (điểm thưởng theo hạng của đáp án) với khoảng 95%. Khoảng này tính bằng bootstrap: bốc lại ngẫu nhiên các run 10.000 lần rồi xem chênh lệch dao động tới đâu. Seed cố định (20261125 cho phát hiện, 20261130 cho RCA) để chạy lại ra đúng số cũ.

**Mốc đoán mò.** Xếp hạng ngẫu nhiên 10 ứng viên thì về lý thuyết được Top-1 0,1; Top-3 0,3; MRR khoảng 0,293. Bảng kết quả luôn kèm mốc này và mốc "luôn trả một thứ tự cố định".

**Tập run dùng để chấm** được chọn máy móc bằng lệnh `final-analysis.sh rca-runs`: mọi slot lỗi được nhận và có trace đầy đủ. E1 dùng mọi run được nhận.

**Run hỏng** (protocol mục 8.6) chỉ được thay khi bước chạy hoặc chất lượng dữ liệu hỏng, **không bao giờ vì kết quả xấu**. Run thay có `run_id` mới, ghi `replacement_for_run_id`, **cùng seed**. Không lấy run pilot, demo hay validation để bù.

**Kiểm độ thực của tải** chấm trên cả 22 run bằng hai bộ tiêu chí v1 và v2 (xem [`12`](12-week-13-15-semi-real-workload.md)). Không đạt thì vẫn giữ run và báo đúng số. Đã biết trước: trên 10 run train/validation, 0/10 đạt v1 và 10/10 đạt v2.

### 5.4. Mười lăm điểm công bố trước

Bản đăng ký mục 7 liệt kê những gì nhóm **đã biết** trước khi thi, để không ai nói nhóm giấu:

| # | Điều đã biết |
| ---: | --- |
| 1 | Đã xem kết quả chạy thử E3 trên một run pilot C2 (mục 1) |
| 2 | P của `identity` ở C6 có thể bằng 0 (mục 2) |
| 3 | Train/validation export trace bằng v1, test bằng v2 (mục 3.2) |
| 4 | Kế hoạch phiên nhóm 3 vượt giới hạn tải 1% (mục 3.1) |
| 5 | 3 run khỏe `healthy-spike` dùng chung một kế hoạch phiên, nên không độc lập theo ngày |
| 6 | Validation nhỏ: 4 run lỗi, nhiều lựa chọn phải quyết bằng luật phá hòa |
| 7 | Kết quả demo M4: engine 4/4, `base-manual-auto` 4/4, bốn baseline điểm 3/4, SimpleRCA 2/4, BARO 1/4 |
| 8 | Kết quả validation đã công bố; engine phát triển trên pilot cùng bốn case, có luật sinh từ pilot C3 |
| 9 | Ở C3, engine và `base-manual-auto` đúng nhờ cùng luật quy về chủ sở hữu, từ **một tín hiệu duy nhất** ở `ai-worker` |
| 10 | Đã xem thống kê export của run pilot cao điểm; kế hoạch của nó chung ngày log 40 với kế hoạch spike test |
| 11 | Điểm độ thực v2 ở mức kế hoạch đã biết (đạt) |
| 12 | Isolation Forest không vượt được ngưỡng ở `course` và `scheduler`; SimpleRCA dùng `k_sigma` 2, khác mặc định |
| 13 | Vài config còn đường dẫn tuyệt đối của máy cũ; sha256 vẫn khớp |
| 14 | **16 run lỗi không độc lập như con số gợi ý** (giải thích dưới) |
| 15 | Thủ tục phân tích đã chạy thử trên 2 run lỗi và 1 run khỏe pilot |

**Điểm 14 nghĩa là gì.** Bước tung đồng xu ở mục 5.3 giả định các run độc lập với nhau. Thực tế 12 run `normal-mixed` dùng cùng kế hoạch phiên và cùng lịch lỗi, chỉ khác seed; 4 run cao điểm dùng cùng kế hoạch và cùng seed 3004. Các run giống nhau hơn một mẫu ngẫu nhiên, nên p và khoảng tin cậy có thể **lạc quan hơn thực tế**.

**Nhìn lại, bản đăng ký có ba chỗ chưa đúng hoặc thiếu.** Nhóm phát hiện sau khi niêm phong, không sửa bản đăng ký, và ghi thành sai lệch trong findings mục 7:

- **Điểm 2** nói P = 1 ở validation nằm sát mép dung sai 15 giây. Phần đó không đứng vững (mục 2; D10).
- **Mục 2.5** của bản đăng ký viết ở C3 engine đúng "nhờ thành phần E, không do graph". Đây là tóm tắt sai báo cáo validation: C3 cần **cả E lẫn P**, và P đến từ graph (file [`16`](16-week-18-rca-engine-and-m4.md) mục 3.0; D9).
- **Thiếu một điểm về ngày log.** Kế hoạch nhóm 1, dùng cho 12/16 run lỗi, chung ngày 30 và 43 với kế hoạch của run pilot và demo. Nền tải của test vì vậy không hoàn toàn mới so với lúc phát triển engine; mức ảnh hưởng chưa đo (L1, D14; file [`19`](19-week-19-test-campaign-and-analysis.md) mục 2.5).

Hai chỗ đầu là câu diễn giải sai, không đổi giả thuyết, phép kiểm hay con số nào. Chỗ thứ ba khác hẳn: nó là một **giới hạn thật** của kết quả test, phải nêu kèm khi trình bày E2–E5.

### 5.5. E6, E7, E8

- **E7 (thử nghiệm người): không áp dụng.** Đã ra khỏi kế hoạch từ 19/11/2026. Ngày 02/12/2026 Bách xác nhận chưa tìm được người tham gia hợp lệ, tức người không biết testbed. Muốn khôi phục phải quyết **trước** `frozen_at`, nay đã quá mốc.
- **E6 (RCAEval, bộ dữ liệu công khai): Target, ngoài các giả thuyết.** Nhóm đã tái lập được số của BARO trên 90 case RE2-TT (đúng hạng 1 ở mức 0,667) để chắc bộ đọc dữ liệu đúng. Chạy engine trên RCAEval không làm, vì đồ án dừng ở phạm vi MVP.
- **E8 (case study C6): MVP, chỉ mô tả.** Run được chọn trước là `test-c6-normal-mixed-r2`, để không thể chọn run đẹp sau khi xem kết quả.

### 5.6. Chạy thử thủ tục phân tích

`final-analysis.sh` là script chấm đã niêm phong, gồm ba bước:

1. `prepare`: mỗi run chạy pipeline kèm mọi baseline; run lỗi thêm 6 biến thể suy giảm, 4 cấu hình tắt bớt của E5, và engine trên sự cố của robust z.
2. `rca-runs`: chọn tập run để chấm.
3. `evaluate --final-test`: chấm và kiểm định.

Trước khi niêm phong, script đã chạy trọn trên 2 run lỗi pilot (C2, C6) và 1 run khỏe pilot. Lần chạy thử bắt được hai chỗ thiếu: BARO cần cài nhóm thư viện riêng (`uv sync --group baro`), và model Isolation Forest cần file thông tin đi kèm.

Có một thiếu sót lọt qua. Bản đăng ký đòi b, c và khoảng tin cậy ở cả 4 điều kiện E3 chỉ mô tả, nhưng script không gọi lệnh so sánh cho chúng. Tuần 20 chạy bù đúng lệnh đã niêm phong trên dữ liệu có sẵn và ghi là sai lệch (D1).

Review ba lượt bằng agent riêng; lượt cuối không còn lỗi phải sửa.

---

## 6. Task-05 và task-06 (chi tiết ở file 19)

- **Task-05 (PR #141):** 22 run test chạy tuần tự từ checkout sạch của `599f9a0`, khoảng 29 giờ máy. 22/22 slot có run được nhận và giữ đủ trace; 6/6 run khỏe đạt tiêu chí khỏe. Hai sự cố được xử lý theo luật đã viết sẵn: 5 run cao điểm lỗi export lần đầu (runner tự export lại), và một run bị ngắt trước khi bật lỗi (thay cùng seed).
- **Task-06 (PR #142):** chạy trọn `final-analysis.sh`; tập run chấm RCA đủ 16 run lỗi. Kết quả E1–E5 đã sinh nhưng **chưa đọc**, để tuần 20 đọc theo đúng luật. Soát ground truth, chất lượng, lộ đề đều đạt; độ thực v2 đạt 21/22 run.

---

## Tóm tắt

- Tuần 19 khóa mọi thứ trước khi thi thật. Mốc `frozen_at` = merge `599f9a0` (02/12/2026); mọi run test bắt đầu sau mốc này, trên đúng commit đó, code sạch.
- Task-01 viết nốt phép so ghép cặp cho E3/E5; chỉ chạy thử trên một run pilot, kết quả đã công bố trước.
- Task-02: P = 0 của `identity` ở demo C6 là đúng luật, vì không còn triệu chứng nào ở service khác. Không sửa engine.
- Task-03: `dataset-v1` có 22 run: 16 lỗi (4 trùng cao điểm) và 6 khỏe. Export trace v2 sửa giới hạn 1.000 kết quả của Tempo ở cao điểm (độ phủ 0,703 → 0,998).
- Task-07: runner tự xếp bậc bản export; có vấn đề thì chờ 10 phút, export lại một lần, chọn theo luật viết sẵn.
- Task-04: freeze manifest 15 nhóm có sha256, kiểm hai pha. Bản đăng ký: E1, E4 chỉ mô tả; E2 (4 phép so), **E3 là giả thuyết chính** (2 phép so), E5 (5 phép so) có kiểm định.
- Cách kiểm: đếm cặp bất đồng b, c; tính p; nhân theo Holm; đạt khi p Holm < 0,05 và b > c. Cần ít nhất 7 cặp cùng chiều ở E3, 8 cặp ở E2 và E5.
- p Holm ≥ 0,05 thì chỉ được viết "không đủ bằng chứng để kết luận khác biệt".
- 15 điểm đã biết được công bố trước. Về sau phát hiện hai câu diễn giải chưa đúng (không đổi số nào) và một điểm thiếu: ngày log test trùng một phần dữ liệu phát triển, mức ảnh hưởng chưa đo.

## Câu hỏi tự kiểm tra

1. Vì sao code chấm E3/E5 phải viết xong **trước** khi niêm phong, dù tới tuần 20 mới dùng?
   <details><summary>Đáp án</summary>Freeze manifest ghim một commit code phân tích; sau đó chỉ được ghi bài làm và kết quả, không được viết code chấm mới. Hơn nữa giả thuyết E3 phải có công thức cụ thể lúc đăng ký, nên phép so phải tồn tại trước.</details>

2. Vì sao task-01 chỉ chạy thử chuỗi E3 trên một run pilot mà không chạy trên validation?
   <details><summary>Đáp án</summary>Giả thuyết E3 phải viết trước khi thấy kết quả trên dữ liệu bị làm thiếu. Chạy trên validation rồi mới viết thì giả thuyết có thể bị "nắn" theo kết quả. Một run pilot đủ để kiểm code chạy đúng; kết quả của nó cũng được công bố trước.</details>

3. P của `identity` ở run demo C6 bằng 0 vì sao, và vì sao không sửa?
   <details><summary>Đáp án</summary>Cả 4 cửa sổ bất thường của <code>gateway</code> có tín hiệu mạnh nhất là lời gọi tới <code>identity</code>, nên theo luật chúng được tính cho <code>identity</code>. Không còn triệu chứng nào ở service khác để giải thích, nên P = 0. Code làm đúng luật đã ghi trước khi chấm validation; đổi luật là đổi thiết kế sau khi xem demo, phải làm phiên bản mới và chọn lại trên validation.</details>

4. `dataset-v1` có bao nhiêu run, chia thế nào, và vì sao lần lặp 5 chuyển sang `healthy-spike`?
   <details><summary>Đáp án</summary>22 run: 16 lỗi (C2, C3, C4, C6 × lần lặp 2–5) và 6 khỏe (3 mỗi kiểu tải). Lần lặp 5 chuyển sang <code>healthy-spike</code> vì cao điểm thật chỉ có ở đó (10 phút đông nhất gấp khoảng 3,4 lần <code>normal-mixed</code>). Trên <code>normal-mixed</code>, lịch lỗi mặc định đã phủ gần hết đoạn đông nhất nên đặt lại lịch không đổi gì.</details>

5. Vì sao export v1 mất gần 30% trace ở cao điểm C2, và v2 sửa thế nào?
   <details><summary>Đáp án</summary>Tempo trả tối đa 1.000 trace mỗi lần tìm và trả mọi trace chồng lên lát thời gian. Ở C2 cao điểm request treo lâu, nên một lát 2 giây có hơn 4.000 trace chồng lên và bị cắt. V2 gọi lại đúng lát bị cắt với giới hạn 20.000 rồi gộp kết quả.</details>

6. Runner chọn giữa bản export đầu và bản export lại dựa trên gì? Vì sao không dựa trên kết quả RCA?
   <details><summary>Đáp án</summary>Dựa trên bậc (0–3) tính từ thống kê export (lỗi, rỗng, độ phủ, lát bị cắt), rồi độ phủ; hòa thì giữ bản đầu. Nếu dựa vào kết quả RCA thì có thể chọn bản cho điểm đẹp, tức là "chọn bài làm theo đáp án".</details>

7. Pha A và pha B của kiểm freeze khác nhau thế nào?
   <details><summary>Đáp án</summary>Pha A (từ commit code phân tích tới commit niêm phong) chỉ cho sửa <code>docs/</code> và thư mục freeze. Pha B (sau niêm phong) chỉ cho ghi ledger, gắn <code>run_id</code>, ghi kết quả chấm, spec run thay và tài liệu không bị đóng băng. Sửa code hay cấu hình ở pha B là lỗi.</details>

8. Giả thuyết chính E3 nói gì, và cần ít nhất bao nhiêu cặp bất đồng cùng chiều để "đạt"?
   <details><summary>Đáp án</summary>Khi chỉ giữ 10% trace và khi mất hẳn trace, Top-1 toàn trình của engine cao hơn <code>base-manual-auto</code>. Họ có 2 phép so nên p nhỏ nhất bị nhân 2. 6 cặp cho 0,031 × 2 = 0,063, chưa đạt; 7 cặp cho 0,0156 × 2 = 0,031, đạt. Vậy cần ít nhất 7 cặp. Kết quả thật chỉ có 1 cặp ở mỗi điều kiện.</details>

9. Nếu E2 cho p Holm = 0,2 thì báo cáo viết thế nào?
   <details><summary>Đáp án</summary>"Không đủ bằng chứng để kết luận khác biệt", kèm số run, b, c, p, p sau Holm và khoảng tin cậy. Không được viết "engine ngang baseline", vì không thấy khác biệt có thể chỉ do mẫu quá nhỏ.</details>

10. Vì sao 16 run lỗi "không độc lập như con số gợi ý", và điều đó ảnh hưởng gì?
    <details><summary>Đáp án</summary>12 run <code>normal-mixed</code> dùng cùng kế hoạch phiên và cùng lịch lỗi, chỉ khác seed; 4 run cao điểm cùng kế hoạch và cùng seed. Các run giống nhau hơn một mẫu ngẫu nhiên thật, nên p và khoảng tin cậy có thể lạc quan; nhóm đã công bố điều này trước.</details>

11. Khi một run test hỏng, được làm gì và không được làm gì?
    <details><summary>Đáp án</summary>Được chạy run thay với <code>run_id</code> mới, ghi <code>replacement_for_run_id</code>, cùng seed; run hỏng vẫn nằm trong ledger. Không được thay run vì kết quả xấu, không lấy run pilot/demo/validation để bù.</details>

12. Engine đúng 16/16, ngưỡng tĩnh đúng 12/16. Vì sao vẫn không được nói engine hơn?
    <details><summary>Đáp án</summary>Hai bên chỉ khác nhau ở 4 run (b = 4, c = 0). Nếu hai cách thật ra như nhau, cả 4 cặp cùng nghiêng một phía vẫn xảy ra với xác suất 2 × 0,5⁴ = 0,125; sau Holm là 0,25, lớn hơn 0,05. Hơn nữa cả 4 run đều là C3, nên khác biệt chỉ đến từ một cơ chế. Câu đúng là "không đủ bằng chứng để kết luận khác biệt".</details>

13. Sau khi niêm phong mới biết bản đăng ký có câu chưa đúng. Sao không sửa?
    <details><summary>Đáp án</summary>Giá trị của bản đăng ký nằm ở chỗ nó không đổi sau khi có kết quả. Sửa, dù chỉ một câu diễn giải, sẽ làm người đọc không biết điều gì được viết trước. Nhóm giữ nguyên bản cũ và ghi từng chỗ thành sai lệch trong findings. Hai câu diễn giải sai không đổi con số nào; điểm thiếu về ngày log trùng thì được nêu như một giới hạn của kết quả.</details>
