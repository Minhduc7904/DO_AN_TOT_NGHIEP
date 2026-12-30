import { useState, type KeyboardEvent, type PointerEvent } from 'react';

import type { IncidentDetail, Timeline as TimelineData, TimelineCell } from '../api';
import { formatRatio, formatTime, symptomSentence } from '../lib/format.mjs';
import { scrollTo } from '../lib/scroll';
import {
  LEVEL_BOUNDS,
  levelOf,
  middleOf,
  minuteTicks,
  orderRows,
  summarize,
  timeScale,
} from '../lib/timeline.mjs';

interface Props {
  timeline: TimelineData;
  incident: IncidentDetail;
}

const VIEW_WIDTH = 1200;
const LABEL_WIDTH = 170;
/** Chừa chỗ cho nửa nhãn giờ cuối cùng. */
const RIGHT = 22;
/** Nửa bề rộng của nhãn giờ. */
const HALF_TICK = 20;
const TOP = 50;
const ROW = 28;
const CELL = 20;

const LEGEND = [
  ['1', `vượt ngưỡng, dưới ${LEVEL_BOUNDS[0]} lần`],
  ['2', `${LEVEL_BOUNDS[0]} tới ${LEVEL_BOUNDS[1]} lần`],
  ['3', `từ ${LEVEL_BOUNDS[1]} lần`],
  ['silent', 'ngừng gửi số liệu'],
  ['low', 'dưới ngưỡng'],
] as const;

