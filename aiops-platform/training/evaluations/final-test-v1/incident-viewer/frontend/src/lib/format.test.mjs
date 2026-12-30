import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

import {
  countBy,
  evidenceModality,
  evidencePlace,
  evidenceReading,
  evidenceTitle,
  formatDay,
  formatDuration,
  formatLatency,
  formatLatencyRange,
  formatMetric,
  formatRatio,
  formatScore,
  formatTime,
  highWithoutEvidence,
  LATENCY_BOUNDS_S,
  latencyBuckets,
  mechanismLabel,
  mechanismSentence,
  median,
  methodLabel,
  metricLabel,
  parseRoute,
  qualityLabel,
  qualityReason,
  routeOf,
  SCORE_PARTS,
  secondsBetween,
  showsLatencyRange,
  signKind,
  symptomSentence,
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

test('p95 hiện theo khoảng histogram, không hiện số nội suy', () => {
  // 9,7 là số nội suy; lời gọi thật bị ngắt ở 5 giây (C6, gateway-identity).
  assert.equal(formatMetric('edge.duration_p95', 9.7), '5–10 s');
  assert.equal(formatMetric('service.latency_p95', 2.2627), '1–2,5 s');
  assert.equal(formatLatencyRange(0.00475), 'không quá 5 ms');
  assert.equal(formatLatencyRange(0.005), 'không quá 5 ms');
  assert.equal(formatLatencyRange(0.0051), '5–10 ms');
  assert.equal(formatLatencyRange(0.7), '500 ms–1 s');
  assert.equal(formatLatencyRange(10), 'từ 10 s trở lên');
});

test('mốc histogram trùng với code của LMS', () => {
  const source = readFileSync(
    new URL(
      '../../../../../../../../lms/packages/observability/src/service-metrics.ts',
      import.meta.url,
    ),
    'utf8',
  );
  const bounds = source.match(/DURATION_BUCKETS_SECONDS = (\[[^\]]+\])/);
  assert.deepEqual(LATENCY_BOUNDS_S, JSON.parse(bounds[1]));
});

test('chỉ giải thích A, T khi chúng đủ lớn để người xem thắc mắc', () => {
  assert.equal(highWithoutEvidence({ A: 1, T: 0 }), true);
  assert.equal(highWithoutEvidence({ A: 0, T: 0.769 }), true);
  assert.equal(highWithoutEvidence({ A: 0.001, T: 0 }), false);
  assert.equal(highWithoutEvidence({ A: null, T: null }), false);
  assert.equal(highWithoutEvidence(null), false);
});

test('thời gian của một span là số đo thật nên hiện thẳng', () => {
  assert.equal(formatLatency(33.1), '33,1 s');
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
  assert.equal(qualityLabel(null), 'không rõ');
});

test('chất lượng dữ liệu: "partial" là có lưu ý, không phải thiếu dữ liệu', () => {
  assert.equal(qualityLabel('pass'), 'đạt');
  assert.equal(qualityLabel('partial'), 'đạt, có lưu ý');
  assert.equal(qualityLabel('fail'), 'không đạt');
  assert.equal(qualityReason('duplicates'), 'có bản ghi trùng');
  assert.equal(qualityReason('telemetry_silent:identity'), 'identity có lúc ngừng gửi số liệu');
  assert.equal(qualityReason('filtered_by_degradation:logs'), 'thí nghiệm đã bỏ log');
  assert.equal(
    qualityReason('filtered_by_degradation:trace_keep'),
    'thí nghiệm đã bỏ một phần trace',
  );
  assert.equal(qualityReason('ly_do_moi'), 'ly_do_moi');
});

test('nhãn cơ chế và phương pháp', () => {
  assert.equal(mechanismLabel('dependency_unavailable'), 'báo lỗi hoặc không phản hồi');
  assert.equal(signKind('dependency_latency'), 'độ trễ tăng');
  assert.equal(signKind('dependency_unavailable'), 'lỗi tăng hoặc mất phản hồi');
  assert.equal(signKind(null), 'chưa xác định');
  assert.equal(methodLabel('base-manual-auto'), 'Mô phỏng kỹ sư tự truy vết');
  assert.equal(methodLabel('phuong-phap-moi'), 'phuong-phap-moi');
  assert.equal(metricLabel('service.error_rate'), 'Tỉ lệ request lỗi');
});

