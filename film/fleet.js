// Seven Threads Home. The only state kept across frames is immutable artwork.
const drawFleet = (() => {
  const { sin, cos, PI, hypot, min, max } = Math;
  const TAU = 2 * PI;
  const sat = (x) => max(0, min(1, x));
  const fract = (x) => x - Math.floor(x);
  const noise = (i) => fract(sin(i * 82.679 + 4.21) * 6327.173);
  const gold = '#ffbe47',
    pearl = '#fff8d6',
    coral = '#ff593b',
    pool = '#4effed';
  const dark = '#261124';
  const stars = [
    [97, 143, 12],
    [235, 310, 19],
    [297, 65, 13],
    [576, 93, 27],
    [475, 292, 9],
    [688, 232, 10],
    [1054, 96, 23],
    [1110, 737, 15],
    [249, 834, 22],
    [486, 878, 15],
    [924, 814, 12],
    [654, 615, 14],
    [74, 911, 11],
    [315, 530, 12],
    [742, 478, 8],
  ];
  const birds = [
    [44, 219],
    [111, 168],
    [46, 67],
    [132, 153],
    [179, 139],
    [252, 103],
    [187, 59],
    [871, 811],
    [927, 771],
    [968, 811],
    [1017, 837],
    [1082, 789],
    [1131, 760],
    [1038, 902],
    [944, 860],
  ];

  function dot(c, x, y, r, dye) {
    c.beginPath();
    c.arc(x, y, r, 0, TAU);
    c.fillStyle = dye;
    c.fill();
  }
  function sew(c, dye, w) {
    c.strokeStyle = dye;
    c.lineWidth = w;
    c.stroke();
  }
  function sparkle(c, x, y, r, dye) {
    if (r < 0.4) return;
    c.beginPath();
    c.moveTo(x + r, y);
    c.quadraticCurveTo(x, y - r * 0.02, x, y - r * 1.2);
    c.quadraticCurveTo(x, y - r * 0.02, x - r, y);
    c.quadraticCurveTo(x, y + r * 0.02, x, y + r * 1.2);
    c.quadraticCurveTo(x, y + r * 0.02, x + r, y);
    c.fillStyle = dye;
    c.fill();
  }

  // Tiny radial stamps are cheaper than a blur on every single animated knot.
  const stamps = new Map();
  function bloom(c, x, y, r, dye, power) {
    if (power < 0.01) return;
    if (!stamps.has(dye)) {
      const canvas = document.createElement('canvas');
      canvas.width = canvas.height = 144;
      const a = canvas.getContext('2d'),
        g = a.createRadialGradient(72, 72, 0, 72, 72, 72);
      for (const [u, k] of [
        [0, 'ff'],
        [0.14, 'ac'],
        [0.31, '63'],
        [0.57, '26'],
        [0.8, '09'],
        [1, '00'],
      ])
        g.addColorStop(u, dye + k);
      a.fillStyle = g;
      a.fillRect(0, 0, 144, 144);
      stamps.set(dye, canvas);
    }
    c.save();
    c.globalAlpha *= sat(power);
    c.globalCompositeOperation = 'lighter';
    c.drawImage(stamps.get(dye), x - r, y - r, r * 2, r * 2);
    c.restore();
  }

  function night(c, t, art) {
    c.drawImage(art['fleet-night'], 0, 0);
    c.save();
    c.globalCompositeOperation = 'lighter';
    for (let i = 0; i < stars.length; i++) {
      const [x, y, r] = stars[i],
        q = (0.5 + 0.5 * sin(t * (1.9 + noise(i) * 1.6) + i * 3.7)) ** 6;
      bloom(c, x, y, r * 2.3, i % 2 ? gold : pool, 0.36 * q);
      c.globalAlpha = 0.54;
      sparkle(c, x, y, r * q * 0.58, pearl);
      c.globalAlpha = 1;
    }
    for (let i = 0; i < birds.length; i++) {
      const [x, y] = birds[i],
        q = (0.5 + 0.5 * cos(t * 1.9 - i * 0.74)) ** 15;
      bloom(c, x, y, 19, i < 7 ? pool : coral, q * 0.58);
      dot(c, x, y, 0.65 + 1.45 * q, '#ffddac');
    }
    for (let i = 0; i < 164; i++) {
      const q = sin(t * (0.7 + noise(530 + i)) + i * 8.408);
      if (q < 0.47) continue;
      const y = noise(i + 1) * 960,
        x = 987 - 0.96 * y - 80 * sin(0.009 * y) + (noise(33 + i) - 0.5) * 342;
      c.globalAlpha = (q - 0.47) * 1.13;
      dot(c, x, y, noise(i + 22) * 1.8 + 0.5, i % 5 === 0 ? gold : '#b2a4ef');
    }
    // Only the occasional meteor gets to cross the margin of the chart.
    const u = fract(t * 0.156 + 0.13) * 5;
    if (u < 1) {
      const k = Math.floor(t * 0.156 + 0.13),
        x = noise(k) * 510 + 480 - 311 * u,
        y = 9 + 110 * u + 28 * noise(k + 81);
      c.globalAlpha = sin(u * PI) * 0.64;
      for (let i = 0; i < 13; i++) {
        c.beginPath();
        c.moveTo(x + 6 * i, y - 2.12 * i);
        c.lineTo(x + 6 * i + 3, y - 2.12 * i - 1);
        sew(c, i < 4 ? pearl : '#c7979c', 2 - i * 0.125);
      }
      sparkle(c, x, y, 8, pearl);
    }
    c.restore();
  }

  function prominence(c, t, side) {
    // The loose filament folds back into the star. The hot stitch runs ahead
    // of a wider, slower pulse in the loop.
    const q = fract(t * 0.172 + 0.24 * side);
    if (q > 0.76) return;
    const u = q / 0.76,
      lift = sin(u * PI);
    c.save();
    c.rotate(PI + side * (0.94 + 0.2 * u));
    c.scale(1, side);
    const k = 198 + 196 * lift;
    c.globalAlpha = lift;
    c.beginPath();
    c.moveTo(181, -36);
    c.bezierCurveTo(226, -22, k - 48, -104, k - 34, -55);
    c.bezierCurveTo(k - 3, -1, 238, 14, 180, 43);
    sew(c, '#862442', 5.4);
    sew(c, coral, 3.4);
    c.setLineDash([3, 3]);
    c.lineDashOffset = -u * 317;
    sew(c, gold, 1.8);
    const x = k - 34,
      y = -55;
    bloom(c, x, y, 49, coral, lift * 0.7);
    sparkle(c, x, y, 10 * lift, pearl);
    c.restore();
  }

  function sun(c, t, art) {
    c.save();
    c.translate(1287, 423);
    c.scale(1.12, 1.12);
    bloom(c, -120, 0, 335, coral, 0.27 + 0.05 * sin(t * 1.83));
    prominence(c, t, -1);
    prominence(c, t, 1);
    for (let i = 0; i < 36; i++) {
      const a = (i * TAU) / 36 + t * 0.049;
      if (cos(a) > -0.14) continue;
      const wave = sin(t * 1.7 - i * 1.62),
        k = i % 6;
      c.save();
      c.rotate(a);
      c.translate(182, 0);
      c.transform(
        (i % 2 ? 0.61 : 0.91) + 0.097 * wave + 0.08 * sin(i * 5),
        0.1 * cos(t * 1.65 - i * 1.32),
        0,
        1 + 0.09 * wave,
        0,
        0,
      );
      c.drawImage(art['fleet-rays'], 0, 90 * k, 192, 90, 0, -45, 192, 90);
      c.restore();
    }
    c.save();
    c.rotate(-t * 0.035);
    c.drawImage(art['fleet-sun'], -212, -212);
    c.restore();
    c.save();
    c.rotate(t * 0.099);
    c.drawImage(art['fleet-heart'], -122, -122);
    c.restore();
    for (let i = 0; i < 42; i++) {
      const u = fract(noise(i) + t * (0.14 + 0.083 * noise(i + 33))),
        a = i * 1.72 + 0.26 * u;
      if (cos(a) > -0.25) continue;
      const r = 215 + u * (110 + 72 * noise(i + 9));
      c.globalAlpha = sin(PI * u) * 0.86;
      dot(c, cos(a) * r, sin(a) * r, 1 + 2.2 * noise(i + 55), i % 2 ? coral : gold);
    }
    c.restore();
  }

  function earth(c, t, art) {
    // The ground station swings about the feed, not the centre of the planet.
    c.save();
    c.translate(-96, 649);
    c.scale(1.13, 1.13);
    c.rotate(0.042 * sin(0.41 * t));
    c.drawImage(art['fleet-earth'], 75, -238);
    for (let i = 0; i < 9; i++) {
      const a = (i - 4) * 0.228,
        q = (0.5 + 0.5 * sin(2.1 * t + i * 0.94)) ** 4;
      bloom(c, 230 * cos(a), 230 * sin(a), 23, pool, 0.42 * q);
      sparkle(c, 230 * cos(a), 230 * sin(a), 7 * q, pearl);
    }
    c.restore();
    c.save();
    c.translate(157, 518);
    c.rotate(-0.165 + 0.085 * sin(t * 1.11));
    c.drawImage(art['fleet-dish'], -125, -80);
    c.restore();
  }

  // A glint woven through the sail instead of painted on the background. Keep the
  // highlight and each individual wing in register under the two moving spars.
  const gleams = new WeakMap();
  function silk(art) {
    const cloth = art['fleet-sails'];
    if (!gleams.has(cloth)) {
      const plate = document.createElement('canvas');
      plate.width = 912;
      plate.height = 128;
      const p = plate.getContext('2d');
      p.drawImage(cloth, 0, 0);
      p.globalCompositeOperation = 'source-in';
      p.fillStyle = '#ffe996';
      p.fillRect(0, 0, 912, 128);
      gleams.set(cloth, plate);
    }
    return gleams.get(cloth);
  }
  const sizes = [0.88, 0.77, 1.07, 0.79, 0.79, 0.93],
    leans = [-0.48, 0.42, -0.155, 0.46, -0.36, 0.12];
  const tips = [7, 15, 12, 8, 9, 18];
  function pennant(c, phase, side, j) {
    // Free ends left on the outer spars. Their motion lags the flex of the sail.
    const length = [41, 25, 32, 28, 47, 36][j];
    c.beginPath();
    c.moveTo(65, -15);
    for (let i = 1; i <= 9; i++) {
      const u = i / 9;
      c.lineTo(65 + length * u, -15 - 10 * u - 6 * u * sin(phase * 1.5 - 5 * u + 0.6 * side));
    }
    sew(c, '#371731', 3.6);
    sew(c, j === 0 || j === 5 ? '#45c6b4' : '#f4773c', 2.3);
    c.setLineDash([3, 5]);
    sew(c, gold, 1.45);
    c.setLineDash([]);
  }
  function sail(c, t, art, p, j, heat) {
    const phase = t * (1.77 + 0.39 * noise(j)) + j * 1.534;
    const beat = sin(phase),
      heave = cos(phase * 0.97);
    const size = sizes[j] * (1 + 0.03 * heave + 0.043 * heat);
    c.save();
    c.translate(p.x, p.y);
    c.rotate(leans[j] + 0.099 * beat + 0.039 * sin(2.3 * phase));
    c.scale(size, size);
    bloom(c, 0, 0, 120, j === 0 || j === 5 ? pool : coral, 0.095 + 0.24 * heat);
    const light = silk(art);
    for (const side of [-1, 1]) {
      c.save();
      const strain = sin(phase + side * 0.41),
        lift = cos(phase + side * 0.74);
      c.transform(
        1 + 0.08 * lift,
        side * 0.054 * strain,
        -side * (0.145 * strain + 0.049 * cos(phase * 2.09)),
        side * (0.92 + 0.106 * lift),
        0,
        0,
      );
      if (j !== 1 && j !== 3) pennant(c, phase, side, j);
      c.drawImage(art['fleet-sails'], j * 152, 0, 152, 128, -70, -119, 152, 128);
      c.save();
      c.globalCompositeOperation = 'lighter';
      c.globalAlpha = 0.135 * (0.5 + 0.5 * lift) ** 4 + 0.075 * heat;
      c.drawImage(light, j * 152, 0, 152, 128, -70, -119, 152, 128);
      c.restore();
      const q = (0.5 + 0.5 * cos(phase * 1.5 + side * 1.2)) ** 9;
      bloom(c, tips[j], -106, 23, gold, 0.48 * q);
      sparkle(c, tips[j], -106, 11 * q, pearl);
      sparkle(c, 65, -15, 8 * (1 - lift) * 0.5, pearl);
      c.restore();
    }
    c.drawImage(art['fleet-keels'], j * 152, 0, 152, 76, -70, -38, 152, 76);
    bloom(c, 0, 0, 61, gold, 0.76 * heat);
    sparkle(c, 0, 0, 24 * heat, pearl);
    c.restore();
  }

  // Cache each length of yarn by its endpoints. A reversed hop traces the same arc.
  const links = new Map();
  function link(nodes, a, b) {
    const A = nodes[a],
      B = nodes[b],
      dx = B.x - A.x,
      dy = B.y - A.y;
    const key = [a, b, A.x, A.y, B.x, B.y].join(',');
    if (links.has(key)) return links.get(key);
    const len = hypot(dx, dy) || 1,
      d = (a < b ? 1 : -1) * min(67, len * 0.165) * sin(1.58 + min(a, b) * 7 + max(a, b) * 1.71);
    const cx = (A.x + B.x) / 2 - (d * dy) / len,
      cy = (A.y + B.y) / 2 + (d * dx) / len;
    function point(u) {
      const v = 1 - u;
      return {
        x: v * v * A.x + 2 * v * u * cx + u * u * B.x,
        y: v * v * A.y + 2 * v * u * cy + u * u * B.y,
      };
    }
    function path(c, start = 0, end = 1) {
      const p = point(start),
        q = point(end),
        mid = point(0.5 * (start + end));
      c.beginPath();
      c.moveTo(p.x, p.y);
      c.quadraticCurveTo(2 * mid.x - 0.5 * (p.x + q.x), 2 * mid.y - 0.5 * (p.y + q.y), q.x, q.y);
    }
    const yarn = new Path2D(),
      twists = new Path2D();
    for (let i = 0; i <= len; i += 1.6) {
      const { x, y } = point(i / len),
        k = noise(i) - 0.5;
      yarn.lineTo(x + k * 0.75, y + 0.56 * sin(i));
      if (i % 6 < 2.2) {
        const q = point(min(1, (i + 2.8) / len));
        twists.moveTo(x + (0.84 * dy) / len, y - (0.84 * dx) / len);
        twists.lineTo(q.x - (0.61 * dy) / len, q.y + (0.61 * dx) / len);
      }
    }
    const e = { point, path, len, yarn, twists };
    links.set(key, e);
    return e;
  }
  function thread(c, e, lit, stage) {
    c.save();
    function ply(path, dye, w) {
      c.strokeStyle = dye;
      c.lineWidth = w;
      c.stroke(path);
    }
    if (lit) {
      const first = lit === 1;
      ply(e.yarn, dark, 8.5);
      ply(e.yarn, first ? '#ad402d' : '#a91b4a', 6.2);
      ply(e.yarn, first ? gold : '#ff746b', 4.3);
      ply(e.twists, first ? '#ffdb79' : '#ffa984', 2.2);
      e.path(c);
      sew(c, '#ffefad', 1.5);
    } else {
      ply(e.yarn, '#23132e', 5);
      ply(e.yarn, stage === 2 ? '#ab7163' : '#99667c', 2.72);
      ply(e.twists, stage === 2 ? '#ffcf96' : '#e3b487', 1.68);
    }
    c.restore();
  }
  // The rough edges of the silk need thousands of little strokes. Rasterize
  // them only when the topology changes, keeping just the current chart.
  let chart;
  function network(c, t, s, heat) {
    const { nodes, edges, route, signals } = s;
    const key = JSON.stringify([nodes, edges, route, s.stage]);
    if (!chart || chart.key !== key) {
      const plate = chart ? chart.plate : document.createElement('canvas');
      plate.width = 1200;
      plate.height = 960;
      const p = plate.getContext('2d');
      p.lineJoin = p.lineCap = 'round';
      const active = [];
      for (const [a, b] of edges) thread(p, link(nodes, a, b), false, s.stage);
      // The final challenge can send two copies over disjoint paths.
      const paths = Array.isArray(route[0]) ? route : [route];
      for (let j = 0; j < paths.length; j++) {
        const path = paths[j];
        for (let i = 1; i < path.length; i++) {
          const a = path[i - 1],
            b = path[i];
          if (!nodes[a] || !nodes[b] || a === b) continue;
          const e = link(nodes, a, b);
          active.push({ e, a, b });
          thread(p, e, j + 1, s.stage);
        }
      }
      chart = { key, plate, active };
    }
    c.save();
    for (const { from, to, u, lost } of signals) {
      if (!lost || u <= 0.49) continue;
      const e = link(nodes, from, to),
        p = e.point(0.58),
        r = breakRadius(e, u);
      c.beginPath();
      c.rect(0, 0, 1200, 960);
      c.moveTo(p.x + r, p.y);
      c.arc(p.x, p.y, r, 0, TAU);
      c.clip('evenodd');
    }
    c.drawImage(chart.plate, 0, 0);
    c.setLineDash([4.5, 5.2]);
    c.lineDashOffset = -t * 26;
    for (const { e, a, b } of chart.active) {
      e.path(c);
      sew(c, pearl, 2.3);
      heat[a] = heat[b] = 0.24;
    }
    c.restore();
  }
  function fray(c, t, e, u, dir, size) {
    const p = e.point(u),
      q = e.point(u + 0.01 * dir);
    c.save();
    c.translate(p.x, p.y);
    c.rotate(Math.atan2(q.y - p.y, q.x - p.x));
    c.scale(size, size);
    for (let i = -3; i <= 3; i++) {
      const k = i * 5.52,
        w = sin(t * 4.25 + i * 15),
        x = 13 + noise(i) * 18 + 4 * w,
        y = k * 1.3 + w * 3;
      c.beginPath();
      c.moveTo(-3, 0);
      c.bezierCurveTo(7, k * 0.18, 9, k * 1.55, x, y);
      sew(c, i % 2 ? coral : '#b8334e', 2.28);
      if (i % 2) {
        c.beginPath();
        c.moveTo(x, y);
        c.lineTo(x + 3, y + w * 5);
        sew(c, gold, 1.4);
      }
    }
    dot(c, 0, 0, 4.5, coral);
    dot(c, -1, 0, 2.45, pearl);
    c.restore();
  }
  function breakRadius(e, u) {
    return min(0.138 * e.len, 42) * sat((u - 0.49) * 7);
  }
  function breakThread(c, t, e, u) {
    const gap = breakRadius(e, u) / e.len,
      pop = sat((u - 0.49) * 7);
    if (pop <= 0) return;
    const start = 0.58 - gap,
      end = 0.58 + gap;
    fray(c, t, e, start, 1, pop);
    fray(c, t, e, end, -1, pop);
    const p = e.point(0.58);
    bloom(c, p.x, p.y, 73, coral, sin(PI * pop) * 0.9);
    for (let i = 0; i < 27; i++) {
      const a = i * 2.399,
        d = (u - 0.49) * (62 + 165 * noise(i));
      const x = p.x + d * cos(a),
        y = p.y + d * sin(a) + d * d * 0.003;
      dot(c, x, y, 2.7 * pop * (1 - sat((u - 0.68) * 3)), i % 3 ? coral : gold);
    }
  }
  function packet(c, t, e, u, lost, art) {
    const fade = lost ? 1 - sat((u - 0.49) * 6.3) : 1;
    if (fade <= 0) return;
    const r = lost ? min(u, 0.57) : u,
      p = e.point(r),
      q = e.point(r - 0.01);
    const dye = lost ? coral : pool,
      edge = lost ? '#a3283e' : '#0a8f9b';
    c.save();
    c.globalAlpha *= fade;
    // Separate, converging stitches imply direction even with a paused playhead.
    for (let i = 0; i < 12; i++) {
      const b = r - (i * 7.1) / e.len,
        a = max(0, b - 4.8 / e.len);
      if (b <= 0) break;
      e.path(c, a, b);
      sew(c, edge, 11 - i * 0.79);
      sew(c, dye, 7 - i * 0.47);
      sew(c, pearl, 3.6 - i * 0.24);
    }
    bloom(c, p.x, p.y, 92, dye, 0.78);
    c.translate(p.x, p.y);
    c.rotate(Math.atan2(p.y - q.y, p.x - q.x));
    for (let i = 0; i < 12; i++) {
      const w = fract(0.8 * t + noise(12 + i));
      dot(
        c,
        -w * 68,
        (i % 2 ? 1 : -1) * (4 + 14 * w) * noise(i + 35),
        2.15 * (1 - w),
        i % 3 ? pearl : dye,
      );
    }
    const k = 1 + 0.076 * sin(t * 10.38 + r * 3.5);
    c.scale(k, k);
    dot(c, 0, 0, 16.5, dark);
    c.drawImage(art['fleet-packet'], lost ? 64 : 0, 0, 64, 64, -32, -32, 64, 64);
    bloom(c, 0, 0, 20, pearl, 0.84);
    c.restore();
  }

  function arrival(c, t, s) {
    const flash = sat(s.flash || 0);
    c.save();
    c.translate(157, 518);
    const color = s.hit ? coral : pool;
    if (s.success || s.hit || flash > 0) {
      const intensity = max(flash, s.success ? 0.65 : s.hit ? 0.44 : 0);
      for (let j = 0; j < 3; j++) {
        const u = fract(t * 0.74 + j / 3);
        c.globalAlpha = intensity * (1 - u);
        c.beginPath();
        c.arc(0, 0, 24 + u * 120, -1.15, 0.94);
        c.setLineDash([6, 4]);
        sew(c, color, 3.5 - u * 2);
      }
      c.globalAlpha = 1;
      bloom(c, 0, 0, 158, color, intensity * 0.87);
      sparkle(c, 0, 0, 9 + flash * 35, pearl);
    }
    c.restore();
  }

  return function drawFleet(c, t, s, art) {
    c.save();
    c.lineJoin = c.lineCap = 'round';
    night(c, t, art);
    sun(c, t, art);
    earth(c, t, art);
    const { nodes, signals } = s;
    const heat = nodes.map(() => 0);
    network(c, t, s, heat);
    for (const { from, to, u, lost } of signals) {
      heat[from] = max(heat[from], sat(1 - 4 * u));
      if (!lost) heat[to] = max(heat[to], sat(4 * u - 3));
      else breakThread(c, t, link(nodes, from, to), u);
    }
    for (let j = 0; j < 6; j++) sail(c, t, art, nodes[j + 1], j, heat[j + 1]);
    c.save();
    c.translate(nodes[7].x, nodes[7].y);
    c.rotate(0.14 * sin(t * 1.36));
    c.drawImage(art['fleet-source'], -56, -56);
    bloom(c, 0, 0, 93, gold, 0.37 + 0.2 * sin(t * 2.25) + heat[7]);
    sparkle(c, 0, 0, 13 + heat[7] * 21, pearl);
    c.restore();
    for (const { from, to, u, lost } of signals) packet(c, t, link(nodes, from, to), sat(u), lost, art);
    arrival(c, t, s);
    c.restore();
  };
})();
