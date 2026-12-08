# Kịch bản demo v1

> **Task:** `task-03_prepare-demo-script` (tuần 22).
>
> **Trạng thái:** viết và chạy thử ngày 08/12/2026 trên clone sạch của runbook, ở `ab70fca` (mục 7).
>
> **Tài liệu liên quan:**
> - [runbook tái lập](reproducibility-runbook-v1.md): yêu cầu máy, dựng stack, chạy run pilot, dọn dẹp. Kịch bản không lặp lại các bước đó;
> - [báo cáo phát hiện](../architecture/final-test-detection-report-v1.md), [báo cáo RCA](../architecture/final-test-rca-report-v1.md), [findings](../architecture/final-test-findings-v1.md), [case study C6](../architecture/final-test-case-study-c6-v1.md): số liệu final test. Mọi bảng trong đó sinh từ gói [`final-results-v1`](../../../aiops-platform/training/evaluations/final-test-v1/results-freeze/README.md);
> - [explanations-v2/16](../explanations-v2/16-week-18-rca-engine-and-m4.md) mục 8: demo Gate M4 (01/12/2026), thời gian từng bước;
> - [observability README](../../../aiops-platform/observability/README.md): Grafana, dashboard.

## 1. Mục tiêu và cách chia thời gian

Demo trực tiếp **13 phút**, đi qua đủ chuỗi giá trị của đồ án: testbed dưới tải bán thực → tiêm lỗi → phát hiện incident → RCA xếp hạng service kèm evidence → đối chiếu ground truth → nối với kết quả final test.

Một run dài 48 phút workload (warm-up, lỗi ở phút 18, recovery), cả vòng runner khoảng 62–65 phút. Không thể chạy trọn trước hội đồng, nên chia hai phần:

| Phần | Làm khi nào | Gồm |
| --- | --- | --- |
| **Chuẩn bị trước** | Trong 24 giờ trước buổi demo (Prometheus, Loki, Tempo giữ dữ liệu 24 giờ; Prometheus còn giới hạn 512 MB), xong ít nhất 30 phút trước giờ trình bày | Build image; chạy run C2 (dự phòng) rồi run C6 (chính) bằng runner; giữ stack chạy, **không dọn dẹp** |
| **Chạy trực tiếp** | Trước hội đồng | Xem stack, xem Grafana trên dữ liệu của run C6, chạy pipeline phân tích một lệnh trên telemetry đã export (khoảng 65 giây), đọc evidence, đối chiếu ground truth |

Nói rõ với hội đồng ngay từ đầu: run được chạy trước vì workload dài 48 phút; phần phân tích chạy lại tại chỗ và không đọc đáp án.

## 2. Chọn case

| Case | Lỗi | Độ trễ phát hiện `fused`, final test | RCA engine, final test | Đánh giá cho demo |
| --- | --- | --- | --- | --- |
| **C6 (chính)** | `identity` bị `docker pause` 300 s | 62,4–67,5 s | 4/4 | Lỗi lan rõ: đăng nhập lỗi ngay, sau khi token dịch vụ hết hạn (TTL 60 s) mọi route qua `gateway` lỗi; worker gọi qua `identity` cũng bị ảnh hưởng. Evidence đủ ba modality (metric im lặng, trace lỗi, log lỗi), dễ đọc. Có case study riêng. SimpleRCA và BARO trượt cả 4 run |
| **C2 (dự phòng)** | `course` chậm khi gọi `course-postgres` | 66,2–81,6 s | 4/4 | Về RCA, đơn giản và ổn định nhất: mọi phương pháp đều đúng 4/4. Đã chạy trọn ở lần thử runbook ngày 08/12/2026 |
| C3 | Nhà cung cấp LLM chậm | 149,1–454,5 s | 4/4 | Không chạy trực tiếp: độ trễ dài, triệu chứng chỉ có khi job AI đầu tiên đến; engine dựa vào một tín hiệu duy nhất (findings F1). Chỉ nhắc bằng số của final test (bước 6) |
| C4 | `media` chậm | 82,1–158,6 s | 4/4 | Không chọn: độ trễ phát hiện dao động hơn (82–159 s giữa các lần lặp); kết quả của SimpleRCA đổi giữa lần lặp 2–4, BARO chỉ đúng ở lần lặp 5 (findings mục 4.2) |

