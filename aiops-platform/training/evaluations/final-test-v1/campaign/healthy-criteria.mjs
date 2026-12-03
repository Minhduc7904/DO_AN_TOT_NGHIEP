#!/usr/bin/env node
/**
 * Chấm tiêu chí khỏe (workload-design-v1 mục 8.4) cho 6 run khỏe test của campaign task-05 tuần 19,
 * bằng `evaluateHealth` của `aiops-platform/load/tools/health.mjs` (code đã freeze, không sửa).
 *
 *   node healthy-criteria.mjs <thư mục runs> <signals.json>... > healthy-criteria.json
 *
 * Đầu vào mỗi run: `workload/k6-summary.json`, `workload/actions.jsonl`, `workload/sessions.jsonl` của
 * run và tín hiệu dựng lại từ export (`healthy_signals.py`: p95 Gateway, CPU service LMS, restart).
 * Không có mẫu `docker stats` (campaign không lấy mẫu), nên tiêu chí CPU/bộ nhớ thay bằng:
 * - CPU: `process_cpu_time_seconds_total` của 11 service LMS (không gồm Postgres, RabbitMQ, MinIO,
 *   observability);
 * - bộ nhớ: không chấm được phần trăm giới hạn (container LMS không đặt giới hạn bộ nhớ, workload-design-v1
 *   mục 8.4); chỉ kiểm restart (bộ đếm CPU giảm) và khoảng im lặng của telemetry (quality report).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { evaluateHealth, HEALTH_LIMITS } from '../../../../load/tools/health.mjs';

const readLines = (path) =>
  readFileSync(path, 'utf8')
    .split('\n')
    .filter(Boolean)
    .map((line) => JSON.parse(line));

const [runsDir, ...signalFiles] = process.argv.slice(2);
const results = [];
for (const file of signalFiles) {
  const signals = JSON.parse(readFileSync(file, 'utf8'));
  const dir = join(runsDir, signals.run_id);
  const summary = JSON.parse(readFileSync(join(dir, 'workload', 'k6-summary.json'), 'utf8'));
  const quality = JSON.parse(readFileSync(join(dir, 'telemetry', 'quality-report.json'), 'utf8'));
  const from = Date.parse(summary.workload_start);
  const to = Date.parse(summary.workload_end);
  const result = evaluateHealth({
    p95: signals.gateway_p95,
    actions: readLines(join(dir, 'workload', 'actions.jsonl')),
    sessions: readLines(join(dir, 'workload', 'sessions.jsonl')),
    samples: [],
    from,
    to,
    phase: summary.phase,
    dropped: summary.dropped_iterations ?? 0,
    restarts: signals.restarts,
  });
  const cpuOffenders = Object.entries(signals.services)
    .filter(([, s]) => s.cpu_over_80_longest_s > HEALTH_LIMITS.cpu_sustain_s)
    .map(([name, s]) => `${name} ${s.cpu_over_80_longest_s}s`);
  const silent = Object.entries(quality.runtimes ?? {})
    .filter(([, r]) => (r.silent_intervals ?? []).length > 0)
    .map(([name]) => name);
  const criteria = {
    ...result.criteria,
    cpu_sustained: {
      basis: 'process_cpu_time_seconds_total của service LMS (thay docker stats)',
      cpu_max_perc_60s: Object.fromEntries(Object.entries(signals.services).map(([n, s]) => [n, s.cpu_max_perc_60s])),
      value: cpuOffenders,
      pass: cpuOffenders.length === 0,
    },
    memory: {
      basis: 'không có docker stats: chỉ kiểm restart (bộ đếm CPU giảm) và telemetry im lặng',
      restarts: signals.restarts,
      silent_runtimes: silent,
      perc_of_limit: 'không chấm được',
      pass: signals.restarts.length === 0 && silent.length === 0,
    },
  };
  const failed = Object.entries(criteria)
    .filter(([, c]) => !c.pass)
    .map(([name]) => name);
  results.push({
    run_id: signals.run_id,
    phase: summary.phase,
    pass: failed.length === 0,
    failed,
    criteria,
    traffic: result.traffic,
  });
}
console.log(
  JSON.stringify(
    {
      schema: 'final-test-healthy-criteria.v1',
      criteria_source: 'workload-design-v1 mục 8.4; evaluateHealth của aiops-platform/load/tools/health.mjs',
      limits: HEALTH_LIMITS,
      runs: results,
    },
    null,
    2,
  ),
);
