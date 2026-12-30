import { useEffect, useState } from 'react';

import { keyOf, useApi, type AnalysisRow, type Health, type IncidentRow } from '../api';
import { Failure, Loading, Warning } from '../components/Status';
import {
  countBy,
  formatDay,
  formatDuration,
  formatTime,
  qualityLabel,
  qualityReason,
  secondsBetween,
  signKind,
} from '../lib/format.mjs';
import { listState } from '../lib/listState';
import { hrefTo } from '../lib/route.mjs';

/** Một sự cố được phân tích nhiều lần thì có nhiều dòng nhưng chỉ là một sự cố. */
const countIncidents = (rows: IncidentRow[]) =>
  new Set(rows.map((row) => `${row.run_id}/${row.incident_id}`)).size;

/** Quay lại từ một sự cố: về đúng chỗ vừa rời đi, tiêu điểm ở dòng vừa mở. */
function restore(link: HTMLAnchorElement | null) {
  if (!link) return;
  link.focus({ preventScroll: true });
  window.scrollTo(0, listState.scroll);
}

export function IncidentListPage() {
  const [filter, setFilter] = useState({
    service: listState.service,
    analysis: listState.analysis,
  });
  const loaded = useApi<[IncidentRow[], AnalysisRow[], Health]>(
    '/api/v1/incidents',
    '/api/v1/analyses',
    '/api/v1/system/health',
  );
  useEffect(() => {
    document.title = 'Sự cố đã phân tích';
  }, []);

  if (loaded.state === 'loading') return <Loading />;
  if (loaded.state === 'error') return <Failure message={loaded.message} />;
  const [incidents, analyses, health] = loaded.data;
  const quiet = analyses.filter((analysis) => analysis.incident_ids.length === 0);
  // Một run có thể được phân tích nhiều lần; chỉ khi đó mới cần cột phân biệt.
  const analysisIds = [...new Set(incidents.map((row) => row.analysis_id))].sort();

  const change = (next: Partial<typeof filter>) => {
    // Dòng cũ có thể hiện lại khi bỏ lọc; lúc đó không được kéo người đọc về chỗ cũ.
    Object.assign(listState, next, { opened: '' });
    setFilter({ ...filter, ...next });
  };
  const inAnalysis = incidents.filter(
    (row) => !filter.analysis || row.analysis_id === filter.analysis,
  );
  const shown = inAnalysis.filter((row) => !filter.service || row.top1?.service === filter.service);
  const suspects = countBy(inAnalysis.map((row) => row.top1?.service));

  return (
    <main className="view">
      <header className="view-head">
        <h1>{countIncidents(incidents)} sự cố đã phân tích</h1>
        <div className="lead">
          {incidents.length > 0 ? (
            <p>
              Engine là chương trình xếp hạng service đáng nghi nhất. Chọn một sự cố để xem nó nghi
              ngờ service nào và vì sao.
              {countIncidents(incidents) < incidents.length &&
                ` Có ${incidents.length} dòng, vì một sự cố được phân tích nhiều lần.`}
            </p>
          ) : (
            analyses.length === 0 && (
              <p>
                Thư mục dữ liệu chưa có lần phân tích nào hoàn tất. Chạy{' '}
                <code>aiops-training analyze</code> rồi tải lại trang.
              </p>
            )
          )}
        </div>
      </header>
      {health.skipped > 0 && (
        <Warning>
          {health.skipped} lần phân tích không đọc được nên không có trong danh sách. Lý do nằm ở
          log của máy chủ.
        </Warning>
      )}
      {health.not_completed > 0 && (
        <Warning>
          {health.not_completed} lần phân tích dừng giữa chừng nên không có kết quả.
        </Warning>
      )}

      {incidents.length > 0 && (
        <section className="filters" aria-label="Lọc">
          <span id="filter-label">Service bị nghi ngờ</span>
          <ul aria-labelledby="filter-label">
            {[['', inAnalysis.length] as const, ...suspects].map(([service, count]) => (
              <li key={service}>
                <button
                  type="button"
                  aria-pressed={filter.service === service}
                  onClick={() => change({ service })}
                >
                  {service || 'Tất cả'} <span>{count}</span>
                </button>
              </li>
            ))}
          </ul>
          {analysisIds.length > 1 && (
            <label>
              Lần phân tích{' '}
              <select
                value={filter.analysis}
                onChange={(event) => change({ analysis: event.target.value, service: '' })}
              >
                <option value="">tất cả</option>
                {analysisIds.map((id) => (
                  <option key={id}>{id}</option>
                ))}
              </select>
            </label>
          )}
        </section>
      )}

      {shown.length > 0 && <Incidents rows={shown} showAnalysis={analysisIds.length > 1} />}

      {quiet.length > 0 && (
        <details className="more">
          <summary>{quiet.length} lần phân tích không phát hiện sự cố nào</summary>
          <ul>
            {quiet.map((analysis) => (
              <li key={`${analysis.run_id}/${analysis.analysis_id}`}>
                Phân tích xong lúc {formatTime(analysis.finished_at) ?? 'không rõ'} UTC{' '}
                {formatDay(analysis.finished_at)}, dữ liệu {qualityLabel(analysis.quality_status)}
                {analysis.quality_reasons?.length
                  ? ` (${analysis.quality_reasons.map(qualityReason).join(', ')})`
                  : ''}
                {analysisIds.length > 1 && `, ${analysis.analysis_id}`}
              </li>
            ))}
          </ul>
        </details>
      )}
    </main>
  );
}

