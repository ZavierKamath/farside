// Suspend a real call in the sky. A point keeps its original file index, even
// while the brightness readings move together or the second exposure shifts.
function sight(c, w, top, h, test, job, r, p) {
  const { star, glow, ellipse, sat, smooth, ink, shape } = lunar;
  const { min, max, abs, round, sin, PI } = Math;
  const gold = "#ffdc7e",
    ice = "#8bfff4",
    coral = "#ff9273",
    paper = "#fff5db";
  const args = test.args,
    answer = r?.answer,
    plan = Array.isArray(answer) ? answer.filter(Number.isInteger).slice(0, 70) : [],
    n = Number.isInteger(answer) ? answer : 0;
  const marks = [],
    at = p.age,
    settle = smooth(at / 0.62),
    unit = min(1.55, w / 710, h / 145),
    size = max(14, round(19 * unit));
  const selected = p.index,
    width = w * 0.81,
    left = w * 0.095,
    middle = top + h * 0.51;
  let caption = "",
    trail = [],
    lost = -1;
  const ghost = [],
    bars = [],
    spark = [];
  const mark = (x, y, v, detail, color = paper, options = {}) =>
    marks.push({ x, y, v, detail, color, ...options });
  const spread = (i, N) => left + (width * (i + 0.5)) / N;
  function text(x, y, v, col = paper, s = size, limit = w * 0.93) {
    c.save();
    c.font = `600 ${s}px Text`;
    c.textAlign = "center";
    c.textBaseline = "middle";
    c.lineJoin = "round";
    c.lineWidth = 5;
    c.strokeStyle = "#211849a8";
    c.strokeText(v, x, y, limit);
    c.fillStyle = col;
    c.fillText(v, x, y, limit);
    c.restore();
  }
  function path(nodes, col, dash = false) {
    if (nodes.length < 2) return;
    c.beginPath();
    c.strokeStyle = col;
    c.lineWidth = 1.75;
    c.setLineDash(dash ? [3, 6] : []);
    for (const node of nodes) c.lineTo(node.x, node.y);
    c.stroke();
    c.setLineDash([]);
  }
  const outcome = !!r && !r.error;
  c.save();
  c.lineCap = "round";
  if (job === 0) {
    const values = args[0],
      order = values.map((v, i) => i).sort((a, b) => values[a] - values[b]);
    const best = order
      .map((i) => values.filter((v) => v >= values[i] && v <= values[i] + 2))
      .sort((a, b) => b.length - a.length)[0];
    const sort = outcome && !test.practice;
    for (const [i, v] of values.entries()) {
      const j = sort ? i + (order.indexOf(i) - i) * settle : i,
        flare = test.practice ? v >= 90 : sort && !best.includes(v);
      const x = spread(j, values.length),
        y = middle + h * (0.056 * sin(0.91 * j + 0.36) - 0.26 * Math.min(1, Math.max(0, (v - 18) / 75)));
      const keep = outcome && !flare;
      mark(
        x,
        y,
        v,
        `Reading ${i + 1} of ${values.length}: ${v}${flare ? "  ·  " + (test.practice ? "flare" : "outside the group") : keep ? "  ·  kept" : ""}`,
        flare ? coral : keep ? ice : gold,
        { hot: flare, dim: flare && p.win, display: v },
      );
    }
    trail = marks.slice().sort((a, b) => a.x - b.x);
    caption = outcome
      ? `Your brightness: ${n}     ${p.win ? "Signal clear" : "Target: " + test.expected}`
      : "Drag the telescope or tap a reading";
  } else if (job === 1) {
    // Embedded scans from a later job carry the five readings, not a row.
    // Their middle value is the calibrated pixel (the high exposure is a flare).
    const row = test.row ?? args[0].map((a) => [...a].sort((x, y) => x - y)[2]);
    row.forEach((v, j) => {
      const found = plan.includes(j),
        y = middle + h * (0.17 - v / 42),
        x = spread(j, row.length);
      bars.push([x, middle + h * 0.22, y]);
      mark(
        x,
        y,
        j,
        `Pixel ${j}  ·  brightness ${v}${found ? "  ·  marked as a star" : ""}`,
        found ? (test.expected.includes(j) ? ice : coral) : v >= 10 ? gold : "#a3afd8",
        { radius: found ? 14 : v >= 10 ? 8 : 4, ring: found, display: v },
      );
    });
    path(
      [
        { x: left, y: middle + h * (0.17 - 10 / 42) },
        { x: left + width, y: middle + h * (0.17 - 10 / 42) },
      ],
      gold + "89",
      true,
    );
    caption = outcome
      ? `You marked ${plan.length}   ·   ${plan.filter((v) => test.expected.includes(v)).length} of ${test.expected.length} stars found`
      : "Pick a pixel to read its brightness";
  } else if (job === 2) {
    const [base, shot] = args,
      hi = max(...base, ...shot) + 18,
      shift = min(50, max(-50, n)) * settle;
    const x = (v) => left + (width * (v + 12)) / (hi + 12);
    for (const v of base) ghost.push({ x: x(v), y: middle - h * 0.21 });
    for (const v of shot) {
      const moved = v + n,
        hit = base.includes(moved);
      mark(
        max(left, min(w - left, x(v + shift))),
        middle + h * 0.075,
        v,
        `Second photo: ${v}${outcome ? "  →  " + moved + (hit ? "  ·  match" : "  ·  no match") : ""}`,
        outcome && hit ? ice : "#9bcbff",
        { ring: hit && outcome, display: v },
      );
    }
    caption = outcome
      ? `Shift ${n}   ·   ${shot.filter((v) => base.includes(v + n)).length} stars line up`
      : "Gold is the first photo. Blue is the second.";
  } else if (job === 3) {
    const [base, frames] = args;
    const cols = frames.map((f, i) => f.map((v) => v + test.shifts[i]).filter((v) => !base.includes(v)));
    const lo = min(...cols.flat()),
      span = max(6, max(...cols.flat()) - lo);
    const Y = (v) => middle + h * (0.13 - 0.39 * sat((v - lo) / span));
    for (const [i, points] of cols.entries()) {
      const x = spread(i, cols.length),
        guess = plan.length === 2 ? plan[0] + plan[1] * i : null;
      for (const v of points) ghost.push({ x, y: Y(v) });
      mark(
        x,
        guess == null ? middle + h * 0.24 : Y(guess),
        i,
        `Frame ${i}   ·   ${points.length ? "extra dots: " + points.join(", ") : "no extra dot"}${guess == null ? "" : "   ·   predicted: " + guess}`,
        guess == null ? "#b4c6ff" : points.includes(guess) ? ice : coral,
        { radius: guess == null ? 3 : 8, ring: guess != null, display: guess ?? i },
      );
    }
    if (plan.length === 2) trail = marks;
    caption =
      plan.length === 2
        ? `Start at ${plan[0]}   ·   move ${plan[1]} per frame`
        : "Only the dots outside the reference photo are shown";
  } else if (job === 4) {
    const dips = args[0],
      gap = plan[1],
      valid = gap >= 2 && plan[0] >= 0 && plan[0] < gap;
    const X = (v) => left + (width * v) / (dips.at(-1) + 1),
      y = middle - h * 0.17;
    for (const v of dips) {
      const hit = valid && v % gap === plan[0];
      mark(
        X(v),
        y,
        v,
        `Dip at tick ${v}${valid ? (hit ? "  ·  on the beat" : "  ·  off the beat") : ""}`,
        valid ? (hit ? ice : coral) : gold,
        { display: v },
      );
    }
    if (valid) for (let j = plan[0]; j <= dips.at(-1); j += gap) spark.push([X(j), middle + h * 0.22, j]);
    trail = marks;
    caption = valid
      ? `First tick ${plan[0]}   ·   repeat every ${gap} ticks`
      : "Each light marks a dip. Look for an even beat.";
  } else {
    const slots = args.at(-2),
      budget = args.at(-1),
      xs = slots.map((a) => a[1]),
      lo = min(...xs),
      span = max(1, max(...xs) - lo);
    const chosen = plan.filter((i) => slots[i]);
    let cost = 0,
      value = 0;
    if (job === 6 && !test.practice && chosen.length)
      lost = chosen.reduce((a, b) => (slots[a][3] >= slots[b][3] ? a : b));
    slots.forEach(([tick, x, m, v], i) => {
      const on = chosen.includes(i),
        allowed = test.eligible.includes(i);
      if (on) {
        cost += m;
        if (i !== lost) value += v;
      }
      mark(
        spread(i, slots.length),
        middle + h * (0.105 - (0.36 * (x - lo)) / span),
        i,
        `Slot ${i}   ·   tick ${tick}   ·   x ${x}   ·   cost ${m}   ·   value ${v}${i === lost ? "   ·   lost to flare" : !allowed ? "   ·   out of reach" : ""}`,
        i === lost ? coral : !allowed ? "#a597be" : on ? ice : gold,
        { ring: on, display: v, dim: !allowed },
      );
    });
    trail = chosen.map((j) => marks[j]);
    caption = outcome
      ? `Cost ${cost} / ${budget}     ${lost >= 0 ? "Flare −" + slots[lost][3] + "     Kept" : "Value"} ${value} / ${test.score}`
      : `${budget} minutes to spend   ·   tap a slot to inspect it`;
  }
  const room = width / marks.length,
    small = room < 33;
  path(trail, job >= 5 ? ice : "#d8eeff76", job < 5);
  for (const [x, y, v] of bars) ink(c, x, y, x, v, x, v, "#caeaff60", min(room * 0.43, 6));
  for (const a of ghost) {
    glow(c, a.x, a.y, 19, gold, 0.66);
    star(c, a.x, a.y, 8, gold);
  }
  for (const [x, y, v] of spark) {
    ellipse(c, x, y, 4, 4, ice);
    if (!args[0].includes(v) && spark.length < 13) text(x, y + 17, v, ice, 14);
  }
  marks.forEach((m, i) => {
    const x = m.x,
      y = m.y,
      probe = i === selected,
      burst = sat(1 - Math.abs(p.fire - 0.25 - (0.43 * (i + 0.2)) / marks.length) * 7),
      z =
        min(room * 0.37, (m.radius ?? (m.hot ? 17 : 12)) * max(0.68, unit)) *
        (1 + 0.48 * burst + (probe ? 0.24 : 0));
    c.globalAlpha = m.dim && !probe ? 0.5 : 1;
    if (m.ring || probe) {
      c.strokeStyle = m.color;
      c.lineWidth = 2;
      c.beginPath();
      c.arc(x, y, z + 6, 0, 2 * PI);
      c.stroke();
    }
    glow(c, x, y, z * 2.7, m.color, m.hot ? 0.93 : 0.56);
    star(c, x, y, z, m.color, 0.028 * i, m.hot ? 8 : 4);
    ellipse(c, x, y, z * 0.23, z * 0.23, "#fffce1");
    if (i === lost) {
      ink(c, x - 11, y + 11, x, y, x + 11, y - 11, coral, 3);
      ink(c, x + 11, y + 11, x, y, x - 11, y - 11, coral, 3);
    }
    if (
      !small ||
      probe ||
      (i % Math.ceil(38 / room) === 0 && !marks.some((q, k) => k === selected && abs(q.x - x) < 36))
    )
      text(x, y + z + size * 0.84 + 4, m.v, m.dim ? paper : m.color, size);
    c.globalAlpha = 1;
  });
  if (job === 4 && spark.length) {
    const beat = p.time * 2,
      k = Math.floor(beat) % spark.length;
    glow(c, ...spark[k].slice(0, 2), 14, ice, 0.75 * sin(PI * beat) ** 2);
  }
  const target = marks[selected];
  if (outcome && [0, 2].includes(job) && !Number.isInteger(answer))
    caption = "The telescope needs a whole number";
  text(
    w / 2,
    top + h * 0.015,
    p.pending ? "Taking a reading…" : target?.detail || caption,
    target ? ice : paper,
    max(14, round(size * 0.91)),
  );
  c.restore();
  return marks;
}
