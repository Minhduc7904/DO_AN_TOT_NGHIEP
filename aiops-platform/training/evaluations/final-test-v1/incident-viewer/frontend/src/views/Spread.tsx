import { keyOf, type Graph, type IncidentDetail, type Loaded, type Timeline } from '../api';
import { Connections, ServiceGraph } from '../components/ServiceGraph';
import { Missing } from '../components/Status';
import { Suspect, View } from '../components/View';
import { formatTime } from '../lib/format.mjs';
import { hrefTo } from '../lib/route.mjs';
import { callersInstead, countedElsewhere, usedCells } from '../lib/story.mjs';
import { abnormalServices } from '../lib/timeline.mjs';

interface Props {
  incident: IncidentDetail;
  graph: Loaded<[Graph]>;
  /** null khi không đọc được dòng thời gian. */
  timeline: Timeline | null;
  selected: string | null;
  next: React.ComponentProps<typeof View>['next'];
}

export function Spread({ incident, graph, timeline, selected, next }: Props) {
  const { top1 } = incident;
  const path = top1?.propagation_path ?? [];
  const [, ...reached] = path;
  const ready = graph.state === 'ready' ? graph.data[0] : null;
  const gatewayElsewhere =
    top1 !== null && !path.includes('gateway') && countedElsewhere(usedCells(timeline, 'gateway'));
  const apart = [incident.symptom_service, ...incident.symptom_ties].filter(
    (service) =>
      service &&
      service !== top1?.service &&
      !path.includes(service) &&
      !(service === 'gateway' && gatewayElsewhere),
  );
  const callers = callersInstead(ready?.edges ?? [], top1);
  const ranked = incident.ranking.some((entry) => entry.service === selected);

  return (
    <View
      title={
        !top1 ? (
          'Các service gọi nhau thế nào'
        ) : reached.length > 0 ? (
          <>
            Đường lan rõ nhất: từ <Suspect>{top1.service}</Suspect> sang {reached.join(', rồi ')}
          </>
        ) : (
          <>
            Engine không ghi đường lan nào từ <Suspect>{top1.service}</Suspect>
          </>
        )
      }
      lead={
        <p>
          {reached.length > 0 &&
            'Mũi tên vàng là hướng lỗi lan, do engine suy ra. Engine chỉ ghi một đường, nên service khác vẫn có thể bị ảnh hưởng. '}
          {gatewayElsewhere &&
            'Bất thường ở gateway nằm trên lời gọi của nó sang service khác. Engine tính cho service được gọi, nên không coi gateway là một chặng lan. '}
          {top1 &&
            apart.length > 0 &&
            `${apart.join(' và ')} có triệu chứng đầu tiên nhưng ${reached.length > 0 ? 'không nằm trên đường này' : 'engine không ghi đường nào tới đó'}. `}
          {callers.length > 0 &&
            top1 &&
            `${callers.join(', ')} gọi ${top1.component}, nhưng engine tính lời gọi này cho ${top1.service} vì ${top1.service} sở hữu ${top1.component}. `}
          {ready && 'Bấm vào một service để xem nó gọi ai và ai gọi nó.'}
        </p>
      }
      next={next}
    >
      {ready ? (
        <>
          <ServiceGraph
            graph={ready}
            incident={incident}
            abnormal={timeline && abnormalServices(timeline, incident)}
            selected={selected}
          />
          {selected && (
            <section aria-live="polite">
              <h2>
                Kết nối của {selected}{' '}
                {ranked && selected !== top1?.service && (
                  <a className="aside-link" href={hrefTo(keyOf(incident), 'bang-chung', selected)}>
                    Xem bằng chứng của {selected}
                  </a>
                )}
              </h2>
              <Connections graph={ready} service={selected} />
              <p className="quiet">
                Đếm từ {formatTime(ready.window_start)} tới {formatTime(ready.window_end)} UTC,
                không tính lời gọi thăm dò định kỳ.
              </p>
            </section>
          )}
        </>
      ) : (
        <Missing loaded={graph} />
      )}
    </View>
  );
}
