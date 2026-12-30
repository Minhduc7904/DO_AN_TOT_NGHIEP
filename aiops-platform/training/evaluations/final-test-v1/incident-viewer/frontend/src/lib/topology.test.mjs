import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';

import { connectionsOf, layout, reversePath, serviceBox } from './topology.mjs';

const SAMPLE = new URL('../../../sample-data/', import.meta.url);

/** Đồ thị thật trong dữ liệu mẫu, đã bỏ cạnh chỉ có trong thiết kế như API làm. */
const samples = readdirSync(SAMPLE, { recursive: true })
  .filter((path) => /graphs\/.*\.json$/.test(path))
  .map((path) => {
    const read = (name) => JSON.parse(readFileSync(new URL(name, SAMPLE), 'utf8'));
    const data = read(path);
    return {
      graph: { nodes: data.nodes, edges: data.edges.filter((edge) => edge.observed) },
      path: read(path.replace('/graphs/', '/')).ranking[0].propagation_path ?? [],
    };
  });
const graphs = samples.map((sample) => sample.graph);

const service = (id) => ({ id, kind: 'service' });
const edge = (source, target, type = 'sync') => ({ source, target, type, calls: 1, errors: 0 });

test('mọi service trong dữ liệu mẫu có chỗ trên sơ đồ, không ô nào đè nhau', () => {
  assert.equal(graphs.length, 5);
  for (const graph of graphs) {
    const { boxes, unplaced } = layout(graph, null);
    assert.equal(boxes.length, 11);
    assert.deepEqual(unplaced, []);
    for (const a of boxes) {
      for (const b of boxes) {
        const apart =
          a.x + a.width <= b.x || b.x + b.width <= a.x || a.y + a.height <= b.y || b.y + b.height <= a.y; // prettier-ignore
        assert.ok(a === b || apart, `${a.id} đè ${b.id}`);
      }
    }
  }
});

const on = ([x, y], box) =>
  x >= box.x && x <= box.x + box.width && y >= box.y && y <= box.y + box.height;

test('nét gọi bắt đầu ở bên gọi và kết thúc ở bên được gọi', () => {
  for (const graph of graphs) {
    for (const call of layout(graph, null).calls) {
      const [start, end] = endsOf(call.path);
      assert.ok(on(start, serviceBox(call.source)), `${call.source}>${call.target} sai điểm đầu`);
      assert.ok(on(end, serviceBox(call.target)), `${call.source}>${call.target} sai điểm cuối`);
    }
  }
});

test('mũi tên lỗi lan của dữ liệu mẫu đi từ ô nguồn tới ô đích', () => {
  let drawn = 0;
  for (const { graph, path } of samples) {
    const { spread } = layout(graph, { component: null, propagation_path: path });
    assert.equal(spread.length, Math.max(path.length - 1, 0));
    for (const arrow of spread) {
      const [start, end] = endsOf(arrow.path);
      assert.ok(on(start, serviceBox(arrow.source)), `${arrow.source}>${arrow.target} sai đầu`);
      assert.ok(on(end, serviceBox(arrow.target)), `${arrow.source}>${arrow.target} sai cuối`);
      drawn += 1;
    }
  }
  assert.equal(drawn, 4);
});

test('hai service gọi nhau cả hai chiều: lỗi lan vẽ cạnh lời gọi trực tiếp, không phải hàng đợi', () => {
  const nodes = [service('media'), service('ai-worker')];
  const queue = edge('media', 'ai-worker', 'async');
  const top1 = { component: null, propagation_path: ['media', 'ai-worker'] };
  const both = layout({ nodes, edges: [queue, edge('ai-worker', 'media')] }, top1);
  const direct = both.calls.find((call) => call.source === 'ai-worker');
  assert.equal(both.spread[0].path, reversePath(direct.path));
  const queueOnly = layout({ nodes, edges: [queue] }, top1);
  assert.equal(queueOnly.spread[0].path, queueOnly.calls[0].path);
});

