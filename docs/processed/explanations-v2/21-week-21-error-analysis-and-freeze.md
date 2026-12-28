# Tuần 21: phân tích lỗi, findings, Gate M5 và đóng băng kết quả

> **File này giải thích gì:** file 20 công bố điểm; file này trả lời "**vì sao** ra điểm đó". Nó đi qua từng chỗ engine, detector hay baseline đúng hoặc trượt, với con số tính lại được. Sau đó là danh sách giới hạn và sai lệch phải biết trước khi gặp hội đồng, và cách kết quả được đóng băng thành một gói không sửa được nữa.
>
> **Nguồn gốc (canonical):**
>
> - [Tổng quan tuần 21](../plan/weekly/week-21_2026-12-20_to_2026-12-26/weekly-overview.md) và 5 card trong cùng thư mục
> - Báo cáo: [`final-test-error-analysis-c3-v1`](../architecture/final-test-error-analysis-c3-v1.md), [`final-test-error-analysis-c2-c4-c6-v1`](../architecture/final-test-error-analysis-c2-c4-c6-v1.md), [`final-test-findings-v1`](../architecture/final-test-findings-v1.md)
> - Bằng chứng: [`final-test-v1/`](../../../aiops-platform/training/evaluations/final-test-v1/README.md) (`error-analysis/`, `results-freeze/`)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái:** số liệu ngày 08/12/2026, cả 5 task đã merge (PR #153 → #157). Bách xác nhận Gate M5 ngày 08/12/2026. Gate R điều kiện 5 vẫn mở (Bách tự dựng stack khi hoàn thiện đồ án). Soát lại 28/12/2026.

Đọc trước: [`20`](20-week-20-final-test-results.md) (kết quả E1–E5, E8 và cách đọc b, c, p Holm).

**Ký hiệu dùng trong file này:**

- **A, T, P, E, V**: năm thành phần điểm của engine, mỗi thành phần từ 0 đến 1 (file [`16`](16-week-18-rca-engine-and-m4.md)). A: service này lệch mạnh cỡ nào. T: nó lệch sớm không. P: lỗi ở nó có giải thích được triệu chứng ở nơi khác qua đồ thị gọi không. E: các lời gọi tới tài nguyên của nó có hỏng hay chậm không. V: bao nhiêu loại dữ liệu cùng chỉ về nó.
- **Điểm engine** = 0,3·A + 0,2·T + 0,2·P + 0,2·E + 0,1·V.
- **`fused`**: detector chính, lấy trung bình điểm metric, trace và log.
- **`keep50`, `keep10`**: chỉ giữ 50%, 10% trace. **`drop-m`, `drop-t`, `drop-l`**: mất hẳn metric, trace, log.
- **owner-map**: bảng ghi tài nguyên nào thuộc service nào. Ví dụ nhà cung cấp AI bên ngoài (`ai-llm-provider`) thuộc `ai`.
- **r2 … r5**: lần lặp thứ 2 đến 5 của mỗi case trên tập test.

---

## 0. Đọc nhanh trong một phút

Tuần 20 là chấm bài và công bố điểm. Tuần 21 là **chữa bài**: xem từng câu sai vì đâu, câu đúng nhờ đâu, rồi niêm phong bảng điểm.

Toàn bộ phần chữa bài là **phân tích khám phá**. Nó được làm sau khi đã thấy kết quả, nên chỉ dùng để giải thích, không đổi kết luận nào đã đăng ký.

- **C3: đúng nhờ một luật, từ một tín hiệu.** Engine và `base-manual-auto` cùng đúng vì cùng có luật "lỗi của một tài nguyên thì quy về chủ sở hữu nó". Tín hiệu duy nhất đến từ `ai-worker`; bản thân `ai` không có dấu hiệu gì. Phần engine hơn đối thủ đến từ một mũi tên đồ thị dựng từ 1–3 trace, nên bớt trace là mất.
- **C4 bị "mất sự cố" khi thiếu dữ liệu: lỗi ở khâu phát hiện, không ở khâu khoanh vùng.** Thiếu một loại dữ liệu làm detector nhạy hơn, mở sự cố sớm vì một biến động không liên quan, rồi gộp luôn lỗi thật vào đó.
- **Mất metric thì detector không còn thấy lỗi nào chỉ làm chậm**, vì mọi tín hiệu độ trễ đều nằm trong metric.
- **SimpleRCA có một dấu hiệu lỗi cài đặt nhỏ** (sai số làm tròn). Đã đo: không đổi đúng/sai của run nào.
- **Gate M5 đạt.** Một tài liệu gom 14 finding, 36 giới hạn, 15 sai lệch.
- **Gói `final-results-v1`** khóa 1.321 file bằng sha256. Từ đây, số trong báo cáo đồ án chỉ được lấy từ gói này.

## 1. Task-01: script phát lại có đo (PR #153)

**Vấn đề.** Kết quả tuần 20 chỉ có đầu ra cuối: ai hạng mấy, bao nhiêu điểm. Muốn biết vì sao `ai` đứng đầu ở C3 thì cần các con số bên trong. Case study C6 ở tuần 20 đã thử dựng lại chúng bằng tay, và review phát hiện một bảng dựng tay lệch so với engine.

**Cách làm.** Chạy lại đúng phép tính cũ, nhưng gắn thêm "máy ghi" vào vài hàm. Script `error-analysis/replay.py` làm bốn bước:

1. Lấy đúng lệnh mà thủ tục niêm phong đã chạy, và đúng code ở commit niêm phong `599f9a0`.
2. Bọc một số hàm để ghi lại đầu vào và đầu ra của chúng, không đổi phép tính.
3. So kết quả chạy lại với kết quả đã niêm phong: thứ hạng, điểm, thành phần, đầu vào.
4. **Chỉ khi trùng hết** mới ghi các giá trị trung gian ra file. Lệch thì dừng, không ghi gì.

Nhờ bước 3 và 4, giá trị trung gian chắc chắn là của chính phép tính đã cho điểm, không phải của một bản dựng lại gần giống. Có test chạy lại mọi lệnh và đòi kết quả trùng từng byte; có test cố tình sửa kết quả đích và đòi script phải dừng.

Run validation cũng phát lại được. Nhờ vậy câu hỏi về P của C6 ở validation (mục 3.4) được trả lời bằng phép chạy, không phải bằng suy đoán.

**Ba mức bằng chứng.** Mỗi finding ghi rõ mức của nó: *đo trực tiếp* (đọc từ file đã đóng băng), *phát lại* (chạy lại code đã đóng băng, có kiểm trùng), hoặc *suy luận* (suy theo luật trong code, chưa có lần chạy nào kiểm). Khi trả lời hội đồng nên nói luôn mức này.

## 2. Task-02: phân tích lỗi C3 (PR #154)

**Lỗi C3 là gì.** Nhà cung cấp AI bên ngoài (`ai-llm-provider`) chậm đi 30 giây. Chỉ `ai-worker` gọi nó, khi xử lý một yêu cầu AI. Đáp án đúng là `ai`, vì nhà cung cấp này là tài nguyên thuộc `ai`.

C3 quan trọng nhất trong cả bốn case: nó là chỗ duy nhất engine khác bốn baseline điểm bất thường, và là nơi trượt nhiều nhất khi bớt dữ liệu.

### 2.1. Vì sao engine và `base-manual-auto` đúng, còn bốn baseline sai

Mọi cửa sổ bất thường đều nằm ở `ai-worker`: độ trễ của lời gọi `ai-worker → ai-llm-provider` tăng vọt. Bản thân `ai` không lệch gì (A gần bằng 0).

- **Bốn baseline điểm bất thường** chỉ hỏi "service nào bất thường nhất", nên chọn `ai-worker`.
- **`base-manual-auto`** mở trace chậm, thấy đoạn chậm là lời gọi tới nhà cung cấp AI, rồi tra owner-map ra `ai`.
- **Engine** cũng tra owner-map, ở thành phần E. Ngoài ra thành phần P cho `ai` thêm điểm, vì đồ thị có mũi tên `ai → ai-worker` (hai bên trao đổi qua hàng đợi, gọi là mũi tên **async**), giải thích được vì sao `ai-worker` có triệu chứng.

Tính tay cho run r3:

| | A | T | P | E | V | Điểm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ai` | 0 | 1 | 0,8 | 1 | 0,47 | 0 + 0,2 + 0,16 + 0,2 + 0,047 = **0,607** |
| `ai-worker` | 1 | 1 | 0 | 0 | 0 | 0,3 + 0,2 = **0,500** |

`ai` thắng với khoảng cách 0,107. Kết quả đúng, nhưng dựa vào **một** tín hiệu và một luật mà cách thủ công cũng có. Vì vậy C3 không phải bằng chứng cho năng lực riêng của engine. Validation cũng cho đúng mẫu này.

### 2.2. Vì sao tắt đồ thị, hoặc chỉ dùng bằng chứng metric, làm C3 trượt

Phần P góp 0,2 × 0,8 = 0,16 điểm, lớn hơn khoảng cách 0,107 ở trên. Bỏ P đi thì `ai` thua ngay:

| r3 | Điểm `ai` | Điểm `ai-worker` | Ai đứng đầu |
| --- | ---: | ---: | --- |
| Đầy đủ | 0,607 | 0,500 | `ai` (đúng) |
| `e5-no-graph` (tắt đồ thị) | 0,447 | 0,500 | `ai-worker` (sai) |
| `e5-evidence-m` (chỉ bằng chứng metric) | 0,434 | 0,500 | `ai-worker` (sai) |

`e5-evidence-m` cũng mất P vì engine chỉ dựng đồ thị khi được dùng trace. Nó còn mất thêm một ít V. Bốn run C3 đều như vậy.

**Một câu sai trong bản đăng ký trước.** Mục 2.5 của bản đăng ký viết rằng C3 đúng nhờ E, "không do graph". Câu đó tóm tắt sai báo cáo validation: báo cáo đã tính rằng bỏ P thì `ai` còn 0,44, dưới 0,50 của `ai-worker`. Tức là C3 cần **cả E lẫn P**, ở validation cũng như ở test. Bản đăng ký đã niêm phong nên không sửa; lỗi được ghi là sai lệch D9.

### 2.3. Vì sao bớt trace làm C3 trượt

Mũi tên async `ai → ai-worker` chỉ được dựng khi thấy trace đi qua nó, mà mỗi run C3 chỉ có 1–3 trace như vậy. Giữ 10% trace thì mũi tên mất. Engine còn một liên kết yếu hơn lấy từ bản thiết kế, nên P tụt từ 0,8 xuống 0,3.

Điểm `ai` ở r3 khi đó là 0,2 + 0,06 + 0,2 + 0,033 = **0,494**, thua 0,500 của `ai-worker` chỉ **0,006 điểm**. Ba run r3, r4, r5 đều trượt như thế.

**Còn r2, run mà engine giữ được?** Ở r2, điểm `ai-worker` chỉ là 0,454, vì T của nó thấp hơn. Lý do là một tín hiệu nhỏ (lời gọi `ai-worker → ai-postgres`) xuất hiện sớm hơn 45 giây, làm `ai-worker` bị coi là "lệch muộn": T = 1 − (45 − 15)/130 = 0,77. Tín hiệu nhỏ đó không thuộc lỗi. Đây chính là cặp bất đồng duy nhất của E3 ở `keep10`, nên nó không cho thấy engine bền hơn một cách có hệ thống.

`base-manual-auto` thì mất hết trace chậm, phải lùi về dashboard độ trễ. Ở đó `identity` đứng đầu và `ai` hạng 4.

### 2.4. Vì sao C3 bị phát hiện chậm và mỗi run mỗi khác

Độ trễ phát hiện C3 là 149, 265, 434 và 454 giây ở r2 đến r5. Detector không chậm: cửa sổ đầu tiên có lời gọi AI đã vượt ngưỡng. Cái chậm là **triệu chứng đến muộn**:

- Nhà cung cấp AI chậm suốt 15 phút, nhưng chỉ khi có giảng viên gửi yêu cầu AI thì mới có lời gọi để đo.
- Mỗi lời gọi kéo dài khoảng 33 giây và chỉ làm 2 cửa sổ vượt ngưỡng. Luật mở sự cố cần 4 cửa sổ, nên phải có hai lời gọi gần nhau.

Ví dụ r2: yêu cầu AI đầu tiên đến ở giây 41 và gọi AI hai lần liền. Chuỗi cửa sổ vượt bắt đầu ở giây 64, cộng 85 giây (4 cửa sổ và thời gian chờ dữ liệu) thành 149. Ở r4, yêu cầu đầu tiên tới giây 320 mới đến, chuỗi bắt đầu ở 349, nên phát hiện ở 434.

**Chưa kiểm:** vì sao đổi seed lại làm yêu cầu AI đầu tiên đến sớm hay muộn, và vì sao có yêu cầu gọi AI một lần, có yêu cầu gọi hai lần.

### 2.5. SimpleRCA và BARO ở C3

Hai phương pháp này đúng hay trượt ở C3 không do tín hiệu của lỗi. SimpleRCA đếm cảnh báo, mà 7–10 service có cảnh báo nhiễu, nên số của `ai` bị lấn; nó chỉ đúng ở r4, khi `ai` tình cờ có 10 cảnh báo. BARO đúng ở r2, r3 vì CPU của `ai` lệch mạnh nhất, không vì độ trễ của nhà cung cấp AI.

## 3. Task-03: phân tích lỗi C2, C4, C6 và các điều kiện suy giảm (PR #155)

### 3.1. Run C4 "mất sự cố" khi thiếu trace hoặc log

Ở `keep10`, `drop-t` và `drop-l`, run C4 r2 bị tính là "không phát hiện được". Thật ra detector **vẫn thấy** lỗi đúng lúc. Chuyện xảy ra như sau.

**Bước 1: thiếu dữ liệu làm detector nhạy hơn.** Khoảng 5 phút trước khi lỗi bật, độ trễ `gateway → identity` tăng nhẹ, điểm metric lên tới 4,85, còn trace và log bằng 0. `fused` lấy trung bình của các loại dữ liệu **đang có**, và so với ngưỡng 1,769:

- đủ ba loại: 4,85 / 3 = 1,62, dưới ngưỡng, không báo;
- thiếu một loại: 4,85 / 2 = 2,42, vượt ngưỡng, báo.

**Bước 2: sự cố bị mở sớm rồi nuốt luôn lỗi thật.** Tính theo giây, lấy lúc lỗi bật là 0 (trường hợp `drop-t`, `drop-l`; `keep10` mở ở −211):

```text
 −226                −166        0          89
  │ sự cố giả mở      │ kết thúc  │ lỗi bật   │ đợt bất thường của lỗi thật mở
  └───────────────────┘           │           │
                      └── cách 255 giây ──────┘   < 300 giây → gộp làm một
```

Luật gộp nói rằng hai đợt cách nhau không quá 300 giây thì thuộc cùng một sự cố. Sự cố gộp có thời điểm phát hiện **trước** khi lỗi bật, nên bị chấm là báo nhầm, còn lỗi thật thành "bỏ sót". Khi đó mọi phương pháp khoanh vùng đều trượt run này, vì không có sự cố nào để khoanh.

**Kiểm chéo.** Run C3 r2 dùng cùng seed nên có đúng biến động đó. Nhưng đợt của lỗi C3 mở muộn hơn, ở giây 149, cách 315 giây, quá 300 nên không bị gộp. Cơ chế này cũng giải thích trọn số incident thừa tăng thêm ở ba điều kiện: từ 2 lên 5 (`keep10`) và lên 7 (`drop-t`, `drop-l`).

Biến động trước lỗi lặp lại y hệt ở hai run cùng seed, nên nó gắn với lịch tải. Nguyên nhân sâu hơn chưa kiểm.

### 3.2. Mất metric (`drop-m`)

Trong bộ tín hiệu của detector, trace và log mỗi bên chỉ đóng góp **một** tín hiệu: tỉ lệ lỗi. Mọi tín hiệu độ trễ đều tính từ metric. Tín hiệu "service im lặng" cũng vậy, vì nó suy từ bộ đếm CPU.

Hệ quả: mất metric thì mọi sự cố chỉ làm chậm mà không gây lỗi trở nên vô hình. Đó là toàn bộ C3, C4 và ba run C2 thường. Detector chỉ còn mở được 5/16 sự cố: 4 run C6 và run C2 cao điểm, là những run có log lỗi.

Ở C6 khi mất metric, engine gần như mất chỗ dựa. `identity` chỉ còn điểm V, tổng 0,067. Nó đúng hay sai tùy vào việc có service khác tự phát sinh lỗi hay không: ở r2 nó thua `ai-worker` (0,533), ở r5 thua `course` (0,767). `base-manual-auto` vẫn đúng hai run này nhờ đọc trace.

### 3.3. `base-manual-auto` trượt C6 cao điểm khi mất trace

Không có trace, `base-manual-auto` nhìn dashboard theo luật: có service nào có lỗi thì xếp theo **tỉ lệ lỗi**, không thì xếp theo **độ trễ**. Ở run cao điểm này, `course` có tỉ lệ lỗi rất nhỏ, 0,63%, đủ để chuyển sang ô tỉ lệ lỗi. `identity` đang bị đóng băng nên không trả lời gì, và tỉ lệ lỗi của nó là 0.

Đây là cặp bất đồng duy nhất của E3 ở `drop-t`. Nó cho thấy một điểm yếu trong luật chọn ô dashboard của cách thủ công, không cho thấy engine bền hơn nói chung.

### 3.4. P của C6 ở validation không "mong manh"

Trước khi thi, nhóm lo rằng P = 1 của C6 ở validation chỉ đúng nhờ may: triệu chứng ở `gateway` lệch đúng 15 giây, vừa bằng mức lệch cho phép của mũi tên **sync** (lời gọi trực tiếp).

Phát lại cho thấy còn một đường khác: mũi tên **auth** (xin token), cho phép lệch tới 90 giây, và cũng cho đúng giá trị đó. Vậy P không phụ thuộc vào mép 15 giây. Các giá trị này lấy từ phát lại; riêng vế "nếu mũi tên sync không đạt thì P vẫn bằng 1" là suy luận theo luật trong code. Case study C6 từng viết sai loại mũi tên của đường được ghi, và đã sửa.

### 3.5. C2

Cả 4 run C2 đúng với khoảng cách rộng: `course` được 0,767–1,000, hạng 2 không quá 0,504. Điểm khác thường duy nhất là P = 0 ở r3 và r4. Lý do: triệu chứng duy nhất nằm ở chính `course`, nên không có nơi nào khác để giải thích.

### 3.6. Dấu hiệu lỗi cài đặt ở SimpleRCA

SimpleRCA báo cảnh báo khi một giá trị lệch quá 2 lần độ lệch chuẩn. Có những chuỗi đứng yên, nhưng máy tính lưu số thập phân không chính xác tuyệt đối, nên giá trị khi là 0,00475, khi là 0,004749999999999999. Độ lệch chuẩn vì thế cực nhỏ nhưng khác 0, và một cửa sổ hoàn toàn bình thường cũng bị coi là lệch. Ở điều kiện đủ dữ liệu, 25 trong 628 cảnh báo chỉ có vì lý do này.

**Xử lý thế nào.** Bản đăng ký có luật cho lỗi cài đặt rõ ràng: chạy lại toàn bộ phần bị ảnh hưởng và báo sai lệch. Ngày 07/12/2026 Bách quyết ghi thành sai lệch **đã đo**, không chạy lại, với điều kiện không kết luận nào đổi. Điều kiện đó được kiểm ở cả 7 điều kiện dữ liệu (riêng 6 điều kiện suy giảm cần thêm 82 lần phát lại): bỏ các cảnh báo do sai số thì không run nào đổi đúng/sai ở Top-1 hay Top-3. Chỉ hạng của đáp án tốt lên một bậc ở vài run C6 và C4.

## 4. Task-04: findings, giới hạn, Gate M5 (PR #156)

### 4.1. Tài liệu findings

[`final-test-findings-v1`](../architecture/final-test-findings-v1.md) là nguồn cho chương kết quả của báo cáo. Nó tách ba loại kết luận, và khi trả lời hội đồng cũng phải tách như vậy:

| Loại | Gồm | Được nói tới đâu |
| --- | --- | --- |
| **Đăng ký** (mục 2, 3) | E1–E5 theo đúng phép kiểm đã chốt | "Đạt", hoặc "không đủ bằng chứng để kết luận khác biệt"; E1, E4 chỉ mô tả |
| **Mô tả** (mục 4) | Thời gian, độ ổn định, case study, các điều kiện E3 còn lại | Kể số, không kết luận |
| **Khám phá** (mục 5) | 14 finding về cơ chế, như mục 2 và 3 của file này | "Trên đúng các run này, cơ chế là…", kèm mức bằng chứng |

Mục 6 có 36 giới hạn, mục 7 có 15 sai lệch.

### 4.2. Tám giới hạn dễ bị hỏi nhất

1. **16 run không độc lập (L5).** 12 run dùng cùng một kế hoạch tải, chỉ khác seed; 4 run cao điểm dùng chung cả kế hoạch lẫn seed. Phép kiểm giả định các run độc lập, nên p và khoảng tin cậy có thể đẹp hơn thực tế.
2. **Mẫu nhỏ (L6).** Với 16 cặp, phép kiểm chỉ thấy khác biệt lớn.
3. **Engine được phát triển trên cùng bốn case (L8).** Test kiểm xem kết quả có lặp lại trên run mới của đúng bốn case đó không. Nó không kiểm khả năng xử lý loại lỗi mới.
4. **C3 dựa trên một tín hiệu (L9).**
5. **C6 dễ (L18).** Danh sách xếp hạng cố định cũng đúng 4/4.
6. **Ngày log trùng dữ liệu phát triển (L1, D14).** Kế hoạch tải của 13 run test dùng chung 2/4 ngày log với kế hoạch pilot; 7 run cao điểm trùng 1/4 ngày. Phát hiện ngày 04/12/2026, sau khi chấm và trước khi đọc kết quả. Mức ảnh hưởng chưa đo.
7. **`base-manual-auto` không phải người (L20).** Không có thử nghiệm với người, nên không nói được tiết kiệm bao nhiêu thời gian.
8. **Protocol và bản đăng ký chưa được Đức xác nhận (L19).** Giai đoạn này Bách làm một mình, review bằng agent.

### 4.3. Sai lệch so với kế hoạch đã niêm phong

Không sai lệch nào đổi giả thuyết, phép kiểm, cấu hình hay tập run. Những cái đáng nhớ: chạy bù một lệnh so sánh mà script quên (D1), đo lại thời gian trên máy rảnh (D2), hai câu sai trong tài liệu đã niêm phong (D9, D10), nhiễu số học của SimpleRCA (D12), ngày log trùng (D14).

### 4.4. Gate M5

**Gate M5 đạt**, Bách xác nhận ngày 08/12/2026. Gate hỏi: kết quả có **đủ để trả lời** RQ1–RQ6 và E1–E5, E8 mà không cần thêm tính năng không? Nó không hỏi giả thuyết có đạt không. "Không đủ bằng chứng để kết luận khác biệt" vẫn là một câu trả lời.

## 5. Task-05: đóng băng gói kết quả (PR #157)

**Vì sao cần.** Báo cáo đồ án được viết sau khi có kết quả nhiều tuần. Nếu số trong báo cáo lấy từ đâu cũng được, và file kết quả có thể bị sửa âm thầm, thì không ai chứng minh được báo cáo khớp với bài đã chấm.

**Cách làm.** Gói `final-results-v1` có một file danh mục (manifest) ghi sha256 của từng file. sha256 là dấu vân tay của file: đổi một ký tự thì dấu vân tay khác hẳn.

- 1.321 file của gói: kết quả chấm, bảng, hình, số đo thời gian, dữ liệu case study, giá trị phát lại, khai báo dataset, và các tài liệu kết quả.
- 11 tài liệu nền (bản đăng ký, protocol, báo cáo validation…) và 16 script kiểm bảng cũng được ghi dấu vân tay để biết nguồn trích không đổi.
- 46 dòng nhật ký chạy của 23 run test (22 run cộng run bị ngắt và thay).

Lệnh `python3 freeze_results.py check` tính lại mọi dấu vân tay và chạy các lệnh kiểm bảng; lệch là báo lỗi.

**Luật sau đóng băng** (bản đầy đủ 6 luật ở [README của gói](../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md)):

1. Số liệu, bảng, hình của báo cáo đồ án chỉ lấy từ gói. File giải thích như file này **không** phải nguồn số.
2. Sửa hay thêm bất kỳ file nào trong gói, kể cả sửa chính tả, phải ra phiên bản `final-results-v2` kèm lý do và ghi có đổi số không.
3. Sửa tài liệu nền hay script kiểm bảng cũng phải ra phiên bản mới.
4. Không sửa danh mục cũ, không chạy lại phân tích để thay số.

**Hai điểm cần nhớ.** CI không chạy lệnh kiểm này, vì cấu hình CI không được sửa sau niêm phong; ai review PR phải chạy tay. Tag Git `final-results-v1` chưa tạo, vì tag đẩy lên remote cần Bách đồng ý rõ.

## 6. Khác gì so với kế hoạch

| Kế hoạch | Thực tế | Vì sao |
| --- | --- | --- |
| Mọi giá trị trung gian lấy từ phát lại | Phần detector và dòng thời gian C3 đọc thẳng dữ liệu đã đóng băng; ảnh hưởng nhiễu SimpleRCA là tính lại luật | Không cần chạy lại detector để đọc cửa sổ. Phần tính lại đã khớp từng cảnh báo phát lại |
| Task-04 không chạy lại gì | Phát lại SimpleRCA 82 lần | Để kiểm điều kiện "không kết luận nào đổi" của quyết định về lỗi số học |
| Bản đăng ký: C3 đúng "không do graph" | C3 cần cả E lẫn P | Bản đăng ký tóm tắt sai báo cáo validation |
| Bản đăng ký: P = 1 của C6 ở validation mong manh | Không phụ thuộc mép 15 giây | Mũi tên auth cho lệch 90 giây |
| SimpleRCA cài đúng | Có nhiễu số học nhỏ | Ghi thành sai lệch đã đo; không kết luận nào đổi |
| Có tag Git cho gói kết quả | Chưa tạo | Chờ Bách đồng ý |

## 7. Bộ bằng chứng E1–E8 sau tuần 21

| | Trạng thái |
| --- | --- |
| E1 | Mô tả. Độ trễ C3 đã giải thích: lúc yêu cầu AI đến và luật 4 cửa sổ |
| E2 | Đạt với SimpleRCA, BARO; không đủ bằng chứng với ngưỡng tĩnh, Max anomaly. Cơ chế C3 đã kiểm |
| E3 | Không đủ bằng chứng. Các lần trượt đã có cơ chế: mũi tên async ở C3, luật gộp ở C4 r2, luật chọn ô dashboard ở C6 r5 |
| E4 | Mô tả |
| E5 | Không biến thể nào đạt. Cơ chế của `e5-no-graph`, `e5-evidence-m` ở C3 đã kiểm |
| E6 | Không làm (đối chứng ngoài RCAEval). Ngày 09/12/2026 Bách chốt dừng ở MVP |
| E7 | Không áp dụng (thử nghiệm với người) |
| E8 | Case study C6; nhận định về P ở validation đã kiểm bằng phát lại |

---

## Tóm tắt

- Phát lại có đo: chạy lại đúng code đã niêm phong, chỉ ghi giá trị trung gian khi kết quả trùng bản cũ.
- C3: engine và cách thủ công đúng nhờ cùng luật quy về chủ sở hữu, từ một tín hiệu. Khoảng cách 0,107–0,146 điểm của engine dựa vào P, tức một mũi tên dựng từ 1–3 trace.
- C4 r2 "mất sự cố" là chuyện của detector và luật gộp 300 giây, không phải của khâu khoanh vùng.
- Mất metric thì không còn tín hiệu độ trễ; mọi lỗi chỉ làm chậm thành vô hình.
- Hai cặp bất đồng của E3 đều do chi tiết riêng, không cho thấy engine bền hơn có hệ thống.
- Lỗi số học của SimpleRCA không đổi kết luận nào.
- Gate M5 đạt. Gói `final-results-v1` là nguồn số duy nhất của báo cáo.

## Câu hỏi tự kiểm tra

1. Vì sao phải "phát lại có đo" mà không đọc code rồi tính tay các giá trị trung gian?
   <details><summary>Đáp án</summary>Tính tay dễ lệch với cách code thật sự chạy; case study C6 ở tuần 20 đã có một bảng dựng tay sai. Phát lại chạy đúng code đã niêm phong trên đúng dữ liệu, và chỉ ghi khi kết quả trùng bản đã niêm phong, nên giá trị trung gian là của chính phép tính đã cho điểm.</details>

2. Engine đúng C3 ở 4/4 run test. Vì sao đó không phải bằng chứng năng lực riêng của engine?
   <details><summary>Đáp án</summary>Engine đúng nhờ luật quy lỗi của tài nguyên về chủ sở hữu, từ một tín hiệu duy nhất do <code>ai-worker</code> thấy. <code>base-manual-auto</code> dùng đúng luật đó trên trace và cũng đúng 4/4. Bốn baseline điểm bất thường không có luật đó nên trượt. Không có dấu hiệu nào từ chính <code>ai</code>.</details>

3. Ở `keep10`, engine đúng C3 r2 còn `base-manual-auto` sai. Có nói được "engine bền hơn khi thiếu trace" không?
   <details><summary>Đáp án</summary>Không. Giả thuyết E3 không đạt (b = 1, c = 0). Hơn nữa engine giữ được run đó nhờ một tín hiệu nhỏ không thuộc lỗi (lời gọi <code>ai-worker → ai-postgres</code>), làm điểm của <code>ai-worker</code> còn 0,454. Ở r3–r5, không có tín hiệu đó, engine thua 0,006 điểm.</details>

4. Run C4 r2 không có sự cố khớp ở ba điều kiện suy giảm. Lỗi nằm ở detector hay RCA?
   <details><summary>Đáp án</summary>Ở detector và luật gộp. Đợt của lỗi vẫn được thấy đúng lúc (giây 89). Nhưng một biến động trước lỗi vượt ngưỡng khi thiếu một loại dữ liệu, vì 4,85 chia 2 thay vì chia 3. Nó mở sự cố sớm rồi gộp luôn đợt của lỗi, vì hai đợt chỉ cách 255 giây. Mọi phương pháp RCA đều trượt run này vì không có sự cố nào khớp với lỗi.</details>

5. SimpleRCA có lỗi số học. Vì sao không chạy lại?
   <details><summary>Đáp án</summary>Bách quyết ghi thành sai lệch đã đo, với điều kiện không kết luận nào đổi. Tính lại ở cả 7 điều kiện cho thấy không run nào đổi đúng/sai Top-1 hay Top-3, nên mọi phép kiểm giữ nguyên. Báo cáo nêu rõ cả lỗi lẫn số trước và sau. Nếu có run nào đổi thì điều kiện không còn, và phải đi theo luật lỗi cài đặt của bản đăng ký.</details>

6. Gate M5 "đạt" trong khi E3, E5 không đạt. Có mâu thuẫn không?
   <details><summary>Đáp án</summary>Không. Gate M5 hỏi kết quả có đủ để trả lời mọi câu hỏi nghiên cứu mà không cần thêm tính năng, không hỏi giả thuyết có đạt. "Không đủ bằng chứng để kết luận khác biệt" là một câu trả lời hợp lệ theo luật đăng ký.</details>

7. Sau khi đóng băng, phát hiện một lỗi chính tả trong báo cáo RCA. Sửa thế nào?
   <details><summary>Đáp án</summary>Báo cáo RCA nằm trong gói <code>final-results-v1</code>. Sửa file, commit, rồi chạy <code>freeze_results.py build --version final-results-v2 --changelog …</code>; changelog ghi file, lý do, "không đổi số" và phiên bản trước. Không sửa manifest v1.</details>

8. Hội đồng hỏi: "Tại sao thiếu dữ liệu mà detector lại báo nhiều hơn?"
   <details><summary>Đáp án</summary>Vì <code>fused</code> lấy trung bình các loại dữ liệu đang có. Khi trace và log đều bình thường (điểm 0), chúng kéo trung bình xuống và che bớt một biến động metric nhỏ. Mất một loại thì mẫu số giảm từ 3 còn 2, cùng biến động đó cho 2,42 thay vì 1,62 và vượt ngưỡng 1,769. Đây là một điểm yếu của cách gộp, tìm ra ở tuần 21; code đã niêm phong nên không sửa, mà ghi vào findings.</details>

9. Hội đồng hỏi: "Các em phân tích lỗi sau khi đã xem kết quả, có phải là chọn lời giải thích cho đẹp không?"
   <details><summary>Đáp án</summary>Phần này được ghi rõ là phân tích khám phá, tách khỏi kết quả đăng ký, và không đổi kết luận nào. Mỗi cơ chế có mức bằng chứng: đo trực tiếp, phát lại (kết quả phải trùng bản niêm phong mới được ghi), hoặc suy luận. Nhiều phát hiện còn bất lợi cho engine: C3 chỉ dựa vào một tín hiệu, cặp thắng ở <code>keep10</code> là nhờ tín hiệu không thuộc lỗi, <code>drop-m</code> engine đúng ít hơn cách thủ công 2 run.</details>
