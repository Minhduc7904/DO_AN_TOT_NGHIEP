<!-- table:e3-family -->
**E3 (đăng ký, giả thuyết chính): họ `e3-engine-vs-manual`, m = 2 — RCA engine so với base-manual-auto, Top-1 end-to-end**

| Điều kiện | Cặp | b (engine đúng, manual sai) | c (manual đúng, engine sai) | p McNemar | p Holm | Chênh lệch MRR (engine − manual) | Kết luận |
| --- | --- | --- | --- | --- | --- | --- | --- |
| rq4-trace-keep10 | 16 | 1 | 0 | 1,0000 | 1,0000 | +0,094 [+0,062; +0,156] | không đủ bằng chứng để kết luận khác biệt |
| rq4-drop-t | 16 | 1 | 0 | 1,0000 | 1,0000 | +0,094 [+0,062; +0,156] | không đủ bằng chứng để kết luận khác biệt |

- Đạt khi p Holm < 0,05 và b > c (bản đăng ký mục 1.3). McNemar exact hai phía.
- Mức tối thiểu: 7 cặp bất đồng cùng chiều (bản đăng ký mục 2.3).
- Nguồn: compare/e3-family.json: `hypotheses.<id>` (`primary_only_top1`, `other_only_top1`, `mcnemar_p`, `mcnemar_p_holm`, `mrr_difference`)
<!-- /table:e3-family -->
