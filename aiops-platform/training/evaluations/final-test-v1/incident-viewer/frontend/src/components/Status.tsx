import type { ReactNode } from 'react';

export function Loading() {
  return (
    <p className="notice" role="status">
      Đang đọc file kết quả…
    </p>
  );
}

export function Failure({ message }: { message: string }) {
  return (
    <div className="notice notice-error" role="alert">
      <strong>Không đọc được dữ liệu.</strong> {message}
    </div>
  );
}

export function Warning({ children }: { children: ReactNode }) {
  return (
    <div className="notice notice-warning">
      <svg aria-hidden="true" viewBox="0 0 20 20" width="20" height="20">
        <path d="M10 2.5 18.5 17h-17z" fill="none" stroke="currentColor" strokeWidth="1.6" />
        <path d="M10 8v4.2m0 1.6v1.4" stroke="currentColor" strokeWidth="1.8" />
      </svg>
      <p>{children}</p>
    </div>
  );
}
