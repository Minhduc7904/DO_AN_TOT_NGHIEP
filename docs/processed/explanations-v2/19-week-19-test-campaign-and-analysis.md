# Tuần 19 (phần cuối): chạy 22 run thi thật, chạy thủ tục chấm và soát

> **File này giải thích gì:** hai task cuối của tuần 19. Task-05 chạy 22 run thi thật trên đúng bản code đã niêm phong. Task-06 chạy thủ tục chấm đã đăng ký trước trên 22 run đó, rồi soát xem dữ liệu và quy trình có vấn đề gì không. Kết quả E1–E5 **không** nằm ở đây: lúc này điểm đã được máy tính ra nhưng chưa ai đọc; phần đọc và viết bảng ở [`20`](20-week-20-final-test-results.md).
>
> **Nguồn gốc (canonical):**
>
> - Card [`task-05_run-test-campaign`](../plan/weekly/week-19_2026-12-06_to_2026-12-12/task-05_run-test-campaign.md), [`task-06_analyze-test-runs-and-sanity-check`](../plan/weekly/week-19_2026-12-06_to_2026-12-12/task-06_analyze-test-runs-and-sanity-check.md), [tổng quan tuần 19](../plan/weekly/week-19_2026-12-06_to_2026-12-12/weekly-overview.md)
> - [`dataset-v1.md`](../architecture/dataset-v1.md) mục 6 (kết quả campaign), [`final-test-sanity-check-v1.md`](../architecture/final-test-sanity-check-v1.md) (soát), [`final-test-preregistration-v1.md`](../architecture/final-test-preregistration-v1.md) mục 1.3, 4, 5
> - Bằng chứng: [`final-test-v1/`](../../../aiops-platform/training/evaluations/final-test-v1/README.md) (`campaign/`, `sanity/`, `analysis/`, `e1/`, `rca/`, `compare/`, `pipeline/`)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái:** số liệu ngày 04/12/2026. Task-05 merge PR #141 (`f836721`), task-06 merge PR #142 (`156a330`). Tuần 19 đã xong. Soát lại 28/12/2026.

Đọc trước: [`17`](17-week-19-freeze-and-preregistration.md) mục 3 (bộ đề `dataset-v1`, export trace v2), mục 4 (runner tự kiểm trace), mục 5 (niêm phong, đăng ký trước, `final-analysis.sh`).

**Từ dùng trong file này:**

- **Run**: một lần dựng lại hệ thống từ đầu, chạy tải trong vài chục phút, có thể bật một lỗi, rồi lấy hết dữ liệu quan sát ra. **Slot**: một "chỗ ngồi" trong kế hoạch 22 run; mỗi slot cần đúng một run được nhận.
- **Run lỗi**: 16 run có bật lỗi C2, C3, C4 hoặc C6. **Run khỏe**: 6 run không bật lỗi. **Run cao điểm**: 7 run dùng kế hoạch tải `healthy-spike`; số còn lại dùng `normal-mixed` (tải thường).
- **Ground truth**: đáp án, gồm lỗi nào, bật tắt lúc nào, service nào là gốc.
- **Ledger**: sổ ghi mọi run đã chạy, kể cả run hỏng.
- **Artifact**: file kết quả do máy sinh ra, kèm thông tin nó được sinh từ code và dữ liệu nào (gọi là **lineage**).

---

## 0. Đọc nhanh trong một phút

Đến cuối task-04, đề thi và cách chấm đã niêm phong tại commit `599f9a0`. Hai task cuối là "cho thi" và "thu bài".

1. **Task-05: cho thi.** 22 run chạy lần lượt trên đúng code đã niêm phong, mất khoảng 29 giờ máy.
   - Cả 22 slot có run được nhận và giữ đủ trace.
   - Đáp án của 16 run lỗi được một script độc lập đối chiếu với dữ liệu thật (Gate M3), và cả 16 đều khớp.
   - Có hai sự cố, cả hai xử lý theo luật viết sẵn: lần lấy trace đầu tiên lỗi ở 5 run cao điểm, và một run bị ngắt giữa chừng.
2. **Task-06: thu bài và soát.** Chạy `final-analysis.sh` đúng như đã đăng ký, rồi kiểm bốn thứ: đáp án đúng, dữ liệu đủ chất lượng, không lộ đề, và tải giống thật tới đâu.
   - Có một sự cố: hai tiến trình chạy chồng nhau ở run đầu. Nhóm chạy lại và chứng minh kết quả không đổi.

