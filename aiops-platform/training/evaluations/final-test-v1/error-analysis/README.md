# Error analysis: phát lại có đo

Task-01 tuần 21 ([card](../../../../../docs/processed/plan/weekly/week-21_2026-12-20_to_2026-12-26/task-01_build-error-analysis-replay.md)). Engine và baseline không ghi giá trị trung gian vào output. Đó là:
- triệu chứng a(u) và onset;
- onset từng candidate;
- đường giải thích từng cặp (candidate, triệu chứng);
- điểm trước khi xếp hạng;
- cửa sổ quy về candidate nào;
- evidence trước khi chọn;
- với `base-manual-auto`: trace và nhánh đã đọc.

Case study C6 dựng lại các giá trị này bằng tay và từng lệch (review phát hiện bảng cửa sổ lọc khác engine). Script ở đây lấy chúng từ chính code đã freeze.

## Vì sao đây không phải chạy lại thủ tục

- `replay.py` chạy **đúng lệnh `aiops-training`** mà thủ tục đã chạy, bằng code của commit freeze `599f9a0`, trên đúng đầu vào đã freeze.
- Kết quả của lệnh ghi vào thư mục tạm và **phải trùng prediction đích** trước khi ghi bất kỳ giá trị trung gian nào. Lệch thì dừng, không ghi gì.
- Không đổi phép tính: vài hàm được bọc (`unittest.mock.patch.object(..., wraps=...)`) chỉ để ghi đối số và giá trị trả về. Hàm bọc gọi đúng hàm gốc và trả nguyên giá trị của nó.
- Không tính chỉ số hay kiểm định mới. Lệnh ghi kết quả vào thư mục tạm (thay `--out-root`), không vào thư mục làm việc của thủ tục; không ghi vào worktree freeze (mục cuối).
- Output là dữ liệu cho phân tích khám phá (task-02, task-03, task-04), không đổi kết quả đăng ký.

## Lệnh

Chạy bằng môi trường của worktree freeze, để `aiops_training` là code tại `599f9a0`:

```bash
cd aiops-platform/training/evaluations/final-test-v1/error-analysis
R() { uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training python replay.py "$@"; }

R --target rq4-full --run test-c6-normal-mixed-r2 --method rca-engine --method max-anomaly \
  --method earliest-anomaly --method static-threshold --method graph-aware-simple \
  --method base-manual-auto --method simplerca --method baro
for c in rq4-trace-keep10 rq4-drop-t; do
  R --target $c --run test-c6-normal-mixed-r2 --method rca-engine --method base-manual-auto
done
for t in rq4-full e5-no-graph e5-evidence-m; do R --target $t --run test-c3-normal-mixed-r2; done
R --target validation --run validation-c6-normal-mixed-s2001-20261123t213759z
```

Error analysis C3 (task-02 tuần 21) chạy thêm:

```bash
ALL="--method rca-engine --method max-anomaly --method earliest-anomaly --method static-threshold \
  --method graph-aware-simple --method base-manual-auto --method simplerca --method baro"
R --target validation --run validation-c3-normal-mixed-s2001-20261123t193231z
for r in test-c3-normal-mixed-r2 test-c3-normal-mixed-r3 test-c3-normal-mixed-r4 test-c3-healthy-spike-r5; do
  R --target rq4-full --run $r $ALL          # zsh: ${=ALL}
  for t in e5-no-graph e5-evidence-m e5-evidence-mt; do R --target $t --run $r; done
  for c in rq4-trace-keep50 rq4-trace-keep10 rq4-drop-t; do
    R --target $c --run $r --method rca-engine --method base-manual-auto
  done
done
```

Error analysis C2, C4, C6 và suy giảm (task-03 tuần 21) chạy thêm:

