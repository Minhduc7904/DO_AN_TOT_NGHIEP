import type { ReactNode } from 'react';

import type { focusOf } from '../lib/focus.mjs';
import { keepUnits } from '../lib/format.mjs';
import { scrollTo } from '../lib/scroll';

type Drawing = NonNullable<ReturnType<typeof focusOf>>;
type Label = NonNullable<Drawing['own']>['label'];

interface Props {
  drawing: Drawing;
  selected: string | null;
  firstSymptoms: Set<string | null>;
  hrefOf: (service: string) => string;
  onPick: () => void;
}

const KINDS: Record<string, string> = {
  sync: 'gọi trực tiếp',
  async: 'qua hàng đợi',
  auth: 'xác thực',
};

/** Từ chừng này service liên quan trở xuống thì khung còn thừa chỗ, vẽ to hơn cho dễ nhìn từ xa. */
const ROOMY = 2;

/** Sơ đồ rút gọn. Service bị nghi cao bằng cả chồng hàng bên phải nên mọi mũi tên đều nằm ngang. */
export function Focus({ drawing, selected, firstSymptoms, hrefOf, onPick }: Props) {
  const { suspect, component, own, others, direct } = drawing;
  const noteOf = (service: string, spreadFrom: string | null) =>
    firstSymptoms.has(service)
      ? 'thấy đầu tiên'
      : spreadFrom && spreadFrom !== suspect
        ? `lan tiếp từ ${spreadFrom}`
        : 'có bất thường';
  const node = (service: string, className: string, note: string) => (
    <a
      className={`focus-node ${className}`}
      href={hrefOf(service)}
      aria-current={service === selected ? 'true' : undefined}
      onClick={onPick}
    >
      <b>{service}</b>
      <span>{note}</span>
    </a>
  );
  return (
    <div
      className="figure-scroll"
      role="group"
      aria-label="Sơ đồ các service liên quan"
      tabIndex={0}
      ref={scrollTo(0.5)}
    >
      <div
        className={[
          'focus',
          direct.length > 0 && 'focus-around',
          others.length <= ROOMY && 'focus-roomy',
        ]
          .filter(Boolean)
          .join(' ')}
      >
        <div className="focus-row">
          {component && (
            <>
              <div className="focus-node focus-component">
                <b>{component}</b>
                <span>thành phần bị nghi</span>
              </div>
              <div className="focus-link">
                {own ? (
                  <CallText label={own.label}>
                    {suspect} gọi {component}
                  </CallText>
                ) : (
                  <span className="focus-label">thuộc về {suspect}</span>
                )}
                <i className={own ? 'arrow arrow-left' : 'arrow arrow-owned'} />
              </div>
            </>
          )}
          {node(suspect, 'focus-suspect', 'nghi ngờ số 1')}
          {others.length > 0 && (
            <ul className="focus-lanes">
              {others.map(({ service, call, spreadFrom }) => (
                <li key={service}>
                  <div className="focus-link">
                    {call ? (
                      <>
                        <CallText label={call.label} kind={call.style}>
                          {call.from} gọi {call.to}
                        </CallText>
                        <i
                          className={`arrow arrow-${call.style} ${call.from === suspect ? '' : 'arrow-left'}`}
                        />
                      </>
                    ) : (
                      <span className="focus-label">không đo được lời gọi</span>
                    )}
                    {spreadFrom === suspect && (
                      <>
                        <i className="arrow arrow-spread" />
                        <span className="focus-spread">lỗi lan</span>
                      </>
                    )}
                  </div>
                  {node(service, spreadFrom ? 'focus-reached' : '', noteOf(service, spreadFrom))}
                </li>
              ))}
            </ul>
          )}
        </div>
        {direct.length > 0 && (
          <div className="focus-direct">
            <i aria-hidden="true" />
            {direct.map((call) => (
              <p key={call.from}>
                {call.from} gọi {call.to}
                {call.label && (
                  <>
                    : {keepUnits(call.label.usual)}
                    {call.label.now && (
                      <>
                        , lúc sự cố <b>{keepUnits(call.label.now)}</b>
                      </>
                    )}
                  </>
                )}
              </p>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

/** Chú giải ngắn, luôn hiện: hai loại mũi tên đi ngược nhau nên không đoán được. */
export function FocusLegend({ drawing }: { drawing: Drawing }) {
  const { suspect, others, own, direct } = drawing;
  const calls = [own, ...direct, ...others.map(({ call }) => call)];
  return (
    <ul className="legend">
      <li>
        <span className="legend-arrow">
          <i className="arrow" />
        </span>
        lời gọi
      </li>
      {others.some(({ spreadFrom }) => spreadFrom === suspect) && (
        <li>
          <span className="legend-arrow">
            <i className="arrow arrow-spread" />
          </span>
          lỗi lan tới đâu
        </li>
      )}
      {calls.some((call) => call?.label?.now) && (
        <li>
          <b className="reading-bad">số đỏ</b> lúc sự cố
        </li>
      )}
    </ul>
  );
}

/** Chữ trên mũi tên. `children` là câu đầy đủ cho trình đọc màn hình, vì hình không đọc được bằng tai. */
function CallText({ label, kind, children }: { label: Label; kind?: string; children: ReactNode }) {
  return (
    <span className="focus-label">
      <span className="sr-only">{children}: </span>
      {label ? (
        <>
          {keepUnits(label.usual)}
          {label.now && <b>{keepUnits(label.now)}</b>}
        </>
      ) : (
        (KINDS[kind ?? 'sync'] ?? kind)
      )}
    </span>
  );
}
