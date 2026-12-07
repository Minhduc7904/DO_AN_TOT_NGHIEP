**`telemetry_query_export_time` (giây; 22 run, campaign test)**

| Đại lượng | count | mean | median | min | max |
| --- | --- | --- | --- | --- | --- |
| Bước `export` của runner | 22 | 858,1 | 799,2 | 58,1 | 3 772,5 |

- `finished_at − started_at` của `steps.export` trong `run-manifest.json` của campaign: truy vấn Prometheus, Tempo, Loki và ghi Parquet lúc stack còn chạy. Không đo lại trên máy rảnh; không cộng vào thời gian phân tích.
- Nguồn: `~/DATN/final-analysis-v1/work/runs/<run>/run-manifest.json` (bản chép artifact campaign); từng run ở `telemetry_query_export_seconds.per_run` của `summary/summary.json`.
