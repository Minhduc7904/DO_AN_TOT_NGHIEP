import type { Graph, IncidentDetail, Loaded } from '../api';
import { Connections, ServiceGraph } from '../components/ServiceGraph';
import { Missing } from '../components/Status';
import { Suspect, View } from '../components/View';
import { formatTime, routeOf } from '../lib/format.mjs';
import { hrefTo } from '../lib/route.mjs';
import { callersInstead } from '../lib/story.mjs';

interface Props {
  incident: IncidentDetail;
  graph: Loaded<[Graph]>;
  abnormal: Set<string> | null;
  selected: string | null;
  onSelect: (service: string) => void;
  next: React.ComponentProps<typeof View>['next'];
}

export function Spread({ incident, graph, abnormal, selected, onSelect, next }: Props) {
  const { top1 } = incident;
  const path = top1?.propagation_path ?? [];
  const [, ...reached] = path;
  const { apart } = routeOf(top1?.service ?? '', path, incident.symptom_service);
  const ready = graph.state === 'ready' ? graph.data[0] : null;
  const callers = callersInstead(ready?.edges ?? [], top1);
  const ranked = incident.ranking.some((entry) => entry.service === selected);

  return (
    <View
      title={
        !top1 ? (
          'Các service gọi nhau thế nào'
        ) : reached.length > 0 ? (
          <>
            Lỗi lan từ <Suspect>{top1.service}</Suspect> sang {reached.join(', rồi ')}
          </>
        ) : (
          <>
            Engine không ghi đường lan nào từ <Suspect>{top1.service}</Suspect>
          </>
        )
      }
      lead={
        <p>
          {reached.length > 0 && 'Mũi tên vàng là hướng lỗi lan, do engine suy ra. '}
          {reached.length > 0 &&
            apart &&
            `${apart}, nơi có triệu chứng đầu tiên, không nằm trên đường engine ghi. `}
          {callers.length > 0 &&
            top1 &&
            `${callers.join(', ')} gọi ${top1.component}, nhưng engine tính kết nối này cho ${top1.service} vì ${top1.service} sở hữu nó. `}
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
            abnormal={abnormal}
            selected={selected}
            onSelect={onSelect}
          />
          {selected && (
            <section aria-live="polite">
              <h2>
                Kết nối của {selected}{' '}
                {ranked && selected !== top1?.service && (
                  <a
                    className="aside-link"
                    href={hrefTo(
                      [incident.run_id, incident.analysis_id, incident.incident_id],
                      'bang-chung',
                    )}
                  >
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