```text
niêm phong 599f9a0 ─► task-05: 22 run (29 giờ máy) ─► task-06: chấm + soát ─► tuần 20: đọc và viết bảng E1–E5
  02/12 18:12           02/12 18:42 → 03/12 23:54        04/12                    file 20
  (giờ VN)
```

---

## 1. Task-05: chạy 22 run thi thật (PR #141)

**Ý chính:** run test chỉ có giá trị nếu chạy sau mốc niêm phong, trên đúng code đã niêm phong, và không được chạy lại vì kết quả xấu. Mọi run, kể cả run hỏng, nằm trong sổ ledger.

### 1.1. Cách chạy

**Chạy từ đâu.** Từ một bản checkout sạch của commit `599f9a0`, không phải từ nhánh đang làm task-05. Nhánh đó có thêm commit card và ledger, nên không còn là bản đã niêm phong. Mọi run ghi lại `code.commit` = `599f9a0` và `code.dirty` = false (không có thay đổi chưa commit).

**Script điều phối làm gì.** Script này nằm ngoài repo. Trước mỗi đợt chạy, nó kiểm rằng code vẫn đúng bản niêm phong (`freeze.mjs check`). Rồi với từng run:

1. gọi runner: xóa sạch dữ liệu cũ, nạp dữ liệu mẫu, phát tải, bật và tắt lỗi đúng lịch, lấy dữ liệu quan sát ra, kiểm chất lượng, ghi đáp án;
2. với run lỗi, chạy ngay Gate M3 để đối chiếu đáp án. Phải làm liền vì run sau sẽ xóa dữ liệu của run trước.

**Thứ tự.** Một run cao điểm chạy đầu tiên, vì cao điểm là nơi việc lấy trace từng hỏng ở pilot; nếu còn hỏng thì biết sớm. Sau đó là ba run cao điểm còn lại, 12 run tải thường, rồi 6 run khỏe.

### 1.2. Kết quả

| Kiểm | Kết quả |
| --- | --- |
| Slot có run được nhận | 22/22 (16 `pass`, 6 `partial`) |
| Trace | 22/22 giữ đủ; độ phủ ứng viên 0,991–0,998 |
| Gate M3 (đáp án khớp dữ liệu thật) | 16/16 run lỗi |
| Tiêu chí khỏe | 6/6 run khỏe; phần bộ nhớ không chấm được |
| Kiểm dataset và kiểm niêm phong | không lỗi |

- **`partial` không phải hỏng.** Nó nghĩa là run dùng được nhưng có một điểm bất thường thuộc danh sách đã chấp nhận trước. Bốn run C6 có `telemetry_silent:identity`: `identity` bị đóng băng nên im lặng, đúng như lỗi này phải gây ra. Hai run khác có đúng một dòng log trùng.
- **Độ phủ ứng viên** là tỉ lệ trace thực sự lấy về được trong số trace cần lấy. 0,991 nghĩa là thiếu chưa tới 1%.
- **Tiêu chí khỏe** kiểm rằng hệ thống không quá tải khi không có lỗi: 95% request tới Gateway xong trong 0,067–0,115 giây, không quá 0,11% phản hồi ngoài mong đợi, và service LMS dùng tối đa 15,3% một nhân CPU.
- **Đủ 16 run lỗi cho phần khoanh vùng.** Kế hoạch có phương án dự phòng chỉ dùng 12 run nếu trace cao điểm hỏng. Không cần tới phương án đó.

### 1.3. Sự cố 1: lần lấy trace đầu tiên lỗi ở 5 run cao điểm

Sau mỗi run, runner hỏi Tempo (kho lưu trace) để lấy trace ra file, theo từng lát thời gian. Ở 5 trong 7 run cao điểm, Tempo trả lỗi `HTTP 400` ở một lát rất ngắn (2–13 giây) nằm trong 22 giây cuối. Lúc đó tải đã kết thúc, nên đây không phải đoạn đỉnh tải.

