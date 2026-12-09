# Tuần 22: mốc phát hành, runbook, demo và chuẩn bị báo cáo LaTeX

> **File này giải thích gì:** sáu task của tuần 22. Tuần 21 đã đóng băng kết quả; tuần 22 đóng băng **hệ thống**, viết cách để người khác dựng lại và xem demo, rồi chuẩn bị mọi thứ để viết báo cáo đồ án mà không phải chờ mẫu LaTeX:
> - mốc phát hành hệ thống (task-01);
> - runbook tái lập ba mức (task-02);
> - kịch bản demo (task-03);
> - tài liệu hệ thống hợp nhất (task-04);
> - đề cương báo cáo, danh mục bảng, hình, trích dẫn (task-05);
> - công cụ sinh và kiểm số liệu cho LaTeX (task-06).
>
> **Nguồn gốc (canonical):**
>
> - [Tổng quan tuần 22](../plan/weekly/week-22_2026-12-27_to_2027-01-02/weekly-overview.md) và 6 card trong cùng thư mục
> - Tài liệu: [`system-release-baseline-v1`](../architecture/system-release-baseline-v1.md), [`reproducibility-runbook-v1`](../guides/reproducibility-runbook-v1.md), [`demo-script-v1`](../guides/demo-script-v1.md), [`system-overview-v1`](../architecture/system-overview-v1.md), [`thesis-outline-v1`](../plan/thesis-outline-v1.md)
> - Thư mục báo cáo: [`docs/thesis/`](../../thesis/README.md) (`references.bib`, `generated/numbers.tex`, `tools/thesis_sources.py`)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** 09/12/2026. Cả 6 task đã merge (PR #160 → #165, `main` ở `05de2ea`). Tuần 22 xong phần task; còn buổi tập có bấm giờ và video demo (dời sang tuần 23 theo quyết định của Bách), các chương báo cáo (chờ mẫu LaTeX), Gate R điều kiện 5 (Bách làm khi hoàn thiện đồ án).

Đọc trước: [`21`](21-week-21-error-analysis-and-freeze.md) (gói kết quả `final-results-v1` và luật sau đóng băng). Ký hiệu dùng lại: **freeze** là commit `599f9a0` niêm phong code và config trước campaign test (file [`17`](17-week-19-freeze-and-preregistration.md)); **pha B** là luật của `freeze.mjs check` sau campaign: chỉ được đổi `docs/`, `ledger.jsonl`, `dataset-v1.json`, `final-test-v1/` và `specs/dataset-v1/replacements/`.

---

## 0. Đọc nhanh trong một phút

Tuần 21 niêm phong **bảng điểm**. Tuần 22 niêm phong **cái máy đã chấm điểm**, viết **sách hướng dẫn** để người khác dựng lại cái máy đó, soạn **kịch bản** cho buổi trình diễn, và chuẩn bị **khung báo cáo** để khi có mẫu của trường chỉ còn việc viết.

- **Mốc phát hành (task-01):** không viết công cụ mới. Gom những gì đã được giữ (code và config bởi `freeze.mjs check`, kết quả bởi `freeze_results.py check`) vào một tài liệu, thêm phần chưa ai ghi (digest image, phiên bản công cụ, sha256 lockfile, file ngoài Git của demo), mỗi phần có lệnh kiểm. Kèm luật: sau mốc không đổi code; có đổi thì Bách quyết và ghi changelog.
- **Runbook (task-02):** ba mức, từ nhẹ tới nặng. Mức 1 kiểm gói kết quả và bảng, chỉ cần Git và Python, không cần Docker. Mức 2 dựng stack từ clone sạch và chạy một run pilot tới RCA (khoảng 1 giờ 40 phút). Mức 3 chạy lại thủ tục phân tích final test (chỉ mô tả, cần dữ liệu chỉ có trên máy Bách). Agent đã thử mức 1 và 2 trên clone sạch: đạt, engine xếp đúng `course` ở run C2.
- **Demo (task-03):** 13 phút. Run C6 chạy **trước** buổi demo (workload dài 48 phút), trước hội đồng chỉ chạy lại phân tích (65 giây) và đọc evidence. C2 là dự phòng. Đã chạy thử trọn phần lệnh; buổi tập có bấm giờ và video dời sang tuần 23.
- **Tài liệu hệ thống (task-04):** một tài liệu thay cho nhiều bản thiết kế rải rác: luồng dữ liệu, testbed, observability, workload, lỗi và ground truth, pipeline. 273 link tới code, config và tài liệu; 18 chỗ tài liệu cũ khác code được liệt kê.
- **Chuẩn bị báo cáo (task-05, task-06):** đề cương mọi chương, mỗi mục trỏ nguồn; danh mục 50 bảng và hình trỏ vào gói; 58 mục trích dẫn; 73 macro số liệu sinh tự động từ gói. Một lệnh `check` báo lỗi nếu số trong báo cáo lệch gói hoặc có số gõ tay.

## 1. Task-01: mốc phát hành hệ thống (PR #160)

**Vấn đề.** "Hệ thống của đồ án" không chỉ là code. Muốn người khác dựng lại đúng cái đã chạy final test thì phải biết cả: image nào (kể cả image nền khi build), lockfile nào, công cụ phiên bản nào, file nào nằm ngoài Git (log Moodle, kế hoạch phiên, model Isolation Forest…) và lấy lại ở đâu.

**Cách làm.** Phần lớn đã được giữ từ tuần 19: code và config bị `freeze.mjs check` khóa từ `599f9a0`; file ngoài Git của campaign có sha256 trong freeze manifest. Task-01 không viết manifest máy đọc mới (thêm một nguồn sự thật nữa), mà viết [một tài liệu](../architecture/system-release-baseline-v1.md) gom các phần đó, thêm phần còn thiếu, và đưa **10 lệnh kiểm**:

| Phần | Giữ bằng gì |
| --- | --- |
| Code, config | `freeze.mjs check` (pha B), `git diff` lọc theo năm đường dẫn được phép |
| Image | Tag trong Compose, Dockerfile, script; digest đo ngày 08/12. 7 image nền còn có digest lúc campaign trong `runner.log` và trùng digest đo lại |
| Lockfile | sha256 của `pnpm-lock.yaml`, `uv.lock` |
| Công cụ | Node, pnpm, uv ghim trong repo; Python và uv có bản ghi lúc campaign |
| File ngoài Git | sha256 và cách lấy lại; file phiên và 5 kế hoạch phiên sinh lại được, trùng sha256 |
| Kết quả | `freeze_results.py check` (gói `final-results-v1`) |

**Luật sau mốc.** Không đổi code, Compose, Dockerfile, config, lockfile, `.github/`. Nếu bắt buộc phải sửa (ví dụ dựng từ clone sạch bị lỗi chặn): Bách quyết, ghi changelog phát hành; kết quả final test vẫn gắn với `599f9a0`; từ commit đó `freeze.mjs check` trên `HEAD` sẽ lỗi mãi, nên dùng cách kiểm thay thế ghi ở tài liệu. Tuần 22 không có thay đổi nào như vậy.

**Giới hạn phát hiện thêm** (ghi vào báo cáo, không ra gói v2):
- 26/51 script phân tích thêm sau freeze trong `final-test-v1/` không được băm ở đâu; chỉ lịch sử Git giữ chúng. Output của chúng đã băm trong gói nên số liệu không bị ảnh hưởng.
- Image ghim bằng tag, không phải digest; tag có thể bị đẩy lại. Không sửa Compose để ghim digest vì đó là đổi code sau freeze.
- Phiên bản Docker, Compose và Node của máy lúc campaign không được ghi lại.

## 2. Task-02: runbook tái lập ba mức (PR #161)

**Vì sao ba mức.** Người đọc báo cáo có thể chỉ muốn kiểm số (nhẹ), hoặc muốn tự chạy hệ thống (nặng), hoặc muốn chấm lại toàn bộ final test (rất nặng, cần dữ liệu riêng). Gộp làm một thì người muốn kiểm nhẹ cũng phải dựng Docker.

| Mức | Làm gì | Cần gì | Agent đã thử |
| --- | --- | --- | --- |
| 1 | Kiểm gói kết quả và bảng | Git, Python 3.12 (script chỉ dùng thư viện chuẩn); không cần Docker | Đạt trên clone sạch: `freeze_results.py check --hashes-only` 1.321 file, 0 lỗi, các lệnh kiểm bảng thoát 0. Bảng runtime cần thư mục làm việc ngoài Git nên để riêng |
| 2 | Dựng stack, chạy một run pilot tới RCA | Docker, file ngoài Git, khoảng 8 GB RAM trống (runner từ chối khi dưới 4 GB) | Đạt: build 16 image (14 phút), runner 65 phút, phân tích 18 phút; 1 incident, engine hạng 1 `course` trùng ground truth |
| 3 | Chạy lại thủ tục phân tích final test | Run thô của 23 run test (608 MB) và 10 run train, validation (khoảng 270 MB), model Isolation Forest, thư mục làm việc 1,3 GB; chỉ có trên máy Bách | Chỉ mô tả |

**Run thử phải là run pilot.** Spec chép ra ngoài repo, bỏ `run_id` (runner tự sinh `pilot-…`), giữ `split: pilot`. Nếu lỡ chạy một run có `run_id` bắt đầu bằng `test-` ở commit khác freeze, `freeze.mjs check --allow-test-runs` sẽ lỗi. Script trong runbook có guard cho việc này.

**Lần thử sửa runbook ở đâu.** `systemd-run` phải truyền `PATH` (lần đầu báo `node: command not found`); lấy `run_id` từ dòng ledger runner vừa thêm (bản đầu lấy nhầm một run test); đường dẫn trong lệnh kiểm bảng phải tuyệt đối.

**Không tính là Gate.** Lần thử của agent chạy cùng máy với campaign, nên không phải bằng chứng cho Gate R điều kiện 5 (Bách tự dựng) hay Gate M6 (dựng mới trước người kiểm).

## 3. Task-03: kịch bản demo (PR #162)

**Vấn đề.** Một run dài 48 phút workload (khởi động, lỗi ở phút 18, phục hồi), cả vòng runner khoảng 62–65 phút. Không thể chạy trọn trước hội đồng.

**Cách chia.** Trong 24 giờ trước buổi demo chạy hai run (C2 rồi C6) và giữ stack. Trước hội đồng, 13 phút:

| Bước | Thấy gì |
| --- | --- |
| B1 stack | 23 container `healthy`, tải trên Grafana trước lỗi |
| B2 lỗi | `identity` bị pause 5 phút: đăng nhập lỗi ngay; sau khi token dịch vụ hết hạn (60 s) mọi route qua `gateway` lỗi |
| B3 phân tích | Một lệnh `demo_analyze.sh` (65 giây): telemetry → detector → incident → RCA kèm 7 phương pháp so sánh. Không đọc ground truth |
| B4 evidence | `identity` hạng 1; evidence từ cả metric (im lặng), trace (span lỗi), log (`dependency.failure`) |
| B5 đáp án | Ground truth sinh từ nhật ký tiêm lỗi, kiểm lại độc lập trên telemetry thô: `identity` |
| B6 final test | Bảng `e2-per-case`, hình `e2-top1.svg` của gói; câu chữ đăng ký |

**Vì sao C6 là case chính, và giới hạn phải nói ra.** C6 lan rõ, evidence đủ ba modality, có case study riêng. Nhưng ở C6 **mốc xếp hạng hằng và bốn baseline điểm bất thường cũng đúng 4/4**. Nghĩa là C6 chỉ cho thấy chuỗi evidence, không phân biệt được engine với các phương pháp đó. Chỗ engine khác bốn baseline đó là C3, và ở C3 `base-manual-auto` cũng đúng 4/4 nhờ cùng luật quy về chủ sở hữu (file 21). Kịch bản ghi sẵn câu trả lời cho các câu hỏi này, kể cả vì sao run demo có P = 0 còn run case study có P = 1.

**Đã chạy thử:** run `pilot-c6-normal-mixed-s41-20261208t071948z` trên clone sạch, engine hạng 1 `identity` đúng, độ trễ phát hiện 73,7 s (run pilot, không so với khoảng của final test). Tổng duyệt mọi lệnh của mục 3.3 và 4.1 theo thứ tự, kể cả phương án dự phòng. **Chưa làm:** buổi tập có bấm giờ với lời nói và thao tác Grafana (Grafana mới kiểm bằng API); video dự phòng; thử trọn quy trình hai run của mục 3.2. Bách quyết ngày 08/12/2026 dời buổi tập và video sang tuần 23, quay cùng buổi tập trên run C6 chạy lại; quy trình hai run chưa thử, làm cùng buổi đó.

**Một lỗi nhỏ của script tìm được:** `demo_analyze.sh --export` đọc `k6-summary.json` ở sai chỗ. Không sửa (code sau freeze); kịch bản không dùng cờ này.

## 4. Task-04: tài liệu hệ thống hợp nhất (PR #163)

**Vấn đề.** Thiết kế nằm ở nhiều tài liệu, nhiều phiên bản (`-v1`, `-v2`, ADR), một số đã cũ. Viết chương thiết kế từ đó dễ trích nhầm bản cũ.

**Sản phẩm.** [`system-overview-v1`](../architecture/system-overview-v1.md), 9 mục: luồng dữ liệu (sơ đồ Mermaid), testbed (11 runtime, hạ tầng, xác thực, sơ đồ), observability, workload, lỗi và ground truth, pipeline phân tích, pipeline thực nghiệm, **bảng phiên bản canonical** (13 chủ đề: bản nào là bản dùng), **18 chỗ tài liệu khác code**. Nguyên tắc: code đúng; mọi câu về hành vi có link tới dòng code.

**Review hai vòng**, đều đã sửa:
- vòng 1 đối chiếu 51 khẳng định với code, tìm ra một câu sai: `REVOKE` không áp cho cả 6 DB như tài liệu ghi; `identity_db` không có;
- vòng 2 kiểm các câu viết lại, tìm ra một câu mới sai: không phải mọi runtime đều tải JWKS; chỉ `gateway` và 5 service API.

Một lệch không sửa được: `docker-compose/README.md` ghi Tempo 512 MiB, compose là 1536 MiB. README đó nằm ngoài `docs/`, không được sửa sau freeze. Các file [`05`](05-observability.md), [`06`](06-stack-and-workflows-guide.md), [`08`](08-ai-rca-design.md) của bộ này có cùng lỗi và đã sửa khi đóng tuần 22.

## 5. Task-05: đề cương, danh mục bảng, hình và trích dẫn (PR #164)

**Bối cảnh.** Báo cáo viết bằng LaTeX, viết từ đầu, theo mẫu của trường mà Bách sẽ đưa sau (quyết định 08/12/2026). Task-05 làm phần không phụ thuộc mẫu.

- **[Đề cương](../plan/thesis-outline-v1.md):** mở đầu, 6 chương (cơ sở lý thuyết; phân tích và thiết kế; phương pháp phát hiện và RCA; thực nghiệm; kết quả và thảo luận; kết luận), phụ lục. Mỗi mục ghi nguồn trong repo.
- **Chương kết quả theo RQ, mỗi RQ ba tầng:** *đăng ký* (chỉ câu chữ "đạt" hoặc "không đủ bằng chứng để kết luận khác biệt"), *mô tả* (theo case, không kết luận), *cơ chế* (finding khám phá, ghi mức bằng chứng). Kèm mã giới hạn và sai lệch của findings. Có mục "độ nhạy của thiết kế" (16 run, khác biệt chỉ ở một case) và "hướng phát triển".
- **Danh mục bảng và hình:** 50 file trong gói (41 bảng, 9 hình); 7 mục còn thiếu (sơ đồ kiến trúc, luồng dữ liệu, bảng tham số…) kèm cách có, không cái nào cần tính số mới.
- **Trích dẫn:** [`references.bib`](../../thesis/references.bib) 58 mục, sinh từ metadata chính thức (Crossref, DataCite, arXiv); phủ 44/44 khóa của literature-matrix; 6 mục còn nhãn `chưa kiểm` kèm lý do.
- **`docs/thesis/`** là thư mục mới, đăng ký trong `naming-rules`. Nó nằm dưới `docs/` nên pha B cho phép; không đặt trong `final-test-v1/` vì thêm thư mục con ở đó là đổi gói kết quả.

**Một chỗ trích dễ sai:** findings mục 3, đoạn RQ1 ghi "F2, F4"; F2 đúng, còn F4 phải là F6 theo nội dung. Không sửa findings (thuộc gói); đề cương ghi khi viết thì trích F6.

## 6. Task-06: công cụ số liệu cho LaTeX (PR #165)

**Vấn đề.** Báo cáo có hàng chục con số (độ trễ, p, Top-1, thời gian…). Gõ tay thì dễ gõ sai, dễ làm tròn khác bảng, và nếu gói ra v2 thì không biết số nào phải đổi.

**Cách giải.** Mọi số trong văn bản là một **macro** sinh từ gói:

```text
đề cương mục 5 (bảng: tên macro | file trong gói | trường JSON | công thức)
        │  thesis_sources.py build
        ▼
generated/numbers.tex     \newcommand{\EOneDelayMedian}{81{,}8}   % e1/fused.json : … (giá trị gốc)
        │  \input trong .tex
        ▼
chương viết \EOneDelayMedian thay vì gõ 81,8
```

- 73 macro; định dạng bằng chính hàm định dạng của gói (`fmt.py`), nên số trong văn bản viết giống bảng. Đầu file ghi tên manifest và sha256.
- Dấu thập phân viết `{,}`, dấu trừ `\ensuremath{-}` để dùng được cả trong công thức.

**Lệnh `check`** (chỉ đọc, thoát khác 0 khi có lỗi):
1. sinh lại macro rồi so từng dòng với `numbers.tex` (bắt macro bị sửa tay hoặc gói đổi);
2. `freeze_results.py check --hashes-only` (bắt gói bị sửa);
3. quét `.tex` tìm **số gõ tay**; bỏ qua định danh (`RQ1`, `Top-1`, mã run), năm sau chữ "năm", độ dài TeX, nội dung verbatim, URL; trường hợp đặc biệt đưa vào allowlist kèm lý do;
4. cấm định nghĩa lại macro sinh từ gói;
5. kiểm cú pháp BibTeX (ngoặc, khóa trùng, trường bắt buộc, ký tự `& % #`), độ phủ literature-matrix, khóa đề cương trích;
6. mọi đường dẫn trong danh mục bảng và hình có trong manifest.

**Bằng chứng:** 82 test (4 trường hợp lệch của DoD: giá trị nguồn đổi, macro sửa tay, số gõ tay, BibTeX hỏng; cùng các trường hợp biên). Review 2 vòng; lỗi lớn nhất vòng 1 là số dính sau macro (`\A/16`) không bị bắt, đã sửa.

**Giới hạn còn lại:** số kèm đơn vị độ dài trong văn xuôi (`16mm`) vẫn lọt; macro không tách nghìn; chưa biên dịch thật vì máy chưa có TeX; CI không chạy test của `docs/thesis/` (`.github/` không sửa sau freeze), phải chạy tay theo README.

## 7. Khác gì so với kế hoạch

| Kế hoạch (plan v0.4, tuần 22) | Thực tế | Vì sao |
| --- | --- | --- |
| Viết chương phương pháp, thực nghiệm, kết quả, giới hạn | **Dời** tới khi Bách đưa mẫu LaTeX; tuần này làm đề cương, danh mục, trích dẫn, công cụ số liệu | Báo cáo viết từ đầu theo mẫu của trường (Bách, 08/12/2026). Plan nói báo cáo viết tích lũy; nội dung tích lũy vẫn có (findings, explanations, tài liệu thiết kế) và là nguồn của đề cương |
| Freeze figures và tables | Đã làm ở tuần 21 (gói `final-results-v1`); tuần này lập danh mục trỏ về gói | — |
| Demo script **và recording** | Kịch bản xong, chạy thử phần lệnh; video và buổi tập có bấm giờ dời sang tuần 23 | Quyết định của Bách ngày 08/12/2026: quay cùng buổi tập trên run C6 chạy lại |
| Clean-machine setup | Runbook mức 2 trên clone sạch, **cùng máy** với campaign | Chưa kiểm trên máy khác hay trên Windows. Gate M6 (tuần 23) mới là dựng mới trước người kiểm |
| Freeze code và config | Đã giữ từ tuần 19 bằng `freeze.mjs check`; tuần này ghi thành mốc phát hành bằng tài liệu và lệnh kiểm có sẵn, không viết manifest máy đọc mới (phương án đã cân nhắc rồi loại ở overview tuần 22) | Tránh thêm một nguồn sự thật song song với freeze manifest và gói kết quả |

## 8. Sang tuần 23

Chi tiết ở overview tuần 22, mục tiêu chí kết thúc tuần.
- **Báo cáo:** viết các chương khi có mẫu; số chỉ qua macro; chạy `check` sau mỗi lần sửa `.tex`; Bách quyết cách biên dịch (cài TeX cần Bách đồng ý, hoặc Overleaf); sau đó review chéo toàn bộ báo cáo.
- **Demo:** buổi tập có bấm giờ và quay video dự phòng; thử quy trình hai run.
- **Slide, tập dượt, Q&A.** Dàn ý và các câu dễ bị hỏi ở file [`18`](18-progress-summary-to-week-19.md) mục 11, 12 viết cho buổi báo cáo tiến độ; dùng làm nền cho slide bảo vệ.
- **Gate M6:** dựng mới và demo theo tài liệu, kiểm claim, số liệu, khả năng tái lập. Trong giai đoạn tự bắt kịp, Bách quyết ai đóng vai hội đồng.
- **Chờ Bách đồng ý rõ:** tag `v1.0`, tag `final-results-v1`.
- **Chờ Bách làm:** Gate R điều kiện 5.

---

## Tóm tắt

- Mốc phát hành gom code, image, lockfile, công cụ, file ngoài Git và kết quả vào một tài liệu có 10 lệnh kiểm; sau mốc không đổi code, nếu phải đổi thì Bách quyết và ghi changelog.
- Runbook có ba mức từ kiểm số tới chạy lại phân tích; mức 1 và 2 đã chạy được trên clone sạch, nhưng cùng máy với campaign nên không tính cho Gate R hay Gate M6.
- Demo 13 phút trên run C6 chạy trước; phải nói rõ ở C6 các baseline điểm bất thường và mốc hằng cũng đúng. Buổi tập có bấm giờ và video dời sang tuần 23.
- Tài liệu hệ thống hợp nhất là nguồn cho chương thiết kế: bảng phiên bản canonical, 18 chỗ tài liệu khác code.
- Báo cáo đã có đề cương, danh mục bảng và hình, 58 trích dẫn, 73 macro số liệu; lệnh `check` chặn số lệch gói và số gõ tay. Các chương viết khi có mẫu.

## Câu hỏi tự kiểm tra

1. Vì sao không viết một manifest máy đọc mới cho mốc phát hành?
   <details><summary>Đáp án</summary>Code và config đã được <code>freeze.mjs check</code> giữ từ <code>599f9a0</code>, file ngoài Git của campaign có sha256 trong freeze manifest, kết quả có <code>freeze_results.py check</code>. Một manifest mới sẽ là nguồn sự thật thứ ba có thể lệch với hai cái kia. Tài liệu chỉ gom lại, thêm phần chưa ai ghi, và đưa lệnh kiểm cho từng phần.</details>

2. Runbook mức 2 đã chạy đạt trên clone sạch. Gate R điều kiện 5 đã đóng chưa?
   <details><summary>Đáp án</summary>Chưa. Điều kiện 5 kiểm chính Bách tự dựng được stack và giải thích được W1–W7. Lần thử là của agent, lại cùng máy với campaign. Nó chỉ chứng minh runbook chạy được theo đúng các bước viết.</details>

3. Vì sao demo không chạy trọn một run trước hội đồng?
   <details><summary>Đáp án</summary>Workload dài 48 phút, cả vòng runner khoảng 62–65 phút. Run được chạy trong 24 giờ trước buổi demo (các kho dữ liệu giữ 24 giờ). Trước hội đồng chỉ chạy lại phần phân tích một lệnh (khoảng 65 giây), phần này không đọc đáp án, rồi đối chiếu với ground truth.</details>

4. Hội đồng hỏi: "Ở C6, engine đúng 4/4. Vậy engine tốt hơn SimpleRCA và BARO ở C6?" Trả lời thế nào?
   <details><summary>Đáp án</summary>Ở C6, SimpleRCA và BARO trượt cả 4 run, còn mốc xếp hạng hằng và bốn baseline điểm bất thường cũng đúng 4/4. Kết quả đăng ký của E2 được tính trên cả 16 run: đạt so với SimpleRCA và BARO; không đủ bằng chứng để kết luận khác biệt so với ngưỡng tĩnh và Max anomaly. C6 trong demo cho thấy chuỗi evidence của engine, không dùng để phân biệt engine với các phương pháp đó.</details>

5. Khi viết chương kết quả, muốn ghi độ trễ phát hiện trung vị. Viết thế nào?
   <details><summary>Đáp án</summary>Viết macro (ví dụ <code>\EOneDelayMedian</code>), không gõ số. Nếu cần số chưa có macro thì thêm một dòng vào bảng mục 5 của đề cương (file trong gói, trường JSON, công thức), chạy <code>thesis_sources.py build</code>, rồi <code>check</code>. Gõ tay số đó vào <code>.tex</code> sẽ làm <code>check</code> báo lỗi.</details>

6. Sau này phát hiện lỗi chính tả trong một bảng của gói. Báo cáo LaTeX bị ảnh hưởng thế nào?
   <details><summary>Đáp án</summary>Sửa bảng là đổi gói, phải ra <code>final-results-v2</code> kèm changelog. Công cụ chọn manifest có số phiên bản cao nhất, nên <code>build</code> sinh lại <code>numbers.tex</code> với header v2. <code>check</code> sẽ báo lỗi cho tới khi <code>numbers.tex</code> được sinh lại; nếu không số nào đổi thì chỉ header đổi.</details>

7. Muốn sửa `docker-compose/README.md` cho đúng giới hạn RAM của Tempo. Được không?
   <details><summary>Đáp án</summary>Không, trong pha B. README đó nằm ngoài các đường dẫn được phép sau freeze; sửa nó làm <code>freeze.mjs check</code> lỗi. Lệch được ghi ở <code>system-overview-v1</code> mục 9. Ghi chú trong <code>docs/</code> (như file 05 của bộ này) thì sửa được.</details>
