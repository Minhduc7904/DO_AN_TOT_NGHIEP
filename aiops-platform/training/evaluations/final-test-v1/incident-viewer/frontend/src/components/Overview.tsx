import type { IncidentRow } from '../api';
import { countBy, formatDuration, median, secondsBetween, signKind } from '../lib/format.mjs';

interface Props {
  incidents: IncidentRow[];
  /** Có sự cố xuất hiện ở nhiều lần phân tích. */
  repeated: boolean;
  service: string;
  onService: (service: string) => void;
}

/** Tóm tắt các sự cố trong danh sách; bấm một service để lọc. */
export function Overview({ incidents, repeated, service, onService }: Props) {
  const suspects = countBy(incidents.map((row) => row.top1?.service));
  const signs = countBy(incidents.map((row) => row.top1 && signKind(row.top1.mechanism)));
  const most = suspects[0]?.[1] ?? 1;
  const delays = incidents.flatMap(
    (row) => secondsBetween(row.estimated_start_time, row.detected_at) ?? [],
  );
  return (
    <section className="overview" aria-label="Tóm tắt">
      <div>
        <h2>Service bị nghi ngờ số 1</h2>
        <ul className="counts">
          {suspects.map(([name, count]) => (
            <li key={name}>
              <button
                type="button"
                aria-pressed={name === service}
                onClick={() => onService(name === service ? '' : name)}
              >
                <span>{name}</span>
                <span className="track" aria-hidden="true">
                  <span className="bar" style={{ width: `${(count / most) * 100}%` }} />
                </span>
                <span className="number">{count}</span>
              </button>
            </li>
          ))}
        </ul>
      </div>
      <div>
        <h2>Dấu hiệu</h2>
        <ul className="signs">
          {signs.map(([name, count]) => (
            <li key={name}>
              <span className="number">{count}</span> {name}
            </li>
          ))}
        </ul>
      </div>
      {delays.length > 0 && (
        <div>
          <h2>Phát hiện sau khi bắt đầu</h2>
          <p className="figure-number">{formatDuration(median(delays))}</p>
          <p className="quiet">
            trung vị; nhanh nhất {formatDuration(Math.min(...delays))}, chậm nhất{' '}
            {formatDuration(Math.max(...delays))}
          </p>
        </div>
      )}
      {repeated && (
        <p className="quiet overview-note">
          Một sự cố được phân tích nhiều lần thì được đếm lại ở mỗi lần. Chọn một lần phân tích để
          xem riêng.
        </p>
      )}
    </section>
  );
}
