import { keyOf, type Graph, type IncidentDetail } from '../api';
import { formatCount } from '../lib/format.mjs';
import { hrefTo } from '../lib/route.mjs';
import { scrollTo } from '../lib/scroll';
import type { abnormalServices } from '../lib/timeline.mjs';
import { connectionsOf, layout, VIEW_WIDTH } from '../lib/topology.mjs';

const LATER = 'bất thường về sau';

interface Props {
  graph: Graph;
  incident: IncidentDetail;
  /** null khi không đọc được dòng thời gian. */
  abnormal: ReturnType<typeof abnormalServices> | null;
  selected: string | null;
}

export function ServiceGraph({ graph, incident, abnormal, selected }: Props) {
  const { top1 } = incident;
  const drawing = layout(graph, top1);
  const focus = drawing.boxes.find((box) => box.id === top1?.service) ?? { x: 0, width: 0 };
  const ranks = new Map(incident.ranking.map((entry) => [entry.service, entry.rank]));
  const firstSymptoms = new Set([incident.symptom_service, ...incident.symptom_ties]);
  const connected = new Set(graph.edges.flatMap((edge) => [edge.source, edge.target]));

  const noteOf = (service: string) => {
    if (service === top1?.service) return 'nghi ngờ số 1';
    if (firstSymptoms.has(service)) return 'triệu chứng đầu tiên';
    const when = abnormal?.get(service);
    if (when === 'later') return LATER;
    return when ? 'có bất thường' : null;
  };

  return (
    <figure>
      <div
        className="figure-scroll"
        role="group"
        aria-label="Sơ đồ service"
        tabIndex={0}
        ref={scrollTo((focus.x + focus.width / 2) / VIEW_WIDTH)}
      >
        <svg className="graph" viewBox={`0 0 ${VIEW_WIDTH} ${drawing.height}`}>
          <defs>
            {['call', 'focus', 'spread'].map((name) => (
              <marker
                key={name}
                id={`tip-${name}`}
                className={`tip-${name}`}
                viewBox="0 0 10 10"
                refX="9"
                refY="5"
                markerWidth={name === 'spread' ? 24 : 9}
                markerHeight={name === 'spread' ? 24 : 9}
                markerUnits="userSpaceOnUse"
                orient="auto"
              >
                <path d="M0 0 10 5 0 10z" />
              </marker>
            ))}
          </defs>

          {[...drawing.calls]
            // Cạnh của service đang chọn vẽ sau cùng để không bị cạnh khác đè.
            .sort((a, b) => Number(touches(a, selected)) - Number(touches(b, selected)))
            .map((call) => {
              const focused = touches(call, selected);
              return (
                <path
                  key={`${call.source}>${call.target}`}
                  className={`call call-${call.style}${focused ? ' call-focus' : ''}`}
                  d={call.path}
                  markerEnd={`url(#tip-${focused ? 'focus' : 'call'})`}
                />
              );
            })}
          {drawing.infrastructure?.calls.map((call) => (
            <path
              key={call.source}
              className={`call${call.source === selected ? ' call-focus' : ''}`}
              d={call.path}
              markerEnd={`url(#tip-${call.source === selected ? 'focus' : 'call'})`}
            />
          ))}
          {drawing.spread.map(({ source, target, path, shift }) => (
            <g key={`${source}>${target}`} transform={`translate(${shift.join(' ')})`}>
              <path className="spread-edge" d={path} />
              <path className="spread" d={path} markerEnd="url(#tip-spread)" />
            </g>
          ))}

          {drawing.infrastructure && (
            <g className="node node-component">
              <rect {...frame(drawing.infrastructure.box)} rx="3" />
              <NodeText
                box={drawing.infrastructure.box}
                name={drawing.infrastructure.box.id}
                note="thành phần bị nghi ngờ"
              />
            </g>
          )}
          {drawing.boxes.map((box) => {
            const note = noteOf(box.id);
            const rank = ranks.get(box.id);
            const kind =
              box.id === top1?.service
                ? 'node-suspect'
                : firstSymptoms.has(box.id) || abnormal?.has(box.id)
                  ? 'node-abnormal'
                  : connected.has(box.id)
                    ? ''
                    : 'node-idle';
            return (
              <a
                key={box.id}
                className={`node node-button ${kind}`}
                href={hrefTo(keyOf(incident), 'duong-lan', box.id)}
                aria-current={box.id === selected ? 'true' : undefined}
                aria-label={[
                  box.id,
                  rank === undefined ? 'không được xếp hạng' : `hạng ${rank}`,
                  note,
                  connected.has(box.id) ? null : 'không có lời gọi',
                ]
                  .filter(Boolean)
                  .join(', ')}
              >
                <rect {...frame(box)} rx="3" />
                <NodeText box={box} name={box.id} note={note} />
              </a>
            );
          })}
        </svg>
      </div>

      <ul className="legend">
        <li>
          <LegendLine className="call" /> gọi trực tiếp
        </li>
        <li>
          <LegendLine className="call call-async" /> gửi qua hàng đợi
        </li>
        <li>
          <LegendLine className="call call-auth" /> chỉ để xác thực
        </li>
        {drawing.spread.length > 0 && (
          <li>
            <LegendLine className="spread" /> hướng lỗi lan
          </li>
        )}
        {drawing.boxes.some((box) => noteOf(box.id) === LATER) && (
          <li>về sau: sau lúc phát hiện, đường lan và số lời gọi chưa tính tới</li>
        )}
        {drawing.boxes.some((box) => !connected.has(box.id)) && (
          <li>chữ mờ: không có lời gọi trong lúc này</li>
        )}
      </ul>
      {drawing.unplaced.length > 0 && (
        <p className="quiet">Chưa có chỗ trên sơ đồ: {drawing.unplaced.join(', ')}.</p>
      )}
    </figure>
  );
}

