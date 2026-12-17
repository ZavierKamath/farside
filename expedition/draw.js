const scene = $('#scene'),
  stage = $('#stage'),
  sky = $('#sky'),
  c = stage.getContext('2d');
const art = {},
  paper = '#fff3d3',
  navy = '#071932',
  amber = '#ffbd46';
let view,
  tracks = [],
  dust = [],
  lastPuff = -1;
const colors = ['#ffb634', '#66ffe3', '#ff9076'];
function fit() {
  const { width, height } = scene.getBoundingClientRect();
  const h = Math.min(2180, Math.max(1410, (1800 * height) / width));
  const w = Math.min(2880, Math.max(1800, (h * width) / height));
  view = { w, h, left: 900 - w / 2, top: 700 - h / 2, width, height };
  for (const sheet of [stage, sky]) {
    sheet.width = Math.round(width * Math.min(2, devicePixelRatio));
    sheet.height = Math.round(height * Math.min(2, devicePixelRatio));
    const ctx = sheet.getContext('2d');
    ctx.setTransform(
      sheet.width / w,
      0,
      0,
      sheet.height / h,
      (-view.left * sheet.width) / w,
      (-view.top * sheet.height) / h,
    );
    ctx.imageSmoothingQuality = 'high';
  }
  sky.getContext('2d').drawImage(art[level ? 'saturn' : 'moon'], -540, -390);
  paint();
}
function poly(points, col) {
  c.beginPath();
  for (const p of points) c.lineTo(...p);
  c.closePath();
  c.fillStyle = col;
  c.fill();
}
function line(x, y, a, b, col, w = 2) {
  c.beginPath();
  c.moveTo(x, y);
  c.lineTo(a, b);
  c.strokeStyle = col;
  c.lineWidth = w;
  c.stroke();
}
function oval(x, y, r, h, color) {
  c.beginPath();
  c.ellipse(x, y, r, h, 0, 0, Math.PI * 2);
  c.fillStyle = color;
  c.fill();
}
function glow(x, y, r, color) {
  const shine = c.createRadialGradient(x, y, 0, x, y, r);
  shine.addColorStop(0, color);
  shine.addColorStop(1, color.slice(0, 7) + '00');
  oval(x, y, r, r, shine);
}
function star(x, y, r, col) {
  if (r <= 0) return;
  poly(
    [
      [x, y - r],
      [x + r * 0.15, y - r * 0.16],
      [x + r * 0.73, y],
      [x + r * 0.15, y + r * 0.13],
      [x, y + r],
      [x - r * 0.14, y + r * 0.13],
      [x - r * 0.7, y],
      [x - r * 0.14, y - r * 0.16],
    ],
    col,
  );
}
function burst(x, y, n, col) {
  for (let i = 0; i < n; i++) {
    const a = (i + g.time) * 94.21;
    dust.push({
      x,
      y,
      t: g.time,
      vx: Math.sin(a * 1.19) * 145,
      vy: -50 - 170 * Math.abs(Math.cos(a)),
      col,
      r: 4 + 4 * Math.cos(a * 0.79),
    });
  }
}
function trail(v) {
  if (!v.mark || distance(v.mark, v) > 15) {
    tracks.push({
      x: v.x,
      y: v.y,
      t: g.time,
      id: v.id,
      angle: v.mark ? Math.atan2(v.y - v.mark.y, v.x - v.mark.x) : 0,
    });
    v.mark = { x: v.x, y: v.y };
  }
}
function shadow(x, y, w) {
  poly(
    [
      [x + w * 0.42, y - 5],
      [x - w * 0.35, y - 7],
      [x - w * 0.98, y + w * 0.16],
      [x - w * 0.29, y + w * 0.14],
    ],
    '#031430aa',
  );
  oval(x, y, w * 0.48, w * 0.069, '#05142ac9');
}
function pad() {
  const t = g.time;
  if (level) {
    shadow(229, 986, 354);
    c.drawImage(art.lander, 8, 618, 461, 422);
    if (Math.sin(t * 4) > 0) glow(196, 652, 28, '#ff4800ee');
    for (let i = 0; i < Math.min(9, g.loads.length); i++)
      line(201 + 8.64 * i, 878, 201 + 8.64 * i, 898, '#84fff0', 5);
    return;
  }
  shadow(277, 897, 521);
  c.drawImage(art.station, 20, 504);
  if (Math.sin(t * 3.8) > 0) glow(175, 521, 28, '#ff4d18f5');
  const elapsed = g.launch == null ? -1 : t - g.launch;
  const lift =
    elapsed < 0
      ? 0
      : elapsed > 3.2
        ? ((5 - elapsed) / 1.8) ** 2 * 1400
        : Math.max(0, elapsed - 0.68) ** 2 * 223;
  if (elapsed >= 0 && elapsed < 3.2) {
    for (const x of [260, 314]) {
      const y = 841 - lift,
        h = 65 + Math.sin(47 * t) * 18 + Math.min(142, lift * 0.74);
      glow(x, y + 30, 118, '#ff822be7');
      poly(
        [
          [x - 24, y],
          [x + 22, y],
          [x + 15, y + h * 0.77],
          [x, y + h * 1.3],
          [x - 18, y + h * 0.57],
        ],
        '#ff671f',
      );
      poly(
        [
          [x - 16, y],
          [x + 16, y],
          [x, y + h],
        ],
        '#fff9b1',
      );
    }
    if (elapsed < 1.9 && t - lastPuff > 0.035) {
      burst(286, 880, 9, elapsed < 0.65 ? '#ffcb75' : '#f5d2a3');
      lastPuff = t;
    }
    for (let i = 0; i < 82; i++) {
      const u = elapsed - (i % 17) / 13;
      if (u < 0 || u > 2.35) continue;
      c.globalAlpha = 0.84 * (1 - u / 2.35);
      const x = 289 + Math.sin(i * 6.7) * (45 + u * 228),
        y = 875 + Math.sin(i * 0.73) * 41 - u * (13 + (i % 7) * 14),
        r = (9 + (i % 12) * 2.1) * (1 + u * 0.6);
      oval(x, y, r, r * 0.86, i % 3 ? paper : '#ffb86b');
    }
    c.globalAlpha = 1;
  }
  if (lift < 1300) {
    c.drawImage(art.ship, 161, 419 - lift);
    for (let i = 0; i < g.loads.length && elapsed < 3.2; i++) {
      const y = 709 - lift - i * 24;
      line(266, y, 304, y, '#53edeb', 10);
      line(268, y - 3, 302, y - 3, '#e9ffde', 3);
    }
  }
}
function thread(v) {
  const back = v.phase === 'home',
    s = back ? v.home : g.sites[v.target];
  if (!s) return;
  const x = v.x,
    y = v.y - (level ? 0 : 43),
    a = s.x,
    b = s.y - (level && !back ? 96 : level ? 0 : 36);
  const span = Math.hypot(x - a, y - b);
  if (span < 113) return;
  const mx = (x + a) * 0.5,
    my = (y + b) * 0.5 - span * (level ? 0.285 : 0.123);
  c.save();
  c.beginPath();
  c.moveTo(x, y);
  c.quadraticCurveTo(mx, my, a, b);
  c.strokeStyle = '#02152aaa';
  c.lineWidth = 9;
  c.stroke();
  c.lineWidth = 3;
  c.strokeStyle = colors[v.id];
  c.stroke();
  c.setLineDash([6, 22]);
  c.lineDashOffset = -g.time * 47;
  c.strokeStyle = paper;
  c.lineWidth = 7;
  c.stroke();
  c.restore();
}
function reticle(x, y, w, col, ratio) {
  c.save();
  c.translate(x, y);
  c.scale(1, 0.29);
  c.lineWidth = 8;
  c.strokeStyle = navy;
  c.beginPath();
  c.arc(0, 0, w, 0, Math.PI * 2);
  c.stroke();
  c.strokeStyle = col;
  c.lineWidth = 4;
  c.stroke();
  if (ratio) {
    c.lineWidth = 15;
    c.beginPath();
    c.arc(0, 0, w, 0, ratio * 2 * Math.PI);
    c.stroke();
  }
  c.restore();
}
function spray(p, strength) {
  const { x, y, id } = p,
    t = g.time;
  oval(x, y, 91, 18, navy);
  oval(x, y, 65, 12, '#48cde1');
  for (let n = 0; n < 12; n++) {
    const a = n * 84.5 + id * 8.3,
      z = x + Math.cos(a) * 80;
    poly(
      [
        [z - 20, y + 6],
        [z + 8, y - 10 - Math.sin(a) * 18],
        [z + 19, y + 9],
      ],
      n % 3 ? '#397897' : '#aedbd4',
    );
  }
  if (strength <= 0) return;
  c.save();
  c.translate(x, y);
  c.scale(1, strength);
  glow(0, -50, 134, '#77f6ff99');
  for (let j = 0; j < 126; j++) {
    const a = j * 67.39 + id,
      k = (t * (0.39 + 0.23 * (j % 4)) + j * 0.61273) % 1;
    const spread = 116 * Math.sin(a) * Math.sin(a * 2.31),
      height = 142 + 44 * Math.sin(a * 1.13);
    const dx = k * spread,
      dy = -k * (2 - k) * height;
    const color = j % 3 === 0 ? '#7dddea' : j % 2 ? '#dcfff1' : '#a0ebf8';
    if (k < 0.66) line(dx, dy, dx - spread * 0.078, dy + 23 * (1 - k), color, 1 + (j % 3));
    else oval(dx, dy + 17 * Math.cos(a * 8), 1 + (j % 3), 1 + (j % 3), color);
  }
  for (let j = 0; j < 27; j++)
    oval(57 * Math.sin(j * 18.4), -10 + 10 * Math.sin(t * 4 + j * 4.3), 13, 10, j % 2 ? paper : '#82deea');
  c.restore();
}
function deposit(p) {
  const t = g.time,
    active = g.fleet.find((v) => v.target === p.id),
    dig = active?.phase === 'dig';
  const scale = Math.max(0, Math.min(1, (t - p.ready) * 2.6));
  if (active)
    reticle(
      p.x,
      p.y + 4,
      109 + Math.sin(t * 3) * 4,
      amber,
      dig ? (t - active.started) / (level ? 3.15 : 1.6) : 0,
    );
  if (level) {
    spray(p, scale);
    return;
  }
  const ice = p.kind === 'ice',
    s = scale * (dig ? 1 - (t - active.started) * 0.26 : 1);
  if (!s) return;
  c.save();
  c.translate(p.x, p.y);
  c.scale(s, s);
  shadow(0, 0, ice ? 141 : 164);
  if (ice) {
    glow(0, -49, 119, '#3fdfff52');
    c.drawImage(art.ice, -73, -109, 146, 121);
    star(18, -111, 17 * Math.sin(t * 2.64 + p.id), paper);
    star(-46, -71, 11 * Math.sin(t * 3.5 + p.id * 2), '#c3ffff');
  } else c.drawImage(art.rock, -84, -95, 168, 108);
  c.restore();
}
function vehicle(v) {
  const t = g.time,
    moving = v.phase === 'out' || v.phase === 'home',
    dig = v.phase === 'dig';
  const y =
    v.y +
    (level
      ? Math.sin(t * 3 + v.id * 2.47) * 7
      : dig
        ? Math.sin(t * 37) * 3
        : moving
          ? 1.5 * Math.cos(t * 27)
          : 0);
  if (dig && t - lastPuff > 0.092) {
    burst(v.x + (level ? 0 : 104), v.y - 16, 5, g.sites[v.target].kind === 'rock' ? '#ebbf94' : '#b0fffe');
    lastPuff = t;
  }
  if (!level) shadow(v.x, y, 195);
  else oval(v.x - 40, y + 101, 54, 9, '#09234566');
  c.save();
  c.translate(v.x, y);
  c.scale(v.face, 1);
  if (level) {
    c.rotate(moving ? -0.11 : 0.04 * Math.sin(t + v.id));
    if (moving) {
      const plume = -116 + Math.sin(t * 40) * 12;
      poly(
        [
          [-51, -6],
          [plume, 0],
          [-51, 8],
        ],
        colors[v.id],
      );
      poly(
        [
          [-57, -5],
          [plume * 0.8, 0],
          [-58, 6],
        ],
        paper,
      );
    }
    c.drawImage(art.probe, -79, -76, 166, 163);
    line(-44, -49, -8, -48, colors[v.id], 8);
    line(-32, 53, 28, 43, colors[v.id], 8);
    if (v.cargo) glow(28, 11, 38, '#26ffffec');
  } else {
    if (dig) {
      const y = 6 + Math.cos(34 * t) * 6;
      line(78, -44, 110, y, navy, 16);
      line(78, -44, 110, y, amber, 7);
    }
    c.drawImage(art.rover, -95, -130, 193, 137);
    glow(-69, -116, 16, '#ff653497');
    if (v.cargo) c.drawImage(art[v.cargo], -90, -144, 93, 78);
  }
  c.restore();
}
// Survey contours spread over the ice once there are enough samples.
function survey() {
  const age = g.time - g.won;
  c.save();
  c.translate(1030, 1020);
  c.scale(1, 0.41);
  const halo = c.createRadialGradient(0, 0, 40, 0, 0, 940);
  halo.addColorStop(0, '#00ffe368');
  halo.addColorStop(0.78, '#00c2f22e');
  halo.addColorStop(1, '#00c2f200');
  oval(0, 0, 930, 930, halo);
  for (let i = 0; i < 14; i++) {
    c.globalAlpha =
      Math.min(1, Math.max(0, age * 1.6 - i * 0.14)) * (0.65 + 0.29 * Math.sin(age * 2.8 - i * 0.86));
    c.beginPath();
    for (let j = 0; j <= 180; j++) {
      const a = (j * Math.PI) / 90;
      const r =
        (152 + i * 50) *
        (1 + 0.097 * Math.sin(a * 5) + 0.129 * Math.cos(a * 3 - i * 0.11) + 0.022 * Math.sin(a * 11));
      c.lineTo(Math.cos(a) * r, Math.sin(a) * r);
    }
    c.strokeStyle = i % 4 === 0 ? '#ffe399' : '#91ffed';
    c.lineWidth = i % 4 === 0 ? 5 : 2.8;
    c.stroke();
  }
  c.restore();
}
function paint() {
  const t = g.time;
  c.clearRect(-540, -390, 2880, 2180);
  if (level && g.won !== null && !g.ack) survey();
  for (const [i, x, y] of [
    [1, 662, 122],
    [2, 1644, 179],
    [3, 378, 290],
    [4, 721, 417],
    [5, 1706, 367],
  ]) {
    const r = 17 * Math.cos(t * 1.8 + i * 12.72);
    star(x, y, r, paper);
  }
  const comet = t % 19;
  if (comet > 8.3 && comet < 9.6) {
    const k = comet - 8.3,
      x = 971 - 378 * k,
      y = 58 + 217 * k;
    c.globalAlpha = Math.sin((k * Math.PI) / 1.3);
    poly(
      [
        [x, y],
        [x + 149, y - 88],
        [x + 2, y + 3],
      ],
      '#fff3c696',
    );
    star(x, y, 7, paper);
    c.globalAlpha = 1;
  }
  tracks = tracks.filter((p) => t - p.t < (level ? 3.3 : 12));
  for (const p of tracks) {
    c.globalAlpha = 1 - (t - p.t) / (level ? 3.3 : 12);
    if (level) oval(p.x, p.y, 3.6, 3.6, colors[p.id]);
    else {
      c.save();
      c.translate(p.x, p.y);
      c.rotate(p.angle);
      for (const dy of [-8, 9]) {
        line(-4, dy, 5, dy, navy, 5);
        line(-4, dy + 4, 5, dy + 4, '#5184a4', 2);
      }
      c.restore();
    }
  }
  c.globalAlpha = 1;
  pad();
  for (const v of g.fleet) thread(v);
  for (const p of g.sites) deposit(p);
  for (const v of g.fleet) vehicle(v);
  dust = dust.filter((p) => t - p.t < 0.86);
  for (const p of dust) {
    const u = t - p.t;
    oval(p.x + p.vx * u, p.y + p.vy * u + 246 * u * u, p.r * (1 - u), p.r * (1 - u), p.col);
  }
}
