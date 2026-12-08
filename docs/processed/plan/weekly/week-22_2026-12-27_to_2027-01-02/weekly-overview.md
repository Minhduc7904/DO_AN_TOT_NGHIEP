# Tổng quan tuần 22 — Freeze hệ thống và chuẩn bị báo cáo

## Thông tin tuần

| Trường | Nội dung |
| --- | --- |
| Tuần | `week-22_2026-12-27_to_2027-01-02` |
| Nguồn plan canonical | [Plan v0.4 — Tuần 22](../../plan-v0.4-24-weeks.md#tuần-22--freeze-hệ-thống-và-hợp-nhất-báo-cáo) |
| Mục tiêu tuần | Chốt mốc phát hành của hệ thống (code, config, image, công cụ, file ngoài Git) và cách kiểm nó; viết runbook tái lập và kịch bản demo, thử trên clone sạch; hợp nhất tài liệu hệ thống thành nguồn cho chương thiết kế; chuẩn bị báo cáo đồ án LaTeX (đề cương toàn bộ, danh mục bảng và hình trỏ về gói `final-results-v1`, công cụ đối chiếu số liệu) để viết các chương khi Bách đưa mẫu |
| Trạng thái tuần | Chưa bắt đầu — bảng task lập ngày 08/12/2026, sau khi tuần 21 đóng (PR #158) |

> Tuần canonical là 27/12/2026–02/01/2027. Bảng được lập ngày 08/12/2026; task có thể bắt đầu sớm vì mọi đầu vào đã có trên `main`. Hạn task là mốc dự kiến. Theo quyết định của Bách (19/11/2026), phạm vi MVP làm đầy đủ, Target chọn lọc, không áp dụng phương án nén lịch của plan v0.4 mục 9 chỉ vì trễ lịch.

> **Gate R điều kiện 5** (Bách tự dựng stack từ máy sạch theo README và giải thích W1–W7, mở từ tuần 13): theo quyết định của Bách ngày 08/12/2026, Bách làm khi hoàn thiện đồ án, cùng lần fresh setup của Gate M6 (tuần 23). Không thuộc task nào tuần này; runbook của task-02 là tài liệu Bách sẽ dùng.

## Danh sách task

| Mã task | Task | Người phụ trách | Collaborator | Ưu tiên | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| [task-01_record-system-release-baseline](task-01_record-system-release-baseline.md) | Mốc phát hành hệ thống: commit code (freeze `599f9a0` cộng các đường dẫn được phép sau freeze), image và tag, lockfile, phiên bản công cụ, file ngoài Git kèm sha256 và nguồn lấy; lệnh kiểm mốc; luật thay đổi sau mốc | Bách | Không có | Cao | Đã giao |
| [task-02_write-reproducibility-runbook](task-02_write-reproducibility-runbook.md) | Runbook tái lập theo ba mức (kiểm gói kết quả; dựng stack và chạy một run tới RCA; chạy lại thủ tục phân tích), thử mức 1 và 2 trên clone sạch | Bách | Không có | Cao | Đã giao |
| [task-03_prepare-demo-script](task-03_prepare-demo-script.md) | Kịch bản demo có thời lượng (dựng stack, tải, tiêm lỗi, phát hiện, RCA kèm evidence, đối chiếu ground truth), phương án dự phòng, chạy thử trọn vẹn; video dự phòng do Bách quay | Bách | Không có | Cao | Đã giao |
| [task-04_consolidate-system-documentation](task-04_consolidate-system-documentation.md) | Một tài liệu hệ thống hợp nhất (kiến trúc, observability, workload, pipeline thực nghiệm), đối chiếu với code tại mốc phát hành, chỉ ra phiên bản canonical của từng tài liệu thiết kế | Bách | Không có | Trung bình | Đã giao |
| [task-05_prepare-thesis-outline-and-number-sources](task-05_prepare-thesis-outline-and-number-sources.md) | Đề cương toàn bộ báo cáo đồ án (mỗi mục trỏ nguồn), danh mục bảng và hình trỏ về gói `final-results-v1`, danh mục tài liệu trích dẫn (BibTeX nháp), công cụ sinh và kiểm số liệu cho LaTeX | Bách | Không có | Cao | Đã giao |

> Khi đọc tiến độ project-wide, chỉ coi hàng có trạng thái `Hoàn thành` trên nhánh canonical là hoàn thành; trạng thái đã finalization trên task branch chưa thay thế nguồn này.

## Phụ thuộc, rủi ro và quyết định

- Phụ thuộc:
  - Tuần 21 đã đóng trên `main` (PR #158, `27354d1`): gói kết quả `final-results-v1` ở [`final-test-v1/results-freeze/`](../../../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md), [findings](../../../architecture/final-test-findings-v1.md).
  - Freeze manifest của final test ([`final-test-freeze-v1.json`](../../../../../aiops-platform/experiments/freeze/final-test-freeze-v1.json)) đã ghi sha256 của config, thủ tục và file ngoài Git (file phiên Moodle, kế hoạch phiên, model Isolation Forest). Task-01 dùng lại, không lập danh sách song song.
  - Demo Gate M4 (tuần 18): [checklist môi trường sạch](../../../guides/m4-clean-environment-checklist-v1.md), [`specs/m4-demo/`](../../../../../aiops-platform/experiments/specs/m4-demo/) (spec 4 case, `run-demo.sh`, `evaluate-demo.sh`). Task-02, task-03 xây trên đó.
  - Task-02 cần task-01 (mốc để clone và danh sách file ngoài Git). Task-03 cần task-02 (cùng đường dựng stack). Task-04 cần task-01 (đối chiếu với code tại mốc). Task-05 không phụ thuộc task khác, nhưng đề cương chương thiết kế trỏ tới tài liệu của task-04 nên làm sau task-04.
- Rủi ro:
  - **Đường dẫn được phép sau freeze.** `freeze.mjs check` (pha B, từ commit freeze `599f9a0`) chỉ cho đổi `docs/`, `experiments/ledger.jsonl`, `datasets/dataset-v1.json`, `training/evaluations/final-test-v1/`, `specs/dataset-v1/replacements/`. Thêm thư mục con vào `final-test-v1/` (kèm dòng mục lục ở README của nó) là đổi gói kết quả, phải ra `final-results-v2`. Vì vậy mọi sản phẩm tuần này đặt trong `docs/` (quyết định bên dưới). Không sửa code, Compose, config, `pyproject.toml`, `uv.lock`, `.github/`, `agent-resources/`.
  - **Lỗi chặn khi dựng từ clone sạch** (task-02, task-03): nếu runbook không chạy được nếu không sửa code hay Compose, ghi lỗi (bước, log, nguyên nhân), báo Bách và dừng phần bị ảnh hưởng. Sửa là thay đổi sau mốc phát hành (luật của task-01): Bách quyết, ghi changelog phát hành, kết quả final test vẫn gắn với `599f9a0`. Không sửa ngầm.
  - **Chạy runner thêm dòng vào ledger** (demo, thử runbook): được phép (`ledger.jsonl` thuộc đường dẫn pha B; `freeze_results.py check` chỉ băm dòng của run `test-…`). Không đặt `run_id` bắt đầu bằng `test-`. Không commit `runs/`, output demo hay `results/`.
  - **RAM:** dựng stack đầy đủ và chạy run là việc nặng. Kiểm `free -h` trước (`available` ≥ 4 GB, runner từ chối dưới 4.000 MB), một việc nặng mỗi lúc, task-02 và task-03 chạy tuần tự; việc dài chạy bằng `systemd-run --user`. Dừng dịch vụ không thuộc đồ án cần Bách cho phép.
  - **Mẫu LaTeX chưa có:** Bách đưa mẫu của trường và yêu cầu khi tới tuần viết báo cáo. Task-05 chỉ làm phần không phụ thuộc mẫu; đề cương là bản nháp, chỉnh theo mẫu khi có.
- Quyết định cần chốt: không còn mục nào ngoài các mục giao cho task.
- Quyết định đã chốt (Bách giao agent quyết theo best practice, chốt ngày 08/12/2026, trừ các mục ghi rõ là của Bách):
  - **Gate M5 đạt, Bách xác nhận ngày 08/12/2026** sau khi được giải thích các câu trả lời "không đủ bằng chứng để kết luận khác biệt" (RQ1–RQ4, E2 với ngưỡng tĩnh và Max anomaly, E3, E5). [Findings](../../../architecture/final-test-findings-v1.md) mục 8.3 vẫn ghi "chờ Bách xác nhận" vì tài liệu thuộc gói `final-results-v1`; sửa câu đó là ra phiên bản gói mới, không đáng cho riêng một câu. Xác nhận ghi ở đây và ở overview tuần 21.
  - **Không đổi scope hay phương pháp để đuổi ý nghĩa thống kê** (Bách đồng ý 08/12/2026). Không đổi phép kiểm trên dữ liệu đã có, không chạy thêm run cho cùng case; không làm `final-test-v2` với case mới (phình scope). Báo cáo trình bày mỗi RQ ba tầng (kết quả đăng ký, mô tả theo case, cơ chế từ error analysis), thêm mục thảo luận "độ nhạy của thiết kế" (16 run, khác biệt chỉ ở một case) và "hướng phát triển".
  - **Không gửi Đức review protocol và bản đăng ký** (quyết định của Bách, 08/12/2026). Giới hạn L19 giữ nguyên trong báo cáo; không ra `final-test-preregistration-v2`.
  - **Báo cáo đồ án viết bằng LaTeX, viết từ đầu toàn bộ** (Bách, 08/12/2026); chưa có chương nào. Phần viết các chương bắt đầu khi Bách đưa mẫu và yêu cầu, không thuộc tuần này. Tuần này (task-05) chỉ chuẩn bị phần không phụ thuộc mẫu.
  - **Chỗ đặt sản phẩm:** tài liệu Markdown theo `naming-rules` (`docs/processed/guides/` cho runbook và demo, `docs/processed/architecture/` cho mốc phát hành và tài liệu hệ thống, `docs/processed/plan/` cho đề cương báo cáo). Nguồn LaTeX và công cụ của nó đặt ở `docs/thesis/` (thư mục mới, ngoài `docs/processed/` vì không phải tài liệu Markdown): là đường dẫn duy nhất ngoài `final-test-v1/` mà `freeze.mjs check` cho phép, và không đụng gói kết quả.
  - **Mốc phát hành bằng tài liệu và lệnh kiểm có sẵn, không viết manifest máy đọc mới.** Code và config đã bị `freeze.mjs check` giữ từ `599f9a0` (pha B); image dùng tag cố định trong Compose và Dockerfile; file ngoài Git có sha256 trong freeze manifest. Task-01 gom các phần đó vào một tài liệu, thêm phần chưa được ghi (digest của image nền đã kéo, phiên bản công cụ, sha256 lockfile) và lệnh kiểm từng phần. Không sửa Compose để ghim digest (đổi code sau freeze).
  - **Tag:** tag `final-results-v1` vẫn chờ đồng ý của Bách. Tag phát hành `v1.0` thuộc tuần 23 (plan v0.4, "tag final planned release"), cũng chỉ tạo khi Bách đồng ý rõ.
  - **Ba mức tái lập** (task-02): (1) kiểm gói kết quả và bảng (nhẹ, mọi checkout); (2) dựng stack từ clone sạch, chạy một run demo tới RCA (cần Docker, file ngoài Git); (3) chạy lại thủ tục phân tích final test (cần thư mục làm việc ngoài Git 1,3 GB hoặc chạy lại campaign, chỉ mô tả, không thử). Agent thử mức 1 và 2; lần thử của agent không tính là bằng chứng Gate R điều kiện 5 hay Gate M6.
  - **Video demo dự phòng do Bách quay** theo kịch bản của task-03 (cần quay màn hình). Nếu Bách chọn quay ở tuần 23 cùng tập dượt, card task-03 ghi rõ.
  - Giai đoạn tự bắt kịp: mọi task do Bách phụ trách, không collaborator; review bằng agent riêng, merge theo chỉ thị của Bách ("tôi là Bách, merge #N").
  - Tồn đọng mang từ tuần 15–21 (không thành task tuần này): cơ chế Tempo nhận lát cuối với `start` = `end`; campaign sau chạy kèm `sample-docker-stats.mjs`; export chờ tới `time_end` + 10 s; bộ ngưỡng tĩnh `loose` biên hẹp ở C2/C4; chạy thử trên Windows (runbook ghi là chưa kiểm); tag `final-results-v1` (chờ Bách); Gate R điều kiện 5 (Bách, cuối đồ án).

## Thứ tự thực hiện đề xuất

1. Task-01.
2. Task-02, rồi task-03 (cùng dựng stack; chạy tuần tự vì RAM).
3. Task-04.
4. Task-05.
5. Kết thúc tuần: cập nhật overview, bổ sung explanations-v2 phần tuần 22.

## Tiêu chí kết thúc tuần

- [ ] Các task ưu tiên cao có trạng thái và bằng chứng được cập nhật.
- [ ] Các task hoàn thành đã liên kết đến PR và bằng chứng DoD.
- [ ] Mốc phát hành có tài liệu và lệnh kiểm; lệnh kiểm đạt trên `main` sau mọi PR của tuần.
- [ ] Runbook mức 1 và 2 đã chạy được trên clone sạch theo đúng các bước viết, hoặc ghi rõ lỗi chặn và quyết định của Bách.
- [ ] Kịch bản demo đã chạy thử trọn vẹn; video dự phòng đã quay hoặc ghi rõ dời sang tuần 23.
- [ ] `freeze_results.py check --hashes-only` và `freeze.mjs check --allow-test-runs` không lỗi trên `main` sau mọi PR của tuần (gói `final-results-v1` không đổi).
- [ ] Tồn đọng và việc chuyển sang tuần 23 (viết các chương khi có mẫu LaTeX, slide, tập dượt, Gate M6, tag phát hành) đã được ghi rõ.
