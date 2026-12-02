import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test } from 'node:test';

import { buildFreeze, checkFreeze, declarationSha256, MANIFEST_PATH, sha256 } from './freeze.mjs';

const DATASET = 'aiops-platform/experiments/datasets/dataset-v1.json';
const ITEMS = [
  { id: 'campaign', protocol_item: 'slot', files: [DATASET], spec_dir: 'specs', derived: 'cases' },
  { id: 'config', protocol_item: 'config', files: ['configs/a.json'], code: ['src/run.mjs'], external: ['load:data/plan.json'] },
];
const dataset = {
  schema: 'dataset-manifest.v1',
  plans: { test: {} },
  slots: [
    { slot_id: 'v-c2', split: 'validation', case: 'C2', repeat_index: 1, run_id: 'v1', replaced_run_ids: [] },
    { slot_id: 't-c2-r2', split: 'test', case: 'C2', repeat_index: 2, align_peak: false, run_id: null, replaced_run_ids: [] },
    {
      slot_id: 't-c2-r3',
      split: 'test',
      case: 'C2',
      repeat_index: 3,
      align_peak: true,
      fault_schedule: { activate_at_s: 1530, deactivate_at_s: 2130 },
      run_id: null,
      replaced_run_ids: [],
    },
    { slot_id: 't-healthy', split: 'test', case: null, repeat_index: 0, align_peak: false, run_id: null, replaced_run_ids: [] },
  ],
};

/** Repo git tạm: commit phân tích có dataset, config, code; trả root, commit và io. */
function repo() {
  const root = mkdtempSync(join(tmpdir(), 'freeze-'));
  const git = (...args) =>
    execFileSync('git', ['-C', root, '-c', 'user.name=t', '-c', 'user.email=t@t', ...args], { encoding: 'utf8' });
  const write = (path, text) => {
    mkdirSync(dirname(join(root, path)), { recursive: true });
    writeFileSync(join(root, path), text);
  };
  git('init', '-q', '-b', 'main');
  write(DATASET, JSON.stringify(dataset));
  write('specs/t-c2-r2.json', '{"a":1}');
  write('configs/a.json', JSON.stringify({ rca_config_version: 'a.v1', x: 1 }));
  write('src/run.mjs', 'export const x = 1;\n');
  git('add', '-A');
  git('commit', '-q', '-m', 'analysis');
  const analysis = git('rev-parse', 'HEAD').trim();
  const load = mkdtempSync(join(tmpdir(), 'freeze-load-'));
  mkdirSync(join(load, 'data'));
  writeFileSync(join(load, 'data/plan.json'), 'plan');
  const io = {
    read: (path) => (existsSync(join(root, path)) ? readFileSync(join(root, path)) : null),
    list: () => ['t-c2-r2.json'],
    external: (ref) => {
      const path = join(load, ref.split(':')[1]);
      return existsSync(path) ? readFileSync(path) : null;
    },
    git: (args) => git(...args),
  };
  return { root, git, write, analysis, load, io };
}

function freeze(r) {
  const manifest = buildFreeze({ items: ITEMS, io: r.io, analysisCodeCommit: r.analysis, datasetPath: DATASET });
  r.write(MANIFEST_PATH, JSON.stringify(manifest));
  r.write('docs/prereg.md', 'giả thuyết');
  r.git('add', '-A');
  r.git('commit', '-q', '-m', 'freeze');
  return manifest;
}

test('build: sha256, version đọc từ file, K/R/slot cao điểm suy từ dataset, file ngoài Git', () => {
  const r = repo();
  const manifest = freeze(r);
  assert.equal(manifest.analysis_code_commit, r.analysis);
  const [campaign, config] = manifest.items;
  assert.deepEqual(
    campaign.files.map((file) => file.path),
    [DATASET, 'specs/t-c2-r2.json'],
  );
  assert.equal(campaign.files[0].sha256, sha256(JSON.stringify(dataset)));
  assert.equal(campaign.files[0].declaration_sha256, declarationSha256(JSON.stringify(dataset)));
  assert.deepEqual(campaign.derived.cases, ['C2']);
  assert.equal(campaign.derived.R, 3);
  assert.deepEqual(campaign.derived.repeats.test, [2, 3]);
  assert.deepEqual(campaign.derived.peak_slots, [
    { slot_id: 't-c2-r3', case: 'C2', fault_schedule: { activate_at_s: 1530, deactivate_at_s: 2130 } },
  ]);
  assert.deepEqual(config.files[0].versions, { rca_config_version: 'a.v1' });
  assert.equal(config.code[0].sha256, sha256('export const x = 1;\n'));
  assert.deepEqual(config.external, [{ ref: 'load:data/plan.json', sha256: sha256('plan') }]);
  const result = checkFreeze({ manifest, io: r.io });
  assert.deepEqual(result.errors, []);
  assert.deepEqual(result.warnings, []);
  assert.equal(result.frozen_at.commit, r.git('rev-parse', 'HEAD').trim());
});