```bash
for r in test-c6-normal-mixed-r3 test-c6-normal-mixed-r4 test-c6-healthy-spike-r5 \
         test-c4-normal-mixed-r2 test-c4-normal-mixed-r3 test-c4-normal-mixed-r4 test-c4-healthy-spike-r5; do
  R --target rq4-full --run $r $ALL
done
for r in test-c6-normal-mixed-r2 test-c6-normal-mixed-r3 test-c6-normal-mixed-r4 test-c6-healthy-spike-r5 \
         test-c2-healthy-spike-r5; do
  R --target rq4-drop-m --run $r --method rca-engine --method base-manual-auto
done
for r in test-c6-normal-mixed-r3 test-c6-normal-mixed-r4 test-c6-healthy-spike-r5; do
  R --target rq4-drop-t --run $r --method rca-engine --method base-manual-auto
done
# slot test-c2-normal-mixed-r4 là run thay (-rep1): dùng run_id
for r in test-c2-normal-mixed-r2 test-c2-normal-mixed-r3 test-c2-normal-mixed-s3003-20261203t033850z \
         test-c2-healthy-spike-r5; do
  R --target rq4-full --run $r --method rca-engine --method base-manual-auto --method simplerca
done
```

Ảnh hưởng của nhiễu ở SimpleRCA theo điều kiện E3 (task-04 tuần 21) chạy thêm SimpleRCA cho mọi fault run có incident matched của 6 điều kiện (82 lệnh, 102 file vì mỗi lệnh ghi mọi incident của run; run không matched là miss, không có prediction):

```bash
for c in rq4-trace-keep50 rq4-trace-keep10 rq4-log-no-trace-id rq4-drop-m rq4-drop-t rq4-drop-l; do
  for r in $(python3 -c "import json,sys; d=json.load(open('../rca/$c/simplerca.json')); print(*[x['run_id'] for x in d['runs'] if x['matched_incident_id']])"); do
    R --target $c --run $r --method simplerca
  done
done
```

Đây là đúng các lệnh đã sinh file phát lại trong `out/` (`tests/test_ea_replay_frozen.py` liệt kê cùng danh sách và kiểm mọi file đã commit thuộc một lệnh).

- `--target`:
  - điều kiện E3 (`rq4-full`, `rq4-trace-keep50`, `rq4-trace-keep10`, `rq4-log-no-trace-id`, `rq4-drop-m`, `rq4-drop-t`, `rq4-drop-l`);
  - biến thể E5 (`e5-evidence-m`, `e5-evidence-mt`, `e5-no-graph`, `e5-no-temporal`, `e5-detector-robust-z`);
  - `validation`.

  Danh sách điều kiện và biến thể đọc từ `experiments/freeze/final-analysis.sh` của worktree freeze, không gõ lại.
- `--run`: `run_id`, hoặc slot của campaign (`test-c3-normal-mixed-r2`), tra qua `../campaign/campaign.jsonl`.
- `--method` (lặp lại; mặc định `rca-engine`): `rca-engine`, `max-anomaly`, `earliest-anomaly`, `static-threshold`, `graph-aware-simple`, `base-manual-auto`, `simplerca`, `baro`. E5 và `validation` chỉ có `rca-engine`.
- `--out` (mặc định `out/`). File đã có với nội dung khác thì dừng, trừ khi có `--force`. Mọi file chỉ được ghi sau khi mọi incident của mọi phương pháp trong lệnh đã kiểm trùng.
- `--work` (mặc định `~/DATN/final-analysis-v1/work`).
- `--predictions-root`: thay gốc prediction đích (`<gốc>/<variant>/<run_id>/`); chỉ dùng cho test.
- `--validation-anomalies`, `--validation-runs`: chỗ chứa anomaly và telemetry của run validation (mặc định bên dưới).

Thời gian: engine khoảng 3–4 s mỗi lệnh. Đủ 8 phương pháp khoảng 21 s (BARO dựng ma trận metric khoảng 15 s); RSS tối đa khoảng 1,6 GB.

## Lệnh được dựng thế nào

