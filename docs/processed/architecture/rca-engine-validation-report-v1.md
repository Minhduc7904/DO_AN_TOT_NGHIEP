# Báo cáo chọn RCA engine trên validation v1

> **Task:** `task-05_select-rca-engine-on-validation` (tuần 18).
>
> **Trạng thái:** chọn và freeze xong ngày 01/12/2026. Mọi số trong báo cáo là **số để chọn trên validation, không phải kết luận**:
> - validation chỉ có 4 fault run (một mỗi case C2, C3, C4, C6) và 2 run khỏe; Top-1 trên 4 run chỉ có 5 mức;
> - kết quả baseline trên cùng 4 run đã được công bố trước khi engine được cài (evaluation-protocol-v1 mục 6.1.5).
>
> Kết luận của E2 lấy ở test (mục 6.3).
>
> **Tài liệu liên quan:**
> - [evaluation-protocol-v1](evaluation-protocol-v1.md) mục 6.1.5, 9.2, 18;
> - tập ứng viên [`rca-candidates-v2.json`](../../../aiops-platform/training/configs/rca-candidates-v2.json);
> - bản ghi lựa chọn đã freeze [`rca-engine-v1.json`](../../../aiops-platform/training/configs/rca-engine-v1.json);
> - báo cáo baseline [rca-baseline-validation-report-v1](rca-baseline-validation-report-v1.md).
>
> **Bảng sinh tự động:** [`evaluations/rca-engine-validation-v1/tables.md`](../../../aiops-platform/training/evaluations/rca-engine-validation-v1/tables.md), lệnh `uv run aiops-training select-rca-engine report`. Các bảng dưới chép từ đó.

## 0. Đọc nhanh

- **Kết quả chọn:** cả 4 tổ hợp của engine (2 bộ trọng số × `max_path_length` {2, 3}) đều đạt Top-1 4/4, MRR 1 và không có `insufficient_evidence`.
  - Validation không phân biệt được tổ hợp nào. Luật hòa chọn `tie_rank` 1: trọng số tham chiếu của blueprint (0,30 / 0,20 / 0,20 / 0,20 / 0,10), `max_path_length` 2, tức đúng config dev.
  - Không tham số nào được "học" từ validation.
- **Engine cạnh baseline đã freeze**, cùng 4 run và cùng incident fused:
  - Engine đạt Top-1 4/4, ngang `base-manual-auto`.
  - Năm baseline đạt 3/4 (Max anomaly, Graph-aware simple, Earliest anomaly, ngưỡng tĩnh, SimpleRCA); BARO 2/4.
  - Khác biệt duy nhất so với bốn baseline dựa trên điểm bất thường nằm ở C3: engine xếp `ai` đầu, còn bốn baseline xếp `ai-worker`.
  - Với 4 run, chênh lệch một run không có ý nghĩa thống kê.
- **C3: `ai` xếp trên `ai-worker` với biên hẹp** (0,60 so với 0,50).
  - Không có bằng chứng độc lập nào từ `ai` (A 0,001). Mọi bằng chứng của `ai` là một tín hiệu duy nhất do `ai-worker` quan sát: độ trễ của cạnh `ai-worker → ai-llm-provider` (metric và span CLIENT của `ai-worker`). Chính tín hiệu này cũng tạo ra A và T của `ai-worker`.
  - Owner-map (blueprint mục 11.3) quy `ai-llm-provider` về `ai`, nên E = 1 và T = 1 của `ai` đến từ cạnh đó; P = 0,8 đúng bằng prior async của cạnh `ai → ai-worker`.
  - `base-manual-auto` cũng đúng C3 nhờ cùng luật quy đổi (span `ai-worker → ai-llm-provider` quy về `ai`). Vì vậy C3 không phải bằng chứng năng lực riêng của engine: nó cho thấy luật quy về chủ sở hữu, mà bốn baseline dựa trên điểm bất thường không dùng.
  - Luật này có từ blueprint ngày 29/10/2026, nhưng engine được cài sau khi đã biết kết quả baseline; xem mục 5.
- **Chi phí:** khoảng 1,7–1,9 s mỗi incident, gồm dựng graph.
- **Tái lập:** một lượt tái lập vào thư mục riêng cho prediction giống hệt ở cả 4 tổ hợp, lựa chọn cũng trùng.

## 1. Thực thi và chống rò rỉ

