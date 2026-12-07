# Tuần 20: đọc kết quả thi thật E1–E5, E8, đo thời gian chạy

> **File này giải thích gì:** sáu task của tuần 20. Đây là lúc lần đầu đọc artifact chấm của 22 run test (sinh ở tuần 19) và viết kết quả theo đúng luật của bản đăng ký trước:
> - phát hiện (E1);
> - khoanh vùng nguyên nhân (E2) và chi phí chẩn đoán (E4);
> - chịu suy giảm dữ liệu (E3) và bỏ từng phần của engine (E5);
> - thời gian chạy và trade-off RQ5;
> - case study C6 (E8).
>
> **Nguồn gốc (canonical):**
>
> - [Tổng quan tuần 20](../plan/weekly/week-20_2026-12-13_to_2026-12-19/weekly-overview.md) và 6 card trong cùng thư mục
> - Báo cáo kết quả: [`final-test-detection-report-v1`](../architecture/final-test-detection-report-v1.md), [`final-test-rca-report-v1`](../architecture/final-test-rca-report-v1.md), [`final-test-robustness-ablation-report-v1`](../architecture/final-test-robustness-ablation-report-v1.md), [`final-test-runtime-report-v1`](../architecture/final-test-runtime-report-v1.md), [`final-test-case-study-c6-v1`](../architecture/final-test-case-study-c6-v1.md)
> - Luật đọc kết quả: [`final-test-preregistration-v1`](../architecture/final-test-preregistration-v1.md) mục 2, 3, 6, 7, 8
> - Bằng chứng: [`../../../aiops-platform/training/evaluations/final-test-v1/`](../../../aiops-platform/training/evaluations/final-test-v1/README.md) (`report/`, `compare/e3-remaining/`, `runtime/`, `case-study-c6/`)
>
> Khi ghi chú này khác tài liệu gốc thì tài liệu gốc đúng.
>
> **Trạng thái tại:** 07/12/2026. Cả 6 task đã merge (PR #145 → #150). Tuần 20 xong phần task; bảng task tuần 21 đã lập (PR #151).

Đọc trước: [`19`](19-week-19-test-campaign-and-analysis.md) (campaign test và thủ tục chấm), [`17`](17-week-19-freeze-and-preregistration.md) mục 5 (bản đăng ký trước: giả thuyết, họ Holm, luật báo cáo).

---

## 0. Đọc nhanh trong một phút

Tuần 19 đã "cho thi" và "thu bài". Tuần 20 là **chấm và công bố điểm**, theo đúng barem đã niêm phong. Mọi bảng kết quả E1–E5 và bảng runtime sinh bằng script từ artifact, có lệnh kiểm; vài bảng mô tả (bảng đặt cạnh validation của báo cáo RCA, các bảng của case study) là viết tay từ file nguồn.

- **Phát hiện (E1):** cả 4 detector phát hiện 16/16 run lỗi, 0 báo động giả trên 6 run khỏe. Độ trễ 62–454 s, C3 chậm nhất. E1 chỉ mô tả, không có phép kiểm.
- **Khoanh vùng (E2):** engine đúng hạng 1 ở 16/16 run.
  - So với SimpleRCA và BARO: **đạt** (b = 9, c = 0, p Holm 0,0156).
  - So với ngưỡng tĩnh và Max anomaly: **không đủ bằng chứng để kết luận khác biệt**. Engine chỉ khác chúng ở 4 run C3, dưới mức tối thiểu 8 cặp.
  - `base-manual-auto` cũng 16/16, đúng ở đúng cùng các run, nên không có dữ liệu để phân biệt hai cách.
- **Chịu suy giảm (E3) và bỏ từng phần (E5):** **không giả thuyết nào đạt**.
  - E3: engine so với `base-manual-auto` khi giữ 10% trace hoặc mất trace có b = 1, c = 0.
  - E5: bỏ graph hoặc chỉ dùng evidence metric làm trượt 4 run C3 (b = 4, p Holm 0,6250).
- **Chi phí (E4):** `base-manual-auto` mở 3–5 artifact, đúng từ artifact thứ 3; engine trả sẵn 2–5 evidence ở hạng 1. Thời gian máy mỗi incident (đo lại trên máy rảnh): engine trung vị 1,20 s, `base-manual-auto` 0,34 s. Không quy đổi thành thời gian người.
- **Case study C6 (E8):** engine và `base-manual-auto` cùng đúng. P = 1, không phải 0 như đã cảnh báo trước. Đọc lại code cho thấy nhận định trước freeze về P ở validation không đứng vững về phần biên 15 s; tuần 21 kiểm lại.
- **Điều cần nói thẳng:** engine chỉ khác bốn baseline dựa trên điểm bất thường ở C3, và ở validation C3 đúng nhờ một luật mà `base-manual-auto` cũng dùng; trên test cơ chế chưa kiểm. Mốc xếp hạng hằng cũng đúng cả 4 run C6.

```text
artifact tuần 19 ─► task-01: script sinh bảng, hình ─► task-02 E1 ─► task-03 E2, E4 ─► task-04 E3, E5 ─► task-05 thời gian ─► task-06 case study C6
                     (test trên dữ liệu dựng tay trước)                                                        (máy rảnh)
```

---

## 1. Task-01: script sinh bảng và hình (PR #145)

**Việc:** viết script đọc JSON đã có và đổi dạng trình bày thành bảng Markdown và hình SVG. Script không tính thống kê mới, không lấy mẫu lại, không import code của pipeline.

- **Viết trước khi xem số:** script được viết và test trên artifact dựng tay (số giả, đúng khuôn), rồi mới chạy trên artifact thật. Bố cục bảng không đổi theo kết quả.
- **Ba lệnh:**
  - `build` sinh bảng và hình;
  - `check` dựng lại bảng từ artifact rồi so với bảng trong tài liệu; bảng chép trong tài liệu nằm giữa hai marker `<!-- table:… -->`;
  - `verify` đọc lại từng ô từ đúng đường dẫn JSON nguồn.
- **Tự dừng khi artifact lạ:** script dừng thay vì in khi artifact khác điều bảng giả định, ví dụ họ Holm khác bản đăng ký, hay số cặp b, c khác số đếm lại.
- 68 test, chạy tay, vì CI chỉ chạy thư mục `tests/` của project.

**Vì sao quan trọng:** bảng kết quả E1–E5 trong báo cáo không chép tay; ai nghi một ô thì chạy `check` hoặc `verify`. Số trong câu chữ và vài bảng mô tả không nằm trong phạm vi `check`; mục "Tái lập" của mỗi báo cáo ghi rõ phần nào.

## 2. Task-02: phát hiện (E1) và độ thực tải (PR #146)

| | Kết quả trên 22 run test |
| --- | --- |
| Phát hiện | Cả 4 detector (`fused`, ngưỡng tĩnh `loose`, robust z, Isolation Forest): 16/16 run lỗi |
| Báo động giả trên run khỏe | 0 ở cả 4 detector (6 run khỏe, 4,29 giờ; đoạn cao điểm 0,5 giờ) |
| Báo động giả trên run lỗi | `fused`, ngưỡng tĩnh, robust z: 2 incident trùng trong khoảng của C3. Isolation Forest thêm 2 incident trước khi fault bật |
| Độ trễ | 62–454 s; C3 chậm nhất, 149–454 s, dao động rộng giữa các lần lặp |
| Độ thực tải học viên | v1 đạt 0/22 run, v2 đạt 21/22 (run trượt là C2 cao điểm, vì lỗi làm 46% phiên dừng sớm) |

- **E1 chỉ mô tả** (bản đăng ký mục 2.1): báo cáo không viết detector nào "tốt hơn".
- **Không phân biệt được `fused` với ngưỡng tĩnh ở báo động giả:** không có báo động giả nào trên run khỏe để so. Khác biệt duy nhất đo được là độ trễ ở 7/16 run (chênh 15–120 s).
- **CI suy biến:** không có báo động giả trên run khỏe và không có run bị bỏ sót, nên CI của báo động giả trên run khỏe ra [0; 0] và CI recall ra [1; 1]. Đó không phải độ chính xác thật.

## 3. Task-03: khoanh vùng (E2), chi phí (E4), độ ổn định (PR #147)

**Top-1 end-to-end trên 16 run lỗi** (mỗi case 4 run):

| Phương pháp | Đúng / 16 | Trượt ở đâu |
| --- | --- | --- |
| RCA engine | 16 | không |
| `base-manual-auto` | 16 | không |
| Ngưỡng tĩnh, Max anomaly, Earliest anomaly, Graph-aware simple | 12 | cả 4 run C3 (xếp `ai-worker` thay vì `ai`) |
| SimpleRCA | 7 | 3 run C3, 2 run C4, cả 4 run C6 |
| BARO | 7 | 2 run C3, 3 run C4, cả 4 run C6 |
| Mốc xếp hạng hằng | 4 | C2, C3, C4 (chỉ đúng C6) |
| Mốc random | 0 | |

- **Họ giả thuyết `e2-main` (m = 4):**
  - đạt so với SimpleRCA và BARO;
  - **không đủ bằng chứng để kết luận khác biệt** so với ngưỡng tĩnh và Max anomaly (b = 4, c = 0, p Holm 0,2500).
- **Engine so với `base-manual-auto`** (mô tả): b = c = 0, không có cặp bất đồng nào để phân biệt hai cách. Câu được dùng là "không đủ bằng chứng để kết luận khác biệt"; **không** viết "ngang", "bằng" hay "tương đương".
- **E4:** `base-manual-auto` mở 3–5 artifact (truy vấn dashboard, trace), kết luận đúng từ artifact thứ 3 ở cả 16 run. Engine trả sẵn 5 evidence ở hạng 1 ở C2, C4, C6, và 2–3 ở C3. Thời gian không lấy từ artifact (đo lúc máy bận) mà từ task-05.
- **Độ ổn định giữa lần lặp:** engine và `base-manual-auto` đúng ở mọi lần lặp; bốn baseline điểm bất thường cũng ổn định (đúng C2, C4, C6, trượt C3). SimpleRCA và BARO đổi kết quả giữa các lần lặp: ở C3 (cả hai) và C4 (SimpleRCA) kể cả giữa các lần lặp chỉ khác seed; BARO ở C4 chỉ đúng ở lần lặp 5 (cao điểm).

## 4. Task-04: chịu suy giảm (E3) và bỏ từng phần (E5) (PR #148)

**E3, giả thuyết chính:** khi chỉ giữ 10% trace (`rq4-trace-keep10`) hoặc mất hẳn trace (`rq4-drop-t`), engine có đúng nhiều hơn `base-manual-auto` không?
- Ở cả hai điều kiện: b = 1, c = 0, p Holm 1,0000, nên **không đủ bằng chứng**. Cần ít nhất 7 cặp bất đồng cùng chiều mới có thể đạt.
- Mô tả: Top-1 của engine và `base-manual-auto` là 0,750 và 0,688 ở `keep10`; 0,688 và 0,625 ở `drop-t`. Hai cách trượt gần như ở cùng các run (chủ yếu C3).

**Top-1 của engine theo điều kiện** (mốc đầy đủ là 1,000):

| `keep50` | `keep10` | `log-no-trace-id` | `drop-m` | `drop-t` | `drop-l` |
| --- | --- | --- | --- | --- | --- |
| 1,000 | 0,750 | 1,000 | 0,188 | 0,688 | 0,938 |

- `drop-m` (mất metric) giảm mạnh nhất. Nguồn chính là detector chỉ còn ra incident ở 5/16 run; engine còn trượt thêm 2 run C6 có incident.
- `drop-l` chỉ mất một run C4, run mà detector không ra incident.

**E5, bỏ từng phần (họ `e5-ablation`, m = 5):** không biến thể nào đạt.
- **Bỏ graph** (`e5-no-graph`) và **chỉ dùng evidence metric** (`e5-evidence-m`): cùng trượt 4 run C3 (b = 4, p Holm 0,6250).
- **Ba biến thể còn lại** (bỏ log, bỏ temporal, đổi detector sang robust z): không đổi run nào.
- **Khác validation:** ở validation, C3 đúng không nhờ graph. Trên test, tắt graph làm C3 trượt; cơ chế để tuần 21.

**Phần chạy bù:** bản đăng ký đòi b, c, CI ở cả 4 điều kiện E3 còn lại, nhưng script đã niêm phong quên gọi lệnh so sánh cho chúng. Task-04 chạy bù đúng lệnh `compare-rca` đã niêm phong trên artifact có sẵn, ghi là **sai lệch so với thủ tục**; p in ra chỉ là mô tả.

**RQ1–RQ4:** cả bốn trả lời là "không đủ bằng chứng" theo luật đăng ký. Số mô tả cho thấy mất trace đi cùng việc C3 trượt, mất metric đi cùng việc detector không ra incident.

## 5. Task-05: thời gian chạy và trade-off RQ5 (PR #149)

**Vì sao đo lại:** thời gian trong artifact tuần 19 đo lúc máy chạy việc khác. Task-05 chạy lại đúng lệnh phân tích `analyze rq4-full` của code đã niêm phong trên 22 run, khi máy không chạy container nào.

- **Luật đo ghi vào card trước lần đo đầu tiên:**
  - 1 lần khởi động, rồi 3 lần lặp × 22 run, thứ tự xoay vòng;
  - chỉ đo khi tải máy dưới ngưỡng.
- **Hai bước kiểm "cùng một phép tính":**
  - thư mục làm việc khớp sha256 đã ghi;
  - output mỗi lần đo trùng nội dung bản đã niêm phong.

  Cả 67 lần đạt.

| Đại lượng (trung vị) | Giá trị |
| --- | --- |
| Toàn lệnh | 55,7 s, peak RSS khoảng 3,0 GiB |
| Kiểm chất lượng / trích feature | 21,2 s / 15,1 s |
| Detector / gom incident | 0,70 s / 0,06 s |
| Bước RCA mỗi run có incident | BARO 14,8 s; engine 1,29 s; Graph-aware 1,09 s; `base-manual-auto` 0,35 s; còn lại dưới 0,3 s |
| E4, mỗi incident | engine 1,20 s; `base-manual-auto` 0,34 s (khác ranh giới đọc file, chỉ tham khảo) |

- **Trade-off RQ5** (mô tả):
  - engine và `base-manual-auto` cùng đúng 16/16;
  - engine đọc nhiều loại dữ liệu nhất và có nhiều trường giải thích nhất (evidence, cơ chế, điểm thành phần, đường lan truyền);
  - `base-manual-auto` có nhật ký thao tác;
  - không phương pháp nào tự học riêng trên dữ liệu train.
- **Giới hạn:**
  - máy dùng chung, swap gần đầy; toàn lệnh lệch trung vị 1,5% giữa 3 lần lặp;
  - robust z và Isolation Forest không đo;
  - chỉ 3 phương pháp ghi thời gian mỗi incident.
- **Review bắt được lỗi thật:** bảng E4 ra rỗng vì một vòng lặp đặt nhầm chỗ; lệnh `check` không phát hiện vì nó so với bảng do chính code lỗi sinh. Sau đó script được thêm bước tự dừng khi dữ liệu thiếu.

## 6. Task-06: case study C6 (E8) (PR #150)

Run chọn trước (không chọn lại theo kết quả): `test-c6-normal-mixed-r2`. Fault: `identity` bị pause 300 s.

- **Phát hiện:** detector `fused` mở incident sau 67,4 s.
- **Engine:** xếp `identity` hạng 1 với điểm tối đa. Hạng 1 có:
  - 5 evidence: `identity` im lặng; trace và log lỗi khi `gateway` gọi `identity`; độ trễ cạnh `gateway → identity` tăng mạnh; trace lỗi khi lấy token dịch vụ;
  - cơ chế `dependency_unavailable`, khớp loại fault.
- **`base-manual-auto`:** mở 2 truy vấn dashboard, rồi 3 trace; cả 3 trace chỉ về `identity`, nên đúng từ artifact thứ 3.
- **P = 1, không phải 0** như bản đăng ký cảnh báo. Ở run này có triệu chứng không quy về `identity`: một cửa sổ của chính `gateway` và lỗi lấy token của `ai-worker`. Cả hai được giải thích qua cạnh auth.
- **Phát hiện phụ (chưa kiểm bằng chạy lại):**
  - cạnh auth với dung sai 90 s cũng có ở run validation;
  - vì vậy nhận định "P = 1 ở validation mong manh vì nằm đúng biên 15 s" không đứng vững về phần biên;
  - không sửa tài liệu đã niêm phong; tuần 21 kiểm bằng chạy lại.
- **Khi suy giảm:** ở `keep10` và `drop-t` cả hai vẫn đúng. Ở `drop-t` engine mất P (không dựng được graph).
- **Giới hạn quan trọng:** mốc xếp hạng hằng cũng đúng cả 4 run C6. Giá trị của case study nằm ở chuỗi evidence và đường truy vết, không ở chuyện đúng sai.

---

## 7. Khác gì so với kế hoạch

| Kế hoạch | Thực tế | Vì sao |
| --- | --- | --- |
| Chỉ đọc artifact, không chạy lại gì | Ba ngoại lệ có ghi lý do: chạy bù `compare-rca` cho 4 điều kiện E3 (task-04); chạy lại `analyze` để đo thời gian (task-05); case study dựng lại luật quy cửa sổ của engine trong `windows.py` để lập bảng cửa sổ (không gọi code engine) | Thủ tục niêm phong quên một lệnh; thời gian tuần 19 đo lúc máy bận |
| Thời gian E4 lấy từ artifact (bản đăng ký mục 2.4) | Lấy từ benchmark trên máy rảnh | Số trong artifact không đại diện |
| Tiêu chí hai cột định tính của RQ5 chốt trước khi task-03 merge | Chốt sau, khi đã thấy E2 | Task-03 merge trước khi task-05 bắt đầu; tiêu chí chỉ dùng config và trường output để giảm chọn theo kết quả |
| Luật đo ghi "gồm khởi động Python" và "`T_base` không gồm đọc file" | Cả hai sai, đã sửa nhãn | Đọc lại code: các bước chạy trong cùng tiến trình; engine và `base-manual-auto` có đọc file trong khoảng đo |
| Bản đăng ký: P của C6 có thể bằng 0, P = 1 ở validation mong manh | Ở run case study P = 1; nhận định "mong manh vì biên 15 s" không đứng vững | Cạnh auth dung sai 90 s; chuyển tuần 21 kiểm |
| Ngày log test rời dữ liệu phát triển | 13 run nhóm 1 trùng 2/4 ngày log với kế hoạch pilot; 7 run cao điểm trùng 1/4 ngày (ngày 40) | Phát hiện sau khi có output (tuần 19); nêu ở báo cáo phát hiện, RCA, robustness và ablation, case study |

## 8. Bộ bằng chứng E1–E8 sau tuần 20

| | Trạng thái |
| --- | --- |
| E1 | Đã báo cáo, mô tả: 4 detector 16/16, 0 báo động giả trên run khỏe |
| E2 | Đã báo cáo: `e2-main` đạt với SimpleRCA, BARO; không đủ bằng chứng với ngưỡng tĩnh, Max anomaly |
| E3 | Đã báo cáo: họ `e3-engine-vs-manual` không đủ bằng chứng; mô tả 6 điều kiện |
| E4 | Đã báo cáo, mô tả: số artifact, số evidence, thời gian máy trên máy rảnh |
| E5 | Đã báo cáo: họ `e5-ablation` không biến thể nào đạt |
| E6 | Target, không làm ở tuần 21 (quyết định trong bảng task tuần 21) |
| E7 | Không áp dụng |
| E8 | Đã viết case study C6 trên run chọn trước |

Sau tuần 21: xem [`21`](21-week-21-error-analysis-and-freeze.md) mục 7.

---

## Tóm tắt

- Tuần 20 đọc artifact chấm của 22 run test lần đầu và viết kết quả đúng luật đăng ký. Mọi bảng kết quả E1–E5 và runtime sinh bằng script có lệnh kiểm.
- E1: 4 detector đều 16/16, 0 báo động giả trên run khỏe; không phân biệt được các detector.
- E2: engine 16/16; đạt so với SimpleRCA, BARO; không đủ bằng chứng so với ngưỡng tĩnh, Max anomaly (chỉ khác ở C3). `base-manual-auto` cũng 16/16.
- E3, E5: không giả thuyết nào đạt. Khi bớt trace, bỏ graph hay chỉ dùng metric, các thay đổi tập trung ở C3; mất metric (`drop-m`) đổi ở cả bốn case.
- E4 và RQ5: `base-manual-auto` mở 3–5 artifact; engine trả sẵn 2–5 evidence; thời gian máy mỗi incident khoảng 1,2 s và 0,34 s.
- E8: case study C6 cho thấy chuỗi evidence của engine. Nó cũng làm lộ một nhận định trước freeze về P có thể sai về phần biên; chuyển tuần 21 kiểm.
- Tuần 21: phân tích lỗi theo case (nhất là C3), viết findings và limitations, kiểm Gate M5, đóng băng gói kết quả.

## Câu hỏi tự kiểm tra

1. E2 "không đủ bằng chứng" so với ngưỡng tĩnh dù engine đúng 16/16 còn ngưỡng tĩnh đúng 12/16. Vì sao?
   <details><summary>Đáp án</summary>Phép kiểm McNemar ghép cặp chỉ dùng các run mà hai phương pháp bất đồng. Ở đây chỉ có 4 cặp (cả 4 ở C3, engine đúng, ngưỡng tĩnh sai), dưới mức tối thiểu 8 cặp để họ 4 giả thuyết sau hiệu chỉnh Holm có thể đạt. Theo luật đăng ký, chỉ được viết "không đủ bằng chứng để kết luận khác biệt".</details>

2. Engine và `base-manual-auto` cùng 16/16. Có được viết "hai cách ngang nhau" không?
   <details><summary>Đáp án</summary>Không. b = c = 0 nghĩa là không có run nào để phân biệt, không phải bằng chứng hai cách như nhau. Bản đăng ký cấm viết "ngang" hay "tương đương".</details>

3. Vì sao thời gian E4 không lấy từ artifact tuần 19?
   <details><summary>Đáp án</summary>Artifact tuần 19 đo lúc máy đang chạy việc khác (có lúc hai việc chồng nhau). Task-05 chạy lại đúng lệnh phân tích của code niêm phong trên máy rảnh, kiểm output trùng bản cũ, rồi mới lấy thời gian. Đây là sai lệch về nguồn số đo, đã ghi.</details>

4. Task-04 chạy thêm `compare-rca` sau niêm phong. Vì sao không phải "sửa sau khi xem kết quả"?
   <details><summary>Đáp án</summary>Bản đăng ký đã yêu cầu báo b, c, CI ở 4 điều kiện đó; chỉ có script niêm phong quên gọi lệnh. Task-04 chạy đúng lệnh đã niêm phong trên artifact có sẵn, không đổi tập run, phương pháp hay config, ghi là sai lệch so với thủ tục, và coi p in ra chỉ là mô tả.</details>

5. Tắt graph làm C3 trượt trên test. Vì sao đó là điểm cần phân tích, không phải kết luận "graph quan trọng"?
   <details><summary>Đáp án</summary>Giả thuyết E5 không đạt (b = 4, p Holm 0,6250), nên không kết luận được. Hơn nữa ở validation C3 đúng không nhờ graph, nên đây là khác biệt so với mẫu đã biết; cơ chế chưa kiểm và thuộc error analysis tuần 21. <b>Cập nhật tuần 21:</b> không khác validation; câu "không do graph" của bản đăng ký là tóm tắt sai, báo cáo validation đã ghi C3 phụ thuộc cả E lẫn P (file 21 mục 2).</details>

6. Mốc xếp hạng hằng đúng cả 4 run C6. Điều đó nói gì về case study C6?
   <details><summary>Đáp án</summary>Đúng hạng 1 ở C6 tự nó không chứng tỏ phương pháp dùng dữ liệu quan sát, vì thứ tự cố định đã đặt <code>identity</code> đầu. Giá trị của case study nằm ở chuỗi evidence, cơ chế và đường truy vết mà engine trả ra, không ở chuyện đúng sai.</details>

7. Bảng E4 của task-05 từng ra rỗng mà lệnh `check` vẫn báo khớp. Vì sao, và đã sửa thế nào?
   <details><summary>Đáp án</summary><code>check</code> so bảng trong tài liệu với bảng do chính script sinh ra, nên khi script sai thì cả hai cùng sai. Review độc lập tính lại từ số đo thô và phát hiện. Đã sửa vòng lặp, và thêm bước script tự dừng khi số lượng dữ liệu khác với số ghi trong chú thích bảng.</details>
