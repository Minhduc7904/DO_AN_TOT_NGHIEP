# Thuật ngữ thực nghiệm: từ telemetry tới campaign (bản v2)

> **File này giải thích gì:** các khái niệm dùng khi chạy thí nghiệm của đồ án, theo đúng thứ tự chúng xuất hiện: camera, người dùng giả, gây lỗi, đáp án, lần chạy, kỳ thi, rồi bảng số cho AI. Mỗi khái niệm có ví dụ thật của testbed v2. Mục 11 giải thích nhóm khái niệm do ADR-007 thêm vào: workload bán thực, hold-out, bộ bằng chứng E1–E8, baseline đã công bố. Bản này thay cho `../weekly-explanations/experiment-concepts.md`, vốn viết cho testbed v1.
>
> **Nguồn gốc (canonical):**
>
> - [ADR-006](../adr/adr-006-trim-project-scope-v1.md) (bộ case MVP, `R = 5`, manifest tối thiểu), [ADR-007](../adr/adr-007-semi-real-workload-and-ai-evidence-v1.md) (workload bán thực, kiểm chứng độ thực, E1–E8, đăng ký trước), [plan-v0.4](../plan/plan-v0.4-24-weeks.md)
> - [evaluation-protocol-v1](../architecture/evaluation-protocol-v1.md) (mục 3, 5, 6, 7, 9, 17), [bản đăng ký trước](../architecture/final-test-preregistration-v1.md), [dataset-v1](../architecture/dataset-v1.md)
> - [telemetry-and-ground-truth-schema-v1](../architecture/telemetry-and-ground-truth-schema-v1.md) (mục 8, 9.1, 12, 16), [telemetry-data-dictionary-v2](../architecture/telemetry-data-dictionary-v2.md)
> - [workload-design-v1](../architecture/workload-design-v1.md), [workload-realism-report-v1](../architecture/workload-realism-report-v1.md), [fault-pilot-report-v1](../architecture/fault-pilot-report-v1.md)
> - Code: [fault manifest v2](../../../aiops-platform/faults/manifests/fault-manifest-v2.json), [`ground_truth/build.py`](../../../aiops-platform/training/src/aiops_training/ground_truth/build.py), [`experiments/README.md`](../../../aiops-platform/experiments/README.md), [`ground-truth.json` của một run C6 thật](../../../aiops-platform/training/evaluations/final-test-v1/case-study-c6/files/ground-truth.json)
>
> Khi ghi chú này khác code hoặc tài liệu gốc thì code và tài liệu gốc đúng.
>
> **Trạng thái:** viết 17/11/2026 như bản thiết kế. Soát lại 28/12/2026: thân bài đã ghi thực tế của tuần 14–21 (số liệu pilot 20–23/11, đợt thi thật 02–03/12). Chỗ nào làm khác thiết kế thì có dòng "Ban đầu … sau đó đổi vì …". Quá trình chi tiết theo tuần đọc ở file [`12`](12-week-13-15-semi-real-workload.md) tới [`21`](21-week-21-error-analysis-and-freeze.md).

Các khái niệm này dễ rối vì chúng **lồng vào nhau**. Ghi chú đi theo trình tự một thí nghiệm thật: có camera (telemetry) → có người dùng giả (workload) → cố tình gây lỗi (fault) → biết chắc đáp án (ground truth) → đóng gói thành đề (scenario, case) → làm bài nhiều lần (run, repetition) → lưu hồ sơ (manifest) → tổ chức kỳ thi (campaign, chia dữ liệu) → cắt dữ liệu thành bảng cho AI (window, feature).

Hai điều cần biết trước:

- **Phần lõi đã chạy thật.** Đợt chạy chính thức ngày 02–03/12/2026 có 22 lần chạy: 16 lần có lỗi và 6 lần khỏe. Cả 4 case C2, C3, C4, C6 đều có lần chạy hợp lệ kèm đáp án.
- **Ví dụ xuyên suốt là C6**: service `identity` (nơi cấp token đăng nhập) bị đóng băng bằng lệnh `docker pause`. C2 (truy vấn database của `course` bị làm chậm) dùng để đối chiếu.

## Cách hình dung chung: một kỳ thi

| Khái niệm | Tương đương trong kỳ thi |
| --- | --- |
| RCA engine (hệ thống AI của đồ án) | **Thí sinh** |
| Telemetry | **Hồ sơ hiện trường** mà thí sinh được xem |
| Fault | **Cách ra đề**: giấu một lỗi vào hệ thống |
| Case (C1–C7) | **Một dạng đề**, có lời giải mẫu |
| Ground truth (`RunGroundTruth`) | **Đáp án niêm phong** |
| Run | **Một lần làm bài** |
| Repetition | **Làm lại cùng dạng đề** với số liệu khác |
| Healthy run (run khỏe) | **Bài không có lỗi**: kiểm tra thí sinh có báo động bậy không |
| Pilot | **Chạy thử đề** để chỉnh độ khó trước khi thi |
| Validation / test | **Thi thử / thi thật** |
| Freeze | **Niêm phong cách chấm** trước khi mở đề thật |
| Data leakage | **Lộ đề** |
| Campaign | **Cả kỳ thi chính thức** |
| Hold-out (ADR-007) | **Đề dự trữ niêm phong**: phần log thật giữ kín, chỉ dùng để kiểm tra traffic sinh ra có giống thật không |
| Đăng ký trước (ADR-007) | **Nộp barem chấm trước khi mở đề**: không sửa được sau khi thấy điểm |
| SimpleRCA, BARO | **Thí sinh đối chứng đã có tên tuổi**: phương pháp đã công bố, không phải do nhóm tự đặt |
| RCAEval | **Thi thử ở trường khác**: bộ đề công khai không do nhóm ra. Đồ án không thi ở đây (mục 11.4) |

---

## 1. Telemetry: camera gắn trong hệ thống

**Ý chính:** telemetry là dữ liệu hệ thống tự phát ra khi chạy. Có ba loại: metric (con số theo thời gian), trace (hành trình của một request) và log (dòng nhật ký). Cách ba loại được nối bằng `trace_id` đã giải thích ở [khái niệm nền](02-basic-concepts.md) nhóm 6. Ở đây chỉ xem chúng trông thế nào trong C6.

