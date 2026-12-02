#!/usr/bin/env node
/**
 * Sinh `datasets/dataset-v1.json` và spec của 22 slot test (task-03 tuần 19).
 *
 *   node aiops-platform/experiments/build-dataset-v1.mjs [--load-dir aiops-platform/load] [--check]
 *
 * `dataset-v1` thay **phần test** của `dataset-v0` theo quyết định ngày 25/11/2026 (plan v0.4 tuần
 * 19, mục 1–4); train và validation chép nguyên (cùng slot, `run_id`, kế hoạch), `dataset-v0.json`
 * không sửa vì sha256 của nó nằm trong ledger chọn validation và lineage của `detector-e1.v1`.
 *
 * - 16 slot fault: C2, C3, C4, C6 × `repeat_index` 2–5, seed 3001–3004 theo lần lặp (cùng seed cho 4
 *   case cùng lần lặp); lần lặp 2–4 trên `normal-mixed` lịch mặc định; lần lặp 5 trên `healthy-spike`
 *   với `align_peak` theo kế hoạch test `healthy-spike` (lịch ghi vào slot, tính bằng
 *   `buildSchedule` của fault-schedule.mjs).
 * - 6 slot khỏe: `normal-mixed` seed 3005 (kế hoạch test cũ), 3007 (nhóm 2), 3008 (nhóm 3);
 *   `healthy-spike` seed 3006, 3009, 3010 (cùng kế hoạch spike test).
 *
 * Kế hoạch phiên không commit (log Moodle); script đọc chúng để ghi sha256, ngày, `plan_id`. `--check`
 * so file đã commit với bản sinh lại (không ghi).
 */
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

import { buildSchedule } from '../faults/fault-schedule.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const PLATFORM = resolve(HERE, '..');
const CASES = ['C2', 'C3', 'C4', 'C6'];
const FAULT_MANIFEST = 'aiops-platform/faults/manifests/fault-manifest-v2.json';
const sha256 = (text) => createHash('sha256').update(text).digest('hex');

/** Kế hoạch test: nhóm 1 là kế hoạch của dataset-v0; nhóm 2, 3 sinh bằng `--group` (task-03). */
const TEST_PLANS = {
  'normal-mixed': [
    'data/plans/moodle-normal-mixed-k4-test-v1.json',
    'data/plans/moodle-normal-mixed-k4-test-g2-v1.json',
    'data/plans/moodle-normal-mixed-k4-test-g3-v1.json',
  ],
  'healthy-spike': ['data/plans/moodle-healthy-spike-k4-test-v1.json'],
};

/** Slot test: [slot_id, profile, case, repeat_index, seed, plan path, align_peak]. */
function testSlots() {
  const slots = [];
  for (const repeat of [2, 3, 4, 5]) {
    const peak = repeat === 5;
    const profile = peak ? 'healthy-spike' : 'normal-mixed';
    for (const caseId of CASES) {
      slots.push({
        slot_id: `test-${caseId.toLowerCase()}-${profile}-r${repeat}`,
        profile,
        case: caseId,
        repeat_index: repeat,
        workload_seed: 3000 + repeat - 1,
        plan: TEST_PLANS[profile][0],
        align_peak: peak,
      });
    }
  }
  const healthy = [
    ['normal-mixed', 1, 3005, TEST_PLANS['normal-mixed'][0]],
    ['normal-mixed', 2, 3007, TEST_PLANS['normal-mixed'][1]],
    ['normal-mixed', 3, 3008, TEST_PLANS['normal-mixed'][2]],
    ['healthy-spike', 1, 3006, TEST_PLANS['healthy-spike'][0]],
    ['healthy-spike', 2, 3009, TEST_PLANS['healthy-spike'][0]],
    ['healthy-spike', 3, 3010, TEST_PLANS['healthy-spike'][0]],
  ];
  for (const [profile, index, seed, plan] of healthy) {
    slots.push({
      slot_id: `test-healthy-${profile}-${index}`,
      profile,
      case: null,
      repeat_index: 0,
      workload_seed: seed,
      plan,
      align_peak: false,
    });
  }
  return slots;
}

