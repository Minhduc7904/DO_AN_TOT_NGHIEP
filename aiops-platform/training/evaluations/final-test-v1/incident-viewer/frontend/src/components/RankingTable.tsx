import type { RankedService } from '../api';
import { formatScore } from '../lib/format.mjs';

interface Props {
  ranking: RankedService[];
  selected: string | null;
  onSelect: (service: string) => void;
}

export function RankingTable({ ranking, selected, onSelect }: Props) {
  return (
    <section className="ranking">
      <h2>Xếp hạng {ranking.length} service</h2>
      <p className="quiet">Chọn một service để xem điểm và bằng chứng.</p>
      <ol>
        {ranking.map((entry) => (
          <li key={entry.service}>
            <button
              type="button"
              aria-pressed={entry.service === selected}
              className={entry.rank === 1 ? 'rank rank-first' : 'rank'}
              onClick={() => onSelect(entry.service)}
            >
              <span className="rank-number">{entry.rank}</span>
              <span className="rank-name">{entry.service}</span>
              <span className="track" aria-hidden="true">
                <span className="bar" style={{ width: `${(entry.score ?? 0) * 100}%` }} />
              </span>
              <span className="rank-score">{formatScore(entry.score)}</span>
            </button>
          </li>
        ))}
      </ol>
    </section>
  );
}