| Đích | Lệnh | Prediction đích |
| --- | --- | --- |
| Điều kiện E3 và `rq4-full` | Gọi chính `_engine` và `_baselines` của `pipeline/analyze.py`, với `_cli` thay bằng hàm chỉ ghi tham số. Tham số dựng được phải trùng tham số mà `pipeline-manifest.json` của lần chạy thật đã ghi (`steps[].args`), không thì dừng. | `work/pipeline/<run>/<điều kiện>/results/<variant>/<run>/` |
| E5 | Dòng `rca-engine` của `prepare_run` trong `final-analysis.sh`: incident và anomaly `fused` của `rq4-full` (`robust_z` cho `e5-detector-robust-z`); config `experiments/freeze/e5/rca-engine-<biến thể>-v1.json` (`configs/rca-engine-dev-v1.json` cho `e5-detector-robust-z`). Cờ lấy từ mảng `engine_flags` của script, và phải trùng `cli_flags` của `configs/rca-engine-v1.json`. | `work/e5/<biến thể>/<run>/` |
| `validation` (run validation C6, cho task-03 điểm 5) | Nhánh engine của `_run_combination` trong `evaluation/rca_selection/runner.py` (chọn engine trên validation, tuần 18), tổ hợp `rca-engine-r1`; cờ lấy bằng `engine_flags(combo)` của chính tổ hợp đó. Đầu vào:<br>- incident record `evaluations/validation-v1/e1/incidents/fused/<run>.json`;<br>- anomaly `~/DATN/wt-w18-t05/aiops-platform/training/artifacts/rca-engine-validation-v1/anomalies/fused/<run>/`;<br>- telemetry `~/DATN/wt-w15-t04/aiops-platform/experiments/runs/<run>/telemetry`. | `evaluations/rca-engine-validation-v1/predictions/rca-engine-r1/<run>/`, sinh tại `2459c5c` (`main_code_commit` của `reproduction.json`) |

Run validation C6 phát lại bằng code `599f9a0` **trùng** prediction sinh tại `2459c5c`, nên task-03 điểm 5 kiểm được bằng phát lại, không cần cách thay thế. `model.inputs` trùng chính xác, nên đầu vào cũng là đúng các file đã dùng (cùng sha256).

## Kiểm trùng (`verify.py`)

Mỗi incident của (variant, run):

- `verdict` và mọi phần tử `ranking[]` trùng chính xác: `rank`, `candidate`, `score`, `components`. Số phần tử cũng phải bằng nhau.
- `model.inputs` trùng chính xác, kể cả sha256 của incident record, anomaly, telemetry, bảng z.
- Các trường còn lại so bằng `differing` của `../analysis/compare_rerun.py` (bỏ trường thời gian, sha256, `*_ref`, `*artifact_id`), như lần so chạy lại của task-06 tuần 19. Phần còn lại của `ranking[]` (evidence, mechanism, propagation_path) cũng nằm trong phép so này.
- Incident thiếu hoặc thừa ở một bên, hay thư mục đích rỗng, đều là lệch.

## Hàm được bọc và giá trị ghi lại

Lời gọi ngoài cùng là hàm lệnh gọi cho mỗi incident. Lời gọi bên trong được ghi làm con của nó, nên mỗi giá trị gắn với đúng incident mà không phải tự dựng thứ tự gọi.

