// Rút gọn một sự cố thành phần tóm tắt: service nào đáng nhìn, lúc nào, vì bằng chứng nào. Không import
// React: CI chạy test của file này mà không cài gói npm.

import { evidenceModality } from './format.mjs';
import { insideIncident, timeScale } from './timeline.mjs';

/** @typedef {import('./timeline.mjs').Cell} Cell */
/** @typedef {import('./timeline.mjs').Window} Window */

/** Các đoạn bất thường liền nhau của một service, vị trí tính bằng phần trăm chiều ngang. `outside` là
 * đoạn không thuộc sự cố này.
 * @param {Window[]} windows @param {Cell[]} cells
 * @param {Parameters<typeof insideIncident>[1]} incident */
export function segmentsOf(windows, cells, incident) {
  const { x, cellWidth } = timeScale(windows, 100);
  /** @type {{ state: 'abnormal' | 'silent', outside: boolean, left: number, right: number, from: number, to: number }[]} */
  const segments = [];
  let previous = -2;
  cells.forEach((cell, index) => {
    if (cell.state !== 'abnormal' && cell.state !== 'silent') return;
    const last = segments.at(-1);
    const right = x(windows[index].end);
    const outside = !insideIncident(windows[index], incident);
    if (last && previous === index - 1 && last.state === cell.state && last.outside === outside) {
      last.right = right;
      last.to = index;
    } else {
      segments.push({
        state: cell.state,
        outside,
        left: right - cellWidth,
        right,
        from: index,
        to: index,
      });
    }
    previous = index;
  });
  return segments;
}

/** Hàng của phần tóm tắt: service bị nghi, rồi đường lan, rồi các service có bất thường theo thứ tự
 * xuất hiện. Service không liên quan thì bỏ, xem ở phần dòng thời gian.
 * @template {{ service: string, cells: Cell[] }} T
 * @param {T[]} rows @param {{ suspect: string | null, path: string[], symptoms: string[] }} focus */
export function involvedRows(rows, { suspect, path, symptoms }) {
  const first = (/** @type {T} */ row) =>
    row.cells.findIndex((cell) => cell.state === 'abnormal' || cell.state === 'silent');
  const named = [...new Set([...(suspect ? [suspect] : []), ...path])];
  const order = (/** @type {T} */ row) => {
    const index = named.indexOf(row.service);
    if (index >= 0) return index;
    return named.length + (first(row) === -1 ? row.cells.length : first(row));
  };
  return rows
    .filter(
      (row) => named.includes(row.service) || symptoms.includes(row.service) || first(row) >= 0,
    )
    .sort((a, b) => order(a) - order(b));
}

/** Chỗ của nhãn "xác nhận hết": bên rộng hơn của vạch để không tràn mép; sự cố quá ngắn thì xuống dòng riêng
 * (`below`) để không đè nhãn "phát hiện".
 * @param {number} detected @param {number} resolved vị trí tính bằng phần trăm */
export function resolvedLabel(detected, resolved) {
  if (resolved - detected < 22) return 'below';
  return resolved - detected > 2 * (100 - resolved) ? 'left' : 'right';
}

/** Mỗi nguồn metric, trace, log lấy một bằng chứng: ưu tiên bằng chứng về chính thành phần bị nghi, vì
 * tiêu đề nêu tên nó; không có thì lấy bằng chứng đầu tiên theo thứ tự của engine.
 * @template {import('./format.mjs').EvidenceItem} T
 * @param {T[]} supports @param {string | null} component */
export function keyEvidence(supports, component) {
  /** @type {Map<string, T>} */
  const picked = new Map();
  const about = (/** @type {T | undefined} */ item) =>
    component !== null && item?.labels?.dependency_identity === component;
  for (const item of supports) {
    const modality = evidenceModality(item);
    if (!picked.has(modality) || (about(item) && !about(picked.get(modality)))) {
      picked.set(modality, item);
    }
  }
  return [...picked.values()];
}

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