Nguồn: độ trễ là bảng `e1-delay` của báo cáo phát hiện (`e1/fused.json`, `summary.detection_delay.by_case`); Top-1 là bảng `e2-per-case` của báo cáo RCA (`rca/rq4-full/<phương pháp>.json`, `summary.per_case.<case>.end_to_end`).

**Giới hạn của C6 phải nói ra:** mốc xếp hạng hằng cũng đúng 4/4 run C6, và bốn baseline dựa trên điểm bất thường cũng đúng 4/4. C6 cho thấy chuỗi evidence của engine; nó không phân biệt được engine với các phương pháp đó (case study C6 mục 0, findings mục 4.3). Chỗ engine khác bốn baseline điểm bất thường là C3 (bước 6); ở C3 `base-manual-auto` cũng đúng 4/4, nhờ cùng luật quy về service phụ thuộc (findings F1).

## 3. Chuẩn bị trước buổi demo

### 3.1. Checklist máy

| Mục | Kiểm | Đạt khi |
| --- | --- | --- |
| RAM | `free -h` | `available` ≥ 8 GB trước khi chạy run; dừng ứng dụng không cần (trình duyệt chỉ giữ tab demo) |
| Đĩa | `df -h ~` | Trống ≥ 20 GB |
| Cổng | `ss -ltn` | Các cổng ở runbook mục 2.1 trống, nhất là `3000` (k6 luôn gọi gateway ở đây) và `3008` (Grafana) |
| Volume | `docker volume ls` | Không có stack `aiops-lms` nào khác cần giữ: runner xóa mọi volume `aiops-lms_*` (runbook mục 2.1, cảnh báo volume) |
| Clone | `git status --short` trong clone | Không có file chưa theo dõi; chỉ có thể có ` M aiops-platform/experiments/ledger.jsonl` (dòng của run pilot trước) |
| Image | runbook mục 2.4 | 16 image build xong |
| File ngoài Git | runbook mục 2.3 | sha256 kế hoạch phiên `471ef74a…` |
| Grafana | mở `http://127.0.0.1:3008` | Đăng nhập `admin` / `grafana-local-only` (giá trị trong `aiops-platform/observability/.env.example`) |

### 3.2. Chạy hai run, C2 trước, C6 sau

Theo runbook mục 2.5–2.7, mỗi run một spec ngoài clone (`split: pilot`, không có `run_id`):

```bash
mkdir -p ~/datn-run
for c in C2 C6; do
  cat > ~/datn-run/pilot-$c.json <<EOF
{
  "schema": "run-spec.v1",
  "split": "pilot",
  "repeat_index": 0,
  "workload": { "profile": "normal-mixed", "seed": 41 },
  "fault": { "case": "$c", "align_peak": false },
  "notes": "Run chuẩn bị cho buổi demo. Không thuộc dataset."
}
EOF
done
```

Tạo `~/datn-run/run.sh` **một lần** bằng khối lệnh của runbook mục 2.6 (dòng `cat > ~/datn-run/run.sh` tới `chmod`). Sau đó mỗi run chạy đúng các lệnh dưới đây, **không chạy lại dòng `cat > run.sh`** (nó viết lại `SPEC` về spec C2 của runbook):

```bash
for c in C2 C6; do                               # C2 trước, C6 sau
  sed -i "s|^SPEC=.*|SPEC=\"\$HOME/datn-run/pilot-$c.json\"|" ~/datn-run/run.sh
  grep -q "pilot-$c.json" ~/datn-run/run.sh || { echo "SPEC sai"; break; }
  rm -f ~/datn-run/run-$c.log
  systemd-run --user --unit=datn-run-$c --collect -p Environment="PATH=$PATH" \
    -p StandardOutput=append:$HOME/datn-run/run-$c.log ~/datn-run/run.sh
  while systemctl --user is-active --quiet datn-run-$c; do sleep 60; done
  grep '^== ' ~/datn-run/run-$c.log
done
```

