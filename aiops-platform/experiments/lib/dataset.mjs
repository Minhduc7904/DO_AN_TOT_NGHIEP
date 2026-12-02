/**
 * Dataset manifest (`dataset-manifest.v0`) và kiểm tra của nó (task-04 tuần 15; evaluation-protocol-v1
 * mục 5, 6.1, 8.1–8.6; workload-design-v1 mục 11.4).
 *
 * Manifest khai báo trước khi chạy: luật chia ngày log Moodle theo split, kế hoạch phiên của từng
 * split (đường dẫn, sha256, ngày), và các **slot** run (split, profile, case, `repeat_index`, seed,
 * `align_peak`). Khi run xong, slot được gắn `run_id` (và `replaced_run_ids` nếu có run bị thay theo
 * mục 8.6). Kiểm tra đối chiếu manifest với ledger của runner và với file kế hoạch:
 *
 * - không trùng `run_id`, seed hay ngày log giữa các split; ngày nằm ngoài hold-out;
 * - seed trong khoảng của split; fault run các case cùng split và `repeat_index` dùng cùng seed;
 * - run của slot có trong ledger, đúng split/case/`repeat_index`/profile/seed/kế hoạch, đã đạt gate
 *   thực thi, `RunGroundTruth` hợp lệ, chất lượng `pass`/`partial`; chuỗi thay thế khớp ledger;
 * - test chỉ khai báo, chưa chạy (dataset v0);
 * - độ phủ tối thiểu (khi `requireComplete`): mỗi profile có run train; mỗi case có run validation
 *   `repeat_index` 1; healthy validation cho hai profile; ít nhất một run validation trùng cao điểm.
 */
import { CASES, PROFILES, SEED_RANGES } from './spec.mjs';

export const DATASET_SCHEMA = 'dataset-manifest.v0';
/**
 * `dataset-manifest.v1` (task-03 tuần 19): thay phần test của v0. Khác v0:
 * - `plans.<split>.<profile>` có thể là **mảng** kế hoạch, mỗi kế hoạch có `plan_id`; slot chọn kế
 *   hoạch bằng `plan_id` (bắt buộc khi profile có nhiều kế hoạch);
 * - slot test được chạy (campaign); `align_peak` của mọi slot phải đã chốt (boolean);
 * - `supersedes` trỏ manifest cũ (sha256); slot train/validation phải giống hệt bản cũ;
 * - luật cấu trúc của test (lỗi): mỗi case có đúng các lần lặp 2..R với cùng R; slot test trùng cao
 *   điểm ở `healthy-spike`; mỗi run khỏe một seed riêng, không trùng seed của fault run;
 * - độ phủ test (khi `requireComplete`): có slot trùng cao điểm cho mỗi case, mỗi profile có run khỏe
 *   test; slot test chưa chạy được báo ở `pending`;
 * - artifact của run test (`checkTestRunArtifacts`, khi có `--runs-dir`): export trace
 *   `TEST_TRACE_EXPORT_VERSION`; lịch fault trong `faults.jsonl` trùng `fault_schedule` của slot.
 */
export const DATASET_SCHEMA_V1 = 'dataset-manifest.v1';
const SCHEMAS = Object.freeze([DATASET_SCHEMA, DATASET_SCHEMA_V1]);

/** Các kế hoạch của một split/profile (v0: một object; v1: object hoặc mảng). */
export function plansOf(plans, split, profile) {
  const value = plans?.[split]?.[profile];
  if (!value) return [];
  return Array.isArray(value) ? value : [value];
}

/** Kế hoạch của slot: theo `plan_id`, hoặc kế hoạch duy nhất của split/profile. */
export function planOfSlot(plans, slot) {
  const candidates = plansOf(plans, slot.split, slot.profile);
  if (slot.plan_id !== undefined) return candidates.find((plan) => plan.plan_id === slot.plan_id) ?? null;
  return candidates.length === 1 ? candidates[0] : null;
}
export const SPLITS = Object.freeze(['train', 'validation', 'test']);

function sameSet(a, b) {
  return a.length === b.length && [...a].sort().join() === [...b].sort().join();
}

