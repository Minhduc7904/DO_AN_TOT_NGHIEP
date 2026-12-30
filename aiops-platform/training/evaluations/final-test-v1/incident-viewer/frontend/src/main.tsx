import { StrictMode, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';

import './styles.css';
import { parseRoute } from './lib/format.mjs';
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
      <header className="masthead">
        <a className="masthead-name" href="#/">
          Sự cố đã phân tích
        </a>
        <p>Kết quả sau khi pipeline chạy xong, không giám sát trực tiếp</p>
      </header>
      <main>{route ? <IncidentDetailPage key={hash} route={route} /> : <IncidentListPage />}</main>
    </>
  );
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
