<!-- table:e2-per-case -->
**E2 theo case: Top-1 đúng / n và MRR end-to-end (rq4-full)**

| Phương pháp | C2: Top-1 / MRR | C3: Top-1 / MRR | C4: Top-1 / MRR | C6: Top-1 / MRR |
| --- | --- | --- | --- | --- |
| RCA engine | 4/4; 1,000 | 4/4; 1,000 | 4/4; 1,000 | 4/4; 1,000 |
| Ngưỡng tĩnh | 4/4; 1,000 | 0/4; 0,100 | 4/4; 1,000 | 4/4; 1,000 |
| Max anomaly | 4/4; 1,000 | 0/4; 0,375 | 4/4; 1,000 | 4/4; 1,000 |
| SimpleRCA | 4/4; 1,000 | 1/4; 0,355 | 2/4; 0,586 | 0/4; 0,292 |
| BARO | 4/4; 1,000 | 2/4; 0,633 | 1/4; 0,528 | 0/4; 0,123 |
| base-manual-auto | 4/4; 1,000 | 4/4; 1,000 | 4/4; 1,000 | 4/4; 1,000 |
| Earliest anomaly | 4/4; 1,000 | 0/4; 0,100 | 4/4; 1,000 | 4/4; 1,000 |
| Graph-aware simple | 4/4; 1,000 | 0/4; 0,333 | 4/4; 1,000 | 4/4; 1,000 |
| Random (mốc) | 0/4; 0,252 | 0/4; 0,123 | 0/4; 0,306 | 0/4; 0,230 |
| Xếp hạng hằng (mốc) | 0/4; 0,500 | 0/4; 0,111 | 0/4; 0,333 | 4/4; 1,000 |

- Không có CI theo case trong artifact.
- Nguồn: rca/rq4-full/<phương pháp>.json: `summary.per_case.<case>.end_to_end`; mốc: `references.<mốc>.per_case.<case>.end_to_end` của `rca-engine.json`
<!-- /table:e2-per-case -->
