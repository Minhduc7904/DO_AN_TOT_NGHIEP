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

/** Các phần xem được từng service; service nằm ở cuối địa chỉ để nút lùi và liên kết giữ đúng chỗ. */
const SERVICE_VIEWS = ['bang-chung', 'duong-lan'];

/** Đọc `#/<run_id>/<analysis_id>/<incident_id>[/<phần>[/<service>]]`; null thì về danh sách.
 * @param {string} hash
 * @returns {{ key: [string, string, string], view: View, service: string | null } | null} */
export function parseRoute(hash) {
  const pieces = hash.replace(/^#\/?/, '').split('/');
  if (pieces.length < 3 || pieces.length > 5 || pieces.slice(0, 3).includes('')) return null;
  try {
    const [run, analysis, incident, slug, service] = pieces.map(decodeURIComponent);
    // Tên phần gõ sai thì vẫn mở đúng sự cố, ở phần đầu.
    const view = VIEWS.find(([name]) => name === slug)?.[0] ?? VIEWS[0][0];
    return {
      key: [run, analysis, incident],
      view,
      service: (SERVICE_VIEWS.includes(view) && service) || null,
    };
  } catch {
    return null; // Địa chỉ gõ tay có dấu % sai: coi như không có, về danh sách.
  }
}

/** @param {readonly string[]} key @param {View} [view] @param {string} [service] */
export function hrefTo(key, view, service) {
  const pieces = [...key];
  if (view && view !== VIEWS[0][0]) pieces.push(view, ...(service ? [service] : []));
  return `#/${pieces.map(encodeURIComponent).join('/')}`;
}

/** Phần nên đọc tiếp theo; null khi đã ở phần cuối. @param {View} view @returns {View | null} */
export function nextView(view) {
  return VIEWS[VIEWS.findIndex(([slug]) => slug === view) + 1]?.[0] ?? null;
}
