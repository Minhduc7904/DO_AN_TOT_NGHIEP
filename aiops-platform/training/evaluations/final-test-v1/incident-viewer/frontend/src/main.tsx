import { StrictMode, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';

import './styles.css';
import { parseRoute } from './lib/route.mjs';
import { IncidentDetailPage } from './pages/IncidentDetail';
import { IncidentListPage } from './pages/IncidentList';

function App() {
  const [hash, setHash] = useState(window.location.hash);

  useEffect(() => {
    const follow = () => {
      setHash(window.location.hash);
      window.scrollTo(0, 0);
    };
    window.addEventListener('hashchange', follow);
    return () => window.removeEventListener('hashchange', follow);
  }, []);

  const route = parseRoute(hash);
  return (
    <>
      {route ? (
        // Đổi phần trong cùng một sự cố thì giữ dữ liệu đã tải và service đang chọn.
        <IncidentDetailPage key={route.key.join('/')} incidentKey={route.key} view={route.view} />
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
