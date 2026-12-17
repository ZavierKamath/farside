// Build-time test data. Only the inputs and grading values are bundled.
const assert = require('node:assert/strict');
const { start, end, greedy } = require('./takes.cjs');
const { valid, flight, arrivals, steerPath } = require('./judge.js');
let seed = 8318;
const rand = (n) => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) >>> 1) % n;
const range = (n, f = (i) => i) => Array.from({ length: n }, (_, i) => f(i));
function shuffled(a) {
  a = a.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = rand(i + 1);
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
const tests = range(9, () => []);
const add = (i, args, expected) => tests[i].push({ args, expected });
const evaluate = (code, args) => Function('return (' + code + ')')()(...structuredClone(args));
function brightness(ns) {
  const groups = [...new Set(ns)]
    .sort((a, b) => a - b)
    .map((x) => ns.filter((n) => n >= x && n <= x + 2));
  const g = groups.sort((a, b) => b.length - a.length)[0];
  add(0, [ns], Math.round(g.reduce((a, b) => a + b) / g.length));
}
brightness([12, 11, 240, 13, 12, 90, 14]);
brightness([9, 10, 10, 30, 30, 30]);
brightness([42]);
for (let i = 0; i < 19; i++) brightness(range(5 + rand(94), () => rand(30) + rand(8)));
add(
  1,
  [
    [17, 35, 62, 91, 70, 48],
    [42, 74, 29, 56, 85, 11],
  ],
  6,
);
for (let i = 0; i < 19; i++) {
  const ns = [...new Set(range(10 + i, () => rand(500)))],
    d = rand(36) - 19;
  const base = ns.slice(1),
    shot = ns.slice(0, -1).map((x) => x - d);
  if (shot.filter((x) => base.includes(x + d)).length > 6) add(1, [shuffled(base), shuffled(shot)], d);
}
function tracks(x, d, n, missing) {
  const frames = range(n, (k) =>
    [17, ...shuffled([91, rand(90) + 4, ...(k === missing ? [] : [x + k * d])])].filter(
      (v, i, a) => a.indexOf(v) === i,
    ),
  );
  const ways = [];
  for (let dx = -40; dx <= 40; dx++)
    if (dx)
      for (let a = -20; a <= 140; a++) {
        if (frames.filter((f, i) => f.includes(a + i * dx)).length >= n - 1) ways.push([a, dx]);
      }
  if (ways.length === 1) add(2, [frames], [x, d]);
}
tracks(28, 6, 9, 4);
for (let i = 0; i < 18; i++)
  tracks(i % 2 ? 80 : 20, (i % 2 ? -1 : 1) * (1 + rand(5)), 7 + rand(5), i % 9);
add(
  3,
  [
    1,
    [
      [0, 0, 0],
      [1, 0, -1],
      [0, 1, -1],
      [0, -1, 0],
      [1, 0, 0],
      [0, 0, -1],
      [1, 1, 0],
    ],
    [null, 1, 0, null, 1, null, 2],
  ],
  true,
);
for (let i = 0; i < 20; i++) {
  let h = rand(3);
  const start = h,
    wind = [],
    gates = [];
  for (let k = 0; k < 6 + i; k++) {
    let w = range(3, () => rand(3) - 1);
    const moves = [h - 1, h, h + 1].filter((m) => m >= 0 && m <= 2 && m + w[m] >= 0 && m + w[m] <= 2);
    if (!moves.length) {
      w = [0, 0, 0];
      moves.push(h);
    }
    const m = moves[rand(moves.length)];
    h = m + w[m];
    wind.push(w);
    gates.push(rand(3) ? h : null);
  }
  add(3, [start, wind, gates], true);
}
function exposure(points) {
  const spans = [];
  for (let i = 1; i < points.length; i++) {
    const [t, x] = points[i - 1],
      [u, y] = points[i];
    const cuts = [t, u];
    if (y !== x)
      for (const limit of [-2, 2]) {
        const p = t + ((u - t) * (limit - x)) / (y - x);
        if (p > t && p < u) cuts.push(p);
      }
    cuts.sort((a, b) => a - b);
    for (let k = 1; k < cuts.length; k++) {
      const a = cuts[k - 1],
        b = cuts[k],
        mid = x + ((y - x) * ((a + b) / 2 - t)) / (u - t);
      if (Math.abs(mid) > 2) continue;
      if (spans.at(-1)?.[1] === a) spans.at(-1)[1] = b;
      else spans.push([a, b]);
    }
  }
  if (spans.length)
    add(
      4,
      [points],
      spans.reduce((p, q) => (p[1] - p[0] + 1e-9 >= q[1] - q[0] ? p : q)),
    );
}
exposure([
  [0, 5],
  [1, 0],
  [2, 4],
  [3, 6],
  [4, 1],
  [6, -1],
  [7, -5],
  [8, 4],
]);
exposure([
  [0, -7],
  [1, 4],
]);
exposure([
  [0, -2],
  [4, 2],
  [6, 2],
  [10, 2],
]);
exposure([
  [0, 0],
  [2, 4],
  [4, 0],
]);
for (let i = 0; i < 16; i++) exposure(range(6 + i, (k) => [k * 5 + rand(4), rand(18) - 9]));
// Iterative cost frontier, separate from the walk-through's recursive solver.
function survey(start, goal, sky, budget) {
  let frontier = new Map([[start + ':0:0', 0]]);
  for (const col of sky) {
    const next = new Map();
    for (const [key, points] of frontier) {
      const [lane, last, spent] = key.split(':').map(Number);
      col.forEach((cell, h) => {
        const shift = Math.abs(lane - h);
        if (!cell || shift + last > 1) return;
        const total = spent + cell[0] + shift,
          k = [h, shift, total].join(':');
        if (total <= budget) next.set(k, Math.max(next.get(k) ?? -1, points + cell[1]));
      });
    }
    frontier = next;
  }
  const high = Math.max(...[...frontier].filter(([k]) => k[0] === String(goal)).map((e) => e[1]));
  if (high >= 0) add(5, [start, goal, sky, budget], high);
}
survey(
  1,
  2,
  [
    [
      [2, 8],
      [1, 1],
      [1, 4],
    ],
    [
      [2, 4],
      [1, 3],
      [3, 2],
    ],
    [null, [1, 7], [1, 1]],
    [[1, 4], [2, 9], null],
    [
      [2, 5],
      [1, 1],
      [3, 6],
    ],
    [[2, 9], null, [1, 3]],
    [
      [1, 5],
      [1, 0],
      [2, 9],
    ],
  ],
  14,
);
for (let i = 1; i < 64 && tests[5].length < 21; i++) {
  const n = 5 + i;
  survey(
    rand(3),
    rand(3),
    range(n, () => range(3, () => (rand(10) ? [rand(4) + 1, rand(16)] : null))),
    Math.floor(n * 2.6),
  );
}
function strips(first, n) {
  const bytes = range(n, () => range(3, () => rand(256))),
    packets = [];
  bytes.forEach((arr, i) => {
    const sum = arr.reduce((a, b) => a + b) % 256,
      id = (first + i) % 256;
    packets.push({ id, bytes: arr, sum });
    if (i % 3 === 0) packets.push({ id, bytes: arr, sum });
    if (i % 4 === 0) packets.push({ id, bytes: arr.map((v) => v ^ 1), sum });
  });
  add(6, [first, shuffled(packets)], bytes.flat());
}
strips(251, 12);
strips(0, 1);
strips(250, 256);
for (let i = 0; i < 13; i++) strips(rand(256), 6 + rand(23));
function parity(n, gaps) {
  const data = range(n, () => rand(256)),
    ids = shuffled(range(n)),
    unknown = ids.slice(0, gaps);
  const rows = unknown.map((i) => new Set([i]));
  // Start with an identity and combine rows, preserving rank.
  for (let j = 0; j < gaps * 6; j++) {
    const a = rand(gaps),
      b = (a + 1 + rand(gaps - 1)) % gaps;
    for (const k of rows[a]) if (!rows[b].delete(k)) rows[b].add(k);
  }
  for (const row of rows)
    if (row.size === 1) {
      const other = rows.find((s) => s.size > 2 || (s.size === 2 && !s.has([...row][0])));
      if (other) for (const k of other) if (!row.delete(k)) row.add(k);
    }
  const checks = rows.map((s) => {
    const keys = shuffled([...s, ids[gaps + rand(n - gaps)]]);
    return [keys, keys.reduce((a, k) => a ^ data[k], 0)];
  });
  add(7, [data.map((x, i) => (unknown.includes(i) ? null : x)), shuffled(checks)], data);
}
parity(16, 7);
for (let i = 0; i < 14; i++) parity(9 + i * 5, 4 + i * 3);
function relay(links) {
  // Earliest arrival by (visited set, endpoint). Disjoint visited sets can be
  // paired without keeping every permutation of the same trip.
  const todo = [[7, 0, 0]],
    seen = new Map(),
    finish = [];
  while (todo.length) {
    const [at, t, mask] = todo.pop(),
      key = mask * 32 + at;
    if (seen.has(key) && seen.get(key) <= t) continue;
    seen.set(key, t);
    if (!at) {
      finish.push([mask, t]);
      continue;
    }
    for (const [a, b, open, close, delay] of links)
      if (at === a && t <= close && b !== 7 && !(mask & (1 << b)))
        todo.push([b, Math.max(t, open) + delay, b ? mask | (1 << b) : mask]);
  }
  let best = Infinity;
  for (const [a, x] of finish)
    for (const [b, y] of finish) if (!(a & b)) best = Math.min(best, Math.max(x, y));
  assert(Number.isFinite(best));
  add(8, [links], best);
}
relay([
  [7, 5, 0, 9, 1],
  [5, 3, 0, 9, 1],
  [3, 2, 1, 9, 1],
  [2, 0, 3, 13, 2],
  [5, 1, 5, 8, 2],
  [1, 0, 7, 15, 1],
  [7, 6, 0, 5, 3],
  [6, 3, 4, 7, 2],
  [6, 4, 0, 8, 4],
  [4, 2, 0, 5, 2],
  [3, 1, 0, 12, 6],
  [4, 3, 0, 5, 1],
]);
// A three-tick path occupies both sails needed for the best five-tick pair.
// Pairing that path with its fastest backup instead takes nine ticks.
relay([
  [7, 1, 0, 0, 1],
  [1, 2, 1, 1, 1],
  [2, 0, 0, 8, 1],
  [1, 0, 0, 5, 4],
  [7, 2, 0, 0, 4],
  [7, 3, 0, 0, 1],
  [3, 0, 0, 5, 8],
]);
assert(!valid(8, tests[8][1], evaluate(greedy, tests[8][1].args)));
for (let i = 0; i < 16; i++) {
  const n = Math.min(18, 8 + i),
    edges = [
      [7, 1, 0, 5, 1 + rand(4)],
      [1, 0, 6 + rand(5), 17, 1 + rand(6)],
      [7, 2, 1, 5, 1 + rand(6)],
      [2, 0, 4 + rand(7), 19, 1 + rand(8)],
    ];
  for (let a = 1; a < n; a++)
    for (let b = 0; b < n; b++) {
      if (
        a === b ||
        b === 7 ||
        (a === 7 && !b) ||
        edges.some(([v, w]) => a === v && b === w) ||
        rand(6) > 0
      )
        continue;
      const lo = rand(8);
      edges.push([a, b, lo, lo + rand(12), rand(5) + 1]);
    }
  relay(shuffled(edges));
}
// Dense, cyclic schedules. Enumerating every simple path is infeasible.
// The two exit windows give a lower bound; both can be hit directly.
for (const last of [8, 15]) {
  const ids = range(18).filter((i) => i !== 0 && i !== 7),
    links = [];
  for (const a of ids) {
    links.push([7, a, 0, 1, 1 + rand(4)]);
    for (const b of ids) if (b !== a) links.push([a, b, 0, 32, 1 + rand(6)]);
  }
  links.push([11, 0, last - 1, last + 2, 2], [16, 0, last, last, 2]);
  add(8, [shuffled(links)], last + 2);
}
const pack = tests.map((cases, i) => ({
  cases,
  start: start[i],
  name: start[i].split(' ')[1].split('(')[0],
}));
for (const [i, { name, cases }] of pack.entries()) {
  const result = evaluate(end[i], cases[0].args);
  if (process.argv.includes('--test'))
    console.log(name, cases.length, 'cases:', result, 'starter:', evaluate(start[i], cases[0].args));
  assert(!valid(i, cases[0], evaluate(start[i], cases[0].args)), name + ' starter passes');
  assert(cases.length >= 12);
  for (const test of cases)
    assert(valid(i, test, evaluate(end[i], test.args)), name + JSON.stringify(test));
}
if (!process.argv.includes('--test')) process.stdout.write(JSON.stringify(pack));