Mỗi run khoảng 80 phút gồm phân tích, tổng khoảng 2 giờ 40 phút. Vòng lặp chờ unit xong mới sang case sau; chạy nó trong `tmux` hoặc giữ terminal mở. Log của C2 ở `~/datn-run/run-C2.log`, của C6 ở `~/datn-run/run-C6.log`. Run C2 lỗi thì vòng lặp vẫn chạy C6; xong thì đọc cả hai log.

- **C6 phải là run cuối.** Runner của run sau xóa volume của stack, nên chỉ run cuối còn dữ liệu trên Grafana. Telemetry đã export của C2 vẫn nằm trong `runs/<run_id>/telemetry` và phân tích lại được không cần stack.
- Kiểm cả hai run theo runbook mục 2.7: `completed`, ba cổng (C6 có `data_quality: partial` vì `telemetry_silent:identity`, đúng bản chất lỗi), `raw-verification` `pass`, RCA engine hạng 1 trùng `root_cause_service`.
- Nếu run C6 không đạt: chạy lại C6 (runner tự sinh `run_id` mới). Hết thời gian thì demo bằng C2 (mục 5).

### 3.3. Ngay trước giờ trình bày

```bash
cd ~/datn
R=$(sed -n 's/^== run_id //p' ~/datn-run/run-C6.log)     # run C6
AID='analyze-*'                                           # bản phân tích B3 tạo; dự phòng: AID=runbook
RUN=aiops-platform/experiments/runs/$R
free -h                                                    # available ≥ 4 GB cho bước phân tích
python3 -c "
import json, datetime as d
g = [json.loads(l) for l in open('$RUN/faults.jsonl')]
t = {e['event']: d.datetime.fromisoformat(e['ts']) for e in g}
ms = lambda x: int(x.timestamp() * 1000)
print(f'http://127.0.0.1:3008/d/aiops-lms-service-overview?from={ms(t[\"fault.activate\"]) - 600000}&to={ms(t[\"fault.deactivate\"]) + 600000}&var-service=gateway&var-service=identity')"
```

- Mở URL in ra trong trình duyệt: dashboard `AIOps LMS — Service overview`, khung giờ từ 10 phút trước lỗi tới 10 phút sau khi gỡ, lọc `gateway` và `identity`. Dashboard dùng giờ UTC.
- Terminal: chữ cỡ lớn, đứng ở gốc clone, đã có `R`, `RUN`, `AID`. Mọi lệnh của mục 4.1 chạy trong **cùng terminal này**; tab mới không có các biến đó.
- Mở sẵn bảng `e2-per-case` của báo cáo RCA và hình `e2-top1.svg` (bước 6).
- Không chạy lại runner, không chạy dọn dẹp cho tới khi demo xong.

## 4. Kịch bản từng bước

Thời điểm tính từ lúc bắt đầu demo. Số "lần thử" là số đo trên run C6 chuẩn bị ngày 08/12/2026 (`pilot-c6-normal-mixed-s41-20261208t071948z`); số "final test" có nguồn trong gói `final-results-v1`.

