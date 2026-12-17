const TAU = Math.PI * 2,
  { sin, cos, min, max, abs } = Math;
const sat = (x) => min(1, max(0, x));
const smooth = (x) => sat(x) ** 2 * (3 - 2 * sat(x));
const blend = (a, b, u) => a + (b - a) * u;
const frac = (x) => x - Math.floor(x);
const seed = (n) => frac(sin(n * 215.71 + 82) * 29148.17);
const art = {};
const white = '#fff6d9',
  yellow = '#ffce6b',
  pink = '#ff8862',
  aqua = '#93efea';
function stroke(c, pts, col, w = 2) {
  c.beginPath();
  for (const p of pts) c.lineTo(...p);
  c.strokeStyle = col;
  c.lineWidth = w;
  c.stroke();
}
function disc(c, x, y, r, color) {
  c.beginPath();
  c.arc(x, y, r, 0, TAU);
  c.fillStyle = color;
  c.fill();
}
function glow(c, x, y, r, color) {
  const g = c.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, color);
  g.addColorStop(0.25, color + '55');
  g.addColorStop(1, color + '00');
  c.fillStyle = g;
  c.fillRect(x - r, y - r, r * 2, r * 2);
}
function ink(c, x, y, text, color = white, size = 24) {
  c.save();
  c.font = `${size}px Code`;
  c.fillStyle = color;
  c.textAlign = 'center';
  c.shadowBlur = 6;
  c.shadowColor = '#060614';
  c.lineWidth = 6;
  c.strokeStyle = '#0b081bb0';
  c.lineJoin = 'round';
  c.strokeText(text, x, y);
  c.fillText(text, x, y);
  c.restore();
}
function light(c, x, y, r, color) {
  glow(c, x, y, r * 5, color);
  disc(c, x, y, r, white);
  stroke(
    c,
    [
      [x - r * 3, y],
      [x + r * 3, y],
    ],
    white,
    1.2,
  );
  stroke(
    c,
    [
      [x, y - r * 4],
      [x, y + r * 4],
    ],
    white,
    1.2,
  );
}
function pencil(c, x, y, r, p, color = yellow) {
  if (p <= 0) return;
  const pts = [];
  for (let k = 0; k <= 180 * min(1, p); k++) {
    const a = k * 0.039 - 0.65,
      rad = r + 1.4 * sin(3.2 * a) + sin(7 * a) + seed(k) * 2;
    pts.push([x + rad * cos(a), y + rad * 0.92 * sin(a)]);
  }
  stroke(c, pts, color, 2.8);
}
function observatory(c, t, stage, age, result, wide) {
  const a = stage === 2 ? result.answer : Number.isFinite(result.answer) ? result.answer : 0,
    ok = result.pass,
    lock = ok ? smooth(age * 0.62) : 0;
  c.save();
  c.translate(-45, 530);
  c.rotate(sin(t * 0.12) * 0.026);
  c.scale(1.05, 1.05);
  c.translate(45, -530);
  c.drawImage(art['moon-flare'], 0, 0, 1200, 960);
  c.globalCompositeOperation = 'lighter';
  // Follow the magnetic arches back down to the limb.
  for (const [az, h, w] of [
    [-1.1, 105, 0.1],
    [-0.52, 155, 0.19],
    [0.22, 96, 0.15],
    [0.68, 162, 0.2],
    [-0.05, 47, 0.13],
  ]) {
    for (let k = 0; k < 95; k++) {
      const f = frac(t * (0.1 + seed(k) * 0.12) + seed(k + 123));
      const len = 0.01 + seed(k + 12) * 0.14;
      const pts = [];
      for (let i = 0; i < 9; i++) {
        const u = f + (i * len) / 8;
        const p = sin(u * Math.PI),
          z = seed(k * 3.1 + 13),
          r = 444 + h * (0.29 + 0.8 * z) * p ** 2;
        const th = az + w * cos(u * Math.PI) * (0.41 + 0.66 * z) + 0.045 * sin(u * 8 + k) + 0.046 * p;
        pts.push([r * cos(th) - 45, r * sin(th) + 530]);
      }
      c.globalAlpha = 0.13 + 0.32 * sin(f * Math.PI) ** 2;
      stroke(c, pts, k % 3 ? '#ff7431' : '#ffb152', k % 7 ? 1 : 2);
    }
  }
  for (let k = 0; k < 170; k++) {
    const f = frac(t * (0.075 + seed(k + 149) * 0.24) + seed(k)),
      ang = seed(k + 512) * 2.5 - 1.25,
      r = 450 + f * 435;
    const x = r * cos(ang) - 45,
      y = r * sin(ang) + 530;
    c.globalAlpha = (1 - f) ** 2;
    stroke(
      c,
      [
        [x, y],
        [x + cos(ang) * f * 60, y + sin(ang) * f * 60],
      ],
      '#ff995f',
      1.45,
    );
  }
  c.globalAlpha = 0.41 + 0.12 * sin(t * 3.4);
  glow(c, 395, 459 + sin(t * 0.69) * 135, 165, '#ff712c');
  c.restore();
  c.save();
  // On the second plate the ghost exposure moves by the actual shift returned.
  const slide = stage === 1 ? Math.min(230, Math.max(-230, (Number(a) || 0) * 4 - 24)) : 0;
  const trail = stage === 2 ? 1 : stage === 1 ? 0.42 : 0;
  for (let k = 0; k < 181; k++) {
    const x = 540 + seed(k) * 793,
      y = seed(223 + k) * 748;
    const r = 0.5 + seed(13 + k) ** 3 * 2.34;
    c.globalAlpha = 0.5 + 0.46 * sin(0.64 * t + 23 * k) ** 2;
    if (trail > 0)
      for (let j = 1; j <= 10 * trail; j++) {
        c.globalAlpha = 0.46 * (1 - j / 13);
        disc(c, x - j * 10, y + 3 * j, r * 0.67, white);
      }
    c.globalAlpha = 0.7 + 0.24 * cos(k + t * 1.5);
    disc(c, x, y, r, white);
    if (stage === 1) {
      c.globalAlpha = 0.74;
      disc(c, x + slide, y, r, '#9ccfff');
    }
  }
  c.globalAlpha = 1;
  if (stage === 0 && !wide) {
    const err = min(1, abs((Number(a) || 0) - 12) / 42);
    for (let i = 0; i < 19; i++) {
      const x = 620 + seed(i + 300) * 535,
        y = 85 + seed(i + 98) * 554;
      const p = sin(t * 1.82 + i * 5.41) ** 8 * err;
      if (p > 0.01) {
        c.globalAlpha = p;
        light(c, x, y, 4 + p * 6, '#ff9c60');
      }
    }
    c.globalAlpha = 1;
    const ns = pack[0].cases[0].args[0],
      line = Number(a) || 0;
    // Raw brightness on a log scale and the current estimate, on the dark mask.
    for (let i = 0; i < ns.length; i++) {
      const x = 54 + i * 38,
        y = 619 - 64 * Math.log(ns[i]);
      c.globalAlpha = 0.65 + 0.35 * cos(t * 3 - i);
      stroke(
        c,
        [
          [x, 591],
          [x, y],
        ],
        ns[i] > 15 ? pink : white,
        5,
      );
      c.globalAlpha = 1;
      ink(c, x, y - 14, String(ns[i]), white, 19);
    }
    const y = 619 - 64 * Math.log(max(2, min(350, line)));
    stroke(
      c,
      [
        [29, y],
        [321, y],
      ],
      ok ? aqua : yellow,
      2.4,
    );
  }
  const phase = frac(age / 5.6),
    i = phase * 8;
  let x = 858,
    y = 393;
  if (stage === 2) {
    const [start, step] = Array.isArray(a) && a.length === 2 && a.every(Number.isFinite) ? a : [0, 0];
    const px = (h) => 577 + h * 6.51;
    const spot = (n) => [px(28 + n * 6), 465 - n * 12];
    for (let k = 0; k <= Math.floor(i); k++) {
      if (k === 4) continue;
      const [xx, yy] = spot(k);
      disc(c, xx, yy, 4, white);
      glow(c, xx, yy, 21, '#ffdb80');
    }
    if (ok) {
      c.save();
      c.setLineDash([6, 9]);
      stroke(c, [spot(0), spot(i)], yellow, 2);
      c.restore();
    }
    x = px(28 + i * 6);
    y = 465 - i * 12;
    light(c, px(17), 487, 4, '#ffeed0');
    const target = Number(start) + i * Number(step);
    if (Number.isFinite(target))
      pencil(c, px(target), step ? 465 - 12 * i : 487, 49, smooth(age * 1.2), ok ? yellow : pink);
  } else if (!wide) {
    pencil(c, x, y, 56, ok ? lock : 0);
    if (stage === 1) {
      for (const [xx, yy] of [
        [671, 160],
        [741, 564],
        [1045, 206],
        [957, 634],
        [818, 227],
      ]) {
        light(c, xx, yy, 4, '#ffe689');
        light(c, xx + slide, yy, 4, '#a5cfff');
        if (slide)
          stroke(
            c,
            [
              [xx, yy],
              [xx + slide, yy],
            ],
            '#e6cc897d',
            2,
          );
      }
    }
  }
  light(c, x, y, (wide ? 7 : 3) + 2 * sin(t * 2.4) ** 2 + lock * 3, '#fff3ca');
  c.restore();
  c.drawImage(art['moon-ridge'], 0, 520, 1200, 440);
  for (const [k, x, y] of [
    [0, 349, 789],
    [1, 764, 838],
    [2, 190, 735],
    [3, 501, 827],
    [4, 1084, 798],
  ]) {
    c.globalAlpha = 0.71 + 0.29 * cos(t * 4 + k * 12);
    glow(c, x, y, 34, '#ff7726');
  }
  c.globalAlpha = 1;
  if (stage === 2 && ok) {
    const reveal = smooth((age - 3) / 2.8),
      r = reveal * 234;
    if (r) {
      c.save();
      c.globalAlpha = reveal;
      glow(c, 887, 359, r * 1.41, '#ff8536');
      c.drawImage(art['moon-puddle'], 887 - r, 359 - r, r * 2, r * 2);
      c.restore();
    }
  }
}
const xy = (i, lane) => ({ x: 110 + 140 * i, y: 180 + 240 * lane });
function balloon(c, t, stage, age, result, wide) {
  const a = result.answer,
    ok = result.pass,
    args = pack[3 + stage].cases[0].args;
  const blocked = [],
    gates = [];
  let path,
    turns = [],
    goal = 2;
  if (stage === 0) {
    ({ path, turns } = steerPath(args, a));
    args[2].forEach((h, i) => {
      if (h !== null) gates.push(xy(i + 1, h));
    });
  } else if (stage === 2) {
    ({ path } = flight(args, a));
    args[2].forEach((col, i) =>
      col.forEach((cell, h) => {
        if (!cell) blocked.push(xy(i + 1, h));
      }),
    );
  } else path = [1, 1.07, 1.21, 1.26, 1.42, 1.51, 1.75, 2];
  const end = path.length - 1,
    cycle = end * 0.83 + 1.45;
  const u = ok ? min(age / 0.83, end) : min(end, (age % cycle) / 0.83),
    leg = Math.floor(u);
  function position(q) {
    const k = Math.floor(q),
      v = q - k,
      z = path[k];
    const h = turns.length
      ? blend(blend(z, turns[k] ?? z, smooth(v * 2)), path[k + 1] ?? z, smooth(v * 2 - 1))
      : blend(z, path[k + 1] ?? z, smooth(v));
    return xy(q, h);
  }
  const trail = [];
  for (let q = 0; q < u; q += 0.035) trail.push(position(q));
  const pos = position(u);
  trail.push(pos);
  const landed = u >= end,
    success = landed && ok;
  const flash = success && stage === 2 ? Math.exp(-(((age - end * 0.83) * 5) ** 2)) : 0;
  drawWinds(
    c,
    t,
    { ...pos, stage, path: trail, goal: xy(7, goal), blocked, success, hit: !ok && landed, flash },
    art,
  );
  if (wide) return;
  for (const p of gates.slice(0, -1)) {
    const pass = pos.x >= p.x && path[Math.round((p.x - 110) / 140)] === (p.y - 180) / 240;
    c.save();
    c.setLineDash([5, 6]);
    c.lineWidth = 3;
    c.strokeStyle = pass ? aqua : white;
    c.beginPath();
    c.ellipse(p.x, p.y, 23, 61, 0, 0, TAU);
    c.stroke();
    c.restore();
  }
  if (stage === 1) {
    // The shutter is open only inside the returned interval. The two lines are
    // the actual readings and the limits of a steady exposure.
    const X = (t) => 73 + 131 * t,
      Y = (x) => 830 - 13 * x,
      points = args[0].map(([t, x]) => [X(t), Y(x)]);
    const ts = Array.isArray(a) && a.length === 2 && a.every(Number.isFinite) ? a : [0, 0];
    const start = max(0, min(8, +ts[0] || 0)),
      stop = max(0, min(8, +ts[1] || 0));
    c.fillStyle = '#0d062177';
    c.fillRect(X(0), 744, 1048, 172);
    c.fillStyle = ok ? '#75ffe769' : '#ff975369';
    c.fillRect(X(start), 744, X(stop) - X(start), 172);
    for (const offset of [-2, 2])
      stroke(
        c,
        [
          [X(0), Y(offset)],
          [X(8), Y(offset)],
        ],
        yellow,
        2,
      );
    stroke(c, points, white, 3);
    for (const [x, y] of points) disc(c, x, y, 5, white);
    const at = 8 * frac(age / 5.81);
    stroke(
      c,
      [
        [X(at), 744],
        [X(at), 916],
      ],
      white,
      2,
    );
    for (let k = 0; k <= 8; k++) ink(c, X(k), 943, k, white, 20);
  }
}
const nodes = [
  [157, 518],
  [370, 233],
  [375, 687],
  [577, 426],
  [676, 792],
  [824, 195],
  [870, 580],
  [1062, 423],
].map(([x, y]) => ({ x, y }));
const edges = pack[8].cases[0].args[0].map((row) => row.slice(0, 2));
function sails(c, t, stage, age, result, wide) {
  const ok = result.pass,
    a = result.answer;
  const paths =
    stage === 2 &&
    Array.isArray(a) &&
    a.length === 2 &&
    a.every(
      (p) =>
        Array.isArray(p) &&
        p.length <= 8 &&
        p.every((i) => Number.isInteger(i) && nodes[i]) &&
        p.slice(1).every((v, j) => edges.some(([x, y]) => x === p[j] && y === v)),
    )
      ? a
      : [
          [7, 5, 1, 0],
          [7, 6, 4, 2, 0],
        ];
  const signals = [];
  for (const [j, path] of paths.entries()) {
    for (let k = 0; k < 3; k++) {
      let u = (age * 0.89 + 0.15 * j + (k * (path.length + 0.4)) / 3) % (path.length + 0.4);
      if (k > 0 && age < 1 && ok) continue;
      const i = Math.floor(u);
      if (i + 1 < path.length)
        signals.push({
          from: path[i],
          to: path[i + 1],
          u: frac(u),
          lost: !ok && (stage === 2 ? path[i] === 3 : i === 1),
        });
    }
  }
  const flash = ok ? Math.exp(-(((age - 4.23) * 3) ** 2)) : 0;
  drawFleet(
    c,
    t,
    {
      stage,
      nodes,
      edges,
      signals,
      route: stage === 2 ? paths : [],
      hit: !ok,
      success: ok && age > 3.4,
      flash,
    },
    art,
  );
  if (wide) return;
  if (stage === 2) {
    nodes.forEach(({ x, y }, i) =>
      ink(
        c,
        x + (i === 7 ? 52 : i === 0 ? 20 : 74),
        y + (i === 7 ? 20 : i === 0 ? -42 : -35),
        i,
        white,
        28,
      ),
    );
  } else {
    // Preview the incoming image. Wrong order is displayed as actual misplaced
    // strips, and missing bytes punch gaps in the second pass.
    const n = stage ? 16 : 12,
      expected = pack[6 + stage].cases[0].expected;
    c.save();
    c.translate(50, 745);
    c.rotate(-0.055);
    c.fillStyle = '#f6db9f';
    c.fillRect(-6, -6, 332, 192);
    c.fillStyle = '#110d24';
    c.fillRect(0, 0, 320, 180);
    for (let i = 0; i < n; i++) {
      let j = stage
        ? a?.[i] === expected[i]
          ? i
          : -1
        : expected.findIndex((v, k) => k % 3 === 0 && v === a?.[3 * i]) / 3;
      if (j < 0 || (ok && age * 4 < i)) continue;
      c.drawImage(art.lake, (1920 * j) / n, 0, 1920 / n, 1080, (320 * i) / n, 0, 320 / n + 0.3, 180);
    }
    c.restore();
  }
}
function sceneAt(c, i, t, age, result, wide = false) {
  c.save();
  c.beginPath();
  c.rect(0, 0, 1200, 960);
  c.clip();
  const visible = result.verdicts ? { answer: result.answer, pass: result.verdicts[0] } : result;
  [observatory, balloon, sails][Math.floor(i / 3)](c, t, i % 3, age, visible, wide);
  c.restore();
}