| Phương pháp | Hàm bọc | Giá trị ghi (`values`) |
| --- | --- | --- |
| `rca-engine` | `run_engine` (`rca/engine/cli.py`); `window_rows`, `explaining_arcs` (`components.py`); `_metrics`, `_traces`, `_logs` (`evidence.py`); `rank` (`ranker.py`) | Cửa sổ phân tích. Mọi cửa sổ engine thấy (`window_rows`), mỗi cửa sổ kèm candidate nhận nó (`attribute`). `symptoms` (a(u), onset), `onsets`, cạnh của graph engine đã dựng (`graph_edges`: loại, đã quan sát hay chỉ thiết kế, số lời gọi và số trace của cạnh), mũi tên giải thích, dung sai và hệ số của đường (`path_consistency`), đường tốt nhất cho từng cặp (`explanations`: giá trị, đường, loại mũi tên), `best_paths`, `edge_peaks`, ghi chú thành phần. A, T, P, E, V chưa làm tròn (`components`), điểm gộp trước khi xếp (`combined_scores`), `order`, verdict. Evidence từng candidate (support, strength, mechanism, component). Kho evidence trước khi chọn (`evidence_pool`): metric vượt ngưỡng, đỉnh metric, nhóm trace, nhóm log. |
| 4 baseline điểm bất thường | `run_baseline` (`rca/cli.py`); `window_rows`, `rank`, `node_scores`, `propagate` (`baselines.py`) | Cửa sổ và candidate nhận nó (`attribute`; ngưỡng tĩnh: `static_candidates`, candidate → khóa vượt), điểm từng candidate trước khi xếp (`scores`), `ranking`. Graph-aware simple có thêm `node_scores`, kết quả lan truyền và đường. |
| `base-manual-auto` | `run_manual` (`rca/cli.py`); `trace_order`, `deepest_client`, `slow_path`, `_error_logs` (`manual.py`) | Dashboard RED, số trace có span lỗi/chậm và đầu thứ tự mở. Từng trace đã đọc: số span, các span trên nhánh lỗi/chậm (`slow_path`), span kết luận, candidate được bỏ phiếu. Log lỗi đã đọc theo trace, phiếu, các bước, evidence, và việc có lùi về dashboard hay không (kèm panel dùng). |
| `simplerca` | `run_simplerca` (`rca/cli.py`); `_p95_by_service`, `_log_hits` (`simplerca.py`) | Cửa sổ tham chiếu và phân tích, cảnh báo từng service (tín hiệu, giá trị). p95 span vào của mọi service ở đoạn tham chiếu và đoạn phân tích. Số log lỗi của mọi service. |
| `baro` | `run_incident` (`rca/cli.py`) | Đoạn trước và sau, điểm từng cột metric theo thứ tự của `baro()`, `insufficient`. |

File output: `out/<đích>/<run_id>/<phương pháp>/<incident_id>.json`, schema `error-analysis-replay.v1`. `lineage` ghi:
- `analysis_code_commit` = `599f9a0…` và `analysis_code_dirty` = `false` (code, config của worktree freeze đã kiểm sạch; `freeze.mjs check` đọc hai trường này);
- prediction đích (đường dẫn với `<work>`/`<predictions>`, sha256, commit đã sinh nó);
- lệnh đã chạy (đường dẫn máy thay bằng `<work>`, `<freeze>`, `<results>`, `~`);
- cách kiểm trùng.

Số vô cực (cửa sổ im lặng) ghi là chuỗi `"inf"`.

## Giá trị không lấy được hoặc không ghi

Không lấy được bằng giá trị trả về hay bọc hàm mà không sửa code (biến cục bộ hoặc nằm trong thư viện ngoài):

- **SimpleRCA:** trung bình, độ lệch chuẩn và p95 của từng chuỗi metric (biến cục bộ của `metric_alert`).
- **BARO:** thống kê robust của từng cột bên trong `baro()` của RCAEval.

Lấy được nhưng chưa ghi:

- **Engine:**
  - hệ số thời gian của từng đường: bọc được hàm `consistency` mà `score_components` truyền vào `explain`. Hiện chỉ ghi giá trị đường (= hệ số × tích prior), loại mũi tên, prior (`explaining_arcs`) và dung sai (`path_consistency`), nên hệ số suy ra được;
  - mọi đường đã duyệt; chỉ ghi đường tốt nhất của từng cặp (`explain`).
- **SimpleRCA:** chuỗi tham chiếu và cửa sổ của từng metric (đối số của `metric_alert`). Đối số không mang tên metric, nên gắn tên phải dựa vào thứ tự lặp, mà card không cho tự dựng. Chỉ ghi cảnh báo (có tên metric và giá trị gây cảnh báo).
- **BARO:** khung metric của incident (đối số của `run_baro`). Không ghi vì lớn; chỉ ghi điểm từng cột.
- **`base-manual-auto`:** toàn bộ span của các trace không đọc tới. Chỉ ghi số trace có span lỗi/chậm và đầu thứ tự mở.
- Dòng z đầy đủ của từng metric evidence (`_Metric.row`).