| Thời điểm | Màn hình hoặc lệnh | Câu nói ngắn | Hội đồng cần thấy |
| --- | --- | --- | --- |
| 0:00–1:00 | (không có) | Bài toán: khi LMS microservice có sự cố, chỉ ra service gốc kèm bằng chứng từ metric, trace, log. Demo đi qua một run C6 chạy trước, phân tích chạy lại tại chỗ | Chuỗi sáu bước của demo |
| 1:00–2:30 | **B1.** Terminal: lệnh `ps` ở dưới. Grafana: panel *Request rate*, *Latency p95* trước lỗi | Testbed 11 runtime LMS cùng hạ tầng, observability và lớp tiêm lỗi; tải phát lại từ log Moodle công khai | 23 container `healthy`; request rate của `gateway` và `identity` có tải trước lỗi |
| 2:30–4:00 | **B2.** Terminal: nhật ký tiêm lỗi. Grafana: *Request rate*, *Error ratio*, *Dependency lỗi*, *Log lỗi*, *Log volume theo severity* quanh mốc lỗi | `identity` bị pause 5 phút. Đăng nhập lỗi ngay; sau khi token dịch vụ hết hạn (TTL 60 s) mọi route qua `gateway` lỗi | `fault.activate` 07:38:26, `fault.deactivate` 07:43:26. `identity` im lặng (đường request rate phẳng, 07:40–07:43); error ratio của `gateway` lên 1,0; lỗi phụ thuộc `gateway-identity-token`; *Log volume*: khoảng 440 log lỗi/phút ở `gateway` |
| 4:00–6:00 | **B3.** Terminal: `scripts/demo_analyze.sh` | Một lệnh: telemetry → kiểm chất lượng → feature → detector → incident → RCA engine, kèm 7 phương pháp so sánh đã đóng băng. Pipeline không đọc ground truth | Lần thử: 65 giây, mã thoát 0. Incident lúc 07:39:40, triệu chứng `gateway`. Top-3: `identity` 0,800 (`dependency_unavailable`), `media-worker` 0,297, `notification` 0,295 |
| 6:00–8:00 | **B4.** Terminal: evidence của hạng 1. Grafana: bảng *Trace lỗi gần đây*, mở một trace | Điểm gồm năm thành phần A, T, P, E, V. Evidence đến từ cả ba modality | A, T, E, V = 1; P = 0 (xem ghi chú dưới bảng). Năm evidence: `identity` im lặng từ 07:38:45; 141 span lỗi `gateway-identity-token`; 130 log `dependency.failure`; p95 cạnh `gateway → identity` tăng; 72 span lỗi `gateway-identity`. Trace lỗi trong Grafana trùng evidence |
| 8:00–9:00 | **B5.** Terminal: ground truth, kiểm độc lập, độ trễ | Ground truth sinh từ nhật ký tiêm lỗi và được kiểm lại trên telemetry thô | `root_cause_service = identity`; 7/7 kiểm `pass`; độ trễ phát hiện 73,7 s (run pilot, không thuộc dataset, không so với khoảng của final test). Engine đúng; SimpleRCA xếp `media`, BARO xếp `ai` |
| 9:00–12:00 | **B6.** Báo cáo RCA, bảng `e2-per-case` và hình `e2-top1.svg`; findings mục 0 | Final test trên 16 fault run, mỗi case 4 run | Xem mục 4.2 |
| 12:00–13:00 | (không có) | Tóm tắt; giới hạn chính: 16 run không độc lập, engine phát triển trên cùng bốn case | Mời câu hỏi |

Ghi chú để trả lời hội đồng:
- **P = 0 ở run này, P = 1 ở case study.** Bản đăng ký mục 7 điểm 2 đã nêu trước P của C6 có thể bằng 0; demo Gate M4 cũng ra P = 0, điểm 0,800. Run test `test-c6-normal-mixed-r2` của case study có P = 1, điểm 1,0, vì có triệu chứng ở `ai-worker` được giải thích qua mũi tên `identity → ai-worker` (case study mục 3.3). Run mới ngày demo có thể ra một trong hai.
- **Evidence p95 "bắt đầu 07:38:15", trước `fault.activate` 07:38:26.** Mốc là đầu cửa sổ 30 s chứa thời điểm lỗi, không phải tín hiệu có trước lỗi.

### 4.1. Lệnh của từng bước

