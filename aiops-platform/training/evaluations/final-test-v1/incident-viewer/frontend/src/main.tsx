import { StrictMode, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';

import './styles.css';
import { parseRoute } from './lib/route.mjs';
import { IncidentDetailPage } from './pages/IncidentDetail';
import { IncidentListPage } from './pages/IncidentList';

function App() {
  const [hash, setHash] = useState(window.location.hash);

  useEffect(() => {
    let before = parseRoute(window.location.hash);
    const follow = () => {
      const now = parseRoute(window.location.hash);
      // Chọn service khác trên sơ đồ: giữ chỗ đang xem, không nhảy lên đầu trang.
      const sameGraph =
        now?.view === 'duong-lan' &&
        before?.view === 'duong-lan' &&
        now.key.join('/') === before.key.join('/');
      before = now;
      setHash(window.location.hash);
      if (!sameGraph) window.scrollTo(0, 0);
    };
    window.addEventListener('hashchange', follow);
    return () => window.removeEventListener('hashchange', follow);
  }, []);

  const route = parseRoute(hash);
  return (
    <>
      {route ? (
        <IncidentDetailPage incidentKey={route.key} view={route.view} service={route.service} />
      ) : (
        <IncidentListPage />
      )}
      <footer className="foot">
        Trang này đọc kết quả sau khi phân tích xong, không giám sát trực tiếp.
      </footer>
    </>
  );
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
