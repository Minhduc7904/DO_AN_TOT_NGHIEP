import type { IncidentDetail, RankedService } from '../api';
import { formatScore, SCORE_PARTS } from '../lib/format.mjs';

interface Props {
  candidate: RankedService;
  weights: IncidentDetail['weights'];
  /** Câu giải thích khi điểm trông không khớp với bằng chứng ở trên. */
  note: string | null;
}

/** Năm phần của điểm. Khung dài theo trọng số, phần tô là điểm đạt được. */
export function ScoreParts({ candidate, weights, note }: Props) {
  const { components } = candidate;
  if (!components || !weights) return null;
  const heaviest = Math.max(...SCORE_PARTS.map(([key]) => weights[key] ?? 0));
  return (
    <section className="score">
      <h2>Vì sao được {formatScore(candidate.score)} điểm</h2>
      <p className="quiet">
        Engine đặt năm câu hỏi. Khung càng dài thì câu hỏi càng quan trọng, phần tô đen là điểm đạt
        được. Điểm chỉ để xếp hạng, không phải xác suất.
      </p>
      <ul>
        {SCORE_PARTS.map(([key, question]) => {
          const value = components[key];
          const weight = weights[key];
          const missing = value == null || weight == null;
          return (
            <li key={key}>
              <span>
                <b>{key}</b> {question}
              </span>
              <span className="score-track" aria-hidden="true">
                <span style={{ width: `${((weight ?? 0) / heaviest) * 100}%` }}>
                  <i style={{ width: `${(value ?? 0) * 100}%` }} />
                </span>
              </span>
              <span className="number">
                {missing ? (
                  'không có'
                ) : (
                  <>
                    <b>{formatScore(value * weight)}</b> trên {formatScore(weight)}
                  </>
                )}
              </span>
            </li>
          );
        })}
      </ul>
      {note && <p className="score-note">{note}</p>}
    </section>
  );
}
