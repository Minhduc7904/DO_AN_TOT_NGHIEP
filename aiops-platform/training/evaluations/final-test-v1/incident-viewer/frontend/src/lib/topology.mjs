// Vị trí và nét vẽ của sơ đồ service. Vị trí cố định theo kiến trúc LMS để lần nào mở cũng giống nhau;
// chỉ cạnh engine đo được mới được vẽ.

/** @typedef {{ id: string, x: number, y: number, width: number, height: number }} Box */
/** @typedef {{ source: string, target: string, type: string,
 *   calls: number | null, errors: number | null }} Edge */

const WIDTH = 164;
export const NODE_HEIGHT = 52;
const ROW_1 = 150;
const ROW_2 = 300;
const ROW_3 = 430;
export const VIEW_WIDTH = 1220;

/** @type {Record<string, { x: number, y: number, width?: number }>} */
const SERVICES = {
  // Gần như service nào cũng gọi identity để xác thực, nên nó nằm ngang phía trên.
  identity: { x: 10, y: 8, width: 1184 },
  'notification-worker': { x: 10, y: ROW_1 },
  notification: { x: 214, y: ROW_1 },
  gateway: { x: 418, y: ROW_1 },
  course: { x: 622, y: ROW_1 },
  ai: { x: 826, y: ROW_1 },
  'ai-worker': { x: 1030, y: ROW_1 },
  scheduler: { x: 10, y: ROW_2 },
  'scheduler-worker': { x: 214, y: ROW_2 },
  media: { x: 724, y: ROW_2 },
  'media-worker': { x: 1030, y: ROW_2 },
};

/** Chỗ của hạ tầng (cơ sở dữ liệu, kho file, LLM…), theo service gọi tới nó.
 * @type {Record<string, { x: number, path: string }>} */
const INFRASTRUCTURE = {
  identity: { x: 520, path: 'M602 60V430' },
  'notification-worker': { x: 112, path: 'M168 202C194 260 194 370 194 430' },
  notification: { x: 112, path: 'M220 202C194 260 194 370 194 430' },
  gateway: { x: 418, path: 'M470 202V430' },
  course: { x: 622, path: 'M660 202V430' },
  ai: { x: 878, path: 'M960 202V430' },
  'ai-worker': { x: 1030, path: 'M1194 176C1218 176 1218 456 1194 456' },
  scheduler: { x: 10, path: 'M92 352V430' },
  'scheduler-worker': { x: 214, path: 'M296 352V430' },
  media: { x: 724, path: 'M806 352V430' },
  'media-worker': { x: 1030, path: 'M1112 352V430' },
};

/** Nét vẽ của cạnh gọi, từ bên gọi tới bên được gọi. @type {Record<string, string>} */
const CALLS = {
  'notification-worker>identity': 'M92 150V60',
  'notification>identity': 'M296 150V60',
  'gateway>identity': 'M494 150V60',
  'course>identity': 'M680 150V60',
  'ai>identity': 'M908 150V60',
  'ai-worker>identity': 'M1130 150V60',
  'media>identity': 'M806 300V60',
  'gateway>notification': 'M418 176H378',
  'notification>notification-worker': 'M214 176H174',
  'gateway>course': 'M582 176H622',
  'gateway>media': 'M530 202 744 300',
  'course>ai': 'M786 176H826',
  'course>media': 'M700 202 778 300',
  'course>media-worker': 'M762 202 1062 300',
  'ai>ai-worker': 'M990 176H1030',
  'ai-worker>course': 'M1062 150C1000 96 812 96 750 150',
  'ai-worker>media': 'M1042 202 850 300',
  'media>ai-worker': 'M880 300 1072 202',
  'media>media-worker': 'M888 326H1030',
};

/** Nét lỗi lan vẽ riêng: đường cong mà chỉ dịch sang bên thì cắt ngang nét gọi.
 * @type {Record<string, string>} */
const SPREADS = {
  'course>ai-worker': 'M774 150C832 112 980 112 1038 150',
  'ai-worker>course': 'M1038 150C980 112 832 112 774 150',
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
function styleOf(types) {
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
