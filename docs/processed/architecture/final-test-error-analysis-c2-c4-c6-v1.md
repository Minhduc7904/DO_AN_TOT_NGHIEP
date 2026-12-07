# Error analysis C2, C4, C6 và các điều kiện suy giảm trên test v1

> **Task:** `task-03_analyze-c2-c4-c6-and-degradation-errors` (tuần 21), [card](../plan/weekly/week-21_2026-12-20_to_2026-12-26/task-03_analyze-c2-c4-c6-and-degradation-errors.md).
>
> **Trạng thái:** viết ngày 07/12/2026. **Toàn bộ tài liệu là phân tích khám phá** (bản đăng ký mục 6): không đổi engine, config, giả thuyết hay kết luận đăng ký, không kiểm định mới.
>
> **Nguồn số liệu:**
> - Giá trị trung gian của engine, baseline và `base-manual-auto` đến từ phát lại có đo bằng code freeze `599f9a0` (task-01; [README](../../../aiops-platform/training/evaluations/final-test-v1/error-analysis/README.md)); mỗi lần phát lại đã kiểm trùng prediction đã freeze.
> - Incident và cửa sổ `fused` theo điều kiện đọc bằng `error-analysis/degradation.py` từ dữ liệu đã freeze (incident record, `anomalies-fused.parquet`, bảng feature), không gọi code pipeline.
> - Bảng sinh bằng `error-analysis/c246_tables.py` và chép nguyên văn; `c246_tables.py --check` kiểm bảng trong tài liệu này. Số trích từ báo cáo tuần 20 ghi kèm tên bảng.
>
> **Tài liệu liên quan:** [báo cáo robustness và ablation](final-test-robustness-ablation-report-v1.md) mục 2, 3.1, 3.2, 6, 8; [báo cáo RCA](final-test-rca-report-v1.md) mục 2.3, 4; [case study C6](final-test-case-study-c6-v1.md) mục 3.3, 6; [error analysis C3](final-test-error-analysis-c3-v1.md) (cùng cách làm).

## 0. Đọc nhanh

1. **`test-c4-normal-mixed-r2` mất incident ở `keep10`, `drop-t`, `drop-l`:**
   - Không phải vì detector bỏ sót fault: đợt `media` của fault vẫn mở ở giây 89 như `rq4-full`.
   - Lý do là một đợt `gateway` **trước** fault (độ trễ cạnh `gateway → identity` tăng, giây −311 đến −251) vượt ngưỡng khi thiếu trace hoặc log. Điểm `fused` là trung bình các modality có dữ liệu: đủ ba modality thì metric chia 3 (lớn nhất 1,62, dưới ngưỡng 1,769); thiếu một modality thì chia 2 (lớn nhất 2,42).
   - Đợt này mở một incident ở giây −226. Đợt của fault mở 255 s sau khi nó kết thúc, trong `merge_gap` 300 s, nên bị gộp vào (ở `keep10` còn đúng biên cửa sổ tương quan 300 s). Incident gộp có `detected_at` trước fault, nên bị chấm là FP và fault thành FN.
   - Bốn run khác cũng có đợt `gateway` trước fault khi suy giảm (cùng cơ chế, đã đọc cửa sổ), nhưng cách đợt của fault 315–1020 s, nên vẫn có TP riêng. C3 r2 có đợt trước fault giống hệt C4 r2 vì hai run cùng seed 3001; chỉ khác lúc đợt của fault mở (149 so với 89 s).
2. **`rq4-drop-m`:**
   - Ở mức detector: modality trace và log của `fused` mỗi bên chỉ có một tín hiệu tỉ lệ lỗi; mọi tín hiệu độ trễ là metric. Mất metric thì fault chỉ gây chậm (C2 lần lặp 2–4, C3, C4) không còn cửa sổ vượt nào: điểm `fused` lớn nhất trong khoảng fault là 0. Chỉ fault có log lỗi được phát hiện (4 run C6; C2 r5 ở cao điểm). Cửa sổ im lặng cũng mất, vì im lặng được suy từ counter CPU (metric).
   - Engine trượt C6 r2, r5: `identity` mất A, T, P, E (im lặng và cạnh `gateway-identity` đều là metric; cửa sổ log lỗi của chính `identity` chỉ đến sau `detected_at`), chỉ còn V, điểm 0,067. Ở r2 `ai-worker`, ở r5 `course` có cửa sổ lỗi của chính nó và vượt lên. Ở r3, r4 engine đúng chỉ nhờ V (evidence trace và log của chính fault), vì không candidate nào khác có điểm.
   - `base-manual-auto` vẫn đúng vì trace còn đủ.
3. **`base-manual-auto` trượt `test-c6-healthy-spike-r5` ở `drop-t`:** không có trace nên nó lùi về dashboard. Ở run cao điểm này `course` có tỉ lệ lỗi 0,0063 > 0, nên luật chọn panel `error_ratio` thay cho p95. `identity` đang pause có tỉ lệ lỗi 0, nên `course` lên đầu.
4. **SimpleRCA, BARO ở C4, C6:**
   - SimpleRCA ở C6: `identity` im lặng chỉ có 3–6 cảnh báo, ít hơn service nhiễu nhất (7–13).
   - SimpleRCA ở C4: đúng ở r2, r5, khi `media` có 10–11 cảnh báo. Ở r3, r4 `media` chỉ có 3–4: cạnh `media → media-minio` không có lời gọi nào trong 600 s tham chiếu nên luật không xét nó, và các cảnh báo độ trễ của chính `media` cũng không có (chưa kiểm vì sao).
   - BARO: cột CPU hoặc cột của service khác đứng đầu; chỉ đúng C4 r5, nơi `media_latency` lên 438.
5. **P của C6 ở validation:** phát lại run validation trùng prediction.
   - Đường engine ghi cho triệu chứng `gateway` là mũi tên sync, đúng biên 15 s.
   - Graph có cạnh auth `gateway → identity` (quan sát được). Mũi tên auth dung sai 90 s cho cùng giá trị 1. Theo luật đã freeze, P = 1 ở validation vì vậy không phụ thuộc biên 15 s: nhận định của case study đúng.
   - Câu "triệu chứng `gateway` được giải thích qua mũi tên auth" trong case study sai về đường được ghi, nên đã sửa.
6. **C2:** cả 4 run đúng ở engine và `base-manual-auto` với biên rộng, độ trễ 66–82 s. Điểm khác thường duy nhất: P = 0 ở r3, r4, vì triệu chứng duy nhất là chính `course`.

7. **Dấu hiệu lỗi cài đặt ở baseline SimpleRCA (báo Bách, mục 5.1):** luật 2σ so sánh số thực không có dung sai. Chuỗi tham chiếu "hằng" nhưng khác nhau ở chữ số cuối có độ lệch chuẩn cỡ 1e-19, nên một cửa sổ bình thường cũng tạo cảnh báo. Tính lại trên 16 run: 25/628 cảnh báo metric chỉ có do nhiễu này. Bỏ chúng không đổi đúng/sai Top-1 ở run nào, nên kết luận đăng ký `e2-main` không đổi; hạng của root cause đổi ở 3 run C6. Không sửa code. **Bách đã quyết (07/12/2026):** ghi thành sai lệch đã đo, không chạy lại. Trước khi chốt, phép tính lại được mở rộng sang 6 điều kiện E3: không đổi đúng/sai Top-1 hay Top-3 ở run nào (bảng `simplerca-noise-e3`, task-04).

Ngoài mục 7, engine và các baseline còn lại hành xử đúng luật đã freeze. Phát hiện chuyển sang findings ở mục 8.

## 1. Dữ liệu và cách đọc

- **Run:** 16 fault run, 4 mỗi case. Lần lặp 2–4 của `normal-mixed` cùng kế hoạch tải, chỉ khác seed; lần lặp 5 ở cao điểm `healthy-spike` (công bố trước điểm 14). Slot `test-c2-normal-mixed-r4` là run thay (`-rep1`) của campaign, run `test-c2-normal-mixed-s3003-20261203t033850z`.
- **Root cause theo ground truth:**
  - C2: `course`, độ trễ `course → postgres` (200 ± 20);
  - C4: `media`, độ trễ `media`/`media-worker → minio` (300 ± 30);
  - C6: `identity` bị pause.
- **Phát lại** (`error-analysis/out/`):
  - `rq4-full`: 8 phương pháp ở 4 run C4 và 4 run C6; engine và `base-manual-auto` ở 4 run C2;
  - `rq4-drop-m`: engine và `base-manual-auto` ở 4 run C6 và C2 r5;
  - `rq4-drop-t`: engine và `base-manual-auto` ở 4 run C6;
  - run validation C6 (task-01).

  Mọi lần phát lại trùng prediction.
- **Mức detector** (`out/degradation-detector.json`): incident record, nhãn của `rca/<điều kiện>/detection.json` và cửa sổ `fused` của 16 fault run ở 7 điều kiện; thêm cửa sổ `gateway` trước fault của C4 r2 và bảng feature cạnh `media-minio` của C4.
- **Cách đọc:** mỗi điểm ghi cơ chế quan sát được kèm dẫn chứng, rồi chỗ chưa kiểm được. Bốn run mỗi case không đủ để ước lượng tần suất cơ chế.

## 2. Điểm 1: `test-c4-normal-mixed-r2` không có incident matched

