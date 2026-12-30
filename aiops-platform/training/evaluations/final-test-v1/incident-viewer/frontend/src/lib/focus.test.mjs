import assert from 'node:assert/strict';
import { test } from 'node:test';

import { focusOf, measureOf } from './focus.mjs';

const service = (id) => ({ id, kind: 'service' });
const infrastructure = (id) => ({ id, kind: 'infrastructure' });
const edge = (source, target, type = 'sync') => ({ source, target, type, calls: 1, errors: 0 });
const latency = (caller, dependency, median, value) => ({
  kind: 'metric',
  stance: 'supports',
  service: caller,
  summary: '',
  metric: 'edge.duration_p95',
  value,
  baseline: { median },
  labels: { caller_service: caller, dependency_identity: dependency },
});
const spans = (caller, dependency, status = 'unset') => ({
  kind: 'trace',
  stance: 'supports',
  service: caller,
  summary: '',
  labels: { dependency_identity: dependency, span_count: 11, duration_ms: 602, status },
});

test('số đo của lời gọi: ưu tiên metric so được với lúc bình thường, rồi mới tới trace', () => {
  const evidence = [
    spans('gateway', 'gateway-media'),
    latency('gateway', 'gateway-media', 0.02, 2),
  ];
  assert.deepEqual(measureOf(evidence, 'gateway', 'media'), {
    usual: 'thường 10–25 ms',
    now: '1–2,5 s',
  });
  assert.deepEqual(measureOf([spans('media', 'media-minio')], 'media', 'media-minio'), {
    usual: '11 span chậm',
    now: 'tới 602 ms',
  });
  assert.equal(
    measureOf([spans('gateway', 'gateway-identity', 'error')], 'gateway', 'identity')?.usual,
    '11 span lỗi',
  );
});

test('số đo của lời gọi: khoảng ở hai đầu thang viết gọn bằng dấu', () => {
  const slowest = latency('ai-worker', 'ai-llm-provider', 0.004, 10);
  assert.deepEqual(measureOf([slowest], 'ai-worker', 'ai-llm-provider'), {
    usual: 'thường ≤\u00a05 ms',
    now: '≥\u00a010 s',
  });
});

test('số đo của lời gọi: không lấy của kết nối khác, của bên gọi khác hay tín hiệu dưới ngưỡng', () => {
  const token = latency('gateway', 'gateway-identity-token', 0.02, 3);
  assert.equal(measureOf([token], 'gateway', 'identity'), null);
  const other = latency('course', 'media-minio', 0.02, 3);
  assert.equal(measureOf([other], 'media', 'media-minio'), null);
  const weak = { ...latency('gateway', 'gateway-media', 0.02, 0.02), stance: 'refutes' };
  assert.equal(measureOf([weak], 'gateway', 'media'), null);
});

test('số đo của lời gọi: tín hiệu không phải độ trễ thì ghi rõ nó là gì', () => {
  const errors = { ...latency('gateway', 'gateway-course', 0, 0.8), metric: 'edge.error_ratio' };
  assert.deepEqual(measureOf([errors], 'gateway', 'course'), {
    usual: 'Tỉ lệ lời gọi lỗi',
    now: '0% thành 80%',
  });
});

test('service bị nghi tự gọi hạ tầng: một nét tới hạ tầng, mỗi service dính líu một hàng', () => {
  const graph = {
    nodes: [
      service('media'),
      service('gateway'),
      service('ai-worker'),
      service('course'),
      infrastructure('media-minio'),
    ],
    edges: [
      edge('gateway', 'media'),
      edge('ai-worker', 'media'),
      edge('media', 'ai-worker', 'async'),
      edge('media', 'media-minio', 'dependency'),
      edge('gateway', 'course'),
    ],
  };
  const top1 = {
    service: 'media',
    component: 'media-minio',
    propagation_path: ['media', 'ai-worker'],
  };
  const focus = focusOf(graph, top1, ['gateway', 'media'], []);
  assert.deepEqual(focus?.own, { from: 'media', to: 'media-minio', style: 'sync', label: null });
  assert.deepEqual(
    focus?.others.map((other) => [other.service, other.call?.from, other.spreadFrom]),
    [
      // Gọi nhau hai chiều: lấy lời gọi trực tiếp của ai-worker, không lấy hàng đợi.
      ['ai-worker', 'ai-worker', 'media'],
      ['gateway', 'gateway', null],
    ],
  );
  assert.deepEqual(focus?.direct, []);
});

test('service khác gọi hạ tầng thay cho service sở hữu: nét đi vòng, bên gọi nằm hàng cuối', () => {
  const graph = {
    nodes: [
      service('ai'),
      service('ai-worker'),
      service('gateway'),
      infrastructure('ai-llm-provider'),
    ],
    edges: [edge('ai', 'ai-worker', 'async'), edge('ai-worker', 'ai-llm-provider', 'dependency')],
  };
  const top1 = {
    service: 'ai',
    component: 'ai-llm-provider',
    propagation_path: ['ai', 'ai-worker'],
  };
  const evidence = [latency('ai-worker', 'ai-llm-provider', 0.004, 9)];
  const focus = focusOf(graph, top1, ['gateway'], evidence);
  assert.equal(focus?.own, null);
  assert.deepEqual(focus?.direct, [
    {
      from: 'ai-worker',
      to: 'ai-llm-provider',
      style: 'sync',
      label: { usual: 'thường ≤\u00a05 ms', now: '5–10 s' },
    },
  ]);
  assert.deepEqual(
    focus?.others.map((other) => [other.service, other.call?.style ?? null]),
    [
      ['gateway', null],
      ['ai-worker', 'async'],
    ],
  );
});

test('service khác cũng gọi hạ tầng: chỉ vẽ thêm nét khi có số đo', () => {
  const graph = {
    nodes: [service('media'), service('media-worker'), infrastructure('media-minio')],
    edges: [
      edge('media', 'media-minio', 'dependency'),
      edge('media-worker', 'media-minio', 'dependency'),
    ],
  };
  const top1 = { service: 'media', component: 'media-minio', propagation_path: [] };
  assert.equal(focusOf(graph, top1, ['media-worker'], [])?.direct.length, 0);
  const measured = [latency('media-worker', 'media-minio', 0.004, 0.9)];
  assert.equal(focusOf(graph, top1, ['media-worker'], measured)?.direct.length, 1);
});

test('chính service bị nghi hỏng: không có ô hạ tầng; đường lan dài ghi đúng chặng trước', () => {
  const graph = {
    nodes: [service('identity'), service('course'), service('gateway')],
    edges: [edge('course', 'identity', 'auth'), edge('gateway', 'course')],
  };
  const top1 = {
    service: 'identity',
    component: 'identity',
    propagation_path: ['identity', 'course', 'gateway'],
  };
  const focus = focusOf(graph, top1, [], []);
  assert.equal(focus?.component, null);
  assert.deepEqual(
    focus?.others.map((other) => [other.service, other.call?.style ?? null, other.spreadFrom]),
    [
      ['course', 'auth', 'identity'],
      ['gateway', null, 'course'],
    ],
  );
  assert.equal(focusOf({ nodes: [], edges: [] }, top1, [], []), null);
});
