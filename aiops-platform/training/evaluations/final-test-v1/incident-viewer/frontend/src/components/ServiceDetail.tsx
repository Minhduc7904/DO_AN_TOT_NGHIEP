import type { Evidence, Graph, IncidentDetail, RankedService, Timeline } from '../api';
import {
  evidenceModality,
  formatScore,
  formatTime,
  modalityLabel,
  showsLatencyRange,
} from '../lib/format.mjs';
import {
  callersInstead,
  onlyUsualTraces,
  proofFirst,
  unsupportedReason,
  usedCells,
} from '../lib/story.mjs';
import { Card } from './Card';
import { Connections } from './Connections';
import { EvidenceRow } from './EvidenceRow';
import { ScoreParts } from './ScoreParts';

interface Props {
  id: string;
  incident: IncidentDetail;
  evidence: Evidence[];
  timeline: Timeline | null;
  graph: Graph | null;
  selected: string | null;
  onSelect: (service: string) => void;
}

/** Mọi điều về service đang chọn: bằng chứng, cách tính điểm, lời gọi. Mặc định là nghi ngờ số 1. */
export function ServiceDetail(props: Props) {
  const { id, incident, evidence, timeline, graph, selected, onSelect } = props;
  if (!selected) {
    return (
      <Card id={id} title="Chi tiết service">
        <p className="quiet">
          {graph ? 'Bấm vào một service trên sơ đồ để xem.' : 'Engine không xếp hạng service nào.'}
        </p>
      </Card>
    );
  }
  const { ranking } = incident;
  const candidate = ranking.find((entry) => entry.service === selected);
  const own = evidence.filter(
    (item) =>
      item.candidate === selected &&
      // Nguồn không có dữ liệu mà engine vẫn ghi "tín hiệu cao nhất": con số đó không nói lên điều gì.
      (item.stance === 'supports' ||
        !candidate?.missing_modalities.includes(evidenceModality(item))),
  );
  const note = candidate ? scoreNote(candidate, own, incident, timeline, graph) : null;
  return (
    <Card
      id={id}
      title={candidate?.rank === 1 ? `Vì sao nghi ngờ ${selected}` : `Chi tiết của ${selected}`}
      action={
        <label className="pick">
          Xem service
          <select value={selected} onChange={(event) => onSelect(event.target.value)}>
            {ranking.map(({ service, rank }) => (
              <option key={service} value={service}>
                {rank}. {service}
              </option>
            ))}
            {!candidate && <option value={selected}>{selected}</option>}
          </select>
        </label>
      }
    >
      <div className="detail" key={selected}>
        <section>
          <h3>Bằng chứng</h3>
          <EvidencePart
            selected={selected}
            candidate={candidate}
            refused={ranking.length === 0}
            own={own}
            note={note}
            component={selected === incident.top1?.service ? incident.top1.component : null}
          />
          {graph && (
            // Service không được xếp hạng thì lời gọi là điều duy nhất có thể xem, nên mở sẵn.
            <details className="more" open={!candidate}>
              <summary>Lời gọi vào và ra của {selected}</summary>
              <Connections graph={graph} service={selected} />
              <p>
                Đếm từ {formatTime(graph.window_start)} tới {formatTime(graph.window_end)} UTC,
                không tính lời gọi thăm dò định kỳ.
              </p>
            </details>
          )}
        </section>
        <section>
          <h3>
            {candidate
              ? `Cách tính ${formatScore(candidate.score)} điểm, hạng ${candidate.rank}`
              : 'Điểm'}
          </h3>
          {!candidate ? (
            <p className="quiet">Engine không xếp hạng service này.</p>
          ) : candidate.components && incident.weights ? (
            <ScoreParts
              candidate={candidate}
              weights={incident.weights}
              suspect={selected === incident.top1?.service}
              note={note}
            />
          ) : (
            <p className="quiet">File kết quả không ghi cách tính điểm của {selected}.</p>
          )}
        </section>
      </div>
    </Card>
  );
}

interface EvidencePartProps {
  selected: string;
  candidate: RankedService | undefined;
  /** Engine không xếp hạng service nào. */
  refused: boolean;
  own: Evidence[];
  note: string | null;
  /** Thành phần bị nghi nêu ở tiêu đề; null khi service này không phải nghi ngờ số 1. */
  component: string | null;
}