## Đối chiếu với case study C6 mục 3.3 (`rq4-full`)

Theo card, đối chiếu các giá trị case study đã dựng lại với phát lại (`out/rq4-full/test-c6-normal-mixed-s3001-20261202t220113z/rca-engine/inc-1db6987f07e74c9a.json`). `tests/test_ea_case_study.py` kiểm từng dòng.

| Case study dựng lại | Phát lại | Khớp |
| --- | --- | --- |
| 9 cửa sổ vượt ngưỡng hoặc im lặng, cột "Thuộc về" (`case-study-c6/out/windows.md`) | Cùng 9 cửa sổ, cùng `top_key`, cùng candidate nhận | Có |
| Triệu chứng `gateway` từ 22:19:45 | `symptoms.gateway.onset` = 22:19:45 | Có |
| Triệu chứng `ai-worker` từ 22:20:00 | `symptoms.ai-worker.onset` = 22:20:00 | Có |
| Onset của `identity` không muộn hơn 22:20:00 | `onsets.identity` = 22:20:00 | Có |
| P(`identity`) = 1, đường tốt nhất `identity → ai-worker` | P = 1 (1,0000000000000002 trước làm tròn), `best_paths.identity` = `identity → ai-worker` | Có |
| Cả hai triệu chứng được giải thích với hệ số 1 | `explanations.identity`: `ai-worker` và `gateway`, cùng giá trị 1 | Có |
| Graph có cạnh auth `gateway → identity` và `ai-worker → identity`, cả hai đã quan sát | Cả hai có trong `graph_edges`, `observed` = true | Có |
| Mũi tên auth `identity → gateway` (prior 1, dung sai 90 s) và mũi tên sync (dung sai 15 s) | Cả hai có trong `explaining_arcs`, prior 1; `path_consistency.tolerance_seconds`: auth 90, sync 15 | Có |

**Một chỗ khác cách viết:** case study nói triệu chứng `gateway` được giải thích qua mũi tên auth (dung sai 90 s) và mũi tên sync "cũng đạt". Giá trị trung gian cho thấy đường engine ghi lại cho `gateway` là **mũi tên sync** (`edge_types` = `["sync"]`), onset của `identity` đúng biên 22:19:45 + 15 s. Mũi tên auth cho cùng giá trị 1, nên hai đường hòa và luật phân xử của `_best` (giá trị, độ dài, thứ tự node) giữ đường gặp trước.

Không đổi số nào: P vẫn bằng 1. Nếu mũi tên sync không đạt, đường auth với giá trị 1 vẫn được chọn. Case study đã sửa câu này ở task-03 (điểm 5).

Run validation C6 cho thấy cùng mẫu: đường ghi lại cho `gateway` là mũi tên sync, onset của `identity` đúng biên 15 s, và mũi tên auth `identity → gateway` có trong `explaining_arcs`. Kết luận về điểm này là việc của task-03.

## Error analysis C3 (task-02 tuần 21)

Báo cáo: [final-test-error-analysis-c3-v1](../../../../../docs/processed/architecture/final-test-error-analysis-c3-v1.md).

- `c3_delay.py` (cần `pyarrow`, môi trường training): dòng thời gian phát hiện của 4 run C3 và run validation C3. Script đọc ground truth, log tải (`actions.jsonl`), span `ai-worker → ai-llm-provider`, cửa sổ `fused` và incident record; ghi `out/c3-detection-delay.json`.
  - Dừng khi độ trễ tính được khác `detection_delay_seconds` của artifact.
  - Dừng khi chuỗi 4 cửa sổ từ cửa sổ đầu của incident không cho đúng `detected_at`.
  - Không gọi code pipeline.
