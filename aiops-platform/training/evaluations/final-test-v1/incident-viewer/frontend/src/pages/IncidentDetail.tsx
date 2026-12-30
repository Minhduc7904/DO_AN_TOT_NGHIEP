import { useEffect, useRef, useState } from 'react';

import {
  hrefOf,
  incidentPath,
  useApi,
  type Evidence,
  type Graph,
  type IncidentDetail,
  type IncidentRow,
  type Loaded,
  type Timeline as TimelineData,
} from '../api';
import { CandidatePanel } from '../components/CandidatePanel';
import { Diagnosis } from '../components/Diagnosis';
import { RankingTable } from '../components/RankingTable';
import { ServiceGraph } from '../components/ServiceGraph';
import { Failure, Loading, Warning } from '../components/Status';
import { Timeline } from '../components/Timeline';
import { formatDay, formatTime, methodLabel, modalityLabel } from '../lib/format.mjs';
import { abnormalServices } from '../lib/timeline.mjs';

export function IncidentDetailPage({ route }: { route: readonly [string, string, string] }) {
  const path = incidentPath(route);
  const loaded = useApi<[IncidentDetail, Evidence[]]>(path, `${path}/evidence`);
  // Tải riêng: thiếu một hình thì phần còn lại của trang vẫn xem được.
  const graph = useApi<[Graph]>(`${path}/graph`);
  const timeline = useApi<[TimelineData]>(`${path}/timeline`);

  return (
    <>
      <Pager route={route} />
      {loaded.state === 'loading' && <Loading />}
      {loaded.state === 'error' && <Failure message={loaded.message} />}
      {loaded.state === 'ready' && (
        <Incident
          incident={loaded.data[0]}
          evidence={loaded.data[1]}
          graph={graph}
          timeline={timeline}
          resultHref={`${path}/result`}
        />
      )}
    </>
  );
}

/** Đi qua lại giữa các sự cố của cùng cách phân tích, theo thứ tự của danh sách. */
function Pager({ route }: { route: readonly [string, string, string] }) {
  const loaded = useApi<[IncidentRow[]]>('/api/v1/incidents');
  const rows =
    loaded.state === 'ready' ? loaded.data[0].filter((row) => row.analysis_id === route[1]) : [];
  const index = rows.findIndex((row) => row.run_id === route[0] && row.incident_id === route[2]);
  const newer = rows[index - 1];
  const older = index >= 0 ? rows[index + 1] : undefined;
  return (
    <nav className="pager" aria-label="Chuyển sự cố">
      <a href="#/">← Tất cả sự cố</a>
      {index >= 0 && rows.length > 1 && (
        <span>
          {newer && <a href={hrefOf(newer)}>Mới hơn</a>}
          <span className="quiet">
            {index + 1} / {rows.length}
          </span>
          {older && <a href={hrefOf(older)}>Cũ hơn</a>}
        </span>
      )}
    </nav>
  );
}

interface IncidentProps {
  incident: IncidentDetail;
  evidence: Evidence[];
  graph: Loaded<[Graph]>;
  timeline: Loaded<[TimelineData]>;
  resultHref: string;
}

