// Tính toán cho bảng màu theo thời gian. Không import React: CI chạy test của file này mà không cài
// gói npm.

/** @typedef {{ state: 'normal' | 'abnormal' | 'silent' | 'no_data', ratio: number | null,
 *   signal: string | null, entity: string | null }} Cell */
/** @typedef {{ start: string, end: string, used: boolean }} Window */

/** Mốc chia màu, tính bằng số lần vượt ngưỡng. */
export const LEVEL_BOUNDS = [20, 100];

/** Mức màu của một ô: `none` không có dữ liệu, `low` dưới ngưỡng, `silent` ngừng gửi số liệu, `1` đến
 * `3` vượt ngưỡng ngày càng xa. @param {Cell} cell */
export function levelOf(cell) {
  if (cell.state === 'no_data') return 'none';
  if (cell.state === 'normal') return 'low';
  if (cell.state === 'silent') return 'silent';
  const above = LEVEL_BOUNDS.filter((bound) => (cell.ratio ?? 0) >= bound).length;
  return String(above + 1);
}

/** @param {Cell} cell */
const isAbnormal = (cell) => cell.state === 'abnormal' || cell.state === 'silent';

/** Giữa cửa sổ: cách engine ghi giờ bắt đầu của sự cố, nên bảng chữ và vạch trên hình cùng một giờ.
 * @param {Window} window */
export function middleOf(window) {
  return new Date((Date.parse(window.start) + Date.parse(window.end)) / 2).toISOString();
}

/** Cửa sổ có thuộc sự cố này không. Ô bất thường ở ngoài là lẻ tẻ (chưa đủ để mở sự cố) hoặc thuộc sự
 * cố kề bên.
 * @param {Window} window
 * @param {{ estimated_start_time: string | null, resolved_at: string | null }} incident */
export function insideIncident(window, { estimated_start_time: from, resolved_at: to }) {
  const middle = Date.parse(middleOf(window));
  return (!from || middle >= Date.parse(from)) && (!to || middle < Date.parse(to));
}

/** Service có ô bất thường trong lúc sự cố. `scored`: có ô trong đoạn engine dùng để chấm điểm; `later`:
 * chỉ bất thường sau đó, nên đường lan và số lời gọi chưa tính tới.
 * @param {{ windows: Window[], rows: { service: string, cells: Cell[] }[] }} timeline
 * @param {Parameters<typeof insideIncident>[1]} incident
 * @returns {Map<string, 'scored' | 'later'>} */
export function abnormalServices(timeline, incident) {
  /** @type {Map<string, 'scored' | 'later'>} */
  const found = new Map();
  for (const { service, cells } of timeline.rows) {
    const windows = timeline.windows.filter(
      (window, i) => isAbnormal(cells[i]) && insideIncident(window, incident),
    );
    if (windows.length > 0) {
      found.set(service, windows.some((window) => window.used) ? 'scored' : 'later');
    }
  }
  return found;
}

/** Tóm tắt từng hàng cho bảng chữ. @param {Window[]} windows @param {Cell[]} cells */
export function summarize(windows, cells) {
  const abnormal = cells.flatMap((cell, index) => (isAbnormal(cell) ? [index] : []));
  const peak = cells.reduce(
    (/** @type {Cell | null} */ best, cell) =>
      cell.state === 'abnormal' && (cell.ratio ?? 0) > (best?.ratio ?? 0) ? cell : best,
    null,
  );
  return {
    first: abnormal.length > 0 ? windows[abnormal[0]] : null,
    used: abnormal.filter((index) => windows[index].used).length,
    total: abnormal.length,
    peak,
  };
}

/** Hàng theo thứ hạng của engine; service không được xếp hạng đứng cuối.
 * @template {{ service: string }} T
 * @param {T[]} rows @param {string[]} ranking */
export function orderRows(rows, ranking) {
  const rank = (/** @type {T} */ row) => {
    const index = ranking.indexOf(row.service);
    return index === -1 ? ranking.length : index;
  };
  return [...rows].sort((a, b) => rank(a) - rank(b));
}

/** Đổi mốc giờ thành vị trí ngang. Ô của một cửa sổ kết thúc đúng tại giờ cửa sổ đó đóng, nên cột đầu
 * tiên vượt ngưỡng nằm ngay bên phải vạch "bắt đầu".
 * @param {Window[]} windows @param {number} width */
export function timeScale(windows, width) {
  const ends = windows.map((window) => Date.parse(window.end));
  const step = ends.length > 1 ? Math.min(...ends.slice(1).map((end, i) => end - ends[i])) : 15_000;
  const from = ends[0] - step;
  const perMs = width / (ends[ends.length - 1] - from);
  return {
    cellWidth: step * perMs,
    /** @param {string | number} time */
    x: (time) => ((typeof time === 'number' ? time : Date.parse(time)) - from) * perMs,
    from,
    to: ends[ends.length - 1],
  };
}

/** Các mốc phút chẵn trên trục giờ, tối đa khoảng 12 nhãn. @param {number} from @param {number} to */
export function minuteTicks(from, to) {
  const minutes = (to - from) / 60_000;
  const step = [1, 2, 5, 10, 15, 30].find((value) => minutes / value <= 12) ?? 60;
  const ticks = [];
  for (let at = Math.ceil(from / (step * 60_000)) * step * 60_000; at <= to; at += step * 60_000) {
    ticks.push(at);
  }
  return ticks;
}
