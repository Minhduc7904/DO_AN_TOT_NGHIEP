import type { KeyboardEvent } from 'react';

import type { Graph, IncidentDetail } from '../api';
import { formatCount, formatScore, formatTime } from '../lib/format.mjs';
import { connectionsOf, layout, VIEW_WIDTH } from '../lib/topology.mjs';

interface Props {
  graph: Graph;
  incident: IncidentDetail;
  /** null khi không đọc được dòng thời gian. */
  abnormal: Set<string> | null;
  selected: string | null;
  onSelect: (service: string) => void;
  onShowEvidence: () => void;
}

export function ServiceGraph(props: Props) {
  const { graph, incident, abnormal, selected, onSelect } = props;
  const { top1 } = incident;
  const drawing = layout(graph, top1);
  const callers = drawing.infrastructure?.calls.map((call) => call.source) ?? [];
  const ranks = new Map(incident.ranking.map((entry) => [entry.service, entry.rank]));
  const firstSymptoms = new Set([incident.symptom_service, ...incident.symptom_ties]);
  const connected = new Set(graph.edges.flatMap((edge) => [edge.source, edge.target]));

  const noteOf = (service: string) => {
    if (service === top1?.service) return 'nghi ngờ số 1';
    if (firstSymptoms.has(service)) return 'triệu chứng đầu tiên';
    if (abnormal?.has(service)) return 'có bất thường';
    if (!connected.has(service)) return 'không đo được lời gọi';
    return null;
  };

  return (
    <section className="card" id="so-do">
      <h2>Sơ đồ service lúc xảy ra sự cố</h2>
      <p className="quiet">
        Chỉ vẽ lời gọi đo được từ {formatTime(graph.window_start)} tới{' '}
        {formatTime(graph.window_end)} UTC. Chọn một service để xem kết nối, điểm và bằng chứng của
        nó.
      </p>
      <div className="figure-scroll" role="group" aria-label="Sơ đồ service" tabIndex={0}>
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
                markerWidth={name === 'spread' ? 15 : 9}
                markerHeight={name === 'spread' ? 15 : 9}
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
            <path
              key={`${source}>${target}`}
              className="spread"
              d={path}
              transform={`translate(${shift.join(' ')})`}
              markerEnd="url(#tip-spread)"
            />
          ))}

          {drawing.infrastructure && (
            <g className="node node-component">
              <rect {...frame(drawing.infrastructure.box)} rx="6" />
              <NodeText
                box={drawing.infrastructure.box}
                name={drawing.infrastructure.box.id}
                note="thành phần bị nghi"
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
                  : '';
            const content = (
              <>
                <rect {...frame(box)} rx="6" />
                <NodeText box={box} name={box.id} note={note} />
              </>
            );
            // gateway không phải ứng viên nên không có điểm hay bằng chứng để mở.
            if (rank === undefined) {
              return (
                <g key={box.id} className={`node ${kind}`}>
                  <title>Engine không xếp hạng {box.id}</title>
                  {content}
                </g>
              );
            }
            return (
              <g
                key={box.id}
                className={`node node-button ${kind}`}
                role="button"
                tabIndex={0}
                aria-pressed={box.id === selected}
                aria-label={`${box.id}, hạng ${rank}${note ? `, ${note}` : ''}`}
                onClick={() => onSelect(box.id)}
                onKeyDown={(event) => pressed(event) && onSelect(box.id)}
              >
                {content}
              </g>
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
            <LegendLine className="spread" /> hướng lỗi lan, engine suy ra
          </li>
        )}
      </ul>
      {drawing.unplaced.length > 0 && (
        <p className="quiet">Chưa có chỗ trên sơ đồ: {drawing.unplaced.join(', ')}.</p>
      )}
      {top1 && callers.length > 0 && !callers.includes(top1.service) && (
        <p>
          {callers.join(', ')} gọi {top1.component}, nhưng engine tính kết nối này cho{' '}
          <b>{top1.service}</b> vì {top1.service} sở hữu nó.
        </p>
      )}
      <SelectedService {...props} />
    </section>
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

function pressed(event: KeyboardEvent) {
  if (event.key !== 'Enter' && event.key !== ' ') return false;
  event.preventDefault();
  return true;
}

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
    <svg viewBox="0 0 40 12" width="40" height="12" aria-hidden="true">
      <path
        className={className}
        d="M0 6H38"
        markerEnd={`url(#tip-${className === 'spread' ? 'spread' : 'call'})`}
      />
    </svg>
  );
}

function SelectedService({ graph, incident, selected, onShowEvidence }: Props) {
  const entry = incident.ranking.find((item) => item.service === selected);
  if (!entry) return null;
  const { outgoing, incoming } = connectionsOf(graph.edges, entry.service);
  return (
    <div className="selected" aria-live="polite">
      <p>
        <b>{entry.service}</b> hạng {entry.rank}, {formatScore(entry.score)} điểm{' '}
        <button type="button" className="button" onClick={onShowEvidence}>
          Xem bằng chứng
        </button>
      </p>
      <div className="connections">
        <Connections title="Được gọi bởi" edges={incoming} end="source" />
        <Connections title="Gọi tới" edges={outgoing} end="target" />
      </div>
    </div>
  );
}

const EDGE_TYPES: Record<string, string> = { async: 'qua hàng đợi', auth: 'xác thực' };

interface ConnectionsProps {
  title: string;
  edges: Graph['edges'];
  end: 'source' | 'target';
}

function Connections({ title, edges, end }: ConnectionsProps) {
  return (
    <div>
      <h3>{title}</h3>
      {edges.length === 0 ? (
        <p className="quiet">không đo được lời gọi nào</p>
      ) : (
        <ul>
          {edges.map((edge) => (
            <li key={`${edge[end]}/${edge.type}`}>
              <span>
                {edge[end]}
                {EDGE_TYPES[edge.type] && <span className="quiet"> {EDGE_TYPES[edge.type]}</span>}
              </span>
              <span className="number">
                {edge.calls == null ? '' : `${formatCount(edge.calls)} lần`}
                {edge.errors ? <b className="measured">, {formatCount(edge.errors)} lỗi</b> : ''}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
