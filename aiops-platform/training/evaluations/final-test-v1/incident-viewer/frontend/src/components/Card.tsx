import type { ReactNode } from 'react';

interface Props {
  id?: string;
  title: ReactNode;
  lead?: ReactNode;
  /** Nút hoặc ô chọn ở góc phải tiêu đề. */
  action?: ReactNode;
  className?: string;
  children: ReactNode;
}

export function Card({ id, title, lead, action, className = '', children }: Props) {
  return (
    <section className={`card ${className}`} id={id}>
      <header className="card-head">
        <h2 tabIndex={-1}>{title}</h2>
        {action}
      </header>
      {lead && <p className="card-lead">{lead}</p>}
      {children}
    </section>
  );
}

interface ChoiceProps {
  label: string;
  options: readonly [string, string];
  /** true khi đang chọn lựa chọn thứ hai. */
  wide: boolean;
  onChange: (wide: boolean) => void;
}

/** Hai cách xem của cùng một hình: rút gọn hoặc đầy đủ. */
export function Choice({ label, options, wide, onChange }: ChoiceProps) {
  return (
    <div className="choice" role="group" aria-label={label}>
      {options.map((option, index) => (
        <button
          key={option}
          type="button"
          aria-pressed={wide === (index === 1)}
          onClick={() => onChange(index === 1)}
        >
          {option}
        </button>
      ))}
    </div>
  );
}
