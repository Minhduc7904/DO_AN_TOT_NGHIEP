import { useState } from 'react';

import type { IncidentDetail } from '../api';
import { formatScore } from '../lib/format.mjs';
import { Card } from './Card';

interface Props {
  incident: IncidentDetail;
  selected: string | null;
  hrefOf: (service: string) => string;
  onPick: () => void;
}

const SHORT = 5;

/** Service theo điểm của engine. Mấy hạng đầu là đủ thấy cách biệt; phần còn lại mở ra khi cần. */
export function Ranking({ incident, selected, hrefOf, onPick }: Props) {
  const [all, setAll] = useState(false);
  const { ranking, top1 } = incident;
  const shown = ranking.filter(
    ({ service }, index) => all || index < SHORT || service === selected,
  );
  return (
    <Card title="Xếp hạng" lead="Điểm 0–1, không phải xác suất.">
      <ol className="ranking">
        {/* Thang của thanh là 0 tới 1, không kéo hạng nhất cho đầy khung. */}
        {shown.map(({ service, rank, score }) => (
          <li key={service} value={rank}>
            <a
              className={service === top1?.service ? 'rank rank-first' : 'rank'}
              href={hrefOf(service)}
              aria-current={service === selected ? 'true' : undefined}
              onClick={onPick}
            >
              <span className="rank-place">{rank}</span>
              <span className="rank-name">{service}</span>
              <span className="number">{formatScore(score)}</span>
              <span className="rank-track" aria-hidden="true">
                <i style={{ width: `${(score ?? 0) * 100}%` }} />
              </span>
            </a>
          </li>
        ))}
      </ol>
      {ranking.length > SHORT && (
        <button type="button" className="link" onClick={() => setAll(!all)}>
          {all ? 'Thu gọn' : `Xem đủ ${ranking.length} service`}
        </button>
      )}
    </Card>
  );
}