/** Dòng `run.started` và dòng cuối của mỗi run trong ledger. */
function indexLedger(entries) {
  const runs = new Map();
  for (const entry of entries) {
    const item = runs.get(entry.run_id) ?? { started: null, finished: null };
    if (entry.event === 'run.started') item.started = entry;
    if (entry.event === 'run.finished') item.finished = entry;
    runs.set(entry.run_id, item);
  }
  return runs;
}

function checkDays(manifest, errors) {
  const split = manifest.day_split ?? {};
  const days = split.days ?? {};
  const [holdoutStart] = split.holdout_days ?? [];
  if (!Number.isInteger(holdoutStart)) errors.push('day_split.holdout_days cần [ngày đầu, ngày cuối]');
  const owner = new Map();
  for (const name of SPLITS) {
    if (!Array.isArray(days[name]) || days[name].length === 0) {
      errors.push(`day_split.days.${name} rỗng`);
      continue;
    }
    for (const day of days[name]) {
      if (!Number.isInteger(day) || day < 0) errors.push(`ngày lạ ${day} ở ${name}`);
      if (Number.isInteger(holdoutStart) && day >= holdoutStart) {
        errors.push(`ngày ${day} của ${name} thuộc hold-out`);
      }
      if (owner.has(day)) errors.push(`ngày log ${day} ở cả ${owner.get(day)} và ${name}`);
      owner.set(day, name);
    }
  }
  return days;
}

/**
 * `plans` là `{ <split>: { <profile>: { path, sha256, days } } }`. `readPlan(path)` trả `{ text, json }`
 * hoặc `null` khi không có file (kế hoạch không commit); `sha256(text)` băm nội dung.
 */
function checkPlans(manifest, splitDays, { readPlan, sha256 }, errors, warnings) {
  const plans = manifest.plans ?? {};
  const usedDays = new Map();
  const v1 = manifest.schema === DATASET_SCHEMA_V1;
  for (const split of SPLITS) {
    const planIds = new Set();
    for (const profile of PROFILES) {
      const list = plansOf(plans, split, profile);
      if (list.length === 0) {
        errors.push(`thiếu plans.${split}.${profile}`);
        continue;
      }
      if (!v1 && Array.isArray(plans[split][profile])) {
        errors.push(`plans.${split}.${profile}: ${DATASET_SCHEMA} chỉ có một kế hoạch mỗi profile`);
      }
      list.forEach((plan, index) => {
        const where = list.length > 1 ? `plans.${split}.${profile}[${index}]` : `plans.${split}.${profile}`;
        if (list.length > 1 && !plan.plan_id) errors.push(`${where}: cần plan_id khi có nhiều kế hoạch`);
        if (plan.plan_id) {
          if (planIds.has(plan.plan_id)) errors.push(`${where}: plan_id ${plan.plan_id} trùng`);
          planIds.add(plan.plan_id);
        }
        checkPlan(plan, where, split, profile, { splitDays, usedDays, readPlan, sha256 }, errors, warnings);
      });
    }
  }
}

function checkPlan(plan, where, split, profile, context, errors, warnings) {
  const { splitDays, usedDays, readPlan, sha256 } = context;
  if (!/^[0-9a-f]{64}$/u.test(plan.sha256 ?? '')) errors.push(`${where}.sha256 không hợp lệ`);
  for (const day of plan.days ?? []) {
    if (!(splitDays[split] ?? []).includes(day)) {
      errors.push(`${where} dùng ngày ${day} không thuộc nhóm ngày của ${split}`);
    }
    // Kế hoạch khác nhau không dùng chung ngày log, kể cả trong cùng split (rời nhau).
    const other = usedDays.get(day);
    if (other && other.sha256 !== plan.sha256) {
      errors.push(`ngày log ${day} ở kế hoạch ${other.where} và ${where}`);
    }
    usedDays.set(day, { sha256: plan.sha256, where });
  }
  const file = readPlan ? readPlan(plan.path) : null;
  if (!file) {
    warnings.push(`không đọc được ${plan.path}; bỏ qua kiểm sha256 và ngày trong file`);
    return;
  }
  if (sha256(file.text) !== plan.sha256) errors.push(`${where}: sha256 của ${plan.path} khác manifest`);
  if (!sameSet(file.json.days ?? [], plan.days ?? [])) {
    errors.push(`${where}: ngày trong ${plan.path} khác manifest`);
  }
  if (file.json.split?.name !== split || file.json.profile !== profile) {
    errors.push(`${where}: ${plan.path} không phải kế hoạch ${profile} của ${split}`);
  }
  if (plan.plan_id && file.json.plan_id !== plan.plan_id) {
    errors.push(`${where}: plan_id của ${plan.path} là ${file.json.plan_id}`);
  }
}

