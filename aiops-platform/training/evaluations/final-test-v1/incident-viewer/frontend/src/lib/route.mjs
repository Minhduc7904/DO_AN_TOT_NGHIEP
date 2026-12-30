// Địa chỉ trang. Không import React: CI chạy test của file này mà không cài gói npm.

/** Đọc `#/<run_id>/<analysis_id>/<incident_id>[/<service>]`; null thì về danh sách. Service đang xem nằm
 * trong địa chỉ để nút lùi và liên kết giữ đúng chỗ.
 * @param {string} hash
 * @returns {{ key: [string, string, string], service: string | null } | null} */
export function parseRoute(hash) {
  const pieces = hash.replace(/^#\/?/, '').split('/');
  if (pieces.length < 3 || pieces.length > 4 || pieces.slice(0, 3).includes('')) return null;
  try {
    const [run, analysis, incident, service] = pieces.map(decodeURIComponent);
    return { key: [run, analysis, incident], service: service || null };
  } catch {
    return null; // Địa chỉ gõ tay có dấu % sai: coi như không có, về danh sách.
  }
}

/** @param {readonly string[]} key @param {string | null} [service] */
export function hrefTo(key, service) {
  return `#/${[...key, ...(service ? [service] : [])].map(encodeURIComponent).join('/')}`;
}
