<!-- table:e2-methods -->
**E2: RCA end-to-end trên mọi eligible fault run (rq4-full; CI 95% bootstrap)**

| Phương pháp | n | Top-1 đúng | Top-1 | Top-3 | MRR | rca_coverage | insufficient_evidence | Owner-level Top-1 (conditional, phụ) | Owner-level Top-3 (conditional, phụ) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RCA engine | 16 | 16/16 | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 | 0 | 16/16 | 16/16 |
| Ngưỡng tĩnh | 16 | 12/16 | 0,750 [0,750; 0,750] | 0,750 [0,750; 0,750] | 0,775 [0,775; 0,775] | 1,000 | 0 | 16/16 | 16/16 |
| Max anomaly | 16 | 12/16 | 0,750 [0,750; 0,750] | 1,000 [1,000; 1,000] | 0,844 [0,833; 0,865] | 1,000 | 0 | 16/16 | 16/16 |
| SimpleRCA | 16 | 7/16 | 0,438 [0,312; 0,625] | 0,625 [0,438; 0,812] | 0,558 [0,437; 0,712] | 1,000 | 0 | 9/16 | 14/16 |
| BARO | 16 | 7/16 | 0,438 [0,312; 0,625] | 0,625 [0,438; 0,750] | 0,571 [0,455; 0,695] | 1,000 | 0 | 10/16 | 12/16 |
| base-manual-auto | 16 | 16/16 | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 | 0 | 16/16 | 16/16 |
| Earliest anomaly | 16 | 12/16 | 0,750 [0,750; 0,750] | 0,750 [0,750; 0,750] | 0,775 [0,775; 0,775] | 1,000 | 0 | 16/16 | 16/16 |
| Graph-aware simple | 16 | 12/16 | 0,750 [0,750; 0,750] | 1,000 [1,000; 1,000] | 0,833 [0,833; 0,833] | 1,000 | 0 | 16/16 | 16/16 |
| Random (mốc) | 16 | 0/16 | 0,000 | 0,250 | 0,228 | 1,000 | 0 | — | — |
| Xếp hạng hằng (mốc) | 16 | 4/16 | 0,250 | 0,750 | 0,486 | 1,000 | 0 | — | — |
| Random (kỳ vọng giải tích) | — | — | 0,100 | 0,300 | 0,293 | — | — | — | — |

- End-to-end: không có incident matched, không có output hoặc insufficient_evidence là miss, reciprocal rank 0 (protocol mục 18.6).
- Owner-level là diagnostic phụ, không thuộc giả thuyết nào (bản đăng ký mục 9); mẫu số là run conditional (incident matched có ranking), không phải mọi eligible fault run.
- Nguồn: rca/rq4-full/<phương pháp>.json: `summary.end_to_end`, `statistics.variant.end_to_end`, `summary.coverage`, `summary.owner_level`; mốc: `references` của `rca-engine.json`
<!-- /table:e2-methods -->
