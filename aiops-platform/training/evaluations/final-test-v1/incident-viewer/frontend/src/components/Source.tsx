import type { IncidentDetail } from '../api';
import { formatDay, formatTime, qualityLabel, qualityReason } from '../lib/format.mjs';
import { Card } from './Card';

interface Props {
  id: string;
  incident: IncidentDetail;
  resultHref: string;
}

/** Số trên trang lấy từ đâu và còn nguyên không. */
export function Source({ id, incident, resultHref }: Props) {
  return (
    <Card id={id} title="Nguồn dữ liệu">
      <dl className="source">
        <dt>Chất lượng dữ liệu</dt>
        <dd>
          {qualityLabel(incident.quality_status)}
          {incident.quality_reasons?.length
            ? `: ${incident.quality_reasons.map(qualityReason).join(', ')}`
            : ''}
        </dd>
        <dt>File kết quả</dt>
        <dd>
          <a href={resultHref} download={`${incident.incident_id}.json`}>
            Tải JSON gốc
          </a>
          {incident.integrity === 'ok' && ', còn nguyên như lúc phân tích xong'}
        </dd>
        {incident.evaluation && (
          <>
            <dt>Đáp án</dt>
            <dd>chỉ thí nghiệm mới có, vì lỗi được tạo có chủ đích; engine không được biết</dd>
          </>
        )}
      </dl>
      <details className="more">
        <summary>Mã của lần chạy</summary>
        <dl className="source">
          <dt>Run</dt>
          <dd>
            <code>{incident.run_id}</code>
          </dd>
          <dt>Lần phân tích</dt>
          <dd>
            <code>{incident.analysis_id}</code>
            {incident.analysis_finished_at &&
              `, xong lúc ${formatTime(incident.analysis_finished_at)} UTC ${formatDay(incident.analysis_finished_at)}`}
          </dd>
          <dt>Mã sự cố</dt>
          <dd>
            <code>{incident.incident_id}</code>
          </dd>
          <dt>sha256</dt>
          <dd>
            <code>{incident.result_sha256}</code>
          </dd>
        </dl>
        <p>Tên run có thể chứa tên tình huống lỗi đã tạo. Engine không dùng tên này để xếp hạng.</p>
      </details>
    </Card>
  );
}