- `c3_tables.py` (thư viện chuẩn): sinh 8 bảng của báo cáo từ `out/` và `../rca/`, ghi `out/c3-tables.md`. `--check <tài liệu>` so bảng trong tài liệu với bảng sinh ra. Các ghi chú bảng nói "script kiểm" là điều kiện script dừng nếu sai.

```bash
uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training python c3_delay.py
python3 c3_tables.py
python3 c3_tables.py --check ../../../../../docs/processed/architecture/final-test-error-analysis-c3-v1.md
```

## Error analysis C2, C4, C6 và suy giảm (task-03 tuần 21)

Báo cáo: [final-test-error-analysis-c2-c4-c6-v1](../../../../../docs/processed/architecture/final-test-error-analysis-c2-c4-c6-v1.md).

- `degradation.py` (cần `pyarrow`): incident `fused` (kèm nhãn của `../rca/<điều kiện>/detection.json`) và cửa sổ `fused` trong khoảng fault của 16 fault run ở 7 điều kiện. Thêm cửa sổ `gateway` trước fault của `test-c4-normal-mixed-r2` và bảng feature `edge_windows` của cạnh tới `media-minio` ở C4. Ghi `out/degradation-detector.json`; không gọi code pipeline.
- `simplerca_noise.py` (cần `pyarrow`): kiểm xấp xỉ cảnh báo metric của SimpleRCA chỉ có do nhiễu dấu phẩy động (luật 2σ so sánh số thực không dung sai; báo cáo mục 5.1). Script **tính lại** luật từ feature 30 s, không phải phát lại:
  - trước tiên kiểm mỗi cảnh báo đã ghi trong `out/<điều kiện>/<run>/simplerca/` khớp phép tính lại (cùng thực thể, cùng giá trị kích hoạt) và thứ hạng tính lại khớp artifact; lệch thì dừng;
  - rồi tính lại với dung sai tương đối 1e-9, ghi cảnh báo chỉ do nhiễu, top-3 và hạng root cause trước và sau vào `out/simplerca-noise.json`: `runs` cho `rq4-full`, `conditions` cho 6 điều kiện E3 (thêm ở task-04, sau khi Bách chọn ghi nhiễu thành sai lệch đã đo; báo cáo mục 5.1, bảng `simplerca-noise-e3`).

  Mọi file feature đọc từ thư mục làm việc được kiểm sha256 với `pipeline-manifest.json` đã commit, như `degradation.py`.
- `c246_tables.py` (thư viện chuẩn; dùng chung định dạng và phép kiểm với `c3_tables.py`): sinh 14 bảng của báo cáo, ghi `out/c246-tables.md`, `--check <tài liệu>`. Script dừng khi dữ liệu trái các ghi chú "script kiểm":
  - cột Kết quả của bảng incident trước fault phải khớp luật gộp của `correlate` (còn mở, `merge_gap`, cửa sổ tương quan); ở `rq4-full` không cửa sổ nào của service đó vượt; số incident trước fault bằng số FP tăng so với `rq4-full`;
  - SimpleRCA không được có cảnh báo `duration_p95` khi thiếu dữ liệu ở một trong hai đoạn;
  - dashboard dẫn đầu phải là hạng 1 của artifact;
  - ở bảng nhiễu SimpleRCA theo điều kiện, run đổi service hạng 1 không được có root cause ở một trong hai phía, và `rq4-drop-m` không được có cảnh báo metric.

```bash
uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training python degradation.py
uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training python simplerca_noise.py
python3 c246_tables.py
python3 c246_tables.py --check ../../../../../docs/processed/architecture/final-test-error-analysis-c2-c4-c6-v1.md
```

## Test

CI chỉ chạy `tests/` của project, nên test ở đây chạy tay:

```bash
cd aiops-platform/training
uv run --frozen --project ~/DATN/wt-frozen-final-test-v1/aiops-platform/training \
  python -m pytest -p no:cacheprovider evaluations/final-test-v1/error-analysis/tests
```