test('năm câu hỏi của điểm đứng đúng ký hiệu', () => {
  const questions = Object.fromEntries(SCORE_PARTS);
  assert.deepEqual(Object.keys(questions), ['A', 'T', 'P', 'E', 'V']);
  assert.match(questions.A, /Bất thường tới đâu/);
  assert.match(questions.T, /sớm/);
  assert.match(questions.P, /service khác.*lan tới/);
  assert.match(questions.E, /kết nối thuộc về/);
  assert.match(questions.V, /ba nguồn/);
});

test('triệu chứng của kết nối nêu cả bên gọi lẫn đầu kia', () => {
  const symptom = {
    service: 'ai-worker',
    signal: 'edge.duration_p95',
    entity: 'ai-worker|ai-llm-provider',
  };
  assert.equal(
    symptomSentence(symptom),
    'Thời gian phản hồi p95: kết nối ai-llm-provider, gọi từ ai-worker',
  );
  assert.equal(
    symptomSentence({ service: 'course', signal: 'service.latency_p95', entity: 'course' }),
    'Thời gian xử lý p95: course',
  );
  assert.equal(
    symptomSentence({ service: 'w', signal: 'queue.messages_ready', entity: 'w|q1' }),
    'Số message đang chờ: hàng đợi q1 của w',
  );
  assert.equal(symptomSentence({ ...symptom, entity: null }), 'Thời gian phản hồi p95: ai-worker');
  assert.equal(symptomSentence(null), null);
});

test('đường lan truyền rỗng thì chỉ còn nghi ngờ số 1, triệu chứng đứng riêng', () => {
  assert.deepEqual(routeOf('identity', [], 'gateway'), { hops: ['identity'], apart: 'gateway' });
  assert.deepEqual(routeOf('ai', ['ai', 'ai-worker'], 'ai-worker'), {
    hops: ['ai', 'ai-worker'],
    apart: null,
  });
  assert.deepEqual(routeOf('media', ['media', 'ai-worker'], 'gateway').apart, 'gateway');
  assert.deepEqual(routeOf('course', [], null), { hops: ['course'], apart: null });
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
  assert.deepEqual(evidenceReading(metric), {
    normal: 'không quá 5 ms',
    measured: 'từ 10 s trở lên',
  });
  assert.deepEqual(evidenceReading({ ...metric, baseline: { median: null } }), {
    normal: null,
    measured: 'từ 10 s trở lên',
  });
});

test('tín hiệu tính từ trace và log được ghi đúng nguồn', () => {
  assert.equal(evidenceModality(metric), 'metrics');
  assert.equal(evidenceModality({ ...metric, metric: 'service.log_error_rate' }), 'logs');
  assert.equal(evidenceModality({ ...metric, metric: 'service.trace_error_rate' }), 'traces');
  assert.equal(evidenceModality({ ...metric, kind: 'trace' }), 'traces');
  assert.equal(showsLatencyRange(metric), true);
  assert.equal(showsLatencyRange({ ...metric, metric: 'edge.error_ratio' }), false);
  assert.equal(showsLatencyRange({ ...metric, kind: 'trace' }), false);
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

test('khoảng độ trễ trên thang trùng với khoảng ghi bằng chữ', () => {
  const item = { kind: 'metric', stance: 'supports', service: 'media', summary: '' };
  const latency = {
    ...item,
    metric: 'edge.duration_p95',
    value: 2.275,
    baseline: { median: 0.02 },
  };
  assert.equal(LATENCY_BOUNDS_S[latencyBuckets(latency).measured], 2.5);
  assert.equal(LATENCY_BOUNDS_S[latencyBuckets(latency).normal], 0.025);
  assert.equal(latencyBuckets({ ...latency, value: 10 }).measured, LATENCY_BOUNDS_S.length);
  assert.equal(latencyBuckets({ ...latency, baseline: null }), null);
  assert.equal(latencyBuckets({ ...latency, metric: 'edge.error_ratio' }), null);
});

test('số lần vượt ngưỡng, có một chữ số lẻ khi dưới 10', () => {
  assert.equal(formatRatio(1.14), 'điểm bất thường gấp 1,1 lần ngưỡng');
  assert.equal(formatRatio(41.02), 'điểm bất thường gấp 41 lần ngưỡng');
  assert.equal(formatRatio(null), 'điểm bất thường vượt ngưỡng');
});

test('đếm và trung vị cho phần tóm tắt', () => {
  assert.deepEqual(countBy(['media', 'ai', null, 'ai', 'course']), [
    ['ai', 2],
    ['course', 1],
    ['media', 1],
  ]);
  assert.equal(median([70, 115, 70]), 70);
  assert.equal(median([70, 115]), 92.5);
  assert.equal(median([]), null);
});