- Lệnh `select-rca-engine`, chạy bằng `EngineContext` của runner chọn baseline (`evaluation/rca_selection/`). Lượt này chỉ chấm 4 tổ hợp engine; baseline và hai mốc tham chiếu không chấm lại, lấy từ `evaluations/rca-validation-v1/`.
- Ledger [`evaluations/rca-engine-validation-v1/ledger.jsonl`](../../../aiops-platform/training/evaluations/rca-engine-validation-v1/ledger.jsonl), 12 dòng:
  - `setup` lúc 04:55:31 UTC ngày 01/12/2026 trên commit `2459c5c`. Commit này chứa merge commit `000a67d` của PR #128 (khai báo `rca-candidates.v2`, merge lúc 04:45:29 UTC).
  - `prepare` sinh lại anomalies của `detector-e1.v1`; sha256 trùng `lineage.anomalies_sha256` ghi trong incident record đã commit.
  - 4 cặp `score_started`/`score`, không có `score_failed`.
  - `select`, rồi `freeze`.
- Mọi bước kiểm hai điều kiện:
  - code training sạch và cùng `code_tree` với lúc `setup`;
  - code chấm điểm của engine giống hệt merge commit của v2 (`git diff` rỗng trên `src`, `configs`, `baselines`, `pyproject.toml`, `uv.lock`, trừ runner chọn và file freeze).
  
  Lần review trước khi chấm đã sửa hai lỗi của runner (pathspec đóng băng làm kẹt lượt tái lập; bản ghi freeze không tái lập được `config_ref`). Cả hai được sửa trước `setup`, nên không có lần chấm nào bị bỏ.
- Mỗi tổ hợp chạy lệnh `rca-engine` với cờ `--weights`, `--max-path-length` của tổ hợp. `config_ref` của mọi prediction phải bằng `config_ref` của tổ hợp, tính bằng `rca_candidates.apply`.
- Không chạm split test. Engine không đọc ground truth (test kiểm import). Ground truth chỉ do harness đọc khi chấm.

## 2. Engine đã chọn cạnh baseline đã freeze (end-to-end, 4 fault run)

| Phương pháp | Top-1 | Top-3 | MRR | Hạng TB (cond.) | Top-1 owner | Coverage | insufficient / run | Hạng C2 | Hạng C3 | Hạng C4 | Hạng C6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RCA engine | 4/4 | 4/4 | 1 | 1 | 4/4 | 1 | 0/4 | 1 | 1 | 1 | 1 |
| Max anomaly | 3/4 | 4/4 | 0,833 | 1,5 | 4/4 | 1 | 0/4 | 1 | 3 | 1 | 1 |
| Earliest anomaly | 3/4 | 3/4 | 0,775 | 3,25 | 4/4 | 1 | 0/4 | 1 | 10 | 1 | 1 |
| Ngưỡng tĩnh | 3/4 | 3/4 | 0,775 | 3,25 | 4/4 | 1 | 0/4 | 1 | 10 | 1 | 1 |
| Graph-aware simple | 3/4 | 4/4 | 0,833 | 1,5 | 4/4 | 1 | 0/4 | 1 | 3 | 1 | 1 |
| base-manual-auto | 4/4 | 4/4 | 1 | 1 | 4/4 | 1 | 0/4 | 1 | 1 | 1 | 1 |
| SimpleRCA | 3/4 | 3/4 | 0,786 | 2,5 | 3/4 | 1 | 0/4 | 1 | 7 | 1 | 1 |
| BARO | 2/4 | 2/4 | 0,625 | 2,5 | 2/4 | 1 | 0/4 | 1 | 4 | 1 | 4 |
| Mốc hằng | 1/4 | 3/4 | 0,486 | 3,75 | 1/4 | 1 | 0/4 | 2 | 9 | 3 | 1 |
| Mốc ngẫu nhiên | 0/4 | 1/4 | 0,243 | 6 | 0/4 | 1 | 0/4 | 2 | 9 | 9 | 4 |

Báo cáo chỉ đặt artifact cạnh nhau khi chúng cùng sha256 detection artifact, cùng evaluation config và cùng tập run; bảng sinh tự động kiểm điều này. Coverage RCA là 1 ở mọi phương pháp, vì detection fused khớp đủ 4 fault run.

## 3. Lựa chọn trong 4 tổ hợp

