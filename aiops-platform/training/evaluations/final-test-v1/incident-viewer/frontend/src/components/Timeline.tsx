import { useState, type KeyboardEvent, type PointerEvent } from 'react';

import type { IncidentDetail, Timeline as TimelineData, TimelineCell } from '../api';
import { formatRatio, formatTime, symptomSentence } from '../lib/format.mjs';
import {
  LEVEL_BOUNDS,
  levelOf,
  minuteTicks,
  orderRows,
  summarize,
  timeScale,
} from '../lib/timeline.mjs';

interface Props {
  timeline: TimelineData;
  incident: IncidentDetail;
  selected: string | null;
  onSelect: (service: string) => void;
}

const VIEW_WIDTH = 1180;
const LABEL_WIDTH = 168;
/** Chừa chỗ cho nửa nhãn giờ cuối cùng. */
const RIGHT = 22;
const TOP = 62;
const ROW = 26;

const LEGEND = [
  ['low', 'dưới ngưỡng'],
  ['1', `vượt ngưỡng, dưới ${LEVEL_BOUNDS[0]} lần`],
  ['2', `${LEVEL_BOUNDS[0]} tới ${LEVEL_BOUNDS[1]} lần`],
  ['3', `từ ${LEVEL_BOUNDS[1]} lần`],
  ['silent', 'ngừng gửi số liệu'],
  ['none', 'không có điểm'],
] as const;

export function Timeline({ timeline, incident, selected, onSelect }: Props) {
  const [active, setActive] = useState<{ row: number; column: number } | null>(null);
  const { windows } = timeline;
  if (windows.length === 0) return null;

  const ranked = incident.ranking.map((entry) => entry.service);
  const rows = orderRows(timeline.rows, ranked);
  const scale = timeScale(windows, VIEW_WIDTH - LABEL_WIDTH - RIGHT);
  const x = (time: string | number) => LABEL_WIDTH + scale.x(time);
  const bottom = TOP + rows.length * ROW;
  const used = windows.filter((window) => window.used);
  const usedFrom = used[0] ? x(used[0].end) - scale.cellWidth : null;
  const usedTo = used[0] ? x(used[used.length - 1].end) : null;

  const point = (event: PointerEvent<SVGSVGElement>) => {
    const bounds = event.currentTarget.getBoundingClientRect();
    const ratio = VIEW_WIDTH / bounds.width;
    const left = (event.clientX - bounds.left) * ratio - LABEL_WIDTH;
    const row = Math.floor(((event.clientY - bounds.top) * ratio - TOP) / ROW);
    const column = windows.findIndex(
      (window) => left > scale.x(window.end) - scale.cellWidth && left <= scale.x(window.end),
    );
    setActive(rows[row] && column >= 0 ? { row, column } : null);
  };
  const move = (event: KeyboardEvent) => {
    const step = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[
      event.key
    ];
    if (!step) return;
    event.preventDefault();
    const start = {
      row: 0,
      column: Math.max(
        windows.findIndex((window) => window.used),
        0,
      ),
    };
    setActive((now) =>
      now === null
        ? start
        : {
            row: Math.min(Math.max(now.row + step[0], 0), rows.length - 1),
            column: Math.min(Math.max(now.column + step[1], 0), windows.length - 1),
          },
    );
  };

  return (
    <section className="card">
      <h2>Diễn biến theo thời gian</h2>
      <p>
        Mỗi ô là một cửa sổ 30 giây, cách nhau 15 giây. Màu càng đậm thì điểm bất thường của service
        càng vượt xa ngưỡng; điểm này là trung bình của những nguồn có dữ liệu trong ba nguồn
        metric, trace, log. Engine chỉ chấm điểm bằng các ô cao; ô thấp là phần trước đó và sau lúc
        phát hiện, hiện thêm cho người đọc.
      </p>
      <Readout
        cell={active && rows[active.row].cells[active.column]}
        service={active && rows[active.row].service}
        window={active && windows[active.column]}
      />
      <div className="figure-scroll">
        <svg
          className="heat"
          viewBox={`0 0 ${VIEW_WIDTH} ${bottom + 30}`}
          role="application"
          tabIndex={0}
          aria-label="Bảng màu bất thường của từng service theo thời gian. Dùng phím mũi tên để đọc từng ô, hoặc mở bảng chữ bên dưới."
          onPointerMove={point}
          onPointerLeave={() => setActive(null)}
          onKeyDown={move}
          onBlur={() => setActive(null)}
        >
          <defs>
            <pattern id="heat-silent" width="6" height="6" patternUnits="userSpaceOnUse">
              <path className="heat-silent-ground" d="M0 0h6v6H0z" />
              <path className="heat-silent-line" d="M-1 7 7-1" />
            </pattern>
            <pattern id="heat-none" width="6" height="6" patternUnits="userSpaceOnUse">
              <path className="heat-none-line" d="M-1 7 7-1" />
            </pattern>
          </defs>

          {rows.map((row, rowIndex) => {
            const top = TOP + rowIndex * ROW;
            return (
              <g key={row.service}>
                <text
                  className={`heat-label${row.service === incident.top1?.service ? ' heat-suspect' : ''}${row.service === selected ? ' heat-selected' : ''}`}
                  x={LABEL_WIDTH - 12}
                  y={top + 18}
                  onClick={() => onSelect(row.service)}
                >
                  {row.service}
                </text>
                {row.cells.map((cell, column) => (
                  <rect
                    key={column}
                    className={`heat-${levelOf(cell)}`}
                    x={x(windows[column].end) - scale.cellWidth + 0.5}
                    // Ô ngoài đoạn engine dùng thấp hơn; làm mờ thì màu đậm trông như màu nhạt.
                    y={top + (windows[column].used ? 1 : 7)}
                    width={scale.cellWidth - 1}
                    height={ROW - (windows[column].used ? 2 : 14)}
                  />
                ))}
              </g>
            );
          })}
          {active && (
            <rect
              className="heat-active"
              x={x(windows[active.column].end) - scale.cellWidth}
              y={TOP + active.row * ROW}
              width={scale.cellWidth}
              height={ROW}
            />
          )}

          {usedFrom !== null && usedTo !== null && (
            <g className="heat-used">
              <path d={`M${usedFrom} 26v-6H${usedTo}v6`} />
              <text x={(usedFrom + usedTo) / 2} y={13}>
                engine chấm điểm bằng đoạn này
              </text>
            </g>
          )}
          <Mark at={incident.estimated_start_time} label="bắt đầu" side="end" x={x} to={bottom} />
          <Mark at={incident.detected_at} label="phát hiện" side="start" x={x} to={bottom} />
          <Mark at={incident.resolved_at} label="đã hết" side="start" x={x} to={bottom} />

          {minuteTicks(scale.from, scale.to).map((tick) => (
            <g className="heat-tick" key={tick}>
              <path d={`M${x(tick)} ${bottom}v5`} />
              <text x={x(tick)} y={bottom + 21}>
                {formatTime(new Date(tick).toISOString())?.slice(0, 5)}
              </text>
            </g>
          ))}
        </svg>
      </div>
      <ul className="legend">
        {LEGEND.map(([level, label]) => (
          <li key={level}>
            <svg viewBox="0 0 18 14" width="18" height="14" aria-hidden="true">
              <rect className={`heat-${level}`} width="18" height="14" />
            </svg>
            {label}
          </li>
        ))}
      </ul>
      <p className="quiet">
        Khi một kết nối chậm hoặc lỗi, bảng này ghi nó ở service gọi, còn engine tìm bằng chứng cho
        service sở hữu đầu kia của kết nối. Vì vậy service bị nghi có thể không có ô đậm nào. Giờ là
        UTC.
      </p>
      <TimelineTable timeline={{ windows, rows }} />
    </section>
  );
}

