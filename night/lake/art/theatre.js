// The First Skip. The large spreads use half-size paper coordinates. No state
// carries between frames, including the winding key and the skipping stone.
const lakeTheatre = (() => {
  const { sin, cos, exp, atan2, hypot, min, max, PI } = Math;
  const dark = "#131b35",
    light = "#ffffcb";
  const clamp = (x) => max(0, min(1, x));
  function rise(t, a, b) {
    const f = clamp((t - a) / (b - a));
    return f * f * (3 - 2 * f);
  }
  function shape(c, fill, d) {
    c.fillStyle = fill;
    c.fill(new Path2D(d));
  }
  function stroke(c, col, w, x, y, a, b) {
    c.strokeStyle = col;
    c.lineWidth = w;
    c.beginPath();
    c.moveTo(x, y);
    c.lineTo(a, b);
    c.stroke();
  }
  function oval(c, x, y, rx, ry, col) {
    c.fillStyle = col;
    c.beginPath();
    c.ellipse(x, y, rx, ry, 0, 0, PI * 2);
    c.fill();
  }
  function glow(c, x, y, r, col) {
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, col + "df");
    g.addColorStop(0.34, col + "58");
    g.addColorStop(1, col + "00");
    c.fillStyle = g;
    c.fillRect(x - r, y - r, r * 2, r * 2);
  }
  function glint(c, x, y, r) {
    if (r < 0.3) return;
    glow(c, x, y, r * 2.3, "#ffe977");
    c.save();
    c.translate(x, y);
    c.scale(r, r);
    shape(c, "#ffffde", "M0-1.4L.13-.11 1 0 .12 .12 0 1.4-.11 .12-1 0-.12-.12Z");
    c.restore();
  }
  function piece(c, sheet, sx, sy, w, h, x, y) {
    c.drawImage(sheet, sx * 2, sy * 2, w * 2, h * 2, x, y, w, h);
  }
  function foot(c) {
    const g = c.createLinearGradient(0, 316, 0, 536);
    g.addColorStop(0, "#0a0e2600");
    g.addColorStop(0.38, "#0a0e26cf");
    g.addColorStop(0.78, "#0a0e23fc");
    g.addColorStop(1, "#0a0e23");
    c.fillStyle = g;
    c.fillRect(0, 316, 960, 224);
  }
  function bird(c, t, art, x, y, size, signal = 0) {
    const sheet = art["lake-piper"];
    const p = clamp(signal);
    const breathe = sin(t * 2.32) + 0.52 * sin(t * 3.91 + 0.63);
    const pitch = -0.592 * p + 0.015 * breathe * (1 - p);
    const hip = 229 + 26 * p + 2 * breathe;
    c.save();
    c.translate(x, y);
    c.scale(size / 440, size / 440);
    c.translate(-220, -201);
    // The knee hinges backwards. Telescope the striped lower section between
    // the two pins so that the foot doesn't creep as the bird samples the water.
    for (const near of [false, true]) {
      const ux = near ? 242 : 283,
        uy = near ? 247 : 238;
      const ax = 260 + (ux - 260) * cos(pitch) - (uy - 229) * sin(pitch);
      const ay = hip + (ux - 260) * sin(pitch) + (uy - 229) * cos(pitch);
      const bx = ax + (near ? 27 : 35) + 14 * p,
        by = ay + (near ? 47 : 41) - 14 * p;
      const fx = near ? 205 : 302,
        fy = near ? 364 : 351;
      stroke(c, dark, 16, ax, ay, bx, by);
      stroke(c, "#f45524", 9, ax, ay, bx, by);
      stroke(c, "#ffc647", 3, ax - 2, ay, bx - 2, by);
      c.save();
      c.translate(bx, by);
      c.rotate(atan2(bx - fx, fy - by));
      c.scale(1, hypot(fx - bx, fy - by) / 96);
      piece(c, sheet, 354, 30, 30, 125, -15, -16);
      c.restore();
      piece(c, sheet, 58, 378, 124, 49, fx - 73, fy - 19);
    }
    c.translate(260, hip);
    c.rotate(pitch);
    c.translate(-260, -229);
    c.save();
    c.translate(279, 146);
    c.rotate(0.21 + 0.045 * sin(t * 2));
    c.scale(0.31 + 0.69 * Math.abs(cos(0.78 * t)), 1);
    piece(c, sheet, 390, 4, 119, 120, -59, -112);
    c.restore();
    piece(c, sheet, 47, 28, 298, 178, 74 + 47, 64 + 28);
    c.save();
    c.translate(165, 149);
    c.rotate(-0.2 * p + (1 - p) * (0.047 * sin(2.47 * t) - 0.11 * rise(sin(1.23 * t), 0.54, 1)));
    piece(c, sheet, 0, 208, 216, 155, -155, -104);
    c.restore();
    c.translate(233, 183);
    c.scale(0.87, 0.87);
    c.rotate(0.048 * sin(t * 2.3) + 0.06 * p);
    piece(c, sheet, 220, 202, 313, 151, -67, -83);
    c.rotate(-0.84 + 1.71 * p + 0.083 * sin(3.1 * t));
    shape(c, dark, "M-5 6L0-34 5 6 0 14Z");
    shape(c, "#ef4321", "M-3 3L0-32 3 3Z");
    oval(c, 0, 0, 7.5, 7.5, dark);
    oval(c, 0, 0, 4.3, 4.3, "#ffae31");
    c.restore();
  }
  function reeds(c, t, art, x, y, k, a) {
    c.save();
    c.translate(x, y);
    c.rotate(
      a +
        0.023 * sin(t * 1.46 + x) +
        0.012 * cos(t * 2.3 - y) +
        0.017 * sin(13 * t + x) * exp(-(((t - 8.2) * 1.54) ** 2)),
    );
    c.scale(k, k);
    piece(c, art["lake-canopy"], 15, 130, 88, 157, -37, -149);
    c.restore();
  }
  function shimmer(c, t, x, y, h, w, amount) {
    c.save();
    for (let i = 0; i < amount; i++) {
      const f = (i * 0.381966) % 1;
      const u = x - f * h * 0.23 + w * sin(88 * i) * cos(i * 4.7) + 2 * cos(i + t * 1.9);
      const v = y + h * f + 0.58 * sin(i + t * 1.8);
      const a = (0.5 + 0.5 * cos(27.8 * i + t * (1.8 + 0.79 * cos(i)))) ** 6;
      if (a < 0.02) continue;
      c.globalAlpha = a;
      stroke(c, light, 0.76 + a, u - 3 - a * 3, v, u + 3 + 6 * a, v);
      if (i % 4 === 0) glint(c, u, v, a * (4 + 3 * cos(i)));
    }
    c.restore();
  }
  function dust(c, t, x, y, w, h) {
    c.save();
    for (let i = 0; i < 82; i++) {
      const f = (i * 0.1747 + t * 0.027) % 1;
      const u = x + w * ((i * 0.6321) % 1) + 6 * sin(i + t * 0.5),
        v = y + h * f;
      c.globalAlpha = sin(PI * f) ** 2 * (0.53 + 0.44 * sin(t * 1.3 + i));
      oval(c, u, v, 0.68 + (i % 3) * 0.25, 0.98, light);
    }
    c.restore();
  }
  function ripple(c, x, y, r, a) {
    if (r < 0.1 || a <= 0) return;
    c.save();
    c.globalAlpha *= a;
    for (let i = 0; i < 5; i++) {
      c.lineWidth = i === 0 ? 2.7 : 1.45;
      c.strokeStyle = i === 0 ? "#123655" : i % 2 ? "#fffbc6" : "#83ffe4";
      const phase = i * 2.63;
      c.beginPath();
      c.ellipse(x, y, r * (1 + i * 0.02), r * (0.138 + i * 0.003), 0, phase, phase + (i === 0 ? 6.28 : 2.1));
      c.stroke();
    }
    c.restore();
  }
  function title(c, t, art) {
    c.save();
    c.scale(2, 2);
    c.drawImage(art["lake-gallery"], 0, 0, 960, 540);
    dust(c, t, 357, 18, 558, 267);
    shimmer(c, t, 608, 331, 204, 103, 147);
    const f = (t + 2.42) % 8.4;
    const p = rise(f, 4.4, 5.52) * (1 - rise(f, 5.8, 6.76));
    const x = 701,
      y = 237;
    c.save();
    c.translate(0, 808);
    c.scale(1, -1);
    c.globalAlpha = 0.42;
    bird(c, t, art, x, y, 434, p);
    c.restore();
    for (const [a, b] of [
      [683, 402],
      [779, 389],
    ]) {
      oval(c, a, b + 3, 62, 5, "#122036a1");
      for (let i = 0; i < 2; i++) {
        const q = ((t + 0.034 * a) / 2.75 + i * 0.5) % 1;
        ripple(c, a, b + 3, 27 + 63 * q, 0.92 * (1 - q));
      }
    }
    bird(c, t, art, x, y, 434, p);
    if (f > 5.38) ripple(c, 542, 410, 109 * rise(f, 5.38, 8.3), 1 - rise(f, 5.38, 8.24));
    for (const [a, b, k, angle] of [
      [920, 516, 1.62, -0.29],
      [872, 541, 0.87, -0.39],
      [948, 493, 1.75, 0.04],
      [963, 529, 1.3, -0.18],
      [838, 562, 0.74, 0.12],
      [46, 548, 1.2, 0.3],
      [15, 546, 1.5, 0.18],
    ])
      reeds(c, t, art, a, b, k, angle);
    const g = c.createLinearGradient(0, 0, 526, 0);
    g.addColorStop(0, "#0e1026bc");
    g.addColorStop(0.67, "#0e102684");
    g.addColorStop(1, "#0e102600");
    c.fillStyle = g;
    c.fillRect(0, 0, 526, 540);
    c.restore();
  }
  function sky(c, t, art, w, h, i = 0, focusX = w * 0.5) {
    c.save();
    c.beginPath();
    c.rect(0, 0, w, h);
    c.clip();
    const width = max(w, h * 1.78) * (1.03 + 0.036 * i),
      height = (width * 540) / 960;
    const left = (w - width) * (0.55 + 0.4 * cos(1.72 * i)),
      top = (h - height) * (0.44 + 0.25 * sin(2.3 * i));
    c.save();
    c.translate(left, top);
    c.scale(width / 960, height / 540);
    c.drawImage(art["lake-gallery"], 0, 0, 960, 540);
    shimmer(c, t, 608, 331, 201, 100, 68);
    dust(c, t, 370, 23, 540, 283);
    c.restore();
    c.fillStyle = ["#0c24486b", "#07223e62", "#161b425e", "#062e4669", "#14213c68", "#08284268", "#14263c50"][
      i
    ];
    c.fillRect(0, 0, w, h);
    const g = c.createRadialGradient(focusX, 0.435 * h, 0.05 * h, focusX, 0.435 * h, max(0.49 * w, 0.67 * h));
    g.addColorStop(0, "#0d1e37df");
    g.addColorStop(0.52, "#0d1d38c4");
    g.addColorStop(1, "#0d1e3725");
    c.fillStyle = g;
    c.fillRect(0, 0, w, h);
    c.restore();
  }
  function gate(c, t, img) {
    // The handle stays inside Zavier's hand through the whole turn.
    const pull = rise(t, 0.14, 1.68);
    const angle = -0.32 + 1.19 * pull;
    c.save();
    c.translate(92, 83);
    c.rotate(angle);
    piece(c, img, 516, 3, 112, 111, -56, -55);
    c.restore();
    const x = 92 + 43 * cos(angle),
      y = 83 + 43 * sin(angle);
    c.save();
    c.translate(169, 132);
    c.scale(-0.46, 0.46);
    piece(c, img, 0, 0, 189, 118, -80, -20);
    c.rotate(0.15 - 0.09 * pull);
    c.save();
    c.translate(12, -112);
    c.rotate(0.28 * pull);
    piece(c, img, 0, 197, 116, 108, -61, 197 - 287);
    eye(c, t, 25.3, -39.8, 5.8);
    c.restore();
    piece(c, img, 209, 8, 109, 156, 209 - 260, 8 - 139);
    c.restore();
    const sx = 167 + 3 * pull,
      sy = 94;
    const d = hypot(x - sx, y - sy),
      a = atan2(y - sy, x - sx) - Math.acos(min(1, d / 62));
    const ex = sx + 28 * cos(a),
      ey = sy + 28 * sin(a);
    c.save();
    c.translate(sx, sy);
    c.rotate(a);
    c.scale(0.51, 0.5);
    piece(c, img, 338, 3, 100, 55, 338 - 362, 3 - 30);
    c.restore();
    c.save();
    c.translate(ex, ey);
    c.rotate(atan2(y - ey, x - ex));
    c.scale(hypot(x - ex, y - ey) / 71, 0.48);
    piece(c, img, 450, 8, 63, 46, 39, -23);
    piece(c, img, 339, 62, 93, 47, 339 - 362, 62 - 85);
    c.restore();
    glint(c, x - 4, y - 2, 3.5);
  }
  // Pour in overlapping sheets. Mask the base of a falling sheet until the
  // leading edge reaches the next lip, then let its pool advance sideways.
  function sheet(c, t, x, y, dx, h) {
    if (t <= 0) return;
    const f = clamp(t / 0.53),
      q = rise(t, 0, 0.68);
    c.save();
    c.translate(x, y);
    c.scale(dx, h);
    c.beginPath();
    c.rect(-1, -0.5, 4, 0.5 + f * f);
    c.clip();
    const path = new Path2D(
      "M-.45-.06Q.71-.17 1 .13C1.42 .5 1.14 .76 1.76 1.04L.17 1.08Q.46 .68 .25 .25Q.19 .05-.45 .08Z",
    );
    c.translate(0.17 * (1 - q), 0);
    c.scale(0.49 + 0.51 * q, 1);
    const g = c.createLinearGradient(0, 0, 1.4, 0);
    for (const [p, col] of [
      [0, "#177381"],
      [0.36, "#217e88"],
      [0.49, "#aef4cf"],
      [0.68, "#56cbb2"],
      [0.91, "#95ebce"],
      [1, "#fcffd1"],
    ])
      g.addColorStop(p, col);
    c.fillStyle = g;
    c.fill(path);
    c.clip(path);
    for (let j = 0; j < 25; j++) {
      const r = (j * 0.277 + t * (1.41 + 0.18 * sin(j))) % 1;
      const a = 0.1 + ((j * 0.733) % 1);
      c.save();
      c.translate(a * (0.54 + r * 0.6), r * r);
      c.scale(0.018 + 0.022 * cos(j) ** 2, 0.056 + 0.22 * r);
      shape(c, j % 3 ? "#ffffdeae" : "#127c8899", "M0-.8L.96-.35 1.7 .97-.24 .12Z");
      c.restore();
    }
    c.restore();
  }
  function pool(c, t, x, y, w, last) {
    if (t <= 0) return;
    const run = rise(t, 0, last ? 2.43 : 1.12);
    c.save();
    c.translate(x, y);
    c.scale(0.02 + run, 0.1 + 0.9 * rise(t, 0, last ? 1.75 : 0.9));
    const path = new Path2D(
      last
        ? "M-30-3L5-13 44-12 100-19 146-17 168-21 290-17 324-8 287 13 337 24 297 31 365 55 288 59 217 69 174 62 76 69 84 57 21 50-58 42-16 37-97 24-80 11-53 2Z"
        : "M-38-3L-23-10 19-13 32-9 65-10 100-5 111-1 113 5 81 7 64 5 23 11-17 6-49 8-57 4Z",
    );
    const g = c.createLinearGradient(0, -15, 0, last ? 61 : 10);
    g.addColorStop(0, "#75e3bf");
    g.addColorStop(0.37, "#34b6aa");
    g.addColorStop(0.83, "#1a667a");
    g.addColorStop(1, "#183753");
    c.fillStyle = g;
    c.fill(path);
    c.lineWidth = 1.8;
    c.strokeStyle = "#9cffe1";
    c.stroke(path);
    c.clip(path);
    const h = last ? 90 : 24;
    for (let j = 0; j < (last ? 230 : 53); j++) {
      const u = ((j * 0.3289) % 1) * (w + 72) - 65 + 4 * cos(t * 1.6 + j),
        v = ((j * 0.612) % 1) * h - (last ? 21 : 13);
      stroke(
        c,
        ["#acffe183", "#1142567a", "#fffea968", "#8effcc78"][j % 4],
        0.93 + cos(j) * 0.35,
        u,
        v,
        u + 5 + 21 * sin(7 * j) ** 4,
        v - 0.3,
      );
    }
    c.restore();
  }
  function froth(c, t, x, y) {
    if (t <= 0) return;
    c.save();
    c.translate(x, y);
    c.scale(rise(t, 0, 0.4), rise(t, 0, 0.24));
    for (let i = 0; i < 18; i++) {
      const q = (t * 1.78 + i * 0.286) % 1;
      const u = -5 + sin(i * 36) * (6 + q * 22),
        v = -4 * q * (1 - q) * (6 + 18 * ((i * 0.336) % 1));
      oval(c, u, v, 1.87 * (1 - q) + 0.35, 2.56 * (1 - q) + 0.35, i % 3 ? light : "#64dace");
      oval(c, u * 0.82, sin(i * 17 + t * 5) * 2, 4.7, 1.5, i % 3 ? "#d1ffde" : "#76eacc");
    }
    c.restore();
  }
  function discovery(c, t, art) {
    c.save();
    c.scale(2, 2);
    const zoom = 1 - rise(t, 0, 7.8);
    c.save();
    c.scale(1 + 0.45 * zoom, 1 + 0.45 * zoom);
    c.translate(-24 * zoom, -23 * zoom);
    c.drawImage(art["lake-spring"], 0, 0, 960, 540);
    const catchLight = rise(t, 6.62, 8.38);
    const pivot = rise(t, 5.13, 7.16),
      angle = 0.44 - 0.35 * pivot;
    c.save();
    c.translate(728, 73);
    c.rotate(angle);
    for (const x of [-113, 113]) {
      stroke(c, dark, 5, x, -8, x - 20, -192);
      stroke(c, "#ffc951", 1.8, x + 1, -8, x - 19, -192);
    }
    c.scale(1.46, 1.46);
    piece(c, art["lake-canopy"], 0, 0, 215, 126, -106, -54);
    c.restore();
    if (catchLight > 0) {
      // A second, widening shaft washes the roof above the lower pool.
      c.save();
      c.globalAlpha = 0.72 * catchLight;
      const light = c.createLinearGradient(396, 0, 715, 334);
      light.addColorStop(0, "#ffde6ab3");
      light.addColorStop(0.55, "#ffbd4916");
      light.addColorStop(1, "#ffdc7185");
      shape(c, light, "M693 340L284 0H462L728 342Z");
      shape(c, light, "M704 337L319 0H342L715 338ZM721 338L406 0H420L727 338Z");
      c.translate(366, 0);
      c.scale(1, 0.48);
      glow(c, 0, 0, 167, "#ffc539");
      for (let i = 0; i < 19; i++) {
        const x = 103 * sin(27.8 * i) + 7 * cos(2 * t + i);
        const y = 9 + ((i * 16.38) % 76) + 7 * sin(t * 1.9 + i);
        stroke(c, "#fff4ad99", 2.1 + sin(3 * t + i), x, y, x + 11 + 7 * cos(i), y - 6);
      }
      c.restore();
    }
    dust(c, t, 319, 35, 555, 254);
    c.translate(0, -15 * (1 - zoom));
    c.drawImage(art["lake-sluice"], 0, 0, 960, 420);
    gate(c, t, art["lake-garden"]);
    for (let j = 0; j < 4; j++) {
      const x = 244 + 124 * j,
        y = 174 + 57 * j,
        clock = t - 0.89 - 1.61 * j;
      pool(c, clock - 0.53, x, y, j === 3 ? 349 : 109, j === 3);
      sheet(c, clock, j === 0 ? 211 : x - 18, j === 0 ? 125 : y - 57, j === 0 ? 34 : 21, j === 0 ? 49 : 57);
      froth(c, clock - 0.53, x, y);
      if (clock > 0.6) ripple(c, x + 3, y + 2, 11 + 15 * ((clock - 0.6) % 1), 1 - ((clock - 0.6) % 1));
    }
    c.save();
    c.globalAlpha = rise(t, 5.65, 7.83) * 0.91;
    const beam = c.createLinearGradient(0, 92, 0, 355);
    beam.addColorStop(0, "#fffabd");
    beam.addColorStop(0.52, "#fff48778");
    beam.addColorStop(1, "#ffc82c18");
    c.translate(728, 79);
    c.transform(1, 0, -0.66 * (1 - pivot), 1, 0, 0);
    c.translate(-728, -79);
    shape(c, beam, "M606 75L853 96 739 343 682 343Z");
    shape(c, beam, "M626 77L660 78 702 343 691 343ZM815 90L832 93 725 343 723 343Z");
    glint(c, 721, 153, 14 + 5 * sin(3 * t));
    c.restore();
    if (catchLight > 0) {
      c.save();
      c.globalAlpha = catchLight;
      c.save();
      c.translate(710, 346);
      c.scale(1.24, 0.36);
      glow(c, 0, 0, 90, "#ffbb31");
      glow(c, 0, 0, 50, "#fff49a");
      c.restore();
      shimmer(c, t, 713, 332, 40, 63, 184);
      glint(c, 716, 339, 12 + 14 * exp(-((t - 8.1) ** 2) * 7));
      c.restore();
    }
    for (const [x, y, k, a] of [
      [926, 321, 1.1, 0.11],
      [903, 327, 0.77, -0.17],
      [954, 344, 1.39, 0.21],
      [127, 359, 0.83, 0.16],
      [168, 374, 0.66, -0.17],
      [7, 394, 1.1, 0.03],
      [46, 391, 0.77, 0.26],
    ])
      reeds(c, t, art, x, y, k, a);
    bird(c, t, art, 856, 263, 142, 0.13 + 0.87 * rise(t, 6.45, 7.62) * (1 - rise(t, 8.19, 9.39)));
    c.restore();
    foot(c);
    c.restore();
  }

  const release = 2.45;
  const skips = [
    [3.78, 505, 305],
    [5.21, 683, 273],
    [6.34, 817, 251],
  ];
  function pose(t, frames) {
    let [a, x] = frames[0];
    for (let i = 1; i < frames.length; i++) {
      const [b, y] = frames[i];
      if (t <= b) return x + (y - x) * rise(t, a, b);
      a = b;
      x = y;
    }
    return x;
  }
  function eye(c, t, x, y, r) {
    const blink = 1 - 0.95 * rise(cos(1.49 * t + x), 0.991, 1);
    c.save();
    c.translate(x, y);
    c.scale(r, r * blink);
    shape(c, "#fff3bc", "M-1 .24Q.1-1.68 1 .13Q0 1.7-1 .24Z");
    oval(c, 0.24, 0, 0.6, 0.76, "#14182f");
    oval(c, 0.36, -0.26, 0.19, 0.19, "#ffffde");
    shape(c, "#23172d", "M-1.27 .1Q0-2.2 1.16.1Q0-1.44-1.27 .1Z");
    c.restore();
  }
  function noor(c, t, img) {
    c.save();
    c.translate(65, 151);
    piece(c, img, 351, 121, 144, 225, 351 - 428, 121 - 142);
    c.rotate(0.06 + 0.023 * sin(t * 1.83) + 0.17 * rise(t, 6.85, 7.9));
    c.scale(-1, 1);
    piece(c, img, 120, 199, 122, 113, 120 - 174, 199 - 291);
    c.scale(-1, 1);
    eye(c, t, 23, -37.5, 5.4);
    if (t > 7.28 && t < 8.53) {
      c.save();
      c.translate(32, -17);
      c.scale(1, rise(t, 7.28, 7.6) * (1 - rise(t, 8.14, 8.53)) * (0.7 + 0.28 * cos(18 * t)));
      shape(c, "#802234", "M-6-2Q2 0 6-1Q5 7-6-2Z");
      c.restore();
    }
    c.restore();
  }
  function child(c, t, img) {
    const joy = rise(t, 6.4, 7.19);
    let jump = 0,
      speak = 0;
    for (const [hit] of skips) {
      jump += exp(-(((t - hit - 0.22) * 6.3) ** 2));
      speak += exp(-(((t - hit - 0.32) * 5.1) ** 2));
    }
    c.save();
    c.translate(115 + 5 * joy, 267 - 10 * jump - 7 * joy);
    piece(c, img, 495, 171, 104, 172, 495 - 545, 171 - 190);
    c.save();
    c.rotate(0.06 + 0.1 * jump - 0.14 * joy + 0.46 * rise(t, 8.79, 9.92));
    c.scale(-1, 1);
    piece(c, img, 250, 198, 96, 94, 250 - 293, 198 - 274);
    c.scale(-1, 1);
    eye(c, t, 15.8, -26.8, 6.6);
    c.save();
    c.translate(22, -14.5);
    c.scale(1, 0.34 + 1.26 * speak + 0.6 * joy);
    shape(c, "#561b2d", "M-6-2Q-2 2 6-1Q3 10-6-2Z");
    shape(c, "#ffe9a6", "M-5-2Q0 1 6-1Q1 3-5-2Z");
    c.restore();
    c.restore();
    // A pin through the sleeve, a second through the mitten. The fingers
    // unfold one by one, just after the child hears each splash.
    const up = rise(t, 3.58, 4.16) * (1 - 0.47 * rise(t, 8.62, 9.85));
    const handX = 42 + 34 * up + 20 * rise(t, 8.62, 9.85),
      handY = 44 - 61 * up - 6 * jump;
    const elbowX = 3 + 34 * up,
      elbowY = 62 - 21 * up;
    c.save();
    c.translate(-14, 24);
    c.rotate(atan2(elbowY - 24, elbowX + 14));
    c.scale(hypot(elbowY - 24, elbowX + 14) / 49, 0.96);
    piece(c, img, 0, 128, 93, 51, -21, -25);
    c.restore();
    c.save();
    c.translate(elbowX, elbowY);
    c.rotate(atan2(handY + 10 - elbowY, handX - 7 - elbowX));
    c.scale(hypot(handY + 10 - elbowY, handX - 7 - elbowX) / 54, 0.98);
    piece(c, img, 97, 128, 85, 51, -20, -25);
    c.restore();
    c.lineCap = "round";
    c.lineJoin = "round";
    c.translate(handX, handY);
    c.rotate(0.93 - 0.62 * up + 0.11 * jump);
    for (const [x, a, h, index] of [
      [6, 0.32, 24, 0],
      [-1, -0.09, 28, 1],
      [-8, -0.44, 22, 2],
    ]) {
      const q = rise(t, skips[index][0] + 0.07, skips[index][0] + 0.31);
      if (q <= 0) continue;
      stroke(c, "#34172e", 10, x, -2, x + q * h * sin(a), -2 - q * h * cos(a));
      stroke(c, "#ffae51", 6.3, x, -2, x + q * h * sin(a), -2 - q * h * cos(a));
    }
    shape(c, "#331a30", "M-15 1Q-18-10-8-10L8-10 12-4Q19-12 21-5L14 9 2 18-11 13Z");
    shape(c, "#ee813e", "M-13 1Q-15-9-5-8L9-8 11-1 18-6 13 6 3 16-9 10Z");
    shape(c, "#ffae51", "M-11-1L-11-8 10-8 9-1 16-5 9 6-2 9Z");
    stroke(c, "#a5322b", 1.6, -2, 3, 8, 0);

    c.restore();
  }
  // Joint angles are in page space, including the wrist. Evaluate the same
  // chain at the release frame to get the start of the first free arc.
  function throwPose(t) {
    const drop = 28 * rise(t, 0.92, 1.99) * (1 - rise(t, 2.43, 3.86));
    const lean = pose(t, [
      [0, 0.03],
      [0.85, 0.12],
      [1.99, -0.1],
      [2.52, 0.4],
      [2.8, 0.45],
      [3.77, 0.18],
      [6.32, 0.09],
      [7.46, -0.07],
    ]);
    const upper = pose(t, [
      [0, 0.97],
      [0.86, 0.85],
      [2.03, 2.24],
      [2.57, 0.02],
      [2.83, -0.23],
      [3.69, 0.48],
      [6.21, 0.79],
      [7.14, 0.42],
      [8.2, 0.93],
    ]);
    const fore = pose(t, [
      [0, -0.85],
      [0.83, -1.02],
      [2.05, 1.63],
      [2.62, -0.29],
      [2.84, -0.49],
      [3.62, 0.12],
      [6.28, 0.36],
      [7.12, -0.89],
      [8.3, -0.46],
    ]);
    const sx = 234 - 7 * cos(lean) + 79 * sin(lean),
      sy = 238 + drop - 7 * sin(lean) - 79 * cos(lean);
    const ex = sx + 55 * cos(upper),
      ey = sy + 55 * sin(upper);
    const wx = ex + 55 * cos(fore),
      wy = ey + 55 * sin(fore);
    const hand = fore * 0.62 - 0.1;
    return {
      drop,
      lean,
      upper,
      fore,
      hand,
      sx,
      sy,
      ex,
      ey,
      wx,
      wy,
      x: wx + 26 * cos(hand) + 14 * sin(hand),
      y: wy + 26 * sin(hand) - 14 * cos(hand),
    };
  }
  function zavier(c, t, img) {
    const p = throwPose(t);
    c.save();
    c.translate(234, 328);
    c.scale(1, 1 - p.drop / 90);
    piece(c, img, 0, 0, 189, 118, -80, -110);
    c.restore();
    c.save();
    c.translate(234, 238 + p.drop);
    c.rotate(p.lean);
    c.save();
    c.translate(11, -111);
    c.rotate(
      0.19 -
        p.lean * 0.76 +
        0.18 * rise(t, 0.1, 1.1) -
        0.23 * rise(t, 1.17, 2.08) -
        0.22 * rise(t, 6.38, 7.27) +
        0.21 * rise(t, 8.55, 9.61),
    );
    piece(c, img, 0, 197, 116, 108, -61, 197 - 287);
    eye(c, t, 25.3, -39.8, 5.8);
    if (t > 6.4) {
      const q =
        rise(t, 6.4, 7.31) * (1 - 0.5 * rise(t, 8.5, 8.66) * (1 - rise(t, 9, 9.5)) * (1 + sin(14 * t)));
      c.save();
      c.translate(31, -21.5);
      c.scale(1, q);
      shape(c, "#541a27", "M-7-4Q0 0 7-4Q4 10-7-4Z");
      shape(c, "#fff0bf", "M-7-4Q0 0 7-4Q2 2-7-4Z");
      c.restore();
    }
    c.restore();
    piece(c, img, 209, 8, 109, 156, 209 - 260, 8 - 139);
    c.restore();
    c.save();
    c.translate(p.sx, p.sy);
    c.rotate(p.upper);
    piece(c, img, 338, 3, 100, 55, 338 - 362, 3 - 30);
    c.restore();
    c.save();
    c.translate(p.wx, p.wy);
    c.rotate(p.hand);
    const open = t >= release;
    piece(c, img, 450, open ? 62 : 8, 63, 46, -16, -23);
    c.restore();
    c.save();
    c.translate(p.ex, p.ey);
    c.rotate(p.fore);
    piece(c, img, 339, 62, 93, 47, 339 - 362, 62 - 85);
    c.restore();
  }
  function flight(t) {
    if (t < release) return throwPose(t);
    const start = throwPose(release);
    let a = release,
      x = start.x,
      y = start.y;
    for (let j = 0; j < skips.length; j++) {
      const [b, u, v] = skips[j];
      if (t <= b) {
        const f = clamp((t - a) / (b - a));
        return { x: x + (u - x) * f, y: y + (v - y) * f - 4 * [19, 74, 45][j] * f * (1 - f) };
      }
      a = b;
      x = u;
      y = v;
    }
    return { x, y };
  }
  function stone(c, t) {
    if (t > skips[2][0]) return;
    const { x, y } = flight(t);
    const f = clamp((t - release) / 3.9);
    if (t > release) {
      const a = flight(max(release, t - 0.23)),
        b = flight(max(release, t - 0.07));
      stroke(c, "#fff8c57a", 1.72, a.x, a.y, b.x, b.y);
      stroke(c, light, 2.3, b.x, b.y, x, y);
      const level = t < skips[0][0] ? 305 : skips[0][2] - (x - skips[0][1]) * 0.173;
      oval(c, x, level + (level - y) * 0.73, 11 - 4 * f, 1.86, "#10314db3");
    }
    c.save();
    c.translate(x, y);
    c.rotate(-0.18 + 0.12 * sin(24 * max(0, t - release)));
    c.scale(1 - 0.32 * f, 1 - 0.32 * f);
    glow(c, 0, 0, 20, "#ffcd68");
    shape(c, "#111c36", "M-17 0Q-10-9 11-6Q21-5 17 3Q8 10-15 6Z");
    shape(c, "#83929b", "M-15 0Q-8-8 10-5Q19-4 15 2Q5 6-13 4Z");
    shape(c, "#fff3bf", "M-15 0Q-7-8 11-5L16-2 3-3-13 2Z");
    glint(c, 10, -4, 3.7 + 2 * cos(7 * t));
    c.restore();
  }
  function splash(c, t, x, y, k) {
    if (t < 0) return;
    for (let i = 0; i < 3; i++) {
      const q = clamp((t - i * 0.24) / (5.6 - i * 0.3));
      ripple(c, x, y, (7 + 148 * (1 - (1 - q) ** 2)) * k, (1 - q) ** 1.27 * rise(q, 0, 0.03));
    }
    if (t > 1.68) return;
    c.save();
    c.translate(x, y);
    c.scale(k, k);
    const surge = rise(t, 0, 0.18) * (1 - rise(t, 0.18, 0.91));
    c.save();
    c.scale(0.44 + 0.56 * rise(t, 0, 0.77), surge);
    shape(
      c,
      "#b2ffe2",
      "M-48 0Q-18-5-44-29Q-16-17-20-28L-29-54Q-9-32-8-15L-2-35 3-18Q10-38 36-52L18-19 45-35 27-10 59 0Z",
    );
    shape(c, "#fffbd0", "M-36 1Q-9-8-33-27L-13-16-26-47Q-9-28-3-10L2-27 6-16 30-48 13-8 43-31 23-4 47 2Z");
    shape(c, "#35b5b0", "M-29-2L-17-8-13-3-8-18 4-6 17-17 11-4 36-2 12 4Z");
    c.restore();
    for (let j = 0; j < 32; j++) {
      const q = t / (0.58 + 0.94 * ((j * 0.4287) % 1));
      if (q > 1) continue;
      const u = (19 + 76 * sin(j * 4.2)) * q,
        v = -4 * q * (1 - q) * (15 + 57 * ((j * 0.7221) % 1));
      const r = (1 + 2.4 * (0.5 + 0.5 * cos(j))) * (1 - q * q);
      oval(c, u, v, r, r * 1.48, j % 3 ? "#ffffdb" : "#8affdf");
      if (j % 6 === 0) glint(c, u, v, r * 2.6);
    }
    glint(c, 3, -5, 19 * exp(-7 * t));
    c.restore();
  }
  function ending(c, t, art) {
    c.save();
    c.scale(2, 2);
    c.save();
    const zoom = 1 - rise(t, 1.11, 5.87) + 0.24 * rise(t, 7.08, 10.24);
    c.scale(1 + 0.31 * zoom, 1 + 0.31 * zoom);
    c.translate(-2 * zoom, -15 * zoom);
    c.drawImage(art["lake-cove"], 0, 0, 960, 540);
    dust(c, t, 326, 0, 612, 194);
    shimmer(c, t, 675, 222, 182, 81, 92);
    for (const [x, y, k, a] of [
      [17, 403, 0.82, 0.21],
      [61, 433, 0.49, -0.23],
      [11, 347, 1.45, -0.32],
      [375, 357, 0.48, 0.19],
      [355, 350, 0.74, 0.45],
      [933, 322, 0.83, -0.24],
      [963, 331, 1.17, -0.06],
    ])
      reeds(c, t, art, x, y, k, a);
    const sheet = art["lake-garden"];
    noor(c, t, sheet);
    zavier(c, t, sheet);
    child(c, t, sheet);
    for (let i = 0; i < 3; i++) {
      const [hit, x, y] = skips[i];
      splash(c, t - hit, x, y, 1 - 0.11 * i);
    }
    stone(c, t);
    c.restore();
    foot(c);
    c.restore();
  }
  return { title, sky, discovery, ending, bird };
})();
