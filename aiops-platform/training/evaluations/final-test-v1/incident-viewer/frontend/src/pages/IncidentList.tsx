import { ChevronRight } from 'lucide-react';
import { useEffect, useState } from 'react';

import { keyOf, useApi, type AnalysisRow, type Health, type IncidentRow } from '../api';
import { Fact } from '../components/Headline';
import { NavGroup, Shell } from '../components/Shell';
import { Failure, Loading, Warning } from '../components/Status';
import {
  countBy,
  formatDay,
  formatDuration,
  formatScore,
  formatTime,
  median,
  qualityLabel,
  qualityReason,
  secondsBetween,
  signKind,
} from '../lib/format.mjs';
import { listState } from '../lib/listState';
import { hrefTo } from '../lib/route.mjs';

/** Một sự cố được phân tích nhiều lần thì có nhiều dòng nhưng chỉ là một sự cố. */
const distinct = (rows: IncidentRow[]) => [
  ...new Map(rows.map((row) => [`${row.run_id}/${row.incident_id}`, row])).values(),
];
const countIncidents = (rows: IncidentRow[]) => distinct(rows).length;

/** Quay lại từ một sự cố: về đúng chỗ vừa rời đi, tiêu điểm ở dòng vừa mở. */
function restore(link: HTMLAnchorElement | null) {
  if (!link) return;
  link.focus({ preventScroll: true });
  window.scrollTo(0, listState.scroll);
}

export function IncidentListPage() {
  const loaded = useApi<[IncidentRow[], AnalysisRow[], Health]>(
    '/api/v1/incidents',
    '/api/v1/analyses',
    '/api/v1/system/health',
  );
  useEffect(() => {
    document.title = 'Sự cố đã phân tích';
  }, []);
  if (loaded.state !== 'ready') {
    return (
      <Shell>
        {loaded.state === 'loading' ? <Loading /> : <Failure message={loaded.message} />}
      </Shell>
    );
  }
  return <List incidents={loaded.data[0]} analyses={loaded.data[1]} health={loaded.data[2]} />;
}

interface ListProps {
  incidents: IncidentRow[];
  analyses: AnalysisRow[];
  health: Health;
}

function List({ incidents, analyses, health }: ListProps) {
  const [filter, setFilter] = useState({
    service: listState.service,
    analysis: listState.analysis,
  });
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
    <Shell
      current
      nav={
        suspects.length > 0 && (
          <NavGroup
            title="Engine nghi ngờ"
            items={[
              { id: '', label: 'Mọi service', count: inAnalysis.length },
              ...suspects.map(([id, count]) => ({ id, label: id, count })),
            ]}
            active={filter.service}
            kind="filter"
            onPick={(service) => change({ service })}
          />
        )
      }
    >
      <header className="headline">
        <h1>
          {filter.service ? (
            <>
              {countIncidents(shown)} sự cố nghi ngờ <mark>{filter.service}</mark>
            </>
          ) : (
            `${countIncidents(inAnalysis)} sự cố đã phân tích`
          )}
        </h1>
        {incidents.length > 0 ? (
          <p>
            Chọn một dòng để xem engine nghi ngờ service nào và vì sao.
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
        {analysisIds.length > 1 && (
          <label className="pick">
            Lần phân tích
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

      {shown.length > 0 && <Stats rows={shown} />}
      {shown.length > 0 && (
        <>
          <Incidents rows={shown} showAnalysis={analysisIds.length > 1} />
          <p className="quiet">
            Các khoảng thời gian tính từ lúc bắt đầu, là mốc do engine ước lượng.
          </p>
        </>
      )}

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
    </Shell>
  );
}

/** Vài con số chung của danh sách đang xem. */
function Stats({ rows }: { rows: IncidentRow[] }) {
  const incidents = distinct(rows);
  // Các lần phân tích của cùng một sự cố có thể nêu dấu hiệu khác nhau, nên khi đó đếm theo dòng.
  const unit = incidents.length < rows.length ? 'dòng' : 'sự cố';
  const mechanisms = countBy(rows.map((row) => row.top1?.mechanism));
  const delays = incidents.flatMap(
    (row) => secondsBetween(row.estimated_start_time, row.detected_at) ?? [],
  );
  return (
    <dl className="stats">
      {mechanisms.map(([mechanism, count]) => (
        <Fact key={mechanism} label={capital(signKind(mechanism))} value={`${count} ${unit}`} />
      ))}
      {delays.length > 0 && (
        <>
          <Fact label="Phát hiện sau, trung vị" value={formatDuration(median(delays))} />
          <Fact label="Phát hiện chậm nhất" value={formatDuration(Math.max(...delays))} />
        </>
      )}
    </dl>
  );
}

const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

function Incidents({ rows, showAnalysis }: { rows: IncidentRow[]; showAnalysis: boolean }) {
  const days = [...new Set(rows.map((row) => formatDay(row.detected_at)))];
  return (
    <div className="card list-card">
      <table className={showAnalysis ? 'incidents incidents-many' : 'incidents'}>
        <thead>
          <tr>
            <th scope="col">Phát hiện</th>
            <th scope="col">Nghi ngờ</th>
            <th scope="col" className="number">
              Điểm
            </th>
            <th scope="col">Dấu hiệu</th>
            <th scope="col">Thấy đầu tiên ở</th>
            <th scope="col">Phát hiện sau</th>
            <th scope="col">Hết sau</th>
            <th scope="col">Dữ liệu</th>
            {showAnalysis && <th scope="col">Lần phân tích</th>}
            <td />
          </tr>
        </thead>
        {days.map((day) => (
          <tbody key={day}>
            <tr className="day">
              <th scope="rowgroup" colSpan={showAnalysis ? 10 : 9}>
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
                  <td className="row-suspect">
                    {row.top1 ? row.top1.service : 'không đủ bằng chứng'}
                  </td>
                  <td className="number row-more">{row.top1 ? formatScore(row.top1.score) : ''}</td>
                  <td className="row-sign">{row.top1 && signKind(row.top1.mechanism)}</td>
                  <td className="row-more row-places">
                    {[row.symptom_service ?? 'không rõ', ...row.symptom_ties].join(', ')}
                  </td>
                  <td className="row-more">
                    {formatDuration(secondsBetween(row.estimated_start_time, row.detected_at)) ??
                      'không rõ'}
                  </td>
                  <td className="row-more">
                    {formatDuration(
                      secondsBetween(row.estimated_start_time ?? row.detected_at, row.resolved_at),
                    ) ?? 'chưa hết'}
                  </td>
                  <td className={row.quality_status === 'fail' ? 'row-bad' : 'row-more'}>
                    {qualityLabel(row.quality_status)}
                  </td>
                  {showAnalysis && <td className="row-more">{row.analysis_id}</td>}
                  <td className="row-go">
                    <ChevronRight size={18} aria-hidden="true" />
                  </td>
                </tr>
              ))}
          </tbody>
        ))}
      </table>
    </div>
  );
}
