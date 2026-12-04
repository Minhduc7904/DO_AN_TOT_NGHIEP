# Tuần 19 (phần cuối): chạy 22 run thi thật, chạy thủ tục chấm và soát

> **File này giải thích gì:** hai task cuối của tuần 19. Task-05 chạy campaign test 22 run trên đúng commit đã niêm phong. Task-06 chạy thủ tục phân tích đã đăng ký trước trên 22 run đó và soát ground truth, chất lượng, lộ đề, độ thực của tải. File **không** nói kết quả E1–E5: artifact chấm đã sinh nhưng việc đọc và viết bảng là của tuần 20. Phần đầu tuần 19 (task-01 → 04, 07) ở [`17`](17-week-19-freeze-and-preregistration.md).
>
> **Nguồn gốc (canonical):**
>
> - Card [`task-05_run-test-campaign`](../plan/weekly/week-19_2026-12-06_to_2026-12-12/task-05_run-test-campaign.md), [`task-06_analyze-test-runs-and-sanity-check`](../plan/weekly/week-19_2026-12-06_to_2026-12-12/task-06_analyze-test-runs-and-sanity-check.md), [tổng quan tuần 19](../plan/weekly/week-19_2026-12-06_to_2026-12-12/weekly-overview.md)
> - [`../architecture/dataset-v1.md`](../architecture/dataset-v1.md) mục 6 (kết quả campaign), [`../architecture/final-test-sanity-check-v1.md`](../architecture/final-test-sanity-check-v1.md) (sanity check), [`../architecture/final-test-preregistration-v1.md`](../architecture/final-test-preregistration-v1.md) mục 1.3, 4, 5
> - Bằng chứng: [`../../../aiops-platform/training/evaluations/final-test-v1/`](../../../aiops-platform/training/evaluations/final-test-v1/README.md) (`campaign/`, `sanity/`, `analysis/`, `e1/`, `rca/`, `compare/`, `pipeline/`)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** 04/12/2026. Task-05 merge PR #141 (`f836721`), task-06 merge PR #142 (`156a330`). Tuần 19 xong phần task.

Đọc trước: [`17`](17-week-19-freeze-and-preregistration.md) mục 3 (bộ đề `dataset-v1`, export trace v2), mục 4 (runner tự kiểm trace), mục 5 (freeze, đăng ký trước, `final-analysis.sh`).

---

## 0. Đọc nhanh trong một phút

Đến cuối task-04, đề thi và barem đã niêm phong (`frozen_at` = merge `599f9a0`). Hai task cuối là "cho thi" và "thu bài":

1. **Task-05: thi.** 22 run test chạy tuần tự trên đúng commit niêm phong, mất khoảng 29 giờ máy (02/12 11:42Z → 03/12 16:54Z).
   - **22/22 slot có run được nhận**, cả 22 giữ đủ trace. Gate M3 (đối chiếu đáp án bằng script độc lập) đạt 16/16 run lỗi.
   - Có hai sự cố: export trace đầu tiên lỗi ở 5 run cao điểm (runner tự export lại, đạt), và một run bị ngắt (đã chạy thay theo luật 8.6).
2. **Task-06: thu bài và soát.** Chạy `final-analysis.sh` đúng như đăng ký: 118 lần `analyze`, 16 run vào tập chấm RCA, sinh đủ artifact E1–E5. Rồi soát:
   - ground truth: đúng;
   - chất lượng: mọi lý do `partial` thuộc loại được nhận;
   - lộ đề: không;
   - độ thực tải: run khỏe đạt v2 6/6.
   - Sự cố: hai tiến trình chồng nhau ở run đầu. Đã chạy lại và chứng minh output không đổi.

```text
freeze 599f9a0 ─► task-05: 22 run (29 giờ máy) ─► task-06: final-analysis.sh + soát ─► tuần 20: đọc artifact, viết bảng E1–E5
  02/12 18:12         02/12 18:42 → 03/12 23:54        04/12                             chưa làm
  (giờ VN)
```

---

## 1. Task-05: chạy 22 run thi thật (PR #141)

**Ý chính:** run test chỉ có giá trị nếu chạy sau mốc niêm phong, trên đúng code đã niêm phong, và không được chạy lại vì kết quả xấu. Mọi run, kể cả run hỏng, nằm trong sổ ledger.

### 1.1. Cách chạy

