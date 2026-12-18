// A dark occulting disc doubles as the instrument's scale. All geometry is in
// the telescope's 1200 by 960 coordinates, independent of browser pixels.
const optics = (() => {
  const { PI, sin, cos, log, min, max, abs } = Math,
    tau = PI * 2;
  const cream = "#fff5dc",
    gold = "#ffca72",
    red = "#ff896e",
    mint = "#96efd8",
    blue = "#87d7ff";
  const clamp = (x) => min(1, max(0, x)),
    ease = (x) => clamp(x) ** 2 * (3 - 2 * clamp(x)),
    fract = (x) => x - Math.floor(x),
    noise = (x) => fract(sin(x * 32.72 + 14) * 79423.8);
  // The second pass checks a different part of the row. Run past a
  // reading, trim back, wait for the glare to clear, then finish the pull.
  const readings = domeTrack([
    [0.57, 0],
    [0.93, 0.31, 1.15],
    [1.34, 0.55],
    [1.67, 0.55],
    [1.91, 0.49],
    [2.24, 0.49],
    [2.65, 0.87, 0.88],
    [3.04, 1],
    [4.15, 1],
    [4.53, 0.72, -1.06],
    [5.17, 0.23, -0.19],
    [5.42, 0.21],
    [6.06, 0.21],
    [6.35, 0.04, -0.32],
    [6.67, 0],
    [7.62, 0],
    [8.01, 0.36, 1.32],
    [8.53, 0.82, 0.17],
    [8.78, 0.84],
    [9.43, 0.84],
    [9.8, 1],
    [11.19, 1],
    [11.6, 0.64, -1.21],
    [12.08, 0.29, -0.27],
    [12.77, 0.06, -0.4],
    [13.15, 0],
  ]);
  // Read every pixel/frame in order on the long outward pass.
  const traverse = domeTrack([
    [0.57, 0],
    [1.06, 0.1, 0.31],
    [1.78, 0.23],
    [2.26, 0.23],
    [2.84, 0.39, 0.34],
    [3.77, 0.56, 0.04],
    [4.13, 0.57, 0.02],
    [4.71, 0.72, 0.36],
    [5.42, 0.91, 0.1],
    [6.41, 1],
    [7.62, 1],
    [8.18, 0.78, -0.59],
    [8.99, 0.47, -0.06],
    [9.32, 0.46],
    [9.75, 0.49],
    [11.18, 0.49],
    [11.65, 0.31, -0.56],
    [12.44, 0.04, -0.12],
    [13.2, 0],
  ]);
  const exposure = domeTrack([
    [0.24, 0],
    [0.88, 0.09, 0.22],
    [4.66, 0.94, 0.2],
    [5.2, 1],
  ]);
  const rewind = domeTrack([
    [6.6, 0],
    [7.15, 0.3, 0.84],
    [7.96, 0.87, 0.4],
    [8.72, 1],
  ]);
  let c;
  function point(x, y, r, col) {
    c.fillStyle = col;
    c.beginPath();
    c.arc(x, y, r, 0, tau);
    c.fill();
  }
  function line(points, col, w = 2) {
    c.strokeStyle = col;
    c.lineWidth = w;
    c.beginPath();
    points.forEach(([x, y]) => c.lineTo(x, y));
    c.stroke();
  }
  function glow(x, y, r, col) {
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, col);
    g.addColorStop(0.28, col + "55");
    g.addColorStop(1, col + "00");
    c.fillStyle = g;
    c.fillRect(x - r, y - r, r * 2, r * 2);
  }
  function label(x, y, s, col = cream, sz = 22, align = "center") {
    c.save();
    c.font = `${sz}px Code`;
    c.textAlign = align;
    c.lineWidth = 6;
    c.strokeStyle = "#090819b0";
    c.lineJoin = "round";
    c.strokeText(s, x, y);
    c.fillStyle = col;
    c.fillText(s, x, y);
    c.restore();
  }
  function spark(x, y, r, col) {
    glow(x, y, 6 * r, col);
    point(x, y, r, cream);
    line(
      [
        [x - r * 3, y],
        [x + r * 3, y],
      ],
      cream,
      1.2,
    );
    line(
      [
        [x, y - 4 * r],
        [x, y + 4 * r],
      ],
      cream,
      1.25,
    );
  }
  function reticle(x, y, r, col, p) {
    if (p <= 0) return;
    const pts = [];
    for (let k = 0; k <= 180 * p; k++) {
      const a = k * 0.039 - 0.65,
        rad = r + 1.4 * sin(3.2 * a) + sin(7 * a) + noise(k) * 2;
      pts.push([x + rad * cos(a), y + rad * 0.94 * sin(a)]);
    }
    line(pts, col, 2.8);
  }
  function corona(t) {
    c.save();
    c.fillStyle = "#090919";
    c.fillRect(0, 0, 1200, 960);
    c.translate(-45, 530);
    c.rotate(sin(t * 0.12) * 0.026);
    c.scale(1.05, 1.05);
    c.translate(45, -530);
    c.drawImage(art["moon-flare"], 0, 0, 1200, 960);
    c.globalCompositeOperation = "lighter";
    for (const [az, h, w] of [
      [-1.1, 105, 0.1],
      [-0.52, 155, 0.19],
      [0.22, 96, 0.15],
      [0.68, 162, 0.2],
      [-0.05, 47, 0.13],
    ])
      for (let k = 0; k < 70; k++) {
        const f = fract(t * (0.1 + noise(k) * 0.12) + noise(k + 123)),
          pts = [];
        for (let j = 0; j < 8; j++) {
          const u = f + (j * (0.01 + noise(k + 12) * 0.14)) / 7,
            p = sin(u * PI),
            r = 444 + h * (0.29 + 0.8 * noise(k + 13)) * p * p,
            th = az + w * cos(u * PI) * (0.47 + 0.63 * noise(k * 3)) + 0.046 * sin(u * 8 + k) + 0.046 * p;
          pts.push([r * cos(th) - 45, r * sin(th) + 530]);
        }
        // Recycle strands only while invisible, behind the bright limb.
        c.globalAlpha = (0.15 + 0.32 * sin(f * PI) ** 2) * ease(10 * min(f, 1 - f));
        line(pts, k % 3 ? "#ff7431" : "#ffb152", k % 7 ? 1 : 2);
      }
    for (let k = 0; k < 160; k++) {
      const f = fract(t * (0.075 + noise(k + 149) * 0.24) + noise(k)),
        ang = noise(k + 512) * 2.5 - 1.25,
        r = 450 + f * 435,
        x = r * cos(ang) - 45,
        y = r * sin(ang) + 530;
      c.globalAlpha = ease(f * 14) * (1 - f) ** 2;
      line(
        [
          [x, y],
          [x + cos(ang) * f * 60, y + sin(ang) * f * 60],
        ],
        "#ff995f",
        1.45,
      );
    }
    c.globalAlpha = 0.38 + 0.13 * sin(t * 3.4);
    glow(395, 459 + sin(t * 0.69) * 135, 165, "#ff712c");
    c.restore();
    for (let k = 0; k < 165; k++) {
      c.globalAlpha = 0.43 + 0.51 * sin(0.64 * t + 23 * k) ** 2;
      point(520 + noise(k) * 690, noise(k + 223) * 710, 0.6 + noise(13 + k) ** 3 * 2.6, cream);
    }
    c.globalAlpha = 1;
  }
  function plot(i, t, age, test, a, ok, beat) {
    const args = test.args,
      color = ok ? mint : gold,
      lock = ok ? ease(age * 0.68) : 0,
      phase = traverse(beat);
    const seq = Array.isArray(a) ? a : [],
      num = Number.isFinite(a) ? a : 0;
    let aim = 0.5;
    if (i === 0) {
      const grouped = a != null && !test.practice;
      const values = grouped ? [...args[0]].sort((a, b) => a - b) : args[0],
        Y = (b) => 609 - 68 * log(max(1, min(290, b))),
        brightness = Y(num),
        u = readings(beat);
      const groups = [...new Set(values)]
        .map((lo) => values.filter((v) => v >= lo && v <= lo + 2))
        .sort((a, b) => b.length - a.length);
      const best = groups[0],
        tie = groups[1]?.length === best.length ? groups[1] : null;
      const dx = min(42, 286 / values.length),
        x = (j) => 173 + (j - (values.length - 1) / 2) * dx;
      c.save();
      c.translate(0, -69);
      const positions = args[0].map((v, j) => j).sort((a, b) => args[0][a] - args[0][b]);
      for (const [j, n] of values.entries()) {
        const fade = ease(1 - abs(j - u * (values.length - 1)) * 0.55),
          y = Y(n);
        const column = grouped ? x(j) + (x(positions[j]) - x(j)) * (1 - ease(age * 1.6)) : x(j);
        c.globalAlpha = 0.63 + 0.37 * fade;
        line(
          [
            [column, 628],
            [column, y],
          ],
          grouped ? (best.includes(n) ? mint : tie?.includes(n) ? gold : red) : n > 40 ? red : cream,
          min(6, dx * 0.54),
        );
        c.globalAlpha = 1;
        if (dx >= 28) label(column, y - 16, n, n > 40 ? red : cream, 21);
      }
      if (grouped) {
        const bracket = (group, y, col) => {
          const l = x(values.indexOf(group[0])) - dx * 0.3,
            r = x(values.lastIndexOf(group.at(-1))) + dx * 0.3;
          line(
            [
              [l, y - 10],
              [l, y],
              [r, y],
              [r, y - 10],
            ],
            col,
            3,
          );
          label((l + r) / 2, y + 26, group.length, col, 20);
        };
        c.globalAlpha = ease((age - 0.52) * 4);
        if (tie) bracket(tie, 662, gold);
        bracket(best, 640, mint);
        c.globalAlpha = 1;
      }
      if (a != null) {
        const y = 628 + ease(age * 1.8) * (brightness - 628);
        line(
          [
            [24, y],
            [327, y],
          ],
          color,
          2.8,
        );
        label(337, y + 7, num, color, 23, "left");
      }
      c.restore();
      for (let k = 0; k < 22; k++) {
        const strength =
          sin(t * 1.81 + k * 5.41) ** 8 * (1 - lock) * (0.45 + 0.55 * clamp(abs(num - test.expected) / 44));
        if (strength > 0) {
          c.globalAlpha = strength;
          spark(630 + noise(k + 300) * 505, 90 + noise(k + 98) * 530, 3 + strength * 6, "#ff9c60");
        }
      }
      c.globalAlpha = 1;
      aim = 0.33 + 0.35 * u * (1 - lock);
      spark(868, 338, 3 + sin(t * 2) ** 2 + 5 * lock, "#fff5c2");
      if (!ok) {
        for (const d of [-1, 1])
          line(
            [
              [868 + 18 * d, 338],
              [868 + 31 * d, 338],
            ],
            cream,
            1.8,
          );
      } else if (!test.practice) {
        reticle(868, 338, 53, gold, lock);
        glow(868, 338, 150 * lock + 1, "#ffc373");
      } else reticle(868, 338, 26, cream, lock);
    } else if (i === 1) {
      const n = args[0].length,
        dx = 306 / n,
        X = (k) => 29 + (k + 0.5) * dx,
        Y = (b) => 555 - b * 12;
      const row = test.row || Array.from({ length: n }, (_, k) => (test.expected.includes(k) ? 16 : 4));
      line(
        [
          [22, Y(10)],
          [344, Y(10)],
        ],
        gold,
      );
      label(351, Y(10) + 7, 10, gold, 20, "left");
      const design = (k) => [620 + (500 * (k + 0.5)) / n, 140 + noise(k + 7) * 385];
      const beam = phase * (n - 1);
      for (const k of test.expected) {
        const [x, y] = design(k);
        c.save();
        c.setLineDash([5, 8]);
        const on = ease(1 - abs(k - beam) / 1.5);
        line(
          [
            [X(k), Y(row[k])],
            [x, y],
          ],
          `rgba(255,232,174,${0.275 + 0.375 * on})`,
          1.6 + 0.9 * on,
        );
        c.restore();
      }
      row.forEach((b, j) => {
        line(
          [
            [X(j), 555],
            [X(j), Y(b)],
          ],
          seq.includes(j) ? color : b >= 10 ? gold : "#fff3dd95",
          min(10, dx * 0.64),
        );
        if (seq.includes(j) && dx >= 17) label(X(j), 586, j, color, 19);
        else if (j % Math.ceil(30 / dx) === 0 && !seq.some((v) => abs(v - j) * dx < 30))
          label(X(j), 586, j, cream, 19);
      });
      line(
        [
          [24, 558],
          [341, 558],
        ],
        "#fff4ceaf",
        1.4,
      );
      const left = Math.floor(beam),
        right = min(left + 1, n - 1);
      const height = row[left] + (row[right] - row[left]) * ease(beam - left);
      glow(X(beam), Y(height), 26, cream);
      aim = phase;
      for (const k of new Set([...test.expected, ...seq.slice(0, 80)])) {
        if (!Number.isInteger(k) || k < 0 || k >= n) continue;
        const x = 620 + (500 * (k + 0.5)) / n,
          y = 140 + noise(k + 7) * 385;
        if (test.expected.includes(k)) spark(x, y, 5 + sin(t + k) ** 2 * 3, cream);
        if (seq.includes(k)) {
          reticle(x, y, 32, test.expected.includes(k) ? mint : red, ease(age * 0.9 - k / n));
          label(x, y + 64, k, cream);
        }
      }
    } else if (i === 2) {
      const [base, shot] = args,
        hi = max(...base, ...shot, 1),
        X = (x) => 606 + (x * 494) / hi,
        Y = (x) => 150 + noise(200 + x) * 385;
      const delta = max(-55, min(55, num)) * ease(age * 0.78);
      for (const k of base) spark(X(k), Y(k), 6, gold);
      for (const k of shot) {
        const x = X(k + delta),
          y = Y(k + test.expected);
        glow(x, y, 32, blue);
        point(x, y, 5, blue);
        if (base.includes(k + test.expected))
          line(
            [
              [x, y],
              [X(k + test.expected), y],
            ],
            blue,
            1.5,
          );
      }
      for (const [j, nums] of args.entries()) {
        const y = 368 + j * 98;
        line(
          [
            [28, y],
            [336, y],
          ],
          "#e8dfd888",
        );
        for (const k of nums) {
          const x = 32 + ((k + (j ? delta : 0)) * 292) / hi;
          line(
            [
              [x, y - 29],
              [x, y + 29],
            ],
            j ? blue : gold,
            4,
          );
        }
      }
      label(170, 558, `Shift d = ${num > 0 ? "+" : ""}${num}`, color, 28);
      aim = clamp(0.5 + delta / 42);
    } else if (i === 3) {
      const [base, frames] = args,
        d = frames.length,
        q = phase * (d - 1),
        k = Math.round(q),
        X = (x) => 585 + 6.8 * x;
      aim = phase;
      label(170, 294, `Frame ${k + 1} / ${d}`, cream, 25);
      for (let j = 0; j < d; j++) {
        const y = 345 + (260 * j) / d;
        const highlight = ease(1 - abs(q - j));
        for (const n of frames[j]) {
          const x = n + test.shifts[j];
          point(27 + x * 4, y, base.includes(x) ? 2 : 4, "#d3c7b5a0");
          c.globalAlpha = highlight;
          point(27 + x * 4, y, base.includes(x) ? 2 : 4, gold);
          c.globalAlpha = 1;
        }
        if (seq.length === 2) point(27 + 4 * (seq[0] + j * seq[1]), y, 5, color);
      }
      for (const n of base) spark(X(n), 128 + noise(n) * 310, 4, gold);
      // The measurements are discrete, but the sight follows the predicted
      // position between frames, even across a missing detection.
      for (let j = 0; j < d; j++) {
        const highlight = ease(1 - abs(q - j));
        c.globalAlpha = 0.42 * ease(q - j + 1) + 0.58 * highlight;
        for (const n of frames[j]) {
          const x = n + test.shifts[j];
          if (!base.includes(x)) spark(X(x), 520 - j * 27, 2 + 3 * highlight, cream);
        }
      }
      c.globalAlpha = 1;
      if (seq.length === 2) reticle(X(seq[0] + q * seq[1]), 520 - q * 27, 36, color, ease(age * 2));
    } else if (i === 4) {
      const dips = args[0],
        span = dips.at(-1) + 1,
        x = (n) => 26 + (304 * n) / span;
      aim = phase;
      // Transits run only forward. Give the first and last crossing room
      // to finish off the chart, and fade the cursor before it wraps.
      const predicted = seq.length === 2 && seq[1] >= 2 && seq[0] >= 0 && seq[0] < seq[1];
      const width = predicted ? min(span / 22, seq[1] * 0.48) : span / 22;
      const f = fract(age / 6.5) * (span + 2 * width) - width;
      const next = predicted ? seq[0] + Math.round((f - seq[0]) / seq[1]) * seq[1] : null;
      const v = predicted && next >= 0 && next < span ? clamp(abs(next - f) / width) : 1;
      glow(865, 322, 205 + v * 59, "#ff9855");
      c.save();
      c.translate(865, 322);
      c.globalCompositeOperation = "lighter";
      for (let j = 0; j < 180; j++) {
        const a = j * 0.331,
          len = 48 + noise(j) * 23 * (0.7 + 0.3 * sin(j + t * 3));
        c.globalAlpha = 0.2 + 0.26 * noise(j + 4);
        line(
          [
            [44 * cos(a), 44 * sin(a)],
            [len * cos(a + 0.035), len * sin(a + 0.035)],
          ],
          gold,
          1.45,
        );
      }
      c.globalCompositeOperation = "source-over";
      c.globalAlpha = 1;
      point(0, 0, 49, "#ffa33a");
      c.beginPath();
      c.arc(0, 0, 48, 0, tau);
      c.clip();
      c.globalAlpha = 0.62;
      c.drawImage(art["moon-flare"], -106 + sin(t * 0.4) * 8, -82, 182, 146);
      c.globalCompositeOperation = "lighter";
      c.globalAlpha = 0.83;
      glow(-8, -6, 103, "#ffedab");
      c.restore();
      if (v < 1) {
        const px = 865 + 110 * v * Math.sign(f - next);
        c.globalAlpha = ease((1 - v) * 4);
        point(px, 320, 21, "#271633");
        glow(px - 18, 313, 8, gold);
        c.globalAlpha = 1;
      }
      if (dips.length <= 10)
        for (const d of dips) label(x(d), 327, d, ok && d % seq[1] !== seq[0] ? red : cream, 18);
      c.globalAlpha = ease(1 + min(f, span - f) / width);
      line(
        [
          [x(f), 315],
          [x(f), 523],
        ],
        gold,
        2,
      );
      c.globalAlpha = 1;
      const points = [[25, 365]];
      for (const d of dips) points.push([x(d) - 4, 365], [x(d), 434], [x(d) + 4, 365]);
      points.push([340, 365]);
      line(points, cream, 3);
      if (predicted) {
        for (let j = seq[0]; j < span; j += seq[1]) {
          line(
            [
              [x(j), 467],
              [x(j), 509],
            ],
            color,
            3,
          );
          if (ok && !dips.includes(j)) label(x(j), 454, j, mint, 19);
        }
        label(179, 567, `${seq[0]} + k × ${seq[1]}`, color, 24);
      }
    } else {
      const slots = args.at(-2),
        budget = args.at(-1),
        xs = slots.map((s) => s[1]),
        lo = min(...xs),
        scale = max(1, max(...xs) - lo),
        first = slots[0][0],
        duration = max(1, slots.at(-1)[0] - first);
      const X = (n) => 608 + (504 * (n - first)) / duration,
        Y = (x) => 548 - (366 * (x - lo)) / scale;
      // Read the schedule in order, hold the result, then slew directly
      // home. Don't replay the exposures in reverse on the return trip.
      const elapsed = age % 9;
      const progress = exposure(elapsed);
      const home = rewind(elapsed);
      const cursor = progress * (1 - home);
      const approach = (time, lead) => {
        const at = (time - first) / duration;
        if (at === 0) return 1;
        return ease(1 + (progress - at) / min(at, lead));
      };
      const valid = seq.slice(0, 64).filter((j) => Number.isInteger(j) && slots[j]);
      const path = valid.map((j) => [X(slots[j][0]), Y(slots[j][1])]);
      line(path, color, 3);
      const atRisk = i === 6 && !test.practice;
      const lost = atRisk ? valid.slice().sort((a, b) => slots[b][3] - slots[a][3])[0] : undefined;
      let energy = 0,
        science = 0;
      slots.forEach(([time, x, cost, v], j) => {
        const lit = valid.includes(j),
          on = time === first ? 1 : approach(time, 0.055) * (1 - home),
          px = X(time),
          py = Y(x);
        if (lit) {
          energy += cost;
          science += v;
        }
        if (lit) reticle(px, py, 22, color, 1);
        if (lost === j) c.globalAlpha = 0.2;
        if (test.eligible.includes(j)) spark(px, py, lit ? 4 + 4 * on : 4, lit ? mint : cream);
        else point(px, py, 5, red);
        c.globalAlpha = 1;
        if (slots.length < 18) label(px, py + 44, j, lit ? color : cream, 20);
      });
      line(
        [
          [X(first + cursor * duration), 128],
          [X(first + cursor * duration), 607],
        ],
        "#fff4de8a",
        1.5,
      );
      if (lost !== undefined) {
        const [time, x, , v] = slots[lost];
        science -= v;
        const px = X(time),
          py = Y(x);
        glow(px, py, 46, red);
        line(
          [
            [px - 14, py - 14],
            [px + 14, py + 14],
          ],
          red,
          4,
        );
        line(
          [
            [px + 14, py - 14],
            [px - 14, py + 14],
          ],
          red,
          4,
        );
        label(173, 467, `Flare   −${v}`, red, 22);
      }
      label(173, 342, `Cost    ${energy} of ${budget}`, energy > budget ? red : cream, 24);
      label(173, 410, `${atRisk ? "Kept" : "Value"}   ${science} · best ${test.score}`, color, 24);
      for (let j = 0; j < slots.length; j++) {
        const x = 34 + (286 * j) / slots.length;
        line(
          [
            [x, 480],
            [x, valid.includes(j) ? 525 : 495],
          ],
          valid.includes(j) ? color : "#9f928d",
          min(8, 220 / slots.length),
        );
      }
      const angles = valid.map((j) => (slots[j][1] - lo) / scale);
      const start = valid.includes(0) ? (slots[0][1] - lo) / scale : 0.28;
      aim = start;
      for (const [k, j] of valid.entries()) aim += (angles[k] - aim) * approach(slots[j][0], 0.12);
      aim += (start - aim) * home;
    }
    return aim;
  }
  function render(ctx, t, age, i, test, a, ok, wide = false) {
    c = ctx;
    c.save();
    corona(t + 15 * i);
    // The orbit moves out of twilight into the cool half of the night.
    if (i > 0 && !wide) {
      c.save();
      c.globalCompositeOperation = "color";
      c.fillStyle = ["", "#a2798350", "#846ec67a", "#636cc799", "#4f72daa0", "#99429670", "#ff824365"][i];
      c.fillRect(0, 0, 1200, 960);
      c.restore();
      const sky = c.createLinearGradient(0, 275, 0, 765);
      sky.addColorStop(0, "#25213400");
      sky.addColorStop(1, i < 4 ? "#28113d86" : i === 4 ? "#27478e70" : i === 5 ? "#cf628391" : "#f29360ab");
      c.fillStyle = sky;
      c.fillRect(0, 275, 1200, 515);
      if (i >= 5) glow(908, 820 - (i - 4) * 52, 300, "#ffb065");
      const f = fract((t + i * 8) / 13);
      if (f < 0.13) {
        c.globalAlpha = sin((PI * f) / 0.13) ** 2;
        const x = 1260 - (475 * f) / 0.13,
          y = 75 + (174 * f) / 0.13;
        line(
          [
            [x, y],
            [x + 114, y - 42],
          ],
          "#ffe3a4a9",
          1.8,
        );
        spark(x, y, 2, cream);
        c.globalAlpha = 1;
      }
    }
    const lock = ok ? ease(age * 0.74) : 0;
    // A pair of short readings or one long traverse share the same acting
    // beats. The title shot starts on the wall clock, before a test exists.
    const period = !wide && [1, 3, 4].includes(i) ? 13 : 13.6;
    const beat = ((wide ? t : age) % period) * (13.6 / period);
    const aim = wide ? 0.47 + 0.1 * readings(beat) : plot(i, t, age, test, a, ok, beat);
    if (wide && i < 6) spark(879, 315, 6 + sin(t * 1.3), gold);
    c.drawImage(art["moon-ridge"], 0, 520, 1200, 440);
    for (const [x, y] of [
      [349, 789],
      [764, 838],
      [190, 735],
      [501, 827],
      [1084, 798],
    ]) {
      c.globalAlpha = 0.57 + 0.23 * cos(t * 4 + x);
      glow(x, y, 39, "#ff7726");
    }
    c.globalAlpha = 1;
    drawDome(c, t, aim, lock, art, beat, ok ? age : 0);
    if (!wide && (i > 0 || (ok && !test.practice))) {
      const land = i === 0 ? ease((age - 0.25) * 1.05) : 1;
      const turn = i === 4 && ok ? ease((age - 0.2) * 0.7) : i > 4 ? 1 : 0;
      c.save();
      c.translate(122, 795 - (1 - land) * 110);
      c.rotate(0.28 + turn * PI);
      c.scale(1, 1 - 0.52 * sin(PI * turn));
      c.globalAlpha = land;
      c.shadowColor = "#000c";
      c.shadowBlur = 9;
      c.shadowOffsetY = 7;
      c.drawImage(art["dawn-stone"], -66, -33, 132, 66);
      c.restore();
    }
    c.restore();
  }
  return render;
})();

// Through the eyepiece, for the first time without the occulting mask.
function discover(c, t) {
  const u = 1 - Math.exp(-0.28 * t),
    r = 216 + 285 * u,
    x = 1110 - 105 * u,
    y = 413 + 26 * u;
  c.save();
  c.fillStyle = "#090913";
  c.fillRect(0, 0, 1920, 1080);
  c.drawImage(art["moon-flare"], -720 - u * 160, -327, 2790, 2232);
  c.fillStyle = "#06061876";
  c.fillRect(0, 0, 1920, 1080);
  const light = c.createRadialGradient(x - r * 0.54, y - r * 0.52, r * 0.25, x, y, r * 1.37);
  light.addColorStop(0, "#ffe3ae");
  light.addColorStop(0.48, "#ffac5075");
  light.addColorStop(0.72, "#f86b3322");
  light.addColorStop(1, "#ff7b4300");
  c.fillStyle = light;
  c.fillRect(0, 0, 1920, 1080);
  c.translate(x, y);
  c.rotate(0.1 - 0.09 * u);
  c.drawImage(art["moon-puddle"], -r, -r, r * 2, r * 2);
  c.restore();
}
