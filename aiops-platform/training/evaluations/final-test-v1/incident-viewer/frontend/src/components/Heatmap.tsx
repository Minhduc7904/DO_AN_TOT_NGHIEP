import { useState, type KeyboardEvent, type PointerEvent } from 'react';

import type { IncidentDetail, Timeline as TimelineData, TimelineCell } from '../api';
import { formatRatio, formatTime, symptomSentence } from '../lib/format.mjs';
import { scrollTo } from '../lib/scroll';
import { useWidth } from '../lib/width';
import { notableRows } from '../lib/story.mjs';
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
  selected: string | null;
  /** Hiện cả service không vượt ngưỡng. */
  whole: boolean;
}

/** Bề ngang hình tính theo đơn vị của hình. Khung rộng hơn mức này thì hình dài thêm chứ chữ không phình. */
const MIN_VIEW_WIDTH = 1000;
/** Một đơn vị của hình to nhất chừng này px, để chữ trong hình bằng chữ của trang. */
const MAX_SCALE = 1.05;
const LABEL_WIDTH = 166;
/** Chừa chỗ cho nửa nhãn giờ cuối cùng. */
const RIGHT = 22;
/** Nửa bề rộng của nhãn giờ. */
const HALF_TICK = 20;
/** Chỗ cần cho nhãn "xác nhận hết". */
const RESOLVED_LABEL = 105;
const TOP = 60;
const ROW = 34;
const CELL = 22;

const LEVELS = ['1', '2', '3'];

