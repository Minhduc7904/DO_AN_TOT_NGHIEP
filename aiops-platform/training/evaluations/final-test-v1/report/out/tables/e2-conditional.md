<!-- table:e2-conditional -->
**E2: RCA conditional (chỉ run có incident matched và output; rq4-full)**

| Phương pháp | n conditional | Top-1 | Top-3 | MRR | Average Rank |
| --- | --- | --- | --- | --- | --- |
| RCA engine | 16 | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,00 |
| Ngưỡng tĩnh | 16 | 0,750 [0,750; 0,750] | 0,750 [0,750; 0,750] | 0,775 [0,775; 0,775] | 3,25 |
| Max anomaly | 16 | 0,750 [0,750; 0,750] | 1,000 [1,000; 1,000] | 0,844 [0,833; 0,865] | 1,44 |
| SimpleRCA | 16 | 0,438 [0,312; 0,625] | 0,625 [0,438; 0,812] | 0,558 [0,437; 0,712] | 3,50 |
| BARO | 16 | 0,438 [0,312; 0,625] | 0,625 [0,438; 0,750] | 0,571 [0,455; 0,695] | 3,81 |
| base-manual-auto | 16 | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,00 |
| Earliest anomaly | 16 | 0,750 [0,750; 0,750] | 0,750 [0,750; 0,750] | 0,775 [0,775; 0,775] | 3,25 |
| Graph-aware simple | 16 | 0,750 [0,750; 0,750] | 1,000 [1,000; 1,000] | 0,833 [0,833; 0,833] | 1,50 |

- Chỉ số chính là end-to-end; conditional báo kèm (protocol mục 20.3).
- Nguồn: rca/rq4-full/<phương pháp>.json: `summary.conditional`, `statistics.variant.conditional`
<!-- /table:e2-conditional -->