function Incidents({ rows, showAnalysis }: { rows: IncidentRow[]; showAnalysis: boolean }) {
  const days = [...new Set(rows.map((row) => formatDay(row.detected_at)))];
  return (
    <table className="incidents">
      <thead>
        <tr>
          <th scope="col">Phát hiện (UTC)</th>
          <th scope="col">Engine nghi ngờ</th>
          <th scope="col">Dấu hiệu</th>
          <th scope="col">Thấy đầu tiên ở</th>
          <th scope="col">Xác nhận hết sau</th>
          {showAnalysis && <th scope="col">Lần phân tích</th>}
        </tr>
      </thead>
      {days.map((day) => (
        <tbody key={day}>
          <tr className="day">
            <th scope="rowgroup" colSpan={showAnalysis ? 6 : 5}>
              {day}
            </th>
          </tr>
          {rows
            .filter((row) => formatDay(row.detected_at) === day)
            .map((row) => ({ row, href: hrefTo(keyOf(row)) }))
            .map(({ row, href }) => (
              <tr key={href}>
                <td>
                  <a
                    className="row-link"
                    href={href}
                    ref={href === listState.opened ? restore : undefined}
                    onClick={() =>
                      Object.assign(listState, { opened: href, scroll: window.scrollY })
                    }
                  >
                    {formatTime(row.detected_at) ?? row.detected_at}
                  </a>
                </td>
                <td className="row-suspect">{row.top1?.service ?? 'không đủ bằng chứng'}</td>
                <td className="row-sign">
                  {row.top1 ? signKind(row.top1.mechanism) : ''}
                  {row.quality_status === 'fail' && ' (dữ liệu không đạt)'}
                </td>
                <td className="row-more">
                  {[row.symptom_service ?? 'không rõ', ...row.symptom_ties].join(', ')}
                </td>
                <td className="row-more">
                  {row.resolved_at
                    ? (formatDuration(secondsBetween(row.estimated_start_time, row.resolved_at)) ??
                      'không rõ')
                    : 'chưa hết'}
                </td>
                {showAnalysis && <td className="row-more">{row.analysis_id}</td>}
              </tr>
            ))}
        </tbody>
      ))}
    </table>
  );
}