```text
Metric : lms_dependency_error_count_total{service_name="gateway",
         dependency_identity="gateway-identity-token"}            → tăng
Trace  : span CLIENT "gateway-identity-token POST /internal/v1/auth/service-token" lỗi;
         trace không có span của service đích (request không tới course)
Log    : dependency.failure, dependency_identity=gateway-identity-token,
         span_id trùng đúng span CLIENT lỗi
```

Ba chi tiết thực tế ảnh hưởng tới mọi bước sau:

- **Dữ liệu tới kho có độ trễ.** Log mất khoảng 2 giây, trace 2,5 giây, metric dạng bộ đếm 4–10 giây. Vì vậy hệ thống chỉ được coi một ô thời gian là "đủ dữ liệu" sau khi ô đó kết thúc thêm 10 giây.
- **Kho chỉ giữ 24 giờ**, và lần chạy sau xóa sạch dữ liệu của lần trước. Nên phải xuất dữ liệu ra file ngay sau mỗi lần chạy.
- **Container bị `docker pause` mất lô span khoảng 2 giây cuối của chính nó.** Vì vậy ở C6, bằng chứng trực tiếp về `identity` là **sự im lặng**, không phải span lỗi.

## 2. Workload: người dùng giả lập

**Ý chính:** không có ai dùng hệ thống thì camera không quay được gì. Workload là traffic giả do công cụ k6 tạo ra. Nó đi qua `gateway` theo các luồng nghiệp vụ W1–W7, ví dụ học bài, làm quiz, upload, AI soạn bài.

**Bốn mức độ giống thật.** ADR-007 chia traffic thành bốn mức:

- **Mức 1:** chuỗi request cố định lặp lại. Dùng để kiểm tra nhanh và làm mốc so sánh.
- **Mức 2:** người dùng ảo có hồ sơ, mục tiêu và trạng thái, tự chọn thao tác tiếp theo theo xác suất nhóm tự đặt. Dùng cho giảng viên, admin và job lịch.
- **Mức 2+:** phát lại **phiên học viên thật** lấy từ log của một LMS Moodle. Đây là nguồn traffic chính.
- **Mức 3 dạng offline:** nhờ LLM viết sẵn nội dung. Mức này là Stretch và **không làm**.

Traffic trộn phiên học viên thật với phần mô phỏng như vậy gọi là **bán thực**. Chi tiết ở [case và workload](09-cases-and-workload.md) mục 4 và mục 11 dưới đây.

**Hai profile khỏe.** Profile là một cấu hình tải có tên và phiên bản, không kèm lỗi:

| Profile | Là ngày nào | Phiên học viên |
| --- | --- | ---: |
| `normal-mixed@v1` | Một ngày học thường | 1.246 |
| `healthy-spike@v1` | Ngày cao điểm trước hạn quiz: rất đông nhưng không có lỗi | 4.221 |

Hai con số trên là của kế hoạch gốc. Mỗi tập train, validation, test lấy ngày log khác nhau nên số phiên hơi khác; ví dụ kế hoạch `normal-mixed` của run test C6 có 1.151 phiên học viên. Ban đầu protocol còn đề xuất ba profile đối chứng (thông báo hàng loạt, upload cao điểm, job AI). Sau pilot nhóm **không thêm**, vì run khỏe `normal-mixed` đã có đủ lượt upload và lời gọi AI mà bộ đo không báo nhầm.

**Mọi run có lỗi đều có workload chạy song song**, để tạo nhiễu nền giống hệ thống đang có người dùng.

**Hai loại "seed" dễ nhầm.** Seed nói chung là con số khởi tạo bộ sinh ngẫu nhiên.

- **Workload seed** quyết định phần ngẫu nhiên của k6. Cùng seed thì **kế hoạch phiên** trùng hoàn toàn. Chuỗi thao tác thật chỉ trùng khoảng 98,5% (265/269 phiên trong phép thử tái lập), vì vài phiên phải thử lại sau lỗi mạng.
- **Dữ liệu seed** là các dòng nạp sẵn vào database (id bắt đầu bằng `5eed`). Nó chỉ tạo quy mô dữ liệu, không tạo trace hay log.

Một điểm quan trọng khi đọc kết quả: ở mức 2+, đổi workload seed **không đổi phiên nào được phát**. Phiên do ngày log quyết định; seed chỉ đổi phần phụ như gán tài khoản và độ kiên nhẫn. Vì vậy ba run chỉ khác seed không phải ba mẫu độc lập (mục 9).

## 3. Fault injection: cố tình gây lỗi

**Ý chính:** nhóm chủ động làm hỏng một chỗ, đúng lúc mình chọn, để biết chắc thủ phạm. Fault phải mặc định tắt, bật tắt được, lặp lại được và **không sửa code nghiệp vụ**.

Mỗi cơ chế gây lỗi có một mã từ FA tới FH. Fault của C6 là FG, ghi theo các trường của ground truth như sau (chép từ run test C6 thật):

```text
fault_id          : FG
fault_type        : dependency_unavailable   (một phụ thuộc không dùng được)
fault_target      : identity
fault_target_kind : service
fault_intensity   : container pause identity
fault_parameters  : kéo dài 300 giây; IDENTITY_SERVICE_TOKEN_TTL_SECONDS = 60
fault_start       : 2026-12-02T22:20:02.612Z   ┐ giờ của lệnh bật/tắt thành công,
fault_end         : 2026-12-02T22:25:02.618Z   ┘ không suy ra từ telemetry
```

TTL (time to live) là thời hạn của token dịch vụ, tức "thẻ nhân viên" mà các service dùng khi gọi nhau. Mặc định là 600 giây. Mọi run thí nghiệm, kể cả run khỏe, đặt 60 giây để run khỏe và run lỗi cùng cấu hình.

Lỗi C6 lan như sau:

```text
pause identity ──► đăng nhập qua gateway bị cắt sau 5 giây chờ → lỗi ngay
               ──► request khác vẫn chạy nếu token dịch vụ của gateway còn hạn   ← "khoảng yên lặng"
               ──► token hết hạn, gateway xin token mới không được
               ──► MỌI route qua gateway trả lỗi 5xx, dù course, media vẫn khỏe
unpause        ──► hệ thống hồi phục
```

