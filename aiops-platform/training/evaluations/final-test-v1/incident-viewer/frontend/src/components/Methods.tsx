import type { IncidentDetail } from '../api';
import { methodLabel } from '../lib/format.mjs';
import { groupMethods } from '../lib/story.mjs';
import { Card } from './Card';

/** Nghi ngờ số 1 của các phương pháp so sánh; không có phương pháp nào thì không hiện. */
export function Methods({ id, incident }: { id: string; incident: IncidentDetail }) {
  const suspect = incident.top1?.service ?? null;
  const others = Object.entries(incident.top1_by_method).filter(
    ([method]) => method !== 'rca-engine',
  );
  if (others.length === 0) return null;
  const agreed = others.filter(([, service]) => service === suspect).length;
  return (
    <Card
      id={id}
      title={
        suspect
          ? `${agreed} trong ${others.length} phương pháp khác cũng nghi ngờ ${suspect}`
          : 'Các phương pháp khác nghi ngờ'
      }
      lead="Chạy trên cùng dữ liệu, chỉ để so sánh."
    >
      <dl className="methods">
        {groupMethods(others, suspect).map(({ service, methods }) => (
          <div key={service ?? ''} className={service === suspect ? 'method-same' : undefined}>
            <dt>{service ?? 'không xếp hạng'}</dt>
            <dd>{methods.map(methodLabel).join(', ')}</dd>
          </div>
        ))}
      </dl>
    </Card>
  );
}
