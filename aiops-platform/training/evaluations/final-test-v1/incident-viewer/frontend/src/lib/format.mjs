// Đổi giá trị trong file kết quả thành chữ trên trang. Không import React: CI chạy test của file này
// mà không cài gói npm.

/** Các mốc histogram độ trễ, giây (`DURATION_BUCKETS_SECONDS` của `lms/packages/observability`). */
export const LATENCY_BOUNDS_S = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10];

/** @param {number} value @param {number} digits */
function decimal(value, digits) {
  return new Intl.NumberFormat('vi-VN', { maximumFractionDigits: digits }).format(value);
}

/** Điểm xếp hạng, luôn ba chữ số lẻ. Không phải xác suất nên không đổi ra phần trăm.
 * @param {number | null | undefined} value */
export function formatScore(value) {
  if (value == null) return 'không có';
  return new Intl.NumberFormat('vi-VN', {
    minimumFractionDigits: 3,
    maximumFractionDigits: 3,
  }).format(value);
}

/** Số lần gọi đếm từ metric có thể lẻ một chút vì tính theo tốc độ. @param {number} value */
export function formatCount(value) {
  return decimal(value, 0);
}

/** Điểm bất thường so với ngưỡng. @param {number | null} ratio */
export function formatRatio(ratio) {
  return ratio == null
    ? 'điểm bất thường vượt ngưỡng'
    : `điểm bất thường gấp ${decimal(ratio, ratio < 10 ? 1 : 0)} lần ngưỡng`;
}

/** @param {string | null | undefined} iso */
function parts(iso) {
  if (!iso) return null;
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return null;
  const [day, time] = date.toISOString().split('T');
  return { day: day.split('-').reverse().join('/'), time: time.slice(0, 8) };
}

/** Giờ UTC, để khớp với log và báo cáo. @param {string | null | undefined} iso */
export function formatTime(iso) {
  return parts(iso)?.time ?? null;
}

/** @param {string | null | undefined} iso */
export function formatDay(iso) {
  return parts(iso)?.day ?? null;
}

/** @param {number | null | undefined} seconds */
export function formatDuration(seconds) {
  if (seconds == null) return null;
  const total = Math.round(seconds);
  const minutes = Math.floor(total / 60);
  const rest = total % 60;
  if (minutes === 0) return `${rest} giây`;
  return rest === 0 ? `${minutes} phút` : `${minutes} phút ${rest} giây`;
}

/** Số giây từ mốc này tới mốc kia; null khi thiếu một mốc.
 * @param {string | null | undefined} from @param {string | null | undefined} to */
export function secondsBetween(from, to) {
  if (!from || !to) return null;
  const seconds = (Date.parse(to) - Date.parse(from)) / 1000;
  return Number.isNaN(seconds) ? null : seconds;
}

/** @param {number} seconds */
export function formatLatency(seconds) {
  if (seconds >= 1) return `${decimal(seconds, 1)} s`;
  const ms = seconds * 1000;
  return `${decimal(ms, ms < 10 ? 2 : 0)} ms`;
}

/** Khoảng của histogram chứa độ trễ này: 0 là khoảng đầu, `LATENCY_BOUNDS_S.length` là từ mốc cuối
 * trở lên. @param {number} seconds */
export function latencyBucket(seconds) {
  const top = LATENCY_BOUNDS_S.length - 1;
  if (seconds >= LATENCY_BOUNDS_S[top]) return top + 1;
  return LATENCY_BOUNDS_S.findIndex((bound) => seconds <= bound);
}

/** Độ trễ p95 theo khoảng. Hệ thống chỉ đếm số lời gọi rơi vào từng khoảng; con số trong file là
 * nội suy trong khoảng đó, có khi gần gấp đôi thời gian thật, nên không hiện như số đo được.
 * @param {number} seconds */
export function formatLatencyRange(seconds) {
  const top = LATENCY_BOUNDS_S.length - 1;
  const index = latencyBucket(seconds);
  if (index > top) return `từ ${formatLatency(LATENCY_BOUNDS_S[top])} trở lên`;
  const upper = formatLatency(LATENCY_BOUNDS_S[index]);
  if (index === 0) return `không quá ${upper}`;
  const lower = formatLatency(LATENCY_BOUNDS_S[index - 1]);
  const [lowerValue, lowerUnit] = lower.split(' ');
  return upper.endsWith(` ${lowerUnit}`) ? `${lowerValue}–${upper}` : `${lower}–${upper}`;
}

