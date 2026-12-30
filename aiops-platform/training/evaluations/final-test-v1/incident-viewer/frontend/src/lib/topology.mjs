// Vị trí và nét vẽ của sơ đồ service. Vị trí cố định theo kiến trúc LMS để lần nào mở cũng giống nhau;
// chỉ cạnh engine đo được mới được vẽ.

/** @typedef {{ id: string, x: number, y: number, width: number, height: number }} Box */
/** @typedef {{ source: string, target: string, type: string,
 *   calls: number | null, errors: number | null }} Edge */

const WIDTH = 164;
export const NODE_HEIGHT = 52;
const ROW_1 = 130;
const ROW_2 = 264;
const ROW_3 = 378;
export const VIEW_WIDTH = 1000;

/** @type {Record<string, { x: number, y: number, width?: number }>} */
const SERVICES = {
  // Gần như service nào cũng gọi identity để xác thực, nên nó nằm ngang phía trên.
  identity: { x: 10, y: 8, width: 964 },
  notification: { x: 10, y: ROW_1 },
  gateway: { x: 210, y: ROW_1 },
  course: { x: 410, y: ROW_1 },
  ai: { x: 610, y: ROW_1 },
  'ai-worker': { x: 810, y: ROW_1 },
  'notification-worker': { x: 10, y: ROW_2 },
  scheduler: { x: 210, y: ROW_2 },
  'scheduler-worker': { x: 410, y: ROW_2 },
  media: { x: 610, y: ROW_2 },
  'media-worker': { x: 810, y: ROW_2 },
};

/** Chỗ của hạ tầng (cơ sở dữ liệu, kho file, LLM…), theo service gọi tới nó. Nét của service hàng trên
 * đi xuống theo khe giữa hai cột để không cắt qua ô hàng dưới.
 * @type {Record<string, { x: number, path: string }>} */
const INFRASTRUCTURE = {
  identity: { x: 310, path: 'M392 60V378' },
  notification: { x: 110, path: 'M160 182C192 210 192 240 192 378' },
  gateway: { x: 310, path: 'M360 182C392 210 392 240 392 378' },
  course: { x: 310, path: 'M424 182C392 210 392 240 392 378' },
  ai: { x: 710, path: 'M760 182C792 210 792 240 792 378' },
  'ai-worker': { x: 810, path: 'M974 156C998 156 998 404 974 404' },
  'notification-worker': { x: 10, path: 'M92 316V378' },
  scheduler: { x: 210, path: 'M292 316V378' },
  'scheduler-worker': { x: 410, path: 'M492 316V378' },
  media: { x: 610, path: 'M692 316V378' },
  'media-worker': { x: 810, path: 'M892 316V378' },
};

/** Nét vẽ của cạnh gọi, từ bên gọi tới bên được gọi. @type {Record<string, string>} */
const CALLS = {
  'notification>identity': 'M92 130V60',
  'gateway>identity': 'M292 130V60',
  'course>identity': 'M470 130V60',
  'ai>identity': 'M692 130V60',
  'ai-worker>identity': 'M892 130V60',
  'notification-worker>identity': 'M154 264C186 225 186 150 186 60',
  'media>identity': 'M618 264C586 225 586 150 586 60',
  'gateway>notification': 'M210 156H174',
  'notification>notification-worker': 'M92 182V264',
  'gateway>course': 'M374 156H410',
  'gateway>media': 'M340 182 630 264',
  'course>ai': 'M574 156H610',
  'course>media': 'M530 182 660 264',
  'course>media-worker': 'M560 182 830 264',
  'ai>ai-worker': 'M774 156H810',
  'ai-worker>course': 'M840 130C792 88 592 88 544 130',
  'ai-worker>media': 'M822 182 726 264',
  'media>ai-worker': 'M758 264 854 182',
  'media>media-worker': 'M774 290H810',
};

/** Nét lỗi lan vẽ riêng: đường cong mà chỉ dịch sang bên thì cắt ngang nét gọi.
 * @type {Record<string, string>} */
const SPREADS = {
  'course>ai-worker': 'M562 130C600 100 780 100 822 130',
  'ai-worker>course': 'M822 130C780 100 600 100 562 130',
};

/** Tên là một service, hoặc một phần của service (`identity-token`). @param {string} name */
export function belongsToService(name) {
  return Object.keys(SERVICES).some((id) => name === id || name.startsWith(`${id}-`));
}

/** @param {string} id @returns {Box | null} */
export function serviceBox(id) {
  const place = SERVICES[id];
  if (!place) return null;
  return { id, x: place.x, y: place.y, width: place.width ?? WIDTH, height: NODE_HEIGHT };
}

/** Đảo chiều một nét vẽ để mũi tên lỗi lan đi ngược chiều gọi. Nét chỉ dùng M, V, H, C và một
 * cặp tọa độ cuối viết tắt của L. @param {string} path */
export function reversePath(path) {
  const points = pathPoints(path);
  const [start, ...rest] = points.reverse();
  return `M${start.join(' ')}${rest.length === 3 ? 'C' : 'L'}${rest.map((p) => p.join(' ')).join(' ')}`;
}

/** @param {string} path @returns {[number, number][]} */
function pathPoints(path) {
  const numbers = (path.match(/-?\d+(\.\d+)?/g) ?? []).map(Number);
  const [x, y, ...rest] = numbers;
  if (path.includes('V')) return [[x, y], [x, rest[0]]]; // prettier-ignore
  if (path.includes('H')) return [[x, y], [rest[0], y]]; // prettier-ignore
  /** @type {[number, number][]} */
  const points = [[x, y]];
  for (let i = 0; i < rest.length; i += 2) points.push([rest[i], rest[i + 1]]);
  return points;
}