/** Điểm bất thường của mọi service theo thời gian. */
export function Heatmap({ timeline, incident, selected, whole }: Props) {
  // Nhớ tên service, không nhớ số thứ tự: số hàng đổi được trong lúc con trỏ còn ở trên hình.
  const [active, setActive] = useState<{ service: string; column: number } | null>(null);
  const [frame, width] = useWidth();
  const viewWidth = Math.max(MIN_VIEW_WIDTH, Math.round(width / MAX_SCALE));
  const { windows } = timeline;
  if (windows.length === 0) return null;

  const ranked = incident.ranking.map((entry) => entry.service);
  const suspect = incident.top1?.service ?? null;
  const every = orderRows(timeline.rows, ranked);
  const rows = whole ? every : notableRows(every, [suspect, selected]);
  const scale = timeScale(windows, viewWidth - LABEL_WIDTH - RIGHT);
  const x = (time: string | number) => LABEL_WIDTH + scale.x(time);
  const bottom = TOP + rows.length * ROW;
  const activeRow = rows.findIndex((row) => row.service === active?.service);
  const current = active && activeRow >= 0 ? active : null;
  const used = windows.filter((window) => window.used);
  const usedFrom = used[0] ? x(used[0].end) - scale.cellWidth : null;
  const usedTo = used[0] ? x(used[used.length - 1].end) : null;

  const point = (event: PointerEvent<SVGSVGElement>) => {
    const bounds = event.currentTarget.getBoundingClientRect();
    const ratio = (viewWidth - LABEL_WIDTH) / bounds.width;
    const left = (event.clientX - bounds.left) * ratio;
    const row = rows[Math.floor(((event.clientY - bounds.top) * ratio - TOP) / ROW)];
    const column = windows.findIndex(
      (window) => left > scale.x(window.end) - scale.cellWidth && left <= scale.x(window.end),
    );
    setActive(row && column >= 0 ? { service: row.service, column } : null);
  };
  const move = (event: KeyboardEvent) => {
    const step = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[
      event.key
    ];
    if (!step) return;
    event.preventDefault();
    const firstUsed = windows.findIndex((window) => window.used);
    const row = current ? activeRow + step[0] : 0;
    const column = current ? current.column + step[1] : firstUsed;
    setActive({
      service: rows[Math.min(Math.max(row, 0), rows.length - 1)].service,
      column: Math.min(Math.max(column, 0), windows.length - 1),
    });
  };

  // Màn hình hẹp: lúc bắt đầu nằm ngay bên phải cột tên, chừa chỗ cho nhãn của vạch.
  const opening = incident.estimated_start_time ?? incident.detected_at;
  return (
    <figure className="heatmap" ref={frame}>
      <div className="figure-scroll" ref={scrollTo((x(opening) - 125) / viewWidth)}>
        <div className="heat-frame">
          {/* Hình riêng cho cột tên để nó đứng yên khi cuộn ngang. */}
          <svg
            className="heat heat-names"
            viewBox={`0 0 ${LABEL_WIDTH} ${bottom + 55}`}
            style={{ flexBasis: `${(LABEL_WIDTH / viewWidth) * 100}%` }}
            aria-hidden="true"
          >
            {rows.map((row, rowIndex) => (
              <text
                key={row.service}
                className={row.service === suspect ? 'heat-label heat-label-suspect' : 'heat-label'}
                x={0}
                y={TOP + rowIndex * ROW + 23}
              >
                {row.service}
              </text>
            ))}
          </svg>
          <svg
            className="heat heat-plot"
            viewBox={`${LABEL_WIDTH} 0 ${viewWidth - LABEL_WIDTH} ${bottom + 55}`}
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

            {usedFrom !== null && usedTo !== null && (
              <g className="heat-used">
                <rect x={usedFrom} y={TOP} width={usedTo - usedFrom} height={bottom - TOP} />
                <path className="heat-bracket" d={`M${usedFrom} ${bottom + 27}v6H${usedTo}v-6`} />
                <text x={(usedFrom + usedTo) / 2} y={bottom + 49}>
                  engine chấm điểm bằng đoạn này
                </text>
              </g>
            )}
            {rows.map((row, rowIndex) => {
              const top = TOP + rowIndex * ROW;
              return (
                <g key={row.service} className={row.service === suspect ? 'heat-red' : undefined}>
                  <path
                    className="heat-base"
                    d={`M${LABEL_WIDTH} ${top + ROW / 2}H${viewWidth - RIGHT}`}
                  />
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
            {current && (
              <rect
                className="heat-active"
                x={x(windows[current.column].end) - scale.cellWidth}
                y={TOP + activeRow * ROW}
                width={scale.cellWidth}
                height={ROW}
              />
            )}

            <Mark
              at={incident.estimated_start_time}
              label="bắt đầu"
              estimated
              side="end"
              x={x}
              to={bottom}
            />
            <Mark at={incident.detected_at} label="phát hiện" side="start" x={x} to={bottom} />
            <Mark
              at={incident.resolved_at}
              label="xác nhận hết"
              // Sát mép phải thì nhãn quay vào trong, không thì bị cắt.
              side={
                incident.resolved_at && viewWidth - x(incident.resolved_at) < RESOLVED_LABEL
                  ? 'end'
                  : 'start'
              }
              x={x}
              to={bottom}
            />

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
      {suspect && !rows.find((row) => row.service === suspect)?.cells.some(isAbnormal) && (
        <p className="heat-why">
          {suspect} không có ô nào: lời gọi chậm hoặc lỗi được ghi ở service gọi, còn engine tìm
          bằng chứng cho service sở hữu đầu kia.
        </p>
      )}
      <ul className="legend">
        {suspect && (
          <li>
            <Swatches levels={LEVELS} red /> service bị nghi
          </li>
        )}
        <li>
          <Swatches levels={LEVELS} /> {suspect && 'service khác, '}càng đậm càng khác lúc bình
          thường
        </li>
        {rows.some((row) => row.cells.some((cell) => cell.state === 'silent')) && (
          <li>
            <Swatches levels={['silent']} /> ngừng gửi số liệu
          </li>
        )}
      </ul>
      <Readout
        cell={current && rows[activeRow].cells[current.column]}
        service={current && current.service}
        window={current && windows[current.column]}
      />
      <div className="more-row">
        <details className="more">
          <summary>Cách đọc hình này</summary>
          <p>
            Mỗi ô là một cửa sổ 30 giây, cách nhau 15 giây. Độ đậm là điểm bất thường của service so
            với ngưỡng. Điểm này là trung bình của những nguồn có dữ liệu trong ba nguồn metric,
            trace, log. Ba mức đậm là dưới {LEVEL_BOUNDS[0]} lần ngưỡng, từ {LEVEL_BOUNDS[0]} tới{' '}
            {LEVEL_BOUNDS[1]} lần, và từ {LEVEL_BOUNDS[1]} lần. Dưới ngưỡng hoặc không có điểm thì
            không tô.
          </p>
          <p>
            Service bị nghi ngờ có thể không có ô đậm nào. Khi một kết nối chậm hoặc lỗi, hình này
            ghi nó ở service gọi, còn engine tìm bằng chứng cho service sở hữu đầu kia của kết nối.
            Vì vậy gateway có thể rất đậm mà không bị nghi: engine không xếp hạng gateway.
          </p>
          <p>
            Vài ô đậm lẻ trước vạch "bắt đầu" chưa đủ để mở sự cố: phải có 4 cửa sổ vượt ngưỡng ở
            cùng một tín hiệu, hai lần vượt cách nhau không quá 2 phút.
          </p>
        </details>
        <TimelineTable timeline={{ windows, rows: every }} />
      </div>
    </figure>
  );
}

interface CellProps {
  level: string;
  x: number;
  middle: number;
  width: number;
}

/** Chỉ tô ô vượt ngưỡng, và để các ô kề nhau liền thành một dải: người ngồi xa đọc dải, không đọc ô. */
function Cell({ level, x, middle, width }: CellProps) {
  if (level === 'none' || level === 'low') return null;
  return (
    // Nới thêm một chút để hai ô kề nhau không hở vạch trắng khi thu phóng.
    <rect
      className={`heat-${level}`}
      x={x}
      y={middle - CELL / 2}
      width={width + 0.4}
      height={CELL}
    />
  );
}

const isAbnormal = (cell: TimelineCell) => cell.state === 'abnormal' || cell.state === 'silent';

function Swatches({ levels, red }: { levels: string[]; red?: boolean }) {
  const width = levels.length * 16;
  return (
    <svg
      className={red ? 'heat-red' : undefined}
      viewBox={`0 0 ${width} 22`}
      width={width}
      height="16"
      aria-hidden="true"
    >
      {levels.map((level, index) => (
        <Cell key={level} level={level} x={index * 16} middle={11} width={16} />
      ))}
    </svg>
  );
}

interface MarkProps {
  at: string | null;
  label: string;
  /** Mốc do engine ước lượng, không phải giờ đo được. */
  estimated?: boolean;
  side: 'start' | 'end';
  x: (time: string) => number;
  to: number;
}

function Mark({ at, label, estimated, side, x, to }: MarkProps) {
  if (!at) return null;
  const left = x(at);
  const textX = left + (side === 'start' ? 6 : -6);
  return (
    <g className="heat-mark">
      <path d={`M${left} 12V${to}`} />
      <text x={textX} y={24} textAnchor={side}>
        {label}
      </text>
      <text className="heat-clock" x={textX} y={43} textAnchor={side}>
        {estimated && 'khoảng '}
        {formatTime(at)}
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
        <span className="quiet">Chỉ vào một ô để đọc chi tiết.</span>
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
