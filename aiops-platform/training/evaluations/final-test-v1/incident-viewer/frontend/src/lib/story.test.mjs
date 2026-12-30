import assert from 'node:assert/strict';
import { test } from 'node:test';

import { callersInstead, groupMethods, involvedRows, keyEvidence, resolvedLabel, segmentsOf } from './story.mjs'; // prettier-ignore

/** `.` dưới ngưỡng, `x` vượt ngưỡng, `s` ngừng gửi số liệu, `-` không có điểm. */
const cellsOf = (text) =>
  [...text].map((mark) => ({
    state: { '.': 'normal', x: 'abnormal', s: 'silent', '-': 'no_data' }[mark],
    ratio: null,
    signal: null,
    entity: null,
  }));
const windowsOf = (count) =>
  Array.from({ length: count }, (_, i) => ({
    start: new Date(i * 15_000).toISOString(),
    end: new Date(30_000 + i * 15_000).toISOString(),
    used: true,
  }));

test('ô bất thường liền nhau gộp thành một đoạn, đổi loại hoặc đứt quãng thì tách', () => {
  const segments = segmentsOf(windowsOf(10), cellsOf('.xxss.x-x.'));
  assert.deepEqual(
    segments.map(({ state, from, to }) => [state, from, to]),
    [
      ['abnormal', 1, 2],
      ['silent', 3, 4],
      ['abnormal', 6, 6],
      ['abnormal', 8, 8],
    ],
  );
  const near = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-9, `${actual}`);
  near(segments[0].left, 10);
  near(segments[0].right, 30);
  near(segments[3].right, 90);
});

test('tóm tắt chỉ giữ service liên quan: bị nghi, đường lan, rồi theo lúc bắt đầu bất thường', () => {
  const rows = [
    { service: 'ai', cells: cellsOf('......') },
    { service: 'gateway', cells: cellsOf('.xx...') },
    { service: 'course', cells: cellsOf('....x.') },
    { service: 'media-worker', cells: cellsOf('...x..') },
    { service: 'media', cells: cellsOf('..x...') },
    { service: 'notification', cells: cellsOf('......') },
  ];
  const focus = { suspect: 'media', path: ['media', 'media-worker'], symptoms: ['notification'] };
  assert.deepEqual(
    involvedRows(rows, focus).map((row) => row.service),
    ['media', 'media-worker', 'gateway', 'course', 'notification'],
  );
});

test('service bị nghi vẫn có hàng dù không có ô bất thường nào', () => {
  const rows = [
    { service: 'ai-worker', cells: cellsOf('xx') },
    { service: 'ai', cells: cellsOf('..') },
  ];
  const focus = { suspect: 'ai', path: [], symptoms: ['ai-worker'] };
  assert.deepEqual(
    involvedRows(rows, focus).map((row) => row.service),
    ['ai', 'ai-worker'],
  );
});

test('nhãn "đã hết" chọn bên rộng hơn, sự cố quá ngắn thì xuống dòng riêng', () => {
  assert.equal(resolvedLabel(35, 89), 'left');
  assert.equal(resolvedLabel(57, 77), 'right');
  assert.equal(resolvedLabel(62, 76), 'below');
});

test('mỗi nguồn chỉ lấy bằng chứng đầu tiên, giữ thứ tự của engine', () => {
  const item = (kind, metric, summary) => ({
    kind,
    metric,
    summary,
    stance: 'supports',
    service: 'a',
  });
  const picked = keyEvidence([
    item('metric', 'telemetry_silent', '1'),
    item('trace', null, '2'),
    item('metric', 'edge.duration_p95', '3'),
    // File ghi `metric` cho tín hiệu tính từ log, nhưng nguồn thật là log.
    item('metric', 'service.log_error_rate', '4'),
    item('log', null, '5'),
  ]);
  assert.deepEqual(
    picked.map((entry) => entry.summary),
    ['1', '2', '4'],
  );
});

test('chỉ nói tới bên gọi khi service bị nghi không tự gọi thành phần đó', () => {
  const edges = [
    { source: 'ai-worker', target: 'ai-llm-provider' },
    { source: 'media', target: 'media-minio' },
    { source: 'media-worker', target: 'media-minio' },
  ];
  assert.deepEqual(callersInstead(edges, { service: 'ai', component: 'ai-llm-provider' }), [
    'ai-worker',
  ]);
  assert.deepEqual(callersInstead(edges, { service: 'media', component: 'media-minio' }), []);
  assert.deepEqual(callersInstead(edges, { service: 'ai', component: 'ai' }), []);
  assert.deepEqual(callersInstead(edges, null), []);
});

test('phương pháp gom theo service, nhóm trùng engine đứng đầu dù ít hơn', () => {
  const methods = [
    ['baro', 'course'],
    ['simplerca', 'course'],
    ['max-anomaly', 'identity'],
    ['static-threshold', null],
  ];
  assert.deepEqual(groupMethods(methods, 'identity'), [
    { service: 'identity', methods: ['max-anomaly'] },
    { service: 'course', methods: ['baro', 'simplerca'] },
    { service: null, methods: ['static-threshold'] },
  ]);
});
