import { useState } from 'react';

import type { Evidence, Graph, IncidentDetail, Loaded, Timeline } from '../api';
import { focusOf } from '../lib/focus.mjs';
import { callersInstead, countedElsewhere, usedCells } from '../lib/story.mjs';
import type { abnormalServices } from '../lib/timeline.mjs';
import { Card, Choice } from './Card';
import { Focus, FocusLegend } from './Focus';
import { ServiceGraph } from './ServiceGraph';
import { Missing } from './Status';

interface Props {
  incident: IncidentDetail;
  evidence: Evidence[];
  graph: Loaded<[Graph]>;
  /** null khi không đọc được dòng thời gian. */
  timeline: Timeline | null;
  abnormal: ReturnType<typeof abnormalServices> | null;
  selected: string | null;
  hrefOf: (service: string) => string;
  onPick: () => void;
}

/** Sơ đồ service và đường lỗi lan: mặc định chỉ vẽ service liên quan, bấm nút thì hiện cả hệ thống. */
export function Spread(props: Props) {
  const { incident, evidence, graph, timeline, abnormal, selected, hrefOf, onPick } = props;
  const [whole, setWhole] = useState(false);
  const { top1 } = incident;
  const path = top1?.propagation_path ?? [];
  const reached = path.slice(1);
  const ready = graph.state === 'ready' ? graph.data[0] : null;
  const firstSymptoms = new Set([incident.symptom_service, ...incident.symptom_ties]);
  const whenAbnormal = (when: 'scored' | 'later') =>
    [...(abnormal ?? [])].filter(([, found]) => found === when).map(([service]) => service);
  const involved = [...[...firstSymptoms].filter((s) => s !== null), ...whenAbnormal('scored')];
  const drawing = ready && top1 ? focusOf(ready, top1, involved, evidence) : null;
  const later = whenAbnormal('later').filter((service) => service !== top1?.service);

  const callers = callersInstead(ready?.edges ?? [], top1);
  const gatewayElsewhere =
    top1 !== null && !path.includes('gateway') && countedElsewhere(usedCells(timeline, 'gateway'));
  const apart = [...firstSymptoms].filter(
    (service) =>
      service &&
      service !== top1?.service &&
      !path.includes(service) &&
      !(service === 'gateway' && gatewayElsewhere),
  );
  const shown = drawing && !whole;
  return (
    <Card
      className={ready && !shown ? 'spread-card spread-whole' : 'spread-card'}
      title={
        reached.length > 0
          ? `Lỗi lan rõ nhất từ ${path[0]} sang ${reached.join(', rồi ')}`
          : top1
            ? 'Các service liên quan'
            : 'Các service gọi nhau thế nào'
      }
      action={
        drawing && (
          <Choice
            label="Phạm vi sơ đồ"
            options={['Liên quan', 'Cả hệ thống']}
            wide={whole}
            onChange={setWhole}
          />
        )
      }
    >
      {!ready ? (
        <Missing loaded={graph} />
      ) : shown ? (
        <Focus {...{ drawing, selected, firstSymptoms, hrefOf, onPick }} />
      ) : (
        <ServiceGraph graph={ready} {...{ incident, abnormal, selected, hrefOf, onPick }} />
      )}
      <div className="more-row">
        {drawing && shown && <FocusLegend drawing={drawing} />}
        {top1 && ready && (
          <details className="more">
            <summary>Cách đọc sơ đồ</summary>
            <p>
              Mũi tên mảnh đi từ bên gọi sang bên được gọi. Mũi tên đỏ dày là hướng lỗi lan.
              {shown && ' Số trên mũi tên là thời gian phản hồi p95 hoặc số span trong trace.'}
            </p>
            {reached.length > 0 ? (
              <p>
                Đường lan do engine suy ra. Engine chỉ ghi một đường, nên service khác vẫn có thể bị
                ảnh hưởng.
              </p>
            ) : (
              <p>Engine không ghi đường lỗi lan nào từ {top1.service}.</p>
            )}
            {gatewayElsewhere && (
              <p>
                Bất thường ở gateway nằm trên lời gọi của nó sang service khác. Engine tính cho
                service được gọi, nên không coi gateway là một chặng lan.
              </p>
            )}
            {apart.length > 0 && (
              <p>
                {apart.join(' và ')} có triệu chứng đầu tiên nhưng{' '}
                {reached.length > 0
                  ? 'không nằm trên đường này.'
                  : 'engine không ghi đường nào tới đó.'}
              </p>
            )}
            {callers.length > 0 && (
              <p>
                {callers.join(', ')} gọi {top1.component}, nhưng engine tính lời gọi này cho{' '}
                {top1.service} vì {top1.service} sở hữu {top1.component}.
              </p>
            )}
            <p>
              Sơ đồ chỉ tính tới lúc phát hiện.
              {later.length > 0 && ` Sau đó ${later.join(', ')} cũng bất thường.`}
            </p>
          </details>
        )}
      </div>
    </Card>
  );
}