/** Nét thẳng nối hai ô, cho cặp service chưa có nét vẽ riêng. @param {Box} from @param {Box} to */
function straight(from, to) {
  const down = to.y > from.y;
  const x = (/** @type {Box} */ box) => box.x + box.width / 2;
  if (from.y === to.y) return `M${x(from)} ${from.y}C${x(from)} ${from.y - 50} ${x(to)} ${to.y - 50} ${x(to)} ${to.y}`; // prettier-ignore
  return `M${x(from)} ${from.y + (down ? from.height : 0)}L${x(to)} ${to.y + (down ? 0 : to.height)}`;
}

/** Loại lời gọi của một cặp service, để chọn nét. Một cặp có thể vừa gọi thẳng vừa xác thực.
 * @param {Set<string>} types */
export function styleOf(types) {
  if (types.has('sync')) return 'sync';
  return types.has('async') ? 'async' : types.has('auth') ? 'auth' : 'sync';
}

/** Mọi thứ cần vẽ: ô service, hạ tầng bị nghi, cạnh gọi và các chặng lỗi lan.
 * @param {{ nodes: { id: string, kind: string }[], edges: Edge[] }} graph
 * @param {{ component: string | null, propagation_path: string[] } | null} top1 */
export function layout(graph, top1) {
  /** @type {Map<string, Box>} */
  const boxes = new Map();
  /** @type {string[]} */
  const unplaced = [];
  for (const node of graph.nodes) {
    if (node.kind !== 'service') continue;
    const box = serviceBox(node.id);
    if (box) boxes.set(node.id, box);
    else unplaced.push(node.id);
  }

  /** @type {Map<string, { source: string, target: string, types: Set<string>, path: string }>} */
  const calls = new Map();
  for (const { source, target, type } of graph.edges) {
    const [from, to] = [boxes.get(source), boxes.get(target)];
    if (!from || !to || source === target) continue;
    const key = `${source}>${target}`;
    const call = calls.get(key) ?? {
      source,
      target,
      types: new Set(),
      path: CALLS[key] ?? straight(from, to),
    };
    call.types.add(type);
    calls.set(key, call);
  }

  const infrastructure = infrastructureOf(graph, top1?.component ?? null, boxes);
  const spread = (top1?.propagation_path ?? []).slice(1).flatMap((target, index) => {
    const source = /** @type {string[]} */ (top1?.propagation_path)[index];
    const [from, to] = [boxes.get(source), boxes.get(target)];
    if (!from || !to) return [];
    const own = SPREADS[`${source}>${target}`];
    if (own) return [{ source, target, path: own, shift: [0, 0] }];
    const back = calls.get(`${target}>${source}`);
    const along = calls.get(`${source}>${target}`);
    // Hai service gọi nhau theo cả hai chiều: engine ưu tiên lời gọi trực tiếp hoặc xác thực (lỗi lan
    // ngược chiều gọi) hơn hàng đợi, vì loại cạnh đó có hệ số cao hơn.
    const direct = back && (back.types.has('sync') || back.types.has('auth'));
    const path = back && (direct || !along) ? reversePath(back.path) : along?.path ?? straight(from, to); // prettier-ignore
    // Vẽ lệch khỏi nét gọi để thấy cả hai: nét ngang lệch xuống, nét khác lệch sang phải.
    const flat = from.y === to.y && !path.includes('C');
    return [{ source, target, path, shift: flat ? [0, 14] : [14, 0] }];
  });

  return {
    boxes: [...boxes.values()],
    calls: [...calls.values()].map(({ types, ...call }) => ({ ...call, style: styleOf(types) })),
    infrastructure,
    spread,
    unplaced,
    height: infrastructure ? ROW_3 + NODE_HEIGHT + 8 : ROW_2 + NODE_HEIGHT + 8,
  };
}

/** Chỉ thêm hạ tầng khi nó là thành phần bị nghi của nghi ngờ số 1.
 * @param {{ nodes: { id: string, kind: string }[], edges: Edge[] }} graph
 * @param {string | null} component @param {Map<string, Box>} boxes */
function infrastructureOf(graph, component, boxes) {
  const node = graph.nodes.find((item) => item.id === component && item.kind !== 'service');
  if (!node) return null;
  const callers = [
    ...new Set(graph.edges.filter((edge) => edge.target === node.id).map((edge) => edge.source)),
  ].filter((id) => boxes.has(id) && INFRASTRUCTURE[id]);
  // Tên hạ tầng bắt đầu bằng service sở hữu (`media-minio`): đặt nó cạnh service đó nếu có gọi.
  callers.sort((a, b) => Number(node.id.startsWith(`${b}-`)) - Number(node.id.startsWith(`${a}-`)));
  if (callers.length === 0) return null;
  const { x, path } = INFRASTRUCTURE[callers[0]];
  /** @type {Box} */
  const box = { id: node.id, x, y: ROW_3, width: WIDTH, height: NODE_HEIGHT };
  const others = callers
    .slice(1)
    .map((id) => ({ source: id, path: straight(/** @type {Box} */ (boxes.get(id)), box) }));
  return { box, calls: [{ source: callers[0], path }, ...others] };
}

/** Các lời gọi của một service, để đọc bằng chữ thay cho nhìn hình.
 * @param {Edge[]} edges @param {string} service */
export function connectionsOf(edges, service) {
  const own = edges.filter((edge) => edge.source !== edge.target);
  return {
    outgoing: own.filter((edge) => edge.source === service),
    incoming: own.filter((edge) => edge.target === service),
  };
}
