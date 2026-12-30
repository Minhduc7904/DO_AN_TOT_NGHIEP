import assert from 'node:assert/strict';
import { test } from 'node:test';

import {
  abnormalServices,
  insideIncident,
  levelOf,
  middleOf,
  minuteTicks,
  orderRows,
  summarize,
  timeScale,
} from './timeline.mjs';

const at = (seconds) => new Date(Date.UTC(2026, 11, 3, 1, 32, seconds)).toISOString();
const window = (start, used) => ({ start: at(start), end: at(start + 30), used });
const cell = (state, ratio = null) => ({ state, ratio, signal: null, entity: null });

test('màu theo số lần vượt ngưỡng', () => {
  assert.equal(levelOf(cell('no_data')), 'none');
  assert.equal(levelOf(cell('normal', 0.9)), 'low');
  assert.equal(levelOf(cell('silent')), 'silent');
  assert.equal(levelOf(cell('abnormal', 1.1)), '1');
  assert.equal(levelOf(cell('abnormal', 19.9)), '1');
  assert.equal(levelOf(cell('abnormal', 20)), '2');
  assert.equal(levelOf(cell('abnormal', 100)), '3');
});

test('ô bất thường trước lúc bắt đầu hoặc sau khi hết không thuộc sự cố', () => {
  // Giữa các cửa sổ: giây 15, 30, 45, 60.
  const windows = [window(0, true), window(15, true), window(30, false), window(45, false)];
  const incident = { estimated_start_time: at(30), resolved_at: at(60) };
  assert.deepEqual(
    windows.map((item) => insideIncident(item, incident)),
    [false, true, true, false],
  );
  const open = { estimated_start_time: null, resolved_at: null };
  assert.ok(windows.every((item) => insideIncident(item, open)));

  const row = (service, ...states) => ({ service, cells: states.map((state) => cell(state)) });
  const rows = [
    row('before', 'abnormal', 'normal', 'normal', 'normal'),
    row('scored', 'normal', 'abnormal', 'silent', 'normal'),
    row('later', 'normal', 'normal', 'silent', 'normal'),
    row('after', 'normal', 'normal', 'normal', 'abnormal'),
  ];
  // Cửa sổ thứ hai còn trong đoạn chấm điểm, cửa sổ thứ ba thì không.
  assert.deepEqual(
    [...abnormalServices({ windows, rows }, incident)],
    [
      ['scored', 'scored'],
      ['later', 'later'],
    ],
  );
});

test('giờ của một ô là giữa cửa sổ, trùng với giờ bắt đầu engine ghi', () => {
  assert.equal(middleOf(window(0, true)), at(15));
});

test('tóm tắt một hàng: ô đầu tiên, số ô, ô vượt xa nhất', () => {
  const windows = [window(0, true), window(15, true), window(30, false), window(45, false)];
  const cells = [cell('normal', 0.5), cell('abnormal', 30), cell('abnormal', 50), cell('silent')];
  const summary = summarize(windows, cells);
  assert.equal(summary.first, windows[1]);
  assert.deepEqual([summary.used, summary.total, summary.peak], [1, 3, cells[2]]);
  assert.deepEqual(summarize(windows, [cell('normal', 0.5), cell('no_data')]), {
    first: null,
    used: 0,
    total: 0,
    peak: null,
  });
});

test('hàng theo thứ hạng, service không được xếp hạng đứng cuối', () => {
  const rows = ['ai', 'gateway', 'media'].map((service) => ({ service }));
  assert.deepEqual(
    orderRows(rows, ['media', 'ai']).map((row) => row.service),
    ['media', 'ai', 'gateway'],
  );
});

test('ô của một cửa sổ kết thúc đúng lúc cửa sổ đóng', () => {
  const windows = [window(0, true), window(15, true), window(30, true)];
  const scale = timeScale(windows, 300);
  assert.equal(scale.cellWidth, 100);
  assert.equal(scale.x(windows[0].end), 100);
  assert.equal(scale.x(windows[2].end), 300);
  // Lúc bắt đầu ước lượng là giữa cửa sổ đầu tiên vượt ngưỡng, tức mép trái ô của cửa sổ đó.
  assert.equal(scale.x(at(15 + 15)), 100);
});

test('trục giờ có tối đa khoảng 12 nhãn, ở phút chẵn', () => {
  const from = Date.UTC(2026, 11, 3, 1, 27, 15);
  const ticks = minuteTicks(from, from + 17 * 60_000);
  assert.equal(new Date(ticks[0]).toISOString(), '2026-12-03T01:28:00.000Z');
  assert.equal(ticks[1] - ticks[0], 120_000);
  assert.equal(ticks.length, 9);
});
