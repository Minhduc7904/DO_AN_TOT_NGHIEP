import { useEffect, useRef, type ReactNode } from 'react';

import { hrefTo, type View as ViewName } from '../lib/route.mjs';

interface Props {
  title: ReactNode;
  lead?: ReactNode;
  /** Câu hỏi nên đọc tiếp theo; không có thì đây là phần cuối. */
  next?: { incident: readonly string[]; view: ViewName; question: string } | null;
  children: ReactNode;
}

/** Khung chung của mỗi phần: một câu trả lời, nội dung, rồi câu hỏi tiếp theo. */
export function View({ title, lead, next, children }: Props) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus({ preventScroll: true }), []);
  return (
    <main className="view">
      <header className="view-head">
        <h1 ref={heading} tabIndex={-1}>
          {title}
        </h1>
        {lead && <div className="lead">{lead}</div>}
      </header>
      {children}
      {next && (
        <a className="next" href={hrefTo(next.incident, next.view)}>
          <span>Đọc tiếp</span>
          <b>{next.question}</b>
          <svg viewBox="0 0 32 16" width="32" height="16" aria-hidden="true">
            <path d="M0 8h29M22 1.5 29.5 8 22 14.5" fill="none" stroke="currentColor" />
          </svg>
        </a>
      )}
    </main>
  );
}

/** Tên service bị nghi ngờ số 1. Màu vàng trên trang chỉ có nghĩa này. */
export function Suspect({ children }: { children: ReactNode }) {
  return <mark>{children}</mark>;
}
