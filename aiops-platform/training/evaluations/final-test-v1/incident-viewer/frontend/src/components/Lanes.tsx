import type { Graph, IncidentDetail, Timeline } from '../api';
import { formatTime } from '../lib/format.mjs';
import { callersInstead, involvedRows, resolvedLabel, segmentsOf } from '../lib/story.mjs';
import { middleOf, timeScale } from '../lib/timeline.mjs';

interface Props {
  incident: IncidentDetail;
  timeline: Timeline;
  /** null khi lần phân tích không có đồ thị. */
  graph: Graph | null;
}

/** Hình của phần tóm tắt: chỉ các service có liên quan, và chúng bất thường từ lúc nào tới lúc nào. */
export function Lanes({ incident, timeline, graph }: Props) {
  const { windows } = timeline;
  if (windows.length === 0) return null;
  const suspect = incident.top1?.service ?? null;
  const symptoms = [incident.symptom_service ?? [], incident.symptom_ties].flat();
  const path = incident.top1?.propagation_path ?? [];
  const roleOf = (service: string) => {
    if (service === suspect) return 'nghi ngờ số 1';
    if (symptoms.includes(service)) return 'triệu chứng đầu tiên';
    return path.includes(service) ? 'trên đường lỗi lan' : null;
  };
  const rows = involvedRows(timeline.rows, {
    suspect,
    path,
    symptoms,
  });
  const callers = callersInstead(graph?.edges ?? [], incident.top1);
  const { x } = timeScale(windows, 100);
  const [started, detected, resolved] = [
    incident.estimated_start_time,
    incident.detected_at,
    incident.resolved_at,
  ].map((time) => (time ? x(time) : null));

  const ending = detected != null && resolved != null ? resolvedLabel(detected, resolved) : null;
  const lanes = rows.map((row) => ({ ...row, segments: segmentsOf(windows, row.cells, incident) }));
  const silent = lanes.some((lane) => lane.segments.some((part) => part.state === 'silent'));
  const outside = lanes.some((lane) => lane.segments.some((part) => part.outside));
  return (
    <figure
      className={ending === 'below' ? 'lanes lanes-tight' : 'lanes'}
      aria-label="Các service bất thường theo thời gian"
    >
      <div className="lane-plot">
        <div className="lane-marks" aria-hidden="true">
          <div className="lane-track">
            {started != null && (
              <Moment
                at={started}
                side="left"
                label="bắt đầu"
                time={incident.estimated_start_time}
              />
            )}
            {detected != null && (
              <Moment at={detected} side="right" label="phát hiện" time={incident.detected_at} />
            )}
            {resolved != null && ending && (
              <Moment
                at={resolved}
                side={ending === 'right' ? 'right' : 'left'}
                label="xác nhận hết"
                last
                time={incident.resolved_at}
              />
            )}
          </div>
        </div>
        <ul>
          {lanes.map(({ service, segments }) => (
            <li key={service} className={service === suspect ? 'lane lane-suspect' : 'lane'}>
              <div className="lane-name">
                <b>{service}</b>
                {roleOf(service) && <span>{roleOf(service)}</span>}
              </div>
              <div className="lane-track">
                {segments.map((part) => (
                  <span
                    key={part.from}
                    className={`lane-bar lane-${part.state}${part.outside ? ' lane-outside' : ''}`}
                    style={{ left: `${part.left}%`, width: `${part.right - part.left}%` }}
                  />
                ))}
                {segments.length === 0 && (
                  <p className="lane-note">
                    {service === suspect && callers.length > 0
                      ? `Bất thường đo được ở bên gọi là ${callers.join(', ')}. Kết nối tới ${incident.top1?.component} thuộc về ${service}.`
                      : 'không vượt ngưỡng'}
                  </p>
                )}
                <span className="sr-only">
                  {segments
                    .map(
                      (part) =>
                        `${part.state === 'silent' ? 'ngừng gửi số liệu' : 'bất thường'} từ ${formatTime(middleOf(windows[part.from]))} tới ${formatTime(windows[part.to].end)}${part.outside ? ', ngoài khoảng sự cố này' : ''}`,
                    )
                    .join('; ')}
                </span>
              </div>
            </li>
          ))}
        </ul>
      </div>
      <figcaption>
        <span>
          <i className="lane-key lane-abnormal" /> bất thường vượt ngưỡng
        </span>
        {silent && (
          <span>
            <i className="lane-key lane-silent" /> ngừng gửi số liệu
          </span>
        )}
        {outside && (
          <span>
            <i className="lane-key lane-abnormal lane-outside" /> ngoài khoảng sự cố này
          </span>
        )}
        <span>giờ UTC</span>
      </figcaption>
    </figure>
  );
}

interface MomentProps {
  at: number;
  side: 'left' | 'right';
  label: string;
  time: string | null;
  last?: boolean;
}

function Moment({ at, side, label, time, last }: MomentProps) {
  return (
    <span
      className={`moment moment-${side}${last ? ' moment-last' : ''}`}
      style={{ left: `${at}%` }}
    >
      <span>
        {label} <b>{formatTime(time)}</b>
      </span>
    </span>
  );
}
