import { useState } from 'react';

import type { Evidence } from '../api';
import {
  evidenceModality,
  evidencePlace,
  evidenceReading,
  evidenceTitle,
  formatTime,
  latencyBuckets,
  modalityLabel,
} from '../lib/format.mjs';
import { LatencyScale } from './LatencyScale';

interface Props {
  item: Evidence;
  /** Nguồn không có dữ liệu ở service đang xét. */
  missing?: string[];
}

export function EvidenceCard({ item, missing = [] }: Props) {
  const reading = evidenceReading(item);
  const modality = evidenceModality(item);
  const buckets = item.stance === 'supports' ? latencyBuckets(item) : null;
  const windowStart = item.stance === 'supports' ? formatTime(item.first_observed_at) : null;
  return (
    <li className="evidence">
      <span className="kind">{modalityLabel(modality)}</span>
      <div>
        <p className="evidence-title">{evidenceTitle(item)}</p>
        <p className="evidence-place">{evidencePlace(item)}</p>
        {missing.includes(modality) ? (
          <p className="reading">
            Service này không có {modalityLabel(modality)}, nên con số engine ghi ở đây không có
            nghĩa.
          </p>
        ) : (
          reading && (
            <p className="reading">
              {reading.normal === null ? (
                'chưa có mức bình thường để so'
              ) : (
                <>
                  bình thường <b>{reading.normal}</b>
                </>
              )}
              , lúc sự cố <b className="measured">{reading.measured}</b>
            </p>
          )
        )}
        {buckets && !missing.includes(modality) && <LatencyScale {...buckets} />}
        {item.trace_id && <TraceId value={item.trace_id} />}
        <details>
          <summary>Câu gốc trong file kết quả</summary>
          <p>{item.summary}</p>
          {windowStart && <p>Cửa sổ 30 giây đầu tiên có dấu hiệu bắt đầu lúc {windowStart} UTC.</p>}
        </details>
      </div>
    </li>
  );
}

function TraceId({ value }: { value: string }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
    } catch (error) {
      // Trình duyệt chặn bộ nhớ tạm: mã vẫn hiện đủ để bôi đen và chép tay.
      console.error(error);
    }
  };
  return (
    <p className="trace">
      trace_id <code>{value}</code>
      <button type="button" onClick={copy}>
        {copied ? 'Đã chép' : 'Chép'}
      </button>
    </p>
  );
}