| Thứ tự | Variant | Trọng số A/T/P/E/V | `max_path_length` | Top-1 | MRR | insufficient | tie_rank |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `rca-engine-r1` | 0,3/0,2/0,2/0,2/0,1 | 2 | 4/4 | 1 | 0 | 1 |
| 2 | `rca-engine-r2` | 0,3/0,2/0,2/0,2/0,1 | 3 | 4/4 | 1 | 0 | 2 |
| 3 | `rca-engine-r3` | 0,2/0,2/0,2/0,2/0,2 | 2 | 4/4 | 1 | 0 | 3 |
| 4 | `rca-engine-r4` | 0,2/0,2/0,2/0,2/0,2 | 3 | 4/4 | 1 | 0 | 4 |

Cả 4 tổ hợp hòa ở Top-1 và MRR, nên luật hòa quyết định: chọn `rca-engine-r1`, tức config dev. Validation không cho thông tin để chọn trọng số hay độ dài đường.

## 4. Error analysis (chỉ mô tả, không chọn lại)

Ba candidate đầu của engine đã chọn ở từng case, kèm thành phần:

| Case | Hạng | Candidate | Điểm | A | T | P | E | V |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C2 | 1 | `course` (root cause) | 0,767 | 1 | 1 | 0 | 1 | 0,667 |
|  | 2 | `notification` | 0,001 | 0,003 | 0 | 0 | 0,003 | 0 |
| C3 | 1 | `ai` (root cause) | 0,6 | 0,001 | 1 | 0,8 | 1 | 0,4 |
|  | 2 | `ai-worker` | 0,5 | 1 | 1 | 0 | 0 | 0 |
| C4 | 1 | `media` (root cause) | 0,92 | 1 | 1 | 0,8 | 1 | 0,6 |
|  | 2 | `media-worker` | 0,486 | 0,42 | 1 | 0,8 | 0 | 0 |
| C6 | 1 | `identity` (root cause) | 1 | 1 | 1 | 1 | 1 | 1 |
|  | 2 | `notification` | 0,297 | 0,99 | 0 | 0 | 0,002 | 0 |

- **C2, C4, C6:** root cause dẫn đầu ở hầu hết thành phần, cách hạng 2 xa (0,77 so với 0,001; 0,92 so với 0,49; 1 so với 0,30). Đây là những case mà baseline dựa trên điểm bất thường cũng đúng.
- **C3, case duy nhất engine khác baseline:**
  - `ai-worker` có A = 1 và T = 1, vì triệu chứng `edge.duration_p95@ai-worker|ai-llm-provider` được detector quy về bên gọi.
  - `ai` không tự lộ (A 0,001). Cạnh `ai-llm-provider` do `ai-worker` gọi nhưng thuộc `ai` theo owner-map, nên E = 1 và onset của `ai` là onset của cạnh đó (T = 1). P = 0,8 là prior async của cạnh `ai → ai-worker`; tính nhất quán thời gian đúng hiển nhiên vì cùng một onset.
  - Không có bằng chứng độc lập từ `ai`: mọi item evidence của `ai` (metric `edge.duration_p95@ai-worker|ai-llm-provider`, span CLIENT của `ai-worker`) là cùng tín hiệu tạo ra A và T của `ai-worker`.
  - Biên là 0,10 điểm ở trọng số tham chiếu. Tính lại từ thành phần: bỏ P thì `ai` còn 0,44, bỏ E thì còn 0,40, đều dưới 0,50 của `ai-worker`. Nên kết quả C3 phụ thuộc cả E lẫn P. Ở trọng số bằng nhau biên rộng hơn (0,64 so với 0,40).
  - Trên pilot, khi tắt graph (P = 0), `ai-worker` cũng vượt lên đầu (task-03).
- **C6:** `notification` hạng 2 có A 0,99 là do chuẩn hóa. `identity` im lặng nên A = 1; khi có candidate im lặng, điểm hữu hạn lớn nhất được đặt thành 0,99, và ở đây điểm đó là một cửa sổ dưới ngưỡng của chính `notification` (điểm fused 0,93, không vượt ngưỡng). Tín hiệu của `notification` đều dưới ngưỡng (item phản bác, E 0,002). Đây là điểm yếu của A khi root cause im lặng: candidate có điểm hữu hạn lớn nhất, dù rất nhỏ, vẫn nhận A gần 1 (mục 5). Engine giữ `identity` ở đầu nhờ im lặng, cạnh của gateway tới `identity` (E) và cạnh sync/auth `gateway → identity` (P); phần P này mong manh (mục 4.1).
- **`insufficient_evidence`:** 0/4. Luật từ chối cố định không kích hoạt trên validation.

### 4.1. Bổ sung (task-02 tuần 19): P = 0 ở run demo C6