- Một worktree sạch của commit `599f9a0` (không chạy trên nhánh task-05, vì nhánh đó có commit card và ledger). Mọi run ghi `code.commit` = `599f9a0`, `code.dirty` = false.
- Một script điều phối ngoài repo:
  - trước mỗi đợt, kiểm HEAD và `freeze.mjs check`;
  - mỗi slot chạy runner (`reset` → seed → k6 → bật/tắt lỗi → export → kiểm chất lượng → ground truth);
  - chạy `verify-raw-ground-truth` (Gate M3) ngay sau mỗi run lỗi, vì run sau sẽ reset và xóa dữ liệu.
- Thứ tự: một slot cao điểm chạy đầu (`test-c2-healthy-spike-r5`, xem thống kê export trace trước khi chạy tiếp), ba slot cao điểm còn lại, 12 slot `normal-mixed`, 6 run khỏe.

### 1.2. Kết quả

| Kiểm | Kết quả |
| --- | --- |
| Gate thực thi, ground truth, chất lượng | 22/22 slot đạt (16 `pass`, 6 `partial` với lý do được nhận) |
| Trace (`eligibility.v1`) | 22/22 giữ đủ trace; độ phủ ứng viên 0,991–0,998; không mất trace vì ngân sách |
| Gate M3 | 16/16 run lỗi |
| Tập run RCA chung cho E2–E5 | đủ 16 run lỗi (không phải lùi về 12 như phương án dự phòng của task-03) |
| Tiêu chí khỏe của 6 run khỏe | 6/6 đạt (p95 Gateway 0,067–0,115 giây; phản hồi ngoài mong đợi ≤ 0,11%; CPU service LMS ≤ 15,3% một core). Phần bộ nhớ không chấm được |
| `check-dataset --require-complete`, `freeze.mjs check` | không lỗi |

Lý do `partial`: 4 run C6 có `telemetry_silent:identity` (identity bị pause nên im lặng; nằm trong biên −5 s/+30 s đã định), 2 run có đúng 1 dòng log trùng.

### 1.3. Sự cố 1: export trace đầu tiên lỗi ở 5 run cao điểm

- Ở 5/7 run dùng kế hoạch `healthy-spike`, lần export trace ngay sau run nhận `HTTP 400` từ Tempo ở một lát thời gian rất ngắn (2–13 giây) nằm trong 22 giây cuối cửa sổ. Lúc đó tải đã kết thúc; đây không phải đoạn đỉnh tải.
- Log của Tempo ở run cuối (`test-healthy-healthy-spike-3`; log của bốn run trước đã mất khi stack reset) cho thấy request có `start` = `end` (đầu và cuối lát trùng nhau). Vì sao Tempo làm vậy với lát vừa kết thúc thì chưa kiểm.
- **Bước tự kiểm của runner (task-07) làm đúng việc của nó:** xếp bản đầu vào bậc lỗi, chờ 10 phút, export lại cùng cửa sổ. Cả 5 bản export lại sạch (độ phủ 0,997) và được giữ.
- Không sửa code sau niêm phong. Đề xuất cải tiến export để sau nghiên cứu.

### 1.4. Sự cố 2: một run bị ngắt và luật thay run

- Phiên terminal điều khiển campaign bị đóng, nên run `test-c2-normal-mixed-r4` dừng ở giây 1.015 của tải. Lỗi chưa bật (lịch bật ở giây 1.080), k6 bị dừng đột ngột nên không có tóm tắt và không có ground truth.
- Xử lý theo protocol mục 8.6: chạy run thay **cùng seed, cùng cấu hình**, ghi `replacement_for_run_id`. Run hỏng vẫn nằm trong ledger và được ghi trong `replaced_run_ids` của slot.
- Các run khác không bị ảnh hưởng, vì mỗi run reset stack và seed lại dữ liệu. Từ run thay trở đi, script chạy tách khỏi phiên terminal.

### 1.5. Image của stack

Runner build lại stack mỗi run. Image ID đổi giữa các run, nhưng ngày tạo và kích thước giống hệt, phù hợp với việc mọi layer lấy từ build cache. Image kéo từ registry giữ nguyên ID.

---

## 2. Task-06: chạy thủ tục chấm và soát (PR #142)

**Ý chính:** tuần 20 không được viết code chấm mới và không được chọn gì trên test. Task-06 chạy đúng thủ tục đã niêm phong, rồi soát xem dữ liệu và pipeline có vấn đề gì không, trước khi ai đọc kết quả.