function readPlan(loadDir, path) {
  const text = readFileSync(join(loadDir, path), 'utf8');
  const json = JSON.parse(text);
  return { text, json, sha256: sha256(text) };
}

export function buildDatasetV1({ loadDir, v0Text, faultManifest }) {
  const v0 = JSON.parse(v0Text);
  const plansById = new Map();
  const testPlans = {};
  for (const [profile, paths] of Object.entries(TEST_PLANS)) {
    testPlans[profile] = paths.map((path) => {
      const plan = readPlan(loadDir, path);
      const entry = {
        plan_id: plan.json.plan_id,
        path,
        sha256: plan.sha256,
        days: plan.json.days,
        sessions: plan.json.summary.sessions,
        actions: plan.json.summary.actions,
      };
      plansById.set(path, { entry, json: plan.json });
      return entry;
    });
  }
  const v0Test = v0.plans.test;
  for (const profile of Object.keys(TEST_PLANS)) {
    if (testPlans[profile][0].sha256 !== v0Test[profile].sha256) {
      throw new Error(`Kế hoạch test ${profile} nhóm 1 khác kế hoạch của dataset-v0`);
    }
  }
  const slots = v0.slots.filter((slot) => slot.split !== 'test');
  for (const slot of testSlots()) {
    const { entry, json } = plansById.get(slot.plan);
    const record = {
      slot_id: slot.slot_id,
      split: 'test',
      profile: slot.profile,
      case: slot.case,
      repeat_index: slot.repeat_index,
      workload_seed: slot.workload_seed,
      align_peak: slot.align_peak,
      plan_id: entry.plan_id,
      run_id: null,
      replaced_run_ids: [],
    };
    if (slot.case !== null) {
      const schedule = buildSchedule(faultManifest, slot.case, {
        peakStarts: slot.align_peak ? json.sessions.map((session) => session.start_s) : undefined,
      });
      record.fault_schedule = {
        activate_at_s: schedule.activate_at_s,
        deactivate_at_s: schedule.deactivate_at_s,
        // Phần dùng được trước fault: từ hết warm-up tới lúc bật (đoạn tham chiếu SimpleRCA/BARO ≤ 600 s).
        pre_fault_after_warmup_s: schedule.activate_at_s - faultManifest.timeline.warmup_s,
        ...(schedule.alignment
          ? { session_starts_in_window: schedule.alignment.session_starts_in_window }
          : {}),
      };
    }
    slots.push(record);
  }
  const manifest = {
    schema: 'dataset-manifest.v1',
    dataset_id: 'dataset-v1',
    status: 'draft',
    created: '2026-12-02',
    sources:
      'dataset-v0 (train, validation chép nguyên); plan v0.4 tuần 19 mục 1–4 (chốt 25/11/2026); card task-03 tuần 19',
    supersedes: {
      dataset_id: v0.dataset_id,
      path: 'aiops-platform/experiments/datasets/dataset-v0.json',
      sha256: sha256(v0Text),
      note: 'Chỉ phần test đổi; slot train/validation, run_id, kế hoạch và luật chia ngày giữ nguyên.',
    },
    data_seed: v0.data_seed,
    fault_manifest: v0.fault_manifest,
    day_split: v0.day_split,
    plan_rule: `${v0.plan_rule} Test thêm hai kế hoạch normal-mixed rời nhau: nhóm 4 ngày thứ 2 và thứ 3 theo khoảng cách tới trung vị của nhóm ngày test, bỏ 4 ngày của kế hoạch healthy-spike test (build-replay-plan.mjs --group 2|3, task-03 tuần 19).`,
    seed_rule: `${v0.seed_rule} Test: fault lần lặp r dùng seed 3000 + r − 1 (3001–3004); run khỏe normal-mixed 3005, 3007, 3008; healthy-spike 3006, 3009, 3010.`,
    plans: {
      train: v0.plans.train,
      validation: v0.plans.validation,
      test: testPlans,
    },
    slots,
    decisions: [
      ...v0.decisions,
      {
        decision:
          'Slot fault trùng cao điểm của test: lần lặp 5 của cả 4 case trên healthy-spike, align_peak theo kế hoạch test healthy-spike',
        source: 'plan-v0.4 tuần 19 mục 1 (chốt 25/11/2026)',
        why: 'Trên normal-mixed lịch mặc định đã phủ gần hết đoạn đông nhất; cao điểm thật ở kế hoạch spike (khoảng 3,4 lần), tránh kết quả test bão hòa.',
      },
      {
        decision: 'Run khỏe test: 3 run mỗi profile (thêm seed 3007–3010)',
        source: 'plan-v0.4 tuần 19 mục 2 (chốt 25/11/2026)',
        why: 'Một run mỗi profile chỉ cho khoảng 1,4 giờ khỏe, quá ít để đo báo động giả/giờ.',
      },
      {
        decision:
          'Kế hoạch normal-mixed nhóm 3 có đỉnh 1,98 phiên/s, vượt 0,35 × λ_knee = 1,96; giữ kế hoạch, không đổi luật chọn ngày',
        source: 'card task-03 tuần 19; tiền lệ validation normal-mixed (dataset-v0 mục 2)',
        why: 'λ_knee ≥ 5,6 là cận dưới; vượt 1% trong một ô 60 s. Điều kiện kèm theo: run khỏe test-healthy-normal-mixed-3 phải đạt tiêu chí khỏe (workload-design-v1 mục 8.4); trượt thì ghi và xử lý theo protocol mục 8.6.',
      },
    ],
  };
  return manifest;
}

