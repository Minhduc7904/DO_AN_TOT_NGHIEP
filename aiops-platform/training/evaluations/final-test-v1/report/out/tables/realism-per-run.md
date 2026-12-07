<!-- table:realism-per-run -->
**Độ thực traffic học viên của 22 run test: v1 (ngưỡng ADR-007) và v2 (thứ hạng so với nhóm ngày tham chiếu)**

| Slot | Profile | Phiên | v1: phép đo đạt | v1: phép đo trượt | v1 đạt | v2: điểm | v2: tau | v2 đạt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| test-c2-healthy-spike-r5 | healthy-spike | 3746 | 2/7 | actions_per_session_ks_d, actions_per_session_median_rel, duration_ks_d, duration_median_rel, think_median_rel | ✗ | 1,000 | 0,987 | ✗ |
| test-c3-healthy-spike-r5 | healthy-spike | 3746 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,707 | 0,987 | ✓ |
| test-c4-healthy-spike-r5 | healthy-spike | 3746 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,707 | 0,987 | ✓ |
| test-c6-healthy-spike-r5 | healthy-spike | 2878 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,711 | 0,989 | ✓ |
| test-healthy-healthy-spike-1 | healthy-spike | 3747 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,710 | 0,987 | ✓ |
| test-healthy-healthy-spike-2 | healthy-spike | 3746 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,707 | 0,987 | ✓ |
| test-healthy-healthy-spike-3 | healthy-spike | 3746 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,707 | 0,987 | ✓ |
| test-c2-normal-mixed-r2 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c2-normal-mixed-r3 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c2-normal-mixed-r4 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c3-normal-mixed-r2 | normal-mixed | 1150 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,646 | 0,987 | ✓ |
| test-c3-normal-mixed-r3 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c3-normal-mixed-r4 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c4-normal-mixed-r2 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c4-normal-mixed-r3 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c4-normal-mixed-r4 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-c6-normal-mixed-r2 | normal-mixed | 841 | 4/7 | action_mix_jsd, actions_per_session_ks_d, duration_median_rel | ✗ | 0,647 | 0,988 | ✓ |
| test-c6-normal-mixed-r3 | normal-mixed | 841 | 4/7 | action_mix_jsd, actions_per_session_ks_d, duration_median_rel | ✗ | 0,647 | 0,988 | ✓ |
| test-c6-normal-mixed-r4 | normal-mixed | 841 | 4/7 | action_mix_jsd, actions_per_session_ks_d, duration_median_rel | ✗ | 0,657 | 0,988 | ✓ |
| test-healthy-normal-mixed-1 | normal-mixed | 1149 | 5/7 | action_mix_jsd, duration_median_rel | ✗ | 0,649 | 0,988 | ✓ |
| test-healthy-normal-mixed-2 | normal-mixed | 1279 | 4/7 | action_mix_jsd, duration_ks_d, duration_median_rel | ✗ | 0,871 | 0,988 | ✓ |
| test-healthy-normal-mixed-3 | normal-mixed | 1258 | 5/7 | duration_median_rel, think_median_rel | ✗ | 0,948 | 0,988 | ✓ |

- Chỉ cho traffic học viên; giảng viên, admin, job lịch là mức 2 giả định (bản đăng ký mục 4).
- Phép đo trượt ghi tên; `n/a` là không tính được số đo (không tính là đạt).
- Nguồn: sanity/realism/<run>.json: `sources.<id>.checks`, `.passed`, `.sessions`, `.v2.score`, `.v2.tau`, `.v2.passed`
<!-- /table:realism-per-run -->
