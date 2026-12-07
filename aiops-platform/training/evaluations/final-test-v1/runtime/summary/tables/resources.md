**Tài nguyên của toàn lệnh `analyze` (66 lần đo; GNU time 1.9)**

| Đại lượng | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- |
| Peak RSS (MiB) | 66 | 3 145,9 | 3 074,4 | 3 000,3 | 3 532,9 |
| CPU user (giây) | 66 | 62,52 | 61,31 | 57,04 | 75,90 |
| CPU system (giây) | 66 | 7,81 | 7,76 | 6,75 | 9,48 |
| Major page fault | 66 | 91 | 8 | 0 | 2 392 |
| Load average 1 phút trước khi đo | 66 | 1,51 | 1,49 | 1,17 | 1,98 |

- Peak RSS là `Maximum resident set size` của tiến trình lớn nhất trong cây tiến trình mà GNU time chờ; CPU user + system gồm mọi tiến trình con. Không có peak RSS từng lệnh con.
- Nguồn: `raw/rep<k>/<run>/time-v.txt`, `env.txt`.