function checkSlotShape(slot, errors, { v1 = false, plans = {} } = {}) {
  const where = `slot ${slot.slot_id}`;
  if (!SPLITS.includes(slot.split)) errors.push(`${where}: split lạ ${slot.split}`);
  if (!PROFILES.includes(slot.profile)) errors.push(`${where}: profile lạ ${slot.profile}`);
  if (slot.case !== null && !CASES.includes(slot.case)) errors.push(`${where}: case lạ ${slot.case}`);
  const range = SEED_RANGES[slot.split];
  if (!Number.isInteger(slot.workload_seed)) {
    errors.push(`${where}: workload_seed phải là số nguyên`);
  } else if (range && (slot.workload_seed < range[0] || slot.workload_seed > range[1])) {
    errors.push(`${where}: seed ${slot.workload_seed} ngoài khoảng ${range[0]}–${range[1]} của ${slot.split}`);
  }
  if (slot.case === null && slot.repeat_index !== 0) errors.push(`${where}: run healthy có repeat_index 0`);
  if (slot.case !== null && slot.split !== 'train' && !(slot.repeat_index >= 1)) {
    errors.push(`${where}: fault run của ${slot.split} cần repeat_index ≥ 1`);
  }
  if (slot.case !== null && slot.split === 'train') {
    errors.push(`${where}: fault run không vào train (mục 5.3)`);
  }
  if (slot.split === 'validation' && slot.case !== null && slot.repeat_index !== 1) {
    errors.push(`${where}: validation dùng repeat_index 1 (mục 5.3)`);
  }
  if (slot.split === 'test' && slot.case !== null && slot.repeat_index < 2) {
    errors.push(`${where}: test dùng repeat_index 2..R (mục 5.3)`);
  }
  if (!v1 && slot.split === 'test' && (slot.run_id || (slot.replaced_run_ids ?? []).length > 0)) {
    errors.push(`${where}: dataset v0 chỉ khai báo slot test, không chạy`);
  }
  if (v1 && typeof slot.align_peak !== 'boolean') {
    errors.push(`${where}: align_peak phải đã chốt (true hoặc false) ở ${DATASET_SCHEMA_V1}`);
  } else if (slot.align_peak !== null && typeof slot.align_peak !== 'boolean') {
    errors.push(`${where}: align_peak là true, false hoặc null (chưa chốt)`);
  }
  if (v1 && !planOfSlot(plans, slot)) {
    errors.push(`${where}: không xác định được kế hoạch (plan_id ${slot.plan_id ?? 'thiếu'})`);
  }
  if (slot.case === null && slot.align_peak === true) errors.push(`${where}: run healthy không có cửa sổ fault`);
}

