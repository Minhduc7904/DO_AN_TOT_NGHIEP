import { useEffect, useRef, useState } from 'react';

import {
  incidentPath,
  keyOf,
  useApi,
  type Evidence,
  type Graph,
  type IncidentDetail,
  type IncidentRow,
  type Loaded,
  type Timeline,
} from '../api';
import { Failure, Loading, Warning } from '../components/Status';
import { modalityLabel } from '../lib/format.mjs';
import { hrefTo, nextView, VIEWS, type View } from '../lib/route.mjs';
import { abnormalServices } from '../lib/timeline.mjs';
import { Compare } from '../views/Compare';
import { Moments } from '../views/Moments';
import { Spread } from '../views/Spread';
import { Summary } from '../views/Summary';
import { WhySuspect } from '../views/WhySuspect';

interface Props {
  incidentKey: readonly [string, string, string];
  view: View;
}

export function IncidentDetailPage({ incidentKey, view }: Props) {
  const path = incidentPath(incidentKey);
  const loaded = useApi<[IncidentDetail, Evidence[]]>(path, `${path}/evidence`);
  // Tải riêng: thiếu một hình thì phần còn lại của trang vẫn xem được.
  const graph = useApi<[Graph]>(`${path}/graph`);
  const timeline = useApi<[Timeline]>(`${path}/timeline`);

  return (
    <>
      <Bar incidentKey={incidentKey} view={view} />
      {loaded.state === 'loading' && <Loading />}
      {loaded.state === 'error' && <Failure message={loaded.message} />}
      {loaded.state === 'ready' && (
        <Incident
          incidentKey={incidentKey}
          view={view}
          incident={loaded.data[0]}
          evidence={loaded.data[1]}
          graph={graph}
          timeline={timeline}
        />
      )}
    </>
  );
}

/** Thanh duy nhất của trang: về danh sách, các phần theo thứ tự đọc, sự cố bên cạnh. */
function Bar({ incidentKey, view }: Props) {
  const loaded = useApi<[IncidentRow[]]>('/api/v1/incidents');
  const rows =
    loaded.state === 'ready'
      ? loaded.data[0].filter((row) => row.analysis_id === incidentKey[1])
      : [];
  const index = rows.findIndex(
    (row) => row.run_id === incidentKey[0] && row.incident_id === incidentKey[2],
  );
  const current = useRef<HTMLAnchorElement>(null);
  useEffect(() => {
    // Màn hình hẹp: các phần nằm trên một dải cuộn ngang, phần đang mở phải nhìn thấy được.
    current.current?.scrollIntoView({ block: 'nearest', inline: 'center' });
  }, [view]);
  return (
    <div className="bar">
      <a className="bar-back" href="#/">
        ← Tất cả sự cố
      </a>
      <nav aria-label="Các phần của sự cố">
        <ol className="tabs">
          {VIEWS.map(([slug, label]) => (
            <li key={slug}>
              <a
                href={hrefTo(incidentKey, slug)}
                aria-current={slug === view ? 'page' : undefined}
                ref={slug === view ? current : undefined}
              >
                {label}
              </a>
            </li>
          ))}
        </ol>
      </nav>
      {index >= 0 && rows.length > 1 && (
        <nav className="pager" aria-label="Sự cố bên cạnh">
          <Neighbour row={rows[index - 1]} label="Mới hơn" />
          <span className="number">
            {index + 1}/{rows.length}
          </span>
          <Neighbour row={rows[index + 1]} label="Cũ hơn" />
        </nav>
      )}
    </div>
  );
}

/** Hết danh sách thì chữ mờ đi nhưng giữ chỗ, để nút bên kia không nhảy vị trí khi bấm liên tiếp. */
function Neighbour({ row, label }: { row: IncidentRow | undefined; label: string }) {
  return row ? <a href={hrefTo(keyOf(row))}>{label}</a> : <span aria-hidden="true">{label}</span>;
}

interface IncidentProps extends Props {
  incident: IncidentDetail;
  evidence: Evidence[];
  graph: Loaded<[Graph]>;
  timeline: Loaded<[Timeline]>;
}

function Incident({ incidentKey, view, incident, evidence, graph, timeline }: IncidentProps) {
  const suspect = incident.top1?.service ?? null;
  const [selected, setSelected] = useState(suspect);

  useEffect(() => {
    const label = VIEWS.find(([slug]) => slug === view)?.[1];
    document.title = `${label}: ${suspect ? `nghi ngờ ${suspect}` : 'không đủ bằng chứng'}`;
  }, [suspect, view]);

  const following = nextView(view);
  const next = following && {
    incident: incidentKey,
    view: following,
    question: questionOf(following, incident),
  };
  const shared = { incident, next };
  return (
    <>
      {incident.integrity === 'mismatch' && (
        <Warning serious>
          File kết quả đã bị sửa sau khi phân tích xong (khác mã sha256). Đừng dùng các số trên
          trang này.
        </Warning>
      )}
      {incident.integrity === 'unverified' && (
        <Warning>Không có mã sha256 để kiểm file kết quả còn nguyên hay không.</Warning>
      )}
      {incident.quality_status === 'fail' && (
        <Warning serious>Dữ liệu của lần chạy này không đạt kiểm tra chất lượng.</Warning>
      )}
      {incident.unavailable_modalities.length > 0 && (
        <Warning>
          Lần phân tích này không có {incident.unavailable_modalities.map(modalityLabel).join(', ')}
          . Đừng so điểm của nó với lần phân tích đủ dữ liệu.
        </Warning>
      )}
      {view === 'tom-tat' && (
        <Summary
          {...shared}
          evidence={evidence}
          timeline={timeline.state === 'ready' ? timeline.data[0] : null}
          graph={graph.state === 'ready' ? graph.data[0] : null}
        />
      )}
      {view === 'bang-chung' && (
        <WhySuspect {...shared} evidence={evidence} selected={selected} onSelect={setSelected} />
      )}
      {view === 'duong-lan' && (
        <Spread
          {...shared}
          graph={graph}
          abnormal={timeline.state === 'ready' ? abnormalServices(timeline.data[0]) : null}
          selected={selected}
          onSelect={setSelected}
        />
      )}
      {view === 'dong-thoi-gian' && <Moments {...shared} timeline={timeline} />}
      {view === 'doi-chieu' && (
        <Compare incident={incident} resultHref={`${incidentPath(incidentKey)}/result`} />
      )}
    </>
  );
}

function questionOf(view: View, { top1, evaluation }: IncidentDetail) {
  switch (view) {
    case 'bang-chung':
      return top1 ? `Vì sao nghi ngờ ${top1.service}?` : 'Engine đã xét những gì?';
    case 'duong-lan':
      return top1 ? `Lỗi lan từ ${top1.service} tới đâu?` : 'Các service gọi nhau thế nào?';
    case 'dong-thoi-gian':
      return 'Từng service bất thường lúc nào?';
    default:
      return top1 && evaluation ? 'Nghi ngờ này có đúng không?' : 'Phương pháp khác nghi ngờ ai?';
  }
}
