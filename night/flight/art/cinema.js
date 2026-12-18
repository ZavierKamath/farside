// Each shot can be scrubbed directly. Project the finished painting with
// nearest neighbours, including the one-pixel threads on the flight train.
var { drawArrival, drawPhotograph } = (() => {
  const { sin, cos, exp, abs, min, max, round, floor } = Math;
  const ink = "#190f2c",
    ivory = "#ffface";
  let frame, p;
  function begin() {
    if (!frame) {
      frame = document.createElement("canvas");
      frame.width = 960;
      frame.height = 540;
      p = frame.getContext("2d");
      p.imageSmoothingEnabled = false;
    }
    p.save();
  }
  function show(c) {
    p.restore();
    c.save();
    c.imageSmoothingEnabled = false;
    c.drawImage(frame, 0, 0, 1920, 1080);
    c.restore();
  }
  function ease(t) {
    const f = min(1, max(0, t));
    return f * f * (3 - 2 * f);
  }
  function seed(i) {
    const s = sin(i * 9.31 + 4.71) * 18129;
    return s - floor(s);
  }
  function rect(x, y, w, h, color) {
    p.fillStyle = color;
    p.fillRect(round(x), round(y), round(w), round(h));
  }
  function thread(x, y, a, b, color, w = 1) {
    const n = max(abs(x - a), abs(y - b), 1);
    for (let i = 0; i <= n; i++) rect(x + ((a - x) * i) / n, y + ((b - y) * i) / n, w, w, color);
  }
  function light(x, y, w, h, color, power) {
    p.save();
    p.translate(x, y);
    p.scale(w, h);
    const g = p.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0, color);
    g.addColorStop(0.33, color + "70");
    g.addColorStop(1, color + "00");
    p.globalAlpha *= power;
    p.fillStyle = g;
    p.fillRect(-1, -1, 2, 2);
    p.restore();
  }
  function glint(x, y, r, color) {
    const n = round(r);
    rect(x, y - n, 1, 2 * n + 1, color);
    rect(x - n, y, 2 * n + 1, 1, color);
    if (n > 3) rect(x - 1, y - 1, 3, 3, color);
  }

  function silk(t, art, close) {
    const wind = drawFlight.drift;
    const wake = wind(t * 0.41, 39) - wind(t * 0.41 - 0.18, 39);
    const brake = max(0, t - 2.75);
    const impulse = exp(-brake * 1.4) * sin(4.9 * brake);
    const rock = 0.017 * wake + 0.1 * (1 - close) - 0.048 * impulse;
    const swing = 13 * impulse - 12 * (1 - close) - 5 * wake;
    const scale = 0.35 + 0.66 * close;
    p.save();
    p.translate(
      round(155 + 119 * close + 5 * wind(t * 0.17, 16)),
      round(111 + 137 * close - 36 * (1 - exp(-brake * 1.08)) + 3 * wind(t * 0.21, 71)),
    );
    p.scale(scale, scale);
    p.rotate(rock);
    for (const side of [-1, 1]) {
      for (const [x, y, a] of [
        [75, 31, 29],
        [49, 68, 29],
        [15, 105, 15],
      ]) {
        thread(side * x, y, side * a + swing, 151, ink, 3);
        thread(side * x + 2, y, side * a + swing + 2, 151, "#ffcf65");
      }
    }
    // In the thin air the two lengths of silk carry different waves.
    for (let j = 0; j <= 1; j++) {
      const length = j ? 192 : 148;
      for (let i = length; i > 0; i--) {
        const u = i / length,
          phase = i * 0.081 - 4.8 * t + j;
        const v = u * (15 * wind(phase, 42) + 4 * wind(phase * 2.3, 37) + swing * 0.65);
        const x = -i + swing,
          y = 130 - 11 * j + v - 12 * u;
        const h = 3 + 3 * cos(phase * 0.52) ** 2 + j * 2;
        rect(x, y, 2, h + 3, ink);
        rect(x, y + 1, 1, h, i % 40 < 4 ? ivory : j ? "#f13c21" : "#ffad17");
        rect(x, y + 1, 1, 1, j ? "#ffae20" : ivory);
      }
    }
    p.drawImage(art["cinema-envelope"], -104, -117);
    const burn = 0.19 + 0.84 * ease((t - 2.08) * 11) * ease((2.69 - t) * 8) + 0.08 * wind(t * 17);
    p.save();
    p.globalCompositeOperation = "lighter";
    light(0, 103, 61, 83, "#ff5a13", 0.62 * burn);
    light(0, 125, 28, 27, "#ffb225", 0.9 * burn);
    p.restore();
    for (let j = -8; j <= 8; j++) {
      const h = (18 - abs(j) * 1.6) * burn + 3 * sin(t * 17 + j);
      rect(j, 125 - h, 1, h + 10, "#ff7a0f");
      rect(j, 131 - h, 1, h + 3, ivory);
    }
    thread(-18, 133, 17, 133, ink, 4);
    thread(-18, 134, 17, 134, "#ec671f");
    thread(0, -112, 0, -133, ink, 3);
    rect(-3, -135, 9, 7, ink);
    rect(-1, -134, 5, 4, "#f13227");
    const beacon = (0.5 + 0.5 * cos(3.05 * t)) ** 13;
    light(1, -132, 17, 17, "#ff5a21", beacon);
    if (beacon > 0.12) glint(1, -132, 7 * beacon, ivory);
    p.translate(round(swing), 168);
    p.rotate(-rock - swing * 0.006);
    p.drawImage(art["cinema-camera"], -50, -30);
    const catchlight = exp(-((t - 3.41) ** 2) * 9);
    light(20, -2, 13, 13, "#87ffea", 0.8 * catchlight);
    if (catchlight > 0.07) glint(20, -2, 8 * catchlight, "#e5ffff");
    p.restore();
  }

  function drawArrival(c, t, art) {
    begin();
    t = max(0, t);
    const drop = 1 - exp(-t / 2.35);
    const close = 1 - exp(-t / 1.96);
    const tilt = round(94 * drop);
    const drift = round(12 * (1 - drop));
    p.save();
    p.translate(drift, -tilt);
    p.drawImage(art["cinema-orbit"], -20, 0);
    for (let i = 0; i < 73; i++) {
      const x = 292 + 681 * seed(i),
        y = 260 * seed(i + 99);
      const k = (0.5 + 0.5 * cos(0.7 * t + i * 3.79)) ** 9;
      p.globalAlpha = k * 0.85;
      if (k > 0.03) glint(x, y, (i % 8 === 3 ? 4 : 1) * k, ivory);
    }
    p.globalAlpha = 1;
    for (let y = 0; y < 384; y += 3) {
      const offset = round(32 * sin(t * 0.19 + 0.016 * y) + 9 * cos(0.43 * t - y * 0.06));
      p.drawImage(art["cinema-jets"], 95 - offset, y, 1000, 3, -20, y + 140, 1000, 3);
    }
    p.drawImage(
      art["cinema-anvils"],
      -110 + round(17 * drawFlight.drift(t * 0.06, 71) + 64 * (1 - drop)),
      90 + round(130 * (1 - drop)),
    );
    p.drawImage(art["cinema-valleys"], -68, 365);
    p.globalCompositeOperation = "lighter";
    for (let i = 0; i < 120; i++) {
      const y = 462 + 169 * seed(i),
        k = (y - 462) / 169;
      const x = 449 + (seed(i + 51) - 0.5) * (10 + k * 92);
      const pulse = (0.5 + 0.5 * cos(2.9 * t + i)) ** 6;
      if (pulse > 0.05) {
        p.globalAlpha = 0.9 * pulse;
        rect(x, y, 3 + 11 * seed(i + 24), 1, "#ffe36a");
      }
    }
    p.globalAlpha = 1;
    p.globalCompositeOperation = "source-over";
    p.drawImage(art["cinema-buttes"], -68 + round(28 * (1 - drop)), 365 + round(99 * (1 - drop)));
    p.globalCompositeOperation = "lighter";
    light(449, 418, 237, 121, "#ff862b", 0.28);
    light(449, 422, 227, 3, "#ffcb62", 0.39 + 0.08 * cos(t * 0.91));
    p.restore();
    p.drawImage(
      art["cinema-trade"],
      -180 + round(41 * drawFlight.drift(t * 0.09, 12) + 93 * (1 - drop)),
      310 - tilt + round(204 * (1 - drop)),
    );
    // Sunset light runs along the ice left by a falling grain of dust.
    for (let i = 0; i < 2; i++) {
      const phase = (t + 5.6 * i + 12.1) % 14.7;
      if (phase > 1.6) continue;
      const fade = ease(phase * 3) * ease((1.6 - phase) * 1.5);
      for (let j = 0; j < 87; j++) {
        const x = 612 + 201 * i - phase * 210 + j;
        const y = 12 + 41 * i + phase * 87 - j * 0.414;
        p.globalAlpha = fade * (1 - j / 87) ** 2;
        if (!j) glint(x, y, 2, ivory);
        rect(x, y, 1, 1, j < 14 ? ivory : "#ffaf8c");
      }
      p.globalAlpha = 1;
    }
    // Twilight is darkest behind the title.
    light(773, 109, 426, 295, "#090c24", 0.98);
    light(746, 194, 413, 194, "#110d29", 0.92);
    light(510, 175, 224, 135, "#170e2b", 0.71);
    silk(t, art, close);
    show(c);
  }

  function reflection(t, art) {
    const mirror = art["cinema-mirror"];
    for (let y = 0; y < 616; y++) {
      const wave = 0.85 * sin(y * 0.36 - t * 0.94) + 0.54 * cos(y * 0.87 + t * 0.61);
      const x = round(1.44 * wave + 0.69 * sin(y * 2.96 - t * 1.71));
      p.drawImage(mirror, 0, y, 1056, 1, x - 48, y - 38, 1056, 1);
    }
    for (let i = 0; i < 608; i++) {
      const a = seed(i + 77),
        b = seed(i + 15);
      const hot = i < 275;
      const phase = t * (1.39 + b) + i * 7.31;
      const k = (0.5 + 0.5 * cos(phase)) ** 4;
      if (k < 0.04) continue;
      const y = hot ? 124 + a * 145 : 113 + a * 294;
      const x = (hot ? 676 - 0.49 * y + (b - 0.5) * 107 : 143 + b * 431) + 3 * sin(phase);
      p.globalAlpha = k * (hot ? 0.74 : 0.26);
      rect(x, y, 1 + seed(i + 42) * (hot ? 11 : 6), 1, hot ? "#fff799" : "#92d5fc");
      if (hot && i % 14 === 0 && k > 0.6) glint(x, y, k * 3, ivory);
    }
    p.globalAlpha = 1;
    for (const [x, y] of [
      [279, 265],
      [375, 299],
      [420, 333],
      [239, 335],
      [354, 201],
      [297, 321],
    ]) {
      const pulse = 0.56 + 0.42 * sin(t * 1.07 + x);
      light(x, y, 9, 9, "#5fb9ff", 0.53 * pulse);
      p.globalAlpha = pulse;
      glint(x, y, 2.5 * pulse, "#ffebce");
      p.globalAlpha = 1;
    }
    p.drawImage(art["cinema-caldera"], -48, -38);
    // The shadow of the camera leads the gas bag across the gold.
    p.save();
    p.translate(445 + t * 17.1, 272 - t * 7.5);
    p.rotate(-0.67 + 0.03 * sin(t));
    p.globalAlpha = 0.79;
    p.drawImage(art["cinema-shadow"], -48, -55);
    p.restore();
  }

  function drawPhotograph(c, t, art) {
    begin();
    const shutter = 7.8;
    const clock = min(shutter, max(0, t));
    const settle = ease(clock / shutter);
    const gap = ease((clock + 0.64) / 7.9);
    p.save();
    p.translate(480 + round(34 * (1 - settle)), 270 - round(24 * (1 - settle)));
    const size = 1 + 0.076 * settle;
    p.scale(size, size);
    p.translate(-480, -270);
    reflection(clock, art);
    p.restore();

    // Veils of ice above the deep cloud heads catch the last sunlight.
    for (const side of [-1, 1]) {
      p.save();
      if (side > 0) {
        p.translate(960, 0);
        p.scale(-1, 1);
      }
      const name = side > 0 ? "cinema-east" : "cinema-west";
      // The near bank streams past the camera first. The farther one
      // barely moves until the wind peels back its lower, sunlit edge.
      const west = side < 0;
      const depart = west ? 1 - (1 - min(clock / 6.35, 1)) ** 1.8 : ease((clock - 1.53) / 6.05);
      const drift = (west ? 508 : 471) * depart + 29 * settle;
      const x = -90 - drift + side * 18;
      const y = west ? -115 - 192 * depart : -207 + 261 * depart;
      p.globalAlpha = 0.66 - 0.43 * gap;
      p.drawImage(art["cinema-veil"], round(189 - drift * 0.84), round(y + 164 + 62 * side));
      p.globalAlpha = 1;
      // Shear increases with the difference in height between the lobes.
      for (let j = 0; j < 830; j += 5) {
        const wind =
          18 * drawFlight.drift(j * 0.012 + clock * 0.51, west ? 92 : 6) + (j - 360) * 0.19 * depart;
        p.drawImage(art[name], 0, j, 830, 5, round(x + wind), round(y + j), 830, 5);
      }
      p.globalAlpha = 0.54 - 0.41 * gap;
      p.drawImage(art["cinema-veil"], round(146 - drift * 1.08), round(y + 127 - 136 * side));
      p.restore();
    }
    light(639, 28, 389, 186, "#ff9c3a", 0.27 * gap);
    const f = p.createLinearGradient(0, 345, 0, 540);
    for (const [stop, alpha] of [
      [0, "00"],
      [0.26, "38"],
      [0.52, "ba"],
      [0.77, "f0"],
      [1, "ff"],
    ])
      f.addColorStop(stop, "#0a091a" + alpha);
    rect(0, 345, 960, 195, f);
    const flash = ease((t - shutter + 0.1) / 0.1) * exp(-max(0, t - shutter) * 6);
    p.globalAlpha = 0.88 * flash;
    rect(0, 0, 960, 540, "#fff8dc");
    show(c);
  }
  return { drawArrival, drawPhotograph };
})();
