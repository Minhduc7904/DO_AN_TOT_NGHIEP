import type { ReactNode } from 'react';

import type { Loaded } from '../api';

export function Loading() {
  return (
    <p className="notice" role="status">
      Đang đọc file kết quả…
    </p>
  );
}

export function Failure({ message }: { message: string }) {
  return (
    <main>
      <p className="notice notice-serious" role="alert">
        <b>Không đọc được dữ liệu.</b> {message}
      </p>
    </main>
  );
}

/** Cảnh báo làm thay đổi cách đọc trang nên hiện ở mọi phần. */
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
