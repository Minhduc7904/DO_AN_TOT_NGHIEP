<!-- table:rca-denominators -->
**RCA: mẫu số và độ phủ (rq4-full)**

| Phương pháp | Run | Fault run | Bị loại | Loại theo lý do | Eligible | Matched | Có output | insufficient_evidence | Thiếu output | Chỉ diagnostic | Diagnostic theo lý do | Version |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RCA engine | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | rca-engine-dev.v1#rca-engine:511102e3c526; rca-evaluation.v1; service-candidates.v1 |
| Ngưỡng tĩnh | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | rca-baselines.v1#static-threshold:8c76d8eb2699; rca-evaluation.v1; service-candidates.v1 |
| Max anomaly | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | rca-baselines.v1#max-anomaly:8c76d8eb2699; rca-evaluation.v1; service-candidates.v1 |
| SimpleRCA | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | simplerca.v1#simplerca:4415fbb61ad9; rca-evaluation.v1; service-candidates.v1 |
| BARO | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | baro.v1#baro:3b0945ed1045; rca-evaluation.v1; service-candidates.v1 |
| base-manual-auto | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | base-manual-auto.v1#base-manual-auto:1e28c5650586; rca-evaluation.v1; service-candidates.v1 |
| Earliest anomaly | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | rca-baselines.v1#earliest-anomaly:8c76d8eb2699; rca-evaluation.v1; service-candidates.v1 |
| Graph-aware simple | 16 | 16 | 0 | không | 16 | 16 | 16 | 0 | 0 | 0 | không | rca-baselines.v1#graph-aware-simple:fee3b836b734; rca-evaluation.v1; service-candidates.v1 |

- Theo lý do ghi `lý do (số run): tên run`. Version ghi config phương pháp; config đánh giá; tập ứng viên.
- Nguồn: rca/rq4-full/<phương pháp>.json: `summary.n_runs`, `summary.n_fault_runs`, `summary.excluded_count`, `summary.excluded_by_reason`, `summary.coverage`, `summary.diagnostic_only_by_reason`, `model.config_ref`, `evaluation_config_version`, `candidate_set_version`
<!-- /table:rca-denominators -->