/** @typedef {'latency' | 'ratio' | 'rate' | 'count'} Unit */

/** Tên, đơn vị và nguồn đo, theo `features/pipeline.py` và `anomaly/signals.py`.
 * @type {Record<string, { label: string, unit: Unit, modality?: string }>} */
const METRICS = {
  'service.error_rate': { label: 'Tỉ lệ request lỗi', unit: 'ratio' },
  'service.latency_p95': { label: 'Thời gian xử lý p95', unit: 'latency' },
  'service.downstream_latency_p95': {
    label: 'Thời gian chờ các lời gọi ra ngoài p95',
    unit: 'latency',
  },
  'service.trace_error_rate': { label: 'Tỉ lệ span lỗi', unit: 'ratio', modality: 'traces' },
  'service.log_error_rate': { label: 'Số dòng log lỗi', unit: 'rate', modality: 'logs' },
  'edge.error_ratio': { label: 'Tỉ lệ lời gọi lỗi', unit: 'ratio' },
  'edge.timeout_ratio': { label: 'Tỉ lệ lời gọi quá hạn', unit: 'ratio' },
  'edge.duration_p95': { label: 'Thời gian phản hồi p95', unit: 'latency' },
  'queue.messages_ready': { label: 'Số message đang chờ', unit: 'count' },
  'queue.messages_unacked': { label: 'Số message đang xử lý', unit: 'count' },
  'queue.consumers': { label: 'Số consumer', unit: 'count' },
  telemetry_silent: { label: 'Service ngừng gửi số liệu', unit: 'count' },
};

/** Tín hiệu lạ thì giữ nguyên tên gốc. @param {string | null | undefined} metric */
export function metricLabel(metric) {
  if (!metric) return null;
  return METRICS[metric]?.label ?? metric;
}

/** @param {string} metric @param {number | null | undefined} value */
export function formatMetric(metric, value) {
  if (value == null) return null;
  switch (METRICS[metric]?.unit) {
    case 'latency':
      return formatLatencyRange(value);
    case 'ratio':
      return `${decimal(value * 100, 1)}%`;
    case 'rate':
      return `${decimal(value, 2)} dòng/giây`;
    default:
      return decimal(value, 2);
  }
}

/** Nghĩa theo `_SIGNAL_MECHANISM` của engine: `dependency_unavailable` gồm cả tỉ lệ lỗi tăng lẫn im
 * lặng hẳn, nên không ghi mỗi "không phản hồi".
 * @type {Record<string, string>} */
const MECHANISMS = {
  dependency_latency: 'phản hồi chậm',
  dependency_unavailable: 'báo lỗi hoặc không phản hồi',
  queue_backlog: 'message dồn trong hàng đợi',
};

/** @param {string | null | undefined} mechanism */
export function mechanismLabel(mechanism) {
  if (!mechanism) return 'chưa xác định';
  return MECHANISMS[mechanism] ?? mechanism;
}

/** Loại dấu hiệu cho danh sách. Danh sách không có tên thành phần nên không được viết như thể chính
 * service chậm hay lỗi. @param {string | null | undefined} mechanism */
export function signKind(mechanism) {
  if (!mechanism) return 'chưa xác định';
  return (
    {
      dependency_latency: 'độ trễ tăng',
      dependency_unavailable: 'lỗi tăng hoặc mất phản hồi',
      queue_backlog: 'message dồn trong hàng đợi',
    }[mechanism] ?? mechanism
  );
}

/** Cơ chế kèm thành phần gây ra nó, khi thành phần đó không phải chính service.
 * @param {{ service: string, component: string | null, mechanism: string | null }} candidate */
export function mechanismSentence({ service, component, mechanism }) {
  const label = mechanismLabel(mechanism);
  return mechanism && component && component !== service ? `${component} ${label}` : label;
}

/** `partial` nghĩa là báo cáo chất lượng có ít nhất một lý do cần lưu ý; lý do đó có thể là thiếu dữ liệu
 * hoặc không.
 * @param {string | null | undefined} status */
