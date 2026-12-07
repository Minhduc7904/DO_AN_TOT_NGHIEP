<!-- table:realism-measures -->
**Độ thực v1: số đo từng run so với hold-out, cạnh ngưỡng ADR-007**

| Slot | Profile | action_mix_jsd (\|x\| < 0,05) | actions_per_session_ks_d (\|x\| < 0,10) | actions_per_session_median_rel (\|x\| < 0,10) | duration_ks_d (\|x\| < 0,10) | duration_median_rel (\|x\| < 0,10) | think_ks_d (\|x\| < 0,10) | think_median_rel (\|x\| < 0,10) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| test-c2-healthy-spike-r5 | healthy-spike | 0,022 | 0,346 | −0,667 | 0,351 | −1,000 | 0,086 | 0,143 |
| test-c3-healthy-spike-r5 | healthy-spike | 0,006 | 0,055 | 0,000 | 0,039 | −0,215 | 0,086 | 0,143 |
| test-c4-healthy-spike-r5 | healthy-spike | 0,006 | 0,055 | 0,000 | 0,039 | −0,215 | 0,087 | 0,143 |
| test-c6-healthy-spike-r5 | healthy-spike | 0,009 | 0,060 | 0,000 | 0,047 | −0,200 | 0,088 | 0,143 |
| test-healthy-healthy-spike-1 | healthy-spike | 0,006 | 0,056 | 0,000 | 0,040 | −0,215 | 0,089 | 0,143 |
| test-healthy-healthy-spike-2 | healthy-spike | 0,006 | 0,055 | 0,000 | 0,039 | −0,215 | 0,086 | 0,143 |
| test-healthy-healthy-spike-3 | healthy-spike | 0,006 | 0,055 | 0,000 | 0,039 | −0,215 | 0,088 | 0,143 |
| test-c2-normal-mixed-r2 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,082 | 0,000 |
| test-c2-normal-mixed-r3 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,084 | 0,000 |
| test-c2-normal-mixed-r4 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,080 | 0,000 |
| test-c3-normal-mixed-r2 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,079 | 0,000 |
| test-c3-normal-mixed-r3 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,079 | 0,000 |
| test-c3-normal-mixed-r4 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,081 | 0,000 |
| test-c4-normal-mixed-r2 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,081 | 0,000 |
| test-c4-normal-mixed-r3 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,084 | 0,000 |
| test-c4-normal-mixed-r4 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,084 | 0,000 |
| test-c6-normal-mixed-r2 | normal-mixed | 0,087 | 0,108 | 0,000 | 0,099871 | −0,338 | 0,078 | 0,000 |
| test-c6-normal-mixed-r3 | normal-mixed | 0,087 | 0,108 | 0,000 | 0,099871 | −0,338 | 0,080 | 0,000 |
| test-c6-normal-mixed-r4 | normal-mixed | 0,087 | 0,107 | 0,000 | 0,099 | −0,338 | 0,082 | 0,000 |
| test-healthy-normal-mixed-1 | normal-mixed | 0,087 | 0,081 | 0,000 | 0,084 | −0,338 | 0,080 | 0,000 |
| test-healthy-normal-mixed-2 | normal-mixed | 0,089 | 0,099 | 0,000 | 0,124 | −0,523 | 0,060 | 0,000 |
| test-healthy-normal-mixed-3 | normal-mixed | 0,002 | 0,068 | 0,000 | 0,053 | 0,208 | 0,081 | 0,143 |

- Đạt khi trị tuyệt đối của số đo nhỏ hơn ngưỡng (`verdict` của realism.mjs).
- Nguồn: sanity/realism/<run>.json: `sources.<id>.rows.<phép đo>`; ngưỡng: `thresholds` (sanity/realism/test-c2-healthy-spike-s3004-20261202t114234z.json#/thresholds)
<!-- /table:realism-measures -->
