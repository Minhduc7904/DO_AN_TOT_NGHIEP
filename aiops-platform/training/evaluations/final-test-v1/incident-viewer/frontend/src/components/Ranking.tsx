import type { RankedService } from '../api';
import { formatScore } from '../lib/format.mjs';

interface Props {
  ranking: RankedService[];
  selected: string | null;
  onSelect: (service: string) => void;
}

/** Điểm in ra là 0,000 thì gộp lại: chúng không giúp người đọc so sánh. */
const scored = (entry: RankedService) => (entry.score ?? 0) >= 0.0005;

export function Ranking({ ranking, selected, onSelect }: Props) {
  const rest = ranking.filter((entry) => !scored(entry));
  const list = (entries: RankedService[]) => (
    <ol className="ranking">
      {entries.map((entry) => (
        <li key={entry.service}>
          <button
            type="button"
            aria-pressed={entry.service === selected}
            className={entry.rank === 1 ? 'rank rank-first' : 'rank'}
            onClick={() => onSelect(entry.service)}
          >
            <span>{entry.rank}</span>
            <span>{entry.service}</span>
            <span className="number">{formatScore(entry.score)}</span>
          </button>
        </li>
      ))}
    </ol>
  );
  return (
    <aside className="aside">
      <h2>Xếp hạng</h2>
      <p className="quiet">Chọn một service để xem bằng chứng của nó.</p>
      {list(ranking.filter(scored))}
      {rest.length > 0 && (
        <details open={rest.some((entry) => entry.service === selected) || undefined}>
          <summary>{rest.length} service được 0 điểm</summary>
          {list(rest)}
        </details>
      )}
    </aside>
  );
}
