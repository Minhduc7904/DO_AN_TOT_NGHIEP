**Độ ổn định giữa 3 lần lặp của cùng một run**

| Đại lượng | Số run hoặc lần đo | median | max |
| --- | --- | --- | --- |
| Toàn lệnh `analyze` (wall-clock) | 22 | 1,5 % | 6,3 % |
| `quality` | 22 | 2,9 % | 9,3 % |
| `feature_extraction_time` | 22 | 3,2 % | 8,8 % |
| Bước RCA: RCA engine | 16 | 6,3 % | 45,3 % |
| Bước RCA: base-manual-auto | 16 | 7,9 % | 21,4 % |
| Bước RCA: BARO | 16 | 3,9 % | 7,2 % |
| Toàn lệnh / trung vị của run, lần đo có ≥ 100 major page fault | 16 | 1,000 | 1,043 |
| Toàn lệnh / trung vị của run, lần đo có < 100 major page fault | 50 | 1,000 | 1,059 |

- Sáu dòng đầu: với mỗi run, (max − min) / trung vị của 3 lần lặp, theo phần trăm; cột median và max lấy trên các run. Bước RCA chỉ tính 16 run có incident.
- Hai dòng cuối: thời gian toàn lệnh của từng lần đo chia cho trung vị 3 lần lặp của run đó (cột thứ hai là số lần đo), tách theo số major page fault của lần đo (`time-v.txt`).
- Chỉ cho biết mức dao động giữa các lần lặp; không có lần đo đối chứng khi swap trống, nên không tách được phần chậm đều do tải nền.
- Nguồn: `summary/raw-values.csv`.