### 2.1. Thủ tục

Trên checkout `599f9a0`, sau khi chép `dataset-v1.json` (đã gắn `run_id`) của `main` vào:

1. `final-analysis.sh prepare` cho 22 run. Mỗi run chạy pipeline với mọi baseline; run lỗi thêm 6 biến thể suy giảm (E3), 4 cấu hình ablation và engine trên incident robust z (E5).
2. `rca-runs`: tập run RCA = **16 run lỗi**, không slot nào bị loại.
3. `evaluate --final-test`: E1 (4 detector × 22 run), RCA (7 điều kiện × 8 phương pháp và 5 artifact E5, mỗi artifact 16 run), các phép so, chi phí E4.

Mọi artifact ghi `final_test` = true và lineage `599f9a0`, code sạch. Chạy lại 8 lệnh so sánh cho đúng output cũ.

**Hai chỗ khác card**, cả hai đều làm theo bản đăng ký:

- **Phạm vi:** card ghi "không chạy E3/E5", nhưng script đã niêm phong chạy E1–E5 trong một khối; muốn tách thì phải sửa script sau niêm phong. Vì vậy chạy trọn. Cùng code, cùng cấu hình, seed cố định thì chạy bây giờ hay ở tuần 20 cho cùng output.
- **Thư mục kết quả:** card ghi `test-v1/`, còn output đặt ở `final-test-v1/`, đường dẫn mà bản đăng ký chỉ định và kiểm freeze cho phép ghi.

### 2.2. Sự cố: hai tiến trình chồng nhau ở run đầu

- Lần chạy đầu bằng `setsid nohup` bị tưởng là đã chết (lệnh chờ theo dõi nhầm PID), nên run đầu được chạy tay thêm một lần. Thực ra hai tiến trình đã chạy song song: tiến trình đầu sinh 6 biến thể E3, tiến trình chạy tay dùng chúng. Sau đó tiến trình đầu bị chặn ở bước ghi (thư mục đã tồn tại) và thoát với lỗi.
- **Cách chứng minh output không hỏng:** cất toàn bộ output của run đó, chạy lại run đó bằng một tiến trình duy nhất, rồi chấm lại toàn bộ.
- **So với bản cũ:**
  - 6 biến thể E3 sinh lại trùng: file dữ liệu trùng từng byte, manifest chỉ khác mốc thời gian;
  - incident, xếp hạng, điểm chấm, khoảng tin cậy, p đều trùng;
  - chỉ khác số đo thời gian, bộ nhớ và sha256/ID suy từ manifest có mốc thời gian.
- Bản giữ là bản chạy lại; bảng so sánh lưu ở `analysis/rerun-run1-compare.json`.
- **Ghi thật:** khi điều tra đã mở một log có in hạng 1 của các phương pháp cho một run. Không có gì được chọn theo đó, vì code và cấu hình đã khóa.
- Bài học vận hành: chạy việc dài bằng `systemd-run --user` (tách hẳn khỏi phiên), và chỉ chạy tiếp khi chắc tiến trình cũ đã dừng.

### 2.3. Soát ground truth, chất lượng, lộ đề

`sanity_check.py` đọc output và in kết quả từng mục; có mục không đạt thì thoát 1.

| Mục | Kết quả |
| --- | --- |
| Ground truth | 16 run lỗi `valid`, case khớp slot, Gate M3 đạt; 6 run khỏe không có trường lỗi nào |
| Chất lượng | 22/22 eligible, giữ đủ trace; lý do `partial` thuộc bảng F; bước `quality` chạy lại cho đúng kết quả của runner |
| Pipeline | 118/118 `analyze` hoàn tất; mọi manifest có đúng 6 file cấu hình, sha256 khớp freeze manifest |
| Lộ đề: pipeline không đọc đáp án | 21/21 test trên code niêm phong (chỉ phần chấm điểm và module ground truth được đọc đáp án) |
| Lộ đề: feature và baseline | `check-leakage` trên 32 run không lỗi; baseline z và Isolation Forest chỉ fit trên 4 run train |
| Lộ đề: chọn cấu hình sau niêm phong | không (sha256 khớp, `freeze.mjs check` không lỗi) |
| Lộ đề: ngày log Moodle | train, validation, test dùng các ngày rời nhau, không ngày nào thuộc phần giữ kín (60–90); 32 run dùng đúng kế hoạch của tập mình. Nhưng một số ngày test trùng kế hoạch đã dùng trước đó (mục 2.5) |
| Khung artifact | 4 E1, 69 RCA, 9 file so sánh; đủ run, đúng commit |

