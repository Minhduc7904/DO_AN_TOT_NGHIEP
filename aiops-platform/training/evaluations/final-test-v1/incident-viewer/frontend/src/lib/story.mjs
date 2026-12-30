// Rút gọn một sự cố thành phần tóm tắt: service nào đáng nhìn, lúc nào, vì bằng chứng nào. Không import
// React: CI chạy test của file này mà không cài gói npm.

import { evidenceModality } from './format.mjs';
import { timeScale } from './timeline.mjs';

/** @typedef {import('./timeline.mjs').Cell} Cell */
/** @typedef {import('./timeline.mjs').Window} Window */

/** Các đoạn bất thường liền nhau của một service, vị trí tính bằng phần trăm chiều ngang.
 * @param {Window[]} windows @param {Cell[]} cells */
export function segmentsOf(windows, cells) {
  const { x, cellWidth } = timeScale(windows, 100);
  /** @type {{ state: 'abnormal' | 'silent', left: number, right: number, from: number, to: number }[]} */
  const segments = [];
  let previous = -2;
  cells.forEach((cell, index) => {
    if (cell.state !== 'abnormal' && cell.state !== 'silent') return;
    const last = segments.at(-1);
    const right = x(windows[index].end);
    if (last && previous === index - 1 && last.state === cell.state) {
      last.right = right;
      last.to = index;
    } else {
      segments.push({ state: cell.state, left: right - cellWidth, right, from: index, to: index });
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

/** Chỗ của nhãn "đã hết": bên rộng hơn của vạch để không tràn mép; sự cố quá ngắn thì xuống dòng riêng
 * (`below`) để không đè nhãn "phát hiện".
 * @param {number} detected @param {number} resolved vị trí tính bằng phần trăm */
export function resolvedLabel(detected, resolved) {
  if (resolved - detected < 17) return 'below';
  return resolved - detected > 2 * (100 - resolved) ? 'left' : 'right';
}

/** Bằng chứng đầu tiên của mỗi nguồn metric, trace, log, giữ thứ tự của engine.
 * @template {import('./format.mjs').EvidenceItem} T @param {T[]} supports */
export function keyEvidence(supports) {
  const seen = new Set();
  return supports.filter((item) => {
    const modality = evidenceModality(item);
    return !seen.has(modality) && seen.add(modality);
  });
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
