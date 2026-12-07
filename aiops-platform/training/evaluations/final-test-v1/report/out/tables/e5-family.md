<!-- table:e5-family -->
**E5 (đăng ký): họ `e5-ablation`, m = 5 — bản engine đầy đủ so với từng ablation**

| Biến thể | Cặp | Top-1 (mốc → biến thể) | ΔTop-1 | ΔTop-3 | ΔMRR | b (mốc đúng, biến thể sai) | c (biến thể đúng, mốc sai) | p McNemar | p Holm | rca_coverage (mốc → biến thể) | Average Rank conditional (mốc → biến thể) | Kết luận |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| e5-evidence-m | 16 | 1,000 → 0,750 | −0,250 [−0,250; −0,250] | 0,000 [0,000; 0,000] | −0,125 [−0,125; −0,125] | 4 | 0 | 0,1250 | 0,6250 | 1,000 → 1,000 | 1,00 → 1,25 | không đủ bằng chứng để kết luận khác biệt |
| e5-evidence-mt | 16 | 1,000 → 1,000 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | 1,000 → 1,000 | 1,00 → 1,00 | không đủ bằng chứng để kết luận khác biệt |
| e5-no-graph | 16 | 1,000 → 0,750 | −0,250 [−0,250; −0,250] | 0,000 [0,000; 0,000] | −0,125 [−0,125; −0,125] | 4 | 0 | 0,1250 | 0,6250 | 1,000 → 1,000 | 1,00 → 1,25 | không đủ bằng chứng để kết luận khác biệt |
| e5-no-temporal | 16 | 1,000 → 1,000 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | 1,000 → 1,000 | 1,00 → 1,00 | không đủ bằng chứng để kết luận khác biệt |
| e5-detector-robust-z | 16 | 1,000 → 1,000 | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0,000 [0,000; 0,000] | 0 | 0 | 1,0000 | 1,0000 | 1,000 → 1,000 | 1,00 → 1,00 | không đủ bằng chứng để kết luận khác biệt |

- Delta = ablation − đầy đủ; hướng kỳ vọng b > c (bản đăng ký mục 2.5). Đạt khi p Holm < 0,05 và b > c. p ≥ 0,05 không có nghĩa ablation không làm giảm.
- Mức tối thiểu: 8 cặp bất đồng cùng chiều (bản đăng ký mục 3).
- Nguồn: compare/e5.json: `conditions.<biến thể>` (`reference`, `variant`, `delta_ci`, `reference_only_top1`, `variant_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `reference_side`, `variant_side`)
<!-- /table:e5-family -->
