import { Check, X } from 'lucide-react';
import type { ReactNode, Ref } from 'react';

import type { Evidence, IncidentDetail } from '../api';
import {
  formatDay,
  formatDuration,
  formatScore,
  formatTime,
  secondsBetween,
  suspicionReason,
} from '../lib/format.mjs';
import { headline, proofFirst } from '../lib/story.mjs';

interface Props {
  incident: IncidentDetail;
  evidence: Evidence[];
  heading: Ref<HTMLHeadingElement>;
  /** Nút sang sự cố bên cạnh. */
  pager: ReactNode;
}

/** Kết luận của engine và số đo rõ nhất: chỗ đầu tiên và to nhất trên trang. */
export function Headline({ incident, evidence, heading, pager }: Props) {
  const { top1 } = incident;
  const proof = headline(
    proofFirst(
      evidence.filter((item) => item.candidate === top1?.service && item.stance === 'supports'),
      top1?.component,
    ),
  );
  return (
    <header className="headline">
      <h1 ref={heading} tabIndex={-1}>
        {top1 ? (
          <>
            Nghi ngờ <mark className="whole">{top1.service}</mark>{' '}
            {keepNames(suspicionReason(top1) ?? '')}
          </>
        ) : (
          'Không đủ bằng chứng để nghi ngờ service nào'
        )}
      </h1>
      {top1 && proof && (
        <p>
          {proof.map((part, index) =>
            index % 2 === 1 ? <b key={index}>{part}</b> : keepNames(part),
          )}
        </p>
      )}
      {!top1 && incident.verdict_reason && <p>Lý do engine ghi: {incident.verdict_reason}.</p>}
      {pager}
    </header>
  );
}

/** Tên có gạch nối như course-postgres không được ngắt đôi ở cuối dòng. */
function keepNames(text: string) {
  return text.split(/(\S+-\S+)/).map((part, index) =>
    index % 2 === 1 ? (
      <span key={index} className="whole">
        {part}
      </span>
    ) : (
      part
    ),
  );
}

interface FactsProps {
  incident: IncidentDetail;
  /** Số service có bất thường trong lúc sự cố; null khi không đọc được dòng thời gian. */
  abnormal: number | null;
}

/** Bốn con số để nắm sự cố trong một lần nhìn. */
export function Facts({ incident, abnormal }: FactsProps) {
  const { top1, ranking } = incident;
  const { estimated_start_time: start, detected_at: detected, resolved_at: resolved } = incident;
  const lag = formatDuration(secondsBetween(start, detected));
  const lasted = formatDuration(secondsBetween(start ?? detected, resolved));
  const places = [incident.symptom_service ?? 'service không rõ', ...incident.symptom_ties];
  return (
    <dl className="stats">
      <Fact label="Điểm nghi ngờ" value={formatScore(top1?.score)}>
        {top1 ? `cao nhất trong ${ranking.length} service` : 'chưa đủ để nghi ngờ'}
      </Fact>
      <Fact label={lag ? 'Phát hiện sau khoảng' : 'Phát hiện sau'} value={lag ?? 'không rõ'}>
        lúc {formatTime(detected)}, {formatDay(detected)}
      </Fact>
      <Fact
        label={abnormal === null ? 'Thấy đầu tiên ở' : 'Có bất thường'}
        value={abnormal === null ? places.join(', ') : `${abnormal} service`}
      >
        {abnormal !== null && `đầu tiên ở ${places.join(', ')}`}
      </Fact>
      {incident.evaluation ? (
        <Answer evaluation={incident.evaluation} />
      ) : (
        <Fact label="Kéo dài" value={lasted ?? 'chưa hết'}>
          {resolved && `xác nhận hết lúc ${formatTime(resolved)}`}
        </Fact>
      )}
    </dl>
  );
}

interface FactProps {
  label: string;
  value: ReactNode;
  tone?: string;
  children?: ReactNode;
}

export function Fact({ label, value, tone = '', children }: FactProps) {
  return (
    <div className={`card stat ${tone}`}>
      <dt>{label}</dt>
      <dd>
        <b>{value}</b>
        {children && <span>{children}</span>}
      </dd>
    </div>
  );
}

/** Đáp án của thí nghiệm. Engine không biết nó, nên nhãn phải nói rõ đây là đối chiếu. */
function Answer({ evaluation }: { evaluation: NonNullable<IncidentDetail['evaluation']> }) {
  const { status, top1_correct: correct, root_cause_service: cause } = evaluation;
  if (status !== 'scored') {
    return (
      <Fact label="So với đáp án" value="Không chấm">
        không ghép được với lỗi đã tạo
      </Fact>
    );
  }
  if (correct === null) {
    return (
      <Fact label="So với đáp án" value="Không nghi ngờ">
        lỗi được tạo ở {cause}
      </Fact>
    );
  }
  const Icon = correct ? Check : X;
  return (
    <Fact
      label="So với đáp án"
      tone={correct ? 'stat-right' : 'stat-wrong'}
      value={
        <>
          <Icon size={26} strokeWidth={3} aria-hidden="true" /> {correct ? 'Đúng' : 'Sai'}
        </>
      }
    >
      lỗi được tạo ở {cause}
    </Fact>
  );
}