Run demo `demo-c6-normal-mixed-s41-20261201` (task-08 tuần 18) cho `identity` P = 0 và `propagation_path` rỗng, trong khi validation C6 cho P = 1. Engine vẫn xếp `identity` hạng 1 nhờ A, T, E, V. Soát trước freeze để biết đây là lỗi cài đặt hay đúng thiết kế; kết luận: **đúng thiết kế, không sửa code**.

- **Luật:** **cả cửa sổ** `gateway` được quy theo `top_key`: khi tín hiệu mạnh nhất là cạnh tới một candidate (ví dụ `edge.duration_p95@gateway|gateway-identity`), cửa sổ đó thuộc về candidate (nằm trong A của nó) và **không** thành triệu chứng của gateway để lan truyền, kể cả khi `evidence_keys` của cửa sổ có tín hiệu của chính gateway. Mẫu số của P(s) chỉ gồm triệu chứng của service khác s; không có triệu chứng nào khác thì P = 0.
  - Căn cứ: luật P đã ghi trong config trước khi chấm validation (`configs/rca-engine-dev-v1.json`, `components.propagation.rule`; `configs/rca-baselines-v1.json` cho Graph-aware simple; docstring `node_scores` của `rca/baselines.py`). Luật có ở baseline từ tuần 17 (`b8806ca`); engine gọi `node_scores` từ task-01 tuần 18 (`8f22875`), sửa mẫu số và onset ở `9563b78`; cả ba trước lần chấm engine trên validation (`000a67d`).
  - Blueprint mục 12.5 không quy định cách quy cửa sổ gateway (câu "tránh đếm một symptom hai lần" ở đó nói về đường có vòng); đây là quyết định cài đặt, không phải câu chữ của blueprint.
- **Trong cửa sổ phân tích của incident:**

| Run | Cửa sổ `gateway` vượt ngưỡng (điểm fused, `top_key`) | Triệu chứng (a, onset) | P(`identity`) |
| --- | --- | --- | ---: |
| Demo C6 | 4 cửa sổ 15:54:00–15:54:45, điểm 220–356, cả 4 có `top_key` `edge.duration_p95@gateway\|gateway-identity` → quy về `identity`; `evidence_keys` vẫn có `service.error_rate@gateway`, `service.latency_p95@gateway` và cạnh tới `course`, `media` | chỉ `identity` (1, im lặng từ 15:54:30) | 0: mẫu số bằng 0; mọi candidate P = 0 |
| Validation C6 | 21:56:15 điểm 2,91, `top_key` `service.log_error_rate@gateway` (không quy được); 21:56:30–21:57:00 điểm 343–386, cạnh tới `identity` | `gateway` (0,99, 21:56:15), `identity` (1, 21:56:45) | 1 = 0,99 × 1 × 1 / 0,99 |

Từng bước của P ở validation: mũi tên `identity → gateway` (sync, prior 1, đường dài 1); onset của `identity` 21:56:30 (từ cạnh), triệu chứng gateway 21:56:15, lệch 15 s **đúng bằng** `path_tolerance` sync 15 s nên `temporal_consistency` = 1 nằm đúng biên; a(gateway) = 0,99 chỉ do mức trần khi có candidate im lặng (điểm thật 2,91 so với 343–386 của các cửa sổ cạnh). Các mũi tên auth `identity → u` không có triệu chứng để giải thích: không service nào khác vượt ngưỡng trong cửa sổ, và cửa sổ `gateway-identity-jwks` chỉ xuất hiện sau `detected_at` ở cả hai run.

- **Code làm đúng luật đã ghi**: graph của cả hai run có đủ cạnh sync và auth `gateway → identity`; khác biệt duy nhất là có hay không một cửa sổ `gateway` mà `top_key` không phải cạnh tới candidate. Test `test_c6_p_depends_on_unattributed_gateway_windows` cố định hai trường hợp, kể cả biên dung sai 15 s.
- **Hệ quả cho diễn giải (giới hạn thiết kế):**
  - P(`identity`) ở C6 phụ thuộc việc có cửa sổ gateway mà `top_key` không phải cạnh tới candidate: 1/2 run C6 đã xem có cửa sổ như vậy, và P = 1 ở validation mong manh (cửa sổ điểm 2,91, lệch đúng biên dung sai).
  - Ở C6 lý do "đếm hai lần" của luật không thật sự xảy ra: A(`identity`) = 1 đến từ im lặng, không từ điểm của cửa sổ gateway; nhưng luật vẫn bỏ triệu chứng của gateway.
  - Khi đọc E5 (bỏ graph) và RQ2: chênh lệch có/không graph ở C6 có thể bằng 0 vì lý do này.
  - Không đổi luật trước freeze: đổi là thay đổi thiết kế và phải thành phiên bản mới chọn lại trên validation (protocol mục 6.1.5, 6.3), không phải sửa lỗi cài đặt.