/** Kiểm một run của slot với ledger; trả seed thật của run (hoặc null). */
function checkRun(runId, slot, ledger, plans, role, errors) {
  const where = `slot ${slot.slot_id} (${runId})`;
  const item = ledger.get(runId);
  if (!item?.started) {
    errors.push(`${where}: không có run.started trong ledger`);
    return null;
  }
  const { started, finished } = item;
  const mismatched = [
    ['split', started.split, slot.split],
    ['case', started.case_id, slot.case],
    ['repeat_index', started.repeat_index, slot.repeat_index],
    ['profile', started.workload_profile, slot.profile],
  ].filter(([, actual, expected]) => actual !== expected);
  for (const [field, actual, expected] of mismatched) {
    errors.push(`${where}: ${field} trong ledger là ${actual}, slot là ${expected}`);
  }
  if (role === 'selected') {
    if (!finished) {
      errors.push(`${where}: chưa có run.finished`);
    } else {
      if (finished.status !== 'completed') errors.push(`${where}: status ${finished.status}`);
      if (finished.execution_gate !== 'pass') errors.push(`${where}: gate thực thi ${finished.execution_gate}`);
      if (finished.ground_truth !== 'valid') errors.push(`${where}: RunGroundTruth ${finished.ground_truth}`);
      if (!['pass', 'partial'].includes(finished.data_quality)) {
        errors.push(`${where}: chất lượng ${finished.data_quality}`);
      }
      const expected = planOfSlot(plans, slot)?.sha256;
      if (expected && finished.plan_sha256 !== expected) {
        errors.push(`${where}: kế hoạch đã chạy (${finished.plan_sha256}) khác kế hoạch của split`);
      }
    }
  }
  // Run được chọn và run bị thay đều chạy với seed của slot (evaluation-protocol-v1 mục 8.6).
  if (started.workload_seed !== slot.workload_seed) {
    errors.push(`${where}: seed trong ledger ${started.workload_seed}, slot ${slot.workload_seed}`);
  }
  return started.workload_seed;
}

function checkReplacementChain(slot, ledger, errors) {
  const chain = [...(slot.replaced_run_ids ?? []), slot.run_id].filter(Boolean);
  for (let index = 1; index < chain.length; index += 1) {
    const started = ledger.get(chain[index])?.started;
    if (started && started.replacement_for_run_id !== chain[index - 1]) {
      errors.push(
        `slot ${slot.slot_id}: ${chain[index]} phải ghi replacement_for_run_id = ${chain[index - 1]}`,
      );
    }
  }
}

function testCoverage(slots) {
  const pending = [];
  const test = slots.filter((s) => s.split === 'test');
  const waiting = test.filter((s) => !s.run_id).length;
  if (waiting > 0) pending.push(`test chưa chạy: ${waiting}/${test.length} slot`);
  for (const caseId of CASES) {
    const repeats = test.filter((s) => s.case === caseId).map((s) => s.repeat_index);
    if (repeats.length === 0) pending.push(`test không có slot fault ${caseId}`);
    if (!test.some((s) => s.case === caseId && s.align_peak === true)) {
      pending.push(`test chưa có slot ${caseId} trùng cao điểm`);
    }
    if (new Set(repeats).size !== repeats.length) pending.push(`test ${caseId} trùng repeat_index`);
  }
  for (const profile of PROFILES) {
    if (!test.some((s) => s.case === null && s.profile === profile)) {
      pending.push(`test không có slot khỏe ${profile}`);
    }
  }
  return pending;
}

/** Luật cấu trúc của phần test v1 (khai báo trước khi chạy; `build-dataset-v1.mjs`). */
function checkTestShape(slots, errors) {
  const faults = slots.filter((s) => s.split === 'test' && s.case !== null);
  const last = Math.max(1, ...faults.map((s) => s.repeat_index));
  const expected = Array.from({ length: last - 1 }, (_, i) => i + 2);
  for (const caseId of CASES) {
    const repeats = faults
      .filter((s) => s.case === caseId)
      .map((s) => s.repeat_index)
      .sort((a, b) => a - b);
    if (repeats.join() !== expected.join()) {
      errors.push(`test ${caseId}: repeat_index [${repeats}] khác [${expected}] (mỗi case đủ lần lặp 2..${last})`);
    }
  }
  for (const slot of faults.filter((s) => s.align_peak === true && s.profile !== 'healthy-spike')) {
    errors.push(`slot ${slot.slot_id}: slot test trùng cao điểm phải ở healthy-spike`);
  }
}

