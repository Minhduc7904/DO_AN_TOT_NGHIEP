import { ListTree } from 'lucide-react';
import type { ReactNode } from 'react';

const NOTE = 'Kết quả đã phân tích xong, không giám sát trực tiếp. Giờ UTC.';

interface ShellProps {
  nav?: ReactNode;
  /** true khi đang ở chính trang danh sách. */
  current?: boolean;
  children: ReactNode;
}

/** Khung của mọi trang: thanh bên giữ phần điều hướng, `children` là nội dung. */
export function Shell({ nav, current, children }: ShellProps) {
  return (
    <div className="shell">
      <aside className="side">
        <a className="brand" href="#/">
          <img src="/icon.svg" alt="" width="30" height="30" />
          Incident viewer
        </a>
        <nav aria-label="Điều hướng">
          <ul>
            <li>
              <a className="side-item" href="#/" aria-current={current ? 'page' : undefined}>
                <ListTree size={19} aria-hidden="true" />
                Tất cả sự cố
              </a>
            </li>
          </ul>
          {nav}
        </nav>
        <p className="side-note">{NOTE}</p>
      </aside>
      <main className="page">
        {children}
        {/* Màn hẹp không còn chỗ trên thanh bên; CSS chỉ hiện một trong hai. */}
        <p className="page-note">{NOTE}</p>
      </main>
    </div>
  );
}

interface NavGroupProps {
  title: string;
  items: { id: string; label: string; count?: number }[];
  active: string;
  /** Mục đang chọn là một phần của trang hay một bộ lọc: trình đọc màn hình đọc khác nhau. */
  kind: 'section' | 'filter';
  onPick: (id: string) => void;
}

export function NavGroup({ title, items, active, kind, onPick }: NavGroupProps) {
  return (
    <section>
      <h2 id="side-title">{title}</h2>
      <ul aria-labelledby="side-title">
        {items.map(({ id, label, count }) => (
          <li key={id}>
            <button
              type="button"
              className={id === active ? 'side-item side-active' : 'side-item'}
              aria-current={kind === 'section' && id === active ? 'location' : undefined}
              aria-pressed={kind === 'filter' ? id === active : undefined}
              onClick={() => onPick(id)}
            >
              {label}
              {count !== undefined && <span className="side-count">{count}</span>}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
