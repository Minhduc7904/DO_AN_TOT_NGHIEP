import type { Evidence, Graph, IncidentDetail, Timeline } from '../api';
import { EvidenceBrief } from '../components/EvidenceRow';
import { Lanes } from '../components/Lanes';
import { Suspect, View } from '../components/View';
import {
  formatDay,
  formatDuration,
  formatTime,
  secondsBetween,
  showsLatencyRange,
  suspicionReason,
} from '../lib/format.mjs';
import { keyEvidence } from '../lib/story.mjs';

interface Props {
  incident: IncidentDetail;
  evidence: Evidence[];
  timeline: Timeline | null;
  graph: Graph | null;
  next: React.ComponentProps<typeof View>['next'];
}

/** Phần đầu tiên: đọc xong phần này là biết engine nghi ai, lúc nào, dựa vào đâu. */
export function Summary({ incident, evidence, timeline, graph, next }: Props) {
  const { top1 } = incident;
  const reasons = keyEvidence(
    evidence.filter((item) => item.candidate === top1?.service && item.stance === 'supports'),
    top1?.component ?? null,
  );
  return (
    <View
      title={
        top1 ? (
          <>
            Engine nghi ngờ <Suspect>{top1.service}</Suspect> {suspicionReason(top1)}
          </>
        ) : (
          'Engine không đủ bằng chứng để nghi ngờ service nào'
        )
      }
      lead={<Lead incident={incident} />}
      next={next}
    >
      {timeline ? (
        <Lanes incident={incident} timeline={timeline} graph={graph} />
      ) : (
        <p className="quiet">Không có dữ liệu để vẽ diễn biến của sự cố này.</p>
      )}
      {reasons.length > 0 && (
        <section>
          <h2>Dựa vào đâu</h2>
          <ul className="reasons">
            {reasons.map((item, index) => (
              <li key={index}>
                <EvidenceBrief item={item} />
              </li>
            ))}
          </ul>
          <p className="quiet gloss">
            {reasons.some(showsLatencyRange) && 'p95 là mức mà 95% số lời gọi không vượt quá. '}
            {reasons.some((item) => item.kind === 'trace') &&
              'Span là một lần xử lý hoặc một lời gọi được ghi lại trong trace.'}
          </p>
        </section>
      )}
      {top1 && reasons.length === 0 && (
        <p>
          Engine không ghi bằng chứng nào cho {top1.service}. Phần sau cho biết điểm của nó từ đâu
          ra.
        </p>
      )}
    </View>
  );
}

function Lead({ incident }: { incident: IncidentDetail }) {
  const places = [incident.symptom_service ?? 'service không rõ', ...incident.symptom_ties];
  const started = incident.estimated_start_time;
  const lag = formatDuration(secondsBetween(started, incident.detected_at));
  const length = formatDuration(secondsBetween(started, incident.resolved_at));
  const after = [lag && `phát hiện sau ${lag}`, length && `xác nhận đã hết sau ${length}`];
  const shown = started ?? incident.detected_at;
  return (
    <p>
      Triệu chứng đầu tiên xuất hiện ở <b>{places.join(' và ')}</b> khoảng {formatTime(shown)} ngày{' '}
      {formatDay(shown)}.
      {after.some(Boolean) && ` Tính từ lúc đó, hệ thống ${after.filter(Boolean).join(' và ')}.`}
      {!incident.resolved_at && ' Khi dữ liệu kết thúc, sự cố vẫn chưa hết.'}
      {!incident.top1 &&
        incident.verdict_reason &&
        ` Lý do engine ghi: ${incident.verdict_reason}.`}
    </p>
  );
}