**Runner tự xử lý đúng như thiết kế ở task-07.** Nó thấy bản đầu có lỗi, chờ 10 phút, lấy lại đúng cửa sổ thời gian đó. Cả 5 bản lấy lại đều sạch, độ phủ 0,997, và được giữ. Luật chọn bản nào đã viết trước niêm phong và chỉ nhìn thống kê lúc lấy trace, không nhìn kết quả phát hiện hay khoanh vùng. Vì vậy đây không phải chọn bài làm đẹp.

**Nguyên nhân mới biết một phần.** Log của Tempo ở một run cho thấy lát bị lỗi có điểm đầu trùng điểm cuối. Vì sao Tempo xử lý như vậy thì chưa kiểm; log của bốn run kia đã mất khi hệ thống được dựng lại. Code không sửa sau niêm phong.

### 1.4. Sự cố 2: một run bị ngắt và luật thay run

Cửa sổ terminal điều khiển campaign bị đóng, nên run `test-c2-normal-mixed-r4` dừng ở giây 1.015. Lỗi theo lịch tới giây 1.080 mới bật, nên run này chưa có lỗi nào, không có tóm tắt tải và không có đáp án. Nó không thể dùng được.

Protocol (quy tắc thí nghiệm) mục 8.6 đã viết sẵn cách xử lý: chạy run thay với **cùng seed, cùng cấu hình**, và ghi rõ nó thay cho run nào. Run hỏng vẫn nằm trong ledger, nên ledger có 23 run cho 22 slot. Quyết định thay được đưa ra khi chưa có kết quả chấm nào, nên không thể là "chạy lại vì điểm xấu".

Các run khác không bị ảnh hưởng, vì mỗi run dựng lại hệ thống và dữ liệu từ đầu. Từ run thay trở đi, script chạy tách khỏi cửa sổ terminal.

### 1.5. Image của stack

Runner build lại các image Docker ở mỗi run. Mã image đổi giữa các run, nhưng ngày tạo và kích thước giống hệt. Điều này phù hợp với việc mọi lớp đều lấy lại từ bộ nhớ đệm, tức nội dung không đổi. Image tải từ registry giữ nguyên mã.

---

## 2. Task-06: chạy thủ tục chấm và soát (PR #142)

**Ý chính:** tuần 20 không được viết code chấm mới và không được chọn gì trên test. Task-06 chạy đúng thủ tục đã niêm phong, rồi soát xem dữ liệu và pipeline có vấn đề gì không, trước khi ai đọc kết quả.

### 2.1. Thủ tục

Trên bản checkout `599f9a0`, script `final-analysis.sh` làm ba bước:

1. **`prepare`**: chạy pipeline (feature → phát hiện → sự cố → khoanh vùng) cho 22 run. Run lỗi chạy thêm 6 lần với dữ liệu bị bớt đi (cho E3), rồi 4 bản engine bị tắt bớt thành phần và một bản dùng detector khác (cho E5).
2. **`rca-runs`**: chốt danh sách run dùng cho phần khoanh vùng. Kết quả là đủ 16 run lỗi, không run nào bị loại.
3. **`evaluate --final-test`**: chấm điểm và chạy các phép so.

Tổng cộng có 118 lần chạy pipeline: 22 run đủ dữ liệu, cộng 16 run lỗi × 6 biến thể thiếu dữ liệu. Kết quả là 4 file chấm phát hiện, 69 file chấm khoanh vùng và 9 file so sánh. Mọi file ghi rõ nó đến từ code `599f9a0` sạch. Chạy lại 8 lệnh so sánh cho đúng kết quả cũ.

**Hai chỗ khác với card**, cả hai theo bản đăng ký:

- **Phạm vi.** Card ghi "không chạy E3/E5". Nhưng script đã niêm phong chạy E1–E5 trong một khối, muốn tách thì phải sửa script sau niêm phong. Vì code, cấu hình và seed đã khóa, chạy lúc này hay ở tuần 20 đều cho cùng kết quả, nên nhóm chạy trọn và chưa đọc.
- **Thư mục.** Card ghi `test-v1/`, còn kết quả nằm ở `final-test-v1/`, đúng đường dẫn mà bản đăng ký chỉ định.

### 2.2. Sự cố: hai tiến trình chồng nhau ở run đầu

