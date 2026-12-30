import {
  keyOf,
  type Evidence,
  type Graph,
  type IncidentDetail,
  type RankedService,
  type Timeline,
} from '../api';
import { EvidenceRow } from '../components/EvidenceRow';
import { Ranking } from '../components/Ranking';
import { ScoreParts } from '../components/ScoreParts';
import { Suspect, View } from '../components/View';
import { evidenceModality, modalityLabel, showsLatencyRange } from '../lib/format.mjs';
import { hrefTo } from '../lib/route.mjs';
import { callersInstead, onlyUsualTraces, unsupportedReason, usedCells } from '../lib/story.mjs';

interface Props {
  incident: IncidentDetail;
  evidence: Evidence[];
  timeline: Timeline | null;
  graph: Graph | null;
  selected: string | null;
  next: React.ComponentProps<typeof View>['next'];
}

/** Vì sao một service đứng ở hạng của nó: bằng chứng trước, cách tính điểm sau. */
export function WhySuspect({ incident, evidence, timeline, graph, selected, next }: Props) {
  const candidate = incident.ranking.find((entry) => entry.service === selected);
  const own = evidence.filter(
    (item) =>
      item.candidate === selected &&
      // Nguồn không có dữ liệu mà engine vẫn ghi "tín hiệu cao nhất": con số đó không nói lên điều gì.
      (item.stance === 'supports' ||
        !candidate?.missing_modalities.includes(evidenceModality(item))),
  );

  return (
    <View
      title={
        !candidate ? (
          selected ? (
            `Engine không xếp hạng ${selected}`
          ) : (
            'Engine không nghi ngờ service nào'
          )
        ) : candidate.rank === 1 ? (
          <>
            Vì sao nghi ngờ <Suspect>{candidate.service}</Suspect>
          </>
        ) : (
          `Vì sao ${candidate.service} chỉ đứng hạng ${candidate.rank}`
        )
      }
      lead={
        <p>
          {incident.ranking.length > 0
            ? leadOf(selected, candidate, own)
            : 'File kết quả không có bảng xếp hạng nào cho sự cố này.'}
        </p>
      }
      next={next}
    >
      <div className="split">
        <div className="split-main">
          {candidate && (
            <>
              <EvidenceList candidate={candidate} evidence={own} />
              <ScoreParts
                candidate={candidate}
                weights={incident.weights}
                note={scoreNote(candidate, own, incident, timeline, graph)}
              />
            </>
          )}
        </div>
        {incident.ranking.length > 0 && (
          <Ranking
            ranking={incident.ranking}
            selected={selected}
            hrefOf={(service) => hrefTo(keyOf(incident), 'bang-chung', service)}
          />
        )}
      </div>
    </View>
  );
}

function leadOf(selected: string | null, candidate: RankedService | undefined, own: Evidence[]) {
  if (!candidate) {
    return selected === 'gateway'
      ? 'Tín hiệu ở gateway được quy cho service đứng sau nó.'
      : 'Chọn một service trong bảng xếp hạng.';
  }
  const supports = own.filter((item) => item.stance === 'supports');
  if (supports.length > 0) {
    const sources = [...new Set(supports.map((item) => modalityLabel(evidenceModality(item))))];
    return `Có ${supports.length} bằng chứng, lấy từ ${sources.join(', ')}. Bấm vào một dòng để xem chi tiết.`;
  }
  return own.length > 0
    ? 'Không có bằng chứng nào tính cho service này. Dưới đây là tín hiệu cao nhất, vẫn dưới ngưỡng.'
    : 'Không có bằng chứng nào tính cho service này.';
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
    return 'Bằng chứng ở trên không cộng điểm, vì số span chậm không nhiều hơn đáng kể so với lúc bình thường.';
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

function EvidenceList({ candidate, evidence }: { candidate: RankedService; evidence: Evidence[] }) {
  const missing = candidate.missing_modalities;
  const supports = evidence.filter((item) => item.stance === 'supports');
  const others = evidence.filter((item) => item.stance !== 'supports');
  const list = (items: Evidence[]) => (
    <ul className="evidence-list">
      {items.map((item, index) => (
        <EvidenceRow key={`${candidate.service}/${index}`} item={item} />
      ))}
    </ul>
  );
  return (
    <section>
      {supports.length > 0 && list(supports)}
      {supports.length > 0 && others.length > 0 && <h3>Tín hiệu dưới ngưỡng</h3>}
      {others.length > 0 && list(others)}
      {missing.length > 0 && (
        <p className="quiet">
          Không có {missing.map(modalityLabel).join(', ')} của service này trong khoảng được xét.
        </p>
      )}
      {evidence.some(showsLatencyRange) && (
        <details className="more">
          <summary>Vì sao độ trễ p95 ghi theo khoảng?</summary>
          <p>
            p95 là mức mà 95% số lời gọi không vượt quá. Metric chỉ đếm số lời gọi rơi vào từng
            khoảng thời gian, không giữ thời gian của từng lời gọi. Số lẻ trong câu gốc là số nội
            suy.
          </p>
        </details>
      )}
    </section>
  );
}