Một giới hạn được ghi thẳng: thủ tục chép `ground-truth.json` vào thư mục run làm việc, ngay cạnh telemetry. Vì vậy bằng chứng "pipeline không đọc đáp án" là các test trên code, không phải việc soi thư mục output.

### 2.4. Độ thực của tải trên 22 run test

Chấm traffic học viên theo bản đăng ký mục 4 (không chọn run để báo, không đổi ngưỡng):

| Nhóm | V1 (đạt cả 7 ngưỡng cứng) | V2 (so với dao động của log thật) |
| --- | ---: | ---: |
| 6 run khỏe | 0/6 | **6/6** |
| 16 run lỗi | 0/16 | 15/16 |
| Tổng | 0/22 | **21/22** |

- V1 0/22 là điều đã biết trước: ngưỡng cứng của v1 chặt hơn cả dao động của log thật (0/10 ở train/validation).
- Run khỏe đạt v2 6/6, kể cả hai kế hoạch `normal-mixed` mới.
- **Lỗi làm đổi hành vi phiên**, nên điểm của run lỗi phản ánh cả tác động của lỗi:
  - `test-c2-healthy-spike-r5` trượt v2: 1.734/3.747 phiên học viên (46%) dừng vì gặp quá nhiều lỗi, do C2 làm cạn pool `course` đúng lúc cao điểm;
  - mỗi run C6 `normal-mixed` có khoảng 310/1.150 phiên học viên đăng nhập lỗi (identity bị pause); các phiên này không có thao tác nên rơi khỏi tập quan sát. Cả 4 run C6 vẫn đạt v2.
- Độ thực không phải gate: run trượt vẫn thuộc dataset.

### 2.5. Giới hạn phát hiện sau khi có output: ngày log trùng dữ liệu đã dùng