export function qualityLabel(status) {
  if (!status) return 'không rõ';
  return { pass: 'đạt', partial: 'đạt, có lưu ý', fail: 'không đạt' }[status] ?? status;
}

/** Lý do lạ thì giữ nguyên mã gốc. @param {string} reason */
export function qualityReason(reason) {
  if (reason === 'duplicates') return 'có bản ghi trùng';
  const [code, detail] = reason.split(':');
  if (code === 'telemetry_silent' && detail) return `${detail} có lúc ngừng gửi số liệu`;
  if (code === 'filtered_by_degradation' && detail) {
    const removed =
      { log_trace_context: 'mã trace trong log', trace_keep: 'một phần trace' }[detail] ??
      modalityLabel(detail);
    return `thí nghiệm đã bỏ ${removed}`;
  }
  return reason;
}

/** @param {string} modality */
export function modalityLabel(modality) {
  return { metrics: 'metric', traces: 'trace', logs: 'log' }[modality] ?? modality;
}

/** @type {Record<string, string>} */
const METHODS = {
  'base-manual-auto': 'Mô phỏng kỹ sư tự truy vết',
  'static-threshold': 'Ngưỡng tĩnh',
  'max-anomaly': 'Bất thường lớn nhất',
  'earliest-anomaly': 'Bất thường sớm nhất',
  'graph-aware-simple': 'Đồ thị đơn giản',
  simplerca: 'SimpleRCA',
  baro: 'BARO',
};

/** @param {string} method */
export function methodLabel(method) {
  return METHODS[method] ?? method;
}

/** Năm thành phần của điểm; trọng số đọc từ file kết quả, không gõ tay ở đây. */
export const SCORE_PARTS = /** @type {const} */ ([
  ['A', 'Bất thường tới đâu, so với service bất thường nhất'],
  ['T', 'Có dấu hiệu sớm không'],
  ['P', 'Triệu chứng ở các service khác có nằm đúng phía lỗi sẽ lan tới không'],
  ['E', 'Các kết nối thuộc về service này có hỏng không'],
  ['V', 'Bằng chứng từ ba nguồn metric, trace, log mạnh tới đâu'],
]);

/** @typedef {{
 *   kind: string, stance: string, service: string, summary: string,
 *   metric?: string | null, value?: number | null,
 *   baseline?: { median?: number | null } | null,
 *   labels?: Record<string, any> | null,
 *   first_observed_at?: string | null, statistical_score?: number | null,
 *   trace_id?: string | null, span_id?: string | null,
 * }} EvidenceItem */

/** @param {string} dependency @param {string} caller */
const connection = (dependency, caller) => `kết nối ${dependency}, gọi từ ${caller}`;
/** @param {string} queue @param {string} consumer */
const queueOf = (queue, consumer) => `hàng đợi ${queue} của ${consumer}`;

/** Nơi đo được bằng chứng. @param {EvidenceItem} item */
export function evidencePlace(item) {
  const labels = item.labels ?? {};
  if (labels.queue) return queueOf(labels.queue, labels.consumer_service ?? item.service);
  if (labels.dependency_identity) {
    return connection(labels.dependency_identity, labels.caller_service ?? item.service);
  }
  return labels.service_name ?? item.service;
}

/** Triệu chứng đầu tiên, nêu đủ hai đầu khi tín hiệu là của một kết nối: `service` chỉ là bên gọi,
 * bên chậm hoặc lỗi nằm ở đầu kia. `entity` có dạng `bên gọi|kết nối` hoặc `consumer|hàng đợi`.
 * @param {{ signal: string | null, entity: string | null, service: string | null } | null} symptom */
export function symptomSentence(symptom) {
  const label = metricLabel(symptom?.signal);
  if (!symptom || !label) return null;
  const [owner, target] = (symptom.entity ?? '').split('|');
  if (target && symptom.signal?.startsWith('edge.'))
    return `${label}: ${connection(target, owner)}`;
  if (target && symptom.signal?.startsWith('queue.')) return `${label}: ${queueOf(target, owner)}`;
  return `${label}: ${owner || symptom.service || 'không rõ service'}`;
}

/** Hai khoảng độ trễ để vẽ lên thang; null khi bằng chứng không phải độ trễ hoặc thiếu mức bình thường.
 * @param {EvidenceItem} item */
