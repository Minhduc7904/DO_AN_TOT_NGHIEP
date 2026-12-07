<!-- table:e1-denominators -->
**E1: mẫu số (protocol mục 20.6)**

| Detector | Slot | Run eligible | Bị loại | Loại theo lý do | Quality | Run bị thay | K | R theo case | Version |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fused | 22 | 22 | 0 | không | partial 6; pass 16 | test-c2-normal-mixed-r4 (1): test-c2-normal-mixed-s3003-20261203t031910z | 4 | C2 4; C3 4; C4 4; C6 4 | detector-e1.v1, incident-e1.v1 |
| static | 22 | 22 | 0 | không | partial 6; pass 16 | test-c2-normal-mixed-r4 (1): test-c2-normal-mixed-s3003-20261203t031910z | 4 | C2 4; C3 4; C4 4; C6 4 | detector-e1.v1, incident-e1.v1 |
| robust_z | 22 | 22 | 0 | không | partial 6; pass 16 | test-c2-normal-mixed-r4 (1): test-c2-normal-mixed-s3003-20261203t031910z | 4 | C2 4; C3 4; C4 4; C6 4 | detector-e1.v1, incident-e1.v1 |
| iforest | 22 | 22 | 0 | không | partial 6; pass 16 | test-c2-normal-mixed-r4 (1): test-c2-normal-mixed-s3003-20261203t031910z | 4 | C2 4; C3 4; C4 4; C6 4 | detector-e1.v1, incident-e1.v1 |

- Loại theo lý do và run bị thay ghi `lý do/slot (số run): tên run`.
- Nguồn: e1/<detector>.json: `summary.n_slots`, `summary.eligible_run_ids`, `summary.excluded_count`, `summary.excluded_by_reason`, `summary.included_by_quality`, `summary.replaced_runs`, `summary.K`, `summary.R`, `detector_config_version`, `incident_config_version`
<!-- /table:e1-denominators -->
