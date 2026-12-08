# Tổng quan tuần 21 — Error analysis, kết luận và đóng băng kết quả

## Thông tin tuần

| Trường | Nội dung |
| --- | --- |
| Tuần | `week-21_2026-12-20_to_2026-12-26` |
| Nguồn plan canonical | [Plan v0.4 — Tuần 21](../../plan-v0.4-24-weeks.md#tuần-21--error-analysis-kết-luận-và-đóng-băng-kết-quả) |
| Mục tiêu tuần | Giải thích các lần trượt và các khác biệt so với validation mà báo cáo tuần 20 để lại cho error analysis, theo case, bằng giá trị trung gian của chính code đã freeze (phát lại có kiểm trùng prediction); tổng hợp findings và limitations của final test v1 vào một tài liệu, trả lời RQ1–RQ6 và kiểm Gate M5; đóng băng gói kết quả (manifest sha256 của artifact, bảng, hình và báo cáo) làm nguồn duy nhất cho báo cáo tuần 22–23 |
| Trạng thái tuần | Hoàn thành phần task (07/12/2026) — bảng task lập ngày 07/12/2026 (PR #151), sau khi cả 6 task tuần 20 đã merge (PR #145–#150) và kết thúc tuần 20 (PR #152); task-01 hoàn thành (PR #153, `635bec1`); task-02 hoàn thành (PR #154, `a86c14d`); task-03 hoàn thành (PR #155, `3880631`); task-04 hoàn thành (PR #156, `d037dbb`); task-05 hoàn thành (PR #157, `0221db4`); Gate M5 đạt theo kiểm của task-04, Bách xác nhận ngày 08/12/2026 (ghi ở overview tuần 22); Gate R điều kiện 5 vẫn mở |

> Tuần canonical là 20/12/2026–26/12/2026. Bảng được lập ngày 07/12/2026; task có thể bắt đầu sớm vì mọi đầu vào đã có trên `main`. Hạn task là mốc dự kiến. Theo quyết định của Bách (19/11/2026), phạm vi MVP làm đầy đủ, Target chọn lọc, không áp dụng phương án nén lịch của plan v0.4 mục 9 chỉ vì trễ lịch.

> **Gate R điều kiện 5 vẫn mở** (mang từ tuần 13): Bách tự dựng stack theo README và giải thích W1–W7, làm khi có thời gian. Không thuộc task nào.

## Danh sách task

| Mã task | Task | Người phụ trách | Collaborator | Ưu tiên | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| [task-01_build-error-analysis-replay](task-01_build-error-analysis-replay.md) | Script phát lại có đo: gọi hàm của engine và baseline từ code đã freeze cho một incident, kiểm thứ hạng và điểm trùng prediction đã freeze rồi mới ghi giá trị trung gian (triệu chứng, onset, đường giải thích, thành phần điểm, evidence ứng viên); test trên run C6 của case study | Bách | Không có | Cao | Hoàn thành |
| [task-02_analyze-c3-errors](task-02_analyze-c3-errors.md) | Error analysis C3: vì sao engine và `base-manual-auto` xếp `ai` đầu còn bốn baseline điểm bất thường xếp `ai-worker`; vì sao `e5-no-graph` và `e5-evidence-m` làm C3 trượt ở test (khác validation); các run C3 trượt khi bớt trace (`keep50`, `keep10`, `drop-t`); SimpleRCA và BARO ở C3; độ trễ phát hiện C3 dao động 149–454 s | Bách | Không có | Cao | Hoàn thành |
| [task-03_analyze-c2-c4-c6-and-degradation-errors](task-03_analyze-c2-c4-c6-and-degradation-errors.md) | Error analysis C2, C4, C6 và các điều kiện suy giảm: `test-c4-normal-mixed-r2` không ra incident ở `keep10`, `drop-t`, `drop-l`; `rq4-drop-m` (detector 5/16, engine trượt 2 run C6); `base-manual-auto` trượt `test-c6-healthy-spike-r5` ở `drop-t`; SimpleRCA và BARO trượt C6, đúng C4 2/4 và 1/4; kiểm phát hiện về P của C6 ở validation | Bách | Không có | Cao | Hoàn thành |
| [task-04_write-findings-limitations-and-gate-m5](task-04_write-findings-limitations-and-gate-m5.md) | Tài liệu findings và limitations của final test v1: câu trả lời RQ1–RQ6 và E1–E5, E8 ở một chỗ (đăng ký tách khỏi khám phá), danh sách giới hạn hợp nhất từ mọi báo cáo, kiểm Gate M5 | Bách | Không có | Cao | Hoàn thành |
| [task-05_freeze-final-results](task-05_freeze-final-results.md) | Đóng băng gói kết quả final test v1: manifest sha256 của evaluation artifact, bảng, hình, số đo và tài liệu kết quả; lệnh kiểm; luật thay đổi sau đóng băng | Bách | Không có | Cao | Hoàn thành |

> Khi đọc tiến độ project-wide, chỉ coi hàng có trạng thái `Hoàn thành` trên nhánh canonical là hoàn thành; trạng thái đã finalization trên task branch chưa thay thế nguồn này.

## Phụ thuộc, rủi ro và quyết định

- Phụ thuộc:
  - Đầu vào từ tuần 20 trên `main`: các báo cáo [phát hiện](../../../architecture/final-test-detection-report-v1.md), [RCA](../../../architecture/final-test-rca-report-v1.md), [robustness và ablation](../../../architecture/final-test-robustness-ablation-report-v1.md), [runtime](../../../architecture/final-test-runtime-report-v1.md), [case study C6](../../../architecture/final-test-case-study-c6-v1.md); renderer `final-test-v1/report/`, `runtime/`, `case-study-c6/`.
  - Prediction đầy đủ ở `~/DATN/final-analysis-v1/work` (ngoài Git; sha256 ở `final-test-v1/pipeline/predictions-sha256.json`) và worktree freeze `~/DATN/wt-frozen-final-test-v1` (detached `599f9a0`, môi trường `uv sync --frozen --group baro`). Task-01, task-02, task-03 cần cả hai.
  - Kết thúc tuần 20 (card task-06 `Hoàn thành`, overview tuần 20, explanations-v2 phần tuần 20) làm ở PR riêng `docs/week-20/close-week-20` trước task-01, như tuần 19 (PR #143).
  - Task-02 điểm 4 cần log tải của run test: `~/DATN/wt-frozen-final-test-v1/aiops-platform/experiments/runs/<run>/workload/`. Không ghi gì vào worktree freeze.
  - Task-02 và task-03 cần task-01 đã merge. Task-04 cần task-02 và task-03 đã merge. Task-05 làm cuối, sau khi task-04 merge.
- Rủi ro:
  - **Sửa sau khi đã xem kết quả:** error analysis không đổi engine, config, giả thuyết, phép kiểm hay tập run (bản đăng ký mục 6, 12). Lỗi cài đặt rõ ràng phát hiện khi phân tích thì ghi lại, báo Bách và dừng phần bị ảnh hưởng. Bản đăng ký mục 12 (bump version, chạy lại phần bị ảnh hưởng, `final-test-preregistration-v2`) là thay đổi phạm vi do Bách quyết và chặn task-05; không sửa ngầm.
  - **Giải thích dựng lại sai:** case study C6 cho thấy dựng lại giá trị trung gian từ luật và output dễ lệch (review phát hiện bảng cửa sổ lọc khác engine). Error analysis lấy giá trị trung gian từ chính code đã freeze (task-01), sau khi kiểm thứ hạng và điểm trùng prediction đã freeze.
  - **Suy rộng từ ít run:** mỗi case có 4 fault run, 12/16 run dùng cùng kế hoạch tải (công bố trước điểm 14); error analysis mô tả cơ chế trên đúng các run đó, không ước lượng tần suất.
  - **Đường dẫn được phép sau freeze:** như tuần 20, script mới đặt trong `aiops-platform/training/evaluations/final-test-v1/`; không sửa `aiops-platform/training/src`, `pyproject.toml`, `uv.lock`, `.github/`, `agent-resources/`. CI chạy `ruff check .` và `ruff format --check .` trên cả `evaluations/`.
  - **RAM:** phát lại engine trên nhiều incident chạy tuần tự, một tiến trình mỗi lúc; kiểm `free -h` trước lệnh nặng; việc dài chạy bằng `systemd-run --user`.
- Quyết định cần chốt: không còn mục nào ngoài các mục giao cho task.
- Quyết định đã chốt (Bách giao agent quyết theo best practice, chốt ngày 07/12/2026):
  - **Phát lại có đo thay cho dựng lại bằng tay.** Engine không ghi giá trị trung gian (a(u), onset, đường giải thích, điểm từng candidate trước chuẩn hóa) vào output. Task-01 viết script gọi hàm của engine và baseline từ worktree freeze trên đúng input đã freeze, kiểm `verdict`, `ranking` và điểm trùng prediction đích trước khi ghi giá trị trung gian: prediction trong `~/DATN/final-analysis-v1/work` (`rq4-full`, E3, E5), hoặc prediction validation đã commit cho run validation C6. Đây là chạy lại code đã freeze để đọc, không phải đổi phép tính; output trung gian là phân tích khám phá.
  - **Error analysis là phân tích khám phá** (bản đăng ký mục 6): mọi kết luận có nhãn khám phá, không đổi câu trả lời của giả thuyết đăng ký. Mỗi cơ chế nêu bằng chứng (giá trị trung gian, cửa sổ, evidence) và chỗ chưa kiểm được.
  - **Theo case, chia hai task theo khối lượng:** C3 là nơi tập trung lần trượt và khác biệt với validation (bốn baseline, `e5-no-graph`, `e5-evidence-m`, `keep50`, `keep10`, `drop-t`, SimpleRCA và BARO, độ trễ phát hiện), nên tách riêng; C2, C4, C6 và các điều kiện suy giảm còn lại gộp một task.
  - **E6 (RCAEval RE2) không làm ở tuần 21.** Lý do:
    - E6 là Target, và quyết định của Bách là "Target chọn lọc";
    - chạy engine trên RE2 cần adapter và đường dữ liệu mới đáng kể (dựng graph, feature, incident từ dữ liệu RE2);
    - Gate M5 không cần E6 (dòng M5 của plan v0.4 mục 4 ghi "E6 nếu kịp"); thời gian dành cho error analysis và báo cáo tuần 22–23.

    Bước tái lập BARO trên RE2-TT đã có (bản đăng ký mục 8). Nếu sau này làm E6 thì theo đúng bản đăng ký mục 8: config đã freeze, không tune, báo mô tả. Báo cáo ghi E6 là Target chưa làm. **Thêm case C1, C5, C7** cần campaign mới trên testbed, không làm. **Stretch mức 3 offline** không làm.
  - **Gói kết quả đóng băng là nguồn duy nhất cho báo cáo tuần 22–23.** Sau task-05, số liệu trong báo cáo chỉ lấy từ gói đã đóng băng; đổi bất kỳ file nào trong gói, kể cả câu chữ, phải ra phiên bản mới của manifest kèm changelog, không sửa sha256 của phiên bản cũ. Tag Git cho gói là ref đẩy lên remote, chỉ tạo khi Bách đồng ý rõ trong yêu cầu hiện tại.
    - **Đã đóng băng (task-05):** gói `final-results-v1`, manifest và luật ở [`final-test-v1/results-freeze/`](../../../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md). Lệnh kiểm `python3 freeze_results.py check` (cần thư mục làm việc) hoặc `check --hashes-only` (mọi checkout); CI không chạy lệnh này, người review PR chạy tay. Đổi file trong gói, tài liệu tham chiếu hay script kiểm thì ra `final-results-v2` kèm changelog (file, lý do, có đổi số không); không sửa manifest cũ (sha256 của `final-results-v1.json`: `abbb284fb5bcd4347a8f217744333716c913d5db5811cf1a1d12a0cce2d84658`). Tag `final-results-v1` chưa tạo vì chưa có đồng ý của Bách.
  - **Không thuộc tuần 21:** freeze code và config hệ thống, clean-machine setup, demo script và recording, tài liệu kiến trúc (tuần 22, phần A); chương phương pháp, thực nghiệm và kết quả của báo cáo đồ án, freeze figures/tables theo chương (tuần 22, phần B).
  - Giai đoạn tự bắt kịp: mọi task do Bách phụ trách, không collaborator; review bằng agent riêng, merge theo ngoại lệ Bách xác nhận (plan v0.4 mục 0.1, dòng "Nhân sự").
  - Tồn đọng mang từ tuần 15–20 (không thành task tuần này):
    - cơ chế Tempo nhận lát cuối với `start` = `end` chưa kiểm; cải tiến export để sau nghiên cứu;
    - campaign sau phải chạy kèm `sample-docker-stats.mjs`;
    - export chờ tới `time_end` + 10 s; bộ ngưỡng tĩnh `loose` biên hẹp ở C2/C4;
    - chạy thử trên Windows;
    - Gate R điều kiện 5 (Bách);
    - ảnh hưởng của ngày log trùng dữ liệu phát triển chưa đo (sanity check mục 6): nêu ở giới hạn (task-04), không dựng phép đo mới.

## Thứ tự thực hiện đề xuất

1. Kết thúc tuần 20 (PR riêng: card task-06, overview tuần 20, explanations-v2), rồi task-01.
2. Task-02, rồi task-03 (cùng dùng script task-01; chạy tuần tự vì RAM).
3. Task-04.
4. Task-05.
5. Kết thúc tuần: cập nhật overview, bổ sung explanations-v2 phần tuần 21.

## Tiêu chí kết thúc tuần

- [x] Các task ưu tiên cao có trạng thái và bằng chứng được cập nhật.
- [x] Các task hoàn thành đã liên kết đến PR và bằng chứng DoD (5/5 card `Hoàn thành`, PR #153–#157).
- [x] Mọi mục báo cáo tuần 20 để cho "error analysis tuần 21" có câu trả lời hoặc ghi rõ chưa kiểm được và vì sao: bảng ở [findings](../../../architecture/final-test-findings-v1.md) mục 5.2; các chỗ "cơ chế chưa kiểm" trong báo cáo tuần 20 có dòng "Bổ sung sau error analysis tuần 21" (PR #156).
- [x] Mọi giá trị trung gian dùng trong error analysis đến từ phát lại đã kiểm trùng prediction đã freeze. Giá trị của engine, baseline và `base-manual-auto` đến từ phát lại (`error-analysis/out/`, test tái lập từng byte). Ba ngoại lệ có ghi: mức detector đọc trực tiếp incident record và parquet đã freeze, kiểm sha256 với `pipeline-manifest.json` (findings D11); dòng thời gian phát hiện C3 (`c3_delay.py`) đọc trực tiếp ground truth, log tải, span và cửa sổ `fused` (findings F5, mức "đo trực tiếp"); ảnh hưởng nhiễu của SimpleRCA là tính lại luật, đã khớp từng cảnh báo phát lại (D11).
- [x] Findings và limitations có một tài liệu; RQ1–RQ6, E1–E5, E8 có câu trả lời dẫn tới bảng hoặc hình; Gate M5 có kết luận: [final-test-findings-v1](../../../architecture/final-test-findings-v1.md) (14 finding, 36 giới hạn, 15 sai lệch); Gate M5 **đạt** theo kiểm của task-04 (mục 8), PR #156 merge theo chỉ thị của Bách.
- [x] Gói kết quả đóng băng có manifest sha256 và lệnh kiểm thoát 0 trên `main`: `final-results-v1` (1.321 file), `freeze_results.py check` `errors: []` trên `0221db4`.
- [x] `freeze.mjs check --allow-test-runs` không lỗi trên `main` sau mọi PR của tuần (kiểm trên `0221db4`, 07/12/2026).
- [ ] Gate R điều kiện 5 có bằng chứng của Bách (đóng ngoại lệ từ tuần 13). Không thuộc task nào; chưa có, chuyển tuần 22.
- [x] Tồn đọng và việc chuyển sang tuần 22 (hợp nhất báo cáo, freeze hệ thống) đã được ghi rõ:
  - **Tuần 22, phần B:** viết chương phương pháp, thực nghiệm, kết quả và giới hạn; số liệu, bảng, hình chỉ lấy từ gói `final-results-v1` ([README](../../../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md)). Findings mục 2 (đăng ký), 4 (mô tả), 5 (khám phá) giữ tách riêng; giới hạn lấy từ mục 6, sai lệch từ mục 7. Đổi file trong gói thì ra `final-results-v2` kèm changelog.
  - **Tuần 22, phần A:** freeze code và config hệ thống, clean-machine setup, demo script và recording, tài liệu kiến trúc. Chạy runner cho demo sẽ thêm dòng vào ledger; `freeze_results.py check` chỉ băm dòng của run test nên vẫn đạt.
  - **Chờ Bách:** xác nhận riêng kết luận Gate M5 (findings mục 8.3 ghi "chờ Bách xác nhận"; PR #156 merge theo chỉ thị của Bách); tag `final-results-v1` (chưa có đồng ý); Gate R điều kiện 5; gửi Đức review protocol và bản đăng ký khi có thể (findings L19; đổi sau review thì ra `final-test-preregistration-v2` và gói `final-results-v2`).
  - **Bách trả lời ngày 08/12/2026** (ghi ở [overview tuần 22](../week-22_2026-12-27_to_2027-01-02/weekly-overview.md)): xác nhận Gate M5 đạt (findings mục 8.3 giữ chữ "chờ Bách xác nhận" vì thuộc gói `final-results-v1`); không gửi Đức review, L19 giữ là giới hạn; Gate R điều kiện 5 làm khi hoàn thiện đồ án; báo cáo đồ án viết bằng LaTeX từ đầu, các chương dời tới khi Bách đưa mẫu (tuần 22 chỉ chuẩn bị đề cương, danh mục và công cụ số liệu). Tag `final-results-v1` vẫn chờ.
  - **Quy trình review từ tuần 22:** CI không chạy `freeze_results.py check` (`.github/` không sửa sau freeze); PR chạm `final-test-v1/` hoặc tài liệu kết quả phải chạy tay `check --hashes-only`.
  - **Giới hạn mang sang báo cáo:** các mục "chưa kiểm được" ở findings mục 5.2; ảnh hưởng của ngày log trùng dữ liệu phát triển chưa đo (L1); protocol và bản đăng ký chưa có xác nhận của Đức (L19).
  - **Mang tiếp từ tuần 15–20:** cơ chế Tempo nhận lát cuối với `start` = `end`; campaign sau chạy kèm `sample-docker-stats.mjs`; export chờ tới `time_end` + 10 s; bộ ngưỡng tĩnh `loose` biên hẹp ở C2/C4; chạy thử trên Windows.
