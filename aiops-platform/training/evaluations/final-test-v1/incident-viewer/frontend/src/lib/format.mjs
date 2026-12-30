// Đổi giá trị trong file kết quả thành chữ trên trang. Không import React: CI chạy test của file này
// mà không cài gói npm.

/** Mốc cao nhất histogram độ trễ đo được (giây): số thật có thể lớn hơn. */
export const LATENCY_CEILING_S = 10;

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

/** @typedef {'latency' | 'ratio' | 'rate' | 'count'} Unit */

/** Tên và đơn vị theo `aiops_training/features/pipeline.py`.
 * @type {Record<string, { label: string, unit: Unit }>} */
const METRICS = {
  'service.error_rate': { label: 'Tỉ lệ request lỗi', unit: 'ratio' },
  'service.latency_p95': { label: 'Thời gian xử lý p95', unit: 'latency' },
  'service.downstream_latency_p95': { label: 'Thời gian chờ service khác p95', unit: 'latency' },
  'service.trace_error_rate': { label: 'Tỉ lệ span lỗi', unit: 'ratio' },
  'service.log_error_rate': { label: 'Số dòng log lỗi', unit: 'rate' },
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
      return value >= LATENCY_CEILING_S
        ? `từ ${LATENCY_CEILING_S} s trở lên`
        : formatLatency(value);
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

/** Cơ chế kèm thành phần gây ra nó, khi thành phần đó không phải chính service.
 * @param {{ service: string, component: string | null, mechanism: string | null }} candidate */
export function mechanismSentence({ service, component, mechanism }) {
  const label = mechanismLabel(mechanism);
  return mechanism && component && component !== service ? `${component} ${label}` : label;
}

/** @param {string | null | undefined} status */
export function qualityLabel(status) {
  if (!status) return 'không rõ';
  return { pass: 'đủ', partial: 'thiếu một phần', fail: 'không đạt' }[status] ?? status;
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
  ['V', 'Bao nhiêu nguồn (metric, trace, log) cùng xác nhận'],
]);

/** @typedef {{
 *   kind: string, stance: string, service: string, summary: string,
 *   metric?: string | null, value?: number | null,
 *   baseline?: { median?: number | null } | null,
 *   labels?: Record<string, any> | null,
 *   first_observed_at?: string | null, statistical_score?: number | null,
 *   trace_id?: string | null, span_id?: string | null,
 * }} EvidenceItem */

/** Nơi đo được bằng chứng. @param {EvidenceItem} item */
export function evidencePlace(item) {
  const labels = item.labels ?? {};
  if (labels.queue)
    return `hàng đợi ${labels.queue} của ${labels.consumer_service ?? item.service}`;
  if (labels.dependency_identity) {
    return `kết nối ${labels.dependency_identity}, gọi từ ${labels.caller_service ?? item.service}`;
  }
  return labels.service_name ?? item.service;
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
