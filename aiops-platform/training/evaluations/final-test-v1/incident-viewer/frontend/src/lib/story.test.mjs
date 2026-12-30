import assert from 'node:assert/strict';
import { test } from 'node:test';

import {
  callersInstead,
  countedElsewhere,
  groupMethods,
  involvedRows,
  keyEvidence,
  onlyUsualTraces,
  resolvedLabel,
  segmentsOf,
  unsupportedReason,
  usedCells,
} from './story.mjs';

/** `.` dưới ngưỡng, `x` vượt ngưỡng, `s` ngừng gửi số liệu, `-` không có điểm. */
const cellsOf = (text, signal = null) =>
  [...text].map((mark) => ({
    state: { '.': 'normal', x: 'abnormal', s: 'silent', '-': 'no_data' }[mark],
    ratio: null,
    signal,
    entity: null,
  }));
/** Sự cố không rõ lúc bắt đầu và chưa hết: mọi cửa sổ đều thuộc nó. */
const OPEN = { estimated_start_time: null, resolved_at: null };
const windowsOf = (count) =>
  Array.from({ length: count }, (_, i) => ({
    start: new Date(i * 15_000).toISOString(),
    end: new Date(30_000 + i * 15_000).toISOString(),
    used: true,
  }));

test('ô bất thường liền nhau gộp thành một đoạn, đổi loại hoặc đứt quãng thì tách', () => {
  const segments = segmentsOf(windowsOf(10), cellsOf('.xxss.x-x.'), OPEN);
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

test('đoạn bất thường bị cắt ở lúc sự cố bắt đầu', () => {
  // Giữa cửa sổ thứ ba là giây 45.
  const incident = { ...OPEN, estimated_start_time: new Date(45_000).toISOString() };
  assert.deepEqual(
    segmentsOf(windowsOf(5), cellsOf('.xxx.'), incident).map((part) => [
      part.from,
      part.to,
      part.outside,
    ]),
    [
      [1, 1, true],
      [2, 3, false],
    ],
  );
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

test('nhãn "xác nhận hết" chọn bên rộng hơn, sự cố quá ngắn thì xuống dòng riêng', () => {
  assert.equal(resolvedLabel(35, 89), 'left');
  assert.equal(resolvedLabel(50, 77), 'right');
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
  const picked = keyEvidence(
    [
      item('metric', 'telemetry_silent', '1'),
      item('trace', null, '2'),
      item('metric', 'edge.duration_p95', '3'),
      // File ghi `metric` cho tín hiệu tính từ log, nhưng nguồn thật là log.
      item('metric', 'service.log_error_rate', '4'),
      item('log', null, '5'),
    ],
    null,
  );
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

test('ưu tiên bằng chứng về thành phần bị nghi, vì tiêu đề nêu tên nó', () => {
  const trace = (dependency_identity, summary) => ({
    kind: 'trace',
    stance: 'supports',
    service: 'a',
    summary,
    labels: { dependency_identity },
  });
  const supports = [
    trace('gateway-media', '1'),
    trace('media-minio', '2'),
    trace('media-minio', '3'),
  ];
  const pick = (component) => keyEvidence(supports, component).map((item) => item.summary);
  assert.deepEqual(pick('media-minio'), ['2']);
  assert.deepEqual(pick('media-postgres'), ['1']);
  assert.deepEqual(pick(null), ['1']);
});

test('điểm không có bằng chứng: phân biệt do lời gọi ra ngoài và do so với service khác', () => {
  const calls = cellsOf('.xx.', 'edge.duration_p95');
  const quiet = cellsOf('....', 'service.latency_p95');
  const downstream = cellsOf('.x', 'service.downstream_latency_p95');
  assert.equal(unsupportedReason({ A: 1, T: 1 }, downstream), 'calls');
  assert.equal(unsupportedReason({ A: 1, T: 1 }, calls), 'calls');
  // course ở sự cố C6: mọi ô dưới ngưỡng nhưng A = 0,99.
  assert.equal(unsupportedReason({ A: 0.99, T: 0 }, quiet), 'relative');
  assert.equal(unsupportedReason({ A: 0.99, T: 1 }, quiet), null);
  assert.equal(unsupportedReason({ A: 1, T: 1 }, cellsOf('.x', 'service.latency_p95')), null);
  assert.equal(unsupportedReason({ A: 0.001, T: 0 }, calls), null);
  assert.equal(unsupportedReason({ A: 1, T: 1 }, []), null);
  assert.equal(unsupportedReason(null, calls), null);
});

test('gateway chỉ được bỏ qua khi mọi ô bất thường của nó là lời gọi', () => {
  const edge = cellsOf('.xx', 'edge.duration_p95');
  assert.equal(countedElsewhere(edge), true);
  assert.equal(countedElsewhere([...edge, ...cellsOf('x', 'service.log_error_rate')]), false);
  assert.equal(countedElsewhere(cellsOf('...', 'edge.duration_p95')), false);
});

test('chỉ lấy ô trong đoạn engine dùng', () => {
  const windows = windowsOf(3).map((window, index) => ({ ...window, used: index === 1 }));
  const timeline = { windows, rows: [{ service: 'ai', cells: cellsOf('.x.') }] };
  assert.deepEqual(
    usedCells(timeline, 'ai').map((cell) => cell.state),
    ['abnormal'],
  );
  assert.deepEqual(usedCells(timeline, 'media'), []);
  assert.deepEqual(usedCells(null, 'ai'), []);
});

test('span chậm vẫn gặp lúc bình thường thì không cộng điểm', () => {
  const trace = { kind: 'trace', stance: 'supports', service: 'course', summary: '' };
  assert.equal(onlyUsualTraces({ V: 0 }, [trace]), true);
  assert.equal(onlyUsualTraces({ V: 0.134 }, [trace]), false);
  assert.equal(onlyUsualTraces({ V: 0 }, [trace, { ...trace, kind: 'log' }]), false);
  assert.equal(onlyUsualTraces({ V: 0 }, []), false);
  assert.equal(onlyUsualTraces(null, [trace]), false);
});
