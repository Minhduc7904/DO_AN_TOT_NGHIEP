import type { Ref } from 'react';

import type { Evidence, IncidentDetail, RankedService } from '../api';
import {
  formatScore,
  highWithoutEvidence,
  mechanismSentence,
  modalityLabel,
  SCORE_PARTS,
  showsLatencyRange,
} from '../lib/format.mjs';
import { EvidenceCard } from './EvidenceCard';

interface Props {
  candidate: RankedService;
  weights: IncidentDetail['weights'];
  evidence: Evidence[];
  panelRef: Ref<HTMLElement>;
}

export function CandidatePanel({ candidate, weights, evidence, panelRef }: Props) {
  const supports = evidence.filter((item) => item.stance === 'supports');
  const refutes = evidence.filter((item) => item.stance !== 'supports');
  return (
    <section className="candidate" id="bang-chung" ref={panelRef}>
      <h2>
        Bằng chứng của {candidate.service} <span className="quiet">hạng {candidate.rank}</span>
      </h2>
      {candidate.missing_modalities.length > 0 && (
        <p className="quiet">
          Không có {candidate.missing_modalities.map(modalityLabel).join(', ')} của service này
          trong khoảng được xét.
        </p>
      )}

      {supports.length > 0 && (
        <>
          <p>
            Cơ chế: <b>{mechanismSentence(candidate)}</b>
          </p>
          <ul className="evidence-list">
            {supports.map((item, index) => (
              <EvidenceCard key={index} item={item} />
            ))}
          </ul>
        </>
      )}

      {refutes.length > 0 && (
        <>
          <h3>Không thấy dấu hiệu bất thường rõ</h3>
          <p>Các tín hiệu tính cho service này đều dưới ngưỡng. Tín hiệu cao nhất trong số đó:</p>
          <ul className="evidence-list evidence-refutes">
            {refutes.map((item, index) => (
              <EvidenceCard key={index} item={item} missing={candidate.missing_modalities} />
            ))}
          </ul>
        </>
      )}

      {evidence.some(showsLatencyRange) && (
        <p className="quiet">
          p95 là mức mà 95% số lời gọi không vượt quá. Nó hiện theo khoảng vì metric chỉ đếm số lời
          gọi rơi vào từng khoảng thời gian, không giữ thời gian của từng lời gọi. Số lẻ trong câu
          gốc là số nội suy.
        </p>
      )}
      {evidence.length === 0 && <p>File kết quả không ghi bằng chứng nào cho service này.</p>}

      <ScoreTable candidate={candidate} weights={weights} />
      {supports.length === 0 && highWithoutEvidence(candidate.components) && (
        <p className="quiet">
          A và T vẫn có thể cao dù không có bằng chứng. Hai mức này tính cả những kết nối mà service
          này gọi ra ngoài, và A chỉ so các service với nhau. Khi một kết nối chậm hoặc lỗi, bằng
          chứng được ghi cho service sở hữu đầu kia của kết nối.
        </p>
      )}
    </section>
  );
}

function ScoreTable({ candidate, weights }: Pick<Props, 'candidate' | 'weights'>) {
  if (!candidate.components || !weights) return null;
  return (
    <table className="score">
      <caption>
        Vì sao {candidate.service} được {formatScore(candidate.score)} điểm
      </caption>
      <thead>
        <tr>
          <th scope="col">Câu hỏi engine đặt ra (trả lời từ 0 tới 1)</th>
          <th scope="col" className="number">
            Mức
          </th>
          <th scope="col" className="number">
            Trọng số
          </th>
          <th scope="col" className="number">
            Đóng góp
          </th>
        </tr>
      </thead>
      <tbody>
        {SCORE_PARTS.map(([key, question]) => {
          const value = candidate.components?.[key];
          const weight = weights[key];
          return (
            <tr key={key}>
              <th scope="row">
                <b>{key}</b> {question}
              </th>
              <td className="number">
                {formatScore(value)}
                <span className="meter" aria-hidden="true">
                  <span style={{ width: `${(value ?? 0) * 100}%` }} />
                </span>
              </td>
              <td className="number">{formatScore(weight)}</td>
              <td className="number">
                {value == null || weight == null ? 'không có' : formatScore(value * weight)}
              </td>
            </tr>
          );
        })}
      </tbody>
      <tfoot>
        <tr>
          <th scope="row" colSpan={3}>
            Tổng
          </th>
          <td className="number">{formatScore(candidate.score)}</td>
        </tr>
      </tfoot>
    </table>
  );
}