function EvidencePart(props: EvidencePartProps) {
  const { selected, candidate, refused, own, note, component } = props;
  if (!candidate) {
    return (
      <p>
        {selected === 'gateway'
          ? 'Tín hiệu ở gateway được quy cho service đứng sau nó, nên gateway không có bằng chứng riêng.'
          : refused
            ? 'Engine không xếp hạng service nào, nên file kết quả không ghi bằng chứng.'
            : `Không có bằng chứng nào cho ${selected}.`}
      </p>
    );
  }
  const supports = proofFirst(
    own.filter((item) => item.stance === 'supports'),
    component,
  );
  const shown = supports.length > 0 ? supports : own;
  const rest = own.filter((item) => !shown.includes(item));
  const missing = candidate.missing_modalities;
  return (
    <>
      {supports.length === 0 && (
        <p>
          {note
            ? 'Không có bằng chứng nào, lý do ở cạnh bên.'
            : 'Không có bằng chứng nào tính cho service này.'}
          {own.length > 0 && ' Dưới đây là tín hiệu cao nhất, vẫn dưới ngưỡng.'}
        </p>
      )}
      {shown.length > 0 && <EvidenceList items={shown} />}
      {rest.length > 0 && (
        <details className="more">
          <summary>Xem thêm {rest.length} tín hiệu dưới ngưỡng</summary>
          <EvidenceList items={rest} />
        </details>
      )}
      {missing.length > 0 && (
        <p className="quiet">
          Không có {missing.map(modalityLabel).join(', ')} của service này trong khoảng được xét.
        </p>
      )}
      {own.some((item) => showsLatencyRange(item) || item.kind === 'trace') && (
        <details className="more">
          <summary>p95 và span là gì?</summary>
          <p>
            p95 là mức mà 95% số lời gọi không vượt quá. Nó ghi theo khoảng, vì metric chỉ đếm số
            lời gọi rơi vào từng khoảng thời gian. Số lẻ trong câu gốc là số nội suy.
          </p>
          <p>Span là một lần xử lý hoặc một lời gọi được ghi lại trong trace.</p>
        </details>
      )}
    </>
  );
}

function EvidenceList({ items }: { items: Evidence[] }) {
  return (
    <ul className="evidence-list">
      {items.map((item, index) => (
        <EvidenceRow key={index} item={item} />
      ))}
    </ul>
  );
}

/** Điểm và bằng chứng đôi khi trông trái nhau; mỗi trường hợp có một lý do khác nhau trong engine. */
function scoreNote(
  candidate: RankedService,
  own: Evidence[],
  { top1 }: IncidentDetail,
  timeline: Timeline | null,
  graph: Graph | null,
) {
  const { service, components } = candidate;
  const supports = own.filter((item) => item.stance === 'supports');
  if (onlyUsualTraces(components, supports)) {
    return 'Có bằng chứng mà không cộng điểm, vì số span chậm không nhiều hơn đáng kể so với lúc bình thường.';
  }
  if (supports.length === 0) {
    switch (unsupportedReason(components, usedCells(timeline, service))) {
      case 'calls':
        return (
          `Không có bằng chứng mà vẫn có điểm, vì ${service} gọi sang nơi khác và lời gọi đó bất thường. Phần A và T tính cả lời gọi này, còn bằng chứng được ghi cho service sở hữu đầu kia.` +
          ((components?.P ?? 0) >= 0.05
            ? ' Phần P là triệu chứng ở các service khác mà nó có thể gây ra.'
            : '')
        );
      case 'relative':
        return `Không có bằng chứng mà vẫn có điểm, vì phần ${(components?.E ?? 0) >= 0.05 ? 'A và E' : 'A'} chỉ so các service với nhau. Service cao hơn các service còn lại vẫn được điểm, dù chưa vượt ngưỡng.`;
    }
  }
  const callers = service === top1?.service ? callersInstead(graph?.edges ?? [], top1) : [];
  return callers.length > 0 && (components?.A ?? 1) < 0.05
    ? `Phần A gần 0 vì bất thường đo được ở bên gọi là ${callers.join(', ')}. Phần E tính lời gọi này cho ${service}, vì ${service} sở hữu ${top1?.component}.`
    : null;
}
