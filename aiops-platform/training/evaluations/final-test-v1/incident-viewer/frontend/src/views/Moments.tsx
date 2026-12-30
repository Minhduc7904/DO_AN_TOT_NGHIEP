import type { IncidentDetail, Loaded, Timeline } from '../api';
import { Heatmap } from '../components/Heatmap';
import { Missing } from '../components/Status';
import { View } from '../components/View';

interface Props {
  incident: IncidentDetail;
  timeline: Loaded<[Timeline]>;
  next: React.ComponentProps<typeof View>['next'];
}

export function Moments({ incident, timeline, next }: Props) {
  return (
    <View
      title="Từng service bất thường lúc nào"
      lead={
        <p>
          Mỗi hàng là một service, đọc từ trái sang phải theo giờ. Ô càng đậm thì service càng khác
          lúc bình thường.
        </p>
      }
      next={next}
    >
      {timeline.state === 'ready' ? (
        <Heatmap timeline={timeline.data[0]} incident={incident} />
      ) : (
        <Missing loaded={timeline} />
      )}
    </View>
  );
}