/** v1: mỗi run khỏe một seed riêng (seed_rule), không dùng seed của fault run. */
function checkHealthySeeds(slots, errors) {
  const faultSeeds = new Set(slots.filter((s) => s.case !== null).map((s) => s.workload_seed));
  const owner = new Map();
  for (const slot of slots.filter((s) => s.case === null)) {
    const seed = slot.workload_seed;
    if (owner.has(seed)) errors.push(`slot ${slot.slot_id}: run khỏe dùng lại seed ${seed} của slot ${owner.get(seed)}`);
    else owner.set(seed, slot.slot_id);
    if (faultSeeds.has(seed)) errors.push(`slot ${slot.slot_id}: run khỏe dùng seed ${seed} của fault run`);
  }
}

/** Version export trace bắt buộc cho run test của dataset-v1 (dataset-v1 mục 4). */
export const TEST_TRACE_EXPORT_VERSION = 'tempo-export.v2';

/**
 * Artifact của một run test v1: `telemetryManifest` (manifest export, JSON) và `faultLogText` (nội
 * dung `faults.jsonl`, null nếu không có). Trả danh sách lỗi.
 */
export function checkTestRunArtifacts(slot, { telemetryManifest, faultLogText }) {
  const where = `slot ${slot.slot_id} (${slot.run_id})`;
  const errors = [];
  if (telemetryManifest) {
    // Manifest export không ghi version là v1 (trước task-03 tuần 19).
    const version = telemetryManifest.export_config?.tempo?.export_version ?? 'tempo-export.v1';
    if (version !== TEST_TRACE_EXPORT_VERSION) {
      errors.push(`${where}: export trace ${version}, run test cần ${TEST_TRACE_EXPORT_VERSION}`);
    }
  }
  const planned = slot.fault_schedule;
  if (slot.case !== null && planned) {
    const scheduled = (faultLogText ?? '')
      .split('\n')
      .filter((line) => line.trim())
      .map((line) => JSON.parse(line))
      .find((event) => event.event === 'fault.scheduled');
    if (!scheduled) {
      errors.push(`${where}: không có sự kiện fault.scheduled trong faults.jsonl`);
    } else if (
      scheduled.activate_at_s !== planned.activate_at_s ||
      scheduled.deactivate_at_s !== planned.deactivate_at_s
    ) {
      errors.push(
        `${where}: lịch fault của run ${scheduled.activate_at_s}–${scheduled.deactivate_at_s} s khác slot ${planned.activate_at_s}–${planned.deactivate_at_s} s`,
      );
    }
  }
  return errors;
}

function checkSupersedes(manifest, { readJson, sha256Text }, errors, warnings) {
  const previous = manifest.supersedes;
  if (!previous?.path || !/^[0-9a-f]{64}$/u.test(previous.sha256 ?? '')) {
    errors.push('supersedes cần path và sha256 của manifest cũ');
    return;
  }
  const file = readJson ? readJson(previous.path) : null;
  if (!file) {
    warnings.push(`không đọc được ${previous.path}; bỏ qua so slot train/validation`);
    return;
  }
  if (sha256Text(file.text) !== previous.sha256) errors.push(`supersedes: sha256 của ${previous.path} khác`);
  const keep = (slots) =>
    JSON.stringify((slots ?? []).filter((s) => s.split !== 'test'));
  if (keep(file.json.slots) !== keep(manifest.slots)) {
    errors.push('slot train/validation khác manifest được thay (chỉ phần test được đổi)');
  }
  for (const split of ['train', 'validation']) {
    if (JSON.stringify(file.json.plans?.[split]) !== JSON.stringify(manifest.plans?.[split])) {
      errors.push(`plans.${split} khác manifest được thay`);
    }
  }
}

function coverage(slots) {
  const done = (slot) => Boolean(slot.run_id);
  const pending = [];
  for (const profile of PROFILES) {
    if (!slots.some((s) => s.split === 'train' && s.case === null && s.profile === profile && done(s))) {
      pending.push(`train chưa có run healthy ${profile}`);
    }
    if (!slots.some((s) => s.split === 'validation' && s.case === null && s.profile === profile && done(s))) {
      pending.push(`validation chưa có run healthy ${profile}`);
    }
  }
  for (const caseId of CASES) {
    if (!slots.some((s) => s.split === 'validation' && s.case === caseId && done(s))) {
      pending.push(`validation chưa có fault run ${caseId} repeat_index 1`);
    }
  }
  if (!slots.some((s) => s.split === 'validation' && s.case !== null && s.align_peak === true && done(s))) {
    pending.push('validation chưa có fault run trùng cao điểm');
  }
  for (const slot of slots.filter((s) => s.split !== 'test' && s.align_peak === null)) {
    pending.push(`slot ${slot.slot_id}: align_peak chưa chốt`);
  }
  return pending;
}