```bash
# B1: stack
docker compose --env-file docker-compose/.env -p aiops-lms -f docker-compose/compose.full.yaml \
  -f aiops-platform/faults/compose.faults.yaml ps --format 'table {{.Service}}\t{{.Status}}'

# B2: nhật ký tiêm lỗi
python3 -c "
import json
for e in map(json.loads, open('$RUN/faults.jsonl')):
    print(e['ts'], e['event'], ' '.join(' '.join(s['argv']) for s in e.get('steps', [])))"

# B3: pipeline một lệnh trên telemetry đã export
(cd aiops-platform/training && scripts/demo_analyze.sh ../experiments/runs/$R)

# B4: evidence của hạng 1 (bản phân tích mới nhất theo AID)
python3 -c "
import glob, json
f = sorted(glob.glob('aiops-platform/training/results/pipeline/$R/$AID/results/rca-engine/$R/inc-*.json'))[-1]
d = json.load(open(f)); c = d['ranking'][0]
print(d['incident_id'], c['candidate']['service'], c['score'], c['mechanism'], c['components'])
for e in c['evidence']: print('-', e['kind'], e.get('summary', ''))"

# B5: ground truth và kiểm độc lập
python3 -c "
import json, datetime as d
g = json.load(open('$RUN/ground-truth.json'))
r = json.load(open('$RUN/raw-verification.json'))
s = json.load(open(sorted(__import__('glob').glob('aiops-platform/training/results/pipeline/$R/$AID/summary.json'))[-1]))
t = lambda x: d.datetime.fromisoformat(x)
print('root cause:', g['root_cause_service'], g['fault_type'], g['fault_start'])
print('kiểm độc lập:', sum(c['pass'] for c in r['checks']), '/', len(r['checks']))
print('số incident:', len(s['incidents']))
i = s['incidents'][0]
print('phát hiện:', i['incident_id'], i['detected_at'], 'trễ', round((t(i['detected_at']) - t(g['fault_start'])).total_seconds(), 1), 's')
print('hạng 1:', i['top1_by_method'])"
```

Bước B3 viết kết quả vào `aiops-platform/training/results/pipeline/<run_id>/analyze-<UTC>/` (gitignore). **Không dùng cờ `--export` của `demo_analyze.sh`:** cờ này đọc `<run>/k6-summary.json`, còn runner ghi file ở `<run>/workload/k6-summary.json`. Muốn export lại từ stack thì gọi thẳng `analyze --k6-summary` như runbook mục 2.6.

### 4.2. Bước 6: nối với final test

Đọc từ báo cáo, không đọc thuộc lòng. Mỗi ý kèm nguồn trong gói `final-results-v1`:

| Ý | Số | Nguồn |
| --- | --- | --- |
| Phát hiện | 4 detector phát hiện 16/16 fault run, 0 báo động giả trên 6 run khỏe (4,29 giờ). Độ trễ `fused` ở C6: 62,4–67,5 s. Độ trễ của run chuẩn bị (B5) là run pilot, không thuộc dataset, không so với khoảng này | Báo cáo phát hiện, bảng `e1-delay`, `e1-healthy` (`e1/<detector>.json`) |
| RCA theo case | Engine 4/4 ở cả bốn case; `base-manual-auto` cũng 4/4 ở cả bốn case. C6: SimpleRCA 0/4, BARO 0/4; bốn baseline điểm bất thường 4/4; xếp hạng hằng 4/4 | Báo cáo RCA, bảng `e2-per-case` (`rca/rq4-full/<phương pháp>.json`) |
| Chỗ engine khác baseline điểm bất thường | C3: engine và `base-manual-auto` 4/4; ngưỡng tĩnh, Max anomaly, Earliest anomaly, Graph-aware simple 0/4. Tín hiệu duy nhất do `ai-worker` quan sát; engine và `base-manual-auto` cùng quy nó về `ai` (F1) | Bảng `e2-per-case`; findings mục 5.1 |
| Kiểm định đăng ký | Engine so với SimpleRCA và BARO: **đạt** (b = 9, c = 0, p Holm 0,0156). So với ngưỡng tĩnh và Max anomaly: **không đủ bằng chứng để kết luận khác biệt** (b = 4, c = 0, p Holm 0,2500) | Báo cáo RCA, bảng `e2-main` (`compare/e2-main.json`) |
| Giới hạn | 16 fault run không độc lập; engine phát triển trên cùng bốn case | Findings mục 6 |