**Chuyện gì xảy ra.** Lần chạy đầu bị tưởng là đã chết, vì lệnh chờ theo dõi nhầm mã tiến trình. Người chạy bèn chạy tay thêm một lần. Thực ra hai tiến trình đã chạy song song trên cùng một run: tiến trình đầu sinh 6 bản dữ liệu bị bớt của E3, tiến trình chạy tay dùng chúng. Sau đó tiến trình đầu bị chặn vì thư mục đã tồn tại, và thoát với lỗi.

**Vì sao đáng lo.** Hai tiến trình cùng ghi có thể để lại file dở dang mà không ai biết.

**Cách chứng minh không hỏng.** Cất toàn bộ kết quả cũ của run đó, chạy lại bằng đúng một tiến trình, chấm lại tất cả, rồi so hai bản:

- file dữ liệu của 6 biến thể E3 trùng từng byte;
- sự cố, xếp hạng, điểm, khoảng tin cậy và p đều trùng;
- chỉ khác thời gian chạy, bộ nhớ, và các mã suy ra từ mốc thời gian.

Bản được giữ là bản chạy lại; bảng so nằm ở `analysis/rerun-run1-compare.json`.

**Ghi thật một điểm:** khi điều tra, người chạy đã mở một log có in hạng 1 của các phương pháp cho một run. Không có gì được chọn theo đó, vì code và cấu hình đã khóa. Việc này được ghi là sai lệch D6 trong [findings](../architecture/final-test-findings-v1.md) mục 7.

### 2.3. Soát ground truth, chất lượng, lộ đề

"Lộ đề" (leakage) là khi thông tin của đáp án hoặc của tập test lọt vào phần được chấm, làm điểm đẹp giả tạo. Script `sanity_check.py` kiểm từng mục và dừng với lỗi nếu có mục không đạt.

| Mục | Kết quả |
| --- | --- |
| Đáp án | 16 run lỗi hợp lệ, đúng case của slot; 6 run khỏe không có trường lỗi nào |
| Chất lượng dữ liệu | 22/22 đạt; chạy lại bước kiểm cho đúng kết quả của runner |
| Pipeline | 118/118 lần chạy xong; cấu hình khớp sha256 đã niêm phong |
| Pipeline có đọc đáp án không? | Không: 21/21 test trên code niêm phong đạt |
| Feature và baseline có học từ test không? | Không: kiểm 32 run không lỗi; robust z và Isolation Forest chỉ học trên 4 run train |
| Có đổi cấu hình sau niêm phong không? | Không |
| Ngày log Moodle của ba tập có trùng nhau không? | Không, và không dùng ngày thuộc phần giữ kín (60–90). Nhưng xem mục 2.5 |

**Một giới hạn ghi thẳng.** Thủ tục chép file đáp án vào thư mục làm việc, ngay cạnh dữ liệu quan sát. Pipeline cũng đọc `run-manifest.json`, file có chứa thông tin về lỗi, dù code chỉ lấy mã run và mốc thời gian. Vì vậy nhìn thư mục kết quả thì không chứng minh được "không đọc đáp án". Bằng chứng là các test trên code: chỉ phần chấm điểm và module đáp án được phép đọc file đó.

### 2.4. Độ thực của tải trên 22 run test

**Câu hỏi.** Tải học viên trong 22 run có giống log Moodle thật không? Đồ án dùng hai thước, giải thích kỹ ở [`12`](12-week-13-15-semi-real-workload.md) mục 5, 6:

- **v1** đòi 7 chỉ số nằm dưới các ngưỡng cố định đặt từ đầu. Về sau mới thấy ngưỡng này quá chặt: hai khoảng ngày của chính log thật so với nhau cũng không qua.
- **v2** hỏi câu hợp lý hơn: tải phát lại lệch với log thật có **nhiều hơn mức các nhóm ngày thật thường lệch nhau** không.

| Nhóm | Đạt v1 | Đạt v2 |
| --- | ---: | ---: |
| 6 run khỏe | 0/6 | **6/6** |
| 16 run lỗi | 0/16 | 15/16 |
| Tổng | 0/22 | **21/22** |

**Đọc thế nào.** v1 trượt hết là điều đã biết trước (train và validation cũng 0/10), và vẫn được báo cáo chứ không giấu. Với v2, chỉ một run trượt.

