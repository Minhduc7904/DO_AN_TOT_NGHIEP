// Sơ đồ rút gọn: chỉ service bị nghi, thành phần bị nghi và những service dính tới sự cố. Không import
// React: CI chạy test của file này mà không cài gói npm.

import { evidenceReading, formatLatency, metricLabel } from './format.mjs';
import { styleOf } from './topology.mjs';

/** @typedef {import('./topology.mjs').Edge} Edge */
/** @typedef {import('./format.mjs').EvidenceItem} EvidenceItem */
/** Chữ ghi trên một mũi tên: `usual` là mức để so, `now` là số lúc sự cố.
 * @typedef {{ usual: string, now: string | null }} Label */
/** @typedef {{ from: string, to: string, style: string, label: Label | null }} Call */

/** Chỗ trên mũi tên hẹp nên dùng dấu thay cho chữ. @param {string} range */
const short = (range) =>
  range.replace('không quá ', '≤\u00a0').replace(/^từ (.*) trở lên$/, '≥\u00a0$1');

/** Bằng chứng này có đo lời gọi tới `target` không. Engine ghi đích bằng tên của nó (`media-minio`) hoặc
 * kèm tên bên gọi (`gateway-media`).
 * @param {EvidenceItem} item @param {string} target */
export const isCallTo = ({ service, labels }, target) =>
  [target, `${labels?.caller_service ?? service}-${target}`].includes(
    labels?.dependency_identity ?? '',
  );

/** Số đo của một lời gọi, lấy từ bằng chứng của engine. Có metric so được với lúc bình thường thì dùng
 * metric; không thì dùng số span trong trace.
 * @param {EvidenceItem[]} evidence @param {string} caller @param {string} target
 * @returns {Label | null} */
export function measureOf(evidence, caller, target) {
  const own = evidence.filter(
    (item) =>
      item.stance === 'supports' &&
      (item.labels?.caller_service ?? item.service) === caller &&
      isCallTo(item, target),
  );
  for (const item of own) {
    const reading = evidenceReading(item);
    if (!reading?.normal) continue;
    return item.metric === 'edge.duration_p95'
      ? { usual: `thường ${short(reading.normal)}`, now: short(reading.measured) }
      : {
          usual: metricLabel(item.metric) ?? '',
          now: `${reading.normal} thành ${reading.measured}`,
        };
  }
  const trace = own.find(
    (item) => item.kind === 'trace' && item.labels?.span_count != null,
  )?.labels;
  if (!trace) return null;
  return {
    usual: `${trace.span_count} span ${trace.status === 'error' ? 'lỗi' : 'chậm'}`,
    now: trace.duration_ms == null ? null : `tới ${formatLatency(trace.duration_ms / 1000)}`,
  };
}

/** Lời gọi giữa hai bên. Gọi nhau cả hai chiều thì lấy lời gọi trực tiếp, vì bên gọi phải chờ nó; đủ cả
 * hai chiều nằm ở sơ đồ đầy đủ.
 * @param {Edge[]} edges @param {EvidenceItem[]} evidence @param {string} a @param {string} b
 * @returns {Call | null} */
function callBetween(edges, evidence, a, b) {
  const style = (/** @type {string} */ from, /** @type {string} */ to) => {
    const types = edges.filter((e) => e.source === from && e.target === to).map((e) => e.type);
    return types.length > 0 ? styleOf(new Set(types)) : null;
  };
  const [there, back] = [style(a, b), style(b, a)];
  const inward = back !== null && (back !== 'async' || there === null);
  const [from, to, kind] = inward ? [b, a, back] : [a, b, there];
  return kind === null ? null : { from, to, style: kind, label: measureOf(evidence, from, to) };
}

/** Mọi thứ cần vẽ; null khi service bị nghi không có trong đồ thị.
 * @param {{ nodes: { id: string, kind: string }[], edges: Edge[] }} graph
 * @param {{ service: string, component: string | null, propagation_path: string[] }} top1
 * @param {string[]} involved service có triệu chứng hoặc bất thường trong đoạn engine dùng
 * @param {EvidenceItem[]} evidence */
export function focusOf({ nodes, edges }, top1, involved, evidence) {
  const suspect = top1.service;
  if (!nodes.some((node) => node.id === suspect)) return null;
  const component = nodes.some((node) => node.id === top1.component && node.kind !== 'service')
    ? /** @type {string} */ (top1.component)
    : null;
  const own = component === null ? null : callBetween(edges, evidence, suspect, component);

  const path = top1.propagation_path;
  const others = [...new Set([...path, ...involved])].filter((service) => service !== suspect);
  // Service khác gọi thẳng thành phần bị nghi: vẽ khi đó là chỗ duy nhất đo được, hoặc khi có số đo.
  const direct = !component
    ? []
    : others.flatMap((service) => {
        const call = callBetween(edges, evidence, service, component);
        return call?.from === service && (!own || call.label) ? [call] : [];
      });
  const callsComponent = (/** @type {string} */ service) =>
    direct.some((call) => call.from === service);
  // Nét đi vòng dưới service bị nghi xuất phát từ hàng cuối, nên bên gọi phải nằm ở đó.
  others.sort((a, b) => Number(callsComponent(a)) - Number(callsComponent(b)));

  return {
    suspect,
    component,
    /** null khi service bị nghi sở hữu thành phần này mà không tự gọi nó. */
    own,
    direct,
    others: others.map((service) => ({
      service,
      call: callBetween(edges, evidence, suspect, service),
      /** Chặng ngay trước nó trên đường lan; null khi nó không nằm trên đường lan. */
      spreadFrom: path.indexOf(service) > 0 ? path[path.indexOf(service) - 1] : null,
    })),
  };
}