Câu chữ:
- Ngưỡng tĩnh, Max anomaly (họ `e2-main`): chỉ được nói "không đủ bằng chứng để kết luận khác biệt".
- `base-manual-auto`: ở điều kiện đầy đủ (`rq4-full`) chỉ là so sánh mô tả, b = c = 0, không có cặp bất đồng nào (báo cáo RCA, bảng `e2-descriptive`). Kiểm định đăng ký với `base-manual-auto` là họ E3 `e3-engine-vs-manual`: không đủ bằng chứng để kết luận khác biệt.
- Không nói "ngang", "tương đương" hay "tốt hơn".

## 5. Phương án dự phòng

| Sự cố | Nhận biết | Xử lý |
| --- | --- | --- |
| Stack không lên khi chuẩn bị | Runner thoát khác 0 ở bước reset; `up --wait` lỗi | Runbook mục 4. Không kịp sửa thì demo bằng run chuẩn bị từ trước: B3–B6 chỉ cần telemetry đã export, không cần stack. Lấy `R` của run C6 `completed` gần nhất bằng lệnh dưới bảng. Thay Grafana bằng video (mục 6) |
| Run C6 lỗi hoặc không ra incident | `run-manifest.json` không `completed`, cổng không đạt, `summary.md` không có incident | Chạy lại C6 nếu còn hơn 80 phút (chỉ phần C6 của vòng lặp mục 3.2). Nếu không, dùng run C2: `R=$(sed -n 's/^== run_id //p' ~/datn-run/run-C2.log)`, chạy lại `RUN=…` ở mục 3.3; bỏ Grafana vì run C6 đã reset stack sau C2 |
| Stack sập giữa buổi demo | Grafana không mở được | B3–B6 vẫn chạy được trên telemetry đã export; phần Grafana xem trong video |
| `demo_analyze.sh` lỗi khi demo | Mã thoát khác 0 | Đặt `AID=runbook` (bản phân tích lúc chuẩn bị, do `run.sh` tạo) rồi chạy B4, B5; mở `aiops-platform/training/results/pipeline/$R/runbook/summary.md`. Mã thoát theo bước ở runbook mục 4 |
| Mất mạng | | Mọi dịch vụ chạy cục bộ khi image đã build và dữ liệu đã có. `demo_analyze.sh` gọi `uv run` không có `--offline`; chưa thử khi mất mạng. Nếu B3 lỗi vì mạng, xử lý như dòng trên |
| Máy treo hoặc hết RAM | | Video dự phòng |

Lệnh lấy run C6 `completed` gần nhất (bỏ qua run vừa lỗi, vì runner tạo thư mục run trước khi reset stack; tên run có giờ UTC nên lấy tên lớn nhất):

```bash
R=$(python3 -c "
import glob, json, os
ok = [p for p in glob.glob('aiops-platform/experiments/runs/pilot-c6-*')
      if os.path.isfile(p + '/run-manifest.json') and json.load(open(p + '/run-manifest.json'))['status'] == 'completed']
print(os.path.basename(max(ok)) if ok else '')")
echo "$R"
```

## 6. Video dự phòng

Bách quay màn hình theo đúng mục 4 trên run C6 đã chuẩn bị, cả phần Grafana. Video lưu ngoài Git; nơi lưu ghi trong card task-03. Theo quyết định của Bách ngày 08/12/2026, video quay ở tuần 23 cùng buổi tập dượt có bấm giờ.

## 7. Nhật ký chạy thử (08/12/2026)

Clone sạch của runbook (`~/DATN/runbook-clean-20261208`) chuyển lên `main` tại `ab70fca`; spec, script và log ở `~/DATN/runbook-work/demo-c6/`, ngoài clone. Image đã build ở lần thử runbook cùng ngày. Chỉ chạy run C6; run C2 dự phòng dùng run đã chạy ở lần thử runbook (`pilot-c2-normal-mixed-s41-20261208t045200z`, stack đã dọn nên không có Grafana).

