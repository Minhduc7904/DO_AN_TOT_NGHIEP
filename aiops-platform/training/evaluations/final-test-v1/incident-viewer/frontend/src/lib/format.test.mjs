import assert from 'node:assert/strict';
import { test } from 'node:test';

import {
  evidencePlace,
  evidenceReading,
  evidenceTitle,
  formatDay,
  formatDuration,
  formatLatency,
  formatMetric,
  formatScore,
  formatTime,
  mechanismLabel,
  mechanismSentence,
  metricLabel,
  parseRoute,
  qualityLabel,
  secondsBetween,
} from './format.mjs';

test('điểm luôn có ba chữ số lẻ và không phải phần trăm', () => {
  assert.equal(formatScore(0.6), '0,600');
  assert.equal(formatScore(0), '0,000');
  assert.equal(formatScore(null), 'không có');
});

test('giờ hiện theo UTC, không theo múi giờ của máy', () => {
  assert.equal(formatTime('2026-12-02T20:17:10Z'), '20:17:10');
  assert.equal(formatTime('2026-12-03T02:17:10+07:00'), '19:17:10');
  assert.equal(formatDay('2026-12-02T20:17:10Z'), '02/12/2026');
  assert.equal(formatTime(null), null);
  assert.equal(formatDay('không phải giờ'), null);
});

test('khoảng thời gian', () => {
  assert.equal(formatDuration(255), '4 phút 15 giây');
  assert.equal(formatDuration(120), '2 phút');
  assert.equal(formatDuration(0), '0 giây');
  assert.equal(formatDuration(null), null);
  assert.equal(secondsBetween('2026-12-02T20:16:00Z', '2026-12-02T20:17:10Z'), 70);
  assert.equal(secondsBetween('2026-12-02T20:16:00Z', null), null);
});

test('độ trễ chạm mốc cao nhất của histogram thì ghi "trở lên"', () => {
  assert.equal(formatMetric('edge.duration_p95', 10), 'từ 10 s trở lên');
  assert.equal(formatMetric('edge.duration_p95', 9.99), '10 s');
  assert.equal(formatMetric('edge.duration_p95', 2.2627), '2,3 s');
  assert.equal(formatLatency(0.03999), '40 ms');
  assert.equal(formatLatency(0.00475), '4,75 ms');
});

test('mốc 10 giây chỉ áp cho độ trễ', () => {
  assert.equal(formatMetric('queue.messages_unacked', 10), '10');
  assert.equal(formatMetric('service.log_error_rate', 38.6), '38,6 dòng/giây');
  assert.equal(formatMetric('edge.error_ratio', 0.125), '12,5%');
});

test('thiếu giá trị thì trả null, không trả 0', () => {
  assert.equal(formatMetric('edge.error_ratio', null), null);
  assert.equal(formatMetric('edge.error_ratio', 0), '0%');
});

test('tên lạ được giữ nguyên thay vì đoán', () => {
  assert.equal(metricLabel('service.moi'), 'service.moi');
  assert.equal(mechanismLabel('co_che_moi'), 'co_che_moi');
  assert.equal(mechanismLabel(null), 'chưa xác định');
  assert.equal(qualityLabel('partial'), 'thiếu một phần');
  assert.equal(qualityLabel(null), 'không rõ');
});

test('cơ chế nêu tên thành phần khi nó không phải chính service', () => {
  const ai = { service: 'ai', component: 'ai-llm-provider', mechanism: 'dependency_latency' };
  assert.equal(mechanismSentence(ai), 'ai-llm-provider phản hồi chậm');
  assert.equal(mechanismSentence({ ...ai, component: 'ai' }), 'phản hồi chậm');
  assert.equal(mechanismSentence({ ...ai, component: null }), 'phản hồi chậm');
  assert.equal(mechanismSentence({ ...ai, mechanism: null }), 'chưa xác định');
});

const metric = {
  kind: 'metric',
  stance: 'supports',
  service: 'ai-worker',
  summary: 'edge.duration_p95 tại ai-worker|ai-llm-provider: 10 (z 1e+03)',
  metric: 'edge.duration_p95',
  value: 10,
  baseline: { median: 0.005 },
  labels: { caller_service: 'ai-worker', dependency_identity: 'ai-llm-provider' },
};

test('bằng chứng metric nói rõ mức bình thường và mức đo được', () => {
  assert.equal(evidenceTitle(metric), 'Thời gian phản hồi p95');
  assert.equal(evidencePlace(metric), 'kết nối ai-llm-provider, gọi từ ai-worker');
  assert.deepEqual(evidenceReading(metric), { normal: '5 ms', measured: 'từ 10 s trở lên' });
  assert.deepEqual(evidenceReading({ ...metric, baseline: { median: null } }), {
    normal: null,
    measured: 'từ 10 s trở lên',
  });
});

test('service ngừng gửi số liệu không có số để so', () => {
  const silent = {
    kind: 'metric',
    stance: 'supports',
    service: 'identity',
    summary: 'identity im lặng',
    metric: 'telemetry_silent',
    labels: { service_name: 'identity' },
  };
  assert.equal(evidenceTitle(silent), 'Service ngừng gửi số liệu');
  assert.equal(evidenceReading(silent), null);
  assert.equal(evidencePlace(silent), 'identity');
});

test('bằng chứng trace và log', () => {
  const trace = { kind: 'trace', stance: 'supports', service: 'gateway', summary: 'gốc' };
  assert.equal(
    evidenceTitle({ ...trace, labels: { span_count: 1706, status: 'error', duration_ms: 5003 } }),
    '1.706 span lỗi, lâu nhất 5 s',
  );
  assert.equal(
    evidenceTitle({ ...trace, labels: { span_count: 2, status: 'unset', duration_ms: 33100 } }),
    '2 span chậm, lâu nhất 33,1 s',
  );
  const log = { ...trace, kind: 'log' };
  assert.equal(
    evidenceTitle({
      ...log,
      labels: { record_count: 156, event: 'dependency.failure', error_type: 'timeout' },
    }),
    '156 dòng log dependency.failure, loại lỗi timeout',
  );
  assert.equal(evidenceTitle({ ...log, labels: null }), 'gốc');
});

test('hàng đợi ghi tên hàng đợi và service đọc nó', () => {
  const queue = {
    ...metric,
    labels: { queue: 'ai-worker--run-ai-job-v1', consumer_service: 'ai-worker' },
  };
  assert.equal(evidencePlace(queue), 'hàng đợi ai-worker--run-ai-job-v1 của ai-worker');
});

test('địa chỉ trang phải đủ ba phần', () => {
  assert.deepEqual(parseRoute('#/run/rq4-full/inc-1'), ['run', 'rq4-full', 'inc-1']);
  assert.deepEqual(parseRoute('#/a%2Fb/c/d'), ['a/b', 'c', 'd']);
  for (const hash of ['', '#', '#/', '#/run/rq4-full', '#/run//inc-1', '#/%/b/c', '#/a/b/c/d']) {
    assert.equal(parseRoute(hash), null, hash);
  }
});
