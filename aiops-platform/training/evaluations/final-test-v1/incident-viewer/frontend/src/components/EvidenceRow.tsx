import { useState } from 'react';

import type { Evidence } from '../api';
import {
  evidenceModality,
  evidencePlace,
  evidenceReading,
  evidenceTitle,
  formatTime,
  keepUnits,
  latencyBuckets,
  modalityLabel,
} from '../lib/format.mjs';
import { LatencyScale } from './LatencyScale';

interface Props {
  item: Evidence;
  /** Nguồn không có dữ liệu ở service đang xét. */
  missing?: string[];
}

/** Phần luôn hiện của một bằng chứng: nguồn, điều quan sát được, nơi quan sát. */
export function EvidenceBrief({ item, missing = [] }: Props) {
  const reading = evidenceReading(item);
  const modality = evidenceModality(item);
  return (
    <>
      <span className="evidence-kind">{modalityLabel(modality)}</span>
      <span className="evidence-text">
        <b>{keepUnits(evidenceTitle(item))}</b>
        {missing.includes(modality)
          ? `: service này không có ${modalityLabel(modality)}, nên con số engine ghi ở đây không có nghĩa`
          : reading &&
            (reading.normal === null
              ? keepUnits(`: ${reading.measured}, chưa có mức bình thường để so`)
              : keepUnits(`: bình thường ${reading.normal}, lúc sự cố ${reading.measured}`))}
        <span className="evidence-place">{evidencePlace(item)}</span>
      </span>
    </>
  );
}

/** Một bằng chứng; bấm vào mới hiện mã trace, thang độ trễ và câu gốc. */
export function EvidenceRow({ item, missing = [] }: Props) {
  const supports = item.stance === 'supports';
  const buckets =
    supports && !missing.includes(evidenceModality(item)) ? latencyBuckets(item) : null;
  const windowStart = supports ? formatTime(item.first_observed_at) : null;
  return (
    <li>
      <details className="evidence">
        <summary>
          <EvidenceBrief item={item} missing={missing} />
        </summary>
        <div className="evidence-more">
          {buckets && <LatencyScale {...buckets} />}
          {item.trace_id && <TraceId value={item.trace_id} />}
          {windowStart && <p>Dấu hiệu có từ cửa sổ 30 giây bắt đầu lúc {windowStart} UTC.</p>}
          <p>
            Câu gốc trong file kết quả: <q>{item.summary}</q>
          </p>
        </div>
      </details>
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
      Mã trace <code>{value}</code>
      <button type="button" className="button" onClick={copy}>
        {copied ? 'Đã chép' : 'Chép'}
      </button>
    </p>
  );
}
