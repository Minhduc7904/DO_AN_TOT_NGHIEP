import assert from 'node:assert/strict';
import { test } from 'node:test';

import {
  callersInstead,
  countedElsewhere,
  groupMethods,
  headline,
  lifespan,
  notableRows,
  onlyUsualTraces,
  proofFirst,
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

test('câu dưới kết luận nêu số đo của bằng chứng đầu tiên', () => {
  const call = {
    kind: 'metric',
    stance: 'supports',
    service: 'gateway',
    summary: '',
    metric: 'edge.duration_p95',
    value: 2.2,
    baseline: { median: 0.02 },
    labels: { caller_service: 'gateway', dependency_identity: 'gateway-media' },
  };
  const plain = (/** @type {string[] | null} */ parts) =>
    parts?.join('').replaceAll('\u00a0', ' ').replaceAll('\u2060', '');
  assert.equal(
    plain(headline([call])),
    'Thời gian phản hồi p95 khi gateway gọi media: bình thường 10–25 ms, lúc sự cố 1–2,5 s.',
  );
  assert.equal(
    plain(headline([{ ...call, baseline: null }])),
    'Thời gian phản hồi p95 khi gateway gọi media: 1–2,5 s lúc sự cố.',
  );
  const own = { ...call, metric: 'service.latency_p95', labels: { service_name: 'media' } };
  assert.match(plain(headline([own])) ?? '', /^Thời gian xử lý p95 ở media: bình thường/);
  const silent = { ...own, metric: 'telemetry_silent', value: null, baseline: null };
  assert.deepEqual(headline([silent]), ['media ngừng gửi số liệu.']);
  // Đoạn ở vị trí lẻ là số lúc sự cố, kể cả khi có câu đứng trước.
  assert.equal(plain([headline([call])?.[1] ?? '']), '1–2,5 s');
  assert.equal(plain([headline([silent, call])?.[1] ?? '']), '1–2,5 s');
  assert.match(
    plain(headline([silent, call])) ?? '',
    /^media ngừng gửi số liệu\. Thời gian phản hồi/,
  );
  assert.equal(headline([]), null);
});

test('bằng chứng về thành phần bị nghi đứng trước, vì tiêu đề nói về nó', () => {
  const item = (/** @type {any} */ rest) => ({
    kind: 'metric',
    stance: 'supports',
    service: 'media',
    summary: '',
    ...rest,
  });
  const incoming = item({
    labels: { caller_service: 'gateway', dependency_identity: 'gateway-media' },
  });
  const span = item({
    kind: 'trace',
    labels: { caller_service: 'media', dependency_identity: 'media-minio', span_count: 11 },
  });
  const measured = item({
    metric: 'edge.duration_p95',
    value: 0.7,
    baseline: { median: 0.004 },
    labels: { caller_service: 'media-worker', dependency_identity: 'media-minio' },
  });
  const silent = item({ metric: 'telemetry_silent' });
  assert.deepEqual(proofFirst([incoming, span, measured], 'media-minio'), [
    measured,
    span,
    incoming,
  ]);
  assert.deepEqual(proofFirst([incoming, silent, span], 'media-minio'), [silent, span, incoming]);
  assert.deepEqual(proofFirst([incoming, span], null), [incoming, span]);
});

test('nói rõ sự cố kéo dài bao lâu, tính từ đâu, hoặc chưa hết', () => {
  const at = (/** @type {number} */ minute) =>
    new Date(Date.UTC(2026, 11, 3, 1, minute)).toISOString();
  const incident = { estimated_start_time: at(0), detected_at: at(2), resolved_at: at(10) };
  assert.equal(lifespan(incident), 'Từ lúc bắt đầu tới lúc xác nhận hết: 10 phút.');
  assert.equal(
    lifespan({ ...incident, estimated_start_time: null }),
    'Từ lúc phát hiện tới lúc xác nhận hết: 8 phút.',
  );
  assert.equal(
    lifespan({ ...incident, resolved_at: null }),
    'Tới hết dữ liệu, sự cố vẫn chưa hết.',
  );
});

test('bảng màu rút gọn bỏ service không vượt ngưỡng, trừ service bị nghi và đang chọn', () => {
  const row = (/** @type {string} */ service, /** @type {any} */ state) => ({
    service,
    cells: [{ state, ratio: null, signal: null, entity: null }],
  });
  const rows = [
    row('ai', 'normal'),
    row('ai-worker', 'abnormal'),
    row('identity', 'silent'),
    row('course', 'no_data'),
    row('media', 'normal'),
  ];
  assert.deepEqual(
    notableRows(rows, ['ai', null]).map((item) => item.service),
    ['ai', 'ai-worker', 'identity'],
  );
});
