import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useEffect, useRef, useState, type ReactNode } from 'react';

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
import { Card, Choice } from '../components/Card';
import { Facts, Headline } from '../components/Headline';
import { Heatmap } from '../components/Heatmap';
import { Methods } from '../components/Methods';
import { Ranking } from '../components/Ranking';
import { ServiceDetail } from '../components/ServiceDetail';
import { NavGroup, Shell } from '../components/Shell';
import { Source } from '../components/Source';
import { Spread } from '../components/Spread';
import { Failure, Loading, Missing, Warning } from '../components/Status';
import { modalityLabel } from '../lib/format.mjs';
import { listState } from '../lib/listState';
import { hrefTo } from '../lib/route.mjs';
import { goTo, useSection } from '../lib/sections';
import { lifespan } from '../lib/story.mjs';
import { abnormalServices } from '../lib/timeline.mjs';
import { serviceBox } from '../lib/topology.mjs';

type Key = readonly [string, string, string];

interface Props {
  incidentKey: Key;
  /** Service ghi trong địa chỉ; null thì xem nghi ngờ số 1. */
  service: string | null;
}

const DETAIL = 'chi-tiet';
const SECTIONS = [
  { id: 'ket-luan', label: 'Kết luận' },
  { id: 'dien-bien', label: 'Diễn biến' },
  { id: DETAIL, label: 'Chi tiết service' },
  { id: 'phuong-phap', label: 'Phương pháp khác' },
  { id: 'nguon', label: 'Nguồn dữ liệu' },
];

export function IncidentDetailPage({ incidentKey, service }: Props) {
  const path = incidentPath(incidentKey);
  const loaded = useApi<[IncidentDetail, Evidence[]]>(path, `${path}/evidence`);
  // Tải riêng: thiếu một hình thì phần còn lại của trang vẫn xem được.
  const graph = useApi<[Graph]>(`${path}/graph`);
  const timeline = useApi<[Timeline]>(`${path}/timeline`);

  useEffect(() => {
    if (loaded.state === 'error') document.title = 'Không mở được sự cố';
  }, [loaded.state]);

  if (loaded.state !== 'ready') {
    return (
      <Shell>
        {loaded.state === 'loading' ? (
          <Loading />
        ) : (
          <>
            <Failure message={loaded.message} />
            <Pager incidentKey={incidentKey} />
          </>
        )}
      </Shell>
    );
  }
  return (
    <Incident
      incidentKey={incidentKey}
      service={service}
      incident={loaded.data[0]}
      evidence={loaded.data[1]}
      graph={graph}
      timeline={timeline}
    />
  );
}

/** Đi sang sự cố bên cạnh mà không phải về danh sách. */
function Pager({ incidentKey }: { incidentKey: Key }) {
  const loaded = useApi<[IncidentRow[]]>('/api/v1/incidents');
  const isCurrent = (row: IncidentRow) =>
    row.run_id === incidentKey[0] && row.incident_id === incidentKey[2];
  const all =
    loaded.state === 'ready'
      ? loaded.data[0].filter((row) => row.analysis_id === incidentKey[1])
      : [];
  // Danh sách đang lọc thì đi trong phần đã lọc; mở thẳng một sự cố ngoài bộ lọc thì bỏ bộ lọc.
  const filtered = all.filter((row) => row.top1?.service === listState.service);
  const outside = all.some(isCurrent) && !filtered.some(isCurrent);
  const rows = filtered.some(isCurrent) ? filtered : all;
  useEffect(() => {
    if (outside) listState.service = '';
  }, [outside]);
  const index = rows.findIndex(isCurrent);
  if (index < 0 || rows.length < 2) return null;
  return (
    <nav className="pager" aria-label="Sự cố bên cạnh">
      <Neighbour row={rows[index - 1]} label="Sự cố mới hơn">
        <ChevronLeft size={20} aria-hidden="true" />
      </Neighbour>
      <span className="number">
        {index + 1}/{rows.length}
      </span>
      <Neighbour row={rows[index + 1]} label="Sự cố cũ hơn">
        <ChevronRight size={20} aria-hidden="true" />
      </Neighbour>
    </nav>
  );
}

interface NeighbourProps {
  row: IncidentRow | undefined;
  label: string;
  children: ReactNode;
}