export function latencyBuckets(item) {
  const normal = item.baseline?.median;
  if (!showsLatencyRange(item) || item.value == null || normal == null) return null;
  return { normal: latencyBucket(normal), measured: latencyBucket(item.value) };
}

/** Nguồn thật của bằng chứng: file ghi `metric` cho cả tín hiệu tính từ trace và log.
 * @param {EvidenceItem} item @returns {string} */
export function evidenceModality(item) {
  if (item.kind === 'metric') return METRICS[item.metric ?? '']?.modality ?? 'metrics';
  return { trace: 'traces', log: 'logs' }[item.kind] ?? item.kind;
}

/** Bằng chứng có hiện thời gian p95 theo khoảng không. @param {EvidenceItem} item */
export function showsLatencyRange(item) {
  return (
    item.kind === 'metric' && item.value != null && METRICS[item.metric ?? '']?.unit === 'latency'
  );
}

/** Một câu cho mỗi bằng chứng, dựng từ số gốc thay vì câu `summary` kiểu "10 (z 1e+03)".
 * @param {EvidenceItem} item */
export function evidenceTitle(item) {
  const labels = item.labels ?? {};
  if (item.kind === 'metric') return metricLabel(item.metric) ?? item.summary;
  if (item.kind === 'trace' && labels.span_count != null) {
    const count = decimal(labels.span_count, 0);
    const slowest =
      labels.duration_ms == null ? '' : `, lâu nhất ${formatLatency(labels.duration_ms / 1000)}`;
    return `${count} span ${labels.status === 'error' ? 'lỗi' : 'chậm'}${slowest}`;
  }
  if (item.kind === 'log' && labels.record_count != null) {
    const reason = labels.error_type ? `, loại lỗi ${labels.error_type}` : '';
    return `${decimal(labels.record_count, 0)} dòng log ${labels.event ?? 'lỗi'}${reason}`;
  }
  return item.summary;
}

/** `measured` là null khi tín hiệu không có giá trị (service ngừng gửi số liệu).
 * @param {EvidenceItem} item */
export function evidenceReading(item) {
  if (item.kind !== 'metric' || !item.metric) return null;
  const measured = formatMetric(item.metric, item.value);
  if (measured === null) return null;
  return { normal: formatMetric(item.metric, item.baseline?.median), measured };
}

/** Có cần giải thích vì sao A hoặc T cao dù service không có bằng chứng ủng hộ không. Dưới 0,05 thì
 * đóng góp vào điểm quá nhỏ để ai thắc mắc.
 * @param {Partial<Record<string, number | null>> | null} components */
export function highWithoutEvidence(components) {
  return Math.max(components?.A ?? 0, components?.T ?? 0) >= 0.05;
}

/** Các ô của đường lan truyền. `apart` là nơi có triệu chứng đầu tiên khi nó không nằm trên đường.
 * @param {string} suspect @param {string[]} path @param {string | null} symptom */
export function routeOf(suspect, path, symptom) {
  const hops = path.length > 0 ? path : [suspect];
  return { hops, apart: symptom !== null && !hops.includes(symptom) ? symptom : null };
}

/** Đếm số lần mỗi giá trị xuất hiện, nhiều nhất đứng trước. @param {(string | null | undefined)[]} values
 * @returns {[string, number][]} */
export function countBy(values) {
  /** @type {Map<string, number>} */
  const counts = new Map();
  for (const value of values) if (value) counts.set(value, (counts.get(value) ?? 0) + 1);
  return [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}

/** @param {number[]} values */
export function median(values) {
  if (values.length === 0) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 1 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
}

/** Khóa incident trong địa chỉ trang: `#/<run_id>/<analysis_id>/<incident_id>`.
 * @param {string} hash @returns {[string, string, string] | null} */
export function parseRoute(hash) {
  const pieces = hash.replace(/^#\/?/, '').split('/');
  if (pieces.length !== 3 || pieces.some((piece) => piece === '')) return null;
  try {
    const [run, analysis, incident] = pieces.map(decodeURIComponent);
    return [run, analysis, incident];
  } catch {
    return null; // Địa chỉ gõ tay có dấu % sai: coi như không có, về danh sách.
  }
}
