import { formatLatency, LATENCY_BOUNDS_S } from '../lib/format.mjs';

interface Props {
  normal: number;
  measured: number;
}

/** Thang độ trễ: mỗi ô là một khoảng của histogram, nên hình không chính xác hơn số đo được. */
export function LatencyScale({ normal, measured }: Props) {
  const column = (bucket: number) => ({ gridColumn: bucket + 1 });
  // Khoảng ở sát mép thì nhãn canh theo mép, không thì chữ tràn ra ngoài.
  const label = (bucket: number) => ({
    ...column(bucket),
    justifySelf: bucket < 2 ? 'start' : bucket > LATENCY_BOUNDS_S.length - 2 ? 'end' : 'center',
  });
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
        <span className="latency-label" style={label(normal)}>
          bình thường
        </span>
      )}
      <span className="latency-label latency-below" style={label(measured)}>
        lúc sự cố
      </span>
      <span className="latency-end">từ {formatLatency(LATENCY_BOUNDS_S.at(-1)!)}</span>
    </div>
  );
}
