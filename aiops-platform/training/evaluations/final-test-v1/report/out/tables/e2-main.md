<!-- table:e2-main -->
**E2 (đăng ký): họ `e2-main`, m = 4 — RCA engine so với từng baseline, Top-1 end-to-end**

| Baseline | Cặp | b (engine đúng, baseline sai) | c (baseline đúng, engine sai) | p McNemar | p Holm | Chênh lệch MRR (engine − baseline) | Kết luận |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ngưỡng tĩnh | 16 | 4 | 0 | 0,1250 | 0,2500 | +0,225 [+0,225; +0,225] | không đủ bằng chứng để kết luận khác biệt |
| Max anomaly | 16 | 4 | 0 | 0,1250 | 0,2500 | +0,156 [+0,135; +0,167] | không đủ bằng chứng để kết luận khác biệt |
| SimpleRCA | 16 | 9 | 0 | 0,0039 | 0,0156 | +0,442 [+0,288; +0,563] | đạt |
| BARO | 16 | 9 | 0 | 0,0039 | 0,0156 | +0,429 [+0,305; +0,545] | đạt |

- Đạt khi p Holm < 0,05 và b > c (bản đăng ký mục 1.3). McNemar exact hai phía.
- Mức tối thiểu: 8 cặp bất đồng cùng chiều (bản đăng ký mục 3).
- Nguồn: compare/e2-main.json: `comparisons.rq4-full-<baseline>` (`primary_only_top1`, `other_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `mrr_difference`)
<!-- /table:e2-main -->
