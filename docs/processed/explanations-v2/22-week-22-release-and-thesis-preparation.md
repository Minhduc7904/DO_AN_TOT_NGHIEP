# Tuần 22: mốc phát hành, runbook, demo và chuẩn bị báo cáo LaTeX

> **File này giải thích gì:** tuần 21 đã đóng băng kết quả; tuần 22 đóng băng **hệ thống** đã tạo ra kết quả đó. Sáu task của tuần viết cách để người khác dựng lại hệ thống, soạn kịch bản demo, gom tài liệu thiết kế về một chỗ, và chuẩn bị công cụ để viết báo cáo đồ án không lệch số. Mục 8 nói tuần 23 đã làm tới đâu.
>
> **Nguồn gốc (canonical):**
>
> - [Tổng quan tuần 22](../plan/weekly/week-22_2026-12-27_to_2027-01-02/weekly-overview.md) và 6 card trong cùng thư mục
> - Tài liệu: [`system-release-baseline-v1`](../architecture/system-release-baseline-v1.md), [`reproducibility-runbook-v1`](../guides/reproducibility-runbook-v1.md), [`demo-script-v1`](../guides/demo-script-v1.md), [`system-overview-v1`](../architecture/system-overview-v1.md), [`thesis-outline-v1`](../plan/thesis-outline-v1.md)
> - Thư mục báo cáo: [`docs/thesis/`](../../thesis/README.md) (`references.bib`, `generated/numbers.tex`, `tools/thesis_sources.py`)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái:** số liệu ngày 09/12/2026. Cả 6 task đã merge (PR #160 → #165), tuần 22 đã đóng (PR #166). Task-01 tuần 23, khung báo cáo LaTeX, đã merge cùng ngày (PR #168). Còn mở: các chương báo cáo, slide, buổi tập có bấm giờ và video demo, Gate M6, Gate R điều kiện 5. Soát lại 28/12/2026.

Đọc trước: [`21`](21-week-21-error-analysis-and-freeze.md) mục 5 (gói kết quả `final-results-v1` và luật sau đóng băng).

**Từ dùng trong file này:**

- **Freeze**: commit `599f9a0`, nơi code và config được niêm phong trước khi chạy 22 run test (file [`17`](17-week-19-freeze-and-preregistration.md) mục 5).
- **Pha B**: luật áp dụng sau khi chạy test. Chỉ được đổi `docs/`, `ledger.jsonl`, `dataset-v1.json`, `final-test-v1/` và `specs/dataset-v1/replacements/`. Lệnh `freeze.mjs check` báo lỗi nếu thứ gì khác bị đổi.
- **sha256 / digest**: dấu vân tay của một file hoặc một image Docker. Đổi một byte là dấu vân tay khác (file [`02`](02-basic-concepts.md) mục 8.10).
- **Lockfile**: file ghi đúng phiên bản của mọi thư viện đã cài.
- **Clone sạch**: tải repo về một thư mục mới, không dùng lại gì có sẵn.

---

## 0. Đọc nhanh trong một phút

Tuần 21 niêm phong **bảng điểm**. Tuần 22 niêm phong **cái máy đã chấm điểm**, viết **sách hướng dẫn** để dựng lại máy đó, soạn **kịch bản** trình diễn, và chuẩn bị công cụ viết báo cáo.

- **Mốc phát hành (task-01).** Một tài liệu ghi đủ những gì tạo nên hệ thống: code, image, thư viện, công cụ, file ngoài Git, kết quả. Có 10 lệnh để kiểm. Sau mốc này không đổi code nữa.
- **Runbook (task-02).** Hướng dẫn tái lập ở ba mức: kiểm số, chạy thử một run, chấm lại toàn bộ. Agent đã làm được mức 1 và 2 từ clone sạch, trên cùng máy.
- **Demo (task-03).** 13 phút với case C6. Run chạy trước; trước hội đồng chỉ chạy lại phần phân tích, khoảng 65 giây. Buổi tập có bấm giờ và video chưa làm.
- **Tài liệu hệ thống (task-04).** Một tài liệu thay cho nhiều bản thiết kế rải rác, kèm danh sách 18 chỗ tài liệu cũ khác code.
- **Chuẩn bị báo cáo (task-05, 06).** Đề cương, danh mục 50 bảng và hình, 58 trích dẫn, và 73 con số sinh tự động từ gói kết quả. Lệnh `check` báo lỗi nếu số trong báo cáo lệch gói hoặc bị gõ tay.

## 1. Task-01: mốc phát hành hệ thống (PR #160)

**Vấn đề.** Muốn người khác dựng lại đúng hệ thống đã chạy test thì đưa code thôi chưa đủ. Họ còn cần biết image nào, thư viện phiên bản nào, công cụ phiên bản nào, và những file không nằm trong Git (log Moodle, kế hoạch phát tải, model Isolation Forest) lấy lại ở đâu.

**Cách làm.** Phần lớn đã được giữ từ tuần 19 và 21. Vì vậy nhóm không tạo thêm một danh mục máy đọc mới: ba danh mục song song thì sớm muộn cũng lệch nhau. Task-01 viết [một tài liệu](../architecture/system-release-baseline-v1.md) gom các phần đã giữ, thêm phần chưa ai ghi, và đưa **10 lệnh kiểm**:

| Phần | Giữ bằng gì |
| --- | --- |
| Code, config | `freeze.mjs check` (pha B), `git diff` lọc theo năm đường dẫn được phép |
| Image | Tag trong Compose, Dockerfile, script; digest đo ngày 08/12. 7 image nền còn có digest lúc campaign trong `runner.log` và trùng digest đo lại |
| Lockfile | sha256 của `pnpm-lock.yaml`, `uv.lock` |
| Công cụ | Node, pnpm, uv ghim trong repo; Python và uv có bản ghi lúc campaign |
| File ngoài Git | sha256 và cách lấy lại; file phiên và 5 kế hoạch phiên sinh lại được, trùng sha256 |
| Kết quả | `freeze_results.py check` (gói `final-results-v1`) |

**Luật sau mốc.** Không đổi code, Compose, Dockerfile, config, lockfile, `.github/`. Nếu buộc phải sửa, ví dụ dựng từ clone sạch bị lỗi chặn, thì Bách quyết và ghi vào nhật ký phát hành. Kết quả test vẫn gắn với `599f9a0`. Từ lúc đó `freeze.mjs check` trên bản mới nhất sẽ luôn báo lỗi, nên tài liệu có sẵn cách kiểm thay thế. Tuần 22 không có thay đổi nào như vậy.

**Giới hạn phát hiện thêm** (ghi vào báo cáo, không ra gói v2):

- 26/51 script phân tích thêm sau freeze trong `final-test-v1/` không có sha256 ở đâu; chỉ lịch sử Git giữ chúng. Kết quả do chúng sinh ra thì đã có sha256 trong gói, nên số liệu không bị ảnh hưởng.
- Image ghim bằng tag, không phải digest; tag có thể bị đẩy lại. Không sửa Compose để ghim digest vì đó là đổi code sau freeze.
- Phiên bản Docker, Compose và Node của máy lúc campaign không được ghi lại.

## 2. Task-02: runbook tái lập ba mức (PR #161)

**Vì sao ba mức.** Người đọc báo cáo có thể chỉ muốn kiểm số (nhẹ), hoặc muốn tự chạy hệ thống (nặng), hoặc muốn chấm lại toàn bộ final test (rất nặng, cần dữ liệu riêng). Gộp làm một thì người muốn kiểm nhẹ cũng phải dựng Docker.

| Mức | Làm gì | Cần gì | Agent đã thử |
| --- | --- | --- | --- |
| 1 | Kiểm gói kết quả và bảng | Git, Python 3.12; không cần Docker | Đạt trên clone sạch |
| 2 | Dựng hệ thống, chạy một run pilot tới RCA | Docker, file ngoài Git, khoảng 8 GB RAM trống | Đạt trên clone sạch, khoảng 1 giờ 40 phút |
| 3 | Chấm lại toàn bộ 22 run test | Dữ liệu thô và model, chỉ có trên máy Bách | Chưa thử, chỉ mô tả |

- **Mức 1**: 1.321 file của gói khớp sha256, 0 lỗi; các lệnh kiểm bảng đều đạt. Bảng thời gian chạy cần thư mục ngoài Git nên để riêng.
- **Mức 2**: build 16 image mất 14 phút, runner 65 phút, phân tích 18 phút. Với một run C2, hệ thống mở đúng một sự cố và engine xếp `course` hạng 1, trùng đáp án. Runner từ chối chạy khi máy còn dưới 4 GB RAM.
- **Mức 3**: cần dữ liệu thô của 23 run test (608 MB) và 10 run train, validation (khoảng 270 MB), model Isolation Forest, và 1,3 GB chỗ làm việc.

**Run thử phải là run pilot.** Nếu lỡ tạo một run tên bắt đầu bằng `test-` trên commit khác bản niêm phong, kiểm niêm phong sẽ báo lỗi, vì trông như có người chạy lại bài thi. Runbook có bước chặn việc này.

**Chạy thử giúp sửa ba lỗi của runbook:** `systemd-run` không tìm thấy `node` nếu không truyền `PATH`; bản đầu lấy nhầm mã run; đường dẫn trong lệnh kiểm bảng phải là tuyệt đối.

**Không tính là Gate.** Lần thử của agent chạy cùng máy với campaign, nên không thay được Gate R điều kiện 5 (chính Bách tự dựng và giải thích được các luồng) hay Gate M6 (dựng mới trước người kiểm). Cũng chưa ai thử trên một máy khác.

## 3. Task-03: kịch bản demo (PR #162)

**Vấn đề.** Một run cần 48 phút phát tải (khởi động, bật lỗi ở phút 18, phục hồi), cả vòng khoảng 62–65 phút. Không thể chạy trọn trước hội đồng.

**Cách chia.** Trong 24 giờ trước buổi demo chạy hai run (C2 để dự phòng, rồi C6) và giữ hệ thống bật. Trước hội đồng, 13 phút:

| Bước | Thấy gì |
| --- | --- |
| B1 stack | 23 container `healthy`, tải trên Grafana trước lỗi |
| B2 lỗi | `identity` bị đóng băng 5 phút: đăng nhập lỗi ngay; khi token dịch vụ hết hạn (60 giây) thì mọi đường qua `gateway` lỗi |
| B3 phân tích | Một lệnh, 65 giây: dữ liệu → phát hiện → sự cố → xếp hạng của engine và 7 phương pháp so sánh. Không đọc đáp án |
| B4 evidence | `identity` hạng 1; evidence từ cả metric (im lặng), trace (span lỗi), log (`dependency.failure`) |
| B5 đáp án | Ground truth sinh từ nhật ký tiêm lỗi, kiểm lại độc lập trên telemetry thô: `identity` |
| B6 final test | Bảng và hình E2 của gói, đọc đúng câu chữ đã đăng ký |

**Vì sao chọn C6, và phải nói thẳng điều gì.** C6 lan rõ ra nhiều nơi, bằng chứng có đủ cả ba loại dữ liệu, và đã có case study riêng. Nhưng ở C6, bốn baseline điểm bất thường và cả danh sách xếp hạng cố định cũng đúng 4/4. Vì vậy demo C6 chỉ cho thấy **chuỗi bằng chứng** của engine, không chứng minh engine hơn các phương pháp đó. Case duy nhất engine khác bốn baseline ấy là C3, và ở C3 `base-manual-auto` cũng đúng 4/4 nhờ cùng luật quy về chủ sở hữu ([`21`](21-week-21-error-analysis-and-freeze.md) mục 2.1). Kịch bản có sẵn câu trả lời cho các câu hỏi này.

**Đã chạy thử tới đâu.** Mọi lệnh đã được chạy theo thứ tự trên clone sạch với một run C6, kể cả phương án dự phòng. Engine xếp `identity` hạng 1, độ trễ phát hiện 73,7 giây. Đây là run pilot, không trộn với số của test.

**Chưa làm:** buổi tập có bấm giờ với lời nói và thao tác Grafana, video dự phòng, và quy trình chạy liền hai run. Ngày 08/12/2026 Bách quyết dời các việc này sang tuần 23.

**Một lỗi nhỏ của script:** `demo_analyze.sh --export` tìm `k6-summary.json` sai chỗ. Code đã niêm phong nên không sửa; kịch bản không dùng cờ này.

## 4. Task-04: tài liệu hệ thống hợp nhất (PR #163)

**Vấn đề.** Thiết kế nằm ở nhiều tài liệu, nhiều phiên bản (`-v1`, `-v2`, ADR), một số đã cũ. Viết chương thiết kế từ đó dễ trích nhầm bản cũ.

**Sản phẩm.** [`system-overview-v1`](../architecture/system-overview-v1.md), 9 mục, đi từ luồng dữ liệu, hệ thống LMS, quan sát, tải, lỗi và đáp án, tới pipeline phân tích và thực nghiệm. Hai phần dùng nhiều nhất khi viết báo cáo:

- **bảng phiên bản**: 13 chủ đề, mỗi chủ đề ghi bản tài liệu nào là bản đang dùng;
- **18 chỗ tài liệu cũ khác code**.

Nguyên tắc: khi khác nhau thì code đúng. Tài liệu có 273 link tới code, config và tài liệu gốc.

**Review hai vòng**, đều đã sửa:

- vòng 1 đối chiếu 51 khẳng định với code, tìm ra một câu sai: `REVOKE` không áp cho cả 6 DB như tài liệu ghi; `identity_db` không có;
- vòng 2 kiểm các câu viết lại, tìm ra một câu mới sai: không phải mọi runtime đều tải JWKS; chỉ `gateway` và 5 service API.

Một lệch không sửa được: `docker-compose/README.md` ghi Tempo 512 MiB, compose là 1536 MiB. README đó nằm ngoài `docs/`, không được sửa sau freeze. Các file [`05`](05-observability.md), [`06`](06-stack-and-workflows-guide.md), [`08`](08-ai-rca-design.md) của bộ này có cùng lỗi và đã sửa khi đóng tuần 22.

## 5. Task-05: đề cương, danh mục bảng, hình và trích dẫn (PR #164)

**Bối cảnh.** Báo cáo viết bằng LaTeX, viết từ đầu. Mẫu của trường Bách sẽ đưa sau. Task-05 làm phần không phụ thuộc mẫu. Ban đầu các chương cũng định chờ mẫu; ngày 09/12/2026 Bách đổi quyết định: viết thân chương trước bằng LaTeX trung tính, ghép mẫu sau (mục 8).

- **[Đề cương](../plan/thesis-outline-v1.md):** mở đầu, 6 chương (cơ sở lý thuyết; phân tích và thiết kế; phương pháp phát hiện và RCA; thực nghiệm; kết quả và thảo luận; kết luận), phụ lục. Mỗi mục ghi nguồn trong repo.
- **Chương kết quả viết theo từng RQ, mỗi RQ ba tầng:** kết quả *đăng ký* (chỉ dùng "đạt" hoặc "không đủ bằng chứng để kết luận khác biệt"), phần *mô tả* (kể số theo case), và *cơ chế* (finding khám phá, ghi mức bằng chứng). Mỗi RQ kèm mã giới hạn và sai lệch liên quan.
- **Danh mục bảng và hình:** 50 file trong gói (41 bảng, 9 hình); 7 mục còn thiếu (sơ đồ kiến trúc, luồng dữ liệu, bảng tham số…) kèm cách có, không cái nào cần tính số mới.
- **Trích dẫn:** [`references.bib`](../../thesis/references.bib) 58 mục, sinh từ metadata chính thức (Crossref, DataCite, arXiv); phủ 44/44 khóa của literature-matrix; 6 mục còn nhãn `chưa kiểm` kèm lý do.
- **`docs/thesis/`** là thư mục mới, đăng ký trong `naming-rules`. Nó nằm dưới `docs/` nên pha B cho phép. Không đặt trong `final-test-v1/`, vì thêm thư mục ở đó là đổi gói kết quả.

**Một chỗ trích dễ sai:** findings mục 3, đoạn RQ1 ghi "F2, F4". F2 đúng, còn F4 phải là F6 theo nội dung. Findings thuộc gói nên không sửa; khi viết báo cáo thì trích F6.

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

- Một **macro** là một tên gọi tắt; khi biên dịch, LaTeX thay tên bằng con số. Có 73 macro, định dạng bằng chính hàm của gói nên số trong văn bản viết giống trong bảng.
- Đầu file `numbers.tex` ghi nó sinh từ gói nào và sha256 của gói đó.

**Lệnh `check`** chỉ đọc, không sửa gì, và báo lỗi khi có một trong các chuyện sau:

1. `numbers.tex` bị sửa tay, hoặc gói đã đổi mà chưa sinh lại;
2. gói kết quả bị sửa;
3. có **số gõ tay** trong file `.tex` (trừ định danh như `RQ1`, `Top-1`, năm, và các trường hợp được duyệt kèm lý do);
4. có người định nghĩa lại macro;
5. danh mục trích dẫn sai cú pháp hoặc thiếu khóa;
6. bảng hoặc hình trong danh mục không có trong gói;
7. (thêm ở tuần 23) bảng LaTeX lệch với bảng của gói;
8. (thêm ở tuần 23) hình lệch với hình của gói.

**Bằng chứng:** 82 test ở tuần 22, tăng lên 120 khi thêm bước 7, 8. Review hai vòng; lỗi lớn nhất tìm được là số viết dính sau macro (`\A/16`) không bị bắt, đã sửa.

**Giới hạn còn lại:** số kèm đơn vị độ dài trong văn xuôi (`16mm`) vẫn lọt; CI không chạy test này vì `.github/` không được sửa sau niêm phong, nên phải chạy tay.

## 7. Khác gì so với kế hoạch

| Kế hoạch (plan v0.4, tuần 22) | Thực tế | Vì sao |
| --- | --- | --- |
| Viết chương phương pháp, thực nghiệm, kết quả, giới hạn | **Dời sang tuần 23**; tuần này làm đề cương, danh mục, trích dẫn, công cụ số liệu | Ban đầu chờ mẫu của trường (08/12); ngày 09/12 đổi sang viết trước, ghép mẫu sau |
| Freeze figures và tables | Đã làm ở tuần 21 (gói `final-results-v1`); tuần này lập danh mục trỏ về gói | — |
| Demo script **và recording** | Kịch bản xong, đã chạy thử phần lệnh; video và buổi tập có bấm giờ dời sang tuần 23 | Bách quyết ngày 08/12/2026 |
| Clean-machine setup | Runbook mức 2 trên clone sạch, **cùng máy** với campaign | Chưa kiểm trên máy khác. Gate M6 (tuần 23) mới là dựng mới trước người kiểm |
| Freeze code và config | Đã giữ từ tuần 19; tuần này chỉ viết tài liệu và gom lệnh kiểm | Tránh thêm một danh mục thứ ba có thể lệch |

## 8. Sang tuần 23

**Ba quyết định của Bách ngày 09/12/2026:**

1. **Viết báo cáo ngay**, không chờ mẫu. Thân chương viết bằng LaTeX trung tính; khi có mẫu của trường thì chỉ thay một file (`template.tex`). Máy đã cài TeX Live nên biên dịch được tại chỗ.
2. **Slide bảo vệ làm bằng PowerPoint.**
3. **Phạm vi dừng ở MVP.** Không làm phần mở rộng nào, kể cả E6 (thử engine trên bộ RCAEval); chúng vào mục hướng phát triển.

**Đã xong: task-01, khung báo cáo** (PR #168, `1385e19`). `docs/thesis/` có đủ khung mở đầu, sáu chương, phụ lục, tóm tắt. Công cụ sinh 61 bảng LaTeX từ 41 bảng của gói, và chuyển 9 hình sang PDF. Bản khung biên dịch được 18 trang; bản danh mục mọi bảng và hình được 95 trang. Các chương mới có khung, **chưa có nội dung**.

**Còn lại của tuần 23** (theo [tổng quan tuần 23](../plan/weekly/week-23_2027-01-03_to_2027-01-09/weekly-overview.md)):

| Task | Việc |
| --- | --- |
| 02–05 | Viết mở đầu và sáu chương |
| 06 | Review và hoàn thiện báo cáo |
| 07 | Slide và bộ câu hỏi, trả lời |
| 08 | Tập demo có bấm giờ, thử quy trình hai run, quay video dự phòng |
| 09 | Gate M6 (dựng mới và demo theo tài liệu, kiểm số và khả năng tái lập), bản `v1.0` |
| 10 | Phụ lục và tóm tắt |

Tuần 24 để dự phòng.

**Chờ Bách:** đồng ý rõ trước khi tạo tag `v1.0` và `final-results-v1`; tự dựng hệ thống cho Gate R điều kiện 5; mẫu LaTeX của trường.

---

## Tóm tắt

- Mốc phát hành gom mọi thứ tạo nên hệ thống vào một tài liệu có 10 lệnh kiểm. Sau mốc không đổi code; buộc phải đổi thì Bách quyết và ghi lại.
- Runbook có ba mức. Mức 1 và 2 đã chạy được từ clone sạch, nhưng cùng máy với campaign nên không tính cho Gate R hay Gate M6.
- Demo 13 phút trên một run C6 chạy trước. Phải nói rõ ở C6 các baseline điểm bất thường và mốc hằng cũng đúng.
- Tài liệu hệ thống hợp nhất là nguồn cho chương thiết kế.
- Báo cáo có đề cương, danh mục bảng và hình, trích dẫn, số sinh tự động và lệnh `check`. Khung LaTeX đã xong ở tuần 23; các chương chưa viết.

## Câu hỏi tự kiểm tra

1. Vì sao không viết một manifest máy đọc mới cho mốc phát hành?
   <details><summary>Đáp án</summary>Code và config đã được <code>freeze.mjs check</code> giữ từ <code>599f9a0</code>, file ngoài Git của campaign có sha256 trong freeze manifest, kết quả có <code>freeze_results.py check</code>. Một manifest mới sẽ là nguồn sự thật thứ ba có thể lệch với hai cái kia. Tài liệu chỉ gom lại, thêm phần chưa ai ghi, và đưa lệnh kiểm cho từng phần.</details>

2. Runbook mức 2 đã chạy đạt trên clone sạch. Gate R điều kiện 5 đã đóng chưa?
   <details><summary>Đáp án</summary>Chưa. Điều kiện 5 kiểm chính Bách tự dựng được stack và giải thích được W1–W7. Lần thử là của agent, lại cùng máy với campaign. Nó chỉ chứng minh runbook chạy được theo đúng các bước viết.</details>

3. Vì sao demo không chạy trọn một run trước hội đồng?
   <details><summary>Đáp án</summary>Workload dài 48 phút, cả vòng runner khoảng 62–65 phút. Run được chạy trong 24 giờ trước buổi demo (các kho dữ liệu giữ 24 giờ). Trước hội đồng chỉ chạy lại phần phân tích một lệnh (khoảng 65 giây), phần này không đọc đáp án, rồi đối chiếu với ground truth.</details>

4. Hội đồng hỏi: "Ở C6, engine đúng 4/4 còn SimpleRCA và BARO sai cả. Vậy demo này chứng minh engine hơn rồi?" Trả lời thế nào?
   <details><summary>Đáp án</summary>Ở C6, SimpleRCA và BARO trượt cả 4 run, còn mốc xếp hạng hằng và bốn baseline điểm bất thường cũng đúng 4/4. Kết quả đăng ký của E2 được tính trên cả 16 run: đạt so với SimpleRCA và BARO; không đủ bằng chứng để kết luận khác biệt so với ngưỡng tĩnh và Max anomaly. C6 trong demo cho thấy chuỗi evidence của engine, không dùng để phân biệt engine với các phương pháp đó.</details>

5. Khi viết chương kết quả, muốn ghi độ trễ phát hiện trung vị. Viết thế nào?
   <details><summary>Đáp án</summary>Viết macro (ví dụ <code>\EOneDelayMedian</code>), không gõ số. Nếu cần số chưa có macro thì thêm một dòng vào bảng mục 5 của đề cương (file trong gói, trường JSON, công thức), chạy <code>thesis_sources.py build</code>, rồi <code>check</code>. Gõ tay số đó vào <code>.tex</code> sẽ làm <code>check</code> báo lỗi.</details>

6. Sau này phát hiện lỗi chính tả trong một bảng của gói. Báo cáo LaTeX bị ảnh hưởng thế nào?
   <details><summary>Đáp án</summary>Sửa bảng là đổi gói, phải ra <code>final-results-v2</code> kèm changelog. Công cụ chọn manifest có số phiên bản cao nhất, nên <code>build</code> sinh lại <code>numbers.tex</code> với header v2. <code>check</code> sẽ báo lỗi cho tới khi <code>numbers.tex</code> được sinh lại; nếu không số nào đổi thì chỉ header đổi.</details>

7. Muốn sửa `docker-compose/README.md` cho đúng giới hạn RAM của Tempo. Được không?
   <details><summary>Đáp án</summary>Không, trong pha B. README đó nằm ngoài các đường dẫn được phép sau freeze; sửa nó làm <code>freeze.mjs check</code> lỗi. Lệch được ghi ở <code>system-overview-v1</code> mục 9. Ghi chú trong <code>docs/</code> (như file 05 của bộ này) thì sửa được.</details>

8. Hội đồng hỏi: "Người khác có tái lập được kết quả của em không?"
   <details><summary>Đáp án</summary>Tùy mức. Kiểm số và bảng thì được, chỉ cần Git và Python. Dựng hệ thống và chạy một run mới thì được theo runbook, đã thử từ clone sạch nhưng mới trên một máy. Chấm lại đúng 22 run test thì cần dữ liệu thô, hiện chỉ có trên máy Bách. Chạy một campaign mới sẽ không cho đúng từng con số cũ, vì đo trên máy khác và thời điểm khác; cái tái lập được là quy trình.</details>

9. Vì sao demo dùng một run chạy trước? Có phải giấu kết quả không?
   <details><summary>Đáp án</summary>Một run cần hơn một giờ. Phần chạy trước chỉ là phát tải và thu dữ liệu. Phần phân tích chạy lại ngay trước hội đồng trên dữ liệu đó và không đọc đáp án; đáp án chỉ mở ở bước sau để đối chiếu.</details>