/** Điểm bất thường của mọi service theo thời gian. */
export function Heatmap({ timeline, incident }: Props) {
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
    const ratio = (VIEW_WIDTH - LABEL_WIDTH) / bounds.width;
    const left = (event.clientX - bounds.left) * ratio;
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

  const suspectRow = rows.findIndex((row) => row.service === incident.top1?.service);
  const band = suspectRow >= 0 && (
    <rect className="heat-suspect" y={TOP + suspectRow * ROW} width={VIEW_WIDTH} height={ROW} />
  );
  // Màn hình hẹp: lúc bắt đầu nằm ngay bên phải cột tên, chừa chỗ cho nhãn của vạch.
  const opening = incident.estimated_start_time ?? incident.detected_at;
  return (
    <figure className="heatmap">
      <div className="figure-scroll" ref={scrollTo((x(opening) - 60) / VIEW_WIDTH)}>
        <div className="heat-frame">
          {/* Hình riêng cho cột tên để nó đứng yên khi cuộn ngang. */}
          <svg
            className="heat heat-names"
            viewBox={`0 0 ${LABEL_WIDTH} ${bottom + 48}`}
            style={{ flexBasis: `${(LABEL_WIDTH / VIEW_WIDTH) * 100}%` }}
            aria-hidden="true"
          >
            {band}
            {rows.map((row, rowIndex) => (
              <text key={row.service} className="heat-label" x={10} y={TOP + rowIndex * ROW + 19}>
                {row.service}
              </text>
            ))}
          </svg>
          <svg
            className="heat heat-plot"
            viewBox={`${LABEL_WIDTH} 0 ${VIEW_WIDTH - LABEL_WIDTH} ${bottom + 48}`}
            role="application"
            tabIndex={0}
            aria-label="Bảng màu bất thường của từng service theo thời gian. Dùng phím mũi tên để đọc từng ô, hoặc mở bảng chữ bên dưới."
            onPointerMove={point}
            onPointerDown={point}
            // Chạm bằng ngón tay thì `leave` tới ngay sau khi nhấc tay: giữ ô vừa chạm để còn đọc.
            onPointerLeave={(event) => event.pointerType === 'mouse' && setActive(null)}
            onKeyDown={move}
            onBlur={() => setActive(null)}
          >
            <defs>
              <pattern id="heat-silent" width="6" height="6" patternUnits="userSpaceOnUse">
                <path className="heat-silent-ground" d="M0 0h6v6H0z" />
                <path className="heat-silent-line" d="M-1 7 7-1M-1 1 1-1M5 7 7 5" />
              </pattern>
            </defs>

            {band}
            {usedFrom !== null && usedTo !== null && (
              <g className="heat-used">
                <rect x={usedFrom} y={TOP} width={usedTo - usedFrom} height={bottom - TOP} />
                <text x={(usedFrom + usedTo) / 2} y={bottom + 42}>
                  engine chấm điểm bằng đoạn này
                </text>
              </g>
            )}
            {rows.map((row, rowIndex) => {
              const top = TOP + rowIndex * ROW;
              return (
                <g key={row.service}>
                  {row.cells.map((cell, column) => (
                    <Cell
                      key={column}
                      level={levelOf(cell)}
                      x={x(windows[column].end) - scale.cellWidth}
                      middle={top + ROW / 2}
                      width={scale.cellWidth}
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

            <Mark at={incident.estimated_start_time} label="bắt đầu" side="end" x={x} to={bottom} />
            <Mark at={incident.detected_at} label="phát hiện" side="start" x={x} to={bottom} />
            <Mark at={incident.resolved_at} label="xác nhận hết" side="start" x={x} to={bottom} />

            {minuteTicks(scale.from, scale.to).map((tick) => (
              <g className="heat-tick" key={tick}>
                <path d={`M${x(tick)} ${bottom}v5`} />
                {/* Nhãn sát mép trái sẽ bị cột tên che mất một nửa. */}
                {scale.x(tick) >= HALF_TICK && (
                  <text x={x(tick)} y={bottom + 20}>
                    {formatTime(new Date(tick).toISOString())?.slice(0, 5)}
                  </text>
                )}
              </g>
            ))}
          </svg>
        </div>
      </div>
      <Readout
        cell={active && rows[active.row].cells[active.column]}
        service={active && rows[active.row].service}
        window={active && windows[active.column]}
      />
      <ul className="legend">
        {LEGEND.map(([level, label]) => (
          <li key={level}>
            <svg viewBox="0 0 18 20" width="18" height="20" aria-hidden="true">
              <Cell level={level} x={0} middle={10} width={18} />
            </svg>
            {label}
          </li>
        ))}
        <li>để trống: không có điểm</li>
      </ul>
      <details className="more">
        <summary>Cách đọc hình này</summary>
        <p>
          Mỗi ô là một cửa sổ 30 giây, cách nhau 15 giây. Độ đậm là điểm bất thường của service so
          với ngưỡng. Điểm này là trung bình của những nguồn có dữ liệu trong ba nguồn metric,
          trace, log.
        </p>
        <p>
          Service bị nghi ngờ có thể không có ô đậm nào. Khi một kết nối chậm hoặc lỗi, hình này ghi
          nó ở service gọi, còn engine tìm bằng chứng cho service sở hữu đầu kia của kết nối. Vì vậy
          gateway có thể rất đậm mà không bị nghi: engine không xếp hạng gateway.
        </p>
        <p>
          Vài ô đậm lẻ trước vạch "bắt đầu" chưa đủ để mở sự cố: phải có 4 cửa sổ vượt ngưỡng ở cùng
          một tín hiệu, hai lần vượt cách nhau không quá 2 phút.
        </p>
      </details>
      <TimelineTable timeline={{ windows, rows }} />
    </figure>
  );
}

interface CellProps {
  level: string;
  x: number;
  middle: number;
  width: number;
}

/** Ô dưới ngưỡng chỉ là nét mảnh để ô bất thường nổi lên; không có điểm thì để trống. */
function Cell({ level, x, middle, width }: CellProps) {
  if (level === 'none') return null;
  const height = level === 'low' ? 2 : CELL;
  const gap = level === 'low' ? 0 : 0.5;
  return (
    <rect
      className={`heat-${level}`}
      x={x + gap}
      y={middle - height / 2}
      width={width - 2 * gap}
      height={height}
    />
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
      <path d={`M${left} 20V${to}`} />
      <text x={left + (side === 'start' ? 6 : -6)} y={33} textAnchor={side}>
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
        <span className="quiet">
          Rê chuột hoặc chạm vào một ô, hoặc dùng phím mũi tên, để đọc chi tiết.
        </span>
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
    <details className="more">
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
              <th scope="col">Điểm cao nhất</th>
            </tr>
          </thead>
          <tbody>
            {timeline.rows.map((row) => {
              const { first, total, used, peak } = summarize(timeline.windows, row.cells);
              return (
                <tr key={row.service}>
                  <th scope="row">{row.service}</th>
                  <td>{first ? formatTime(middleOf(first)) : 'không có'}</td>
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