const touches = (call: { source: string; target: string }, service: string | null) =>
  call.source === service || call.target === service;

const frame = ({ x, y, width, height }: Record<'x' | 'y' | 'width' | 'height', number>) => ({
  x,
  y,
  width,
  height,
});

interface NodeTextProps {
  box: { x: number; y: number; width: number };
  name: string;
  note: string | null;
}

function NodeText({ box, name, note }: NodeTextProps) {
  const x = box.x + box.width / 2;
  return (
    <>
      <text className="node-name" x={x} y={box.y + (note ? 23 : 31)}>
        {name}
      </text>
      {note && (
        <text className="node-note" x={x} y={box.y + 41}>
          {note}
        </text>
      )}
    </>
  );
}

function LegendLine({ className }: { className: string }) {
  return (
    <svg viewBox="0 0 48 20" width="48" height="20" aria-hidden="true">
      {className === 'spread' ? (
        <path className="legend-spread" d="M1 7h26V2l18 8-18 8v-5H1z" />
      ) : (
        <path className={className} d="M0 10H44" markerEnd="url(#tip-call)" />
      )}
    </svg>
  );
}

/** Lời gọi vào và ra của một service. */
export function Connections({ graph, service }: { graph: Graph; service: string }) {
  const { outgoing, incoming } = connectionsOf(graph.edges, service);
  return (
    <div className="connections">
      <ConnectionList title="Được gọi bởi" edges={incoming} end="source" />
      <ConnectionList title="Gọi tới" edges={outgoing} end="target" />
    </div>
  );
}

const EDGE_TYPES: Record<string, string> = { async: 'qua hàng đợi', auth: 'xác thực' };

interface ConnectionListProps {
  title: string;
  edges: Graph['edges'];
  end: 'source' | 'target';
}

function ConnectionList({ title, edges, end }: ConnectionListProps) {
  return (
    <div>
      <h3>{title}</h3>
      {edges.length === 0 ? (
        <p className="quiet">không có lời gọi nào</p>
      ) : (
        <ul>
          {[...edges]
            .sort((a, b) => (b.calls ?? 0) - (a.calls ?? 0))
            .map((edge) => (
              <li key={`${edge[end]}/${edge.type}`}>
                <span>
                  {edge[end]}
                  {EDGE_TYPES[edge.type] && <span className="quiet"> {EDGE_TYPES[edge.type]}</span>}
                </span>
                <span className="number">
                  {edge.calls == null ? '' : `${formatCount(edge.calls)} lần`}
                  {edge.errors ? <b>, {formatCount(edge.errors)} lỗi</b> : ''}
                </span>
              </li>
            ))}
        </ul>
      )}
    </div>
  );
}
