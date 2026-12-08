# Tuần 21: phân tích lỗi, findings, Gate M5 và đóng băng kết quả

> **File này giải thích gì:** năm task của tuần 21. Tuần 20 đã công bố điểm; tuần 21 trả lời câu "**vì sao** ra điểm đó", gom mọi kết luận và giới hạn vào một chỗ, kiểm Gate M5, rồi đóng băng toàn bộ kết quả thành một gói có sha256:
> - script phát lại có đo (task-01);
> - phân tích lỗi C3 (task-02) và C2, C4, C6 cùng các điều kiện suy giảm (task-03);
> - findings, limitations, Gate M5 (task-04);
> - đóng băng gói kết quả `final-results-v1` (task-05).
>
> **Nguồn gốc (canonical):**
>
> - [Tổng quan tuần 21](../plan/weekly/week-21_2026-12-20_to_2026-12-26/weekly-overview.md) và 5 card trong cùng thư mục
> - Báo cáo: [`final-test-error-analysis-c3-v1`](../architecture/final-test-error-analysis-c3-v1.md), [`final-test-error-analysis-c2-c4-c6-v1`](../architecture/final-test-error-analysis-c2-c4-c6-v1.md), [`final-test-findings-v1`](../architecture/final-test-findings-v1.md)
> - Bằng chứng: [`../../../aiops-platform/training/evaluations/final-test-v1/`](../../../aiops-platform/training/evaluations/final-test-v1/README.md) (`error-analysis/`, `results-freeze/`)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** 08/12/2026. Cả 5 task đã merge (PR #153 → #157). Tuần 21 xong phần task; Bách xác nhận Gate M5 ngày 08/12/2026; bảng task tuần 22 lập ngày 08/12/2026; Gate R điều kiện 5 vẫn mở (Bách làm khi hoàn thiện đồ án).

Đọc trước: [`20`](20-week-20-final-test-results.md) (kết quả thi thật E1–E5, E8). Ký hiệu dùng lại từ file 20 và [`16`](16-week-18-rca-engine-and-m4.md): A, T, P, E, V là năm thành phần điểm của engine (bất thường, thời gian, đường lan truyền trong đồ thị, bằng chứng của dependency, độ phủ bằng chứng theo nguồn dữ liệu); `fused` là detector dùng cho RCA; `keep50`, `keep10` là giữ 50%, 10% trace; `drop-m`, `drop-t`, `drop-l` là mất metric, trace, log; owner-map là bảng quy một dependency (ví dụ `ai-llm-provider`) về service sở hữu nó (`ai`).

---

## 0. Đọc nhanh trong một phút

Tuần 20 là "chấm bài và công bố điểm". Tuần 21 là **chữa bài**: xem từng câu sai sai vì đâu, rồi niêm phong bảng điểm. Toàn bộ phần chữa bài là **phân tích khám phá**: nó giải thích, không đổi kết luận đã đăng ký.

- **Cách chữa bài: phát lại có đo.** Engine không ghi lại các bước trung gian (điểm từng thành phần trước khi cộng, cửa sổ nào thuộc service nào…). Thay vì đoán lại bằng tay, task-01 chạy lại đúng code đã niêm phong trên đúng dữ liệu cũ, "gắn máy ghi" vào vài hàm, và **chỉ ghi lại khi kết quả trùng từng chi tiết với bản đã niêm phong**.
- **C3 (task-02):** engine và `base-manual-auto` đúng nhờ cùng một luật "quy lỗi của dependency về chủ sở hữu", từ **một tín hiệu duy nhất** do `ai-worker` thấy. Không có bằng chứng nào từ chính `ai`. Biên thắng của engine ở C3 là một mũi tên trong đồ thị dựng từ 1–3 trace; mất mũi tên đó thì engine trượt, trừ C3 r2 (giữ được nhờ một tín hiệu nhỏ không thuộc lỗi).
- **C4, C6 và suy giảm (task-03):**
  - Run C4 "mất incident" khi bớt trace hoặc mất log thực ra là lỗi ở **detector và luật gộp incident**: một biến động của `gateway` 5 phút trước lỗi vượt ngưỡng, mở incident sớm, rồi "nuốt" luôn đợt của lỗi thật.
  - Mất metric thì detector mù với mọi lỗi chỉ làm chậm.
  - P của C6 ở validation không mong manh như đã sợ.
  - Phát hiện một **dấu hiệu lỗi cài đặt** (lỗi số học nhỏ) ở baseline SimpleRCA.
- **Findings và Gate M5 (task-04):** một tài liệu gom 14 finding, 36 giới hạn, 15 sai lệch; RQ1–RQ6, E1–E5, E8 đều có câu trả lời. **Gate M5 đạt theo kiểm của task-04**, Bách xác nhận ngày 08/12/2026 (PR #156 merge theo chỉ thị của Bách).
- **Đóng băng (task-05):** gói `final-results-v1` gồm 1.321 file có sha256 và một lệnh kiểm. Từ giờ, số liệu trong báo cáo đồ án chỉ được lấy từ gói này.

## 1. Task-01: script phát lại có đo (PR #153)

**Vấn đề.** Tuần 20 chỉ có kết quả cuối (ai hạng mấy, điểm bao nhiêu). Muốn biết vì sao `ai` hạng 1 ở C3, cần các con số bên trong engine. Case study C6 (tuần 20) đã thử **dựng lại bằng tay** từ luật và output, và review phát hiện một bảng dựng lại lệch so với engine. Dựng tay dễ sai.

**Cách làm.** `error-analysis/replay.py`:
1. Đọc lại đúng lệnh mà thủ tục đã niêm phong từng chạy (từ `pipeline-manifest.json`), dùng code của commit niêm phong `599f9a0`.
2. "Bọc" một số hàm của engine và baseline (ví dụ hàm tính thành phần điểm) để ghi lại đầu vào, đầu ra của chúng, **không đổi phép tính**.
3. So kết quả lần chạy lại với prediction đã niêm phong: thứ hạng, điểm, thành phần, đầu vào. **Chỉ khi trùng hết** mới ghi giá trị trung gian vào `out/`.
4. Không ghi gì vào worktree niêm phong; kiểm worktree đó sạch trước và sau khi chạy.

Một bộ test chạy lại mọi lệnh đã sinh `out/` và đòi output **trùng từng byte**; test khác cố tình sửa prediction đích (đổi điểm, đổi hạng) và đòi lệnh dừng mà không ghi gì.

**Run validation cũng phát lại được:** code `599f9a0` cho đúng prediction validation đã sinh từ trước ở `2459c5c`. Nhờ vậy câu hỏi về P của C6 ở validation (mục 3) kiểm được bằng phát lại thay vì suy luận.

## 2. Task-02: phân tích lỗi C3 (PR #154)

**Lỗi C3:** dịch vụ LLM bên ngoài (`ai-llm-provider`) chậm 30 giây. Chỉ `ai-worker` gọi nó, khi chạy job AI. Đáp án (root cause) là `ai`, vì owner-map quy dependency LLM về `ai`.

**Vì sao engine và `base-manual-auto` xếp `ai` đầu, còn bốn baseline điểm bất thường xếp `ai-worker`:**
- Mọi cửa sổ bất thường đều nằm ở `ai-worker` (độ trễ cạnh `ai-worker → ai-llm-provider`). Bốn baseline chỉ nhìn "service nào bất thường nhất" nên chọn `ai-worker`.
- Engine có thành phần E: lỗi của dependency được quy về **chủ sở hữu** dependency, tức `ai`. Cộng thêm P = 0,8 từ mũi tên async `ai → ai-worker` trong đồ thị.
- `base-manual-auto` đọc trace chậm, thấy span gọi LLM và cũng quy về `ai` theo owner-map.
- **Không có bằng chứng độc lập nào từ chính `ai`**: điểm bất thường của `ai` gần 0. Cùng cơ chế như validation.

**Vì sao tắt đồ thị (`e5-no-graph`) hay chỉ dùng metric (`e5-evidence-m`) làm C3 trượt:**
- Cả hai làm P về 0. Không có P, ở từng run điểm `ai` (0,434–0,454) thấp hơn `ai-worker` (0,454–0,500).
- `e5-evidence-m` cũng mất P vì engine chỉ dùng đồ thị khi bằng chứng có trace.
- **Đây không phải khác biệt so với validation.** Báo cáo validation mục 4 đã tính đúng điều này ("bỏ P thì `ai` còn 0,44, dưới 0,50"). Câu "C3 đúng nhờ E, không do graph" của bản đăng ký mục 2.5 là **tóm tắt sai** báo cáo đó. Không sửa bản đăng ký (đã niêm phong), ghi là sai lệch.

**Vì sao bớt trace làm C3 trượt:** mũi tên async dựng từ chỉ 1–3 trace. Giữ 10% trace thì mũi tên mất, P còn 0,3 qua cạnh thiết kế, engine thua `ai-worker` với chênh **0,006 điểm**. Engine giữ được một run (C3 r2) chỉ nhờ một tín hiệu nhỏ không liên quan tới lỗi. Vì vậy cặp bất đồng duy nhất của E3 ở `keep10` không cho thấy engine bền hơn một cách có hệ thống.

**Vì sao độ trễ phát hiện C3 dao động 149–454 giây:** triệu chứng chỉ có khi job AI gọi LLM. Một lời gọi làm 2 cửa sổ 30 giây vượt ngưỡng, nhưng incident cần chuỗi 4 cửa sổ. Vậy phải có hai lời gọi gần nhau. Job AI đầu tiên đến ở các thời điểm khác nhau giữa các run (mỗi run do một phiên giảng viên khác tạo; vì sao seed đổi phiên đó thì chưa kiểm), và có job chỉ gọi LLM một lần, nên độ trễ khác nhau. Detector không chậm: cửa sổ đầu tiên có lời gọi LLM đã vượt ngưỡng.

**SimpleRCA, BARO ở C3:** đúng hay trượt đến từ nhiễu cảnh báo (SimpleRCA) hoặc CPU (BARO), không từ tín hiệu độ trễ LLM.

## 3. Task-03: phân tích lỗi C2, C4, C6 và các điều kiện suy giảm (PR #155)

**Run C4 "mất incident" ở `keep10`, `drop-t`, `drop-l`:**
- Đợt bất thường của lỗi thật vẫn được thấy đúng lúc (giây 89 sau khi lỗi bật).
- Nhưng 5 phút trước lỗi, độ trễ `gateway → identity` tăng do lịch tải. Detector `fused` lấy **trung bình** điểm các nguồn dữ liệu đang có: đủ ba nguồn thì điểm metric chia 3, dưới ngưỡng; thiếu trace hoặc log thì chia 2, vượt ngưỡng.
- Incident mở trước lỗi, và luật gộp (300 giây) gộp luôn đợt của lỗi vào đó. Incident gộp có thời điểm phát hiện trước lỗi nên bị chấm là báo động sai, còn lỗi thì thành "không phát hiện".
- Cùng cơ chế giải thích **toàn bộ** số báo động sai tăng thêm ở ba điều kiện. Run C3 cùng seed có đúng biến động đó, nhưng đợt của lỗi C3 mở muộn hơn (giây 149 so với 89), cách đợt trước 315 giây, quá 300 giây, nên không bị gộp.

**Mất metric (`drop-m`):** trace và log của detector chỉ có tín hiệu "tỉ lệ lỗi"; mọi tín hiệu độ trễ là metric. Mất metric thì mọi lỗi chỉ làm chậm (C2 thường, C3, C4) không còn gì để phát hiện. Ở C6, `identity` mất cả tín hiệu "im lặng" (suy từ metric CPU), engine chỉ còn bằng chứng trace và log; đúng hay trượt tùy service khác có lỗi của chính nó hay không.

**`base-manual-auto` trượt C6 cao điểm khi mất trace:** không có trace thì nó nhìn dashboard. Luật dashboard: có service nào có lỗi thì xem panel "tỉ lệ lỗi", không thì xem panel "độ trễ". Ở run cao điểm, `course` có vài lỗi nên panel đổi sang tỉ lệ lỗi, nơi `identity` đang bị pause có… 0 lỗi.

**P của C6 ở validation:** P = 1 không phụ thuộc biên 15 giây như nhận định trước niêm phong: ngoài mũi tên sync đúng biên, còn mũi tên auth (dung sai 90 giây) cho cùng giá trị. Các giá trị lấy từ phát lại; phần "nếu mũi tên sync không đạt thì vẫn bằng 1" là suy luận theo luật của code, không phải một lần chạy. Case study C6 đã viết sai loại mũi tên của đường được ghi; đã sửa.

**C2:** cả 4 run đúng với biên rộng; điểm khác thường duy nhất là P(`course`) = 0 ở r3, r4, vì triệu chứng duy nhất là chính `course`.

**Dấu hiệu lỗi cài đặt ở SimpleRCA (lỗi số học).** Luật 2σ so sánh số thực không có dung sai. Chuỗi tham chiếu "đứng yên" nhưng lệch nhau cỡ 1e-18 ở chữ số cuối (0,00475 và 0,004749999999999999) có độ lệch chuẩn cỡ 1e-19, nên một cửa sổ bình thường cũng bị tính là cảnh báo. Ở `rq4-full`, 25/628 cảnh báo chỉ có do lỗi này.
- **Quyết định:** Bách giao chọn hướng tốt nhất; hướng đã chọn là ghi thành sai lệch đã đo, không chạy lại, **với điều kiện** không kết luận nào đổi.
- Task-03 đã tính ở `rq4-full` (E2); task-04 phát lại SimpleRCA 82 lần ở 6 điều kiện E3 rồi tính tiếp. Ở cả 7 điều kiện **không run nào đổi đúng/sai** Top-1 hay Top-3; chỉ hạng của đáp án tốt lên 1 bậc ở vài run C6, C4.

## 4. Task-04: findings, limitations, Gate M5 (PR #156)

Một tài liệu, [`final-test-findings-v1`](../architecture/final-test-findings-v1.md), làm nguồn cho chương kết quả và giới hạn của báo cáo:

| Mục | Nội dung |
| --- | --- |
| 2 | Kết quả **đăng ký** E1–E5 (4 bảng chép từ script, có lệnh kiểm) |
| 3 | Câu trả lời RQ1–RQ6; các câu có kiểm định kèm đủ n, b, c, p, p Holm, CI |
| 4 | Phân tích **mô tả** theo plan: E3 mô tả, độ ổn định giữa lần lặp, case study |
| 5 | Phân tích **khám phá**: 14 finding, mỗi finding ghi mức bằng chứng (đo trực tiếp, phát lại, suy luận) và run; bảng trả lời mọi câu hỏi tuần 20 để lại |
| 6 | 36 giới hạn chia 5 nhóm, kèm bảng đối chiếu với từng báo cáo nguồn để không bỏ sót |
| 7 | 15 sai lệch so với thủ tục và bản đăng ký của tuần 19–21 |
| 8 | Gate M5 |

**Gate M5 đạt theo kiểm của task-04**, Bách xác nhận ngày 08/12/2026 (PR #156 merge theo chỉ thị của Bách). Gate hỏi "kết quả có **đủ trả lời** RQ1–RQ6 và E1–E5, E8 mà không cần thêm tính năng không", không hỏi "giả thuyết có đạt không". Nhiều câu trả lời là "không đủ bằng chứng để kết luận khác biệt", và đó vẫn là câu trả lời. E6 là Target "nếu kịp", không làm; E7 không áp dụng.

## 5. Task-05: đóng băng gói kết quả (PR #157)

**Vì sao cần.** Tuần 22–23 viết báo cáo đồ án. Nếu số liệu trong báo cáo có thể lấy từ bất kỳ đâu, và file kết quả có thể bị sửa âm thầm, thì không ai chứng minh được báo cáo khớp kết quả đã chấm.

**Gói `final-results-v1`** (`final-test-v1/results-freeze/`):
- Manifest ghi sha256 của 1.321 file: artifact chấm, bảng, hình, số đo thời gian, dữ liệu case study, output phát lại, `dataset-v1.json` và 9 tài liệu kết quả.
- Kiểm thêm sha256 của 11 tài liệu nền (bản đăng ký, protocol, báo cáo validation…) và 16 script kiểm bảng.
- Ledger dùng chung còn được ghi thêm khi chạy demo, nên chỉ băm 46 dòng của 23 run test.
- `python3 freeze_results.py check` tính lại mọi sha256 và chạy 6 lệnh kiểm bảng; lệch là thoát 1.

**Luật sau đóng băng:**
1. Số liệu, bảng, hình của báo cáo đồ án chỉ lấy từ gói.
2. Sửa bất kỳ file nào trong gói, kể cả sửa chữ, phải ra `final-results-v2` kèm changelog (file nào, vì sao, có đổi số không).
3. Sửa tài liệu tham chiếu (bản đăng ký, protocol…) hay script kiểm bảng cũng phải ra phiên bản mới.
4. Không sửa manifest cũ.
5. Không chạy lại thủ tục phân tích để thay số; lỗi cài đặt rõ ràng đi theo bản đăng ký mục 12 rồi ra phiên bản gói mới.

Đủ 6 luật ở [README của gói](../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md).

**Hai điểm cần nhớ:** CI không chạy lệnh kiểm này (`.github/` không được sửa sau niêm phong), nên review PR phải chạy tay `check --hashes-only`; tag Git `final-results-v1` chưa tạo vì Bách chưa đồng ý.

## 6. Khác gì so với kế hoạch

| Kế hoạch | Thực tế | Vì sao |
| --- | --- | --- |
| Mọi giá trị trung gian từ phát lại | Giá trị của engine và baseline từ phát lại. Ngoại lệ: mức detector và dòng thời gian phát hiện C3 đọc thẳng dữ liệu đã niêm phong (incident record, parquet, span, log tải; kiểm sha256); ảnh hưởng nhiễu SimpleRCA là tính lại luật | Không cần chạy lại detector để đọc cửa sổ; tính lại luật được kiểm khớp từng cảnh báo phát lại |
| Task-04 không chạy lại gì | Phát lại SimpleRCA 82 lần ở 6 điều kiện E3 | Để kiểm điều kiện của quyết định về lỗi số học SimpleRCA |
| Bản đăng ký: ở C3 engine đúng "không do graph" | Đúng nhờ cả E lẫn P, như báo cáo validation đã ghi | Bản đăng ký tóm tắt sai; ghi là sai lệch tài liệu |
| Bản đăng ký: P = 1 ở validation C6 "mong manh vì biên 15 s" | Không phụ thuộc biên 15 s | Mũi tên auth dung sai 90 s cho cùng giá trị |
| SimpleRCA là baseline đã cài đúng | Có dấu hiệu lỗi cài đặt: lỗi số học nhỏ (so sánh không dung sai) | Ghi thành sai lệch đã đo, không chạy lại (Bách giao chọn hướng tốt nhất), vì không kết luận nào đổi |
| Tag Git cho gói kết quả | Chưa tạo | Chưa có đồng ý của Bách |

## 7. Bộ bằng chứng E1–E8 sau tuần 21

| | Trạng thái |
| --- | --- |
| E1 | Mô tả; độ trễ C3 đã giải thích (lịch job AI và luật 4 cửa sổ) |
| E2 | `e2-main` đạt với SimpleRCA, BARO; không đủ bằng chứng với ngưỡng tĩnh, Max anomaly; cơ chế C3 đã kiểm |
| E3 | Không đủ bằng chứng để kết luận khác biệt; các lần trượt đã có cơ chế (C3: mũi tên async; C4 r2: detector và luật gộp; `base-manual-auto` ở C6 r5 `drop-t`: luật chọn panel dashboard) |
| E4 | Mô tả |
| E5 | Không biến thể nào đạt; cơ chế `e5-no-graph`, `e5-evidence-m` ở C3 đã kiểm |
| E6 | Target, không làm |
| E7 | Không áp dụng |
| E8 | Case study C6; nhận định về P ở validation đã kiểm bằng phát lại |

Tất cả nằm trong gói `final-results-v1`.

---

## Tóm tắt

- Tuần 21 giải thích các lần trượt bằng **phát lại có đo**: chạy lại đúng code đã niêm phong, chỉ ghi giá trị trung gian khi kết quả trùng bản cũ.
- C3: engine và quy trình thủ công đúng nhờ cùng luật quy về chủ sở hữu, từ một tín hiệu; biên của engine là một mũi tên dựng từ 1–3 trace (mất mũi tên thì trượt, trừ C3 r2).
- C4 r2 "mất incident" là chuyện của detector và luật gộp, không phải RCA; mất metric làm detector mù với lỗi chỉ gây chậm.
- Dấu hiệu lỗi cài đặt (lỗi số học) ở SimpleRCA không đổi kết luận nào; ghi là sai lệch đã đo.
- Findings gom kết quả đăng ký, mô tả, khám phá, 36 giới hạn và 15 sai lệch; Gate M5 đạt theo kiểm của task-04, Bách xác nhận ngày 08/12/2026.
- Gói `final-results-v1` đóng băng 1.321 file; mọi số của báo cáo đồ án lấy từ đây.

## Câu hỏi tự kiểm tra

1. Vì sao phải "phát lại có đo" mà không đọc code rồi tính tay các giá trị trung gian?
   <details><summary>Đáp án</summary>Tính tay dễ lệch với cách code thật sự chạy (case study C6 tuần 20 đã có một bảng dựng tay sai). Phát lại chạy đúng code đã niêm phong trên đúng dữ liệu, và chỉ ghi khi kết quả trùng prediction đã niêm phong, nên giá trị trung gian chắc chắn là của chính phép tính đã cho điểm.</details>

2. Engine đúng C3 ở 4/4 run test. Vì sao đó không phải bằng chứng năng lực riêng của engine?
   <details><summary>Đáp án</summary>Engine đúng nhờ luật quy lỗi dependency về chủ sở hữu, từ một tín hiệu duy nhất do <code>ai-worker</code> thấy. <code>base-manual-auto</code> dùng đúng luật đó trên span và cũng đúng 4/4. Bốn baseline điểm bất thường không có luật đó nên trượt. Không có bằng chứng nào từ chính <code>ai</code>.</details>

3. Ở `keep10`, engine đúng C3 r2 còn `base-manual-auto` sai. Có nói được "engine bền hơn khi thiếu trace" không?
   <details><summary>Đáp án</summary>Không. Giả thuyết E3 không đạt (b = 1, c = 0). Hơn nữa phát lại cho thấy engine giữ được run đó chỉ nhờ một tín hiệu nhỏ không thuộc lỗi (cạnh <code>ai-worker → ai-postgres</code>), còn ở r3–r5 engine trượt với chênh 0,006 điểm.</details>

4. Run C4 r2 không có incident ở ba điều kiện suy giảm. Lỗi nằm ở detector hay RCA?
   <details><summary>Đáp án</summary>Ở detector và luật gộp incident. Đợt của lỗi vẫn được thấy đúng lúc, nhưng một biến động trước lỗi vượt ngưỡng khi thiếu một nguồn dữ liệu (vì điểm là trung bình của các nguồn đang có), mở incident sớm rồi gộp luôn đợt của lỗi. Mọi phương pháp RCA miss run này vì không có incident nào được ghép với lỗi.</details>

5. SimpleRCA có lỗi số học. Vì sao không chạy lại?
   <details><summary>Đáp án</summary>Đây là dấu hiệu lỗi cài đặt; bản đăng ký mục 12 cho hai hướng: coi là lỗi cài đặt rõ ràng (chạy lại, viết bản đăng ký v2) hoặc coi là giới hạn của luật đơn giản đã đăng ký. Hướng thứ hai được chọn với điều kiện không kết luận nào đổi, và tính lại ở cả 7 điều kiện cho thấy không run nào đổi đúng/sai Top-1 hay Top-3, nên mọi phép kiểm giữ nguyên. Hướng được chọn (Bách giao chọn hướng tốt nhất) là ghi thành sai lệch đã đo, kèm số trước và sau, để minh bạch.</details>

6. Gate M5 "đạt" trong khi E3, E5 không đạt. Có mâu thuẫn không?
   <details><summary>Đáp án</summary>Không. Gate M5 hỏi kết quả có đủ để trả lời mọi RQ và bằng chứng mà không cần thêm tính năng, không hỏi giả thuyết có đạt. "Không đủ bằng chứng để kết luận khác biệt" là một câu trả lời hợp lệ theo luật đăng ký.</details>

7. Sau ngày 07/12, phát hiện một lỗi chính tả trong báo cáo RCA. Sửa thế nào?
   <details><summary>Đáp án</summary>Báo cáo RCA nằm trong gói <code>final-results-v1</code>. Sửa file, commit, rồi chạy <code>freeze_results.py build --version final-results-v2 --changelog …</code>, changelog ghi file, lý do, "không đổi số", phiên bản trước. Không sửa manifest v1.</details>
