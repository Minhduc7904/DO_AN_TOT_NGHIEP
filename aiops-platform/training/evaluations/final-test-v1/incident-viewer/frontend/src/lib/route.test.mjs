import assert from 'node:assert/strict';
import { test } from 'node:test';

import { hrefTo, parseRoute } from './route.mjs';

test('địa chỉ phải đủ ba phần của khóa; sai dạng thì về danh sách', () => {
  assert.deepEqual(parseRoute('#/run/rq4-full/inc-1'), {
    key: ['run', 'rq4-full', 'inc-1'],
    service: null,
  });
  assert.deepEqual(parseRoute('#/a%2Fb/c/d')?.key, ['a/b', 'c', 'd']);
  for (const hash of ['', '#', '#/', '#/run/a', '#/run//inc-1', '#/%/b/c', '#/a/b/c/d/e']) {
    assert.equal(parseRoute(hash), null, hash);
  }
});

test('phần thứ tư là service đang xem', () => {
  assert.equal(parseRoute('#/run/rq4-full/inc-1/ai-worker')?.service, 'ai-worker');
  assert.equal(parseRoute('#/run/rq4-full/inc-1/')?.service, null);
});

test('địa chỉ tạo ra đọc lại được, kể cả khi tên có ký tự đặc biệt', () => {
  const key = ['run/1', 'rq4 full', 'inc%1'];
  for (const service of [null, 'media', 'ai/worker']) {
    assert.deepEqual(parseRoute(hrefTo(key, service)), { key, service });
  }
  assert.equal(hrefTo(['a', 'b', 'c']), '#/a/b/c');
});
