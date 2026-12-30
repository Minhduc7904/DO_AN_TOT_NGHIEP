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
      // Chọn service khác trong cùng sự cố: giữ chỗ đang xem, không nhảy lên đầu trang.
      const sameIncident = now !== null && now.key.join('/') === before?.key.join('/');
      before = now;
      setHash(window.location.hash);
      if (!sameIncident) window.scrollTo(0, 0);
    };
    window.addEventListener('hashchange', follow);
    return () => window.removeEventListener('hashchange', follow);
  }, []);

  const route = parseRoute(hash);
  return route ? (
    <IncidentDetailPage incidentKey={route.key} service={route.service} />
  ) : (
    <IncidentListPage />
  );
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