Báo cáo robustness mục 3.2 (bảng `e3-e5-detection`): ở `keep10`, `drop-t`, `drop-l`, FN duy nhất là run này, và FP tăng từ 2 lên 5 hoặc 7.

<!-- c246-table:c4r2-incidents -->
**`test-c4-normal-mixed-r2`: incident `fused` theo điều kiện (giây tính từ `fault_start`)**

| Điều kiện | Incident: nhãn, `detected_at`, khóa đầu; các đợt gộp vào incident |
| --- | --- |
| `rq4-full` | tp: phát hiện 89, khóa đầu `edge.duration_p95@media\|media-minio`; đợt (mở lúc): `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |
| `rq4-trace-keep50` | tp: phát hiện 89, khóa đầu `edge.duration_p95@media\|media-minio`; đợt (mở lúc): `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |
| `rq4-trace-keep10` | fp_before_fault: phát hiện −211, khóa đầu `edge.duration_p95@gateway\|gateway-identity`; đợt (mở lúc): `gateway` −211, `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |
| `rq4-log-no-trace-id` | tp: phát hiện 89, khóa đầu `edge.duration_p95@media\|media-minio`; đợt (mở lúc): `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |
| `rq4-drop-m` | không có incident |
| `rq4-drop-t` | fp_before_fault: phát hiện −226, khóa đầu `edge.duration_p95@gateway\|gateway-identity`; đợt (mở lúc): `gateway` −226, `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |
| `rq4-drop-l` | fp_before_fault: phát hiện −226, khóa đầu `edge.duration_p95@gateway\|gateway-identity`; đợt (mở lúc): `gateway` −226, `media` 89, `gateway` 134, `media-worker` 134, `ai-worker` 329, `media-worker` 479 |

- Nhãn của `rca/<điều kiện>/detection.json`: `tp`; `fp_before_fault` là incident có `detected_at` trước `fault_start`.
- Nguồn: `error-analysis/out/degradation-detector.json` (`incidents`).
<!-- /c246-table:c4r2-incidents -->

<!-- c246-table:c4r2-gateway -->
**`test-c4-normal-mixed-r2`: cửa sổ `gateway` trước fault, điểm `fused` (metric/trace/log)**

| Cửa sổ (giây từ `fault_start`) | `rq4-full` | `rq4-trace-keep10` | `rq4-drop-t` | `rq4-drop-l` |
| --- | --- | --- | --- | --- |
| −356 | 0,35 (1,05/0,00/0,00) | 0,35 (1,05/0,00/0,00) | 0,53 (1,05/không/0,00) | 0,53 (1,05/0,00/không) |
| −341 | 0,62 (1,85/0,00/0,00) | 0,93 (1,85/không/0,00) | 0,93 (1,85/không/0,00) | 0,93 (1,85/0,00/không) |
| −326 | 0,64 (1,93/0,00/0,00) | 0,64 (1,93/0,00/0,00) | 0,96 (1,93/không/0,00) | 0,96 (1,93/0,00/không) |
| −311 | 1,42 (4,25/0,00/0,00) | 1,42 (4,25/0,00/0,00) | 2,12 (4,25/không/0,00) **vượt** | 2,12 (4,25/0,00/không) **vượt** |
| −296 | 1,25 (3,75/0,00/0,00) | 1,88 (3,75/không/0,00) **vượt** | 1,88 (3,75/không/0,00) **vượt** | 1,88 (3,75/0,00/không) **vượt** |
| −281 | 1,33 (4,00/0,00/0,00) | 2,00 (4,00/không/0,00) **vượt** | 2,00 (4,00/không/0,00) **vượt** | 2,00 (4,00/0,00/không) **vượt** |
| −266 | 1,62 (4,85/0,00/0,00) | 2,42 (4,85/không/0,00) **vượt** | 2,42 (4,85/không/0,00) **vượt** | 2,42 (4,85/0,00/không) **vượt** |
| −251 | 1,42 (4,25/0,00/0,00) | 2,12 (4,25/không/0,00) **vượt** | 2,12 (4,25/không/0,00) **vượt** | 2,12 (4,25/0,00/không) **vượt** |
| −236 | 0,21 (0,63/0,00/0,00) | 0,31 (0,63/không/0,00) | 0,31 (0,63/không/0,00) | 0,31 (0,63/0,00/không) |
| −221 | 0,25 (0,75/0,00/0,00) | 0,25 (0,75/0,00/0,00) | 0,37 (0,75/không/0,00) | 0,37 (0,75/0,00/không) |
| −206 | 0,49 (1,48/0,00/0,00) | 0,49 (1,48/0,00/0,00) | 0,74 (1,48/không/0,00) | 0,74 (1,48/0,00/không) |
| −191 | 0,49 (1,48/0,00/0,00) | 0,49 (1,48/0,00/0,00) | 0,74 (1,48/không/0,00) | 0,74 (1,48/0,00/không) |

- Ngưỡng `fused` 1,769. Điểm `fused` = trung bình có trọng số bằng nhau của điểm các modality có dữ liệu (`Fused.score`); `không` là modality không có dữ liệu trong cửa sổ.
- Nguồn: `gateway_prefault` của `error-analysis/out/degradation-detector.json`.
<!-- /c246-table:c4r2-gateway -->

<!-- c246-table:prefault-fp -->
**Incident mở trước fault ở các điều kiện suy giảm**

| Run | Điều kiện | Đợt đầu: service, khóa | Điểm `fused` lớn nhất của service trong 150 s tới lúc mở: `rq4-full` → điều kiện | Đợt đầu: mở–kết thúc (giây) | Đợt đầu tiên sau `fault_start` mở lúc | Khoảng cách | Kết quả |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test-c3-normal-mixed-r2 | `rq4-drop-t` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,62 → 2,42 (5 cửa sổ vượt) | −226–−166 | 149 | 315 | tách, fault vẫn TP |
| test-c3-normal-mixed-r2 | `rq4-drop-l` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,62 → 2,42 (5 cửa sổ vượt) | −226–−166 | 149 | 315 | tách, fault vẫn TP |
| test-c4-normal-mixed-r2 | `rq4-trace-keep10` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,62 → 2,42 (4 cửa sổ vượt) | −211–−166 | 89 | 255 | gộp (merge_gap, cửa sổ tương quan), fault thành FN |
| test-c4-normal-mixed-r2 | `rq4-drop-t` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,62 → 2,42 (5 cửa sổ vượt) | −226–−166 | 89 | 255 | gộp (merge_gap), fault thành FN |
| test-c4-normal-mixed-r2 | `rq4-drop-l` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,62 → 2,42 (5 cửa sổ vượt) | −226–−166 | 89 | 255 | gộp (merge_gap), fault thành FN |
| test-c4-normal-mixed-r4 | `rq4-drop-t` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,46 → 2,19 (4 cửa sổ vượt) | −216–−171 | 159 | 330 | tách, fault vẫn TP |
| test-c4-normal-mixed-r4 | `rq4-drop-l` | `gateway`, `edge.duration_p95@gateway\|gateway-identity` | 1,46 → 2,19 (4 cửa sổ vượt) | −216–−171 | 159 | 330 | tách, fault vẫn TP |
| test-c3-healthy-spike-r5 | `rq4-trace-keep10` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −611–−566 | 454 | 1020 | tách, fault vẫn TP |
| test-c3-healthy-spike-r5 | `rq4-drop-t` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −611–−566 | 454 | 1020 | tách, fault vẫn TP |
| test-c3-healthy-spike-r5 | `rq4-drop-l` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −611–−566 | 454 | 1020 | tách, fault vẫn TP |
| test-c4-healthy-spike-r5 | `rq4-trace-keep10` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −938–−893 | 82 | 975 | tách, fault vẫn TP |
| test-c4-healthy-spike-r5 | `rq4-drop-t` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −938–−893 | 82 | 975 | tách, fault vẫn TP |
| test-c4-healthy-spike-r5 | `rq4-drop-l` | `gateway`, `edge.duration_p95@gateway\|gateway-notification` | 1,62 → 2,42 (4 cửa sổ vượt) | −938–−893 | 82 | 975 | tách, fault vẫn TP |

- `correlate` gộp một đợt vào incident trước nếu incident còn mở, hoặc đợt mở không quá `merge_gap_seconds` (300 s) sau lúc kết thúc muộn nhất của incident, hoặc không quá `correlation_window_seconds` (300 s) sau `detected_at` của incident. Script kiểm cột Kết quả khớp luật này, kiểm ở `rq4-full` không cửa sổ nào của service đó vượt trong cùng khoảng, và kiểm số incident trước fault của mỗi điều kiện bằng FP tăng so với `rq4-full` (`summary.pooled.fp` của `rca/<điều kiện>/detection.json`).
- Nguồn: `incidents`, `prefault_windows` của `error-analysis/out/degradation-detector.json`.
<!-- /c246-table:prefault-fp -->

**Cơ chế quan sát được** (phân tích khám phá):

- **Đợt của fault vẫn được thấy.** Ở cả 6 điều kiện có incident (mọi điều kiện trừ `drop-m`), đợt `media` (khóa `edge.duration_p95@media|media-minio`) mở ở giây 89, như `rq4-full`. Detector không bỏ sót fault.
- **Một đợt trước fault vượt ngưỡng khi thiếu một modality.**
  - Giây −311 đến −251, điểm metric của `gateway` lên 3,75–4,85 (tín hiệu chính là độ trễ cạnh `gateway → identity`), còn trace và log bằng 0.
  - `Fused.score` lấy trung bình có trọng số bằng nhau của các modality có dữ liệu. Đủ ba modality thì điểm là metric chia 3, lớn nhất 1,62, dưới ngưỡng 1,769.
  - `drop-t`, `drop-l` bỏ hẳn một modality. Ở `keep10`, một số cửa sổ `gateway` còn dưới 5 span; feature pipeline để `trace_error_rate` rỗng khi số span dưới `MIN_SPANS_FOR_RATE` (5), và đây là tín hiệu trace duy nhất, nên modality trace không có dữ liệu. Khi đó điểm là metric chia 2, lên 1,88–2,42, và 4–5 cửa sổ liên tiếp vượt ngưỡng. Một đợt `gateway` mở ở giây −226 (`keep10`: −211) và kết thúc ở −166.
- **Luật gộp đưa đợt của fault vào incident trước fault.**
  - `correlate` gộp một đợt vào incident trước nếu incident còn mở, hoặc đợt mở không quá `merge_gap_seconds` (300 s) sau lúc incident kết thúc, hoặc không quá `correlation_window_seconds` (300 s) sau `detected_at` của incident. Đợt `media` mở ở giây 89, tức 255 s sau giây −166, nên bị gộp theo `merge_gap`. Ở `keep10` (incident mở ở −211), nó còn đúng biên cửa sổ tương quan: 89 = −211 + 300.
  - Incident gộp có `detected_at` ở giây −226, trước `fault_start`. Luật chấm nhãn nó là `fp_before_fault`, và fault không còn incident nào khác, thành FN.
  - Mọi phương pháp RCA vì vậy miss run này (không có incident matched).
- **Vì sao run này nhạy hơn ba run C4 kia:**
  - C4 r4 và C4 r5 (cùng C3 r2, C3 r5) cũng có đợt `gateway` trước fault khi suy giảm, cùng cơ chế: ở `rq4-full` điểm `fused` lớn nhất của `gateway` trong 150 s trước khi mở là 1,46–1,62, dưới ngưỡng; ở điều kiện suy giảm là 2,19–2,42, vượt. Nhưng đợt của fault mở 315–1020 s sau khi đợt đó kết thúc, quá cả hai khoảng 300 s, nên vẫn có TP riêng.
  - C3 r2 và C4 r2 cùng seed 3001, cùng kế hoạch tải và cùng mốc fault, nên đợt `gateway` trước fault giống hệt (cùng giây, cùng điểm). Chúng chỉ khác ở lúc đợt của fault mở: 149 s ở C3 (job AI đến muộn, error analysis C3 mục 5) so với 89 s ở C4. C3 r5 và C4 r5 (cùng seed 3004) có đợt trước fault ở cùng thời điểm của lịch tải (khoảng giây 590 sau `workload_start`), nhưng fault của hai run bắt đầu ở mốc khác nhau (1200 và 1530 s).
  - C4 r3 không có đợt nào như vậy.
  - Ở C4 r2, đợt tăng độ trễ `gateway → identity` rơi vào khoảng 5 phút trước fault, và fault được thấy nhanh (giây 89).
  - Biến động trước fault vì vậy đến từ lịch tải (cùng seed thì cùng biến động). FN của C4 r2 là trùng thời điểm giữa biến động đó, việc thiếu một modality và luật gộp, không phải tính chất của fault C4.
- **Cùng cơ chế giải thích toàn bộ FP tăng** ở ba điều kiện này: số incident `fp_before_fault` (3 ở `keep10`, 5 ở `drop-t` và `drop-l`) bằng đúng số FP tăng so với `rq4-full` (2 → 5, 2 → 7; bảng `e3-e5-detection`); script kiểm.

**Chưa kiểm được:**
- Nguyên nhân độ trễ `gateway → identity` tăng ở giây −311 đến −251 của C4 r2 (trước fault, không thuộc fault).
- Trace nào bị bớt ở các cửa sổ `gateway` đó (luật chọn trace của `degrade`); tài liệu chỉ đọc cửa sổ sau khi bớt.

## 3. Điểm 2: `rq4-drop-m`

Báo cáo robustness mục 3.1, 3.2: detector chỉ ra incident matched ở 5/16 fault run (bảng `e3-e5-detection`). Engine đúng 3/16 (bảng `e3-deltas-rca-engine`: Top-1 1,000 → 0,188), mất thêm `test-c6-normal-mixed-r2` và `test-c6-healthy-spike-r5` (hạng 2); `base-manual-auto` đúng 5/16 (bảng `e3-deltas-base-manual-auto`: 1,000 → 0,312).

<!-- c246-table:dropm-detection -->
**Cửa sổ `fused` trong khoảng fault: `rq4-full` so với `rq4-drop-m`**

| Run | `rq4-full`: cửa sổ vượt, im lặng; điểm lớn nhất; khóa chính thường gặp | `rq4-drop-m`: như cột trước | Incident matched ở `rq4-drop-m` |
| --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | 86 vượt, 0 im lặng; max 77,40; `service.latency_p95@course` 40, `edge.duration_p95@gateway\|gateway-course` 40 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c2-normal-mixed-r3 | 87 vượt, 0 im lặng; max 76,91; `service.latency_p95@course` 40, `edge.duration_p95@gateway\|gateway-course` 40 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c2-normal-mixed-r4 | 88 vượt, 0 im lặng; max 77,66; `service.latency_p95@course` 40, `edge.duration_p95@gateway\|gateway-course` 40 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c2-healthy-spike-r5 | 82 vượt, 0 im lặng; max 927,25; `edge.duration_p95@course\|course-postgres` 38, `service.log_error_rate@gateway` 32 | 81 vượt, 0 im lặng; max 907,42; `service.log_error_rate@course` 40, `service.log_error_rate@gateway` 40 | có |
| test-c3-normal-mixed-r2 | 17 vượt, 0 im lặng; max 499,76; `edge.duration_p95@ai-worker\|ai-llm-provider` 17 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c3-normal-mixed-r3 | 24 vượt, 0 im lặng; max 499,76; `edge.duration_p95@ai-worker\|ai-llm-provider` 24 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c3-normal-mixed-r4 | 17 vượt, 0 im lặng; max 499,76; `edge.duration_p95@ai-worker\|ai-llm-provider` 16, `edge.duration_p95@ai-worker\|ai-postgres` 1 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c3-healthy-spike-r5 | 14 vượt, 0 im lặng; max 499,76; `edge.duration_p95@ai-worker\|ai-llm-provider` 14 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c4-normal-mixed-r2 | 101 vượt, 0 im lặng; max 101,39; `edge.duration_p95@gateway\|gateway-media` 35, `service.latency_p95@media` 34 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c4-normal-mixed-r3 | 66 vượt, 0 im lặng; max 75,10; `edge.duration_p95@gateway\|gateway-media` 21, `service.latency_p95@media` 21 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c4-normal-mixed-r4 | 69 vượt, 0 im lặng; max 112,64; `service.latency_p95@media` 24, `edge.duration_p95@gateway\|gateway-media` 23 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c4-healthy-spike-r5 | 97 vượt, 0 im lặng; max 108,89; `edge.duration_p95@gateway\|gateway-media` 32, `service.latency_p95@media` 30 | 0 vượt, 0 im lặng; max 0,00; không | không |
| test-c6-normal-mixed-r2 | 42 vượt, 19 im lặng; max 426,69; `telemetry_silent@identity` 19, `service.latency_p95@gateway` 11 | 23 vượt, 0 im lặng; max 155,67; `service.log_error_rate@gateway` 20, `service.log_error_rate@identity` 2 | có |
| test-c6-normal-mixed-r3 | 40 vượt, 19 im lặng; max 422,59; `telemetry_silent@identity` 19, `service.latency_p95@gateway` 12 | 22 vượt, 0 im lặng; max 151,00; `service.log_error_rate@gateway` 20, `service.log_error_rate@identity` 2 | có |
| test-c6-normal-mixed-r4 | 40 vượt, 18 im lặng; max 427,32; `telemetry_silent@identity` 18, `service.latency_p95@gateway` 11 | 22 vượt, 0 im lặng; max 159,33; `service.log_error_rate@gateway` 20, `service.log_error_rate@identity` 2 | có |
| test-c6-healthy-spike-r5 | 43 vượt, 19 im lặng; max 644,15; `telemetry_silent@identity` 19, `service.log_error_rate@gateway` 14 | 24 vượt, 0 im lặng; max 513,00; `service.log_error_rate@gateway` 20, `service.log_error_rate@course` 2 | có |

- Cửa sổ có `window_start` trong `[fault_start, fault_end]`, mọi service, bỏ warmup.
- Nguồn: `fault_windows` của `error-analysis/out/degradation-detector.json`; incident matched: `rca/rq4-drop-m/detection.json`.
<!-- /c246-table:dropm-detection -->

**Cơ chế ở mức detector** (phân tích khám phá):

- **Không còn tín hiệu độ trễ.**
  - Bộ tín hiệu của detector (`SIGNALS` của `anomaly/signals.py`) chỉ có một tín hiệu trace (`service.trace_error_rate`) và một tín hiệu log (`service.log_error_rate`). Mọi tín hiệu độ trễ (`service.latency_p95`, `downstream_latency_p95`, `edge.duration_p95`) và tín hiệu hàng đợi là metric.
  - Ở `rq4-full`, khóa chính của các cửa sổ vượt ở C2, C3, C4 là độ trễ.
  - Ở `drop-m`, 11 run này không có cửa sổ nào vượt trong khoảng fault. Điểm `fused` lớn nhất là 0, vì fault chỉ làm chậm, không tạo lỗi trong trace hay log.
- **Fault có lỗi vẫn được thấy:**
  - 4 run C6: `identity` pause làm `gateway` ghi log lỗi (khóa `service.log_error_rate@gateway`).
  - C2 r5: ở cao điểm, `course` và `gateway` có log lỗi trong khoảng fault, khác ba run C2 `normal-mixed`.
- **Không còn cửa sổ im lặng.** Feature pipeline chỉ gắn `telemetry_silent` khi counter nhịp tim `process_cpu_time_seconds_total` của runtime không tăng, tức cần metric. Ở C6, số cửa sổ im lặng trong khoảng fault giảm từ 18–19 xuống 0.
- Bản đăng ký mục 7 điểm 1 đã nêu trước rằng `drop-m` làm detector không ra incident trên pilot C2. Test lặp lại điều đó cho mọi fault chỉ gây chậm.

<!-- c246-table:dropm-engine -->
**Engine ở C6: `rq4-full` so với `rq4-drop-m`**

| Slot | Điều kiện | `identity`: A, T, P, E, V; điểm | Hạng `identity` | Hạng 1 (nếu khác) | Cửa sổ vượt hoặc im lặng trong cửa sổ phân tích của engine: số, service, `top_key` → candidate nhận |
| --- | --- | --- | --- | --- | --- |
| `test-c6-normal-mixed-r2` | `rq4-full` | A 1,00, T 1,00, P 1,00, E 1,00, V 1,00; 1,000 | 1 | chính `identity` | 2 `ai-worker` `edge.duration_p95@ai-worker\|ai-worker-identity-token` → `ai-worker`; 1 `ai-worker` `service.trace_error_rate@ai-worker` → `ai-worker`; 3 `gateway` `edge.duration_p95@gateway\|gateway-identity` → `identity`; 1 `gateway` `service.log_error_rate@gateway` → không quy; 2 `identity` `telemetry_silent@identity` → `identity` |
| `test-c6-normal-mixed-r2` | `rq4-drop-m` | A 0,00, T 0,00, P 0,00, E 0,00, V 0,67; 0,067 | 2 | `ai-worker` 0,533 (A 1,00, T 1,00, P 0,00, E 0,00, V 0,33) | 2 `ai-worker` `service.trace_error_rate@ai-worker` → `ai-worker`; 4 `gateway` `service.log_error_rate@gateway` → không quy |
| `test-c6-normal-mixed-r3` | `rq4-full` | A 1,00, T 1,00, P 1,00, E 1,00, V 1,00; 1,000 | 1 | chính `identity` | 3 `gateway` `edge.duration_p95@gateway\|gateway-identity` → `identity`; 1 `gateway` `service.log_error_rate@gateway` → không quy; 2 `identity` `telemetry_silent@identity` → `identity` |
| `test-c6-normal-mixed-r3` | `rq4-drop-m` | A 0,00, T 0,00, P 0,00, E 0,00, V 0,67; 0,067 | 1 | chính `identity` | 4 `gateway` `service.log_error_rate@gateway` → không quy |
| `test-c6-normal-mixed-r4` | `rq4-full` | A 1,00, T 1,00, P 0,00, E 1,00, V 1,00; 0,800 | 1 | chính `identity` | 4 `gateway` `edge.duration_p95@gateway\|gateway-identity` → `identity`; 2 `identity` `telemetry_silent@identity` → `identity` |
| `test-c6-normal-mixed-r4` | `rq4-drop-m` | A 0,00, T 0,00, P 0,00, E 0,00, V 0,67; 0,067 | 1 | chính `identity` | 4 `gateway` `service.log_error_rate@gateway` → không quy |
| `test-c6-healthy-spike-r5` | `rq4-full` | A 1,00, T 1,00, P 1,00, E 1,00, V 1,00; 1,000 | 1 | chính `identity` | 3 `course` `edge.duration_p95@course\|course-identity-token` → `course`; 3 `gateway` `edge.duration_p95@gateway\|gateway-identity` → `identity`; 1 `gateway` `service.log_error_rate@gateway` → không quy; 2 `identity` `telemetry_silent@identity` → `identity` |
| `test-c6-healthy-spike-r5` | `rq4-drop-m` | A 0,00, T 0,00, P 0,00, E 0,00, V 0,67; 0,067 | 2 | `course` 0,767 (A 1,00, T 1,00, P 1,00, E 0,00, V 0,67) | 3 `course` `service.log_error_rate@course` → `course`; 4 `gateway` `service.log_error_rate@gateway` → không quy |

- Cửa sổ phân tích của engine kết thúc ở `detected_at`, nên chỉ gồm vài cửa sổ đầu của khoảng fault (bảng trước đếm cả khoảng fault).
- Nguồn: `components`, `combined_scores`, `order`, `windows` của `error-analysis/out/<điều kiện>/<run>/rca-engine/<incident>.json`.
<!-- /c246-table:dropm-engine -->

<!-- c246-table:dropm-identity -->
**`rq4-drop-m` ở C6: cửa sổ vượt của `identity` so với `detected_at` (giây từ `fault_start`)**

| Slot | `detected_at` của incident matched | Cửa sổ `identity` vượt (bắt đầu) | Cửa sổ `gateway` vượt (3 cửa sổ đầu) |
| --- | --- | --- | --- |
| `test-c6-normal-mixed-r2` | 67 | 282, 297 | 12, 27, 42, … |
| `test-c6-normal-mixed-r3` | 65 | 280, 295 | 10, 25, 40, … |
| `test-c6-normal-mixed-r4` | 68 | 283, 298 | 13, 28, 43, … |
| `test-c6-healthy-spike-r5` | 62 | 277, 292 | 7, 22, 37, … |

- Nguồn: `fault_windows.flagged_by_service`, `incidents` của `error-analysis/out/degradation-detector.json` (`rq4-drop-m`).
<!-- /c246-table:dropm-identity -->

**Cơ chế ở engine, 4 run C6** (phân tích khám phá):

- **`identity` mất A, T, P, E.**
  - Ở `rq4-full`, A, T của `identity` đến từ cửa sổ im lặng của nó và từ cửa sổ `gateway` có khóa chính là cạnh `gateway-identity` (luật quy cửa sổ chuyển chúng về `identity`). E đến từ metric cạnh.
  - Ở `drop-m` không còn cửa sổ im lặng. Cửa sổ `gateway` chỉ còn khóa `service.log_error_rate@gateway`, không phải khóa cạnh, nên không quy được về candidate nào. Không có metric cạnh nên E = 0.
  - Không có onset, nên T = 0 và mọi đường giải thích nhận hệ số `no_evidence_factor` 0, tức P = 0.
  - `identity` có cửa sổ log lỗi của chính nó ở `drop-m`, nhưng chúng bắt đầu ở giây 277–298, sau `detected_at` (62–68). Cửa sổ phân tích của engine kết thúc ở `detected_at`, nên không thấy chúng (bảng trên).
  - Chỉ còn V 0,67 từ evidence trace và log, nên điểm `identity` là 0,067.
- **Trả lời câu hỏi của card:** mất `telemetry_silent:identity` là một phần lý do. Lý do đầy đủ là mất mọi tín hiệu metric quy về `identity`: cửa sổ im lặng, cửa sổ `gateway` có khóa cạnh, và metric cạnh.
- **Đúng hay trượt tùy candidate khác có cửa sổ lỗi của chính nó hay không:**
  - r2: `ai-worker` có 2 cửa sổ `service.trace_error_rate@ai-worker`, nên A = T = 1, điểm 0,533.
  - r5: `course` có 3 cửa sổ `service.log_error_rate@course` (A = T = 1, P = 1 vì giải thích được triệu chứng `gateway`), điểm 0,767.
  - r3, r4: không candidate nào khác có cửa sổ, nên `identity` với 0,067 vẫn hạng 1. Đúng ở đây chỉ nhờ V, tức evidence trace và log của chính fault (span lỗi `gateway → gateway-identity`), không nhờ A, T, P, E.
- **`base-manual-auto` đúng cả 4 run:** trace còn đủ. Nó đọc 3 trace có span lỗi tới `gateway-identity` (r5: `course-identity-token`), và owner-map quy cả hai về `identity` (bảng mục 4).

**Chưa kiểm được:** vì sao chỉ C2 r5 có log lỗi trong khoảng fault. Cao điểm làm độ trễ `course → postgres` gây timeout là giả thuyết, chưa đọc log.

## 4. Điểm 3: `base-manual-auto` trượt `test-c6-healthy-spike-r5` ở `drop-t`

<!-- c246-table:manual-c6 -->
**`base-manual-auto` ở C6 theo điều kiện**

| Điều kiện | `test-c6-normal-mixed-r2` | `test-c6-normal-mixed-r3` | `test-c6-normal-mixed-r4` | `test-c6-healthy-spike-r5` |
| --- | --- | --- | --- | --- |
| `rq4-full` | 272 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 245 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 228 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 658 trace lỗi/chậm; span kết luận `course-identity-token` 3; phiếu `identity` 3; hạng 1 `identity` |
| `rq4-drop-m` | 272 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 245 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 228 trace lỗi/chậm; span kết luận `gateway-identity` 3; phiếu `identity` 3; hạng 1 `identity` | 658 trace lỗi/chậm; span kết luận `course-identity-token` 3; phiếu `identity` 3; hạng 1 `identity` |
| `rq4-drop-t` | 0 trace lỗi/chậm → `p95_seconds`: `identity` 0,0476, `media` 0,0234; hạng 1 `identity` | 0 trace lỗi/chậm → `p95_seconds`: `identity` 0,0482, `course` 0,0209; hạng 1 `identity` | 0 trace lỗi/chậm → `p95_seconds`: `identity` 0,0484, `course` 0,0198; hạng 1 `identity` | 0 trace lỗi/chậm → `error_ratio`: `course` 0,0063, `identity` 0,0000; hạng 1 `course` |

- Panel dashboard: `error_ratio` nếu có candidate có tỉ lệ lỗi > 0, không thì `p95_seconds` (`dashboard_metric` của `rca/manual.py`); chỉ xét candidate.
- Nguồn: `examined_traces`, `votes`, `fallback`, `dashboard`, `dashboard_metric` của `error-analysis/out/<điều kiện>/<run>/base-manual-auto/<incident>.json`; hạng 1: `rca/<điều kiện>/base-manual-auto.json`.
<!-- /c246-table:manual-c6 -->

**Cơ chế quan sát được** (phân tích khám phá):

- Ở `drop-t` không còn trace nào. `base-manual-auto` không có phiếu nên lùi về dashboard RED.
- `dashboard_metric` chọn panel `error_ratio` nếu có candidate nào có tỉ lệ lỗi > 0, không thì `p95_seconds`.
  - Ở r2–r4 không candidate nào có lỗi, nên dùng p95. `identity` có p95 cao nhất (khoảng 0,048 s) và đúng.
  - Ở r5 (cao điểm), `course` có tỉ lệ lỗi 0,0063, nên panel đổi sang `error_ratio`. `identity` đang pause có tỉ lệ lỗi 0, nên `course` lên hạng 1 và `identity` hạng 2.
- Engine vẫn đúng ở run này (báo cáo robustness mục 3.1): không có trace thì nó mất P, nhưng còn cửa sổ im lặng, metric cạnh và log.

**Chưa kiểm được:** lỗi của `course` ở r5 có do fault không (ví dụ `course` gọi `identity` lấy token). Lỗi này khớp với cửa sổ `course-identity-token` của r5 ở bảng mục 3, nhưng chưa đọc từng request.

## 5. Điểm 4: SimpleRCA và BARO ở C4, C6

Báo cáo RCA mục 2.3 (bảng `e2-per-case`, hạng từng run ở `rca-per-run`): SimpleRCA và BARO trượt C6 ở cả 4 run; ở C4, SimpleRCA đúng 2/4, BARO 1/4.

<!-- c246-table:simplerca -->
**SimpleRCA ở C4, C6 (`rq4-full`): số cảnh báo theo service**

| Slot | Root cause | Hạng root cause | Top-3 (số cảnh báo) | Cảnh báo của root cause | Số log lỗi theo service |
| --- | --- | --- | --- | --- | --- |
| test-c4-normal-mixed-r2 | `media` | 1 | `media` 11, `course` 7, `media-worker` 7 | 11: `call_count@media\|media-minio`, `cpu_usage@media`, `downstream_latency_p95@media`, `duration_mean@media\|media-minio`, `duration_p95@media\|media-minio`, `duration_p99@media\|media-minio`, `entry_span_p95_ms@media`, `latency_p50@media`, `latency_p95@media`, `latency_p99@media`, `request_rate@media` | không |
| test-c4-normal-mixed-r3 | `media` | 5 | `media-worker` 7, `identity` 6, `course` 6 | 4: `call_count@media\|media-identity-jwks`, `cpu_usage@media`, `memory_usage@media`, `request_rate@media` | không |
| test-c4-normal-mixed-r4 | `media` | 7 | `media-worker` 8, `scheduler-worker` 6, `course` 5 | 3: `call_count@media\|media-identity-jwks`, `cpu_usage@media`, `request_rate@media` | không |
| test-c4-healthy-spike-r5 | `media` | 1 | `media` 10, `ai` 9, `course` 6 | 10: `call_count@media\|media-postgres`, `downstream_latency_p95@media`, `duration_mean@media\|media-minio`, `duration_p95@media\|media-minio`, `duration_p99@media\|media-minio`, `entry_span_p95_ms@media`, `latency_p50@media`, `latency_p95@media`, `latency_p99@media`, `memory_usage@media` | không |
| test-c6-normal-mixed-r2 | `identity` | 3 | `course` 10, `media` 10, `identity` 6 | 6: `call_count@identity\|identity-postgres`, `cpu_usage@identity`, `latency_p50@identity`, `memory_usage@identity`, `request_rate@identity`, `telemetry_silent@identity` | `ai-worker` 1, `gateway` 536 |
| test-c6-normal-mixed-r3 | `identity` | 3 | `course` 8, `media-worker` 6, `identity` 5 | 5: `call_count@identity\|identity-postgres`, `cpu_usage@identity`, `memory_usage@identity`, `request_rate@identity`, `telemetry_silent@identity` | `gateway` 476 |
| test-c6-normal-mixed-r4 | `identity` | 3 | `course` 7, `media-worker` 7, `identity` 5 | 5: `call_count@identity\|identity-postgres`, `cpu_usage@identity`, `memory_usage@identity`, `request_rate@identity`, `telemetry_silent@identity` | `gateway` 446 |
| test-c6-healthy-spike-r5 | `identity` | 6 | `course` 13, `media` 7, `notification-worker` 5 | 3: `call_count@identity\|identity-postgres`, `latency_p50@identity`, `telemetry_silent@identity` | `course` 18, `gateway` 1274 |

- Điểm SimpleRCA = số cảnh báo; `gateway` không là candidate.
- Nguồn: `alerts`, `error_log_counts` của `error-analysis/out/rq4-full/<run>/simplerca/<incident>.json`; hạng: `rca/rq4-full/simplerca.json`.
<!-- /c246-table:simplerca -->

<!-- c246-table:simplerca-minio -->
**SimpleRCA ở C4: dữ liệu `duration_p95` của cạnh tới `media-minio` trong hai đoạn**

| Slot | Đoạn tham chiếu (giây từ `fault_start`) | Cửa sổ phân tích | `media → media-minio` | `media-worker → media-minio` |
| --- | --- | --- | --- | --- |
| test-c4-normal-mixed-r2 | −641–−41 | −41–89 | tham chiếu 2/39 cửa sổ có giá trị (0,005 s); phân tích 6/7 (0,005, 0,850, 0,912 s); cảnh báo `duration_p95` kích hoạt ở `0.9124999999999999` s | tham chiếu 2/39 cửa sổ có giá trị (0,005 s); phân tích 3/7 (0,005, 0,950 s); cảnh báo `duration_p95` kích hoạt ở `0.95` s |
| test-c4-normal-mixed-r3 | −626–−26 | −26–149 | tham chiếu 0/39 cửa sổ có giá trị; phân tích 4/10 (0,850, 0,912 s); không có cảnh báo `duration_p95` | tham chiếu 0/39 cửa sổ có giá trị; phân tích 2/10 (0,950 s); không có cảnh báo `duration_p95` |
| test-c4-normal-mixed-r4 | −616–−16 | −16–159 | tham chiếu 0/39 cửa sổ có giá trị; phân tích 4/10 (0,850 s); không có cảnh báo `duration_p95` | tham chiếu 0/39 cửa sổ có giá trị; phân tích 4/10 (0,950 s); không có cảnh báo `duration_p95` |
| test-c4-healthy-spike-r5 | −648–−48 | −48–82 | tham chiếu 19/39 cửa sổ có giá trị (0,005 s); phân tích 7/7 (0,005, 0,487, 0,700, 0,850 s); cảnh báo `duration_p95` kích hoạt ở `0.004749999999999999` s | tham chiếu 19/39 cửa sổ có giá trị (0,005 s); phân tích 5/7 (0,005, 0,950 s); cảnh báo `duration_p95` kích hoạt ở `0.95` s |

- Cửa sổ 30 s nằm trọn trong đoạn; giá trị là `duration_p95` khác nhau của các cửa sổ có lời gọi. Cảnh báo ghi giá trị của cửa sổ phân tích đầu tiên vượt luật, ở thực thể đầu tiên (theo thứ tự) của (owner, bảng, cột) vượt luật. Luật metric của SimpleRCA không cảnh báo chuỗi không có giá trị ở đoạn tham chiếu hoặc ở cửa sổ phân tích (`rules.metric` của `configs/simplerca-v1.json`); script kiểm không có cảnh báo nào khi thiếu dữ liệu.
- Nguồn: `minio_edges` của `error-analysis/out/degradation-detector.json` (bảng `edge_windows` của feature 30 s); đoạn và cảnh báo: `windows`, `alerts` của `error-analysis/out/rq4-full/<run>/simplerca/<incident>.json`.
<!-- /c246-table:simplerca-minio -->

<!-- c246-table:baro -->
**BARO ở C4, C6 (`rq4-full`): cột metric có điểm cao nhất**

| Slot | Root cause | Hạng root cause | 3 cột điểm cao nhất | 3 cột cao nhất của root cause | Cột của dependency bị fault |
| --- | --- | --- | --- | --- | --- |
| test-c4-normal-mixed-r2 | `media` | 9 | `ai-worker_cpu` 128,6; `ai_cpu` 44,4; `scheduler_cpu` 17,2 | `media_cpu` 4,54; `media_latency` 2,18; `media_dep-workload@media-postgres` 1,40 | `media_dep-workload@media-minio` 1,20; `media_dep-latency-90@media-minio` 0,90; `media-worker_dep-latency-90@media-minio` 0,90; `media-worker_dep-workload@media-minio` 0,40 |
| test-c4-normal-mixed-r3 | `media` | 2 | `ai-worker_cpu` 145,9; `media_cpu` 37,3; `media-worker_cpu` 16,9 | `media_cpu` 37,31; `media_mem` 1,26 | không có |
| test-c4-normal-mixed-r4 | `media` | 2 | `media-worker_cpu` 33,6; `media_cpu` 21,2; `scheduler_cpu` 13,5 | `media_cpu` 21,23; `media_mem` 1,69; `media_dep-workload@media-postgres` 1,00 | không có |
| test-c4-healthy-spike-r5 | `media` | 1 | `media_latency` 438,4; `scheduler-worker_cpu` 17,0; `ai-worker_cpu` 14,6 | `media_latency` 438,40; `media_dep-workload@media-postgres` 7,00; `media_workload` 3,00 | `media_dep-workload@media-minio` 1,20; `media_dep-latency-90@media-minio` 0,75; `media-worker_dep-workload@media-minio` 0,40 |
| test-c6-normal-mixed-r2 | `identity` | 8 | `ai-worker_cpu` 95,0; `course_latency` 11,6; `course_mem` 7,7 | `identity_dep-workload@identity-postgres` 3,75; `identity_workload` 3,33; `identity_mem` 2,76 | (không có dependency) |
| test-c6-normal-mixed-r3 | `identity` | 7 | `ai-worker_cpu` 60,7; `media-worker_cpu` 9,7; `scheduler-worker_cpu` 9,4 | `identity_mem` 3,58; `identity_dep-workload@identity-postgres` 3,29; `identity_workload` 2,77 | (không có dependency) |
| test-c6-normal-mixed-r4 | `identity` | 9 | `course_latency` 11,4; `scheduler-worker_cpu` 9,8; `course_mem` 8,8 | `identity_dep-workload@identity-postgres` 2,59; `identity_cpu` 2,49; `identity_workload` 2,46 | (không có dependency) |
| test-c6-healthy-spike-r5 | `identity` | 9 | `course_dep-latency-90@course-identity-token` 100,0; `course_dep-latency-90@course-postgres` 20,3; `ai-worker_cpu` 9,7 | `identity_latency` 1,00; `identity_dep-latency-90@identity-postgres` 0,37; `identity_workload` −0,10 | (không có dependency) |

- Điểm service của BARO là điểm cao nhất trong các cột của service.
- Nguồn: `metric_scores` của `error-analysis/out/rq4-full/<run>/baro/<incident>.json`; hạng: `rca/rq4-full/baro.json`.
<!-- /c246-table:baro -->

**Cơ chế quan sát được** (phân tích khám phá):

- **SimpleRCA ở C6.**
  - Điểm là số cảnh báo theo service. `identity` bị pause nhận một cảnh báo im lặng, cộng vài metric lệch trước khi dừng: tổng 3–6.
  - Service nhiều cảnh báo nhất (`course`, `media`, `media-worker`) có 7–13 cảnh báo, nên `identity` đứng hạng 3–6.
  - Log lỗi tập trung ở `gateway` (446–1274 log), nhưng `gateway` không là candidate. Ở r5, `course` có 18 log lỗi, thêm một cảnh báo cho `course`.
- **SimpleRCA ở C4.**
  - Đúng ở r2, r5: `media` có 10–11 cảnh báo, gồm `duration_mean/p95/p99` của cạnh `media → media-minio`, các cột độ trễ của chính `media` (`latency_p50/p95/p99`, `downstream_latency_p95`) và luật p95 span vào.
  - Ở r3, r4 `media` chỉ có 3–4 cảnh báo nhiễu, hạng 5, 7. Thiếu hai nhóm:
    - cạnh `media → media-minio` **không có lời gọi nào** trong 600 s tham chiếu (0/39 cửa sổ có giá trị), và luật metric không cảnh báo chuỗi không có giá trị ở đoạn tham chiếu;
    - các cảnh báo độ trễ của chính `media` và luật span vào cũng không có (chưa kiểm vì sao).
  - Cạnh minio không phải yếu tố quyết định ở r2: bỏ 3 cảnh báo của cạnh này, `media` còn 8, vẫn trên `course` và `media-worker` (7).
  - Ở r5, cảnh báo `duration_p95` của cạnh minio ghi giá trị kích hoạt `0.004749999999999999` s, một cửa sổ bình thường trước fault, lệch khỏi trung bình tham chiếu chỉ do nhiễu dấu phẩy động (mục 5.1). Cửa sổ sau đó có 0,70 s và vẫn vượt luật, nên cảnh báo này không phải chỉ do nhiễu (không nằm trong bảng mục 5.1).
  - Quan sát: SimpleRCA đúng ở hai run có lời gọi minio trong đoạn tham chiếu và có cảnh báo độ trễ của `media`. Bốn run không đủ để nói yếu tố nào quyết định.
- **BARO ở C6:** cột đứng đầu là CPU của `ai-worker` (r2, r3), độ trễ `course` (r4) và độ trễ dependency `course → course-identity-token` (r5). Các cột của `identity` có điểm tối đa 3,75, nên nó hạng 7–9.
- **BARO ở C4:**
  - Chỉ đúng r5, nơi `media_latency` có điểm 438,4.
  - Ở r2–r4 cột đứng đầu là CPU (`ai-worker_cpu`, `media-worker_cpu`); cột cao nhất của `media` là `media_cpu` (4,54–37,31), và `media` hạng 2–9.
  - Cột độ trễ của `media-minio` chỉ có ở r2, r5, đúng hai run có lời gọi minio trước fault (bảng SimpleRCA ở trên), với điểm thấp (0,75–0,90). Ở r3, r4 không có cột nào của `media-minio`.

**Chưa kiểm được:**
- Vì sao ở C4 r3, r4 `media` không có cảnh báo độ trễ của chính nó (`latency_p*`, `downstream_latency_p95`, span vào).
- Vì sao ở r3, r4 BARO không có cột `media-minio`. Có thể cột không đổi trước `inject_time` (không có lời gọi minio) bị RCAEval bỏ, như giả thuyết ở error analysis C3 mục 6; chưa kiểm.
- Vì sao cột độ trễ `media-minio` ở r2, r5 chỉ có điểm 0,75–0,90 dù độ trễ tăng từ 0,005 s lên 0,85–0,95 s. Thống kê robust bên trong `baro()` không lấy được.
- Vì sao `media_latency` chỉ tăng mạnh ở run cao điểm.

### 5.1. Dấu hiệu lỗi cài đặt ở SimpleRCA: cảnh báo do nhiễu dấu phẩy động

<!-- c246-table:simplerca-noise -->
**SimpleRCA (`rq4-full`): cảnh báo metric chỉ có do nhiễu dấu phẩy động**

| Run | Root cause | Cảnh báo chỉ do nhiễu: service, tín hiệu (giá trị kích hoạt) | Top-3: ghi nhận → bỏ cảnh báo nhiễu | Hạng root cause |
| --- | --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | `course` | `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004749999999999999`); `media-worker` `duration_p99@media-worker\|media-postgres` (`0.0049499999999999995`); `media-worker` `downstream_latency_p95@media-worker` (`0.004750000000000001`) | `course`, `media`, `media-worker` → `course`, `media`, `notification-worker` | 1 → 1 |
| test-c3-normal-mixed-r2 | `ai` | `media` `duration_p95@media\|media-minio` (`0.004749999999999999`); `media` `duration_p99@media\|media-minio` (`0.00495`) | `media`, `media-worker`, `course` → `media-worker`, `course`, `media` | 6 → 6 |
| test-c2-normal-mixed-r3 | `course` | `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004750000000000001`); `media-worker` `duration_p99@media-worker\|media-postgres` (`0.0049499999999999995`); `media-worker` `downstream_latency_p95@media-worker` (`0.004750000000000001`) | `course`, `media-worker`, `identity` → `course`, `identity`, `media` | 1 → 1 |
| test-c4-normal-mixed-r3 | `media` | `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004749999999999999`); `media-worker` `duration_p99@media-worker\|media-postgres` (`0.0049499999999999995`) | `media-worker`, `identity`, `course` → `identity`, `course`, `media-worker` | 5 → 5 |
| test-c6-normal-mixed-r3 | `identity` | `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004750000000000001`); `media-worker` `duration_p99@media-worker\|media-postgres` (`0.0049499999999999995`); `media-worker` `downstream_latency_p95@media-worker` (`0.004750000000000001`) | `course`, `media-worker`, `identity` → `course`, `identity`, `notification` | 3 → 2 |
| test-c3-normal-mixed-r4 | `ai` | `media` `duration_p95@media\|media-minio` (`0.004750000000000001`); `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004750000000000001`) | `ai`, `course`, `ai-worker` → `ai`, `course`, `ai-worker` | 1 → 1 |
| test-c6-normal-mixed-r4 | `identity` | `media-worker` `duration_p95@media-worker\|media-postgres` (`0.004750000000000001`); `media-worker` `duration_p99@media-worker\|media-postgres` (`0.0049499999999999995`); `media-worker` `downstream_latency_p95@media-worker` (`0.004750000000000001`) | `course`, `media-worker`, `identity` → `course`, `identity`, `media-worker` | 3 → 2 |
| test-c3-healthy-spike-r5 | `ai` | `media` `duration_p95@media\|media-minio` (`0.004749999999999999`); `media` `duration_p99@media\|media-minio` (`0.00495`) | `course`, `media`, `ai-worker` → `course`, `ai-worker`, `media-worker` | 9 → 9 |
| test-c6-healthy-spike-r5 | `identity` | `media` `duration_p95@media\|media-minio` (`0.004749999999999999`); `media` `duration_p99@media\|media-minio` (`0.00495`); `scheduler-worker` `duration_p95@scheduler-worker\|scheduler-postgres` (`0.00475`); `scheduler-worker` `duration_p99@scheduler-worker\|scheduler-postgres` (`0.0049499999999999995`); `scheduler-worker` `downstream_latency_p95@scheduler-worker` (`0.00475`) | `course`, `media`, `notification-worker` → `course`, `media`, `notification-worker` | 6 → 5 |

- 16 fault run, 628 cảnh báo metric, 25 cảnh báo chỉ do nhiễu; số run đổi đúng/sai ở Top-1 khi bỏ chúng: 0.
- Tính lại luật metric từ feature 30 s, không phải phát lại; mỗi cảnh báo đã ghi được kiểm khớp phép tính lại (cùng thực thể, cùng giá trị kích hoạt) trước khi so. "Chỉ do nhiễu": không còn vượt khi thêm dung sai tương đối 1e-09.
- Nguồn: `error-analysis/out/simplerca-noise.json` (`simplerca_noise.py`).
<!-- /c246-table:simplerca-noise -->

<!-- c246-table:simplerca-noise-e3 -->
**SimpleRCA: ảnh hưởng của nhiễu dấu phẩy động theo điều kiện E2, E3**

| Điều kiện | Fault run có incident matched | Cảnh báo metric | Chỉ do nhiễu | Run đổi đúng/sai Top-1 | Run đổi đúng/sai Top-3 | Run đổi service hạng 1 | Hạng root cause: trước → sau khi bỏ nhiễu |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `rq4-full` | 16 | 628 | 25 | 0 | 0 | 2 | test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 6 → 5 |
| `rq4-trace-keep50` | 16 | 628 | 25 | 0 | 0 | 1 | test-c4-normal-mixed-r3 5 → 4; test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 6 → 5 |
| `rq4-trace-keep10` | 15 | 584 | 26 | 0 | 0 | 2 | test-c4-normal-mixed-r3 5 → 4; test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 6 → 5 |
| `rq4-log-no-trace-id` | 16 | 628 | 25 | 0 | 0 | 2 | test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 6 → 5 |
| `rq4-drop-m` | 5 | 0 | 0 | 0 | 0 | 0 | không |
| `rq4-drop-t` | 15 | 585 | 26 | 0 | 0 | 1 | test-c4-normal-mixed-r3 5 → 4; test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 6 → 5 |
| `rq4-drop-l` | 15 | 589 | 26 | 0 | 0 | 2 | test-c6-normal-mixed-r3 3 → 2; test-c6-normal-mixed-r4 3 → 2; test-c6-healthy-spike-r5 5 → 4 |

- Cùng phép tính và dung sai với bảng trước. Run không có incident matched là miss ở mọi phương pháp (end-to-end), không có cảnh báo để xét; `rq4-drop-m` không có feature metric nên không có cảnh báo metric.
- Run đổi service hạng 1: service xếp đầu khác đi khi bỏ nhiễu; ở mọi run như vậy cả hai service đều không phải root cause (cột đổi đúng/sai Top-1).
- Nguồn: `runs`, `conditions` của `error-analysis/out/simplerca-noise.json` (`simplerca_noise.py`); cảnh báo đã ghi: `error-analysis/out/<điều kiện>/<run>/simplerca/<incident>.json`.
<!-- /c246-table:simplerca-noise-e3 -->

- **Hiện tượng.** `metric_alert` cảnh báo khi `|x − mean| > k_sigma × std` (k_sigma 2) hoặc `x > P95`, so sánh số thực không dung sai. Nhiều chuỗi độ trễ cạnh có giá trị bằng nhau về ý nghĩa (0,00475 s, là bucket của histogram) nhưng khác ở chữ số cuối do phép tính percentile: 0,00475, 0,004749999999999999, 0,004750000000000001. Độ lệch chuẩn của đoạn tham chiếu khi đó cỡ 1e-19, nên một cửa sổ bình thường lệch 1e-18 cũng "vượt 2σ".
  - Config ghi luật "std = 0 thì mọi giá trị khác mean là vượt" (`rules.metric` của `simplerca-v1.json`). Ý đồ là chuỗi hằng thì mọi thay đổi là bất thường; nhiễu dấu phẩy động làm "khác" xảy ra cả khi không có thay đổi.
- **Mức ảnh hưởng** (tính lại luật từ feature, không phải phát lại; mỗi cảnh báo đã ghi được kiểm khớp phép tính lại trước):
  - 25/628 cảnh báo metric trên 16 fault run chỉ có do nhiễu, chủ yếu ở `media`, `media-worker`, `scheduler-worker` (cạnh tới postgres và minio, độ trễ 0,00475 s).
  - Bỏ chúng, không run nào đổi đúng/sai ở Top-1. Kết luận đăng ký `e2-main` (SimpleRCA: b = 9, c = 0, đạt) không đổi.
  - Hạng của root cause đổi ở 3 run C6: r3, r4 từ 3 lên 2, r5 từ 6 lên 5. MRR mô tả của SimpleRCA ở C6 vì vậy hơi thấp hơn khi có nhiễu.
- **Xử lý:** không sửa code, không chạy lại (bản đăng ký mục 6, 12). Theo card, đây là dấu hiệu lỗi cài đặt nên ghi lại và **báo Bách**:
  - nếu coi là lỗi cài đặt rõ ràng, bản đăng ký mục 12 yêu cầu bump version, chạy lại phần bị ảnh hưởng (SimpleRCA ở E2, E3) và viết `final-test-preregistration-v2`; đó là thay đổi phạm vi và chặn task-05;
  - nếu coi là giới hạn của luật đơn giản đã đăng ký, ghi vào giới hạn và sai lệch của task-04.

  **Quyết định (07/12/2026, sau khi PR task-03 merge):** Bách giao agent chọn hướng tốt nhất; chọn hướng thứ hai, có điều kiện: phép tính lại phải cho thấy không có kết luận nào đổi ở cả E3. Task-04 phát lại SimpleRCA ở 6 điều kiện E3 (mọi fault run có incident matched, trùng prediction) và tính lại như trên (bảng `simplerca-noise-e3`): không run nào đổi đúng/sai Top-1 hay Top-3 ở điều kiện nào, nên không phép kiểm hay delta Top-1 nào của E2, E3 đổi. Hạng của root cause tốt lên 1 bậc ở 3 run C6 mọi điều kiện (trừ `drop-m`) và ở C4 r3 trong `keep50`, `keep10`, `drop-t`; vì vậy MRR mô tả của SimpleRCA thấp hơn một chút so với khi không có nhiễu. Ghi thành sai lệch đã đo ở [findings](final-test-findings-v1.md) mục 7; không chạy lại, không `final-test-preregistration-v2`.

  Phần giải thích SimpleRCA ở mục này đọc số cảnh báo như đã ghi; ước lượng ảnh hưởng ở trên là phân tích khám phá.

## 6. Điểm 5: P của C6 ở validation

Case study C6 mục 3.3 dựng lại từ code rằng mũi tên auth `identity → gateway` (dung sai 90 s) cũng có ở run validation. Nếu vậy, P = 1 ở validation không phụ thuộc biên 15 s như rca-engine-validation-report-v1 mục 4.1 và bản đăng ký mục 7 điểm 2 đã ghi.

<!-- c246-table:validation-p -->
**P(`identity`) ở C6: run validation so với run test của case study (`rq4-full`)**

| Run | Triệu chứng: a(u), onset | Onset `identity` | Đường tốt nhất từ `identity`: giá trị, loại mũi tên | Cạnh `gateway → identity` trong graph | Mũi tên `identity → gateway`: dung sai | P(`identity`) |
| --- | --- | --- | --- | --- | --- | --- |
| validation C6 | `gateway` a 0,990, onset 21:56:15; `identity` a 1,000, onset 21:56:45 | 21:56:30 | `gateway`: 1,00 qua sync | auth (quan sát), sync (quan sát) | auth 90 s, sync 15 s | 1,00 |
| test-c6-normal-mixed-r2 | `ai-worker` a 0,990, onset 22:20:00; `gateway` a 0,036, onset 22:19:45; `identity` a 1,000, onset 22:20:15 | 22:20:00 | `ai-worker`: 1,00 qua auth; `gateway`: 1,00 qua sync | auth (quan sát), sync (quan sát) | auth 90 s, sync 15 s | 1,00 |

- Validation phát lại bằng code `599f9a0`, trùng prediction sinh tại `2459c5c`.
- Nguồn: `symptoms`, `onsets`, `explanations`, `graph_edges`, `explaining_arcs`, `path_consistency`, `components` của `error-analysis/out/<đích>/<run>/rca-engine/<incident>.json`.
<!-- /c246-table:validation-p -->

**Kiểm bằng phát lại** (phân tích khám phá; không cần cách thay thế vì phát lại trùng prediction validation):

- **Đường engine ghi lại cho triệu chứng `gateway` là mũi tên sync,** ở cả validation và test.
  - Ở validation, onset của `identity` (21:56:30) đúng bằng onset triệu chứng `gateway` (21:56:15) cộng 15 s, tức đúng biên dung sai của sync.
  - Nhận định "P = 1 nằm đúng biên 15 s" của báo cáo validation vì vậy đúng về đường được ghi.
- **Mũi tên auth `identity → gateway` có ở validation.**
  - Graph của run validation có cạnh auth `gateway → identity`, quan sát được (và có trong thiết kế). `explaining_arcs` có mũi tên auth với prior 1, dung sai 90 s.
  - Đường qua mũi tên này có hệ số thời gian 1, vì 21:56:30 không muộn hơn 21:56:15 + 90 s, và giá trị 1 bằng đường sync. Hai đường hòa; luật phân xử của `explain` (giá trị, độ dài, thứ tự node) giữ đường gặp trước.
- **Kết luận:**
  - P = 1 ở validation không phụ thuộc biên 15 s: nếu mũi tên sync không đạt, đường auth vẫn cho giá trị 1.
  - **Mức bằng chứng:** giá trị trung gian là phát lại; phần "nếu sync không đạt" là suy theo luật `consistency` của code trên các giá trị đã phát lại, không phải một lần chạy với onset khác.
  - Nhận định của case study (P = 1 ở validation không đứng vững về phần biên) được **xác nhận**. Tài liệu đã freeze (báo cáo validation, bản đăng ký) không sửa.
- **Case study đúng và sai ở đâu:**
  - Mọi giá trị số case study dựng lại ở mục 3.3 khớp phát lại: task-01 đã đối chiếu `rq4-full`. Các số mục 6 cũng khớp: `keep10` `identity` 1,000, `ai-worker` 0,522 (T 0,824, V 0); `drop-t` `identity` 0,767.
  - Sai loại mũi tên: case study viết triệu chứng `gateway` "được giải thích qua mũi tên auth". Đường được ghi là sync, mũi tên auth hòa.
  - Case study đã sửa câu đó ở mục 0 và 3.3, ghi rằng phần dựng lại nay đã kiểm bằng phát lại.

## 7. Điểm 6: C2

<!-- c246-table:c2 -->
**C2 ở `rq4-full`: engine và `base-manual-auto`**

| Slot | Độ trễ (s) | Engine hạng 1 (A, T, P, E, V) | Hạng 2 | Mechanism, component | Triệu chứng | Phiếu `base-manual-auto` |
| --- | --- | --- | --- | --- | --- | --- |
| test-c2-normal-mixed-r2 | 66,2 | `course` 0,967 (A 1,00, T 1,00, P 1,00, E 1,00, V 0,67) | `ai` 0,419 | `dependency_latency`, `course-postgres` | `ai-worker`, `course` | `course` 3 |
| test-c2-normal-mixed-r3 | 79,2 | `course` 0,767 (A 1,00, T 1,00, P 0,00, E 1,00, V 0,67) | `media` 0,000 | `dependency_latency`, `course-postgres` | `course` | `course` 3 |
| test-c2-normal-mixed-r4 | 75,1 | `course` 0,767 (A 1,00, T 1,00, P 0,00, E 1,00, V 0,67) | `media` 0,001 | `dependency_latency`, `course-postgres` | `course` | `course` 3 |
| test-c2-healthy-spike-r5 | 81,6 | `course` 1,000 (A 1,00, T 1,00, P 1,00, E 1,00, V 1,00) | `ai-worker` 0,504 | `dependency_latency`, `course-postgres` | `ai-worker`, `course`, `gateway` | `course` 3 |

- Nguồn: `error-analysis/out/rq4-full/<run>/{rca-engine,base-manual-auto}/<incident>.json`; độ trễ: `detection_delay_s` của `degradation-detector.json`.
<!-- /c246-table:c2 -->

Phân tích khám phá:

- Cả 4 run đúng ở mọi phương pháp chính (báo cáo RCA, bảng `e2-per-case`).
- Engine xếp `course` với biên rộng (0,767–1,000 so với hạng 2 ≤ 0,504), `mechanism` `dependency_latency`, component `course-postgres`, khớp ground truth. `base-manual-auto` bỏ 3 phiếu cho `course`.
- **Điểm khác thường duy nhất:** P(`course`) = 0 ở r3, r4. Ở hai run này triệu chứng duy nhất là chính `course`, nên mẫu số của P (triệu chứng của service khác) bằng 0. `course` vẫn hạng 1 nhờ A, T, E.
- Độ trễ phát hiện 66–82 s (báo cáo phát hiện, bảng `e1-per-run`), không có gì bất thường. C2 r5 là run duy nhất ngoài C6 được phát hiện ở `drop-m` (mục 3).

## 8. Chuyển sang findings (task-04)

Mọi mục dưới đây là phân tích khám phá, không đổi kết luận đăng ký.

- **FN của C4 r2 ở `keep10`, `drop-t`, `drop-l` đến từ detector và luật gộp incident, không từ RCA.**
  - `fused` lấy trung bình các modality có dữ liệu, nên thiếu một modality làm một biến động metric trước fault (do lịch tải) vượt ngưỡng. Incident mở trước fault rồi hấp thụ đợt của fault theo `merge_gap` 300 s.
  - Cùng cơ chế giải thích toàn bộ phần FP tăng ở ba điều kiện này. Bằng chứng: incident record và cửa sổ `fused` của 16 run.
- **`drop-m` loại bỏ mọi tín hiệu độ trễ và tín hiệu im lặng:** detector chỉ còn tỉ lệ lỗi trace và log, nên mọi fault chỉ gây chậm không được phát hiện. Bằng chứng: bộ tín hiệu trong code và cửa sổ `fused` của 16 run.
- **Engine ở C6 khi mất metric chỉ còn V** (evidence trace, log của fault), và đúng hay trượt tùy candidate khác có cửa sổ lỗi của chính nó trong cửa sổ phân tích. Bằng chứng: phát lại 4 run C6.
- **`base-manual-auto` lùi về dashboard đổi panel theo luật "có candidate có lỗi"** nên trượt ở run cao điểm C6 khi mất trace. Bằng chứng: phát lại 4 run C6.
- **SimpleRCA ở C4:** đúng ở hai run có lời gọi minio trong đoạn tham chiếu và có cảnh báo độ trễ của `media`; trượt ở hai run không có cả hai (quan sát, chưa tách được yếu tố). Bằng chứng: phát lại và bảng feature.
- **Dấu hiệu lỗi cài đặt ở SimpleRCA** (nhiễu dấu phẩy động trong luật 2σ; mục 5.1): 25/628 cảnh báo, không đổi Top-1, đổi hạng root cause ở 3 run C6. Bách quyết ghi thành sai lệch đã đo (không chạy lại) sau khi task-04 kiểm cả 6 điều kiện E3.
- **P = 1 của C6 ở validation không phụ thuộc biên 15 s** (xác nhận nhận định của case study); đường được ghi là sync đúng biên, mũi tên auth hòa. Bằng chứng: phát lại run validation; phần phản thực tế là suy theo luật. Chuyển vào mục sai lệch và nhận định trước freeze của task-04.

## 9. Giới hạn

- **Bốn run mỗi case**, ba cùng kế hoạch tải: mô tả cơ chế trên đúng các run này, không ước lượng tần suất. Kế hoạch `normal-mixed` test nhóm 1 dùng chung ngày log với kế hoạch pilot dùng để phát triển engine (báo cáo RCA mục 6).
- **Engine phát triển trên pilot cùng bốn case;** luật quy cửa sổ, owner-map và mũi tên auth là luật đã dự kiến.
- **Mức detector đọc từ dữ liệu, không phát lại detector:** incident record và bảng `anomalies-fused.parquet` là output của thủ tục đã freeze, được đọc nguyên trạng; mọi file parquet đọc từ thư mục làm việc được kiểm sha256 với `files_sha256` của `pipeline-manifest.json` đã commit. Cơ chế trung bình modality và luật gộp đọc từ code (`Fused.score`, `correlate`).
- **Ước lượng ảnh hưởng của nhiễu ở SimpleRCA** (mục 5.1) là tính lại luật, không phải phát lại; nó được kiểm khớp từng cảnh báo đã ghi, nhưng phần "bỏ cảnh báo nhiễu" là phản thực tế.
- **Giá trị không lấy được** (thống kê trong `metric_alert` của SimpleRCA, thống kê robust trong `baro()`, cột bị RCAEval bỏ) ghi ở README của `error-analysis/`.

## 10. Tái lập

Từ `aiops-platform/training/evaluations/final-test-v1/error-analysis/`:

```bash
# phát lại: README.md, mục Lệnh (phần task-03)
uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training python degradation.py
python3 c246_tables.py                     # out/c246-tables.md
python3 c246_tables.py --check ../../../../../docs/processed/architecture/final-test-error-analysis-c2-c4-c6-v1.md
```

`degradation.py` cần `~/DATN/final-analysis-v1/work`. `c246_tables.py` chỉ đọc `out/` và `../rca/`.
