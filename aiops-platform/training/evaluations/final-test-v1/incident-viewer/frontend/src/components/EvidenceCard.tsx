import { useState } from 'react';

import type { Evidence } from '../api';
import { evidencePlace, evidenceReading, evidenceTitle, formatTime } from '../lib/format.mjs';

const KINDS: Record<string, string> = { metric: 'Metric', trace: 'Trace', log: 'Log' };

export function EvidenceCard({ item }: { item: Evidence }) {
  const reading = evidenceReading(item);
  const since = formatTime(item.first_observed_at);
  return (
    <li className="evidence">
      <span className="kind">{KINDS[item.kind] ?? item.kind}</span>
      <div>
        <p className="evidence-title">{evidenceTitle(item)}</p>
        <p className="evidence-place">{evidencePlace(item)}</p>
        {reading && (
          <p className="reading">
            {reading.normal === null ? (
              'chưa có mức bình thường để so'
            ) : (
              <>
                bình thường <b>{reading.normal}</b>
              </>
            )}
            , đo được <b className="measured">{reading.measured}</b>
          </p>
        )}
        {item.trace_id && <TraceId value={item.trace_id} />}
        <details>
          <summary>Câu gốc trong file kết quả</summary>
          <p>{item.summary}</p>
          {since && <p>Thấy lần đầu lúc {since} UTC</p>}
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