**Vì sao một run trượt.** Lỗi làm đổi hành vi người dùng, nên điểm của run lỗi phản ánh cả tác động của lỗi. Ở `test-c2-healthy-spike-r5`, lỗi C2 làm cạn kết nối cơ sở dữ liệu của `course` đúng lúc cao điểm; 1.734 trong 3.747 phiên học viên (46%) dừng sớm vì gặp quá nhiều lỗi. Run khỏe cùng kế hoạch thì đạt. Tương tự, ở mỗi run C6 tải thường có khoảng 310 trong 1.150 phiên không đăng nhập được, nhưng cả 4 run C6 vẫn đạt v2.

Độ thực không phải điều kiện nhận run, nên run trượt vẫn thuộc dataset. Kết quả này chỉ nói về traffic **học viên**; giảng viên, admin và job lịch là giả định. Các giới hạn kèm theo ở [`20`](20-week-20-final-test-results.md) mục 2.2.

### 2.5. Giới hạn phát hiện sau khi có output: ngày log trùng dữ liệu đã dùng

**Vấn đề.** Ba tập train, validation, test dùng các ngày log khác nhau. Nhưng luật chia ngày quên loại những ngày đã dùng **trước khi chia**, tức các ngày trong kế hoạch tải của run pilot, nơi engine được phát triển. Hậu quả là một phần tải của tập test từng xuất hiện lúc phát triển:

| Kế hoạch tải của test | Ngày log | Trùng với kế hoạch pilot | Số run test |
| --- | --- | --- | ---: |
| `normal-mixed` nhóm 1 | 30, 43, 35, 28 | 30, 43 (2/4 ngày) | 13 |
| `healthy-spike` | 40, 32, 45, 37 | 40 (1/4 ngày) | 7 |
| `normal-mixed` nhóm 2, 3 | — | không trùng | 2 |

**Ảnh hưởng tới đâu.**

- Độ thực: câu "chấm trên ngày chưa ai xem" chỉ đúng trọn vẹn với hai run khỏe của nhóm 2, 3 (cả hai đạt v2).
- Khoanh vùng: không detector hay baseline nào học trên ngày test. Nhưng engine được phát triển khi nền tải có một phần chính những phiên này. Mức ảnh hưởng chưa đo được.

**Phát hiện khi nào.** Ngày 04/12/2026, khi viết bộ giải thích này, sau khi có output và trước khi ai đọc kết quả E1–E5. Bản đăng ký trước chỉ nói về ngày 40, ở góc việc lấy trace; phần còn lại chưa công bố trước. Vì vậy nó được ghi là sai lệch D14, và mọi báo cáo kết quả ở tuần 20 đều nêu ([sanity check](../architecture/final-test-sanity-check-v1.md) mục 6; [danh sách chỗ lệch](document-code-mismatches.md) mục 35).

---

## 3. Khác gì so với kế hoạch

| Kế hoạch | Thực tế | Vì sao |
| --- | --- | --- |
| Có thể chỉ còn 12 run lỗi nếu trace cao điểm hỏng | Đủ 16 | Cách lấy trace v2 và bước tự kiểm của runner giữ được trace |
| Dùng bản trace lấy lần đầu | 5 run cao điểm dùng bản lấy lại | Tempo trả 400 ở lát cuối; luật chọn bản đã có trước |
| 22 run | 23 run trong ledger | Một run bị ngắt và được thay |
| Chấm tiêu chí khỏe lúc đang chạy | Chấm sau, từ dữ liệu đã lấy ra | Campaign không chạy kèm công cụ lấy mẫu; bộ nhớ vì thế không chấm được |
| Task-06 không chạy E3/E5 | Chạy trọn E1–E5 | Script niêm phong là một khối (mục 2.1) |
| Kết quả ở `test-v1/` | `final-test-v1/` | Theo bản đăng ký |
| Mỗi lúc một tiến trình nặng | Vi phạm hai lần | Lỗi vận hành: chồng tiến trình ở run đầu (mục 2.2); chấm độ thực chạy song song 7 phút, chỉ ảnh hưởng thời gian đo |
| Campaign chạy tách khỏi terminal | Ba đợt đầu chạy trong terminal | Sai vận hành, dẫn tới run bị ngắt (mục 1.4) |
| Test dùng ngày log chưa ai xem | 13 run trùng 2/4 ngày, 7 run trùng 1/4 ngày | Luật chia ngày bỏ sót (mục 2.5) |