/** Hết danh sách thì nút mờ đi nhưng giữ chỗ, để nút bên kia không nhảy vị trí khi bấm liên tiếp. */
function Neighbour({ row, label, children }: NeighbourProps) {
  return row ? (
    <a className="button" href={hrefTo(keyOf(row))} aria-label={label} title={label}>
      {children}
    </a>
  ) : (
    <span className="button" aria-hidden="true">
      {children}
    </span>
  );
}

interface IncidentProps extends Props {
  incident: IncidentDetail;
  evidence: Evidence[];
  graph: Loaded<[Graph]>;
  timeline: Loaded<[Timeline]>;
}

function Incident(props: IncidentProps) {
  const { incidentKey, service, incident, evidence, graph, timeline } = props;
  const suspect = incident.top1?.service ?? null;
  // Tên lạ trong địa chỉ gõ tay thì xem như không chọn.
  const known =
    service !== null &&
    (serviceBox(service) !== null || incident.ranking.some((entry) => entry.service === service));
  const selected = known ? service : suspect;
  const hrefOf = (name: string) => hrefTo(incidentKey, name);
  const drawn = timeline.state === 'ready' ? timeline.data[0] : null;
  const abnormal = drawn && abnormalServices(drawn, incident);
  const hasMethods = Object.keys(incident.top1_by_method).some((method) => method !== 'rca-engine');
  const sections = SECTIONS.filter(({ id }) => id !== 'phuong-phap' || hasMethods);
  const [section, open] = useSection(sections.map(({ id }) => id));
  const [everyRow, setEveryRow] = useState(false);

  const heading = useRef<HTMLHeadingElement>(null);
  const incidentId = incidentKey.join('/');
  useEffect(() => {
    // Sang sự cố khác mà không tải lại trang: trình đọc màn hình cần biết nội dung đã đổi.
    heading.current?.focus({ preventScroll: true });
  }, [incidentId]);
  useEffect(() => {
    document.title = suspect ? `Nghi ngờ ${suspect}` : 'Không đủ bằng chứng';
  }, [suspect]);
  // Chờ địa chỉ mới được vẽ xong rồi mới cuộn; bấm lại service đang chọn thì vẫn cuộn.
  const showDetail = () => window.setTimeout(() => goTo(DETAIL));

  return (
    <Shell
      nav={
        <NavGroup
          title={suspect ? `Sự cố nghi ngờ ${suspect}` : 'Trong sự cố này'}
          items={sections}
          active={section}
          kind="section"
          onPick={open}
        />
      }
    >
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
      <div className="overview" id="ket-luan">
        <Headline
          incident={incident}
          evidence={evidence}
          heading={heading}
          pager={<Pager incidentKey={incidentKey} />}
        />
        <Facts incident={incident} abnormal={abnormal?.size ?? null} />
        <div className="board">
          <Spread
            key={incidentId}
            incident={incident}
            evidence={evidence}
            graph={graph}
            timeline={drawn}
            abnormal={abnormal}
            selected={selected}
            hrefOf={hrefOf}
            onPick={showDetail}
          />
          {incident.ranking.length > 0 && (
            <Ranking incident={incident} selected={selected} hrefOf={hrefOf} onPick={showDetail} />
          )}
        </div>
      </div>
      <Card
        id="dien-bien"
        title="Diễn biến"
        lead={`${lifespan(incident)} Dải màu là lúc service khác hẳn bình thường.`}
        action={
          drawn && (
            <Choice
              label="Số hàng"
              options={['Có bất thường', `Cả ${drawn.rows.length} service`]}
              wide={everyRow}
              onChange={setEveryRow}
            />
          )
        }
      >
        {drawn ? (
          <Heatmap timeline={drawn} incident={incident} selected={selected} whole={everyRow} />
        ) : (
          <Missing loaded={timeline} />
        )}
      </Card>
      <ServiceDetail
        id={DETAIL}
        incident={incident}
        evidence={evidence}
        timeline={drawn}
        graph={graph.state === 'ready' ? graph.data[0] : null}
        selected={selected}
        onSelect={(name) => {
          window.location.hash = hrefOf(name);
        }}
      />
      <div className="pair">
        <Methods id="phuong-phap" incident={incident} />
        <Source id="nguon" incident={incident} resultHref={`${incidentPath(incidentKey)}/result`} />
      </div>
    </Shell>
  );
}