| Bước | Kết quả | Thời gian |
| --- | --- | --- |
| Chờ RAM | Một tiến trình test của dự án khác giữ khoảng 3,9 GB; chờ tới khi `available` khoảng 9.000 MB | |
| Run C6 bằng `run.sh` của runbook mục 2.6 (lần đầu chạy trọn bản công bố; chỉ đổi `CLONE`, `SPEC`, `--analysis-id demo`) | `pilot-c6-normal-mixed-s41-20261208t071948z`, `completed`; execution `pass`, data_quality `partial` (`telemetry_silent:identity`), ground truth `valid`; `verify` `pass`; `analyze` thoát 0 | runner 62 phút 10 giây, `analyze` 14 phút 50 giây |
| Lỗi tiêm | `container pause identity` 07:38:26,334 → `unpause` 07:43:26,312 (UTC) | 300 s |
| Grafana | `api/health` 200 (Prometheus giữ 24 giờ hoặc tối đa 512 MB); dashboard `aiops-lms-service-overview` 15 panel, giờ UTC. Truy vấn các panel bằng API của Prometheus, Loki, Tempo trên khung giờ lỗi: request rate `identity` 0 từ 07:40 tới 07:43; error ratio `gateway` 0,97–1,00 từ 07:40 tới 07:43; lỗi phụ thuộc `gateway-identity-token`; 355–483 log lỗi/phút của `gateway`; Tempo trả trace lỗi của `gateway` | chưa xem bằng mắt trên UI |
| Tổng duyệt mục 3.3 và 4.1 theo thứ tự trong một script (lệnh chép nguyên từ tài liệu bản trước review, chỉ đổi đường dẫn clone và log) | B1: 23 container `healthy`. B2: 4 sự kiện. B3: thoát 0. B4: lần đầu lỗi `KeyError` (đoán sai cấu trúc file), sửa thành `['ranking'][0]` và chạy lại đạt. B5: 7/7 kiểm, trễ 73,7 s | B1, B2, B4, B5 dưới 1 s mỗi bước; B3 65 s (lần chạy riêng trước đó cũng 65 s) |
| Kết quả | Incident 07:39:40, triệu chứng `gateway`. Engine hạng 1 `identity` 0,800 (`dependency_unavailable`; A, T, E, V = 1, P = 0), 5 evidence; 6 phương pháp khác cũng `identity`; SimpleRCA `media`, BARO `ai`. Hạng 1 của mọi phương pháp khớp final test ở C6 (bảng `e2-per-case`). Điểm và P khớp demo Gate M4 (P = 0, điểm 0,800), khác case study (P = 1, điểm 1,0; ghi chú ở mục 4) | |

Quy trình hai run của mục 3.2 (vòng lặp C2 rồi C6) chưa thử; lần thử chạy C6 bằng spec và script riêng ở `~/DATN/runbook-work/demo-c6/`. Sau review, B3 chuyển sang chạy ở gốc clone và B4, B5 dùng `AID`; các lệnh đã sửa chạy lại đạt trên run C6 (đoạn cập nhật bên dưới).

Phần lệnh của 13 phút trình bày tốn khoảng 70 giây máy; phần còn lại là lời nói và thao tác Grafana, chưa tập. Tổng duyệt có người nói và đồng hồ là việc của Bách khi quay video (mục 6) hoặc tập dượt tuần 23.

**Cập nhật sau review (08:51 UTC):** chạy lại mục 3.3 và 4.1 bản đã sửa trong một script (B3 ở gốc clone, B4 và B5 với `AID='analyze-*'`, rồi thử phương án dự phòng `AID=demo`, tức `--analysis-id` của lần thử). Mọi bước thoát 0; B3 65 s; B4 và B5 in cùng incident `inc-dfd94cf48dcec3a7`, 7/7 kiểm, trễ 73,7 s ở cả hai `AID`. Vòng lặp sửa `SPEC` của mục 3.2 thử trên bản sao `run.sh`: lần lượt ra `pilot-C2.json`, `pilot-C6.json`; không chạy `systemd-run`. Lệnh lấy run C6 `completed` gần nhất (mục 5) ra đúng `pilot-c6-normal-mixed-s41-20261208t071948z`.

Sau tổng duyệt: Bách quyết định dời video sang tuần 23; stack đã dọn theo runbook mục 2.8 (không còn container hay volume `aiops-lms_*`). `git status` của clone chỉ có `ledger.jsonl` (4 dòng của 2 run pilot).
