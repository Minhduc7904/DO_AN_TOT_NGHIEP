**Kích thước artifact theo run (MiB; lần lặp 1)**

| Phần | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- |
| Đầu vào: thư mục telemetry của run (gồm feature của campaign) | 22 | 7,315 | 5,048 | 3,906 | 13,280 |
| Output `rq4-full`: tổng | 22 | 7,817 | 5,593 | 4,423 | 13,852 |
| Output: telemetry chép từ đầu vào (trừ feature mới) | 22 | 7,175 | 4,909 | 3,777 | 13,133 |
| Output: feature 30 s | 22 | 0,357 | 0,350 | 0,326 | 0,394 |
| Output: anomaly và incident | 22 | 0,086 | 0,086 | 0,077 | 0,102 |
| Output: kết quả RCA engine | 16 | 0,099 | 0,090 | 0,079 | 0,181 |
| Output: kết quả Ngưỡng tĩnh | 16 | 0,007 | 0,006 | 0,006 | 0,012 |
| Output: kết quả Max anomaly | 16 | 0,007 | 0,007 | 0,006 | 0,012 |
| Output: kết quả SimpleRCA | 16 | 0,017 | 0,016 | 0,013 | 0,034 |
| Output: kết quả BARO | 16 | 0,018 | 0,016 | 0,015 | 0,033 |
| Output: kết quả base-manual-auto | 16 | 0,007 | 0,006 | 0,006 | 0,012 |
| Output: kết quả Earliest anomaly | 16 | 0,007 | 0,007 | 0,006 | 0,012 |
| Output: kết quả Graph-aware simple | 16 | 0,082 | 0,076 | 0,063 | 0,151 |

- Số byte của file thật (protocol mục 19.3). Kết quả RCA chỉ có ở 16 run có incident; run khỏe không có thư mục `results/`.
- Output trùng nội dung bản tham chiếu `work/pipeline/<run>/rq4-full/` (bước kiểm 2), nên kích thước không đổi giữa các lần lặp.
- Nguồn: `raw/rep1/<run>/sizes.json`.
