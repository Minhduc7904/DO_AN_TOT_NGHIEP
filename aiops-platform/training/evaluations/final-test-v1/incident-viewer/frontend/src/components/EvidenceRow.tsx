import { ChevronDown } from 'lucide-react';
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

/** Phần luôn hiện của một bằng chứng: nguồn, điều quan sát được, nơi quan sát. */
function EvidenceBrief({ item }: { item: Evidence }) {
  const reading = evidenceReading(item);
  return (
    <>
      <span className="evidence-kind">{modalityLabel(evidenceModality(item))}</span>
      <span className="evidence-text">
        <b>{keepUnits(evidenceTitle(item))}</b>
        <span>{evidencePlace(item)}</span>
      </span>
      {reading && (
        <span className="reading">
          {/* Dưới ngưỡng thì không tô đỏ: con số đó không phải dấu hiệu. */}
          <b className={item.stance === 'supports' ? 'reading-bad' : undefined}>
            <span className="sr-only">lúc sự cố </span>
            {keepUnits(reading.measured)}
          </b>
          <span>
            {reading.normal === null
              ? 'chưa có mức để so'
              : `bình thường ${keepUnits(reading.normal)}`}
          </span>
        </span>
      )}
    </>
  );
}

/** Một bằng chứng; bấm vào mới hiện mã trace, thang độ trễ và câu gốc. */
export function EvidenceRow({ item }: { item: Evidence }) {
  const supports = item.stance === 'supports';
  const buckets = supports ? latencyBuckets(item) : null;
  const windowStart = supports ? formatTime(item.first_observed_at) : null;
  return (
    <li>
      <details className="evidence">
        <summary>
          <EvidenceBrief item={item} />
          <ChevronDown className="evidence-open" size={18} aria-hidden="true" />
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