test('kiểu nét theo loại lời gọi', () => {
  const nodes = [service('course'), service('media-worker'), service('identity')];
  const edges = [edge('course', 'media-worker', 'async'), edge('course', 'identity', 'auth')];
  assert.deepEqual(
    layout({ nodes, edges }, null).calls.map((call) => call.style),
    ['async', 'auth'],
  );
});

test('mũi tên lỗi lan đi từ service bị nghi, kể cả khi ngược chiều gọi', () => {
  const graph = {
    nodes: [service('gateway'), service('course')],
    edges: [edge('gateway', 'course')],
  };
  const [spread] = layout(graph, {
    component: null,
    propagation_path: ['course', 'gateway'],
  }).spread;
  const [start, end] = endsOf(spread.path);
  assert.ok(start[0] > end[0], 'phải đi từ course (bên phải) sang gateway (bên trái)');
  assert.notDeepEqual(spread.shift, [0, 0]);
});

test('không có đường lan truyền thì không vẽ mũi tên lỗi lan', () => {
  const graph = { nodes: [service('course')], edges: [] };
  assert.deepEqual(layout(graph, { component: null, propagation_path: [] }).spread, []);
});

test('chỉ vẽ hạ tầng là thành phần bị nghi, đặt cạnh service sở hữu nó', () => {
  const graph = {
    nodes: [
      service('media'),
      service('media-worker'),
      { id: 'media-minio', kind: 'infrastructure' },
      { id: 'media-postgres', kind: 'infrastructure' },
    ],
    edges: [
      edge('media-worker', 'media-minio', 'dependency'),
      edge('media', 'media-minio', 'dependency'),
      edge('media', 'media-postgres', 'dependency'),
    ],
  };
  const { infrastructure } = layout(graph, { component: 'media-minio', propagation_path: [] });
  assert.equal(infrastructure?.box.id, 'media-minio');
  assert.deepEqual(
    infrastructure?.calls.map((call) => call.source),
    ['media', 'media-worker'],
  );
  // Nghi chính service (như C6) thì không vẽ thêm ô nào, kể cả khi có service khác gọi nó.
  const called = { ...graph, edges: [...graph.edges, edge('media-worker', 'media')] };
  assert.equal(layout(called, { component: 'media', propagation_path: [] }).infrastructure, null);
});

test('một cặp vừa gọi thẳng vừa xác thực chỉ vẽ một nét, kiểu gọi thẳng', () => {
  const graph = {
    nodes: [service('gateway'), service('identity')],
    edges: [edge('gateway', 'identity', 'auth'), edge('gateway', 'identity', 'sync')],
  };
  const { calls } = layout(graph, null);
  assert.deepEqual(
    calls.map((call) => call.style),
    ['sync'],
  );
});

test('service lạ được nêu tên thay vì biến mất', () => {
  const graph = { nodes: [service('billing')], edges: [edge('billing', 'gateway')] };
  assert.deepEqual(layout(graph, null).unplaced, ['billing']);
});

test('đảo chiều nét thẳng, nét ngang, nét dọc và nét cong', () => {
  assert.equal(reversePath('M92 150V60'), 'M92 60L92 150');
  assert.equal(reversePath('M582 176H622'), 'M622 176L582 176');
  assert.equal(reversePath('M530 202 744 300'), 'M744 300L530 202');
  assert.equal(reversePath('M1 2C3 4 5 6 7 8'), 'M7 8C5 6 3 4 1 2');
});

test('kết nối của một service không tính lời gọi tới chính nó', () => {
  const edges = [edge('a', 'b'), edge('c', 'a'), edge('a', 'a', 'async')];
  const { outgoing, incoming } = connectionsOf(edges, 'a');
  assert.deepEqual([outgoing.map((e) => e.target), incoming.map((e) => e.source)], [['b'], ['c']]);
});

/** Điểm đầu và điểm cuối của một nét. */
function endsOf(path) {
  const n = path.match(/-?\d+(\.\d+)?/g).map(Number);
  const start = [n[0], n[1]];
  if (path.includes('V')) return [start, [n[0], n[2]]];
  if (path.includes('H')) return [start, [n[2], n[1]]];
  return [start, n.slice(-2)];
}
