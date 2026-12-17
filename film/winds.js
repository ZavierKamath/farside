// Above the Lake. Every coordinate inside this closure is a two-pixel stitch.
var drawWinds = (() => {
  const { sin, cos, abs, round, floor, min, max } = Math;
  const gold = '#ffce25',
    cream = '#fff6b8',
    ink = '#211531',
    cyan = '#71fff1',
    scarlet = '#ee4127';
  let frame, sky, p, q, deep;
  function init() {
    frame = document.createElement('canvas');
    frame.width = 600;
    frame.height = 480;
    sky = document.createElement('canvas');
    sky.width = 672;
    sky.height = 360;
    p = frame.getContext('2d');
    q = sky.getContext('2d');
    p.imageSmoothingEnabled = q.imageSmoothingEnabled = false;
    deep = p.createLinearGradient(0, 360, 0, 480);
    deep.addColorStop(0, '#64214445');
    deep.addColorStop(0.28, '#521e4580');
    deep.addColorStop(0.69, '#25153c9c');
    deep.addColorStop(1, '#10102ddd');
  }
  function seeded(n) {
    const s = sin(n * 13.127 + 17.1) * 9125;
    return s - floor(s);
  }
  function mod(n, m) {
    return n - m * floor(n / m);
  }
  function rect(x, y, w, h, color) {
    p.fillStyle = color;
    p.fillRect(round(x), round(y), round(w), round(h));
  }
  function line(x, y, u, v, col, width = 1) {
    const n = max(1, round(max(abs(x - u), abs(y - v))));
    p.fillStyle = col;
    for (let i = 0; i <= n; i++)
      p.fillRect(round(x + ((u - x) * i) / n), round(y + ((v - y) * i) / n), width, width);
  }
  function diamond(x, y, r, col) {
    for (let j = -r; j <= r; j++) rect(x - r + abs(j), y + j, 2 * (r - abs(j)) + 1, 1, col);
  }
  function disc(x, y, r, col) {
    for (let j = -r; j <= r; j++) {
      const w = round(Math.sqrt(r * r - j * j));
      rect(x - w, y + j, 2 * w + 1, 1, col);
    }
  }
  function glow(x, y, r, col) {
    const a = p.createRadialGradient(x, y, 0, x, y, r);
    a.addColorStop(0, col);
    a.addColorStop(1, col.slice(0, 7) + '00');
    rect(x - r, y - r, r * 2, r * 2, a);
  }
  function star(x, y, r, col) {
    r = round(r);
    const w = round(0.72 * r);
    rect(x - w, y, 2 * w + 1, 1, col);
    rect(x, y - r, 1, r * 2 + 1, col);
    if (r >= 4) diamond(x, y, 2, col);
  }

  function lake(t, art, pan, s) {
    // Mirror the live composite one scanline at a time, varying the distance
    // between wave fronts with depth. The bright channel tracks the sun.
    for (let i = 0; i < 120; i++) {
      const k = i / 120,
        a = seeded(i + 120),
        wave = i * (1.9 - 0.43 * k) - t * 2.8;
      const y = round(
        min(
          359,
          359 - i * 1.04 + (2.8 + 12 * k) * (sin(wave) * 0.74 + sin(i * 2.1 + t * 3) * 0.32 + a - 0.5),
        ),
      );
      const d = round((2 + 13 * k) * (sin(wave * 1.8) + a - 0.5));
      p.drawImage(sky, 36 + d, y, 600, 1, 0, 360 + i, 600, 1);
    }
    rect(0, 360, 600, 120, deep);
    for (let i = 0; i < 520; i++) {
      const k = seeded(i + 820),
        y = 360 + k * 120;
      const a = seeded(i + 117),
        phase = i * 7.8 + t * (1.5 + a);
      const x = seeded(i) * 620 - 20 + cos(phase) * 6;
      const w = (3 + 29 * a) * (0.58 + k) * (0.73 + sin(phase * 1.21) * 0.33);
      rect(x, y, w, 1, i % 2 ? '#ff9a6428' : '#26113756');
      if (i % 6 === 0) rect(x + w + 3, y, 3, 1, '#ffc06853');
    }
    const sx = 409 - round(pan * 3);
    for (let i = 0; i < 210; i++) {
      const k = seeded(i + 174),
        y = 360 + 120 * k;
      const a = seeded(i + 46),
        b = seeded(i + 534),
        phase = i * 3.83 + t * (1.7 + 2 * a);
      const offset = (a + b - 1) * (54 + 45 * k) + sin(phase) * 3;
      const shimmer = sin(phase) + 0.25 * sin(i - 4 * t);
      const x = sx + offset,
        width = (0.67 + shimmer * 0.59) * (6 + k * 17);
      if (width <= 0.7) continue;
      const b0 = abs(offset) / (28 + 12 * k) + k * 0.71 - shimmer * 0.42;
      rect(
        x - width / 2,
        y,
        width,
        1,
        b0 < 0.45 ? '#fffdb9' : b0 < 0.99 ? '#ffdb65' : b0 < 1.54 ? '#ff9248' : '#ff705430',
      );
      if (b0 < 0.58 && shimmer > 1.1) star(x, y, 3, cream);
    }
    // The reflection passes behind the nearer spits of land.
    if (s.y > 510) {
      p.globalAlpha = 0.41 * min(1, (s.y - 510) / 130);
      for (let j = 0; j < 76; j += 2) {
        const y = 720 - s.y / 2 + 49 - j;
        if (y > 360 && y < 480)
          p.drawImage(
            art['winds-saffron'],
            0,
            j,
            72,
            1,
            round(s.x / 2 - 36 + 4 * sin(j * 1.8 + t * 3.6)),
            round(y),
            72,
            1,
          );
      }
      p.globalAlpha = 1;
    }
    p.drawImage(art['winds-shores'], -120 - round(pan * 63), 360);
  }

  function world(t, s, art) {
    const pan = (s.x - 600) / 980;
    function layer(name, x) {
      q.drawImage(art['winds-' + name], -84 + round(x), 0);
    }
    layer('saturn', -3 * pan);
    // High cirrus travels faster than the nearby thunderheads. Stretch and
    // contract the long cuts in the clouds at different rates by altitude.
    for (let j = 0; j < 360; j += 4) {
      const dx = round(43 * sin(t * 0.24 - j * 0.019) + 9 * sin(t * 0.46 + j * 0.062) - 8 * pan);
      q.drawImage(art['winds-silk'], 84 - dx, j, 672, 4, 0, j, 672, 4);
    }
    layer('cirrus', 27 * sin(t * 0.157) - 12 * pan);
    layer('anvil', 13 * sin(t * 0.28) - 19 * pan);
    layer('dusk', -23 * pan);
    layer('ridge', -31 * pan);
    layer('cliff', -46 * pan);
    p.drawImage(sky, -36, 0);
    for (let i = 0; i < 41; i++) {
      const x = seeded(i + 800) * 600 - round(3 * pan),
        y = seeded(i + 510) * 103;
      if ((x - 218 + round(3 * pan)) ** 2 + (y - 122) ** 2 < 150 ** 2) continue;
      const radius = (1 + sin(t * 2.4 + i * 4.1)) ** 4 * 0.33;
      if (radius >= 1) star(x, y, radius, i % 3 ? '#ffd591' : '#fff3d5');
    }
    lake(t, art, pan, s);
  }

  function gusts(t) {
    // A thin comb of cut paper, bending at the leading edge of each gust.
    for (let i = 0; i < 7; i++) {
      const phase = seeded(i + 150) + t * (0.117 + 0.073 * seeded(i + 5));
      const x = mod(phase, 1) * 876 - 67,
        y = 90 + 120 * (i % 3) + (seeded(i + 31) - 0.5) * 103;
      const length = 77 + seeded(i + 51) * 80;
      for (let j = 0; j < length; j++) {
        const v = j / length,
          a = sin(3.14 * v);
        const h = sin(v * 5 + i - t * 1.8) * a * 6 + 3 * cos(i + t * 2.6);
        p.globalAlpha = 0.52 * a;
        rect(x - j, y + h, 1, 1, '#ffe4a6');
        if (j < length * 0.52 && j > 6) rect(x - j, y + h + 3 + 3 * a, 1, 1, '#ffb862');
      }
      p.globalAlpha = 1;
      diamond(x, y + 3 * cos(i + t * 2.6), 1, cream);
    }
    // Offset the gusts so each band has its own travelling wave.
    for (let i = 0; i < 102; i++) {
      const lane = i % 3,
        r = seeded(i + 93);
      const speed = [73, 111, 54][lane] * (r + 0.59);
      const x = mod(seeded(i + 213) * 820 + t * speed, 820) - 70;
      const base = 90 + 120 * lane + (seeded(i + 314) - 0.5) * 85;
      const b = seeded(i + 17),
        y = base + 5 * sin(t * 2.5 + i);
      const k = 0.5 - 0.5 * cos(i * 14.6 + t * 2.7);
      if (k < 0.11) continue;
      p.globalAlpha = k * 0.76;
      const w = 1 + floor(19 * b * b),
        col = lane === 0 ? '#ffe7bc' : '#fff5af';
      rect(x - w, y, w, 1, col);
      if (i % 7 === 0) {
        rect(x - w * 1.5 - 6, y + 2, w, 1, col);
        rect(x - 5, y + 2, 4, 1, col);
        rect(x - w * 2 - 13, y, w * 0.51, 1, col);
      } else if (b < 0.35) diamond(x, y, 1, col);
    }
    p.globalAlpha = 1;
  }

  function storm(t, cell, art) {
    const x = round(cell.x / 2),
      y = round(cell.y / 2);
    const phase = t * 1.16 + seeded(x + y) * 6;
    const arc = mod(phase, 2.6),
      strike = arc < 0.12 || (arc > 0.17 && arc < 0.25);
    p.save();
    p.translate(x, y + round(sin(phase * 3) * 1.6));
    for (let i = 0; i < 18; i++) {
      const v = mod(t * 39 + seeded(i) * 22, 22),
        u = seeded(i + 506) * 43 - 21 + v * 0.24;
      line(u, v, u + 1, v + 4, '#322054a6');
    }
    p.drawImage(art['winds-squall'], -36, -32);
    glow(0, 0, strike ? 39 : 22, strike ? '#ffc5fffc' : '#ee43b48a');
    if (strike) {
      const j = arc > 0.15 ? 1 : -1;
      line(-6, 9, -15 * j, 20, '#ffde8a');
      line(-15 * j, 20, -10 * j, 20, cream);
      line(-10 * j, 20, -21 * j, 34, cream);
      star(0, 1, 9, '#ffffff');
    }
    const shade = strike ? '#fffee9' : '#ffbb46';
    // Broken, hooked stroke; stays legible while the cloud is quiet.
    for (let k = 0; k < 2; k++) {
      for (let n = 0; n < 28; n++) {
        const w = round(n < 14 ? 5 + n * 0.28 : 10 * (1 - (n - 14) / 14));
        const u = round(n < 14 ? 1 - n * 0.69 : 1 - (n - 14) * 0.41);
        rect(u - k * 0.5, n - 6, w + (k ? 0 : 2), 1, k ? shade : ink);
      }
    }
    line(3, -5, -5, 6, '#ffffc9', 2);
    line(-4, 6, 6, 6, cream);
    line(6, 6, -4, 20, cream);
    p.restore();
  }

  function beacon(t, g) {
    const x = round(g.x / 2),
      y = round(g.y / 2);
    const z = t * 3 + x;
    p.save();
    p.translate(x, y + round(2 * sin(z)));
    glow(0, 0, 32 + 5 * sin(z), '#35ffeb99');
    const h = 16;
    for (let j of [-1, 1]) {
      line(j * 3, -h, j * 10, -h + 8, ink, 2);
      line(j * 10, -h + 8, j * 13, 0, ink, 2);
      line(j * 13, 0, j * 3, h, ink, 2);
      line(j * 13, 0, j * 3, h, cyan);
      line(j * 10, -h + 8, j * 13, 0, cyan);
      line(j * 3, -h, j * 10, -h + 8, cyan);
    }
    diamond(0, 0, 10, ink);
    diamond(0, 0, 8, '#07859a');
    diamond(0, 0, 6, cyan);
    diamond(0, 0, 4, ink);
    star(0, 0, 3 + sin(z), cream);
    for (let j of [-1, 1]) {
      diamond(0, j * h, 4, ink);
      diamond(0, j * h, 2, gold);
      const v = h + 7 + mod(z * 1.7, 10);
      line(-4, j * (v + 4), 0, j * v, cyan);
      line(0, j * v, 4, j * (v + 4), cyan);
    }
    p.restore();
  }

  function flight(t, path) {
    if (!path?.length) return;
    // A pair of live threads, sampled at equal distances through the recorded
    // points. The knots stay put; the highlights run down the braid.
    let length = 0,
      next = 0;
    const points = [],
      knots = [];
    for (let k = 1; k < path.length; k++) {
      const a = path[k - 1],
        b = path[k],
        dx = (b.x - a.x) / 2,
        dy = (b.y - a.y) / 2;
      const d = Math.hypot(dx, dy);
      if (d === 0) continue;
      for (; next < length + d; next++) {
        const u = (next - length) / d;
        points.push([a.x / 2 + u * dx, a.y / 2 + u * dy]);
      }
      length += d;
    }
    // Soften bends over the last few stitches, never reaching beyond the
    // flown path. This also works with densely sampled replay trajectories.
    const at = (i) => points[max(0, min(points.length - 1, i))];
    const ribbon = [];
    let gate = points[0]?.[0];
    for (let i = 0; i < points.length; i++) {
      const [u, v] = at(i - 12),
        [a, b] = at(i + 12);
      let x = 0,
        y = 0;
      for (let j = -20; j <= 20; j += 4) {
        const pt = at(i + j);
        x += pt[0];
        y += pt[1];
      }
      const n = max(1, Math.hypot(b - v, a - u));
      const flutter = sin(i * 0.053 - t * 2.6) * 2.6;
      x = x / 11 + (flutter * (v - b)) / n;
      y = y / 11 + (flutter * (a - u)) / n;
      if (points[i][0] >= gate) {
        knots.push([x, y]);
        gate += 70;
      }
      const wave = sin(i * 0.086 - t * 3.7) * 3.4;
      ribbon.push([x, y, (wave * (v - b)) / n, (wave * (a - u)) / n]);
      rect(x - 2, y - 2, 5, 5, '#37142d8f');
    }
    for (const [x, y] of ribbon) rect(x - 1, y - 1, 3, 3, '#c14222');
    for (let i = 0; i < ribbon.length; i++) {
      const [x, y, v, w] = ribbon[i];
      rect(x, y, 2, 2, i % 7 === 0 ? gold : cream);
      if (v > 0 || w > 0) rect(x + v, y + w, 2, 2, cyan);
      else rect(x + v, y + w, 1, 1, '#4defdd');
      if (i % 3) rect(x - v, y - w, 1, 1, gold);
      if (i % 13 === 4) rect(x + v * 2.6, y + w * 2.6, 1, 1, cream);
    }
    for (const [x, y] of knots) {
      diamond(x, y, 6, ink);
      diamond(x, y, 5, gold);
      diamond(x, y, 4, scarlet);
      diamond(x, y, 2, cream);
    }
    for (let i = floor(mod(t * 52, 93)); i < ribbon.length; i += 93) {
      star(ribbon[i][0], ribbon[i][1], 5, '#ffffe8');
    }
  }

  function balloon(t, s, art) {
    const rock = sin(t * 2.6),
      x = round(s.x / 2),
      y = round(s.y / 2 + 2.65 * sin(t * 2));
    p.save();
    p.translate(x, y);
    if (s.hit) {
      p.translate(round(2 * sin(t * 51)), round(2 * cos(t * 58)));
      glow(0, -7, 61, '#ff4f1ecf');
    }
    const swing = round(2.8 * sin(t * 3.42 - 0.64));
    // Cords, fluttering silk streamers and the travelling pulse in the throat.
    for (const j of [-1, 1]) {
      line(j * 24, 2, j * 9 + swing, 39, ink, 2);
      line(j * 23, 1, j * 9 + swing, 39, cream);
      line(j * 7, 18, j * 6 + swing, 38, ink, 2);
    }
    for (let i = 62; i > 3; i--) {
      const v = sin(i * 0.179 - t * 6.7) * (i * 0.075) + sin(i * 0.086 - t * 4.4) * 1.5;
      if (i < 49) rect(-i, 31 + v, 1, i < 38 ? 3 : 2, i % 11 < 2 ? cream : '#ff9622');
      rect(-i, 27 + v, 1, 4, ink);
      rect(-i, 27 + v, 1, 3, i % 14 < 2 ? cream : scarlet);
      if (i < 37) rect(-i, 26 + v, 1, 1, gold);
    }
    const flame = 0.5 + sin(t * 3.6) * 0.5;
    glow(0, 29, 12 + flame * 11, '#ffb331e2');
    diamond(swing * 0.65, 31, 4, '#ff6824');
    diamond(swing * 0.65, 32, round(1 + flame * 2 + 0.7 * sin(t * 13)), cream);
    p.save();
    p.rotate(rock * 0.037);
    p.drawImage(art['winds-saffron'], -36, -50);
    p.restore();
    const tip = round(1.9 * rock);
    line(tip, -50, tip, -55, ink);
    diamond(tip, -55, 2, ink);
    diamond(tip, -55, 1, scarlet);
    if (sin(t * 5) > 0.66) star(tip, -55, 4, '#fff6c4');
    p.translate(swing, 40);
    rect(-13, -4, 26, 10, ink);
    rect(-11, -6, 21, 14, ink);
    rect(-11, -3, 20, 7, '#d7361e');
    rect(-10, -4, 19, 6, gold);
    rect(-9, -4, 17, 1, cream);
    rect(-10, 5, 17, 1, scarlet);
    rect(-14, -1, 2, 4, ink);
    for (let j = -9; j < -2; j += 3) rect(j, -2, 2, 4, ink);
    disc(5, 2, 8, ink);
    disc(5, 2, 6, cream);
    disc(5, 2, 5, '#0d516a');
    disc(5, 2, 4, '#171730');
    rect(6, -1, 2, 2, cyan);
    rect(3, 4, 2, 1, '#2a94ad');
    if (s.success || sin(t * 4) > 0.93) star(8, -1, 4, cream);
    if (s.hit) {
      for (let i = 0; i < 9; i++) {
        const k = mod(i * 0.73 + t * 1.8, 1),
          a = 2.1 + i * 0.3;
        star(
          cos(a) * (11 + 22 * k),
          -37 + sin(a) * (22 + 32 * k),
          2 + 2 * (1 - k),
          i % 2 ? scarlet : cream,
        );
      }
    }
    if (s.flash > 0) {
      glow(5, 2, 40 + 115 * s.flash, '#fffbcbff');
      star(5, 2, round(61 * s.flash), '#ffffff');
    }
    p.restore();
  }

  return function drawWinds(c, t, s, art) {
    if (!frame) init();
    world(t, s, art);
    gusts(t);
    for (const o of s.blocked || []) storm(t, o, art);
    if (s.goal && !s.success) beacon(t, s.goal);
    flight(t, s.path);
    balloon(t, s, art);
    c.save();
    c.imageSmoothingEnabled = false;
    c.drawImage(frame, 0, 0, 1200, 960);
    if (s.flash > 0) {
      c.fillStyle = `rgba(255,251,221,${0.86 * s.flash})`;
      c.fillRect(0, 0, 1200, 960);
    }
    c.restore();
  };
})();
