import assert from 'node:assert/strict';
import { test } from 'node:test';

import { hrefTo, nextView, parseRoute, VIEWS } from './route.mjs';

test('địa chỉ phải đủ ba phần của khóa; phần thứ tư chọn chỗ đọc', () => {
  const key = ['run', 'rq4-full', 'inc-1'];
  const at = (rest) => parseRoute(`#/run/rq4-full/inc-1${rest}`);
  assert.deepEqual(at(''), { key, view: 'tom-tat', service: null });
  assert.deepEqual(at('/duong-lan'), { key, view: 'duong-lan', service: null });
  assert.deepEqual(at('/khong-co'), { key, view: 'tom-tat', service: null });
  assert.deepEqual(parseRoute('#/a%2Fb/c/d')?.key, ['a/b', 'c', 'd']);
  for (const hash of ['', '#', '#/', '#/run/a', '#/run//inc-1', '#/%/b/c', '#/a/b/c/d/e/f']) {
    assert.equal(parseRoute(hash), null, hash);
  }
});

test('service được chọn nằm trong địa chỉ, chỉ ở phần xem được từng service', () => {
  const at = (rest) => parseRoute(`#/run/rq4-full/inc-1${rest}`)?.service;
  assert.equal(at('/bang-chung/ai-worker'), 'ai-worker');
  assert.equal(at('/duong-lan/gateway'), 'gateway');
  assert.equal(at('/bang-chung/'), null);
  assert.equal(at('/doi-chieu/ai-worker'), null);
  const key = ['run', 'rq4-full', 'inc-1'];
  assert.deepEqual(parseRoute(hrefTo(key, 'bang-chung', 'ai/worker')), {
    key,
    view: 'bang-chung',
    service: 'ai/worker',
  });
});

test('địa chỉ tạo ra đọc lại được, ở mọi phần', () => {
  const key = ['run/1', 'rq4 full', 'inc%1'];
  for (const [view] of VIEWS) {
    assert.deepEqual(parseRoute(hrefTo(key, view)), { key, view, service: null });
  }
  assert.equal(hrefTo(['a', 'b', 'c']), '#/a/b/c');
});

test('đi theo nút đọc tiếp thì qua đủ mọi phần một lần', () => {
  const visited = [];
  for (let view = VIEWS[0][0]; view; view = nextView(view)) visited.push(view);
  assert.deepEqual(
    visited,
    VIEWS.map(([view]) => view),
  );
});
