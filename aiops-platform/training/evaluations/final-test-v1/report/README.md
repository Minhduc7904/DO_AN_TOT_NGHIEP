# Bảng và hình kết quả final test v1

Script sinh bảng Markdown và hình SVG của E1–E5 từ evaluation artifact trong `final-test-v1/` (task-01 tuần 20, [card](../../../../../docs/processed/plan/weekly/week-20_2026-12-13_to_2026-12-19/task-01_build-final-test-report-renderer.md)). Chỉ đọc JSON đã có và đổi dạng trình bày: được đếm, sắp xếp, lấy trung vị/min/max và hiệu số mà bản đăng ký hoặc plan gọi tên; không lấy mẫu lại, không kiểm định, không import code của pipeline hay RCA.

## Lệnh

Chạy từ thư mục này (Python 3.12, chỉ thư viện chuẩn):

```bash
uv run --project ../../.. python render.py build    # ghi out/tables/*.md, out/figures/*.svg, out/index.json
uv run --project ../../.. python render.py verify   # đọc lại nguồn của mọi ô định dạng trực tiếp, so text
uv run --project ../../.. python render.py check <tài liệu.md>...   # so khối bảng trong tài liệu với bảng dựng lại
```

- `check`: tài liệu báo cáo chép bảng nguyên văn từ `out/tables/<id>.md`, gồm hai marker `<!-- table:<id> -->` và `<!-- /table:<id> -->`. Lệnh dựng lại bảng từ artifact (không đọc `out/`) và báo lỗi khi một khối khác output, khi id không tồn tại, khi marker không đóng, hoặc khi tài liệu không có khối nào. Mã thoát 0 là khớp.
- `verify`: mỗi ô lấy trực tiếp từ JSON có `refs` (`<file>#<JSON pointer>`) và `fmt` trong `out/index.json`; lệnh đọc lại giá trị và định dạng lại. Ô ghép hoặc tổng hợp (`derived`) chỉ được kiểm nguồn còn đọc được; phép tổng hợp được test trên dữ liệu dựng tay.
- Test (không chạy trong CI vì CI chỉ chạy `tests/` của project, và `.github/` nằm ngoài đường dẫn được phép sau freeze): `cd aiops-platform/training && uv run pytest evaluations/final-test-v1/report/tests`.

## Bảng nào lấy từ đâu

| Bảng | Nguồn |
| --- | --- |
| `e1-pooled`, `e1-healthy`, `e1-per-case`, `e1-delay`, `e1-per-run`, `e1-denominators` | `e1/<detector>.json` (4 detector) |
| `realism-per-run`, `realism-summary` | `sanity/realism/<run>.json` (`validate-realism.mjs`) |
| `e2-methods`, `e2-conditional`, `e2-per-case`, `rca-per-run`, `rca-denominators` | `rca/rq4-full/<phương pháp>.json` (mốc random và xếp hạng hằng: `references` của `rca-engine.json`) |
| `e2-main`, `e2-descriptive` | `compare/e2-main.json`, `compare/e2-descriptive.json` |
| `e4-manual-cost`, `e4-engine-evidence`, `e4-per-run` | `rca/<điều kiện>/base-manual-auto.json` (`diagnosis_cost`), `compare/e4-engine.json`. Không báo thời gian (đo lúc máy bận) |
| `e3-family` | `compare/e3-family.json` |
| `e3-remaining` | đếm từ `rca/<điều kiện>/{rca-engine,base-manual-auto}.json`; CI từ `compare/e3-remaining/<điều kiện>.json` khi có (task-04 tuần 20), số cặp, b, c phải khớp số đếm |
| `e3-deltas-<phương pháp>`, `e5-family`, `e3-e5-per-case` | `compare/e3-variants-<phương pháp>.json`, `compare/e5.json` |
| `e3-e5-detection` | `rca/<điều kiện>/detection.json` |

Mỗi bảng ghi nguồn từng cột ở dòng "Nguồn". Cột "Kết luận" chỉ có ở ba họ đăng ký (`e2-main`, `e3-engine-vs-manual`, `e5-ablation`): "đạt" khi p Holm < 0,05 và b > c; "đạt ý nghĩa nhưng ngược hướng kỳ vọng" khi p Holm < 0,05 và b < c; còn lại "không đủ bằng chứng để kết luận khác biệt" ([bản đăng ký](../../../../../docs/processed/architecture/final-test-preregistration-v1.md) mục 1.3, 6).

Hình (`out/figures/`): Top-1 và MRR của E2 kèm CI; ΔTop-1, ΔMRR của E3 và E5 kèm CI; báo động giả mỗi giờ khỏe của E1 kèm CI; độ trễ phát hiện từng fault run theo case.

## Thứ tự làm

Code và test (fixture dựng tay ở `tests/fixtures.py`, số giả theo schema của harness tại commit freeze) được commit trước khi chạy trên artifact thật. Bố cục bảng không đổi theo kết quả.
