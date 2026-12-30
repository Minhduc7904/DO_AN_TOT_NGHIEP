import { useEffect } from 'react';

import { useApi, type AnalysisRow, type Health, type IncidentRow } from '../api';
import { Failure, Loading, Warning } from '../components/Status';
import {
  formatDay,
  formatScore,
  formatTime,
  qualityLabel,
  qualityReason,
  signKind,
} from '../lib/format.mjs';

const hrefOf = (row: IncidentRow) =>
  `#/${[row.run_id, row.analysis_id, row.incident_id].map(encodeURIComponent).join('/')}`;

export function IncidentListPage() {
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
  const manyAnalyses = new Set(analyses.map((analysis) => analysis.analysis_id)).size > 1;

  return (
    <>
      <h1>
        {incidents.length} sự cố trong {analyses.length} lần phân tích
      </h1>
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
      {analyses.length === 0 && (
        <p className="notice">
          Thư mục dữ liệu chưa có lần phân tích nào hoàn tất. Chạy{' '}
          <code>aiops-training analyze</code> rồi tải lại trang.
        </p>
      )}

      {incidents.length > 0 && (
        <table className="incidents">
          <thead>
            <tr>
              <th scope="col">Phát hiện (UTC)</th>
              <th scope="col">Triệu chứng đầu tiên</th>
              <th scope="col">Nghi ngờ số 1</th>
              <th scope="col" className="number">
                Điểm
              </th>
              <th scope="col">Dấu hiệu</th>
              <th scope="col">Dữ liệu</th>
              {manyAnalyses && <th scope="col">Lần phân tích</th>}
            </tr>
          </thead>
          <tbody>
            {incidents.map((row) => (
              <tr key={hrefOf(row)}>
                <td data-label="Phát hiện (UTC)">
                  <a className="row-link" href={hrefOf(row)}>
                    <b>{formatTime(row.detected_at) ?? row.detected_at}</b>{' '}
                    <span className="quiet">{formatDay(row.detected_at)}</span>
                  </a>
                </td>
                <td data-label="Triệu chứng đầu tiên">
                  {[row.symptom_service ?? 'không rõ', ...row.symptom_ties].join(', ')}
                </td>
                <td data-label="Nghi ngờ số 1">
                  {row.top1 ? (
                    <span className="suspect-name">{row.top1.service}</span>
                  ) : (
                    'không đủ bằng chứng'
                  )}
                </td>
                <td data-label="Điểm" className="number">
                  {row.top1 ? formatScore(row.top1.score) : ''}
                </td>
                <td data-label="Dấu hiệu">{row.top1 ? signKind(row.top1.mechanism) : ''}</td>
                <td data-label="Dữ liệu">{qualityLabel(row.quality_status)}</td>
                {manyAnalyses && <td data-label="Lần phân tích">{row.analysis_id}</td>}
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {quiet.length > 0 && (
        <section>
          <h2>Lần phân tích không phát hiện sự cố</h2>
          <ul className="quiet-runs">
            {quiet.map((analysis) => (
              <li key={`${analysis.run_id}/${analysis.analysis_id}`}>
                Phân tích xong lúc {formatTime(analysis.finished_at) ?? 'không rõ'} UTC{' '}
                {formatDay(analysis.finished_at)}, dữ liệu {qualityLabel(analysis.quality_status)}
                {analysis.quality_reasons?.length
                  ? ` (${analysis.quality_reasons.map(qualityReason).join(', ')})`
                  : ''}
                {manyAnalyses && `, ${analysis.analysis_id}`}
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