**Khoảng yên lặng** có vì gateway giữ sẵn một token và dùng tiếp tới khi hết hạn. Khoảng này dài bao lâu tùy lúc pause rơi vào đâu trong chu kỳ làm mới token, nên về lý thuyết nằm trong 0–60 giây. Pilot đo được 10–20 giây ở lịch mặc định và 1,2–10 giây lúc cao điểm. Con số 70–74 giây trong các ghi chú cũ là của một lần kiểm tra nhanh trúng pha muộn, không phải giá trị đặc trưng.

**Đừng nhầm khoảng yên lặng với cờ `telemetry_silent`.** Khoảng yên lặng nói về người dùng: họ chưa thấy lỗi. Cờ `telemetry_silent` nói về `identity`: nó ngừng "thở", bộ đếm CPU đứng yên. Ở C6 cờ này bật gần suốt thời gian pause, khoảng 305–310 giây.

**Fault của C2** (mã FC): đặt một proxy tên toxiproxy trước database của `course` rồi chèn trễ 200 ± 20 ms trong 600 giây. `fault_type` là `dependency_latency`. Ở pilot, truy vấn của `course` tăng từ trung bình 1,3 ms lên 289 ms và không có span lỗi nào. Thiết kế cũ của C2 là "export CSV giữ kết nối database". Nhóm bỏ thiết kế đó vì không khớp code: export đọc từng khối 500 dòng (`EXPORT_CHUNK_SIZE = 500`) nên không giữ truy vấn dài.

**Ai bật tắt fault.** Công cụ `fault-schedule.mjs` đọc **fault manifest** (file khai báo cường độ, thời lượng, giờ bật của từng case) rồi gọi `fault-control.mjs` đúng giờ. Mỗi lệnh ghi một dòng JSON có giờ UTC vào nhật ký. `fault_start` và `fault_end` lấy từ nhật ký này.

**Lỗi trùng cao điểm tải (ADR-007).** Thiết kế: mỗi case MVP có ít nhất một run test đặt fault đúng lúc tải lên đỉnh, để tải cao hợp lệ lẫn với sự cố. Thực tế đã làm: lần lặp thứ 5 của cả 4 case chạy trên `healthy-spike` và canh đúng cao điểm.

## 4. Ground truth: đáp án niêm phong

**Ý chính:** vì tự tay gây lỗi nên nhóm biết chắc đáp án. Đáp án của mỗi run nằm trong file `ground-truth.json` theo khuôn `RunGroundTruth`. Đây là bản ghi **bất biến** (ghi xong không sửa) chép lại điều thực sự đã xảy ra. Ngoài đời không có đáp án như vậy, và đó là lý do đồ án phải dựng testbed.

Các nhóm trường chính (thiếu trường bắt buộc thì code từ chối ghi file):

| Nhóm trường | Trường | Run khỏe ghi gì |
| --- | --- | --- |
| Định danh | `ground_truth_schema_version`, `scenario_id`, `run_id`, `repeat_index`, `run_status`, `run_start`, `run_end` | `scenario_id = healthy` |
| Workload | `workload_profile`, `workload_seed`, `workload_parameters`, `workload_start`, `workload_end` | Đủ như run lỗi |
| Fault | `fault_id`, `fault_type`, `fault_target`, `fault_target_kind`, `fault_intensity`, `fault_parameters`, `fault_start`, `fault_end` | `fault_type = none`, còn lại trống |
| Đáp án RCA | `root_cause_service`, `root_cause_component`, `expected_symptom`, `expected_propagation_path`, `expected_evidence` | Hai trường đầu trống; triệu chứng ghi "không có fault" |
| Riêng lỗi xác thực | `expected_symptom_services`, `expected_symptom_lag` | Trống |
| Kiểm chứng và nguồn gốc | kết quả bật/tắt, `verification_checks`, `invalid_reasons`, `code_commit` | Bật/tắt ghi `not_applicable` |

Đáp án của C6:

```text
root_cause_service        = identity     ← đáp án chính để chấm
root_cause_component      = identity     ← chi tiết hơn, chỉ làm bằng chứng
expected_propagation_path = identity → gateway-identity-token → gateway → <worker>-identity-token
expected_symptom_services = [gateway]
expected_symptom_lag      = 0 tới 90 giây   (TTL 60 giây + biên 30 giây)
```

Nhánh cuối `<worker>-identity-token` là kỳ vọng ghi từ thiết kế. Pilot chưa xác nhận được nhánh này.

Ba quy tắc giữ đáp án đúng và không bị lộ:

- **`fault_start` lấy từ lệnh bật lỗi**, không suy từ bất thường đầu tiên. Nếu lấy từ bất thường thì đáp án được làm bằng chính tín hiệu mà detector dùng, và detector sẽ "khớp đáp án" một cách vòng vo.
- **Chống lộ đề:** detector, RCA engine và mọi baseline **không được nhận** `fault_*`, `root_cause_*`, `expected_*`, `scenario_id`, `case_id`. Lệnh `check-leakage` tự kiểm việc này.
- **Fault không gây ra triệu chứng tối thiểu thì run là `invalid`** và bị loại, không bị tính là "AI trượt". Với run test C6, phép kiểm thấy bộ đếm CPU của `identity` tăng 5,6 giây trong đoạn trước lỗi và tăng 0 giây trong lúc lỗi, nên run đạt.

`run_status` có ba giá trị. `valid` là dùng được. `invalid` là có vi phạm, ví dụ bật lỗi không trọn hoặc không thấy triệu chứng. `failed` là không có cả cửa sổ tải.

## 5. Scenario và case: dạng đề

**Ý chính:** fault là **cơ chế gây lỗi** (FA–FH). Case là **kịch bản + chuỗi nhân quả + đáp án** dùng để chấm (C1–C7). Scenario là "công thức" một lần chạy: workload nào, fault nào, bật tắt lúc nào.

Trong tài liệu thiết kế, `scenario_id` mang mã fault (`FG`) rồi mới suy ra case. Khi cài, nhóm ghi thẳng mã case vào `scenario_id` (`C6`, hoặc `healthy`), và để mã fault ở `fault_id`.

Bốn case MVP theo ADR-006, với cường độ đã chốt trong fault manifest v2:

| Case | Fault | Cường độ và thời lượng | `root_cause_service` | `root_cause_component` |
| --- | --- | --- | --- | --- |
| C2 | FC, trễ database của `course` | 200 ± 20 ms, 600 giây | `course` | `course-postgres` |
| C3 | FD, nhà cung cấp LLM chậm | 30 giây + ngẫu nhiên 0–5 giây, 900 giây | `ai` | `ai-llm-provider` |
| C4 | FA, trễ kho file MinIO | 300 ± 30 ms ở cả `media` và `media-worker`, 600 giây | `media` | `media-minio` |
| C6 | FG, pause `identity` | Dừng hẳn, 300 giây | `identity` | `identity` |

Bốn case có bốn đáp án khác nhau, nên một cách xếp hạng "đoán bừa cố định" chỉ đúng được một case. Trên tập test, mốc đoán cố định đúng 4/16, chính là 4 run C6, vì `identity` đứng đầu thứ tự cố định.

Cả 4 case đã qua pilot, validation, demo và thi thật. Ba case Target C1, C5, C7 **không làm**: chúng chưa có công cụ gây lỗi, và phạm vi đã chốt dừng ở MVP. Mô tả chi tiết từng case ở [case và workload](09-cases-and-workload.md).

## 6. Run: một lần chạy thật

**Ý chính:** run là một lần thực thi scenario từ đầu đến cuối, sinh ra một bộ telemetry thật. Workload của mỗi run dài 2.880 giây, tức 48 phút. Đây là run test C6 `test-c6-normal-mixed-s3001-20261202t220113z`, tính từ lúc k6 bắt đầu bắn traffic:

```text
 reset+seed   warm-up     khỏe trước lỗi       FAULT ACTIVE (identity bị pause)        recovery
 ────┼───────────┼───────────────┼══════════════════════════════════════════┼──────────────────────┼──► giây
     0          360            1.080                                       1.380                 2.880
     │ bỏ qua,   │ báo động ở    │ đăng nhập lỗi ngay; hết khoảng yên lặng   │ unpause,             │
     │ không     │ đây = báo     │ thì mọi route lỗi.                        │ quan sát hồi phục    │
     │ chấm      │ động giả      │ Incident được báo ở giây 1.147 (sau 67 s) │                      │
                 k6 bắn traffic suốt quá trình (nhiễu nền)
```

- **Reset + seed** xóa sạch rồi dựng lại hệ thống, để run này không bị run trước ảnh hưởng.
- **Warm-up** bỏ qua vì số liệu lúc khởi động còn lộn xộn.
- **Báo động ở đoạn khỏe** là báo động giả (false positive). Run khỏe không có pha fault nên mọi báo động của nó đều là giả.

Các case khác cùng lịch, chỉ khác độ dài pha fault: C2 và C4 là 600 giây, C3 là 900 giây. Đoạn hồi phục luôn còn ít nhất 600 giây. Khi canh cao điểm thì giờ bật fault dịch theo đỉnh tải.

**Quy tắc quan trọng:** fault phải kéo dài hơn độ trễ triệu chứng của chính case đó, cộng thời gian hệ thống cần để chắc chắn. Nếu không, triệu chứng chưa kịp lộ thì fault đã tắt, và thí sinh trượt do đề chứ không do AI. Ví dụ C3: job AI đầu tiên trong pilot có lần tới tận giây 329 của cửa sổ lỗi (không tính run C6, nơi đăng nhập bị chặn). Cộng 35 giây cho một lời gọi LLM, 10 giây thu thập và 135 giây độ trễ báo cho phép, ra 509 giây. Ban đầu C3 đặt 600 giây. Biên đó quá mỏng nên nhóm tăng lên 900 giây.

## 7. Repetition và experiment

**Ý chính:** chạy cùng một dạng đề nhiều lần để biết kết quả tốt có phải do may mắn không.

- `repeat_index`: lần lặp thứ mấy, từ 1 tới `R`. ADR-006 chọn **`R = 5`** cho mỗi case MVP, và campaign giữ đúng số này.
- `run_id`: mã của một lần chạy cụ thể, **không bao giờ dùng lại**. Chạy lại là run mới và phải ghi nó thay cho run nào.

`run_id` thật gồm tập, case, profile, seed và giờ bắt đầu:

```text
test-c6-normal-mixed-s3001-20261202t220113z
 │    │       │        │          └ giờ bắt đầu (UTC)
 │    │       │        └ workload seed 3001
 │    │       └ profile
 │    └ case (hoặc "healthy")
 └ tập: pilot, train, validation, test
```

Thiết kế còn có `experiment_id` để gom các run cùng họ. Khi cài, nhóm không cần trường này: **run spec** (phiếu đặt hàng của một run) và **dataset manifest** (danh sách mọi run của kỳ thi) đã đủ để biết run nào thuộc đâu. Mọi run, kể cả run hỏng, được ghi vào sổ `ledger.jsonl` chỉ cho thêm dòng.

Quan hệ: **1 case → 5 lần lặp → 5 run hợp lệ**.

## 8. Manifest và artifact: hồ sơ của mỗi run

**Ý chính:** manifest là "lý lịch" cho biết run được tạo ra thế nào; artifact là các file run sinh ra. Mỗi run có một thư mục riêng `aiops-platform/experiments/runs/<run_id>/`:

| File | Là gì |
| --- | --- |
| `run-spec.json` | Phiếu đặt hàng: tập, case, profile, seed, lịch lỗi |
| `run-manifest.json` | Lý lịch: commit, cấu hình, giờ của từng bước, đạt hay trượt từng cửa kiểm |
| `workload/`, `faults.jsonl` | Nhật ký tải thật và nhật ký bật tắt fault |
| `telemetry/` | Metric, trace, log dạng Parquet, kèm `manifest.json` |
| `telemetry/quality-report.json` | Phiếu kiểm chất lượng: `pass`, `partial` hoặc `fail` |
| `ground-truth.json` | Đáp án |

Người ta hay gọi tên ba loại artifact theo vai trò. **Telemetry artifact** là "đoạn phim camera". **Prediction artifact** là "bài làm", tức một `RcaIncidentResult` cho mỗi sự cố. **Evaluation artifact** là "bảng điểm" sau khi so với đáp án.

