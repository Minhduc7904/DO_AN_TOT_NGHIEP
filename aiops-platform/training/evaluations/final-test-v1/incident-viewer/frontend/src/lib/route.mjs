// Địa chỉ trang và thứ tự đọc một sự cố. Không import React: CI chạy test của file này mà không cài
// gói npm.

/** Các phần của một sự cố, xếp theo thứ tự nên đọc. Phần đầu là phần mở mặc định. */
export const VIEWS = /** @type {const} */ ([
  ['tom-tat', 'Tóm tắt'],
  ['bang-chung', 'Bằng chứng'],
  ['duong-lan', 'Đường lan'],
  ['dong-thoi-gian', 'Dòng thời gian'],
  ['doi-chieu', 'Đối chiếu'],
]);

/** @typedef {typeof VIEWS[number][0]} View */

/** Đọc `#/<run_id>/<analysis_id>/<incident_id>[/<phần>]`; null thì về danh sách.
 * @param {string} hash @returns {{ key: [string, string, string], view: View } | null} */
export function parseRoute(hash) {
  const pieces = hash.replace(/^#\/?/, '').split('/');
  if (pieces.length < 3 || pieces.length > 4 || pieces.slice(0, 3).includes('')) return null;
  try {
    const [run, analysis, incident] = pieces.map(decodeURIComponent);
    // Tên phần gõ sai thì vẫn mở đúng sự cố, ở phần đầu.
    const view = VIEWS.find(([slug]) => slug === pieces[3])?.[0] ?? VIEWS[0][0];
    return { key: [run, analysis, incident], view };
  } catch {
    return null; // Địa chỉ gõ tay có dấu % sai: coi như không có, về danh sách.
  }
}

/** @param {readonly string[]} key @param {View} [view] */
export function hrefTo(key, view) {
  const path = `#/${key.map(encodeURIComponent).join('/')}`;
  return view && view !== VIEWS[0][0] ? `${path}/${view}` : path;
}

/** Phần nên đọc tiếp theo; null khi đã ở phần cuối. @param {View} view @returns {View | null} */
export function nextView(view) {
  return VIEWS[VIEWS.findIndex(([slug]) => slug === view) + 1]?.[0] ?? null;
}