## 4. Bộ bằng chứng E1–E8 sau tuần 19

Cuối tuần 19, máy đã tính xong E1–E5 nhưng chưa ai đọc. Tuần 20 đọc và công bố; kết quả ở [`20`](20-week-20-final-test-results.md).

| | Cuối tuần 19 có gì | Kết quả đọc ở |
| --- | --- | --- |
| E1 | `e1/`: 4 detector × 22 run | File 20 mục 2 |
| E2 | `rca/rq4-full/` (8 phương pháp), `compare/e2-main.json`, `e2-descriptive.json` | File 20 mục 3 |
| E3 | 6 biến thể thiếu dữ liệu, `compare/e3-family.json` | File 20 mục 4 |
| E4 | Số bước và thời gian; thời gian đo lúc máy bận nên tuần 20 đo lại | File 20 mục 3, 5 |
| E5 | 5 biến thể, `compare/e5.json` | File 20 mục 4 |
| E6 | Chưa làm; ngày 09/12/2026 chốt không làm | — |
| E7 | Không áp dụng | — |
| E8 | Run chọn trước `test-c6-normal-mixed-r2` có đủ dữ liệu | File 20 mục 6 |

---

## Tóm tắt

- 22 run test chạy sau mốc niêm phong, trên đúng commit `599f9a0`. Cả 22 slot đạt và giữ đủ trace; đáp án của 16 run lỗi đều được đối chiếu; 6/6 run khỏe đạt tiêu chí khỏe.
- Hai sự cố campaign xử lý theo luật viết sẵn: lấy lại trace ở 5 run cao điểm, và thay một run bị ngắt với cùng seed.
- Thủ tục chấm đã niêm phong được chạy trọn. Lúc đó chưa ai đọc kết quả.
- Soát đáp án, chất lượng, pipeline và lộ đề đều đạt. Độ thực: v1 0/22, v2 21/22.
- Sự cố chồng tiến trình đã được chạy lại và chứng minh không đổi kết quả.
- Giới hạn phải nêu khi bảo vệ: 13 run test dùng chung 2/4 ngày log với kế hoạch pilot, 7 run cao điểm chung 1/4 ngày.

## Câu hỏi tự kiểm tra

1. Vì sao campaign không chạy trên nhánh task-05 mà phải chạy trên worktree sạch của `599f9a0`?
   <details><summary>Đáp án</summary>Run test phải chạy trên đúng commit niêm phong và code sạch (<code>code.dirty</code> = false). Nhánh task-05 có thêm commit card và ledger nên HEAD khác commit niêm phong; run chạy từ đó sẽ ghi commit khác và kiểm freeze sẽ báo lỗi.</details>

2. Export trace đầu tiên của 5 run cao điểm bị lỗi. Vì sao dùng bản export lại không phải là "chọn bài làm"?
   <details><summary>Đáp án</summary>Luật chọn bản đã khai báo trước niêm phong (task-07) và chỉ dựa trên thống kê export (lỗi, độ phủ, lát bị cắt), không nhìn kết quả phát hiện hay RCA. Bản đầu có lát bị lỗi nên bị xếp dưới bản lấy lại.</details>

3. Run `test-c2-normal-mixed-r4` bị ngắt ở giây 1.015. Vì sao được chạy thay, và chạy thay thế nào?
   <details><summary>Đáp án</summary>Run bị dừng đột ngột nên không có đáp án, không dùng được. Quyết định thay đưa ra trước khi có kết quả chấm nào. Theo 8.6: run mới cùng seed, cùng cấu hình, ghi <code>replacement_for_run_id</code>; run hỏng vẫn ở ledger và được ghi trong <code>replaced_run_ids</code>.</details>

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

10. Hội đồng hỏi: "Ngày log của test trùng với lúc phát triển, vậy kết quả còn giá trị không?"
   <details><summary>Đáp án</summary>Trùng ở <b>nền tải</b>, không trùng ở lỗi hay đáp án: run test vẫn là run mới, seed mới, chạy sau niêm phong, và không phương pháp nào học trên ngày test. Nhưng nền tải của 20 run không hoàn toàn mới, và mức ảnh hưởng chưa đo. Vì vậy kết quả chỉ được nói là "lặp lại được trên run mới của đúng bốn case này", không nói là tổng quát cho mọi loại tải.</details>
