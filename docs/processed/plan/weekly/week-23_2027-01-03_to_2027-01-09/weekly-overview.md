# Tổng quan tuần 23 — Planned Final Release

## Thông tin tuần

| Trường | Nội dung |
| --- | --- |
| Tuần | `week-23_2027-01-03_to_2027-01-09` |
| Nguồn plan canonical | [Plan v0.4 — Tuần 23](../../plan-v0.4-24-weeks.md#tuần-23--planned-final-release) |
| Mục tiêu tuần | Viết toàn bộ báo cáo đồ án bằng LaTeX theo [đề cương](../../thesis-outline-v1.md), số liệu chỉ qua macro sinh từ gói `final-results-v1`; review toàn bộ và biên dịch bản hoàn chỉnh; slide bảo vệ (PowerPoint) và bộ câu hỏi Q&A; tập dượt demo có bấm giờ và quay video dự phòng; Gate M6 (dựng mới và demo theo tài liệu, kiểm claim, số liệu, tái lập); phát hành Planned Final Release v1.0 |
| Trạng thái tuần | Đang thực hiện — bảng task lập ngày 09/12/2026 (PR #167, `4f87e97`), sau khi tuần 22 đóng (PR #166, `dc9a4d5`); task-01 bắt đầu cùng ngày |

> Tuần canonical là 03/01–09/01/2027. Bảng được lập ngày 09/12/2026; task có thể bắt đầu sớm vì mọi đầu vào đã có trên `main`. Hạn task là mốc dự kiến. Theo quyết định của Bách (19/11/2026), phạm vi MVP làm đầy đủ, Target chọn lọc, không áp dụng phương án nén lịch của plan v0.4 mục 9 chỉ vì trễ lịch. Tuần 24 là buffer, không dùng để tăng scope.

## Danh sách task

| Mã task | Task | Người phụ trách | Collaborator | Ưu tiên | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| [task-01_set-up-thesis-latex-skeleton](task-01_set-up-thesis-latex-skeleton.md) | Khung LaTeX trung tính (preamble tách riêng để thay bằng mẫu của trường), bảng LaTeX sinh từ bảng Markdown của gói, hình PDF đổi từ SVG của gói kèm sha256, mở rộng `thesis_sources.py check` cho bảng và hình sinh ra; có test | Bách | Không có | Cao | Chờ review |
| [task-02_write-introduction-and-background-chapter](task-02_write-introduction-and-background-chapter.md) | Mở đầu và chương 1 (cơ sở lý thuyết, nghiên cứu liên quan) theo đề cương, trích dẫn từ `references.bib` | Bách | Không có | Cao | Đã giao |
| [task-03_write-system-design-chapter](task-03_write-system-design-chapter.md) | Chương 2 (phân tích và thiết kế hệ thống), kèm hình kiến trúc, luồng dữ liệu, dòng thời gian lỗi và bảng case còn thiếu trong gói | Bách | Không có | Cao | Đã giao |
| [task-04_write-method-and-experiment-chapters](task-04_write-method-and-experiment-chapters.md) | Chương 3 (phương pháp phát hiện và RCA) và chương 4 (thực nghiệm), kèm hình pipeline, bảng tham số và bảng RQ → E | Bách | Không có | Cao | Đã giao |
| [task-05_write-results-and-conclusion-chapters](task-05_write-results-and-conclusion-chapters.md) | Chương 5 (kết quả theo RQ ba tầng, độ nhạy của thiết kế) và chương 6 (kết luận, hạn chế, hướng phát triển) | Bách | Không có | Cao | Đã giao |
| [task-06_review-and-finalize-thesis](task-06_review-and-finalize-thesis.md) | Review toàn bộ báo cáo (claim, số liệu, trích dẫn, câu chữ theo findings), sửa, biên dịch bản hoàn chỉnh; ghép mẫu của trường nếu đã có | Bách | Không có | Cao | Đã giao |
| [task-07_prepare-defense-slides-and-qa](task-07_prepare-defense-slides-and-qa.md) | Slide bảo vệ PowerPoint và script kiểm số trên slide với gói; bộ câu hỏi Q&A có câu trả lời trỏ nguồn | Bách | Không có | Cao | Đã giao |
| [task-08_rehearse-demo-and-record-video](task-08_rehearse-demo-and-record-video.md) | Chạy lại hai run của kịch bản demo, thử phương án mất mạng, tập dượt có bấm giờ (DoD 3 của task-03 tuần 22), xem Grafana bằng mắt, Bách quay video dự phòng | Bách | Không có | Cao | Đã giao |
| [task-09_run-gate-m6-and-release-v1](task-09_run-gate-m6-and-release-v1.md) | Gate M6 (Bách dựng mới theo runbook mức 2 và demo; kiểm claim, số liệu, tái lập theo checklist), Gate R điều kiện 5 nếu Bách làm cùng; ghi chú phát hành v1.0; tag khi Bách đồng ý | Bách | Không có | Cao | Đã giao |
| [task-10_write-appendices-and-abstract](task-10_write-appendices-and-abstract.md) | Phụ lục A–F (kết quả theo run, case study C6, phân tích lỗi, runtime, tái lập và demo, toàn bộ sai lệch và giới hạn) và tóm tắt; ưu tiên Trung bình vì phần lớn là bảng sinh sẵn, nhưng task-06 cần nó, không bỏ được | Bách | Không có | Trung bình | Đã giao |
| [task-11_build-incident-viewer](task-11_build-incident-viewer.md) | API chỉ đọc và trang web xem sự cố, service bị nghi, bằng chứng; kết quả đã hứa ở mục 8 của mô tả đề tài | Bách | Không có | Trung bình | Chờ review |

> Khi đọc tiến độ project-wide, chỉ coi hàng có trạng thái `Hoàn thành` trên nhánh canonical là hoàn thành; trạng thái đã finalization trên task branch chưa thay thế nguồn này.

## Phụ thuộc, rủi ro và quyết định

- Phụ thuộc:
  - Tuần 22 đã đóng trên `main` (PR #166, `dc9a4d5`):
    - [mốc phát hành](../../../architecture/system-release-baseline-v1.md);
    - [runbook tái lập](../../../guides/reproducibility-runbook-v1.md);
    - [kịch bản demo](../../../guides/demo-script-v1.md);
    - [tổng quan hệ thống](../../../architecture/system-overview-v1.md);
    - [đề cương báo cáo](../../thesis-outline-v1.md);
    - [`docs/thesis/`](../../../../thesis/README.md): `references.bib`, `generated/numbers.tex`, `tools/thesis_sources.py`.
  - Gói kết quả `final-results-v1` ở [`final-test-v1/results-freeze/`](../../../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md); [findings](../../../architecture/final-test-findings-v1.md) là nguồn câu chữ của chương kết quả.
  - Task-02 đến task-05 và task-10 cần task-01 (khung, bảng và hình sinh từ gói). Chúng chỉ phụ thuộc mềm vào nhau (chương sau trỏ nhãn của chương trước), nên làm tuần tự theo thứ tự chương; task-10 làm song song được với task-05 (chỉ cần nhãn của chương 5, 6 khi ghép). Task-06 cần task-02 đến task-05 và task-10. Task-07 phụ thuộc mềm vào task-05 (slide nhắc lại câu chữ kết quả; bản nháp làm được từ findings, bản cuối đối chiếu với chương 5). Task-08 độc lập với báo cáo. Task-09 cần task-06, task-07, task-08 (bàn giao v1.0 gồm báo cáo, slide, demo); nếu buổi Gate M6 của Bách không kịp trong tuần thì Gate M6 chuyển tuần 24 (buffer), ghi rõ.
- Rủi ro:
  - **Đường dẫn được phép sau freeze** (như tuần 22): `freeze.mjs check` (pha B, từ `599f9a0`) chỉ cho đổi `docs/`, `experiments/ledger.jsonl`, `datasets/dataset-v1.json`, `training/evaluations/final-test-v1/`, `specs/dataset-v1/replacements/`. Mọi sản phẩm tuần này đặt trong `docs/`. Không sửa code, Compose, config, `pyproject.toml`, `uv.lock`, `.github/`, `agent-resources/`. Thêm hay đổi file trong gói `final-results-v1` là ra `final-results-v2` kèm changelog; tuần này không có lý do làm việc đó.
  - ~~**Máy chưa có bộ TeX** và công cụ đổi SVG sang PDF.~~ Đã xử lý ngày 09/12/2026: Bách cài TeX Live và `librsvg2-bin` (mục Quyết định đã chốt). Task-01 đến task-05 và task-10 vẫn chạy `thesis_sources.py check` ở mỗi commit, cùng biên dịch.
  - **Mẫu của trường đến muộn.** Thân chương viết trung tính (quyết định ngày 09/12/2026 bên dưới). Phần phụ thuộc mẫu (preamble, trang bìa, lời cam đoan, style trích dẫn, đánh số) tách trong một file để thay. Mẫu đến sau task-06 thì ghép mẫu thành việc của tuần 24 (hoàn thiện, không tăng scope).
  - **Số gõ tay và câu chữ sai luật.** Mọi số kết quả qua macro của `numbers.tex`; `check` chặn số gõ tay. Hiện `check` chỉ miễn đúng file `numbers.tex`, nên bảng sinh từ gói và hình TikZ sẽ bị báo; task-01 quyết cách miễn (kiểm bằng sinh lại thay cho quét). Câu chữ của phép kiểm không đạt: "không đủ bằng chứng để kết luận khác biệt", không viết "tốt hơn", "ngang", "tương đương". Câu dễ sai nhất ở RQ6 ([đề cương](../../thesis-outline-v1.md) mục 3).
  - **Slide là PowerPoint nên không dùng được macro.** Số trên slide phải kiểm bằng script đọc chữ trong `.pptx` và so với gói (task-07). Script và thư viện tạo slide không được thêm vào `pyproject.toml`; dùng thư viện chuẩn hoặc `uv run --with` ngoài project.
  - **RAM:** task-08 và task-09 dựng stack và chạy run (khoảng 80 phút mỗi run). Kiểm `free -h` trước (`available` ≥ 4 GB, runner từ chối dưới 4.000 MB), một việc nặng mỗi lúc; không chạy run khi đang biên dịch LaTeX hay đổi hình. Run thử là run pilot (`split: pilot`, `run_id` không bắt đầu bằng `test-`), spec chép ra ngoài repo; không commit `runs/`, output demo, video hay `results/`.
  - **Gate M6 và Gate R điều kiện 5 cần Bách làm trực tiếp.** Lần dựng của agent không tính là bằng chứng (overview tuần 22). Không có buổi của Bách thì task-09 dừng ở checklist và ghi chú phát hành, Gate M6 chưa đạt.
- Quyết định cần chốt (Bách):
  - **Mẫu LaTeX và yêu cầu của trường** (số trang, cỡ chữ, lề, style trích dẫn, trang bìa): đưa khi có.
  - **Người kiểm ở Gate M6.** Plan v0.4 tuần 23 cần một người dựng và demo, một người đóng vai hội đồng. Plan v0.4 mục 0.1 (giai đoạn tự bắt kịp) đã quy định: Bách chạy lại từ môi trường sạch theo checklist và ghi trung thực là ngoại lệ. Còn cần chốt có thêm người kiểm hay không. *Gợi ý của agent:* thêm một agent review độc lập (không đọc kết luận của agent viết) kiểm claim và số liệu theo checklist của task-09; vẫn ghi là ngoại lệ.
  - **Tag** `v1.0` và `final-results-v1`: chỉ tạo khi Bách đồng ý rõ.
  - **Clone thử `~/DATN/runbook-clean-20261208`** (ngoài repo, còn run thô của hai run pilot tuần 22): giữ hay dọn. *Gợi ý của agent:* giữ tới khi task-08 chạy xong run mới, rồi dọn.
- Quyết định đã chốt:
  - **Viết thân chương trước, ghép mẫu sau** (Bách, 09/12/2026; thay quyết định 08/12/2026 "chương viết khi Bách đưa mẫu"). Agent viết thân các chương bằng LaTeX trung tính (`\chapter`, `\section`, bảng, hình, `\cite`, macro số liệu). Khi có mẫu chỉ thay preamble, trang bìa và style trích dẫn.
  - **Slide bảo vệ làm bằng PowerPoint (`.pptx`)** (Bách, 09/12/2026), không dùng Beamer. Số liệu trên slide kiểm riêng bằng script (task-07).
  - **Dừng ở MVP, không làm Target nào** (Bách, 09/12/2026, sau khi được trình bày MVP đã đạt và các Target còn làm được). Kể cả E6 (RCAEval): chưa đăng ký trước nên chỉ là khám phá, engine phải đơn giản hóa để chạy trên dữ liệu ngoài, code adapter nằm ngoài đường dẫn pha B; báo cáo chưa viết là việc gấp hơn. E6 đưa vào "hướng phát triển" (chương 6); xem lại chỉ khi giảng viên hướng dẫn hoặc hội đồng yêu cầu rõ đối chứng ngoài.
  - **Thêm task-11, API và trang web xem sự cố** (Bách, 30/12/2026). Đây không phải Target mà là kết quả đã hứa ở mục 8 của mô tả đề tài nhưng chưa làm. Chỉ đọc kết quả có sẵn, không đổi engine hay số liệu. Viết báo cáo vẫn là việc chính: sơ đồ service và dòng thời gian (nấc 4 của [kế hoạch](../../incident-viewer-plan-v1.md)) làm luôn theo yêu cầu của Bách; phần còn lại (kịch bản demo, báo cáo, slide) làm ở task-08, task-03, task-07.
  - **Biên dịch trên máy:** Bách cài TeX Live (XeLaTeX, `latexmk`, biber, gói tiếng Việt) và `librsvg2-bin` ngày 09/12/2026 (TeX Live 2023, `rsvg-convert` 2.58.0). Agent biên dịch và kiểm ở mọi commit; thư mục `docs/thesis/` vẫn tải lên Overleaf được (README `docs/thesis/`, mục Biên dịch).
  - Các quyết định của tuần 22 vẫn áp dụng:
    - Gate M5 đạt (Bách xác nhận 08/12/2026);
    - không đổi scope hay phương pháp để đuổi ý nghĩa thống kê; mỗi RQ ba tầng, thêm "độ nhạy của thiết kế" và "hướng phát triển";
    - không gửi Đức review protocol (L19 giữ nguyên);
    - báo cáo viết bằng LaTeX từ đầu.
  - **Chỗ đặt sản phẩm** (agent chọn theo best practice, Bách giao):
    - nguồn LaTeX, bảng và hình sinh ra ở `docs/thesis/` (đã đăng ký ở `naming-rules`); bố cục cụ thể do task-01 đặt và ghi ở [README](../../../../thesis/README.md);
    - slide và script kiểm số ở `docs/thesis/slides/` và `docs/thesis/tools/`;
    - Q&A, checklist Gate M6 và ghi chú phát hành là tài liệu Markdown ở `docs/processed/guides/` và `docs/processed/architecture/`.
  - **Chia task viết báo cáo theo chương** để mỗi PR review được trong một lượt, theo dependency của nhãn tham chiếu (chương sau trỏ chương trước). Review toàn bộ (task-06) chạy sau cùng, độc lập với lượt review của từng PR.
  - **Đối chiếu với plan v0.4 tuần 23 (sai lệch có ghi):**
    - "review chéo toàn bộ báo cáo": giai đoạn tự bắt kịp không có Đức review; task-06 dùng agent review độc lập và Bách đọc. Ghi là sai lệch trong báo cáo cùng L19.
    - Gate M6 "một người dựng, một người kiểm": làm theo ngoại lệ của plan v0.4 mục 0.1 (task-09); ghi là sai lệch trong báo cáo.
    - "slide, rehearsal, Q&A": task-07, task-08.
    - "tag final planned release": task-09, chỉ khi Bách đồng ý.
    - Báo cáo viết trong tuần 23 thay vì tích lũy từ tuần trước (sai lệch đã ghi ở tuần 22); nội dung tích lũy có trong tài liệu nguồn của đề cương.
  - Giai đoạn tự bắt kịp: mọi task do Bách phụ trách, không collaborator; review bằng agent riêng, merge theo chỉ thị của Bách ("tôi là Bách, merge #N").
  - **Giới hạn mới của tuần 22 phải vào báo cáo** (không có mã L trong findings): 26 script phân tích thêm sau freeze không được băm; không có bản ghi phiên bản Docker, Compose, Node lúc campaign; image ghim bằng tag, không bằng digest; chưa kiểm trên máy khác hay trên Windows ([mốc phát hành](../../../architecture/system-release-baseline-v1.md) mục 9); lần thử runbook và demo của agent cùng máy với campaign, không tính là bằng chứng Gate R hay Gate M6 ([overview tuần 22](../week-22_2026-12-27_to_2027-01-02/weekly-overview.md), tiêu chí kết thúc tuần). Task-04 nêu ở mục 4.4, 4.5; task-10 đưa vào phụ lục E, F.
  - **Tồn đọng không thành task tuần này** (task-10 đưa vào phụ lục F, mục giới hạn, khi liên quan tới kết quả hoặc tái lập):
    - cơ chế Tempo nhận lát cuối với `start` = `end`;
    - campaign sau chạy kèm `sample-docker-stats.mjs`;
    - export chờ tới `time_end` + 10 s;
    - bộ ngưỡng tĩnh `loose` biên hẹp ở C2/C4;
    - chạy thử trên Windows;
    - lệch tài liệu và code không sửa được sau freeze (Tempo 512 MiB trong `docker-compose/README.md`, `demo_analyze.sh --export`);
    - CI không chạy test trong `docs/thesis/`;
    - bộ quét số gõ tay còn lọt số kèm đơn vị độ dài; macro không tách nghìn (task-01 sửa nếu chương cần);
    - sơ đồ Mermaid chưa xem bằng renderer cục bộ (task-03 vẽ lại hình cho báo cáo).

## Thứ tự thực hiện đề xuất

1. Task-01.
2. Task-02, task-03, task-04, task-05, task-10 theo thứ tự chương.
3. Task-08 chen vào lúc không biên dịch hay đổi hình (việc nặng, chạy riêng; buổi tập cần Bách).
4. Task-06, rồi task-07.
5. Task-09.
6. Kết thúc tuần: cập nhật overview, bổ sung explanations-v2 phần tuần 23.

## Tiêu chí kết thúc tuần

- [ ] Các task ưu tiên cao có trạng thái và bằng chứng được cập nhật.
- [ ] Các task hoàn thành đã liên kết đến PR và bằng chứng DoD.
- [ ] Báo cáo đủ các chương của đề cương, biên dịch được (hoặc ghi rõ Bách biên dịch ở đâu và kết quả); `thesis_sources.py check` không lỗi trên `main`.
- [ ] Slide và Q&A có; script kiểm số trên slide không báo lệch.
- [ ] Buổi tập có bấm giờ đã làm; video dự phòng đã quay (ghi nơi lưu) hoặc ghi rõ lý do chưa.
- [ ] Gate M6 có biên bản: đạt, hoặc chưa đạt kèm việc còn thiếu.
- [ ] Ghi chú phát hành v1.0 có; tag đã tạo nếu Bách đồng ý, hoặc ghi rõ đang chờ.
- [ ] `freeze_results.py check --hashes-only` và `freeze.mjs check --allow-test-runs` không lỗi trên `main` sau mọi PR của tuần.
- [ ] Tồn đọng và việc chuyển sang tuần 24 đã được ghi rõ.