export function specFor(slot, manifest) {
  const profilePlans = manifest.plans.test[slot.profile];
  const plan = profilePlans.find((entry) => entry.plan_id === slot.plan_id);
  return {
    schema: 'run-spec.v1',
    split: 'test',
    repeat_index: slot.repeat_index,
    workload: { profile: slot.profile, seed: slot.workload_seed, plan: plan.path },
    fault:
      slot.case === null
        ? null
        : { case: slot.case, align_peak: slot.align_peak, manifest: FAULT_MANIFEST },
    notes: `dataset-v1, slot ${slot.slot_id} (task-03 tuần 19); chỉ chạy sau frozen_at (task-04, task-05).`,
  };
}

function main(argv) {
  const { values } = parseArgs({
    args: argv,
    options: {
      'load-dir': { type: 'string', default: join(PLATFORM, 'load') },
      check: { type: 'boolean', default: false },
    },
  });
  const v0Path = join(HERE, 'datasets/dataset-v0.json');
  const faultManifest = JSON.parse(
    readFileSync(join(PLATFORM, 'faults/manifests/fault-manifest-v2.json'), 'utf8'),
  );
  const manifest = buildDatasetV1({
    loadDir: values['load-dir'],
    v0Text: readFileSync(v0Path, 'utf8'),
    faultManifest,
  });
  const outputs = [[join(HERE, 'datasets/dataset-v1.json'), manifest]];
  for (const slot of manifest.slots.filter((entry) => entry.split === 'test')) {
    outputs.push([join(HERE, 'specs/dataset-v1', `${slot.slot_id}.json`), specFor(slot, manifest)]);
  }
  let drift = 0;
  for (const [path, data] of outputs) {
    const text = `${JSON.stringify(data, null, 2)}\n`;
    if (values.check) {
      let current = null;
      try {
        current = readFileSync(path, 'utf8');
      } catch {
        current = null;
      }
      if (current !== text) {
        drift += 1;
        console.error(`khác bản sinh lại: ${path}`);
      }
    } else {
      mkdirSync(dirname(path), { recursive: true });
      writeFileSync(path, text);
    }
  }
  console.log(
    values.check
      ? `${outputs.length} file, ${drift} khác bản sinh lại`
      : `đã ghi ${outputs.length} file (manifest + ${outputs.length - 1} spec test)`,
  );
  process.exitCode = drift > 0 ? 1 : 0;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) main(process.argv.slice(2));
