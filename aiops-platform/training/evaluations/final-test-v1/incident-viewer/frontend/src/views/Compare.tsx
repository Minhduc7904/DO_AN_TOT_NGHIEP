import type { IncidentDetail } from '../api';
import { Suspect, View } from '../components/View';
import { formatDay, formatTime, methodLabel, qualityLabel, qualityReason } from '../lib/format.mjs';
import { groupMethods } from '../lib/story.mjs';

interface Props {
  incident: IncidentDetail;
  resultHref: string;
}

/** Phần cuối: đáp án của thí nghiệm (khi được bật), phương pháp khác, và nguồn dữ liệu. */
export function Compare({ incident, resultHref }: Props) {
  const { evaluation, top1 } = incident;
  const scored = evaluation?.status === 'scored' ? evaluation : null;
  const others = Object.entries(incident.top1_by_method).filter(
    ([method]) => method !== 'rca-engine',
  );
  const agreed = others.filter(([, service]) => service === top1?.service).length;
  const name = top1 && <Suspect>{top1.service}</Suspect>;
  return (
    <View
      title={
        scored && scored.top1_correct !== null ? (
          scored.top1_correct ? (
            <>Đúng, lỗi được tạo ở {name}</>
          ) : (
            <>
              Sai, lỗi được tạo ở {scored.root_cause_service}, không phải {name}
            </>
          )
        ) : scored ? (
          `Lỗi được tạo ở ${scored.root_cause_service}, engine không nghi ngờ service nào`
        ) : (
          'So với các phương pháp khác'
        )
      }
      lead={
        <p>
          {scored
            ? 'Đây là thí nghiệm, lỗi do người làm tạo ra nên biết trước đáp án. Người trực thật không có thông tin này.'
            : evaluation
              ? 'Sự cố này không được chấm, vì nó không nằm trong tập được ghép với lỗi đã tạo.'
              : 'Các phương pháp chạy trên cùng dữ liệu, chỉ để so sánh.'}
        </p>
      }
    >
      {others.length > 0 && (
        <section>
          <h2>
            {top1
              ? `${agreed} trong ${others.length} phương pháp khác cũng nghi ngờ ${top1.service}`
              : 'Các phương pháp khác nghi ngờ'}
          </h2>
          <dl className="methods">
            {groupMethods(others, top1?.service ?? null).map(({ service, methods }) => (
              <div key={service ?? ''}>
                <dt>
                  {service !== null && service === top1?.service ? (
                    <Suspect>{service}</Suspect>
                  ) : (
                    (service ?? 'không xếp hạng')
                  )}
                </dt>
                <dd>{methods.map(methodLabel).join(', ')}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}
      <section>
        <h2>Dữ liệu và nguồn</h2>
        <dl className="source">
          <dt>Chất lượng dữ liệu</dt>
          <dd>
            {qualityLabel(incident.quality_status)}
            {incident.quality_reasons?.length
              ? `: ${incident.quality_reasons.map(qualityReason).join(', ')}`
              : ''}
          </dd>
          <dt>File kết quả</dt>
          <dd>
            <a href={resultHref} download={`${incident.incident_id}.json`}>
              Tải JSON gốc
            </a>
            {incident.integrity === 'ok' && ', còn nguyên như lúc phân tích xong'}
          </dd>
        </dl>
        <details className="more">
          <summary>Mã của lần chạy</summary>
          <dl className="source">
            <dt>Run</dt>
            <dd>
              <code>{incident.run_id}</code>
            </dd>
            <dt>Lần phân tích</dt>
            <dd>
              <code>{incident.analysis_id}</code>
              {incident.analysis_finished_at &&
                `, xong lúc ${formatTime(incident.analysis_finished_at)} UTC ${formatDay(incident.analysis_finished_at)}`}
            </dd>
            <dt>Mã sự cố</dt>
            <dd>
              <code>{incident.incident_id}</code>
            </dd>
            <dt>sha256</dt>
            <dd>
              <code>{incident.result_sha256}</code>
            </dd>
          </dl>
          <p>
            Tên run có thể chứa tên tình huống lỗi đã tạo. Engine không dùng tên này để xếp hạng.
          </p>
        </details>
      </section>
    </View>
  );
}
