import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, test } from 'node:test';

import {
  ALLOWED_AFTER_ANALYSIS,
  ALLOWED_AFTER_FREEZE,
  buildFreeze,
  checkFreeze,
  declarationSha256,
  EXCLUDED_FILES,
  ITEMS as REAL_ITEMS,
  MANIFEST_PATH,
  REPO_ROOT,
  sha256,
} from './freeze.mjs';

const DATASET = 'aiops-platform/experiments/datasets/dataset-v1.json';
const LEDGER = 'aiops-platform/experiments/ledger.jsonl';
const ITEMS = [
  { id: 'campaign', protocol_item: 'slot', files: [DATASET, 'docs/prereg.md', 'docs/results.md'], spec_dir: 'specs', derived: 'cases' },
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

const temp = [];
after(() => {
  for (const dir of temp) rmSync(dir, { recursive: true, force: true });
});
const tempDir = (prefix) => {
  const dir = mkdtempSync(join(tmpdir(), prefix));
  temp.push(dir);
  return dir;
};

/** Repo git tạm: `main` có commit phân tích (dataset, tài liệu, config, code); trả helper và io. */
function repo() {
  const root = tempDir('freeze-');
  const git = (...args) =>
    execFileSync('git', ['-C', root, '-c', 'user.name=t', '-c', 'user.email=t@t', ...args], { encoding: 'utf8' });
  const write = (path, text) => {
    mkdirSync(dirname(join(root, path)), { recursive: true });
    writeFileSync(join(root, path), text);
  };
  const commit = (message) => {
    git('add', '-A');
    git('commit', '-q', '-m', message);
    return git('rev-parse', 'HEAD').trim();
  };
  git('init', '-q', '-b', 'main');
  write(DATASET, JSON.stringify(dataset));
  write('docs/prereg.md', 'giả thuyết');
  write('docs/results.md', 'chưa có kết quả');
  write('specs/t-c2-r2.json', '{"a":1}');
  write('configs/a.json', JSON.stringify({ rca_config_version: 'a.v1', x: 1 }));
  write('src/run.mjs', 'export const x = 1;\n');
  write('.gitignore', 'ignored/\n');
  const analysis = commit('analysis');
  const load = tempDir('freeze-load-');
  mkdirSync(join(load, 'data'));
  writeFileSync(join(load, 'data/plan.json'), 'plan');
  const io = {
    read: (path) => (existsSync(join(root, path)) ? readFileSync(join(root, path)) : null),
    readAt: (rev, path) => {
      try {
        return execFileSync('git', ['-C', root, 'show', `${rev}:${path}`], { stdio: ['ignore', 'pipe', 'ignore'] });
      } catch {
        return null;
      }
    },
    list: () => ['t-c2-r2.json'],
    listTree: (dir) =>
      existsSync(join(root, dir))
        ? readdirSync(join(root, dir), { recursive: true }).map((name) => join(dir, name))
        : [],
    external: (ref) => {
      const path = join(load, ref.split(':')[1]);
      return existsSync(path) ? readFileSync(path) : null;
    },
    git: (args) => git(...args),
  };
  return { root, git, write, commit, analysis, load, io };
}

/** Commit manifest trên nhánh freeze; `merge` thì merge vào main bằng merge commit (như PR). */
function freeze(r, { merge = true } = {}) {
  r.git('checkout', '-q', '-b', 'freeze');
  const manifest = buildFreeze({
    items: ITEMS,
    io: r.io,
    analysisCodeCommit: r.analysis,
    datasetPath: DATASET,
    frozenDocs: ['docs/prereg.md'],
    resultsDir: 'results/',
  });
  r.write(MANIFEST_PATH, JSON.stringify(manifest));
  r.write('docs/prereg.md', 'giả thuyết (bản cuối)');
  manifest.items[0].files[1].sha256 = sha256('giả thuyết (bản cuối)');
  r.write(MANIFEST_PATH, JSON.stringify(manifest));
  r.commit('freeze');
  if (merge) {
    r.git('checkout', '-q', 'main');
    r.git('-c', 'user.name=t', 'merge', '-q', '--no-ff', '-m', 'Merge PR freeze', 'freeze');
  }
  return { manifest, merged: r.git('rev-parse', 'HEAD').trim() };
}
const run = (id, extra = {}) => ({ event: 'run.started', split: 'test', run_id: id, code_dirty: false, ...extra });

test('build: sha256, version đọc từ file, K/R/slot cao điểm suy từ dataset, file ngoài Git', () => {
  const r = repo();
  const { manifest, merged } = freeze(r);
  assert.equal(manifest.analysis_code_commit, r.analysis);
  const [campaign, config] = manifest.items;
  assert.deepEqual(
    campaign.files.map((file) => file.path),
    [DATASET, 'docs/prereg.md', 'docs/results.md', 'specs/t-c2-r2.json'],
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
  assert.equal(result.frozen_at.commit, merged, 'frozen là merge commit của PR freeze');
});

test('chưa merge: chưa có frozen_at, chỉ kiểm pha A; sửa tiếp file freeze trên nhánh vẫn được', () => {
  const r = repo();
  const { manifest } = freeze(r, { merge: false });
  r.write('docs/prereg.md', 'giả thuyết (bản cuối)');
  r.write(MANIFEST_PATH, JSON.stringify(manifest));
  const result = checkFreeze({ manifest, io: r.io });
  assert.deepEqual(result.errors, []);
  assert.equal(result.frozen_at, null);
  assert.match(result.warnings.join(), /không qua merge commit/u);
});

test('check: config, code hoặc file ngoài Git bị đổi; file ngoài Git vắng là cảnh báo', () => {
  const r = repo();
  const { manifest } = freeze(r);
  writeFileSync(join(r.load, 'data/plan.json'), 'plan khác');
  assert.deepEqual(checkFreeze({ manifest, io: r.io }).errors, ['config: sha256 của load:data/plan.json khác bản freeze']);
  const absent = { ...r.io, external: () => null };
  const loose = checkFreeze({ manifest, io: absent });
  assert.deepEqual([loose.errors, loose.warnings], [[], ['config: không có file ngoài Git load:data/plan.json để kiểm']]);
  const strict = checkFreeze({ manifest, io: absent, requireExternal: true });
  assert.deepEqual(strict.errors, ['config: không có file ngoài Git load:data/plan.json để kiểm']);
});

test('working tree: sửa code chưa commit hay thêm config chưa track là lỗi; file bị ignore thì không', () => {
  const r = repo();
  const { manifest } = freeze(r);
  r.write('ignored/model.joblib', 'x');
  assert.deepEqual(checkFreeze({ manifest, io: r.io }).errors, []);
  r.write('configs/rca-engine-v2.json', '{}');
  r.write('src/run.mjs', 'export const x = 2;\n');
  const { errors } = checkFreeze({ manifest, io: r.io });
  assert.ok(errors.some((e) => e.startsWith('configs/rca-engine-v2.json sửa hoặc chưa commit')));
  assert.ok(errors.some((e) => e.startsWith('src/run.mjs sửa hoặc chưa commit')));
  assert.ok(errors.some((e) => e.includes('sha256 của src/run.mjs')));
});

test('sau freeze: commit code hoặc sửa manifest là lỗi; ledger, gắn run_id, tài liệu ghi kết quả thì được', () => {
  const r = repo();
  const { manifest, merged } = freeze(r);
  const ran = structuredClone(dataset);
  ran.slots[1].run_id = 'test-c2-r2-run';
  r.write(DATASET, JSON.stringify(ran));
  r.write(LEDGER, `${JSON.stringify(run('test-c2-r2-run', { code_commit: merged }))}\n`);
  r.write('docs/results.md', 'kết quả campaign');
  r.write('aiops-platform/experiments/specs/dataset-v1/replacements/t-c2-r2-b.json', '{}');
  r.commit('campaign');
  const ledger = [run('test-c2-r2-run', { code_commit: merged })];
  const ok = checkFreeze({ manifest, io: r.io, allowTestRuns: true, ledger });
  assert.deepEqual(ok.errors, []);
  assert.ok(ok.warnings.some((w) => /đã gắn run/u.test(w)));
  assert.ok(ok.warnings.some((w) => /docs\/results\.md đã sửa sau freeze/u.test(w)));

  // Tài liệu đóng băng (bản đăng ký) sửa sau freeze là lỗi.
  r.write('docs/prereg.md', 'giả thuyết m = 1');
  r.commit('sửa bản đăng ký');
  assert.ok(checkFreeze({ manifest, io: r.io, allowTestRuns: true, ledger }).errors.some((e) => e.includes('sha256 của docs/prereg.md')));
  r.write('docs/prereg.md', 'giả thuyết (bản cuối)');
  r.commit('trả bản đăng ký');

  r.write('src/run.mjs', 'export const x = 3;\n');
  r.commit('sửa code sau freeze');
  const late = checkFreeze({ manifest, io: r.io, allowTestRuns: true, ledger });
  assert.ok(late.errors.some((e) => e.startsWith('src/run.mjs đổi ở pha B')));
  // --rev cũ hơn HEAD chỉ dùng để tìm commit freeze, không giấu được commit sau đó.
  const old = checkFreeze({ manifest, io: r.io, allowTestRuns: true, ledger, rev: merged });
  assert.ok(old.errors.some((e) => e.startsWith('src/run.mjs đổi ở pha B')));

  // Nới luật bằng cách sửa manifest: luật vẫn lấy từ bản tại commit freeze.
  const r2 = repo();
  const frozen = freeze(r2);
  const forged = { ...frozen.manifest, allowed_after_freeze: ['^'] };
  r2.write(MANIFEST_PATH, JSON.stringify(forged));
  r2.write('src/run.mjs', 'export const x = 4;\n');
  r2.commit('sửa manifest và code');
  const errors = checkFreeze({ manifest: forged, io: r2.io }).errors;
  assert.ok(errors.some((e) => e.startsWith(`${MANIFEST_PATH} khác bản tại commit freeze`)));
  assert.ok(errors.some((e) => e.startsWith('src/run.mjs đổi ở pha B')));

  ran.slots[1].workload_seed = 9999;
  r.write(DATASET, JSON.stringify(ran));
  assert.ok(checkFreeze({ manifest, io: r.io, allowTestRuns: true, ledger }).errors.some((e) => e.includes(`sha256 của ${DATASET}`)));
});

test('ledger: run test trước khi cho phép; run test bẩn hoặc không chạy từ commit freeze', () => {
  const r = repo();
  const { manifest, merged } = freeze(r);
  const ledger = [run('a', { code_commit: merged })];
  assert.match(checkFreeze({ manifest, io: r.io, ledger }).errors.join(), /ledger đã có 1 run test/u);
  assert.deepEqual(checkFreeze({ manifest, io: r.io, ledger, allowTestRuns: true }).errors, []);
  const bad = [run('b', { code_commit: merged, code_dirty: true }), run('c', { code_commit: r.analysis })];
  const { errors } = checkFreeze({ manifest, io: r.io, ledger: bad, allowTestRuns: true });
  assert.deepEqual(errors, [
    'run test b: code_dirty = true',
    `run test c: code_commit ${r.analysis} khác commit freeze ${merged}`,
  ]);
  // Artifact chấm trong thư mục kết quả phải sinh từ commit freeze, code sạch.
  r.write('results/e2.json', JSON.stringify({ lineage: { analysis_code_commit: r.analysis, analysis_code_dirty: false } }));
  r.write('results/ok.json', JSON.stringify({ lineage: { analysis_code_commit: merged, analysis_code_dirty: false } }));
  r.write('.gitignore', 'ignored/\nresults/\n');
  r.commit('kết quả');
  const result = checkFreeze({ manifest, io: r.io, ledger, allowTestRuns: true });
  assert.ok(result.errors.some((e) => e.startsWith('results/e2.json: chấm từ code')));
  assert.ok(!result.errors.some((e) => e.startsWith('results/ok.json')));
  const wrong = { ...manifest, analysis_code_commit: '0'.repeat(40) };
  assert.match(checkFreeze({ manifest: wrong, io: r.io }).errors.join(), /không phải tổ tiên/u);
});

test('manifest thật: phủ mọi config, baseline, fault manifest (có trong manifest hoặc loại kèm lý do)', () => {
  const pinned = new Set(REAL_ITEMS.flatMap((item) => [...(item.files ?? []), ...(item.code ?? [])]));
  const dirs = ['aiops-platform/training/configs', 'aiops-platform/training/baselines', 'aiops-platform/faults/manifests'];
  const missing = dirs
    .flatMap((dir) => readdirSync(join(REPO_ROOT, dir)).map((name) => `${dir}/${name}`))
    .filter((path) => path.endsWith('.json') && !pinned.has(path) && !(path in EXCLUDED_FILES));
  assert.deepEqual(missing, [], 'file mới phải được ghim hoặc loại kèm lý do');
  for (const [path, reason] of Object.entries(EXCLUDED_FILES)) {
    assert.ok(!pinned.has(path), `${path} vừa ghim vừa loại`);
    assert.ok(reason.length > 10);
  }
  assert.ok(ALLOWED_AFTER_ANALYSIS.length === 2 && ALLOWED_AFTER_FREEZE.some((p) => p.test(LEDGER)));
});
