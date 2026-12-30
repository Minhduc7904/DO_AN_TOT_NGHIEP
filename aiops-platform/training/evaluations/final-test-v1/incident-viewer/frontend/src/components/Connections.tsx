import type { Graph } from '../api';
import { formatCount } from '../lib/format.mjs';
import { connectionsOf } from '../lib/topology.mjs';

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
