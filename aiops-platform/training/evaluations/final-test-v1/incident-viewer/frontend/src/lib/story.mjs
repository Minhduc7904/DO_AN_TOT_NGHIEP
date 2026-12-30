// Câu chữ dựng từ kết quả của engine, và lý do phải giải thích khi điểm trông trái với bằng chứng. Không
// import React: CI chạy test của file này mà không cài gói npm.

import { isCallTo } from './focus.mjs';
import {
  evidencePlace,
  evidenceReading,
  evidenceTitle,
  formatDuration,
  keepUnits,
  secondsBetween,
} from './format.mjs';

/** @typedef {import('./timeline.mjs').Cell} Cell */
/** @typedef {import('./timeline.mjs').Window} Window */

/** Tín hiệu đo ở phía gọi, nói về nơi được gọi chứ không về chính service.
 * @param {string | null} signal */
const isCallSignal = (signal) =>
  signal === 'service.downstream_latency_p95' || Boolean(signal?.startsWith('edge.'));

/** Vì sao một service không có bằng chứng mà vẫn có điểm. `calls`: điểm đến từ lời gọi của nó sang nơi
 * khác, bằng chứng được ghi cho service sở hữu đầu kia. `relative`: nó không vượt ngưỡng, nhưng A so các
 * service với nhau nên vẫn cao. Dưới 0,05 thì phần đóng góp quá nhỏ để ai thắc mắc.
 * @param {Partial<Record<string, number | null>> | null} components
 * @param {Cell[]} cells các ô trong đoạn engine dùng để chấm điểm */
export function unsupportedReason(components, cells) {
  if (Math.max(components?.A ?? 0, components?.T ?? 0) < 0.05 || cells.length === 0) return null;
  const abnormal = cells.filter((cell) => cell.state === 'abnormal' || cell.state === 'silent');
  if (abnormal.some((cell) => isCallSignal(cell.signal))) return 'calls';
  return abnormal.length === 0 && (components?.T ?? 0) < 0.05 ? 'relative' : null;
}

/** Có bằng chứng mà phần V vẫn bằng 0: engine trừ đi số span chậm vẫn gặp lúc bình thường, nên vài span
 * lẻ không cộng điểm.
 * @param {Partial<Record<string, number | null>> | null} components
 * @param {import('./format.mjs').EvidenceItem[]} supports */
export function onlyUsualTraces(components, supports) {
  return (
    supports.length > 0 &&
    supports.every((item) => item.kind === 'trace') &&
    components?.V != null &&
    components.V < 0.0005
  );
}

/** Bất thường ở gateway chỉ đo được trên lời gọi của nó: engine tính hết cho service được gọi, nên
 * gateway không thể là một chặng của đường lan.
 * @param {Cell[]} cells ô của gateway trong đoạn engine dùng */
export function countedElsewhere(cells) {
  const abnormal = cells.filter((cell) => cell.state === 'abnormal' || cell.state === 'silent');
  return abnormal.length > 0 && abnormal.every((cell) => cell.signal?.startsWith('edge.'));
}

/** Ô của một service trong đoạn engine dùng để chấm điểm.
 * @param {{ windows: Window[], rows: { service: string, cells: Cell[] }[] } | null} timeline
 * @param {string | null} service */
export function usedCells(timeline, service) {
  const row = timeline?.rows.find((item) => item.service === service);
  return row?.cells.filter((_, index) => timeline?.windows[index].used) ?? [];
}

/** Các service gọi tới thành phần bị nghi, khi chính service bị nghi không gọi nó. Lúc đó số liệu bất
 * thường nằm ở bên gọi, phải nói rõ vì sao engine vẫn nghi service sở hữu.
 * @param {{ source: string, target: string }[]} edges
 * @param {{ service: string, component: string | null } | null} top1 */
export function callersInstead(edges, top1) {
  if (!top1?.component || top1.component === top1.service) return [];
  const callers = new Set(
    edges.filter((edge) => edge.target === top1.component).map((edge) => edge.source),
  );
  return callers.has(top1.service) ? [] : [...callers];
}