/**
 * Kiểm manifest. `ledgerEntries` là các dòng ledger; `io` = `{ readPlan, sha256 }` (tùy chọn).
 * Trả `{ errors, warnings, pending }`: `errors` là vi phạm; `pending` là phần chưa đủ độ phủ.
 */
export function checkDataset(manifest, ledgerEntries, io = {}) {
  const errors = [];
  const warnings = [];
  if (!SCHEMAS.includes(manifest?.schema)) errors.push(`schema phải là ${SCHEMAS.join(' hoặc ')}`);
  const v1 = manifest?.schema === DATASET_SCHEMA_V1;
  if (v1) checkSupersedes(manifest, io, errors, warnings);
  const splitDays = checkDays(manifest ?? {}, errors);
  checkPlans(manifest ?? {}, splitDays, io, errors, warnings);
  const slots = manifest?.slots ?? [];
  const ledger = indexLedger(ledgerEntries);
  const slotIds = new Set();
  const runOwner = new Map();
  const seedOwner = new Map();
  const claimSeed = (seed, split, where) => {
    if (!Number.isInteger(seed)) return;
    const other = seedOwner.get(seed);
    if (other && other !== split) errors.push(`seed ${seed} dùng ở cả ${other} và ${split} (${where})`);
    seedOwner.set(seed, split);
  };
  const faultSeed = new Map();
  for (const slot of slots) {
    if (!slot.slot_id || slotIds.has(slot.slot_id)) errors.push(`slot_id trùng hoặc rỗng: ${slot.slot_id}`);
    slotIds.add(slot.slot_id);
    checkSlotShape(slot, errors, { v1, plans: manifest.plans ?? {} });
    claimSeed(slot.workload_seed, slot.split, `slot ${slot.slot_id}`);
    if (slot.case !== null) {
      // Quy tắc seed (workload-design-v1 mục 11.4, chốt ở task-04 tuần 15): fault run các case cùng
      // split và repeat_index dùng cùng seed. Run thay thế giữ seed của slot (evaluation-protocol-v1
      // mục 8.6: giữ nguyên cấu hình workload), nên quy tắc áp cho mọi slot, kể cả slot có run bị thay.
      const key = `${slot.split}#${slot.repeat_index}`;
      const seed = faultSeed.get(key);
      if (seed !== undefined && seed !== slot.workload_seed) {
        errors.push(`slot ${slot.slot_id}: fault run cùng ${key} phải dùng seed ${seed}`);
      }
      faultSeed.set(key, slot.workload_seed);
    }
    const runs = [
      ...(slot.replaced_run_ids ?? []).map((id) => [id, 'replaced']),
      ...(slot.run_id ? [[slot.run_id, 'selected']] : []),
    ];
    for (const [runId, role] of runs) {
      const owner = runOwner.get(runId);
      if (owner) errors.push(`run_id ${runId} ở cả slot ${owner} và ${slot.slot_id}`);
      runOwner.set(runId, slot.slot_id);
      claimSeed(checkRun(runId, slot, ledger, manifest.plans ?? {}, role, errors), slot.split, runId);
    }
    checkReplacementChain(slot, ledger, errors);
  }
  if (v1) {
    checkTestShape(slots, errors);
    checkHealthySeeds(slots, errors);
  }
  const pending = coverage(slots);
  if (v1) pending.push(...testCoverage(slots));
  if (!manifest?.fault_manifest?.path) pending.push('fault_manifest chưa chốt');
  for (const item of manifest?.pending_decisions ?? []) pending.push(`chờ quyết định: ${item}`);
  return { errors, warnings, pending };
}