Vì đã lưu "đoạn phim", có thể **chấm một run theo nhiều cách mà không chạy lại testbed**. Đây là nền của hai phép đo: E5 (bỏ từng thành phần của engine) và E3 (đưa cho mọi phương pháp bản phim bị cắt bớt: giữ 50% hoặc 10% trace, log mất `trace_id`, mất hẳn một nguồn). Giống cho nhiều thí sinh xem cùng một đoạn phim, hoặc xem cùng một bản phim bị cắt.

## 9. Campaign và chia dữ liệu: kỳ thi chính thức

**Ý chính:** campaign là đợt chạy đầy đủ để lấy số liệu chính thức cho báo cáo. Toàn bộ dữ liệu có 32 run, chia thành ba tập dùng cho ba việc khác nhau:

| Tập | Gồm những run nào | Dùng để | Tương đương |
| --- | --- | --- | --- |
| **train** | 4 run khỏe (2 mỗi profile) | Học "bình thường" trông thế nào | Học bài |
| **validation** | 4 run lỗi (lần lặp 1 của mỗi case) + 2 run khỏe (1 mỗi profile) | Chọn ngưỡng, cửa sổ, tham số của engine và baseline | Thi thử |
| **test** | 16 run lỗi (lần lặp 2–5) + 6 run khỏe (3 mỗi profile) | **Chỉ để chấm**, cấm chỉnh gì thêm | Thi thật |

Trong 16 run lỗi của test, 12 run chạy trên `normal-mixed` và 4 run (lần lặp 5) chạy trùng cao điểm của `healthy-spike`. Đợt chạy test diễn ra ngày 02–03/12/2026, đủ 22/22 run đạt cửa kiểm.

Trước validation còn có **pilot**: chạy thử từng case để đo độ trễ lan truyền và chốt cường độ, thời lượng. Run pilot đã dùng để chỉnh thì không được tính điểm.

Bốn quy tắc chống lộ đề:

- **Chia theo run, không theo ô thời gian.** Các ô chồng nhau rất giống nhau. Để ô 00:15 ở train và ô 00:30 ở test là đã cho xem đề trước.
- **Run lỗi không dùng để học "bình thường"**, cũng không dùng để huấn luyện mô hình có nhãn.
- **Niêm phong và đăng ký trước khi thi thật.** Ngày 02/12/2026, giả thuyết, ngưỡng, tham số, seed, cường độ fault và cách tính thống kê được commit vào repo trước khi chạy run test đầu tiên. Xem điểm test rồi quay lại chỉnh là vi phạm. Danh sách đầy đủ ở [`17`](17-week-19-freeze-and-preregistration.md) mục 5.
- **Gặp bug thật** thì tăng phiên bản và chạy lại **toàn bộ** phần bị ảnh hưởng, không chỉ case điểm xấu.

**Giới hạn phải nói khi báo cáo: 16 run lỗi không độc lập.** 12 run `normal-mixed` dùng cùng một kế hoạch tải và chỉ khác seed; 4 run cao điểm dùng cùng kế hoạch và cùng seed. Mỗi case chỉ có 4 run test. Vì vậy kết quả luôn báo theo từng case, kèm hai công cụ thống kê:

- **Khoảng tin cậy 95% bằng bootstrap:** lấy mẫu lại nhiều lần để ước lượng con số dao động bao nhiêu ([`02`](02-basic-concepts.md) mục 8.6).
- **Kiểm định McNemar:** so engine với một baseline trên cùng các run, chỉ đếm những run mà đúng một bên trả lời đúng ([`02`](02-basic-concepts.md) mục 8.7). Khi so với nhiều baseline cùng lúc thì chỉnh thêm bằng Holm (mục 8.8).

Khi phép kiểm không đạt, câu đúng là "không đủ bằng chứng để kết luận khác biệt". Câu đó không có nghĩa hai bên như nhau.

## 10. Từ telemetry đến bảng cho AI: window và feature

**Ý chính:** AI không đọc từng trace hay từng dòng log. Telemetry được cắt thành **ô thời gian (window) dài 30 giây, trượt mỗi 15 giây**. Cứ 15 giây có một "ảnh tóm tắt" của 30 giây gần nhất. Mỗi cặp (service, ô) thành một dòng trong bảng. Mỗi cột là một **feature**, tức một con số tóm tắt.

Ban đầu thiết kế dùng ô 60 giây. Khi chọn trên validation, cả hai độ dài đều có cấu hình bắt đủ 4 lỗi mà không báo động giả. Nhóm chọn 30 giây vì nó cho phép báo sớm hơn: khoảng chấp nhận trễ là 75 giây, so với 120–135 giây của ô 60 giây.

Có ba bảng, theo ba loại đối tượng:

| Bảng | Một dòng là | Cột tiêu biểu |
| --- | --- | --- |
| Service | (service, ô) | `error_rate`, `latency_p95`, `trace_error_rate`, `log_error_rate`, `telemetry_silent` |
| Cạnh | (bên gọi → bên được gọi, ô) | `call_count`, `error_ratio`, `timeout_ratio`, `duration_p95` |
| Hàng đợi | (hàng đợi RabbitMQ, ô) | `messages_ready`, `messages_unacked`, `consumers` |

(`p95` là mức mà 95% số request nhanh hơn, xem [`02`](02-basic-concepts.md) mục 8.1.)

C6 nhìn qua các bảng này:

| Thời điểm | `gateway` (bảng service) | Cạnh `gateway → gateway-identity-token` | `identity` |
| --- | --- | --- | --- |
| Trước lỗi | Tỉ lệ lỗi thấp | `error_ratio` = 0 | Có nhịp bình thường |
| Ngay sau pause | Lỗi ở route đăng nhập | Vẫn 0, vì token còn hạn | `telemetry_silent` bật |
| Sau khi token hết hạn | Lỗi trên mọi route | `error_ratio` = 1,0 | `telemetry_silent` vẫn bật |

(Hai giá trị 0 và 1,0 là số đo ở lần chạy thử tuần 14; các ô còn lại chỉ ghi xu hướng.)

Ba điều cần nhớ:

- **"Không có dữ liệu" khác "bằng 0", và "có mẫu" chưa chắc "còn sống".** Khi một runtime ngừng, Prometheus vẫn có mẫu của nó thêm khoảng 5 phút với giá trị đứng yên. Nên feature phải nhìn **mức tăng** của bộ đếm, không nhìn "có mẫu hay không". Khi `telemetry_silent` bật, các cột khác để trống chứ không điền 0. Tương tự, worker không có API nghiệp vụ nên cột HTTP của worker là "không áp dụng", và log của worker chưa được gắn (`not_instrumented`).
- **Bảng cạnh thường là nơi thấy lỗi rõ nhất**, vì nó cho biết ai gọi ai bị chậm hoặc lỗi. Ở C6 đó là cạnh tới `gateway-identity-token`.
- Ba bảng này mới là thứ detector và RCA engine thật sự xử lý. Cách dùng ở [thiết kế phần AI/RCA](08-ai-rca-design.md).

---

## 11. Khái niệm mới từ ADR-007

**Ý chính:** ADR-007 (17/11/2026) thêm hai nhóm khái niệm. Nhóm thứ nhất trả lời "dữ liệu có giống thật không". Nhóm thứ hai trả lời "bằng chứng nào cho thấy AI có ích". Giải thích kỹ hơn, kèm bài báo gốc: [`research-defense/`](research-defense/README.md).

### 11.1. Workload bán thực và log Moodle