test('check: config, code hoặc file ngoài Git bị đổi; file ngoài Git vắng là cảnh báo', () => {
  const r = repo();
  const manifest = freeze(r);
  r.write('configs/a.json', JSON.stringify({ rca_config_version: 'a.v1', x: 2 }));
  r.write('src/run.mjs', 'export const x = 2;\n');
  writeFileSync(join(r.load, 'data/plan.json'), 'plan khác');
  const { errors } = checkFreeze({ manifest, io: r.io });
  assert.equal(errors.length, 3);
  assert.match(errors.join('\n'), /sha256 của configs\/a\.json/u);
  assert.match(errors.join('\n'), /sha256 của src\/run\.mjs/u);
  assert.match(errors.join('\n'), /load:data\/plan\.json khác bản freeze/u);

  const clean = repo();
  const frozen = freeze(clean);
  const absent = { ...clean.io, external: () => null };
  const loose = checkFreeze({ manifest: frozen, io: absent });
  assert.deepEqual(loose.errors, []);
  assert.deepEqual(loose.warnings, ['config: không có file ngoài Git load:data/plan.json để kiểm']);
  const strict = checkFreeze({ manifest: frozen, io: absent, requireExternal: true });
  assert.deepEqual(strict.errors, ['config: không có file ngoài Git load:data/plan.json để kiểm']);
});

test('check: dataset đã gắn run_id vẫn khớp phần khai báo; đổi slot thì không', () => {
  const r = repo();
  const manifest = freeze(r);
  const ran = structuredClone(dataset);
  ran.slots[1].run_id = 'test-c2-r2-run';
  r.write(DATASET, JSON.stringify(ran));
  const ok = checkFreeze({ manifest, io: r.io, allowTestRuns: true });
  assert.deepEqual(ok.errors.filter((e) => e.includes('sha256')), []);
  assert.ok(ok.warnings.some((w) => /đã gắn run/u.test(w)));
  ran.slots[1].workload_seed = 9999;
  r.write(DATASET, JSON.stringify(ran));
  assert.ok(checkFreeze({ manifest, io: r.io }).errors.some((e) => e.includes(DATASET)));
});

test('check: sau analysis_code_commit chỉ được chạm tài liệu và file freeze; ledger chưa có run test', () => {
  const r = repo();
  const manifest = freeze(r);
  assert.deepEqual(checkFreeze({ manifest, io: r.io }).errors, []);
  r.write('src/other.mjs', 'x');
  r.git('add', '-A');
  r.git('commit', '-q', '-m', 'code sau freeze');
  const { errors } = checkFreeze({ manifest, io: r.io });
  assert.deepEqual(errors, [`src/other.mjs đổi sau analysis_code_commit ${r.analysis.slice(0, 7)} (chỉ được chạm file freeze và tài liệu)`]);

  const ledger = [{ event: 'run.started', split: 'test', run_id: 'test-c2-r2-run' }];
  const clean = repo();
  const frozen = freeze(clean);
  assert.match(checkFreeze({ manifest: frozen, io: clean.io, ledger }).errors.join(), /ledger đã có 1 run test/u);
  assert.deepEqual(checkFreeze({ manifest: frozen, io: clean.io, ledger, allowTestRuns: true }).errors, []);
  const wrong = { ...frozen, analysis_code_commit: '0'.repeat(40) };
  assert.match(checkFreeze({ manifest: wrong, io: clean.io }).errors.join(), /không phải tổ tiên/u);
});