- `test_ea_verify.py`, `test_ea_capture.py`, `test_ea_replay_write.py`: dữ liệu dựng tay. Chúng kiểm:
  - phép so: lệch `verdict`, `score`, `rank`, `candidate`, `components`, số phần tử, trường khác trong ranking, `model.inputs`; incident thiếu hoặc thừa;
  - phần bọc hàm: trả nguyên giá trị, ghi lời gọi lồng nhau, khôi phục hàm gốc, giữ exception;
  - phần đổi sang JSON;
  - phần ghi: không ghi file nào khi có file khác nội dung;
  - phần đọc thủ tục: cờ engine lệch `cli_flags` thì dừng.
- `test_ea_case_study.py`: đối chiếu ở mục trên, đọc `out/` đã commit.
- `test_ea_c3.py`: định dạng số, phép kiểm bảng (bảng đổi, thiếu, thừa), bảng trong báo cáo C3 trùng bảng sinh ra, ghi chú "script kiểm" dừng việc sinh bảng khi dữ liệu trái ghi chú, và chỉ nhận output phát lại bằng code freeze sạch.
- `test_ea_c246.py`: bảng trong báo cáo C2, C4, C6 trùng bảng sinh ra; các ghi chú "script kiểm" dừng việc sinh bảng khi dữ liệu trái ghi chú.
- `test_ea_simplerca_noise.py` (cần `pyarrow`): luật tính lại trên chuỗi dựng tay (nhiễu dấu phẩy động vượt khi không dung sai, không vượt khi có; giá trị thật sự lệch vẫn vượt); output phủ đúng mọi fault run có incident matched của `rq4-full` và 6 điều kiện E3; sinh lại đúng `out/simplerca-noise.json` (cần thư mục làm việc).
- `test_ea_degradation.py` (cần `pyarrow`): phần đọc cửa sổ của `degradation.py` trên dữ liệu dựng tay, và sinh lại đúng `out/degradation-detector.json` (cần thư mục làm việc).
- `test_ea_c3_delay.py` (cần `pyarrow`): `c3_delay.py` trên run dựng tay (job, lời gọi, cửa sổ; dừng khi chuỗi không cho `detected_at` hoặc độ trễ khác artifact), và sinh lại đúng `out/c3-detection-delay.json` (cần thư mục làm việc).
- `test_ea_replay_frozen.py` (cần môi trường freeze và thư mục làm việc, thiếu thì bỏ qua):
  - mọi lệnh ở mục Lệnh sinh lại đúng từng byte các file phát lại trong `out/`, và mọi file phát lại đã commit thuộc một lệnh;
  - prediction đích bị sửa (điểm, thứ hạng, verdict, thành phần, evidence) hoặc thiếu file thì lệnh thoát 1 và không ghi file nào.

## Không ghi vào worktree freeze

- `sys.dont_write_bytecode` bật trước khi import code freeze, nên không có `__pycache__` mới.
- Trước khi chạy, `replay.py` đòi HEAD của worktree chứa `aiops_training` là `599f9a0`, và `src/`, `configs/`, `baselines/`, `experiments/freeze/` sạch.
- Trước và sau khi chạy, script so `git status --porcelain --ignored --untracked-files=all` của worktree đó (gọi git với `--no-optional-locks` để không lấy `index.lock`). Khác thì dừng, không ghi output.
- Kiểm này bắt file mới, file bị xóa và file theo dõi bị sửa. Nó không bắt nội dung đổi của file bị ignore, và không thấy việc `uv run` làm với `.venv` trước khi Python chạy. Với `--frozen`, `uv` không sửa môi trường đã đồng bộ; lúc phát triển đã kiểm `mtime` của `.venv` không đổi sau khi chạy.
- `--out-root` của lệnh là thư mục tạm, xóa sau khi chạy. Không có lệnh kiểm riêng cho thư mục làm việc của thủ tục: điều này đúng do cách dựng lệnh, và review đã kiểm bằng `find -newer` (không có file mới).
