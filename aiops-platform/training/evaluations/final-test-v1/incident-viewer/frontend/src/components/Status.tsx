import type { ReactNode } from 'react';

import type { Loaded } from '../api';

/** Khung chờ có hình dạng của trang, để nội dung hiện ra mà không xô lệch. */
export function Loading() {
  return (
    <div className="skeleton" role="status">
      <span className="sr-only">Đang đọc file kết quả…</span>
      <i className="skeleton-title" />
      <div className="stats" aria-hidden="true">
        {[0, 1, 2, 3].map((item) => (
          <i key={item} className="skeleton-stat" />
        ))}
      </div>
      <i className="skeleton-card" />
    </div>
  );
}

export function Failure({ message }: { message: string }) {
  return (
    <div className="notice notice-serious" role="alert">
      <h1>Không đọc được dữ liệu</h1>
      <p>{message}</p>
    </div>
  );
}

/** Cảnh báo làm thay đổi cách đọc trang nên đứng trên cùng. */
export function Warning({ children, serious }: { children: ReactNode; serious?: boolean }) {
  return <p className={serious ? 'notice notice-serious' : 'notice'}>{children}</p>;
}

/** Chỗ của một hình khi đang tải hoặc không có dữ liệu để vẽ. */
export function Missing({ loaded }: { loaded: Loaded<unknown> }) {
  return (
    <p className="quiet" role="status">
      {loaded.state === 'error' ? `Không vẽ được: ${loaded.message}.` : 'Đang đọc dữ liệu…'}
    </p>
  );
}
