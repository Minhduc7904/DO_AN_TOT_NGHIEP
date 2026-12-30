import assert from 'node:assert/strict';
import { test } from 'node:test';

import { hrefTo, nextView, parseRoute, VIEWS } from './route.mjs';

test('địa chỉ phải đủ ba phần của khóa; phần thứ tư chọn chỗ đọc', () => {
  const key = ['run', 'rq4-full', 'inc-1'];
  assert.deepEqual(parseRoute('#/run/rq4-full/inc-1'), { key, view: 'tom-tat' });
  assert.deepEqual(parseRoute('#/run/rq4-full/inc-1/duong-lan'), { key, view: 'duong-lan' });
  assert.deepEqual(parseRoute('#/run/rq4-full/inc-1/khong-co'), { key, view: 'tom-tat' });
  assert.deepEqual(parseRoute('#/a%2Fb/c/d')?.key, ['a/b', 'c', 'd']);
  for (const hash of ['', '#', '#/', '#/run/rq4-full', '#/run//inc-1', '#/%/b/c', '#/a/b/c/d/e']) {
    assert.equal(parseRoute(hash), null, hash);
  }
});

test('địa chỉ tạo ra đọc lại được, ở mọi phần', () => {
  const key = ['run/1', 'rq4 full', 'inc%1'];
  for (const [view] of VIEWS) assert.deepEqual(parseRoute(hrefTo(key, view)), { key, view });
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
