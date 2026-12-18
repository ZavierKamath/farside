// Instruments are drawn on the pixel film; set type only after enlargement.
const drawFlight = (() => {
  const { abs, min, max, round, floor, sin, exp } = Math;
  const ink = "#181127",
    paper = "#fff3cd",
    aqua = "#74ffeb",
    hot = "#ff8c6c",
    amber = "#ffcb60";
  const clamp = (v, a = 0, b = 1) => min(b, max(a, v)),
    fract = (x) => x - floor(x),
    seed = (n) => fract(sin(n * 239.47 + 2) * 9943.5);
  const frame = document.createElement("canvas");
  frame.width = 600;
  frame.height = 480;
  const p = frame.getContext("2d");
  p.imageSmoothingEnabled = false;
  function rect(x, y, w, h, color) {
    p.fillStyle = color;
    p.fillRect(round(x), round(y), round(w), round(h));
  }
  function stitch(x, y, a, b, color, w = 1) {
    const d = max(abs(x - a), abs(y - b), 1);
    for (let i = 0; i <= d; i++) rect(x + ((a - x) * i) / d, y + ((b - y) * i) / d, w, w, color);
  }
  function light(x, y, r, col, strength) {
    if (strength <= 0) return;
    const g = p.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, col);
    g.addColorStop(1, col + "00");
    p.save();
    p.globalAlpha *= clamp(strength);
    rect(x - r, y - r, 2 * r, 2 * r, g);
    p.restore();
  }
  function glint(x, y, r, col) {
    rect(x - r, y, 2 * r + 1, 1, col);
    rect(x, y - r, r > 4 ? 2 : 1, 2 * r + 1, col);
  }
  function key(t, poses) {
    for (let i = 1; i < poses.length; i++) {
      const [at, value] = poses[i],
        [before, prior] = poses[i - 1];
      if (t <= at) return prior + (value - prior) * clamp((t - before) / (at - before));
    }
    return poses.at(-1)[1];
  }
  function text(c, x, y, msg, col = paper, size = 23, align = "center", maxWidth) {
    const scale = c.canvas.clientWidth > 0 && c.canvas.clientWidth < 650 ? 1.14 : 1;
    const px = Math.min(36, Math.round(size * scale));
    c.font = `${px}px Code`;
    if (maxWidth) {
      const width = c.measureText(msg).width;
      if (width > maxWidth) c.font = `${Math.floor((px * maxWidth) / width)}px Code`;
    }
    c.textAlign = align;
    c.lineWidth = 6;
    c.lineJoin = "round";
    c.strokeStyle = "#150c20cb";
    c.strokeText(msg, x, y);
    c.fillStyle = col;
    c.fillText(msg, x, y);
  }
  function line(c, points, color, width = 2) {
    c.strokeStyle = color;
    c.lineWidth = width;
    c.beginPath();
    for (const [x, y] of points) c.lineTo(x, y);
    c.stroke();
  }
  function show(c) {
    c.imageSmoothingEnabled = false;
    c.drawImage(frame, 0, 0, 1200, 960);
  }
  // Weather advects through a length of silk. Adjacent control samples set
  // velocity at each knot, so even a very long moving hold has no loop seam.
  function drift(t, s = 0) {
    const j = floor(t),
      f = fract(t),
      v = (n) => seed(n + s) * 2 - 1;
    const [a, b, c, d] = [v(j - 1), v(j), v(j + 1), v(j + 2)];
    return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)));
  }
  function balloon(t, x, y, scale, fire, lean, swing, art, flash) {
    p.save();
    p.translate(round(x), round(y));
    p.scale(scale, scale);
    p.rotate(lean);
    for (const sign of [-1, 1])
      for (const [a, b, h] of [
        [80, 26, 28],
        [47, 62, 22],
        [16, 100, 10],
      ]) {
        stitch(sign * a, b, sign * h + swing, 152, ink, 4);
        stitch(sign * a + 1, b, sign * h + swing + 1, 152, "#ffd273", 2);
      }
    for (let i = 156; i >= 0; i--) {
      const k = i / 156,
        s = t * 5.15 - i * 0.074,
        f = 10 * drift(s) + 3 * drift(s * 2.47, 504) + swing * 0.58,
        h = (1 - k) * swing;
      rect(-i + h, 133 - (8 + f) * k, 2, 9, ink);
      rect(-i + h, 134 - (8 + f) * k, 2, 6, i % 28 < 4 ? paper : "#f14528");
      if (i < 117) rect(-i + h, 139 + (6 - f * 0.78) * k, 2, 3, "#ffb923");
    }
    p.drawImage(art["cinema-envelope"], -104, -117);
    stitch(0, -114, 0, -130, ink, 4);
    rect(-4, -133, 11, 7, ink);
    rect(-2, -132, 7, 4, "#fc5531");
    const beacon = t % 3.76;
    if (beacon < 0.12 || (beacon > 0.23 && beacon < 0.3)) glint(0, -130, 7, paper);
    const flame = 0.09 + fire * 0.91;
    p.save();
    p.globalCompositeOperation = "lighter";
    light(0, 106, 100, "#ff5619", flame);
    light(0, 126, 39, "#ffee92", flame);
    p.restore();
    for (let i = -9; i <= 9; i++) {
      const h = (35 - abs(i) * 2.2) * flame * (0.68 + 0.45 * seed(floor(t * 19) + i));
      rect(i, 132 - h, 2, h + 3, "#ff721a");
      if (abs(i) < 6) rect(i, 135 - h * 0.8, 2, h * 0.8 + 2, paper);
    }
    rect(-17, 135, 36, 5, ink);
    rect(-15, 135, 31, 2, "#ffb132");
    p.translate(swing, 169);
    p.rotate(-lean - swing * 0.007);
    p.drawImage(art["cinema-camera"], -50, -30);
    light(18, 0, 105, "#efffff", flash);
    if (flash > 0.1) glint(18, 0, 42 * flash, "#ffffff");
    p.restore();
  }
  function windArrow(x, y, w, t, scale = 1, tint = paper) {
    const sign = Math.sign(w);
    if (!sign) return;
    for (let j = 0; j < 5; j++) {
      const q = fract(t * (0.78 + seed(j) * 0.4) + seed(j + 8));
      p.globalAlpha = 0.7 * clamp(min(q, 1 - q) * 5);
      const dx = (j - 2) * 4 * scale,
        dy = (q - 0.5) * 49 * scale * sign;
      stitch(x + dx, y + dy, x + dx - 1, y + dy + sign * 6 * scale, tint);
    }
    p.globalAlpha = 1;
    for (let j = 0; j < abs(w); j++)
      for (const side of [-1, 1]) {
        const yy = y + sign * (7 - j * 11) * scale;
        stitch(x + scale * side * 7, yy - 8 * sign * scale, x, yy, ink, 3);
        stitch(x + scale * side * 7, yy - 8 * sign * scale, x, yy, tint, 2);
      }
  }
  // Mirror at each selvage, even when the camera has been open for hours.
  function bank(asset, travel, y, w, h) {
    const offset = round(fract(travel / (2 * w)) * 2 * w);
    for (let j = 0; j < 3; j++) {
      const x = j * w - offset;
      if (x + w < 0 || x > 600) continue;
      p.save();
      p.translate(j % 2 ? x + w : x, y);
      if (j % 2) p.scale(-1, 1);
      p.drawImage(asset, 0, 0, w, h);
      p.restore();
    }
  }
  function world(i, t, art) {
    const scud = i === 2 || i === 6,
      horizon = [307, 297, 320, 347, 266, 313, 270][i];
    rect(0, 0, 600, 480, "#100e1c");
    if (i === 0 || i === 4 || i === 6) p.drawImage(art["cinema-orbit"], -68, -53 + i * 2, 810, 530);
    else p.drawImage(art["winds-saturn"], [-65, -224, -110, -23, -60, -175, -85][i], horizon - 360, 840, 435);
    bank(art["winds-silk"], 104 + t * 3.7, horizon - 361, 840, 360);
    bank(
      art["cinema-anvils"],
      [390, 153, 45, 638, 244, 440, 58][i] + t * 2.8,
      horizon - (scud ? 270 : 206),
      850,
      315,
    );
    p.drawImage(art["cinema-valleys"], -128, horizon - 43, 858, 246);
    bank(art["cinema-buttes"], [100, 389, 24, 90, 415, 227, 403][i], horizon - 45, 903, 266);
    bank(art["cinema-trade"], 245 + t * 5, scud ? 191 : 263, 960, 312);
    rect(
      0,
      0,
      600,
      480,
      ["#f6ae5124", "#ff59421c", "#32193c9a", "#d032241c", "#643d8553", "#e1553f38", "#171443a1"][i],
    );
    if (scud) {
      const s = (t + 2.3) % 14.7;
      const strength = key(s, [
        [0, 0],
        [0.08, 1],
        [0.16, 0],
        [0.34, 0],
        [0.36, 0.48],
        [0.66, 0],
        [8.1, 0],
        [8.16, 0.6],
        [8.32, 0],
        [14.7, 0],
      ]);
      light(s < 4 ? 533 : 122, 157, 224, "#dfb5ff", strength * 0.77);
    }
    for (let j = 0; j < 85; j++) {
      const r = seed(j + 982),
        v = fract(seed(j + 45) + t * (0.07 + r * 0.16)),
        x = 663 - v * 750,
        y = 8 + seed(j + 285) * 340;
      p.globalAlpha = (0.24 + 0.35 * r) * clamp(v * 9) * clamp((1 - v) * 9);
      if (i === 2) stitch(x, y, x - 4, y + 9, "#bab0e1");
      else rect(x, y, 1 + 14 * r ** 4, 1, j % 3 ? paper : "#ffa844");
    }
    p.globalAlpha = 1;
    const shade = p.createLinearGradient(0, 299, 0, 468);
    shade.addColorStop(0, "#170c2400");
    shade.addColorStop(0.5, "#100d27cf");
    shade.addColorStop(1, "#0b0919fc");
    rect(0, 299, 600, 181, shade);
  }
  const kit = {
    p,
    rect,
    glint,
    light,
    stitch,
    key,
    balloon,
    drift,
    show,
    text,
    line,
    clamp,
    seed,
    fract,
    windArrow,
  };
  function draw(c, t, age, i, test, result, diversion, art) {
    const args = test.args,
      answer = result?.answer,
      seq = Array.isArray(answer) ? answer : [],
      has = answer != null,
      grade = result?.pass ? aqua : hot;
    const now = has ? max(0, age - 0.38) : 0;
    world(i, t, art);
    draw.log = null;
    if (i === 2 || i >= 5) {
      draw.log = navigateFlight(kit, c, t, now, i, test, result, diversion, art);
      return;
    }
    const eddy = drift(t * 0.43, 101) - drift(t * 0.43 - 0.31, 101);
    const label = (l, r) => {
      text(c, 42, 52, l, paper, 26, "left");
      text(c, 1156, 52, r, paper, 24, "right");
    };
    if (i === 0) {
      const [lane, cmd, wind] = args,
        entry = lane + cmd,
        Y = (k) => (k < 0 ? -72 : k >= wind.length ? 435 : 95 + (k * 169) / max(1, wind.length - 1));
      const lost = answer === -1 && test.expected === -1;
      const end =
        lost && wind[entry] != null && wind[entry] !== 9
          ? entry + wind[entry]
          : Number.isInteger(answer) && answer >= 0
            ? answer
            : entry;
      const lift =
        cmd < 0
          ? key(now, [
              [0, 0],
              [0.2, 0],
              [0.36, 0.035],
              [0.62, 0.31],
              [0.96, 0.81],
              [1.12, 0.97],
              [1.24, 1.015],
              [1.49, 1],
            ])
          : key(now, [
              [0, 0],
              [0.16, 0.03],
              [0.59, 0.66],
              [0.83, 0.93],
              [1.09, 1],
            ]);
      const delay = cmd < 0 ? 1.96 : cmd > 0 ? 1.5 : 0.38;
      const z = now - delay,
        s = key(z, [
          [0, 0],
          [0.12, 0.04],
          [0.5, 0.52],
          [0.81, 0.88],
          [1.1, 1.013],
          [1.45, 1],
        ]);
      const y = Y(lane) + (Y(entry) - Y(lane)) * lift + (Y(end) - Y(entry)) * s;
      const q = clamp(now / 4.4);
      const x = 169 + 81 * (q * q * (6 + q * (-8 + 3 * q)));
      const fire =
        cmd < 0
          ? key(now, [
              [0, 0],
              [0.08, 1],
              [0.3, 0.85],
              [0.39, 0.2],
              [0.53, 0],
            ])
          : 0;
      const arrived = has && (end === entry ? now > 1.21 : z > 1.05);
      const kick =
        cmd *
          key(now, [
            [0, 0],
            [0.23, 1],
            [0.74, 3.4],
            [1.32, -0.51],
            [1.8, 0],
          ]) +
        (end - entry) *
          key(z, [
            [0, 0],
            [0.32, 1.87],
            [0.78, 2.8],
            [1.36, -0.83],
            [1.95, 0],
          ]);
      for (let j = 0; j < wind.length; j++) {
        const b = Y(j);
        rect(19, b, 550, 1, "#fff7df59");
        if (wind[j] === 9) p.drawImage(art["winds-squall"], 412, b - 23);
        else if (wind[j]) windArrow(451, b, wind[j], t, 1.47, j === entry ? amber : paper);
        else rect(440, b, 22, 2, paper);
      }
      p.save();
      p.beginPath();
      p.rect(0, 0, 600, 365);
      p.clip();
      rect(x + 44, y, 27, 2, has ? grade : paper);
      balloon(t, x, y, 0.42, fire, 0.004 * kick + 0.01 * eddy, kick - eddy * 3, art, 0);
      if (lost && wind[entry] === 9 && arrived) p.drawImage(art["winds-squall"], x - 48, y - 52, 112, 98);
      p.restore();
      show(c);
      label(
        `${["Burn", "Coast", "Vent"][cmd + 1]} from lane ${lane}`,
        arrived
          ? `Returned ${Number.isInteger(answer) ? answer : "?"}   ·   expected ${test.expected}`
          : `${wind.length} lanes`,
      );
      for (let j = 0; j < wind.length; j++) {
        const b = 2 * Y(j),
          a = wind[j];
        text(c, 782, b + 8, `Lane ${j}`, j === entry ? amber : paper, 24, "right");
        text(c, 998, b + 8, a === 9 ? "Storm" : a > 0 ? "+" + a : a, paper, 26);
      }
      const w = wind[entry],
        signed = (n) => (n < 0 ? "− " + abs(n) : "+ " + n);
      text(c, 64, 830, `Start ${lane}   ${signed(cmd)}   →   ${entry}`, paper, 31, "left");
      text(
        c,
        64,
        896,
        w == null
          ? "Outside the sky"
          : w === 9
            ? "Storm in this lane"
            : `Wind in lane ${entry}   ${signed(w)}`,
        amber,
        29,
        "left",
      );
      if (arrived)
        text(
          c,
          1118,
          873,
          answer === -1 ? "Lost" : Number.isInteger(answer) ? `Lane ${answer}` : "?",
          grade,
          38,
          "right",
        );
      return;
    }
    if (i === 4) {
      const image = args[0],
        h = image.length,
        w = image[0]?.length || 1,
        real = w === 9 && h === 6,
        d = real ? 110 : min(99, floor(1010 / w), floor(648 / max(1, h))),
        dw = real ? 120 : d,
        x = real ? 112 : 600 - (w * dw) / 2,
        y = real ? 104 : 389 - (h * d) / 2;
      const chosen = new Set(seq),
        expected = new Set(test.expected);
      if (real) {
        rect(0, 0, 600, 480, ink);
        p.drawImage(art["terrain-ground"], x / 2, y / 2, (w * dw) / 2, (h * d) / 2);
        p.save();
        p.globalAlpha = 0.28;
        p.drawImage(art["terrain-mist"], round(drift(t * 0.19) * 18) - 20, 28, 640, 360);
        p.restore();
        if (has) {
          const q = clamp(now / 1.82);
          rect(56 + 540 * q, 52, 540 * (1 - q), 330, "#1d142653");
          rect(56 + 540 * q, 52, 1, 330, "#f8db84b0");
        }
      }
      show(c);
      label("Ground scan", has ? `Returned ${seq.length} cells` : "Find the biggest inner dark region");
      if (real) {
        const projected = has && result.pass && now >= 1.83;
        for (let j = 0; j < w; j++) text(c, x + dw * (j + 0.5), 91, j, amber, 23);
        for (let row = 1; row <= 4; row++) text(c, 56, y + (row + 0.5) * d + 9, `Lane ${row - 1}`, amber, 23);
        if (projected) {
          for (const idx of seq) {
            const row = floor(idx / w),
              col = idx % w;
            const y0 = y + d * (row + 0.5),
              x0 = x + dw * (col + 0.5);
            c.save();
            c.globalAlpha = clamp((now - 1.83) * 2 - (col - 3) * 0.3);
            c.setLineDash([5, 8]);
            line(
              c,
              [
                [x, y0],
                [x0, y0],
                [x0, y],
              ],
              "#ffc96391",
              2,
            );
            c.restore();
          }
        }
      }
      if (!real) {
        c.fillStyle = "#160f28d0";
        c.fillRect(x - 13, y - 13, w * d + 26, h * d + 26);
      }
      image.forEach((row, r) =>
        row.forEach((v, j) => {
          const idx = r * w + j,
            lit = chosen.has(idx) && (!real || now * 5 >= j),
            xx = x + dw * j,
            yy = y + d * r,
            tint = expected.has(idx) ? aqua : hot;
          if (real) {
            c.strokeStyle = lit ? tint : "#ffeed342";
            c.lineWidth = lit ? 4 : 1;
            c.strokeRect(xx + 2, yy + 2, dw - 4, d - 4);
            if (v || lit) text(c, xx + dw / 2, yy + d / 2 + 10, idx, lit ? tint : paper, 27);
            return;
          }
          c.fillStyle = lit
            ? tint
            : v
              ? "#292241"
              : `hsl(${22 + seed(idx) * 16},66%,${59 + seed(idx + 12) * 18}%)`;
          c.fillRect(xx, yy, d - 1, d - 1);
          if (d > 38) {
            c.fillStyle = v && !lit ? paper : ink;
            c.font = "20px Code";
            c.textAlign = "center";
            c.fillText(idx, xx + d / 2, yy + d / 2 + 6);
          }
        }),
      );
      text(
        c,
        60,
        845,
        real
          ? has && result.pass && now >= 1.83
            ? "Column 4 · lane 1  →  cell 22  →  +3 light"
            : "Each dark cell shows its flat index."
          : "Dark cells that share a side form one region.",
        paper,
        28,
        "left",
      );
      text(
        c,
        60,
        903,
        has
          ? `You returned ${seq.length} cells   ·   expected ${test.expected.length}`
          : `${w} across   ×   ${h} down`,
        has ? grade : amber,
        28,
        "left",
      );
      return;
    }
    const values = i === 1 ? test.expected : args[0],
      m = values.length,
      count = min(m, 28),
      X = (j) => 72 + (1050 * (j + 0.5)) / count;
    const delta = i === 1 ? 2 : max(1, max(...values) - min(...values)),
      mid = i === 1 ? 0 : (min(...values) + max(...values)) / 2;
    const Y = (v) => 838 - clamp((v - mid) / delta, -1, 1) * (i === 1 ? 58 : 133);
    if (i === 1) {
      const j = clamp(floor(now * 1.5), 0, m - 1);
      let y = 143;
      for (let k = 0; k < min(seq.length, 24); k++)
        y +=
          clamp(seq[k], -2, 2) *
          10 *
          key(now * 1.5 - k, [
            [0, 0],
            [0.17, 0.03],
            [0.77, 0.87],
            [1, 1],
          ]);
      const fronts = args[1].length;
      // The first fronts expose the wall behind the upper cloud deck.
      p.save();
      const drop = key(now, [
        [0, 0],
        [0.4, 2],
        [1.29, 27],
        [2.5, 61],
        [4, 73],
      ]);
      p.drawImage(art["cinema-anvils"], -61, round(93 - drop), 690, 255);
      p.drawImage(art["cinema-trade"], -65, round(162 - drop * 0.4), 785, 206);
      p.restore();
      for (let k = 0; k < min(7, m); k++) {
        const xx = 237 + k * 47,
          v = has ? clamp(seq[k] || 0, -2, 2) : 0;
        if (v) windArrow(xx, 143, v, t + k * 0.4, 1.6);
        if (has && k === j) light(xx, 265 - drop, 42, "#ffd375", 0.73);
      }
      balloon(t, 128, clamp(y, 100, 205), 0.5, 0, eddy * 0.014, eddy * 4, art, 0);
      show(c);
      label(
        "Wind along one lane",
        has
          ? `Column ${j}   ·   wind ${seq[j] > 0 ? "+" + seq[j] : (seq[j] ?? "–")}`
          : `${fronts} front${fronts === 1 ? "" : "s"}`,
      );
      line(
        c,
        [
          [68, 838],
          [1130, 838],
        ],
        "#fff4ce88",
      );
      for (let k = 0; k < count; k++) {
        const v = seq[k],
          yy = Y(v ?? 0);
        if (v != null)
          line(
            c,
            [
              [X(k), 838],
              [X(k), yy],
            ],
            v === values[k] ? aqua : hot,
            min(14, 630 / count),
          );
        if (has && v !== values[k])
          line(
            c,
            [
              [X(k) - 10, Y(values[k])],
              [X(k) + 10, Y(values[k])],
            ],
            paper,
            3,
          );
        text(c, X(k), yy + (v < 0 ? 26 : -15), v ?? "·", has ? paper : amber, 22);
        text(c, X(k), 945, k, "#f2d1a3", 19);
      }
      if (args[1].length <= 7)
        args[1].forEach(([a, b, v], k) => {
          const y = 673 + k * 20;
          if (a < count) {
            line(
              c,
              [
                [X(a) - 16, y],
                [X(min(b, count - 1)) + 16, y],
              ],
              v > 0 ? amber : aqua,
              4,
            );
            text(c, X(a) - 24, y + 6, v > 0 ? "+" + v : v, paper, 18, "right");
          }
        });
    } else {
      const index = clamp(now * 1.75, 0, m - 1),
        j = floor(index),
        v = values[j] + (values[min(j + 1, m - 1)] - values[j]) * fract(index);
      const swing = clamp(v - values[0], -10, 10) * 2;
      const valid = seq.length === 2 && seq[0] >= 0 && seq[1] >= seq[0] && seq[1] < m;
      const shot = valid && now >= seq[1] / 1.75;
      const sample = shot ? values.slice(seq[0], seq[1] + 1) : [];
      const blur = shot ? clamp(max(...sample) - min(...sample) - args[1], 0, 22) : 0;
      const flash = shot
        ? key(now - seq[1] / 1.75, [
            [0, 0],
            [0.04, 1],
            [0.3, 0],
          ])
        : 0;
      balloon(t, 133, 158, 0.74, 0, eddy * 0.013, swing - eddy * 4, art, flash);
      rect(264, 75, 293, 211, ink);
      p.save();
      p.beginPath();
      p.rect(267, 78, 287, 205);
      p.clip();
      const jitter = shot ? 0 : swing;
      p.drawImage(art["cinema-orbit"], -83, 18, 788, 452);
      p.drawImage(art["cinema-anvils"], -380 + round(jitter), -55, 1001, 404);
      p.drawImage(art["cinema-trade"], -300 + round(jitter * 0.6), -24 + round(jitter * 1.2), 1060, 430);
      if (blur) {
        p.save();
        p.globalAlpha = 0.32;
        for (const factor of [-3, -1, 2, 4])
          p.drawImage(frame, 267, 78, 287, 205, 267 - factor * blur, 78 + factor * blur * 2, 287, 205);
        p.restore();
      }
      rect(267, 78, 287, 205, shot ? "#ffbc3933" : "#4e2e3670");
      if (!shot) {
        rect(394, 181, 30, 1, paper);
        rect(409, 166, 1, 30, paper);
      }
      if (shot) light(413, 162, 210, "#fffac0", flash);
      p.restore();
      show(c);
      label(
        seq.length === 2 ? `You returned beats ${seq[0]} to ${seq[1]}` : "Camera tilt",
        `Limit: max − min ≤ ${args[1]}`,
      );
      if (valid) {
        const [a, b] = seq;
        c.fillStyle = "#6deada25";
        c.fillRect(X(a) - 12, 731, X(b) - X(a) + 24, 204);
        line(
          c,
          [
            [X(a), 734],
            [X(b), 734],
          ],
          grade,
          5,
        );
      }
      const pts = values.slice(0, count).map((v, j) => [X(j), Y(v)]);
      line(c, pts, paper, 3);
      pts.forEach(([x, y], j) => {
        text(c, x, y - 12, values[j], paper, 21);
        text(c, x, 936, j, amber, 19);
      });
      const needle = X(min(count - 1, now * 1.75));
      line(
        c,
        [
          [needle, 706],
          [needle, 915],
        ],
        aqua,
        2,
      );
    }
    if (count < m) text(c, 1144, 656, `Showing ${count} of ${m}`, paper, 20, "right");
  }
  draw.drift = drift;
  return draw;
})();