function Incident({ incident, evidence, graph, timeline, resultHref }: IncidentProps) {
  const [selected, setSelected] = useState(incident.top1?.service ?? null);
  const heading = useRef<HTMLHeadingElement>(null);
  const panel = useRef<HTMLElement>(null);
  const candidate = incident.ranking.find((entry) => entry.service === selected);

  const showEvidence = () => {
    panel.current?.scrollIntoView();
    panel.current?.focus({ preventScroll: true });
  };
  const selectInRanking = (service: string) => {
    setSelected(service);
    // Màn hình hẹp: khung bằng chứng nằm dưới danh sách, không cuộn thì tưởng bấm không có tác dụng.
    if (window.matchMedia('(max-width: 860px)').matches) showEvidence();
  };

  useEffect(() => {
    document.title = incident.top1
      ? `Nghi ngờ số 1: ${incident.top1.service}`
      : 'Không đủ bằng chứng để xếp hạng';
    heading.current?.focus({ preventScroll: true });
  }, [incident]);

  return (
    <>
      <Diagnosis incident={incident} headingRef={heading} />

      {incident.integrity === 'mismatch' && (
        <Warning>
          File kết quả khác với mã sha256 ghi lúc phân tích xong: nội dung đã bị sửa sau đó. Đừng
          dùng các số trên trang này.
        </Warning>
      )}
      {incident.integrity === 'unverified' && (
        <Warning>Không có mã sha256 để kiểm file kết quả còn nguyên hay không.</Warning>
      )}
      {incident.unavailable_modalities.length > 0 && (
        <Warning>
          Lần phân tích này không có {incident.unavailable_modalities.map(modalityLabel).join(', ')}
          . Nguồn thiếu được tính là 0 ở mức V. Đừng so điểm này với lần phân tích đủ dữ liệu.
        </Warning>
      )}
      {incident.evaluation && <Evaluation incident={incident} />}

      {graph.state === 'ready' ? (
        <ServiceGraph
          graph={graph.data[0]}
          incident={incident}
          abnormal={timeline.state === 'ready' ? abnormalServices(timeline.data[0]) : null}
          selected={selected}
          onSelect={setSelected}
          onShowEvidence={showEvidence}
        />
      ) : (
        <Figure title="Sơ đồ service lúc xảy ra sự cố" loaded={graph} />
      )}
      {timeline.state === 'ready' ? (
        <Timeline
          timeline={timeline.data[0]}
          incident={incident}
          selected={selected}
          onSelect={setSelected}
        />
      ) : (
        <Figure title="Diễn biến theo thời gian" loaded={timeline} />
      )}

      {incident.ranking.length > 0 && (
        <div className="workbench">
          <RankingTable ranking={incident.ranking} selected={selected} onSelect={selectInRanking} />
          {candidate ? (
            <CandidatePanel
              panelRef={panel}
              candidate={candidate}
              weights={incident.weights}
              evidence={evidence.filter((item) => item.candidate === candidate.service)}
            />
          ) : (
            <section className="candidate" ref={panel} tabIndex={-1}>
              <h2>Engine không xếp hạng {selected}</h2>
              <p>
                {selected === 'gateway'
                  ? 'Tín hiệu ở gateway được quy cho service đứng sau nó. Chọn một service trong bảng xếp hạng để xem bằng chứng.'
                  : 'Chọn một service trong bảng xếp hạng để xem bằng chứng.'}
              </p>
            </section>
          )}
        </div>
      )}

      <OtherMethods incident={incident} />

      <section className="card source">
        <h2>Nguồn</h2>
        <dl>
          <dt>Run</dt>
          <dd>
            <code>{incident.run_id}</code>
          </dd>
          <dt>Lần phân tích</dt>
          <dd>
            <code>{incident.analysis_id}</code>
            {incident.analysis_finished_at && (
              <>
                , xong lúc {formatTime(incident.analysis_finished_at)} UTC{' '}
                {formatDay(incident.analysis_finished_at)}
              </>
            )}
          </dd>
          <dt>Mã sự cố</dt>
          <dd>
            <code>{incident.incident_id}</code>
          </dd>
          <dt>File kết quả</dt>
          <dd>
            <a href={resultHref} download={`${incident.incident_id}.json`}>
              Tải JSON gốc
            </a>
            {incident.integrity === 'ok' && ', khớp mã sha256 ghi lúc phân tích xong'}
            <br />
            <code>{incident.result_sha256}</code>
          </dd>
        </dl>
        <p className="quiet">
          Tên run có thể chứa tên tình huống lỗi đã tạo. Engine không dùng tên này để xếp hạng.
        </p>
      </section>
    </>
  );
}

/** Khung thay cho hình khi đang tải hoặc không có dữ liệu để vẽ. */
function Figure({ title, loaded }: { title: string; loaded: Loaded<unknown> }) {
  return (
    <section className="card">
      <h2>{title}</h2>
      {loaded.state === 'error' ? (
        <p>Không vẽ được: {loaded.message}.</p>
      ) : (
        <p className="quiet">Đang đọc dữ liệu…</p>
      )}
    </section>
  );
}

function Evaluation({ incident }: { incident: IncidentDetail }) {
  const evaluation = incident.evaluation!;
  return (
    <section className="evaluation">
      <h2>Đối chiếu thí nghiệm</h2>
      {evaluation.status === 'not_scored' ? (
        <p>Sự cố này không được chấm: nó không nằm trong tập được ghép với lỗi đã tạo.</p>
      ) : evaluation.top1_correct === null ? (
        <p>
          Lỗi thật được tạo ở <b>{evaluation.root_cause_service}</b>. Engine không nêu nghi ngờ nào.
        </p>
      ) : (
        <p>
          Lỗi thật được tạo ở <b>{evaluation.root_cause_service}</b>. Nghi ngờ số 1{' '}
          <b>{evaluation.top1_correct ? 'đúng' : 'sai'}</b>. Người trực không có thông tin này.
        </p>
      )}
    </section>
  );
}

function OtherMethods({ incident }: { incident: IncidentDetail }) {
  const others = Object.entries(incident.top1_by_method).filter(
    ([method]) => method !== 'rca-engine',
  );
  if (others.length === 0) return null;
  const agreed = others.filter(([, service]) => service === incident.top1?.service).length;
  return (
    <section className="card">
      <h2>Nghi ngờ số 1 của các phương pháp khác</h2>
      <p>
        {incident.top1 && (
          <>
            {agreed} trong {others.length} phương pháp cũng nghi ngờ <b>{incident.top1.service}</b>
            .{' '}
          </>
        )}
        <span className="quiet">Chạy trên cùng dữ liệu, chỉ để so sánh.</span>
      </p>
      <ul className="methods">
        {others.map(([method, service]) => (
          <li key={method}>
            <span>{methodLabel(method)}</span>
            <b>{service ?? 'không xếp hạng'}</b>
            <span className="quiet">
              {incident.top1 && service === incident.top1.service ? 'giống engine' : 'khác engine'}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
