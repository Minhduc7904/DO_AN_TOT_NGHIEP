import { formatLatency, LATENCY_BOUNDS_S } from '../lib/format.mjs';

interface Props {
  normal: number;
  measured: number;
}

/** Thang độ trễ: mỗi ô là một khoảng của histogram, nên hình không chính xác hơn số đo được. */
export function LatencyScale({ normal, measured }: Props) {
  const column = (bucket: number) => ({ gridColumn: bucket + 1 });
  return (
    <div className="latency" aria-hidden="true">
      {Array.from({ length: LATENCY_BOUNDS_S.length + 1 }, (_, bucket) => (
        <span
          key={bucket}
          className={
            bucket === measured
              ? 'latency-cell latency-measured'
              : bucket === normal
                ? 'latency-cell latency-normal'
                : 'latency-cell'
          }
          style={column(bucket)}
        />
      ))}
      {normal !== measured && (
        <span className="latency-label" style={column(normal)}>
          bình thường
        </span>
      )}
      <span className="latency-label" style={column(measured)}>
        lúc sự cố
      </span>
      <span className="latency-end">từ {formatLatency(LATENCY_BOUNDS_S.at(-1)!)}</span>
    </div>
  );
}