- **Bán thực** = phần học viên lấy từ **hành vi thật**, phần còn lại mô phỏng. "Phát lại" nghĩa là giữ nguyên thứ tự thao tác và thời gian nghỉ của một người thật trong một phiên, chỉ đổi tài khoản thật sang tài khoản seed.
- **Nguồn:** log Moodle Unistudium 2022 của Đại học Perugia (Franzoni, Biondi, Milani; `[L-Unistudium]`, https://zenodo.org/records/13763175, giấy phép CC BY 4.0). Log có 1.234 người dùng, 208.109 sự kiện, 4 khóa, 91 ngày, giờ ghi tới từng giây. Log không commit vào repo; repo có script tải và kiểm sha256.
- **Ánh xạ:** Moodle là một LMS thật nên sự kiện của nó (xem khóa, xem bài, làm quiz) đổi được sang API của testbed. **95,2%** số dòng (198.095/208.109) đổi được. Ước tính ban đầu là 90,6%, trước khi có bảng ánh xạ đầy đủ.
- **Nén lịch:** một ngày còn 48 phút, nhưng chỉ nén **giờ bắt đầu phiên**. Thời gian nghỉ bên trong phiên giữ nguyên, nên từng người vẫn thao tác với nhịp thật.
- **Giờ bắt đầu phiên lấy đúng từ log**, ở độ phân giải 30 giây. Thiết kế ban đầu định sinh giờ này bằng phân phối Poisson, tức là giả sử người dùng tới ngẫu nhiên và độc lập. Nhóm bỏ cách đó vì Poisson chỉ là xấp xỉ, trong khi đã có giờ thật. Giờ thật còn giữ được độ "dồn cục" của các đợt đăng nhập.
- **Vì sao không phát lại OULAD:** bộ OULAD lớn hơn nhưng chỉ có tổng số click mỗi ngày (Kuzilek et al. 2017, `[L-OULAD]`, https://pmc.ncbi.nlm.nih.gov/articles/PMC5704676/), nên không dựng lại được phiên. Nó chỉ dùng làm nguồn tham số cho mức 2.

### 11.2. Hold-out và ba nguồn tải

**Vấn đề cần giải:** nói "traffic của em giống người thật" thì phải đo được. Cách làm gồm ba phần.

**Phần 1, giữ lại đề dự trữ.** Log được chia theo thời gian: 60 ngày đầu là đoạn **xây** (dùng để dựng workload), 31 ngày cuối là **hold-out** (giữ kín, không bao giờ dùng để chỉnh tham số). Giống ôn thi bằng đề cũ nhưng giữ riêng một bộ đề để tự kiểm tra cuối cùng.

**Phần 2, so ba nguồn tải với hold-out** bằng cùng một bộ đo: mức 1 (máy bắn request), mức 2 thuần giả định, và bán thực. Phải so cả ba vì một con số đứng một mình không cho biết gần hay xa.

**Phần 3, đo bằng 7 tiêu chí** về số thao tác mỗi phiên, độ dài phiên, thời gian nghỉ và tỉ lệ loại thao tác. Hai thước đo chính là **KS D** (khoảng cách lớn nhất giữa hai đường phân phối, 0 là trùng khít) và **JSD** (hai bảng tỉ lệ khác nhau bao nhiêu, 0 là giống hệt). Cả hai được giải thích ở [`02`](02-basic-concepts.md) mục 8.9.

**Kết quả thật, theo hai bộ tiêu chí:**

- **Tiêu chí v1** dùng ngưỡng cố định chốt trước: JSD < 0,05; KS D < 0,1; trung vị lệch dưới 10%. Bán thực gần hold-out nhất ở mọi đại lượng nhưng chỉ đạt 6/7 tiêu chí, nên **theo v1 chưa được nói "giống thật"**. Tiêu chí trượt là trung vị thời lượng phiên, lệch −42%.
- **Vì sao cần v2.** Khi đo thử, hai nửa của chính log thật cũng lệch nhau −37% ở đại lượng đó. Một thước đo mà hàng thật cũng không qua thì không phân biệt được gì. **Tiêu chí v2** đổi câu hỏi thành: traffic sinh ra có lệch hold-out nhiều hơn mức các nhóm ngày thật vẫn thường lệch không? v2 được đăng ký trước, và v1 vẫn báo song song.
- **Kết quả v2:** 10/10 run train/validation đạt, 21/22 run test đạt. Run test trượt là C2 lúc cao điểm, vì lỗi làm 46% phiên dừng sớm. Hai nguồn đơn giản đều trượt với điểm lệch tối đa.

Câu được phép nói: "traffic **học viên** bán thực giống thật **theo tiêu chí v2**", kèm bốn giới hạn ở [`12`](12-week-13-15-semi-real-workload.md) mục 6.6. Giới hạn quan trọng nhất: v2 không chứng minh sinh viên Perugia giống người dùng của LMS đề tài.

### 11.3. Bộ bằng chứng E1–E8

Tám phép đo, mỗi phép trả lời một câu hỏi về AI. Cột cuối là việc đã xảy ra; con số và cách đọc nằm ở [`08`](08-ai-rca-design.md) mục 7.4 và [`20`](20-week-20-final-test-results.md).

| # | Hỏi gì | Đã làm thế nào |
| --- | --- | --- |
| E1 | Detector học từ dữ liệu có ít báo động giả hơn ngưỡng cố định lúc cao điểm khỏe không? Có phát hiện sớm hơn không? | Đã đo trên 22 run test; chỉ mô tả |
| E2 | Engine có chỉ đúng thủ phạm nhiều hơn các baseline không? | Đã đo, có kiểm định với 4 baseline |
| E3 | Khi camera bị thiếu (mất trace, mất log…), ai giữ được độ chính xác? | **Giả thuyết chính**, có kiểm định |
| E4 | Quy trình thủ công phải mở bao nhiêu trace, dashboard, log? | Đã đo; chỉ mô tả |
| E5 | Bỏ từng thành phần của engine thì kết quả đổi thế nào? | Đã đo, có kiểm định |
| E6 | Engine có chạy được trên bộ đề công khai RCAEval không? | **Không làm** (Target); chỉ tái lập được số của BARO |
| E7 | Người thật có nhanh hơn khi có báo cáo của engine không? | **Không áp dụng**, bỏ ngày 19/11/2026 (mục 11.5) |
| E8 | Trên một sự cố C6 cụ thể, chuỗi bằng chứng của engine trông thế nào? | Đã viết; chỉ mô tả |

"Chỉ mô tả" nghĩa là báo số đo được mà không làm phép kiểm thống kê, nên không được kết luận bên nào hơn.

### 11.4. Baseline đã công bố và benchmark công khai

**Baseline** là đối thủ để so, nhằm biết phần phức tạp của engine có đáng không. Nếu mọi baseline đều do nhóm tự đặt, hội đồng có thể nghi đối thủ yếu. Vì vậy có hai baseline lấy từ bài báo:

- **SimpleRCA** (Fang et al. 2025, `[L-Fang2025]`, https://arxiv.org/abs/2510.04711): đếm số cảnh báo của từng service, service nhiều cảnh báo nhất xếp đầu. Cảnh báo có thể là metric lệch xa mức thường, trace chậm gấp 3 lần, hoặc log có từ khóa lỗi. Luật đơn giản này có Top-1 cao hơn phương pháp mới nhất ở 7/11 bộ dữ liệu của bài.
- **BARO** (Pham et al., FSE 2024, `[L-BARO]`, https://arxiv.org/abs/2405.09330): so đoạn metric sau sự cố với đoạn trước sự cố, metric nào lệch xa thói quen nhất thì service của nó đứng đầu.

**RCAEval** (Pham et al., WWW 2025 Companion, `[L-RCAEval]`, https://arxiv.org/abs/2412.17015) là bộ đề công khai 735 case trên ba hệ thống mẫu. Thiết kế: chạy engine trên bộ này để xem nó có chỉ khớp với lỗi do nhóm tự ra không. Thực tế: nhóm chỉ dùng 90 case của phần RE2-TT để kiểm bản cài BARO, và số thu được khớp số công bố (đúng hạng 1 ở 66,7% case). Phần chạy engine không làm, vì phạm vi dừng ở MVP. Do đó đồ án **chưa có bằng chứng** về khả năng tổng quát sang hệ thống khác.

### 11.5. Thử nghiệm người (E7)

**Thiết kế ban đầu:** mời 6–10 người, mỗi người làm **cả hai** điều kiện (có và không có báo cáo của engine), đổi thứ tự giữa các người. Kiểu này gọi là *within-subject*: so ngay trên cùng một người nên cần ít người hơn. Mẫu tham khảo là LogAssist (IEEE TSE 2022, `[L-LogAssist]`, https://ece.uwaterloo.ca/~wshang/pubs/TSE2021_LogAssist.pdf) với 19 người.

**Thực tế:** nhóm bỏ E7 ngày 19/11/2026 vì không có người tham gia hợp lệ. Hệ quả cần nhớ khi bảo vệ: đồ án **không có số đo nào về người thật**. `base-manual-auto` là chương trình mô phỏng quy trình thủ công, không phải người, nên không được suy ra "engine giúp kỹ sư nhanh hơn X lần".

---

## Ghép tất cả lại

```text
Case C6 (dạng đề) = fault FG (pause identity 300 s, TTL 60 s) + workload bán thực + giờ bật/tắt
        │
        ▼  chạy 5 lần (repeat 1..5) → 5 run, mỗi run một run_id
        │
  Mỗi run: reset+seed → warm-up → khỏe → FAULT → recovery   (k6 chạy suốt, OTel thu telemetry)
        │
        ├─► ground-truth.json (đáp án niêm phong: root_cause_service = identity)
        └─► telemetry/ (xuất ngay, vì run sau xóa sạch kho)
                 │
                 ▼  cắt window 30s/15s → feature → detector → incident → xếp hạng nghi phạm
        RcaIncidentResult ("nghi phạm: 1. identity, ...")
                 │
                 ▼  mở đáp án, so sánh
        Evaluation artifact (Top-1 đúng hay sai, phát hiện sau bao nhiêu giây, ...)

Làm như vậy cho C2, C3, C4, C6 (20 run lỗi) + 12 run khỏe,
chia train / validation / test theo run → đăng ký trước → Campaign → số liệu E1–E5, E8 cho báo cáo
```

## Tóm tắt

- Thứ tự cần nhớ: telemetry → workload → fault → ground truth → scenario/case → run → repetition → manifest → campaign → window/feature.
- Fault là cơ chế gây lỗi (FA–FH); case là kịch bản kèm đáp án. MVP có 4 case C2, C3, C4, C6 với 4 đáp án khác nhau. C1, C5, C7 không làm.
- `ground-truth.json` là đáp án niêm phong, bất biến. `fault_start` lấy từ giờ của lệnh bật lỗi, không suy từ telemetry. Mọi trường đáp án bị cấm làm đầu vào của AI.
- Một run dài 48 phút: 360 giây warm-up, lỗi bật ở giây 1.080, kéo dài 300–900 giây tùy case, rồi hồi phục.
- C6 có khoảng yên lặng 10–20 giây (1,2–10 giây lúc cao điểm) trước khi lỗi lan ra mọi route.
- 32 run: train 4 run khỏe; validation 4 lỗi + 2 khỏe; test 16 lỗi + 6 khỏe. Chia theo run, niêm phong 02/12/2026, chạy test 02–03/12/2026.
- 16 run lỗi của test không độc lập với nhau; phải nói giới hạn này khi báo cáo.
- Window 30 giây bước 15 giây, chọn trên validation. "Không có dữ liệu" phải đánh dấu riêng, không điền 0.
- Workload bán thực dùng phiên học viên thật (95,2% log ánh xạ được, giờ bắt đầu lấy đúng từ log). Theo tiêu chí v1 chưa đạt; theo v2 đăng ký trước đạt 10/10 run train/validation và 21/22 run test.
- Bằng chứng đã có: E1–E5, E8. E6 không làm, E7 không áp dụng.

## Câu hỏi tự kiểm tra

1. Fault và case khác nhau thế nào? Cho ví dụ với C6.

<details><summary>Đáp án</summary>
Fault là cơ chế gây lỗi bật/tắt được (FG: pause <code>identity</code>). Case là kịch bản gồm cơ chế, chuỗi nhân quả và đáp án dùng để chấm (C6: pause <code>identity</code> → sau khoảng yên lặng, mọi route qua gateway lỗi, đáp án <code>identity</code>).
</details>

2. Vì sao không lấy thời điểm span cuối cùng của `identity` làm `fault_start` cho C6?

<details><summary>Đáp án</summary>
Vì container bị pause mất lô span khoảng 2 giây cuối của chính nó. Hơn nữa <code>fault_start</code> luôn lấy từ giờ của lệnh bật lỗi, không bao giờ suy từ telemetry: nếu suy từ telemetry thì đáp án được làm bằng chính tín hiệu mà detector dùng.
</details>

3. Với `R = 5` và 4 case MVP, có bao nhiêu run lỗi ở validation và ở test?

<details><summary>Đáp án</summary>
20 run lỗi: 4 ở validation (lần lặp 1 của mỗi case), 16 ở test (lần lặp 2–5). Trong 16 run test, 4 run ở lần lặp 5 chạy trùng cao điểm của <code>healthy-spike</code>.
</details>

4. Tập train gồm những run nào, và vì sao không có run lỗi?

<details><summary>Đáp án</summary>
Chỉ 4 run khỏe, 2 cho mỗi profile. Train dùng để học "bình thường" trông thế nào. Đưa dữ liệu lúc có lỗi vào sẽ làm sai khái niệm "bình thường".
</details>

5. Vì sao phải chia dữ liệu theo run chứ không theo ô thời gian?

<details><summary>Đáp án</summary>
Các ô 30 giây trượt 15 giây chồng lên nhau nên rất giống nhau. Nếu ô của cùng run nằm ở cả train và test thì AI đã "thấy đề trước" (lộ đề).
</details>

6. Nếu fault của C3 chỉ kéo dài 300 giây thì chuyện gì có thể xảy ra?

<details><summary>Đáp án</summary>
C3 chỉ lộ khi có job AI gọi LLM, và ở pilot job đầu tiên có lần tới ở giây 329 của cửa sổ lỗi. Fault 300 giây có thể tắt trước khi có triệu chứng nào. Run khi đó trượt vì thiết kế đề, không vì AI. Đây là lý do C3 được đặt 900 giây.
</details>

7. Vì sao lưu telemetry artifact lại quan trọng cho E3?

<details><summary>Đáp án</summary>
Vì có thể tạo các bản bị cắt bớt (giữ 50% hoặc 10% trace, log mất <code>trace_id</code>, mất một nguồn) từ chính đoạn telemetry đó rồi chấm lại. Nhờ vậy so được từng cặp trên cùng run, cùng đáp án, mà không phải chạy lại testbed.
</details>

8. Hold-out là gì, và vì sao không được dùng nó để chỉnh tham số workload?

<details><summary>Đáp án</summary>
Là 31 ngày cuối của log Moodle, giữ riêng để so với traffic sinh ra. Nếu dùng nó để chỉnh tham số thì traffic "giống hold-out" là do đã nhìn đáp án, không còn chứng minh được gì.
</details>

9. Vì sao phải so ba nguồn tải (mức 1, mức 2 thuần, bán thực) chứ không chỉ đo bán thực?

<details><summary>Đáp án</summary>
Một con số đứng một mình không nói được "gần" hay "xa". Khi cả ba cùng được đo bằng một bộ chỉ số, kết luận chỉ đứng được nếu bán thực gần hold-out nhất, tức là việc dùng log thật tạo ra khác biệt.
</details>

10. Đăng ký trước chống được nghi ngờ nào?

<details><summary>Đáp án</summary>
Nghi ngờ "tự ra đề tự chấm": giả thuyết, cấu hình engine và baseline, ngưỡng, cách tính được commit trước khi chạy run test, nên không thể chỉnh sau khi thấy kết quả để engine thắng.
</details>

11. Traffic đã trượt tiêu chí v1 rồi mới có v2. Vì sao đó không phải là dời cột gôn?

<details><summary>Đáp án</summary>
v1 không bị xóa và vẫn được báo là chưa đạt. Lý do đổi có số đo: hai nửa của chính log thật lệch nhau −37% ở đúng tiêu chí bị trượt, nên ngưỡng 10% đánh trượt cả dữ liệu thật. v2 được commit trước khi chấm, và bằng chứng chính là các run chạy sau đó. Hai nguồn tải đơn giản vẫn trượt v2, nên v2 không dễ dãi.
</details>

12. Vì sao không được coi 16 run lỗi của test là 16 mẫu độc lập?

<details><summary>Đáp án</summary>
Phiên học viên do ngày log quyết định, không do seed. 12 run <code>normal-mixed</code> dùng cùng kế hoạch tải, 4 run cao điểm dùng cùng kế hoạch và cùng seed. Những biến động của lịch tải vì thế lặp lại giữa các run, và khoảng tin cậy hay giá trị p có thể lạc quan hơn thực tế.
</details>
