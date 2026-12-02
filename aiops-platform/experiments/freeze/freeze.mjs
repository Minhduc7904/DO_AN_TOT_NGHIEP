#!/usr/bin/env node
/**
 * Final-test freeze manifest (evaluation-protocol-v1 mục 6.3; task-04 tuần 19).
 *
 *   node aiops-platform/experiments/freeze/freeze.mjs build [--load-dir <dir>] [--models-dir <dir>]
 *   node aiops-platform/experiments/freeze/freeze.mjs check [--require-external] [--allow-test-runs]
 *     [--load-dir <dir>] [--models-dir <dir>] [--rev <commit>]
 *
 * `build` sinh `final-test-freeze-v1.json` từ danh sách mục `ITEMS` (mỗi mục ứng với một dòng của mục
 * 6.3): sha256 của mọi config, tài liệu và file dữ liệu, version đọc từ chính file, các giá trị suy ra từ
 * manifest dataset (K, R, slot cao điểm, seed). File ngoài Git (file phiên Moodle, kế hoạch phiên, model
 * IForest) chỉ ghi sha256; `--load-dir`, `--models-dir` trỏ tới bản cục bộ.
 *
 * `check` đối chiếu repo với manifest đã commit:
 * - sha256 của mọi file trong Git trùng manifest (manifest dataset: trùng nguyên file, hoặc trùng phần
 *   khai báo khi slot đã được gắn `run_id` trong campaign);
 * - file ngoài Git: có thì phải trùng; không có là cảnh báo (`--require-external` thì là lỗi);
 * - `analysis_code_commit` là tổ tiên của `--rev` (mặc định HEAD) và `git diff` từ commit đó chỉ chạm
 *   `ALLOWED_AFTER_ANALYSIS` (file freeze và tài liệu);
 * - ledger chưa có run `split: test` (bỏ qua với `--allow-test-runs`, sau khi campaign bắt đầu);
 * - in `frozen_at`: thời điểm commit đầu tiên trên nhánh first-parent của `--rev` có manifest.
 * Mã thoát 0 khi không có lỗi.
 */
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const HERE = dirname(fileURLToPath(import.meta.url));
export const REPO_ROOT = resolve(HERE, '..', '..', '..');
export const FREEZE_SCHEMA = 'final-test-freeze.v1';
export const MANIFEST_PATH = 'aiops-platform/experiments/freeze/final-test-freeze-v1.json';
/** HEAD của `main` sau khi task-01, task-02, task-03, task-07 tuần 19 đã merge (PR #138). */
export const ANALYSIS_CODE_COMMIT = '7bf5194d71a286c50baa10960d12b7149517ed76';
/** Sau `analysis_code_commit`, bản freeze chỉ được chạm file freeze và tài liệu (card task-04). */
export const ALLOWED_AFTER_ANALYSIS = Object.freeze([/^docs\//u, /^aiops-platform\/experiments\/freeze\//u]);

const T = 'aiops-platform/training/';
const E = 'aiops-platform/experiments/';
const L = 'aiops-platform/load/';
const A = 'docs/processed/architecture/';
const DATASET = `${E}datasets/dataset-v1.json`;

/**
 * Mục của mục 6.3. `files`: file trong Git (config, tài liệu, dữ liệu khai báo); `code`: file code chính
 * (đã ghim bởi `analysis_code_commit`, ghi sha256 để phát hiện checkout lệch); `external`: file ngoài Git
 * (`load:` tính từ `--load-dir`, `models:` từ `--models-dir`); `values`: giá trị ghi thẳng.
 */
export const ITEMS = Object.freeze([
  {
    id: 'protocol',
    protocol_item: 'protocol_version; giả thuyết E1–E5; aggregation/reporting rule; metric definitions',
    files: [`${A}evaluation-protocol-v1.md`, `${A}final-test-preregistration-v1.md`],
    values: { protocol_version: 'evaluation-protocol-v1', preregistration: `${A}final-test-preregistration-v1.md` },
  },
  {
    id: 'campaign',
    protocol_item: 'campaign_id + campaign_manifest_version; run slot / split assignment',
    files: [DATASET, `${E}datasets/dataset-v0.json`, `${A}dataset-v1.md`, `${A}dataset-v0.md`],
    spec_dir: `${E}specs/dataset-v1`,
    values: { campaign_id: 'final-test-v1', campaign_manifest_version: FREEZE_SCHEMA, dataset_id: 'dataset-v1' },
  },
  {
    id: 'cases',
    protocol_item: 'tập case (K) + R + case_verification_status; slot trùng cao điểm; phase duration',
    files: [`${A}fault-pilot-report-v1.md`],
    derived: 'cases',
    values: {
      case_verification_status: { C2: 'run', C3: 'run', C4: 'run', C6: 'run' },
      case_verification_source: 'evaluation-protocol-v1 mục 26 (pilot 20 và 23/11/2026); gate-m3-checklist tuần 15',
    },
  },
  {
    id: 'workload',
    protocol_item:
      'workload profile + seed policy + phiên bản dữ liệu seed; nguồn tải từng vai + file phiên Moodle + ánh xạ sự kiện + hệ số nén; kết quả độ thực',
    files: [
      `${L}params/student-assumed-v1.json`,
      `${L}params/staff-assumed-v1.json`,
      `${L}params/reaction-v1.json`,
      `${A}workload-realism-criteria-v2.md`,
      `${A}workload-realism-report-v1.md`,
    ],
    code: [
      `${L}scenarios/profile.js`,
      `${L}model/student-replay.js`,
      `${L}model/staff.js`,
      `${L}tools/moodle-to-sessions.mjs`,
      `${L}tools/replay-plan.mjs`,
      `${L}tools/build-replay-plan.mjs`,
      'lms/scripts/seed-data.mjs',
    ],
    external: ['load:data/sessions/moodle-build-v1.json', 'load:data/sessions/moodle-holdout-v1.json'],
    derived: 'plans',
    values: {
      profiles: ['normal-mixed@v1', 'healthy-spike@v1'],
      data_seed: { profile: 'small', seed: 42 },
      source: 'moodle-unistudium-2022 (Zenodo DOI 10.5281/zenodo.13763175, CC BY 4.0)',
      compression: 'kế hoạch phiên ghi `compression` 30 (24 giờ log → 2.880 s run), `think_cap_s` 300',
    },
  },
  {
    id: 'faults',
    protocol_item: 'fault/scenario config versions',
    files: ['aiops-platform/faults/manifests/fault-manifest-v2.json'],
    code: ['aiops-platform/faults/fault-schedule.mjs', 'aiops-platform/faults/fault-control.mjs'],
  },
  {
    id: 'candidate-sets',
    protocol_item: 'candidate_set_version',
    files: [
      `${T}configs/service-candidates-v1.json`,
      `${T}configs/detection-candidates-v2.json`,
      `${T}configs/rca-candidates-v1.json`,
      `${T}configs/rca-candidates-v2.json`,
    ],
  },
  {
    id: 'features',
    protocol_item: 'feature schema/config; window + step; normalization/imputation; noise_filter_version',
    files: [`${T}baselines/dataset-v0-w30.json`, `${A}telemetry-data-dictionary-v2.md`],
    code: [`${T}src/aiops_training/features/pipeline.py`, `${T}src/aiops_training/features/baseline.py`],
    values: { feature_config_version: 'feature.v1', noise_filter_version: 'noise.v1', baseline_schema: 'feature-baseline.v2' },
  },
  {
    id: 'detection',
    protocol_item: 'all detector configs + seeds; threshold selection result; incident config + persistence/merge/recovery',
    files: [
      `${T}configs/detector-e1-v1.json`,
      `${T}configs/incident-e1-v1.json`,
      `${T}evaluations/validation-v1/models/iforest-validation-v1-w30.joblib.json`,
      `${T}evaluations/validation-v1/selection-step1.json`,
      `${T}evaluations/validation-v1/selection-step2a.json`,
      `${T}evaluations/validation-v1/selection-step2b-fused.json`,
      `${T}evaluations/validation-v1/selection-step2b-iforest.json`,
      `${T}evaluations/validation-v1/selection-step2b-static.json`,
    ],
    external: ['models:iforest-validation-v1-w30.joblib'],
    derived: 'detector',
  },
  {
    id: 'rca',
    protocol_item:
      'all RCA configs + tie-break; luật baseline thủ công tự động + cách đếm artifact (E4); SimpleRCA, BARO, ngưỡng tĩnh',
    files: [
      `${T}configs/rca-engine-v1.json`,
      `${T}configs/rca-engine-dev-v1.json`,
      `${T}configs/rca-e2-v1.json`,
      `${T}configs/rca-baselines-v1.json`,
      `${T}configs/base-manual-auto-v1.json`,
      `${T}configs/simplerca-v1.json`,
      `${T}configs/baro-v1.json`,
      `${T}configs/graph-v1.json`,
      `${T}configs/owner-map-v1.json`,
    ],
  },
  {
    id: 'degradation',
    protocol_item: 'modality variants; E3 degradation types/config/tỉ lệ giữ trace/seed rule',
    files: [`${T}configs/degradation-v1.json`],
    code: [`${T}src/aiops_training/telemetry/degradation.py`],
  },
  {
    id: 'gates',
    protocol_item: 'data-quality/eligibility gates',
    code: [
      `${E}lib/eligibility.mjs`,
      `${E}run-experiment.mjs`,
      `${T}src/aiops_training/telemetry/validation/quality.py`,
      `${T}src/aiops_training/telemetry/adapters/tempo.py`,
      `${T}src/aiops_training/features/leakage.py`,
    ],
    values: {
      eligibility_version: 'eligibility.v1',
      telemetry_quality_version: 'telemetry-quality.v1',
      trace_export_version: 'tempo-export.v2',
      trace_recheck: 'run-experiment.mjs `trace-recheck` (task-07 tuần 19), mặc định chờ 600 s',
    },
  },
  {
    id: 'evaluation',
    protocol_item: 'metric definitions + tolerance rule; rca_result_schema_version; CI và kiểm định; hiệu chỉnh đa so sánh',
    files: [
      `${T}configs/detection-evaluation-v1.json`,
      `${T}configs/rca-evaluation-v1.json`,
      `${T}configs/rca-comparison-v1.json`,
    ],
    code: [`${T}src/aiops_training/evaluation/rca/variants.py`, `${T}src/aiops_training/evaluation/rca/harness.py`],
    values: { rca_result_schema_version: '0' },
  },
  {
    id: 'human-study',
    protocol_item: 'protocol thử nghiệm người (mục 15.3)',
    values: { status: 'không áp dụng', reason: 'E7 ra khỏi kế hoạch ngày 19/11/2026; xác nhận lại 02/12/2026 (không có người tham gia hợp lệ)' },
  },
  {
    id: 'outputs',
    protocol_item: 'output artifact schema/version',
    values: {
      telemetry_artifact: 'telemetry-artifact.v1',
      telemetry_schema: 'telemetry.v2',
      ground_truth: 'ground-truth.v1',
      anomaly_record: 'anomaly-record.v2',
      incident_record: 'incident-record.v1',
      rca_incident_result: '0',
      detection_evaluation_artifact: 'detection-evaluation-artifact.v1',
      rca_evaluation_artifact: 'rca-evaluation-artifact.v1',
      rca_variant_comparison: 'rca-variant-comparison.v1',
      rca_comparison_family: 'rca-comparison-family.v1',
      pipeline_run: 'pipeline-run.v1',
    },
  },
]);

export const sha256 = (data) => createHash('sha256').update(data).digest('hex');

/** sha256 của phần khai báo: manifest dataset với `run_id`, `replaced_run_ids` của slot đã xóa. */
export function declarationSha256(text) {
  const dataset = JSON.parse(text);
  for (const slot of dataset.slots ?? []) {
    slot.run_id = null;
    slot.replaced_run_ids = [];
  }
  return sha256(JSON.stringify(dataset));
}

/** Version ghi trong file JSON: mọi khóa cấp cao nhất kết thúc bằng `version`. */
function versionsOf(path, text) {
  if (!path.endsWith('.json')) return undefined;
  try {
    const json = JSON.parse(text);
    const found = Object.fromEntries(
      Object.entries(json).filter(([key, value]) => /version$/u.test(key) && typeof value === 'string'),
    );
    if (json.schema && typeof json.schema === 'string') found.schema = json.schema;
    return Object.keys(found).length > 0 ? found : undefined;
  } catch {
    return undefined;
  }
}

function derive(kind, dataset) {
  const test = dataset.slots.filter((slot) => slot.split === 'test');
  if (kind === 'cases') {
    const faults = test.filter((slot) => slot.case !== null);
    const cases = [...new Set(faults.map((slot) => slot.case))].sort();
    return {
      K: cases.length,
      cases,
      R: Math.max(...dataset.slots.filter((slot) => slot.case !== null).map((slot) => slot.repeat_index)),
      repeats: { validation: [1], test: [...new Set(faults.map((slot) => slot.repeat_index))].sort() },
      test_fault_slots: faults.length,
      test_healthy_slots: test.length - faults.length,
      peak_slots: faults
        .filter((slot) => slot.align_peak)
        .map((slot) => ({ slot_id: slot.slot_id, case: slot.case, fault_schedule: slot.fault_schedule })),
    };
  }
  if (kind === 'plans') {
    return {
      seed_rule: dataset.seed_rule,
      plan_rule: dataset.plan_rule,
      test_plans: Object.values(dataset.plans.test)
        .flat()
        .map(({ plan_id, path, sha256: digest, days }) => ({ plan_id, path: `load:${path}`, sha256: digest, days })),
    };
  }
  return undefined;
}

/**
 * Sinh manifest. `io.read(path)` trả nội dung (Buffer) của file trong repo; `io.external(ref)` trả
 * Buffer của file ngoài Git hoặc null.
 */
export function buildFreeze({ items = ITEMS, io, analysisCodeCommit = ANALYSIS_CODE_COMMIT, datasetPath = DATASET }) {
  const datasetText = io.read(datasetPath)?.toString('utf8');
  const dataset = datasetText ? JSON.parse(datasetText) : null;
  const record = (path) => {
    const data = io.read(path);
    if (data === null) throw new Error(`Không có file ${path}`);
    const entry = { path, sha256: sha256(data) };
    const versions = versionsOf(path, data.toString('utf8'));
    if (versions) entry.versions = versions;
    if (path === datasetPath) entry.declaration_sha256 = declarationSha256(data.toString('utf8'));
    return entry;
  };
  const out = [];
  for (const item of items) {
    const entry = { id: item.id, protocol_item: item.protocol_item };
    const files = [...(item.files ?? [])];
    if (item.spec_dir) files.push(...io.list(item.spec_dir).map((name) => `${item.spec_dir}/${name}`));
    if (files.length > 0) entry.files = files.map(record);
    if (item.code) entry.code = item.code.map(record);
    const external = [...(item.external ?? [])];
    if (item.derived === 'plans' && dataset) {
      external.push(...derive('plans', dataset).test_plans.map((plan) => plan.path));
    }
    if (external.length > 0) {
      entry.external = external.map((ref) => {
        const data = io.external(ref);
        if (data === null) throw new Error(`Không có file ngoài Git ${ref} (truyền --load-dir/--models-dir)`);
        return { ref, sha256: sha256(data) };
      });
    }
    if (item.derived && dataset) entry.derived = derive(item.derived, dataset) ?? detectorSummary(io);
    if (item.values) entry.values = item.values;
    out.push(entry);
  }
  return {
    schema: FREEZE_SCHEMA,
    campaign_id: 'final-test-v1',
    analysis_code_commit: analysisCodeCommit,
    frozen_at_rule:
      'frozen_at = thời điểm merge commit của PR freeze lên main (commit đầu tiên trên first-parent của main có file này); `freeze.mjs check` in giá trị',
    allowed_after_analysis: ALLOWED_AFTER_ANALYSIS.map((pattern) => pattern.source),
    items: out,
  };
}

function detectorSummary(io) {
  const detector = JSON.parse(io.read(`${T}configs/detector-e1-v1.json`).toString('utf8'));
  const incident = JSON.parse(io.read(`${T}configs/incident-e1-v1.json`).toString('utf8'));
  return {
    window_seconds: detector.window_seconds,
    persistence_windows: detector.persistence_windows,
    detectors: Object.keys(detector.selected ?? {}),
    model_sha256: detector.lineage?.model?.sha256 ?? null,
    incident_config_version: incident.incident_config_version,
  };
}

/** Lỗi và cảnh báo khi đối chiếu manifest với repo. `io.git(args)` trả stdout (chuỗi) hoặc ném lỗi. */
export function checkFreeze({ manifest, io, rev = 'HEAD', requireExternal = false, allowTestRuns = false, ledger = [] }) {
  const errors = [];
  const warnings = [];
  if (manifest.schema !== FREEZE_SCHEMA) errors.push(`schema phải là ${FREEZE_SCHEMA}`);
  for (const item of manifest.items ?? []) {
    for (const entry of [...(item.files ?? []), ...(item.code ?? [])]) {
      const data = io.read(entry.path);
      if (data === null) {
        errors.push(`${item.id}: thiếu ${entry.path}`);
        continue;
      }
      const digest = sha256(data);
      if (digest === entry.sha256) continue;
      if (entry.declaration_sha256 && declarationSha256(data.toString('utf8')) === entry.declaration_sha256) {
        warnings.push(`${item.id}: ${entry.path} đã gắn run (phần khai báo trùng bản freeze)`);
        continue;
      }
      errors.push(`${item.id}: sha256 của ${entry.path} là ${digest}, bản freeze ${entry.sha256}`);
    }
    for (const entry of item.external ?? []) {
      const data = io.external(entry.ref);
      if (data === null) {
        (requireExternal ? errors : warnings).push(`${item.id}: không có file ngoài Git ${entry.ref} để kiểm`);
      } else if (sha256(data) !== entry.sha256) {
        errors.push(`${item.id}: sha256 của ${entry.ref} khác bản freeze`);
      }
    }
  }
  const analysis = manifest.analysis_code_commit;
  let frozenAt = null;
  try {
    io.git(['merge-base', '--is-ancestor', analysis, rev]);
    const changed = io
      .git(['diff', '--name-only', analysis, rev])
      .split('\n')
      .filter(Boolean);
    const allowed = (manifest.allowed_after_analysis ?? []).map((source) => new RegExp(source, 'u'));
    for (const path of changed.filter((name) => !allowed.some((pattern) => pattern.test(name)))) {
      errors.push(`${path} đổi sau analysis_code_commit ${analysis.slice(0, 7)} (chỉ được chạm file freeze và tài liệu)`);
    }
    const added = io
      .git(['log', '--first-parent', '--reverse', '--format=%H %cI', rev, '--', MANIFEST_PATH])
      .split('\n')
      .filter(Boolean)[0];
    if (added) {
      const [commit, time] = added.split(' ');
      frozenAt = { commit, time };
    }
  } catch (error) {
    errors.push(`analysis_code_commit ${analysis} không phải tổ tiên của ${rev}: ${error.message.split('\n')[0]}`);
  }
  const testRuns = ledger.filter((entry) => entry.event === 'run.started' && entry.split === 'test');
  if (testRuns.length > 0 && !allowTestRuns) {
    errors.push(`ledger đã có ${testRuns.length} run test (${testRuns[0].run_id}…) trước khi kiểm freeze`);
  }
  return { errors, warnings, frozen_at: frozenAt, test_runs: testRuns.length };
}

function repoIo({ root = REPO_ROOT, loadDir, modelsDir }) {
  const fromDisk = (path) => (existsSync(path) ? readFileSync(path) : null);
  return {
    read: (path) => fromDisk(join(root, path)),
    list: (dir) =>
      readdirSync(join(root, dir))
        .filter((name) => name.endsWith('.json'))
        .sort(),
    external: (ref) => {
      const [kind, path] = ref.split(':');
      const base = kind === 'load' ? loadDir : kind === 'models' ? modelsDir : null;
      return base ? fromDisk(join(base, path)) : null;
    },
    git: (args) => execFileSync('git', ['-C', root, ...args], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }),
  };
}

function main(argv) {
  const { values, positionals } = parseArgs({
    args: argv,
    allowPositionals: true,
    options: {
      'load-dir': { type: 'string', default: join(REPO_ROOT, 'aiops-platform/load') },
      'models-dir': { type: 'string', default: join(REPO_ROOT, 'aiops-platform/training/models') },
      'require-external': { type: 'boolean', default: false },
      'allow-test-runs': { type: 'boolean', default: false },
      rev: { type: 'string', default: 'HEAD' },
    },
  });
  const io = repoIo({ loadDir: resolve(values['load-dir']), modelsDir: resolve(values['models-dir']) });
  const command = positionals[0];
  if (command === 'build') {
    const manifest = buildFreeze({ io });
    writeFileSync(join(REPO_ROOT, MANIFEST_PATH), `${JSON.stringify(manifest, null, 2)}\n`);
    console.log(`đã ghi ${relative(process.cwd(), join(REPO_ROOT, MANIFEST_PATH))}`);
    return 0;
  }
  if (command === 'check') {
    const manifest = JSON.parse(io.read(MANIFEST_PATH).toString('utf8'));
    const ledgerPath = join(REPO_ROOT, `${E}ledger.jsonl`);
    const ledger = existsSync(ledgerPath)
      ? readFileSync(ledgerPath, 'utf8')
          .split('\n')
          .filter((line) => line.trim())
          .map((line) => JSON.parse(line))
      : [];
    const result = checkFreeze({
      manifest,
      io,
      rev: values.rev,
      requireExternal: values['require-external'],
      allowTestRuns: values['allow-test-runs'],
      ledger,
    });
    console.log(JSON.stringify(result, null, 2));
    return result.errors.length > 0 ? 1 : 0;
  }
  throw new Error('Dùng: freeze.mjs build | check');
}

if (process.argv[1] === fileURLToPath(import.meta.url)) process.exitCode = main(process.argv.slice(2));