/** Gom các phương pháp theo service chúng nghi ngờ; nhóm trùng với engine đứng đầu, rồi nhóm đông.
 * @param {[string, string | null][]} methods @param {string | null} suspect
 * @returns {{ service: string | null, methods: string[] }[]} */
export function groupMethods(methods, suspect) {
  /** @type {Map<string | null, string[]>} */
  const groups = new Map();
  for (const [method, service] of methods) {
    groups.set(service, [...(groups.get(service) ?? []), method]);
  }
  return [...groups]
    .map(([service, names]) => ({ service, methods: names }))
    .sort(
      (a, b) =>
        Number(b.service === suspect) - Number(a.service === suspect) ||
        b.methods.length - a.methods.length,
    );
}

/** Bằng chứng về đúng thành phần nêu ở kết luận đứng trước, trong đó số đo so được với lúc bình thường
 * đứng trước số span. Service ngừng gửi số liệu thì điều đó luôn đứng đầu. Còn lại giữ thứ tự của engine.
 * @template {import('./format.mjs').EvidenceItem} T
 * @param {T[]} supports @param {string | null | undefined} component @returns {T[]} */
export function proofFirst(supports, component) {
  const place = (/** @type {T} */ item) => {
    if (item.metric === 'telemetry_silent') return 0;
    if (!component || !isCallTo(item, component)) return 3;
    return evidenceReading(item)?.normal ? 1 : 2;
  };
  return [...supports].sort((a, b) => place(a) - place(b));
}

/** Một câu nêu số đo của bằng chứng đầu tiên, đứng ngay dưới kết luận. Trả về các đoạn xen kẽ: đoạn ở vị
 * trí lẻ là số lúc sự cố, cần làm nổi.
 * @param {import('./format.mjs').EvidenceItem[]} supports @returns {string[] | null} */
export function headline(supports) {
  const item = supports[0];
  if (!item) return null;
  if (item.metric === 'telemetry_silent') {
    // Im lặng là dấu hiệu mạnh nhất nhưng không kèm con số, nên nêu thêm bằng chứng kế tiếp.
    const silent = `${evidencePlace(item)} ngừng gửi số liệu.`;
    const [next, ...rest] = headline(supports.slice(1)) ?? [];
    return next === undefined ? [silent] : [`${silent} ${next}`, ...rest];
  }
  const title = evidenceTitle(item);
  const where = `${item.labels?.dependency_identity ? 'khi' : 'ở'} ${evidencePlace(item)}`;
  const reading = evidenceReading(item);
  if (!reading) return ['', keepUnits(title), ` ${where}.`];
  const parts =
    reading.normal === null
      ? [`${title} ${where}: `, reading.measured, ' lúc sự cố.']
      : [`${title} ${where}: bình thường ${reading.normal}, lúc sự cố `, reading.measured, '.'];
  return parts.map(keepUnits);
}

/** Sự cố kéo dài bao lâu. Lúc bắt đầu có thể không ước lượng được, và dữ liệu có thể dừng trước khi hết.
 * @param {{ estimated_start_time: string | null, detected_at: string, resolved_at: string | null }} incident */
export function lifespan({ estimated_start_time: start, detected_at: detected, resolved_at: end }) {
  const lasted = formatDuration(secondsBetween(start ?? detected, end));
  if (lasted === null) return 'Tới hết dữ liệu, sự cố vẫn chưa hết.';
  return `Từ lúc ${start ? 'bắt đầu' : 'phát hiện'} tới lúc xác nhận hết: ${lasted}.`;
}

/** Hàng đáng xem của bảng màu: service bị nghi, service đang chọn và service có ô vượt ngưỡng.
 * @template {{ service: string, cells: Cell[] }} T
 * @param {T[]} rows @param {(string | null)[]} always */
export function notableRows(rows, always) {
  return rows.filter(
    ({ service, cells }) =>
      always.includes(service) ||
      cells.some((cell) => cell.state === 'abnormal' || cell.state === 'silent'),
  );
}