Phát hiện khi viết bộ giải thích này (README mục 35) và review sau đó, ghi vào [sanity check](../architecture/final-test-sanity-check-v1.md) mục 6 ngày 04/12 (sau khi merge PR #142, trước khi ai đọc kết quả E1–E5).

- Ba tập dùng các ngày log rời nhau, nhưng luật chia ngày **không loại** các ngày đã dùng trước khi chia. Kế hoạch mặc định cũ của runner là `moodle-<profile>-k4-v1`.
  - Kế hoạch `normal-mixed` test nhóm 1 (ngày 30, 43, 35, 28) trùng ngày 30, 43 với `moodle-normal-mixed-k4-v1`. Kế hoạch này đã chấm độ thực ở `r2`, và là nền tải của run pilot (nơi engine được phát triển, có run chạy thử E3) và demo M4.
  - Kế hoạch spike test (ngày 40, 32, 45, 37) trùng ngày 40 với `moodle-healthy-spike-k4-v1` (đã đo độ thực v1, dùng ở pilot cao điểm).
- **Hệ quả:**
  - Độ thực: "chấm trên ngày chưa ai xem" chỉ đúng hoàn toàn với nhóm 2, 3 (hai run khỏe, cả hai đạt v2); với 13 run nhóm 1 chỉ đúng 2/4 ngày.
  - RCA: detector và baseline không fit trên ngày test, nhưng 13 run nhóm 1 phát lại một phần đúng những phiên Moodle đã có trong dữ liệu phát triển engine. Mức ảnh hưởng chưa đo được.
- **Công bố trước:** ngày 40 đã có trong bản đăng ký (điểm 10, góc export trace); phần nhóm 1 thì chưa. Tuần 20 phải nêu điểm này khi viết kết quả độ thực và E2–E5.

---

## 3. Khác gì so với kế hoạch

| Kế hoạch | Thực tế | Vì sao |
| --- | --- | --- |
| Tập run RCA có thể chỉ còn 12 run lỗi nếu trace cao điểm hỏng | Đủ 16 | Export v2 (task-03) và bước tự kiểm của runner (task-07) giữ được trace cao điểm |
| Export trace đầu tiên là bản dùng | 5 run cao điểm dùng bản export lại | Tempo trả 400 ở lát cuối; luật chọn bản đã khai báo trước, chỉ dựa trên thống kê export |
| 22 run, mỗi slot một run | 23 run trong ledger | Một run bị ngắt, thay theo 8.6 |
| Tiêu chí khỏe chấm bằng `docker stats` và Prometheus lúc chạy | Chấm sau campaign từ telemetry đã export | Campaign không chạy kèm công cụ lấy mẫu; Prometheus bị reset mỗi run. Bộ nhớ không chấm được |
| Task-06 không chạy E3/E5 | Chạy trọn thủ tục E1–E5 | Script niêm phong là một khối; không đọc kết quả, để tuần 20 |
| Kết quả ở `evaluations/test-v1/` | `evaluations/final-test-v1/` | Theo bản đăng ký và luật kiểm freeze |
| Một tiến trình nặng mỗi lúc | Hai lần vi phạm (chồng tiến trình ở run đầu; chấm độ thực song song 7 phút) | Lỗi vận hành. Vụ chồng tiến trình: đã chạy lại và chứng minh output không đổi. Vụ chấm độ thực: hai việc không dùng chung file, chỉ ảnh hưởng thời gian |
| Campaign chạy trong `tmux`/`screen` (README của experiments) | Ba đợt đầu chạy như tiến trình con của phiên điều khiển | Sai lệch vận hành, dẫn tới run bị ngắt (mục 1.4); từ run thay trở đi chạy tách khỏi phiên |
| Tập test dùng ngày log chưa ai xem, nền tải mới | 13 run nhóm 1 trùng 2/4 ngày, 7 run cao điểm trùng 1/4 ngày với kế hoạch đã dùng trước | Phát hiện sau khi có output (mục 2.5); chưa có trong 15 điểm công bố trước |

## 4. Bộ bằng chứng E1–E8 sau tuần 19

| | Trạng thái |
| --- | --- |
| E1 | Artifact `e1/` cho 4 detector × 22 run, đã chấm `--final-test`; chưa đọc |
| E2 | Artifact `rca/rq4-full/` (8 phương pháp) và `compare/e2-main.json`, `e2-descriptive.json`; chưa đọc |
| E3 | Artifact 6 biến thể, `compare/e3-variants-*.json`, `e3-family.json` (giả thuyết chính); chưa đọc |
| E4 | `compare/e4-engine.json` và chi phí của `base-manual-auto`; thời gian đo lúc máy bận, tuần 20 đo lại trên máy rảnh |
| E5 | Artifact 5 điều kiện, `compare/e5.json`; chưa đọc |
| E6 | Ngoài giả thuyết; chạy engine trên RCAEval chưa làm (Target) |
| E7 | Không áp dụng |
| E8 | Run đã chọn trước `test-c6-normal-mixed-r2` có đủ artifact; viết ở tuần 20 |

---

## Tóm tắt

- Task-05: 22 run test chạy sau mốc niêm phong, trên đúng commit `599f9a0`. 22/22 slot đạt, cả 22 giữ đủ trace, Gate M3 16/16, 6/6 run khỏe đạt tiêu chí khỏe. Tập run RCA đủ 16 run lỗi.
- Hai sự cố campaign đều xử lý theo luật viết sẵn: Tempo trả 400 ở lát cuối (runner tự export lại), một run bị ngắt (thay cùng seed, theo 8.6).
- Task-06: chạy trọn `final-analysis.sh`; mọi artifact E1–E5 đã sinh với lineage `599f9a0`, **chưa đọc kết quả**.
- Soát: ground truth, chất lượng, pipeline, lộ đề, khung artifact đều đạt. Độ thực: v1 0/22, v2 21/22 (run khỏe 6/6); run trượt là run C2 cao điểm vì lỗi làm phiên dừng sớm.
- Giới hạn phát hiện sau khi có output: 13 run test nhóm 1 phát lại 2/4 ngày log trùng nền tải của run pilot dùng phát triển engine (7 run cao điểm trùng 1/4 ngày); chưa công bố trước, tuần 20 phải nêu.
- Sự cố chồng tiến trình ở run đầu được chạy lại và chứng minh không đổi output; ghi thật cả việc lỡ mở một log có hạng 1.
- Tuần 20: đọc artifact, viết bảng E1–E5 theo đúng luật báo cáo đã đăng ký, case study C6, đo lại thời gian chạy trên máy rảnh.

## Câu hỏi tự kiểm tra

1. Vì sao campaign không chạy trên nhánh task-05 mà phải chạy trên worktree sạch của `599f9a0`?
   <details><summary>Đáp án</summary>Run test phải chạy trên đúng commit niêm phong và code sạch (<code>code.dirty</code> = false). Nhánh task-05 có thêm commit card và ledger nên HEAD khác commit niêm phong; run chạy từ đó sẽ ghi commit khác và kiểm freeze sẽ báo lỗi.</details>

2. Export trace đầu tiên của 5 run cao điểm bị lỗi. Vì sao dùng bản export lại không phải là "chọn bài làm"?
   <details><summary>Đáp án</summary>Luật chọn bản đã khai báo trước niêm phong (task-07) và chỉ dựa trên thống kê export (lỗi, độ phủ, lát bị cắt), không nhìn kết quả phát hiện hay RCA. Bản đầu có modality trace lỗi nên bị xếp bậc thấp hơn.</details>

3. Run `test-c2-normal-mixed-r4` bị ngắt ở giây 1.015. Vì sao được chạy thay, và chạy thay thế nào?
   <details><summary>Đáp án</summary>Run fail gate thực thi (bị dừng đột ngột, không có ground truth) và quyết định thay đưa ra trước khi có kết quả nào. Theo 8.6: run mới cùng seed, cùng cấu hình, ghi <code>replacement_for_run_id</code>; run hỏng vẫn ở ledger và được ghi trong <code>replaced_run_ids</code>.</details>

4. Card task-06 ghi "không chạy E3/E5". Vì sao vẫn chạy, và vì sao điều đó không phá niêm phong?
   <details><summary>Đáp án</summary>Script đã niêm phong là một khối, tách ra phải sửa script sau niêm phong. Code và cấu hình đã khóa, seed cố định, nên chạy bây giờ hay ở tuần 20 cho cùng output; task-06 không đọc kết quả, không chọn gì.</details>

5. Làm sao biết output của run đầu không bị hỏng sau sự cố hai tiến trình?
   <details><summary>Đáp án</summary>Cất output cũ, chạy lại run đó bằng một tiến trình rồi chấm lại toàn bộ. File dữ liệu của biến thể E3 trùng từng byte; incident, xếp hạng, điểm chấm, CI, p trùng; chỉ khác số đo thời gian, bộ nhớ và sha256 suy từ manifest có mốc thời gian.</details>

6. Bằng chứng chính cho "pipeline không đọc đáp án" là gì, và vì sao soi thư mục output không đủ?
   <details><summary>Đáp án</summary>Các test trên code niêm phong (chỉ phần chấm điểm và module ground truth được đọc đáp án). Soi thư mục không đủ vì thủ tục chép <code>ground-truth.json</code> ngay cạnh telemetry, và pipeline có đọc <code>run-manifest.json</code> (chứa thông tin lỗi) dù code chỉ lấy <code>run_id</code> và mốc truy vấn.</details>

7. Độ thực v2 của run C2 cao điểm trượt. Có phải bỏ run này không?
   <details><summary>Đáp án</summary>Không. Độ thực không phải gate của 8.6; run vẫn thuộc dataset, chỉ báo đúng số đo. Lý do trượt là lỗi làm 46% phiên học viên dừng sớm; run khỏe cùng kế hoạch đạt v2.</details>

8. Vì sao thời gian chạy đo ở task-06 không được dùng cho RQ5/E4?
   <details><summary>Đáp án</summary>Máy đang chạy việc khác (có lúc chấm độ thực chạy song song), nên thời gian không đại diện. Benchmark thời gian chạy lại trên máy rảnh ở tuần 20.</details>

9. Tập test dùng ngày log rời với train/validation. Vậy vì sao vẫn có giới hạn "nền tải trùng dữ liệu phát triển"?
   <details><summary>Đáp án</summary>Luật chia ngày không loại các ngày đã dùng trước khi chia. Kế hoạch test nhóm 1 có ngày 30, 43 trùng với <code>moodle-normal-mixed-k4-v1</code>, kế hoạch mặc định của run pilot (nơi phát triển engine, chạy thử E3) và demo M4. Detector và baseline không fit trên ngày test, nhưng 13 run nhóm 1 phát lại một phần đúng các phiên đã có lúc phát triển; điểm này chưa được công bố trước nên phải nêu khi viết kết quả.</details>
