**Thời gian bước RCA theo phương pháp (giây, gồm I/O; 48 lần đo trên run có incident)**

| Phương pháp | count | mean | median | min | max | median khi không có incident (18 lần đo) |
| --- | --- | --- | --- | --- | --- | --- |
| RCA engine | 48 | 1,770 | 1,286 | 1,077 | 5,486 | 0,065 |
| Ngưỡng tĩnh | 48 | 0,067 | 0,066 | 0,062 | 0,099 | 0,077 |
| Max anomaly | 48 | 0,084 | 0,089 | 0,064 | 0,128 | 0,065 |
| SimpleRCA | 48 | 0,360 | 0,256 | 0,186 | 1,324 | 0,006 |
| BARO | 48 | 14,849 | 14,770 | 14,152 | 16,077 | 14,611 |
| base-manual-auto | 48 | 0,425 | 0,352 | 0,275 | 1,286 | 0,011 |
| Earliest anomaly | 48 | 0,074 | 0,067 | 0,063 | 0,109 | 0,063 |
| Graph-aware simple | 48 | 1,504 | 1,087 | 0,945 | 4,370 | 0,062 |

- Một số mỗi lần đo: tổng thời gian lệnh của phương pháp cho mọi incident của run (16 run fault: 14 run 1 incident, 2 run C3 2 incident). Bốn baseline điểm bất thường chạy qua `rca-baselines --baseline <tên>`.
- Cột cuối: 6 run khỏe không có incident. Lệnh đọc input và incident record rỗng rồi thoát; BARO vẫn dựng ma trận metric trước khi xét incident.
- Lệnh chạy trong tiến trình của `analyze` (không khởi động trình thông dịch mới); lệnh đầu tiên dùng một thư viện chịu thời gian import của thư viện đó.
- Nguồn: `steps[].seconds` của `pipeline-manifest.json`.