## 5. Giới hạn

- **Không ngoài mẫu.**
  - Kết quả baseline trên validation, gồm lỗi C3, đã biết trước khi engine được cài.
  - Engine phát triển trên pilot cùng bốn case. Một số luật được đặt sau khi chạy thử pilot; bảng truy nguồn ở protocol mục 6.1.5 liệt kê đủ, trong đó có luật sinh từ pilot C3.
  - Vì vậy 4/4 trên validation không phải bằng chứng ngoài mẫu. Chỉ test (tuần 20) là ngoài mẫu.
- **Validation quá nhỏ để chọn.** Cả 4 tổ hợp hòa, nên lựa chọn hoàn toàn do luật hòa.
- **Engine ngang `base-manual-auto` trên quan sát đầy đủ** (đúng như rủi ro "baseline mạnh" đã ghi ở tuần 17). Ở C3 cả hai đúng nhờ cùng luật quy về chủ sở hữu. Giá trị cần chứng minh của engine nằm ở E3 (quan sát suy giảm) và E4 (chi phí so với điều tra thủ công thật), không ở Top-1 trên quan sát đầy đủ.
- **Điểm yếu của A khi root cause im lặng:** candidate im lặng có A = 1, điểm hữu hạn lớn nhất được đặt thành 0,99 dù rất nhỏ (C6: `notification` A 0,99 từ một cửa sổ dưới ngưỡng). Trên validation không đổi thứ hạng, nhưng một candidate có A gần 1 không nhất thiết bất thường.
- **P của `identity` ở C6 phụ thuộc tín hiệu chính của cửa sổ `gateway`** (soát ở task-02 tuần 19, sau khi run demo C6 cho P = 0; chi tiết mục 4.1 ở trên).
- **Phần chưa kiểm chứng:** công thức cạnh async, auth và shared-resource (blueprint mục 12.5); 4 case MVP không có shared-resource.
- **Coverage bằng 1** vì detection fused khớp cả 4 run. Ảnh hưởng của lỗi phát hiện lên RCA chưa thấy được ở validation.

## 6. Bản ghi freeze

[`configs/rca-engine-v1.json`](../../../aiops-platform/training/configs/rca-engine-v1.json) (`rca-engine.v1`) là bản ghi lựa chọn giống `rca-e2-v1.json`. File ghi:
- config dev `rca-engine-dev-v1.json` (đường dẫn và sha256);
- tổ hợp đã chọn, `cli_flags` (`--weights=A=0.3,T=0.2,P=0.2,E=0.2,V=0.1`, `--max-path-length=2`);
- `config_ref` (`rca-engine-dev.v1#rca-engine:511102e3c526`);
- evaluation artifact, file lựa chọn và lineage (tập ứng viên, pin, detection artifact, ledger, commit).

Ở test, engine chạy bằng config dev cùng đúng các cờ trên, và `config_ref` của kết quả phải bằng giá trị đã ghi. `lineage.ledger.sha256` là sha256 của ledger trước dòng `freeze` (11 dòng đầu), nên không bằng sha256 của file ledger hiện tại. Không sửa `rca-e2-v1.json`; tuần 19 đăng ký trước cả hai file.

## 7. Tái lập

```bash
cd aiops-platform/training
uv run aiops-training select-rca-engine all --runs-dir <runs> \
  --out-dir artifacts/rca-engine-validation-v1-repro --work-dir artifacts/rca-engine-validation-v1-repro-work
uv run aiops-training select-rca-engine compare --against artifacts/rca-engine-validation-v1-repro
uv run aiops-training select-rca-engine report   # sinh lại tables.md từ file đã commit
```

Kết quả ([`reproduction.json`](../../../aiops-platform/training/evaluations/rca-engine-validation-v1/reproduction.json)):
- prediction của cả 4 tổ hợp giống hệt (sha256 từng file `<run_id>/<incident_id>.json`);
- Top-1, MRR và lựa chọn giống hệt.

Lượt tái lập chạy sau khi commit kết quả lượt chính. Một lượt mất khoảng 1 phút.
