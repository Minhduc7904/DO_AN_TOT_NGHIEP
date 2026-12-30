import { formatLatency, LATENCY_BOUNDS_S } from '../lib/format.mjs';

interface Props {
  normal: number;
  measured: number;
}

/** Thang độ trễ: mỗi vạch là một khoảng của histogram, nên hình không chính xác hơn số đo được. */
export function LatencyScale({ normal, measured }: Props) {
  return (
    <div className="latency" aria-hidden="true">
      <div className="latency-track">
        {Array.from({ length: LATENCY_BOUNDS_S.length + 1 }, (_, bucket) => (
          <span
            key={bucket}
            className={
              bucket === measured ? 'latency-measured' : bucket === normal ? 'latency-normal' : ''
            }
          />
        ))}
      </div>
      <div className="latency-ends">
        <span>nhanh</span>
        <span>từ {formatLatency(LATENCY_BOUNDS_S[LATENCY_BOUNDS_S.length - 1])}</span>
      </div>
    </div>
  );
}
