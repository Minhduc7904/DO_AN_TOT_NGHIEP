import type { RefObject } from 'react';

import type { IncidentDetail, RankedService } from '../api';
import {
  formatDay,
  formatDuration,
  formatScore,
  formatTime,
  mechanismSentence,
  metricLabel,
  qualityLabel,
  secondsBetween,
} from '../lib/format.mjs';

interface Props {
  incident: IncidentDetail;
  headingRef: RefObject<HTMLHeadingElement | null>;
}

export function Diagnosis({ incident, headingRef }: Props) {
  const { top1 } = incident;
  return (
    <section className="diagnosis">
      {top1 ? (
        <>
          <h1 ref={headingRef} tabIndex={-1}>
            Nghi ngờ số 1: <span className="suspect-name">{top1.service}</span>
          </h1>
          <Route top1={top1} symptom={incident.symptom_service} />
        </>
      ) : (
        <>
          <h1 ref={headingRef} tabIndex={-1}>
            Engine không đủ bằng chứng để xếp hạng
          </h1>
          <p>
            Có sự cố ở <b>{incident.symptom_service ?? 'service không rõ'}</b>, nhưng dữ liệu không
            đủ để nghi ngờ service nào.
            {incident.verdict_reason && ` Lý do engine ghi: ${incident.verdict_reason}.`}
          </p>
        </>
      )}
      <Facts incident={incident} />
    </section>
  );
}

function Route({ top1, symptom }: { top1: RankedService; symptom: string | null }) {
  const hops = top1.propagation_path.length > 0 ? top1.propagation_path : [top1.service];
  const symptomOnRoute = symptom !== null && hops.includes(symptom);
  return (
    <figure className="route">
      <ol>
        {hops.map((service, index) => (
          <li key={service} className={service === top1.service ? 'hop hop-suspect' : 'hop'}>
            {index > 0 && <Arrow />}
            <div className="hop-box">
              <b>{service}</b>
              {service === top1.service && <span>{mechanismSentence(top1)}</span>}
              {service === symptom && <span>triệu chứng đầu tiên</span>}
            </div>
          </li>
        ))}
        {symptom !== null && !symptomOnRoute && (
          <li className="hop hop-apart">
            <div className="hop-box">
              <b>{symptom}</b>
              <span>triệu chứng đầu tiên</span>
            </div>
          </li>
        )}
      </ol>
      <figcaption>
        {hops.length > 1
          ? 'Mũi tên chỉ hướng lỗi lan, không phải hướng gọi.'
          : 'Engine không ghi đường lan truyền cho sự cố này.'}
        {hops.length > 1 &&
          symptom !== null &&
          !symptomOnRoute &&
          ` ${symptom} không nằm trên đường engine ghi lại.`}
      </figcaption>
    </figure>
  );
}

function Arrow() {
  return (
    <svg
      className="arrow"
      viewBox="0 0 48 20"
      width="48"
      height="20"
      role="img"
      aria-label="lan tới"
    >
      <path d="M0 10h42M34 2.5 43 10l-9 7.5" fill="none" stroke="currentColor" strokeWidth="3" />
    </svg>
  );
}

function Facts({ incident }: { incident: IncidentDetail }) {
  const { top1, symptom } = incident;
  const lag = formatDuration(secondsBetween(incident.estimated_start_time, incident.detected_at));
  const runnerUp = incident.ranking[1];
  return (
    <dl className="facts">
      {top1 && (
        <div>
          <dt>Điểm xếp hạng</dt>
          <dd>{formatScore(top1.score)}</dd>
          <dd className="quiet">
            {runnerUp && `hạng 2 là ${runnerUp.service}, ${formatScore(runnerUp.score)}. `}
            Không phải xác suất.
          </dd>
        </div>
      )}
      <div>
        <dt>Phát hiện</dt>
        <dd>{formatTime(incident.detected_at) ?? incident.detected_at} UTC</dd>
        <dd className="quiet">
          {formatDay(incident.detected_at)}
          {lag && `, ${lag} sau lúc bắt đầu`}
        </dd>
      </div>
      <div>
        <dt>Bắt đầu (ước lượng)</dt>
        <dd>{formatTime(incident.estimated_start_time) ?? 'không rõ'}</dd>
        <dd className="quiet">
          {symptom?.signal && `${metricLabel(symptom.signal)} ở ${incident.symptom_service}`}
        </dd>
      </div>
      <div>
        <dt>Kết thúc</dt>
        <dd>{formatTime(incident.resolved_at) ?? 'chưa kết thúc khi hết dữ liệu'}</dd>
        <dd className="quiet">
          {incident.duration_s != null && `kéo dài ${formatDuration(incident.duration_s)}`}
        </dd>
      </div>
      <div>
        <dt>Dữ liệu đầu vào</dt>
        <dd>{qualityLabel(incident.quality_status)}</dd>
      </div>
    </dl>
  );
}
