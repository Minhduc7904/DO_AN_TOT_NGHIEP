# Tổng quan tuần 22 — Freeze hệ thống và chuẩn bị báo cáo

## Thông tin tuần

| Trường | Nội dung |
| --- | --- |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Nguồn plan canonical | [Plan v0.4 — Tuần 22](../../plan-v0.4-24-weeks.md#tuần-22--freeze-hệ-thống-và-hợp-nhất-báo-cáo) |
| Mục tiêu tuần | Chốt mốc phát hành của hệ thống (code, config, image, công cụ, file ngoài Git) và cách kiểm nó; viết runbook tái lập và kịch bản demo, thử trên clone sạch; hợp nhất tài liệu hệ thống thành nguồn cho chương thiết kế; chuẩn bị báo cáo đồ án LaTeX (đề cương toàn bộ, danh mục bảng và hình trỏ về gói `final-results-v1`, danh mục trích dẫn, công cụ sinh và kiểm số liệu) để viết các chương khi Bách đưa mẫu |
| Trạng thái tuần | Đang thực hiện — bảng task lập ngày 08/12/2026 (PR #159), sau khi tuần 21 đóng (PR #158); task-01 hoàn thành (PR #160, `e723fe3`), task-02 hoàn thành (PR #161, `ab70fca`), task-03 hoàn thành (PR #162, `1f158d4`; tập dượt có bấm giờ và video chuyển tuần 23), task-04 hoàn thành (PR #163, `8989c81`), task-05 hoàn thành (PR #164, `dd388e8`), task-06 hoàn thành (PR #165, `05de2ea`) |

> Tuần canonical là 27/12/2026–02/01/2027. Bảng được lập ngày 08/12/2026; task có thể bắt đầu sớm vì mọi đầu vào đã có trên `main`. Hạn task là mốc dự kiến. Theo quyết định của Bách (19/11/2026), phạm vi MVP làm đầy đủ, Target chọn lọc, không áp dụng phương án nén lịch của plan v0.4 mục 9 chỉ vì trễ lịch.

> **Gate R điều kiện 5** (Bách tự dựng stack từ máy sạch theo README và giải thích W1–W7, mở từ tuần 13): theo quyết định của Bách ngày 08/12/2026, Bách làm khi hoàn thiện đồ án. Không thuộc task nào tuần này; runbook của task-02 là tài liệu Bách sẽ dùng. *Gợi ý của agent (chưa phải quyết định của Bách):* làm cùng lần fresh setup của Gate M6 ở tuần 23 để một lần dựng phục vụ cả hai gate.

## Danh sách task

| Mã task | Task | Người phụ trách | Collaborator | Ưu tiên | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| [task-01_record-system-release-baseline](task-01_record-system-release-baseline.md) | Mốc phát hành hệ thống: commit code (freeze `599f9a0` cộng các đường dẫn được phép sau freeze), image và tag (kể cả image gọi trong script), lockfile, phiên bản công cụ có nguồn, mọi file ngoài Git mà runbook và demo dùng kèm sha256 và nguồn lấy; lệnh kiểm mốc; luật thay đổi sau mốc | Bách | Không có | Cao | Hoàn thành |
| [task-02_write-reproducibility-runbook](task-02_write-reproducibility-runbook.md) | Runbook tái lập theo ba mức (kiểm gói kết quả; dựng stack và chạy một run pilot tới RCA; chạy lại thủ tục phân tích), thử mức 1 và 2 trên clone sạch | Bách | Không có | Cao | Hoàn thành |
| [task-03_prepare-demo-script](task-03_prepare-demo-script.md) | Kịch bản demo có thời lượng (dựng stack, tải, tiêm lỗi, phát hiện, RCA kèm evidence, đối chiếu ground truth), phương án dự phòng, chạy thử trọn vẹn; video dự phòng do Bách quay | Bách | Không có | Cao | Hoàn thành |
| [task-04_consolidate-system-documentation](task-04_consolidate-system-documentation.md) | Một tài liệu hệ thống hợp nhất (kiến trúc, observability, workload, pipeline thực nghiệm), đối chiếu với code tại mốc phát hành, chỉ ra phiên bản canonical của từng tài liệu thiết kế | Bách | Không có | Trung bình | Hoàn thành |
| [task-05_prepare-thesis-outline-and-references](task-05_prepare-thesis-outline-and-references.md) | Đề cương toàn bộ báo cáo đồ án (mỗi mục trỏ nguồn), danh mục bảng và hình trỏ về gói `final-results-v1`, danh mục trích dẫn (BibTeX nháp); đăng ký thư mục `docs/thesis/` trong `naming-rules` | Bách | Không có | Cao | Hoàn thành |
| [task-06_build-thesis-number-tool](task-06_build-thesis-number-tool.md) | Công cụ sinh macro LaTeX cho số liệu từ gói `final-results-v1` và kiểm số liệu (macro khớp gói, gói khớp manifest, không có số gõ tay trong `.tex`), kèm kiểm cú pháp BibTeX; có test | Bách | Không có | Cao | Hoàn thành |

> Khi đọc tiến độ project-wide, chỉ coi hàng có trạng thái `Hoàn thành` trên nhánh canonical là hoàn thành; trạng thái đã finalization trên task branch chưa thay thế nguồn này.

## Phụ thuộc, rủi ro và quyết định

- Phụ thuộc:
  - Tuần 21 đã đóng trên `main` (PR #158, `27354d1`): gói kết quả `final-results-v1` ở [`final-test-v1/results-freeze/`](../../../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md), [findings](../../../architecture/final-test-findings-v1.md).
  - Freeze manifest của final test ([`final-test-freeze-v1.json`](../../../../../aiops-platform/experiments/freeze/final-test-freeze-v1.json)) đã ghi sha256 của config, thủ tục và file ngoài Git của campaign test (kế hoạch phiên test, file phiên Moodle, model Isolation Forest). Task-01 dùng lại các mục đó và bổ sung file ngoài Git mà runbook và demo cần nhưng manifest không có (ví dụ kế hoạch phiên pilot `moodle-normal-mixed-k4-v1.json`).
  - Demo Gate M4 (tuần 18): [checklist môi trường sạch](../../../guides/m4-clean-environment-checklist-v1.md), [`specs/m4-demo/`](../../../../../aiops-platform/experiments/specs/m4-demo/). **Không chạy lại được nguyên trạng:** 4 spec có `run_id` cố định (`demo-c{2,3,4,6}-normal-mixed-s41-20261201`) đã có trong `ledger.jsonl`, và runner từ chối `run_id` đã dùng. Task-02, task-03 dùng spec đó làm mẫu: chép ra ngoài repo, bỏ trường `run_id` (runner tự sinh `pilot-…`), giữ `split: pilot`, rồi gọi trực tiếp ba bước của `run-demo.sh` (runner, `verify-raw-ground-truth`, `analyze`).
  - Task-02 cần task-01 (mốc để clone, danh sách file ngoài Git). Task-03 cần task-02 (cùng đường dựng stack). Task-04 cần task-01 (đối chiếu với code tại mốc). Task-05 phụ thuộc mềm vào task-04 (đề cương chương thiết kế trỏ tới tài liệu của task-04). Task-06 cần task-05 (đăng ký `docs/thesis/`, danh mục số cần macro).
- Rủi ro:
  - **Đường dẫn được phép sau freeze.** `freeze.mjs check` (pha B, từ commit freeze `599f9a0`) chỉ cho đổi `docs/`, `experiments/ledger.jsonl`, `datasets/dataset-v1.json`, `training/evaluations/final-test-v1/`, `specs/dataset-v1/replacements/`. File chưa track ngoài các đường dẫn đó cũng làm `check` lỗi (và runner ghi `code_dirty: true`), nên spec chép để chạy thử đặt ngoài repo. Thêm thư mục con vào `final-test-v1/` (kèm dòng mục lục ở README của nó) là đổi gói kết quả, phải ra `final-results-v2`. Vì vậy mọi sản phẩm tuần này đặt trong `docs/`. Không sửa code, Compose, config, `pyproject.toml`, `uv.lock`, `.github/`, `agent-resources/`.
  - **Lỗi chặn khi dựng từ clone sạch** (task-02, task-03): nếu runbook không chạy được nếu không sửa code hay Compose, ghi lỗi (bước, log, nguyên nhân), báo Bách và dừng phần bị ảnh hưởng. Không sửa ngầm. Nếu Bách duyệt sửa:
    - đó là thay đổi sau mốc phát hành, theo luật của task-01, có changelog phát hành;
    - kết quả final test vẫn gắn với `599f9a0`;
    - từ commit sửa trở đi, `freeze.mjs check` (pha B) trên `main` sẽ lỗi vĩnh viễn ở đường dẫn đã sửa. Cách kiểm thay thế: `freeze.mjs check --allow-test-runs` chạy trên commit ngay trước commit sửa (worktree riêng), cộng `git diff --stat <commit trước>..HEAD` chỉ ra đúng các đường dẫn trong changelog phát hành, cộng `freeze_results.py check --hashes-only` trên `HEAD`;
    - tiêu chí kết thúc tuần và DoD các card thay câu "`freeze.mjs check` không lỗi" bằng cách kiểm thay thế đó, ghi rõ trong card.
  - **Run thử phải là run pilot.** Chạy runner thêm dòng vào ledger; điều này được phép (`ledger.jsonl` thuộc đường dẫn pha B; `freeze_results.py check` chỉ băm dòng của run `test-…`). Spec chạy thử phải có `split: pilot` (seed 1–999) và `run_id` không bắt đầu bằng `test-`: run `split: test` khác commit freeze làm `freeze.mjs check --allow-test-runs` lỗi. Không commit `runs/`, output demo hay `results/`.
  - **RAM:** dựng stack đầy đủ và chạy run là việc nặng; demo M4 mất 75–83 phút mỗi run gồm reset, build, export và phân tích. Kiểm `free -h` trước (`available` ≥ 4 GB, runner từ chối dưới 4.000 MB), một việc nặng mỗi lúc, task-02 và task-03 chạy tuần tự; việc dài chạy bằng `systemd-run --user`. Dừng dịch vụ không thuộc đồ án cần Bách cho phép.
  - **Mẫu LaTeX chưa có:** Bách đưa mẫu của trường và yêu cầu khi tới tuần viết báo cáo. Task-05, task-06 chỉ làm phần không phụ thuộc mẫu; đề cương là bản nháp, chỉnh theo mẫu khi có.
  - **Máy chưa có bộ công cụ TeX** (`pdflatex`, `latexmk`, `bibtex`/`biber`) và công cụ đổi SVG sang PDF (`rsvg-convert`, `inkscape`). Cài là thay đổi máy, cần Bách đồng ý; hoặc Bách biên dịch bằng công cụ khác (ví dụ Overleaf). Tuần này không cần biên dịch: task-06 kiểm cú pháp BibTeX bằng parser thư viện chuẩn có test. Bách quyết cách biên dịch khi đưa mẫu.
  - **Lịch viết báo cáo:** các chương dời tới khi có mẫu (sai lệch so với plan, mục quyết định). Tuần 23 còn review, slide, tập dượt và Gate M6. Nếu chưa có mẫu trước tuần 23 thì phần viết dồn vào tuần 23; tuần 24 là buffer của plan, dùng cho hoàn thiện, không cho tăng scope. Đi trước lịch khoảng 3 tuần (tuần canonical 22 bắt đầu 27/12/2026) giảm rủi ro này.
- Quyết định cần chốt: không còn mục nào ngoài các mục giao cho task.
- Quyết định đã chốt (Bách giao agent quyết theo best practice, chốt ngày 08/12/2026, trừ các mục ghi rõ là của Bách):
  - **Gate M5 đạt, Bách xác nhận ngày 08/12/2026** sau khi được giải thích các câu trả lời "không đủ bằng chứng để kết luận khác biệt" (RQ1–RQ4, E2 với ngưỡng tĩnh và Max anomaly, E3, E5). [Findings](../../../architecture/final-test-findings-v1.md) mục 8.3 vẫn ghi "chờ Bách xác nhận" vì tài liệu thuộc gói `final-results-v1`; sửa câu đó là ra phiên bản gói mới, không đáng cho riêng một câu. Xác nhận ghi ở đây, ở overview tuần 21 và explanations-v2.
  - **Không đổi scope hay phương pháp để đuổi ý nghĩa thống kê** (Bách đồng ý 08/12/2026). Không đổi phép kiểm trên dữ liệu đã có, không chạy thêm run cho cùng case; không làm `final-test-v2` với case mới (phình scope). Báo cáo trình bày mỗi RQ ba tầng (kết quả đăng ký, mô tả theo case, cơ chế từ error analysis), thêm mục thảo luận "độ nhạy của thiết kế" (16 run, khác biệt chỉ ở một case) và "hướng phát triển".
  - **Không gửi Đức review protocol và bản đăng ký** (quyết định của Bách, 08/12/2026). Giới hạn L19 giữ nguyên trong báo cáo; không ra `final-test-preregistration-v2`.
  - **Báo cáo đồ án viết bằng LaTeX, viết từ đầu toàn bộ** (Bách, 08/12/2026); chưa có chương nào. Phần viết các chương bắt đầu khi Bách đưa mẫu và yêu cầu.
  - **Đối chiếu với phần B của plan v0.4 tuần 22 (sai lệch có ghi):**
    - "freeze figures/tables": đã làm ở tuần 21 (gói `final-results-v1`, task-05 tuần 21); tuần này task-05 lập danh mục trỏ về gói.
    - "chương phương pháp AI/RCA", "chương thực nghiệm, kết quả, limitation": **dời** tới khi Bách đưa mẫu LaTeX. Đây là sai lệch so với plan, kể cả câu của plan mục "Giai đoạn 8" rằng báo cáo viết tích lũy, tuần 22–23 không bắt đầu viết từ đầu. Nội dung tích lũy vẫn có (báo cáo final test, findings, explanations-v2, tài liệu thiết kế) và là nguồn của đề cương; chỉ phần văn bản LaTeX bắt đầu từ đầu. Rủi ro lịch ở mục rủi ro.
    - "kiểm tra citation và tính nhất quán số liệu": task-05 (danh mục trích dẫn) và task-06 (công cụ số liệu); áp dụng lên chương khi viết.
  - **Chỗ đặt sản phẩm:**
    - Tài liệu Markdown theo `naming-rules`: `docs/processed/guides/` cho runbook và demo; `docs/processed/architecture/` cho mốc phát hành và tài liệu hệ thống; `docs/processed/plan/` cho đề cương báo cáo.
    - Nguồn LaTeX, BibTeX và công cụ số liệu đặt ở `docs/thesis/`, thư mục mới, ngoài `docs/processed/` vì không phải tài liệu Markdown xử lý từ nguồn. Thư mục này nằm dưới `docs/` nên `freeze.mjs check` (pha B) cho phép.
    - Chỗ còn lại cho code là `final-test-v1/`, nhưng thêm thư mục con ở đó là đổi gói.
    - Task-05 thêm `docs/thesis/` vào `naming-rules` kèm lý do, trước khi tạo file trong đó.
  - **Mốc phát hành bằng tài liệu và lệnh kiểm có sẵn, không viết manifest máy đọc mới.**
    - Code và config đã bị `freeze.mjs check` giữ từ `599f9a0` (pha B). Image dùng tag cố định trong Compose, Dockerfile và script. File ngoài Git của campaign có sha256 trong freeze manifest.
    - Task-01 gom các phần đó vào một tài liệu và thêm phần chưa được ghi: digest của image nền đã kéo, phiên bản công cụ, sha256 lockfile, file ngoài Git của demo. Mỗi phần có lệnh kiểm.
    - Không sửa Compose để ghim digest (đổi code sau freeze).
  - **Tag:** tag `final-results-v1` vẫn chờ đồng ý của Bách. Tag phát hành `v1.0` thuộc tuần 23 (plan v0.4, "tag final planned release"), cũng chỉ tạo khi Bách đồng ý rõ.
  - **Ba mức tái lập** (task-02):
    1. Kiểm gói kết quả và bảng: nhẹ, chạy được ở mọi checkout.
    2. Dựng stack từ clone sạch, chạy một run pilot tới RCA: cần Docker và file ngoài Git.
    3. Chạy lại thủ tục phân tích final test: cần thư mục run thô của campaign và thư mục làm việc 1,3 GB ngoài Git, hoặc chạy lại campaign. Chỉ mô tả, không thử.

    Agent thử mức 1 và 2. Lần thử của agent không tính là bằng chứng Gate R điều kiện 5 hay Gate M6.
  - **Video demo dự phòng do Bách quay** theo kịch bản của task-03 (cần quay màn hình). Nếu Bách chọn quay ở tuần 23 cùng tập dượt, card task-03 ghi rõ. **Quyết định 08/12/2026:** Bách dời video sang tuần 23, quay cùng buổi tập dượt có bấm giờ, trên run C6 chạy lại trước khi quay (task-03 card).
  - Giai đoạn tự bắt kịp: mọi task do Bách phụ trách, không collaborator; review bằng agent riêng, merge theo chỉ thị của Bách ("tôi là Bách, merge #N").
  - Tồn đọng mang từ tuần 15–21 (không thành task tuần này):
    - cơ chế Tempo nhận lát cuối với `start` = `end`;
    - campaign sau chạy kèm `sample-docker-stats.mjs`;
    - export chờ tới `time_end` + 10 s;
    - bộ ngưỡng tĩnh `loose` biên hẹp ở C2/C4;
    - chạy thử trên Windows (runbook ghi là chưa kiểm);
    - tag `final-results-v1` (chờ Bách);
    - Gate R điều kiện 5 (Bách, cuối đồ án).

## Thứ tự thực hiện đề xuất

1. Task-01.
2. Task-02, rồi task-03 (cùng dựng stack; chạy tuần tự vì RAM).
3. Task-04.
4. Task-05, rồi task-06.
5. Kết thúc tuần: cập nhật overview, bổ sung explanations-v2 phần tuần 22.

## Tiêu chí kết thúc tuần

- [ ] Các task ưu tiên cao có trạng thái và bằng chứng được cập nhật.
- [ ] Các task hoàn thành đã liên kết đến PR và bằng chứng DoD.
- [ ] Mốc phát hành có tài liệu và lệnh kiểm; lệnh kiểm đạt trên `main` sau mọi PR của tuần.
- [ ] Runbook mức 1 và 2 đã chạy được trên clone sạch theo đúng các bước viết, hoặc ghi rõ lỗi chặn và quyết định của Bách.
- [ ] Kịch bản demo đã chạy thử trọn vẹn; video dự phòng đã quay hoặc ghi rõ dời sang tuần 23.
- [ ] `freeze_results.py check --hashes-only` không lỗi trên `main` sau mọi PR của tuần (gói `final-results-v1` không đổi). `freeze.mjs check --allow-test-runs` cũng không lỗi, hoặc dùng cách kiểm thay thế ở mục rủi ro nếu Bách đã duyệt sửa code.
- [ ] Tồn đọng và việc chuyển sang tuần 23 (viết các chương khi có mẫu LaTeX, slide, tập dượt, Gate M6, tag phát hành) đã được ghi rõ.