interface MarkProps {
  at: string | null;
  label: string;
  side: 'start' | 'end';
  x: (time: string) => number;
  to: number;
}

function Mark({ at, label, side, x, to }: MarkProps) {
  if (!at) return null;
  const left = x(at);
  return (
    <g className="heat-mark">
      <path d={`M${left} 36V${to}`} />
      <text x={left + (side === 'start' ? 5 : -5)} y={49} textAnchor={side}>
        {label}
      </text>
    </g>
  );
}

interface ReadoutProps {
  cell: TimelineCell | null;
  service: string | null;
  window: TimelineData['windows'][number] | null;
}

function Readout({ cell, service, window }: ReadoutProps) {
  // Phần tử luôn có mặt: trình đọc màn hình chỉ đọc thay đổi trong vùng đã có từ trước.
  return (
    <p className="readout" role="status">
      {cell && service && window ? (
        <>
          <b>{service}</b>, {formatTime(window.start)} tới {formatTime(window.end)}:{' '}
          {cellSentence(cell, service)}
        </>
      ) : (
        <span className="quiet">Rê chuột vào một ô, hoặc dùng phím mũi tên, để đọc chi tiết.</span>
      )}
    </p>
  );
}

function cellSentence(cell: TimelineCell, service: string) {
  if (cell.state === 'no_data') return 'không có điểm, vì thiếu dữ liệu hoặc đang khởi động';
  if (cell.state === 'silent') return 'service ngừng gửi số liệu';
  if (cell.state === 'normal') return 'điểm bất thường dưới ngưỡng';
  const signal = symptomSentence({ signal: cell.signal, entity: cell.entity, service });
  return `${formatRatio(cell.ratio)}${signal ? `; tín hiệu mạnh nhất: ${signal}` : ''}`;
}

function TimelineTable({ timeline }: { timeline: TimelineData }) {
  return (
    <details>
      <summary>Xem dạng bảng</summary>
      <div className="figure-scroll">
        <table className="plain">
          <thead>
            <tr>
              <th scope="col">Service</th>
              <th scope="col">Bất thường từ</th>
              <th scope="col" className="number">
                Số ô bất thường
              </th>
              <th scope="col" className="number">
                Engine dùng
              </th>
              <th scope="col">Lúc điểm cao nhất</th>
            </tr>
          </thead>
          <tbody>
            {timeline.rows.map((row) => {
              const { first, total, used, peak } = summarize(timeline.windows, row.cells);
              return (
                <tr key={row.service}>
                  <th scope="row">{row.service}</th>
                  <td>{first ? formatTime(first.start) : 'không có'}</td>
                  <td className="number">{total}</td>
                  <td className="number">{used}</td>
                  <td>{peak ? cellSentence(peak, row.service) : ''}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </details>
  );
}
