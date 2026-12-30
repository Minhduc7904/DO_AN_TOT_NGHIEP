import type { Evidence, IncidentDetail, RankedService } from '../api';
import { EvidenceRow } from '../components/EvidenceRow';
import { Ranking } from '../components/Ranking';
import { ScoreParts } from '../components/ScoreParts';
import { Suspect, View } from '../components/View';
import {
  evidenceModality,
  highWithoutEvidence,
  modalityLabel,
  showsLatencyRange,
} from '../lib/format.mjs';

interface Props {
  incident: IncidentDetail;
  evidence: Evidence[];
  selected: string | null;
  onSelect: (service: string) => void;
  next: React.ComponentProps<typeof View>['next'];
}

/** Vì sao một service đứng ở hạng của nó: bằng chứng trước, cách tính điểm sau. */
export function WhySuspect({ incident, evidence, selected, onSelect, next }: Props) {
  const candidate = incident.ranking.find((entry) => entry.service === selected);
  const own = evidence.filter((item) => item.candidate === selected);

  const select = (service: string) => {
    onSelect(service);
    // Màn hình hẹp: bảng xếp hạng nằm dưới bằng chứng, không cuộn thì tưởng bấm không có tác dụng.
    if (window.matchMedia('(max-width: 900px)').matches) window.scrollTo(0, 0);
  };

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
              <ScoreParts candidate={candidate} weights={incident.weights} />
            </>
          )}
        </div>
        {incident.ranking.length > 0 && (
          <Ranking ranking={incident.ranking} selected={selected} onSelect={select} />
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
    ? 'Các tín hiệu tính cho service này đều dưới ngưỡng. Dưới đây là tín hiệu cao nhất trong số đó.'
    : 'File kết quả không ghi bằng chứng nào cho service này.';
}

function EvidenceList({ candidate, evidence }: { candidate: RankedService; evidence: Evidence[] }) {
  const missing = candidate.missing_modalities;
  const supports = evidence.filter((item) => item.stance === 'supports');
  const others = evidence.filter((item) => item.stance !== 'supports');
  const list = (items: Evidence[]) => (
    <ul className="evidence-list">
      {items.map((item, index) => (
        <EvidenceRow key={`${candidate.service}/${index}`} item={item} missing={missing} />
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
      {supports.length === 0 && highWithoutEvidence(candidate.components) && (
        <p className="quiet">
          Không có bằng chứng mà điểm vẫn khác 0, vì phần A và T tính cả những kết nối service này
          gọi ra ngoài. Khi một kết nối chậm hoặc lỗi, bằng chứng được ghi cho service sở hữu đầu
          kia.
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
