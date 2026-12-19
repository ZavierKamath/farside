// Paper instruments for the relay and the flooded galleries. Hit tests and
// drawings share the same paper coordinates. A replay has no mutable physics:
// the runner's answer and the clock determine the frame, even after a seek.
const fieldStage = (() => {
  const { max, min, abs, PI, cos, sin, floor, round, hypot } = Math;
  const { sat, smooth, star, glow, ellipse } = lunar,
    int = Number.isInteger;
  const cream = "#fff2ce",
    gold = "#ffd169",
    red = "#ff9077",
    green = "#8ff6df",
    navy = "#111a32";
  const thread = ["#ffcf67", "#7cfcec", "#ffa5a9", "#9ab6ff"];
  const shades = [
    "#10182a",
    "#263662",
    "#355775",
    "#337783",
    "#429f98",
    "#87bb98",
    "#d9c28a",
    "#ffc767",
    "#f88b48",
    "#fff6c5",
  ];
  const W = 740,
    H = 500;
  const theatre = () => (chapter === 3 ? relayTheatre : lakeTheatre);
  let c,
    time,
    age,
    job,
    test,
    answer,
    seq,
    ran,
    grade,
    spots = [],
    picked = -1,
    lastTap = -10,
    reference,
    selectedResult,
    hand = new Set(),
    stretch = 1,
    small = false;
  let trying = false,
    receipts,
    transfer,
    heldMark,
    sheet,
    scrollList;
  function reset() {
    picked = -1;
    lastTap = -10;
    hand.clear();
    if (trying) $("#message").classList.remove("submittedPlan");
    spots = [];
    trying = false;
    transfer = null;
    heldMark = sheet = scrollList = null;
  }
  function hit(e) {
    const x = (e.offsetX * W) / e.currentTarget.clientWidth,
      y = (e.offsetY * H) / e.currentTarget.clientHeight;
    let best = -1,
      distance = Infinity;
    spots.forEach(([a, b, r], i) => {
      const d = hypot(a - x, b - y);
      if (d <= r && d < distance) {
        best = i;
        distance = d;
      }
    });
    return best;
  }
  function select(i, tone, activate = false) {
    picked = i;
    lastTap = t;
    const spot = spots[i];
    if (activate) spot[4]?.();
    $("#probe").textContent = spot[3];
    tone(308 * 2 ** ((i % 10) / 12), 430 * 2 ** ((i % 10) / 12), 0.19, 0.037);
    paint();
  }
  function pick(e, tone) {
    const i = hit(e);
    if (i < 0) return false;
    select(i, tone, true);
    return true;
  }
  function key(e, tone) {
    if (e.key === "Escape") {
      reset();
      paint();
      return;
    }
    if (scrollList && ["PageUp", "PageDown", "Home", "End"].includes(e.key)) {
      e.preventDefault();
      scrollList({ Home: -Infinity, End: Infinity, PageUp: -6, PageDown: 6 }[e.key]);
      paint();
      return;
    }
    if (e.key.toLowerCase() === "g" && spots[picked]?.[4]) {
      e.preventDefault();
      select(picked, tone, true);
      return;
    }
    if (!spots.length || !e.key.startsWith("Arrow")) return;
    e.preventDefault();
    const step = e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 1;
    select(picked < 0 ? 0 : (picked + spots.length + step) % spots.length, tone);
  }
  function text(x, y, value, color = cream, size = 21, anchor = "center", width = 695) {
    c.save();
    c.font = `600 ${size * (small ? 1.18 : 1)}px Text`;
    c.textAlign = anchor;
    c.textBaseline = "middle";
    c.lineJoin = "round";
    c.lineWidth = 4.5;
    c.strokeStyle = "#090d22dd";
    c.strokeText(value, x, y, width);
    c.fillStyle = color;
    c.fillText(value, x, y, width);
    c.restore();
  }
  function path(points, stroke, width = 2, fill = null, dash = []) {
    c.save();
    c.beginPath();
    for (const [x, y] of points) c.lineTo(x, y);
    if (fill) {
      c.closePath();
      c.fillStyle = fill;
      c.fill();
    }
    if (stroke) {
      c.lineCap = "round";
      c.lineJoin = "round";
      c.setLineDash(dash);
      c.strokeStyle = stroke;
      c.lineWidth = width;
      c.stroke();
    }
    c.restore();
  }
  function spot(x, y, r, caption, action) {
    spots.push([x, y, r, caption, action]);
  }
  function heading(name, right) {
    text(22, 26, name, gold, 22, "left", 340);
    text(718, 26, right, ran ? grade : cream, 22, "right", 350);
  }
  function footer(value, hint) {
    const focus = spots[picked];
    if (focus) {
      const [x, y, r] = focus,
        k = reduce.matches ? 1 : smooth((t - lastTap) / 0.38);
      c.save();
      c.setLineDash([5, 4]);
      c.strokeStyle = cream;
      c.lineWidth = 2;
      c.beginPath();
      const radius = min(38, r * 0.85) + 10 * (1 - k);
      if (chapter === 4 && job >= 5 && !scrollList) {
        // Leave the cost ticket clear, including during the focus pulse.
        c.ellipse(x, y, radius + 6, radius * 0.72, 0, 0.76 * PI, 2.24 * PI);
      } else c.arc(x, y, radius, 0, PI * 2);
      c.stroke();
      c.restore();
    }
    text(370, 439, value, ran ? grade : cream, 24);
    text(370, 477, focus?.[3] ?? hint, focus ? gold : "#ffe1b4", 20);
  }
  function stamp(x, y, w, h, v, label = v, col, selected = false) {
    c.save();
    c.translate(x, y);
    c.rotate(0.014 * sin(x * 0.85));
    c.fillStyle = "#0a101ed1";
    c.fillRect(-w / 2 + 1, -h / 2 + 5, w, h);
    c.fillStyle = col ?? shades[v] ?? "#293145";
    c.fillRect(-w / 2, -h / 2, w, h);
    c.strokeStyle = selected ? green : "#ffdfabac";
    c.lineWidth = selected ? 3 : 1;
    c.strokeRect(-w / 2, -h / 2, w, h);
    path(
      [
        [-w / 2 + 2, -h / 2 + 6],
        [w / 2 - 2, -h / 2 + 6],
      ],
      "#fff5cd7a",
      1.7,
      null,
      [3, 4],
    );
    text(0, 2, label, cream, min(25, h * 0.58), "center", w - 4);
    c.restore();
  }
  // Switch from a map to a paged manifest when there are too many ink
  // labels to separate. Actual route order comes first, then unused contacts.
  function ledger(items, start, render) {
    const last = floor((items.length - 1) / 6) * 6;
    sheet ??= max(0, floor(start / 6) * 6);
    scrollList = (delta) => {
      sheet = min(last, max(0, sheet + delta));
      picked = -1;
    };
    const visible = items.slice(sheet, sheet + 6);
    visible.forEach((i, j) => render(i, 91 + 48 * j));
    for (const step of [-1, 1]) {
      const x = 370 + step * 200;
      stamp(x, 389, 95, 38, null, step < 0 ? "←" : "→", "#243e52");
      spot(x, 389, 43, step < 0 ? "Previous page" : "Next page", () => scrollList(6 * step));
    }
    text(370, 389, `${sheet + 1} to ${sheet + visible.length} of ${items.length}`, cream, 20);
  }
  function loom(args) {
    const pulse = job === 0,
      collate = job === 1,
      join = job === 2;
    const a = collate ? args[1] : args[0],
      b = args[1];
    const n = pulse ? a.length / 2 : a.length,
      count = min(10, n);
    const len = test.expected.length;
    const progress = ran ? smooth(age / 2.3) : 0;
    const reply = ran ? seq : [],
      outCount = min(14, max(1, reply.length, len));
    const candidate = join && ran ? a.length + b.length - reply.length : 0;
    const valid =
      join &&
      ran &&
      candidate >= 0 &&
      candidate <= min(a.length, b.length) &&
      a.every((v, i) => v === reply[i]) &&
      b.every((v, i) => v === reply[a.length - candidate + i]);
    const over = valid ? candidate : 0;
    heading(
      ["Light pulses", "Mail from the sails", "Overlapping strips", "Broken strip"][job],
      !ran
        ? ["Count, then shade", `${args[0]} pixels`, "Match the ends", `${b?.length} sums`][job]
        : `${reply.length} shades returned`,
    );
    // The flying shuttle drops onto a stretched pair of gold warp threads.
    const sx = 110 + 11 * sin(time * 0.46),
      sy = 156 + 5 * sin(time * 1.3);
    const bob = reduce.matches ? 0 : max(0, 1 - (t - lastTap) / 0.56) * sin((t - lastTap) * 9);
    const combined = join && valid && reply.length <= 14 ? reply.length : count;
    const width = min(collate ? 73 : 68, 485 / max(1, combined)),
      left = 460 - (width * combined) / 2;
    const yy = join || collate ? 119 : 148;
    const fromX = (k) => left + width * (k + 0.5);
    const loomX = 64,
      step = 612 / outCount,
      tx = loomX + step * (outCount - 0.5) * progress + step / 2;
    path(
      [
        [sx + 19, sy + 9],
        [200, 278],
        [tx, 304],
      ],
      "#ffe5a681",
      1.8,
      null,
      [4, 4],
    );
    relayTheatre.sail(c, time, art, sx, sy, 172 * stretch, bob + 0.62 * sin(PI * progress));
    for (let k = 0; k < count; k++) {
      const x = fromX(k),
        v = pulse ? a[2 * k + 1] : collate ? a[k][2] : a[k];
      const cap = pulse ? `${a[2 * k]} × ${v}` : collate ? `${v < 0 ? "?" : v}` : v < 0 ? "?" : v;
      if (collate) {
        text(x, yy - 43, `#${a[k][0]}`, gold, 18);
        text(x, yy + 44, `v${a[k][1]}`, cream, 18);
      }
      stamp(x, yy, width - 5, 50, v, cap, undefined, picked === k);
      spot(
        x,
        yy,
        max(27, width * 0.55),
        pulse
          ? `Pair ${k}  ·  ${a[k * 2]} copies of shade ${v}`
          : collate
            ? `Position ${a[k][0]}  ·  version ${a[k][1]}  ·  ${v < 0 ? "unreadable" : "shade " + v}`
            : `${join ? "Left strip" : "Cell"} ${k}  ·  ${v < 0 ? "missing" : "shade " + v}`,
      );
    }
    if (n > count) text(460, collate ? 55 : 76, `First ${count} of ${n}`, gold, 17);
    if (join) {
      const m = min(b.length, 10),
        dx = valid ? width : min(width, 458 / m),
        q = valid ? smooth(age / 0.85) : 0;
      const start =
        valid && reply.length <= 14
          ? left + (a.length - over) * width
          : min(711 - m * dx, max(190, left + (a.length - over) * width));
      for (let k = 0; k < m; k++) {
        const x = (710 - m * dx) * (1 - q) + start * q + (k + 0.5) * dx,
          y = 218 - 39 * q;
        stamp(x, y, dx - 5, 47, b[k], b[k], undefined, k < over && ran);
        spot(x, y, 29, `Right strip  ·  cell ${k}  ·  shade ${b[k]}`);
      }
    } else if (job === 3) {
      b.slice(0, 4).forEach(([u, v, sum], k) => {
        const y = 198 + 22 * k,
          x = fromX(min(u, count - 1)),
          end = fromX(min(v, count - 1));
        path(
          [
            [x, y - 7],
            [x, y],
            [end, y],
            [end, y - 7],
          ],
          thread[k],
          2,
        );
        text((x + end) / 2, y, sum, thread[k], 19);
        spot((x + end) / 2, y, 19, `Cells ${u} through ${v}  ·  total ${sum}`);
      });
    } else {
      if (!ran || progress === 1)
        text(460, 231, pulse ? "How many copies of each shade?" : "Position above, version below", cream, 21);
    }
    const y = 350;
    for (const side of [-1, 1]) {
      path(
        [
          [36, y + side * 28],
          [704, y + side * 28],
        ],
        "#a75436",
        6,
      );
      path(
        [
          [36, y + side * 28],
          [704, y + side * 28],
        ],
        gold,
        2,
        null,
        [6, 3],
      );
      const x = 370 + side * 329;
      path(
        [
          [x - 8, 300],
          [x + 8, 300],
          [x + 4, 398],
          [x - 8, 404],
        ],
        "#ffc262",
        2,
        "#ac432d",
      );
      for (let j = 0; j < 12; j++)
        path(
          [
            [x - 7, 318 + j * 5],
            [x + 7, 315 + j * 5],
          ],
          "#ffe9a3",
          2,
        );
    }
    for (let k = 0; k < outCount; k++) {
      const x = loomX + step * (k + 0.5),
        v = reply[k],
        q = ran ? smooth((progress * outCount - k) * 2) : 0;
      if (k < reply.length && q > 0) {
        const source = pulse
          ? min(
              count - 1,
              a
                .slice(0, count * 2)
                .filter((_, i) => i % 2 === 0)
                .reduce(([total, id], size, j) => [total + size, total <= k ? j : id], [0, 0])[1],
            )
          : k;
        const x0 = fromX(min(count - 1, source));
        stamp(
          x0 + (x - x0) * q,
          yy + (y - yy) * q - 34 * sin(q * PI),
          min(step - 5, 62),
          51,
          v,
          v === -1 ? "?" : v,
        );
      } else if (k < len) {
        ellipse(c, x, y, 4, 4, "#ffe7a17e");
      }
      if (k < reply.length) spot(x, y, 28, `Your output  ·  index ${k}  ·  ${v}`);
    }
    if (ran && progress < 1) {
      glow(c, tx, 312, 42, "#ffb335", 0.74);
      star(c, tx, 312, 14, cream, time * 2);
    }
    footer(
      !ran
        ? "Waiting for your code"
        : !reply.length
          ? "Your strip is empty"
          : reply.length > outCount
            ? `First ${outCount} of ${reply.length} returned values`
            : valid
              ? `Your join removes ${over} repeated shades`
              : `Your strip  ·  ${reply.join("   ")}`,
      "Tap a piece of the strip to read it.",
    );
  }
  // Horizontal time in the fleet is controlled by the brass pins, not by
  // accumulated animation frames. Each contact retains its original index.
  function itinerary(n, links, limit) {
    const used = new Map(),
      finish = [],
      broken = new Set();
    if (!ran) return { used, finish, broken };
    if (job === 4) {
      const seen = new Map([[0, 0]]);
      for (const id of links.map((_, i) => i).sort((i, j) => links[i][2] - links[j][2])) {
        const [a, b, start, end] = links[id];
        if (!seen.has(a) || seen.get(a) > start || a === n - 1) continue;
        used.set(id, 0);
        seen.set(b, min(end, seen.get(b) ?? Infinity));
      }
    } else {
      let sail = 0,
        tick = 0,
        k = 0,
        blocked = false;
      for (const id of [...seq, -1]) {
        if (id === -1) {
          if (!blocked && sail === n - 1 && (job !== 5 || tick <= limit)) finish.push(tick);
          k++;
          sail = tick = 0;
          blocked = false;
        } else {
          const link = links[id];
          if (!blocked && (!link || link[0] !== sail || link[2] < tick || used.has(id))) {
            if (link) broken.add(id);
            blocked = true;
          }
          if (blocked) continue;
          used.set(id, k);
          sail = link[1];
          tick = link[3];
        }
      }
    }
    return { used, finish, broken };
  }
  function fleet([n, links, limit]) {
    const courier = job > 4,
      demand = job === 5 ? 2 : limit;
    transfer ??= itinerary(n, links, limit);
    const { used, finish, broken } = transfer;
    const end = courier
      ? finish.length === demand
        ? max(...finish)
        : null
      : ran && int(answer) && answer >= 0
        ? answer
        : null;
    if (links.length > 14) {
      transfer.ids ??= [...new Set([...broken, ...used.keys(), ...links.keys()])];
      heading(`${n} sails`, courier ? "Your routes first" : "Reachable contacts first");
      relayTheatre.sail(c, time, art, 86, 192, 119 * stretch, 0);
      const columns = [192, 282, 392, 512, 639];
      ["Route", "Contact", "Sails", "Depart", "Arrive"].forEach((name, i) =>
        text(columns[i], 53, name, gold, 17),
      );
      ledger(transfer.ids, 0, (id, y) => {
        const [a, b, start, stop] = links[id];
        const col = broken.has(id) ? red : used.has(id) ? thread[used.get(id) % 4] : cream;
        path(
          [
            [148, y + 21],
            [705, y + 21],
          ],
          "#ffdd9759",
          1,
          null,
          [3, 4],
        );
        const route = broken.has(id) ? "×" : !used.has(id) ? "·" : courier ? used.get(id) : "✓";
        [route, id, `${a} → ${b}`, start, stop].forEach((v, j) =>
          text(columns[j], y, v, col, 20, "center", j < 2 ? 85 : 112),
        );
        spot(282, y, 30, `Contact ${id}  ·  sail ${a} at ${start}  →  sail ${b} at ${stop}`);
      });
      footer(
        end == null
          ? `${used.size} contacts used`
          : courier
            ? `Finished at tick ${end}  ·  ${used.size} contacts`
            : `Your arrival: tick ${answer}`,
        "Tap a contact number. Page Up and Page Down turn the page.",
      );
      return;
    }
    const count = links.length,
      visible = links;
    const ticks = [
      ...new Set([
        0,
        ...visible.flatMap((l) => l.slice(2)),
        ...(!courier && int(answer) && answer >= 0 ? [answer] : []),
      ]),
    ].sort((a, b) => a - b);
    const firstTick = visible.length,
      clock =
        picked >= firstTick && picked < firstTick + ticks.length
          ? ticks[picked - firstTick]
          : picked >= 0 && picked < count
            ? links[picked][3]
            : null;
    const last = max(1, end ?? ticks.at(-1)),
      p = ran ? sat((age - 0.25) / 5) * last : 0,
      now = clock ?? p;
    const map8 = [
      [64, 205],
      [222, 151],
      [518, 254],
      [337, 100],
      [499, 100],
      [240, 300],
      [393, 300],
      [676, 205],
    ];
    const map5 = [
      [65, 208],
      [267, 121],
      [359, 298],
      [489, 122],
      [675, 206],
    ];
    const map4 = [
      [84, 206],
      [372, 103],
      [372, 307],
      [658, 206],
    ];
    const map3 = [
      [75, 227],
      [365, 110],
      [655, 227],
    ];
    const map = { 8: map8, 5: map5, 4: map4, 3: map3 }[n];
    const nodes = [...new Set([0, n - 1, ...visible.flatMap((a) => a.slice(0, 2))])];
    function position(i) {
      if (map) return map[i];
      const u = (2 * PI * nodes.indexOf(i)) / nodes.length;
      return [370 - 288 * cos(u), 211 + 123 * sin(u)];
    }
    heading(
      ["First arrival", "Two copies", "The last strips"][job - 4],
      job === 5 ? `Deadline ${limit}` : job === 6 ? `${limit} strips to deliver` : `Moon  ·  sail ${n - 1}`,
    );
    const arrived = new Set(),
      sent = [];
    visible.forEach(([a, b, dep, arr], k) => {
      const [x, y] = position(a),
        [X, Y] = position(b),
        u = sat((now - dep) / (arr - dep));
      const parallel = visible.flatMap(([s, d], id) => (s === a && b === d ? [id] : []));
      const spread = parallel.indexOf(k) / max(1, parallel.length - 1) - 0.5;
      const bend =
        parallel.length > 1
          ? spread *
            min(
              n === 8 && spread < 0 ? 316 : 297,
              abs(X - x) * 0.91,
              44 * (parallel.length - 1) + (n === 8 ? 290 : 0),
            )
          : n === 3 && b === 2 && a === 0
            ? 60
            : 0;
      const point = (z) => [
        x + (X - x) * z,
        y + (Y - y) * z + (n === 8 ? 4 * z * (1 - z) : sin(z * PI)) * bend,
      ];
      const id = used.get(k),
        chosen = used.has(k),
        match = picked === k;
      const col = broken.has(k) ? red : match ? cream : chosen ? thread[id % 4] : "#e9d69da8";
      const curve = Array.from({ length: 37 }, (_, j) => point(j / 36));
      path(curve, chosen ? "#b56145" : "#513342", chosen ? 6 : 3);
      path(curve, col, chosen ? 3 : 1.8, null, chosen ? [] : [7, 4]);
      const [tx, ty] = point(0.69),
        [tx2, ty2] = point(0.68);
      c.save();
      c.translate(tx, ty);
      c.rotate(Math.atan2(ty - ty2, tx - tx2));
      path(
        [
          [-7, -5],
          [3, 0],
          [-7, 5],
        ],
        col,
        2,
      );
      c.restore();
      const [mx, my] = point(0.5);
      ellipse(c, mx, my, 15, 15, match ? "#aa4730" : navy);
      text(mx, my, k, col, 18);
      if (broken.has(k)) {
        const [bx, by] = point(0.3);
        for (const s of [-1, 1])
          path(
            [
              [bx - 8, by - 8 * s],
              [bx + 8, by + 8 * s],
            ],
            red,
            5,
          );
      }
      spot(
        mx,
        my,
        29,
        `Contact ${k}   ·   sail ${a} at ${dep}   →   ${b === n - 1 ? "Moon" : `sail ${b}`} at ${arr}`,
      );
      if (chosen && now >= dep && now < arr) sent.push([...point(u), col, id]);
      if (chosen && now >= arr) arrived.add(b);
    });
    for (const j of nodes) {
      const [x, y] = position(j),
        sz = nodes.length > 10 ? 34 : j === 0 || j === n - 1 ? 78 : 61;
      if (j === n - 1) {
        glow(c, x, y, 59, "#ffdb80", 0.35);
        c.drawImage(art["relay-moon"], x - 39, y - 39, 78, 78);
      } else relayTheatre.sail(c, time + j, art, x, y, sz * stretch, arrived.has(j) ? 1 : 0);
      text(x, y + 1, j, cream, 21);
    }
    for (const [x, y, color, id] of sent) {
      glow(c, x, y, 32, "#ffe379", 0.86);
      if (receipts?.[id]) {
        path(
          [
            [x - 26, y - 8],
            [x + 26, y - 8],
            [x + 26, y + 8],
            [x - 26, y + 8],
          ],
          color,
          2,
          navy,
        );
        receipts[id].shades.forEach((v, j) => {
          c.fillStyle = shades[v];
          c.fillRect(x - 24 + 8 * j, y - 6, 8, 12);
        });
      } else star(c, x, y, 11, color, time);
    }
    if (receipts)
      for (const [k, row] of receipts.entries()) {
        const x = 600,
          y = 292 + k * 23;
        const exposed = now >= row.tick;
        for (const [j, v] of row.shades.entries()) {
          c.fillStyle = exposed ? shades[v] : "#30344a";
          c.fillRect(x + j * 20, y, 20, 18);
        }
        text(x - 16, y + 9, k, thread[k % 4], 17);
        path(
          [
            [x, y + 19],
            [x + 120, y + 19],
          ],
          thread[k % 4],
          2,
        );
        if (exposed && age < 5.5 && now - row.tick < 0.31)
          glow(c, x + 60, y + 9, 36, "#ffb742", 0.56 * sat((5.5 - age) * 4) * (1 - (now - row.tick) / 0.31));
      }
    const span = 580,
      dx = span / max(1, ticks.length - 1);
    text(44, 383, "Tick", cream, 20);
    path(
      [
        [93, 383],
        [673, 383],
      ],
      "#dfab68",
      2,
    );
    ticks.forEach((v, j) => {
      const x = 93 + j * dx;
      ellipse(c, x, 383, 5, 5, gold);
      if (ticks.length < 14 || j % 3 === 0) text(x, 404, v, cream, 17, "center", max(42, dx));
      spot(x, 385, max(21, min(39, dx)), `Tick ${v}   ·   tap Replay to watch the whole crossing`);
    });
    const j = max(
      0,
      ticks.findLastIndex((v) => v <= now),
    );
    const xx = 93 + dx * (j + (j + 1 < ticks.length ? (now - ticks[j]) / (ticks[j + 1] - ticks[j]) : 0));
    star(c, xx, 383, 13, cream, 0);
    const delivered = finish.filter((tick) => tick <= now).length;
    receipts?.forEach((row, k) =>
      spot(
        660,
        301 + k * 23,
        61,
        `Strip ${k}  ·  ${row.shades.join(" ")}  ·  contacts ${row.route.join(" → ")}  ·  tick ${row.tick}`,
      ),
    );
    const value = !ran
      ? "Tap a numbered contact to read its times."
      : !courier
        ? answer === -1
          ? "You reported no route"
          : `Your arrival: tick ${answer}`
        : !seq.length
          ? "You sent no routes"
          : delivered === demand && end !== null
            ? `Finished at tick ${end}   ·   ${used.size} contacts`
            : `${delivered} of ${demand} at the Moon   ·   ${used.size} contacts used`;
    footer(
      value,
      receipts
        ? "Tap a strip to see its route, or a tick to follow the crossing."
        : "Tap a contact or a tick. Arrows step through events.",
    );
  }
  function waterline([floorOrProfile, supply]) {
    const single = job === 0,
      profile = single ? [floorOrProfile] : floorOrProfile;
    const cols = min(11, profile.length),
      floorMax = max(...profile),
      dry = single && floorOrProfile > supply;
    const top = max(
      1,
      floorMax,
      single ? supply : min(...profile) + supply / profile.length,
      ran && int(answer) ? min(answer + (single ? floorOrProfile : 0), max(10, 2 * floorMax + supply)) : 0,
    );
    const y = (h) => 374 - 278 * sat(h / top),
      width = single ? 299 : 510 / cols,
      left = single ? 256 : 176;
    const surface = single ? supply : ran && int(answer) ? answer : 0;
    const front = y(surface * (single ? 1 : smooth(age / 1.7)));
    heading(
      single ? "One sounding" : "Test trough",
      single ? `Surface mark ${supply}` : `${supply} water units`,
    );
    const used = profile.reduce((a, h) => a + max(0, surface - h), 0);
    for (let i = 0; i < cols; i++) {
      const x = left + i * width,
        rock = y(profile[i]);
      const shape = [
        [x, 378],
        [x, rock],
        [x + width - 2, rock],
        [x + width - 2, 378],
      ];
      path(shape, "#4f3541", 2, "#a04b3e");
      path(
        [
          [x, rock],
          [x + width - 2, rock],
          [x + width - 2, rock + 9],
          [x, rock + 12],
        ],
        null,
        0,
        "#fbb469",
      );
      for (let k = 0; k < 6; k++) {
        const h = rock + 21 + 39 * k;
        if (h < 372)
          path(
            [
              [x + 4, h],
              [x + width * 0.36, h - 4],
              [x + width - 6, h - 1],
            ],
            "#6e343c",
            4,
          );
      }
      if (rock > front) {
        c.fillStyle = "#209aa4b5";
        c.fillRect(x, front, width - 1, rock - front);
        for (let u = 0; u < 3; u++) {
          const h = front + (rock - front) * (0.14 + u * 0.3),
            a = x + width * (0.24 + 0.1 * sin(time * 1.9 + i + u));
          path(
            [
              [a, h],
              [a + width * 0.43, h],
            ],
            "#b4fff7a1",
            2,
          );
        }
      }
      text(
        x + width / 2,
        min(397, rock + 28),
        single ? `Floor ${profile[i]}` : profile[i],
        cream,
        21,
        "center",
        width - 4,
      );
      spot(
        x + width / 2,
        (rock + front) / 2,
        max(37, width / 2),
        `Column ${i}   ·   floor ${profile[i]}${single || ran ? "   ·   surface " + surface : ""}`,
      );
    }
    const right = left + width * cols,
      levelX = single ? 620 : 696;
    path(
      [
        [left - 16, front],
        [right + 12, front],
      ],
      green,
      3,
      null,
      dry ? [5, 6] : [],
    );
    if (single || ran) text(right + 12, front - 16, surface, green, 23, "right");
    if (single) {
      // A float reads the actual surface. The brass probe is lowered only
      // by the amount the program returned. A miss runs into the basalt.
      const lance = ran && int(answer) ? answer : 0;
      const tip = front + max(-52, min(386 - front, (278 * lance) / top)) * smooth(age / 1.1);
      path(
        [
          [levelX, front],
          [levelX, tip],
        ],
        "#c6692c",
        9,
      );
      path(
        [
          [levelX, front],
          [levelX, tip],
        ],
        gold,
        3,
      );
      path(
        [
          [levelX - 17, tip],
          [levelX + 17, tip],
          [levelX, tip + 15],
        ],
        gold,
        2,
        "#d26535",
      );
      path(
        [
          [right, front],
          [levelX + 22, front],
        ],
        green,
        2,
        null,
        [5, 4],
      );
      if (ran) text(levelX + 27, (front + tip) / 2, answer, grade, 23, "left", 73);
    }
    const signal = reduce.matches
      ? 0
      : max(0, sin(PI * sat((t - lastTap) / 0.75)), ran ? sin(PI * sat(age / 1.65)) : 0);
    lakeTheatre.bird(
      c,
      time,
      art,
      single ? 162 : 93,
      single ? 161 : 178,
      (single ? 221 : 156) * stretch,
      signal,
    );
    spot(single ? 162 : 93, 173, 90, "The survey bird lowers its beak to test the mark.");
    footer(
      ran
        ? single
          ? `Your depth: ${answer}   ·   floor ${profile[0]}, surface ${supply}`
          : `Your mark: ${answer}   ·   ${used} of ${supply} units used`
        : single
          ? "How deep is the water above the floor?"
          : "How high will the water reach?",
      profile.length > cols
        ? `First ${cols} of ${profile.length} columns`
        : "Tap the bird to dip its beak. Tap a column to inspect it.",
    );
  }
  // The paper survey is a stepped relief. The side wall below each diamond
  // is the rock; translucent courses above it are returned water heights.
  function survey([grid, extra]) {
    const rows = grid.length,
      cols = grid[0].length,
      R = min(7, rows),
      C = min(9, cols),
      landing = job === 4,
      marks = job === 3;
    const marksShown = marks ? min(9, extra.length) : 0;
    if (marks && picked >= 0 && picked < marksShown) heldMark = picked;
    const index = marks ? (heldMark ?? (ran ? min(marksShown - 1, floor(age * 0.92)) : 0)) : 0;
    if (marks && picked >= marksShown) heldMark = index;
    const mark = marks ? extra[index] : 0;
    const dx = min(76, 620 / (R + C)),
      dy = min(40, 265 / (R + C)),
      cx = 370 + (R - C) * dx * 0.5,
      cy = (marks ? 193 : 224) - ((R + C - 2) * dy) / 2 + 15;
    const largest = max(1, ...grid.slice(0, R).flatMap((row) => row.slice(0, C))),
      unit = min(14, (dy * 0.8) / largest);
    const caps = test.caps,
      labels = [];
    const selected =
      landing &&
      seq.length === 4 &&
      seq[0] >= 0 &&
      seq[1] >= 0 &&
      seq[2] < rows &&
      seq[3] < cols &&
      seq[0] <= seq[2] &&
      seq[1] <= seq[3];
    heading(
      landing ? "Depths" : job === 2 && ran ? "Your sills" : "Floor heights",
      landing ? `Minimum depth ${extra}` : marks ? `Mark ${mark}` : `${rows} rows × ${cols} columns`,
    );
    for (let r = 0; r < R; r++)
      text(cx - (r + 1) * dx, cy + (r - 1) * dy - largest * unit, `r${r}`, gold, 17);
    for (let j = 0; j < C; j++)
      text(cx + (j + 1) * dx, cy + (j - 1) * dy - largest * unit, `c${j}`, gold, 17);
    if (marks)
      for (let k = 0; k < marksShown; k++) {
        const x = 370 + (k - (marksShown - 1) / 2) * min(91, 550 / marksShown);
        stamp(x, 384, 54, 34, null, extra[k], index === k ? "#267d82" : "#24354b", index === k);
        spot(x, 384, 27, `Mark ${extra[k]}${ran ? "   ·   your volume " + (seq[k] ?? "missing") : ""}`);
      }
    for (let r = 0; r < R; r++)
      for (let j = 0; j < C; j++) {
        const x = cx + (j - r) * dx,
          y = cy + (r + j) * dy,
          v = grid[r][j],
          k = r * cols + j;
        const control = landing ? v : marks ? min(mark, caps?.[k] ?? mark) : seq[k];
        const value = int(control) ? max(0, min(largest + 2, control)) : 0;
        const a = landing ? 0 : v * unit,
          d = landing
            ? value * unit
            : marks
              ? max(0, value * unit - a)
              : ran
                ? max(0, value * unit - a) * smooth((age - 0.05 * (r + j)) / 0.78)
                : 0;
        const wet = landing ? v >= extra : d > 0;
        const inside = selected && r >= seq[0] && r <= seq[2] && j >= seq[1] && j <= seq[3];
        const top = y - a - d;
        const x0 = x - dx + 1,
          x1 = x + dx - 1;
        const wall = (yy, h, col, shade) => {
          path(
            [
              [x0, yy],
              [x, yy + dy],
              [x, yy + dy + h],
              [x0, yy + h],
            ],
            "#111a32",
            1,
            col,
          );
          path(
            [
              [x, yy + dy],
              [x1, yy],
              [x1, yy + h],
              [x, yy + h + dy],
            ],
            "#111a32",
            1,
            shade,
          );
        };
        wall(y - a, a + 15, "#894237", "#522c35");
        if (d) wall(top, d, "#197383", "#154a62");
        const face = [
          [x0, top],
          [x, top - dy],
          [x1, top],
          [x, top + dy],
        ];
        path(
          face,
          inside ? gold : "#f1d48f94",
          inside ? 4 : 1.2,
          inside ? "#098c95" : wet ? "#217383" : landing ? "#594045" : v === largest ? "#b65a39" : "#794a47",
        );
        if (wet) {
          const a = sin(time * 2 + x) * 0.1 * dx;
          path(
            [
              [x + a - dx * 0.37, top - 5],
              [x + a, top - dy * 0.47],
            ],
            "#bbffde99",
            1.7,
          );
        }
        labels.push([
          x,
          top,
          job === 2 && ran ? (seq[k] ?? "?") : v,
          inside ? gold : cream,
          min(22, dy * 0.92),
          "center",
          dx * 1.35,
        ]);
        spot(
          x,
          top,
          max(19, dy),
          `Row ${r}, column ${j}  ·  ${landing ? "depth" : "floor"} ${v}${job === 2 && ran ? "   ·   your sill " + (seq[k] ?? "?") : marks ? "   ·   sill " + caps[k] + "   ·   depth " + max(0, control - v) : ""}`,
        );
      }
    for (const label of labels) text(...label);
    const probe = spots[picked];
    const signal = reduce.matches ? 0 : sin(PI * sat((t - lastTap) / 0.65));
    const scale = 110 * stretch;
    if (probe && picked >= marksShown) {
      const [x, y] = probe;
      path(
        [
          [114, 326],
          [x, y],
        ],
        "#ffdb7da1",
        1.5,
        null,
        [4, 5],
      );
      if (signal > 0) star(c, 114 + (x - 114) * signal, 326 + (y - 326) * signal, 9, cream, 0);
    }
    lakeTheatre.bird(c, time, art, 90, 345, scale, signal);
    const box = selected
      ? `${seq[2] - seq[0] + 1} rows × ${seq[3] - seq[1] + 1} columns`
      : seq.length
        ? "Check the rectangle coordinates"
        : "No rectangle returned";
    const value = landing
      ? ran
        ? box
        : "Find the largest rectangle deep enough for the stone"
      : marks
        ? ran
          ? `Your volume at mark ${mark}: ${seq[index] ?? "missing"}`
          : "Tap a mark to inspect the survey"
        : ran
          ? `Your sills   ·   ${seq.length} squares`
          : "Floor heights   ·   water can leave at any edge";
    footer(
      value,
      R < rows || C < cols
        ? `Showing the first ${R} rows and ${C} columns`
        : "Tap a square to read its coordinates.",
    );
  }
  // A little cutaway of each plot. The dark facets are the same basalt
  // as the survey. Water hides the inner ledge, not the gate number.
  function terrace(a, b, size, index, wet) {
    c.save();
    c.translate(a, b);
    c.scale(size / 34, size / 34);
    const rim = [
      [-42, 2],
      [-31, -16],
      [-8, -23],
      [19, -21],
      [40, -10],
      [43, 4],
      [27, 18],
      [-4, 22],
      [-32, 15],
    ];
    const edge = rim.map(([x, y], i) => [x + 2.4 * sin(13 * i + index), y + 2 * sin(7 * index + i * 3)]);
    for (let i = 4; i < 9; i++) {
      const [x, y] = edge[i],
        [u, v] = edge[(i + 1) % 9];
      path(
        [
          [x, y],
          [u, v],
          [u - 2, v + 9],
          [x - 2, y + 9],
        ],
        "#442332",
        0.8,
        ["#6d3135", "#a54d39", "#c96b43", "#8d3e38", "#db8450"][i - 4],
      );
    }
    path(edge, "#ffc877", 1.4, "#cb7345");
    path(
      edge.map(([x, y]) => [x * 0.86, y * 0.82]),
      "#562539",
      1.8,
      "#703a40",
    );
    path(
      edge.map(([x, y]) => [x * 0.79, y * 0.68 + 1]),
      wet ? "#acdccc" : "#965140",
      1.4,
      wet ? "#127c85" : "#412b39",
    );
    if (wet) {
      const bob = sin(time * 2.1 + index * 7);
      path(
        [
          [-28, 0],
          [-17, 0],
          [-14, -2],
        ],
        "#bde5c8",
        1.7,
      );
      path(
        [
          [12, 6 + bob],
          [23, 6 + bob],
          [28, 3 + bob],
        ],
        "#69cfba",
        1.9,
      );
      path(
        [
          [-21, 6 - bob],
          [-11, 6 - bob],
        ],
        "#64bfbe",
        1.4,
      );
    }
    const angle = (wet ? -0.62 : 0.29) + 0.04 * sin(index);
    c.translate(-27, -11);
    c.rotate(angle);
    path(
      [
        [0, 4],
        [0, -13],
      ],
      "#291c37",
      5,
    );
    path(
      [
        [0, 3],
        [0, -13],
      ],
      gold,
      2.5,
    );
    ellipse(c, 0, -13, 7, 3, "#582435");
    ellipse(c, 0, -14, 7, 3, "#ef7241");
    ellipse(c, 0, -14, 3, 1.2, cream);
    c.restore();
  }
  function gates([parents, cost, gain, budget, crews]) {
    const n = parents.length,
      children = parents.map(() => []),
      depth = [0];
    for (let i = 1; i < n; i++) {
      children[parents[i]].push(i);
      depth.push(depth[parents[i]] + 1);
    }
    let leaves = 0;
    const order = [];
    function arrange(i) {
      const xs = children[i].map(arrange);
      return (order[i] = xs.length ? (xs.at(-1) + xs[0]) / 2 : leaves++);
    }
    arrange(0);
    const span = max(1, max(...depth)),
      width = min(148, 550 / max(1, leaves - 1)),
      height = min(112, 260 / span);
    const x = (i) => 370 + (order[i] - (leaves - 1) / 2) * width,
      y = (i) => (span === 1 ? 147 + 112 * depth[i] : 90 + depth[i] * height);
    const replay = ran && !trying;
    const opened = replay ? new Set(seq.filter((id) => id >= 0 && id < n)) : hand;
    const tips = [...opened].filter((k) => !children[k].some((j) => opened.has(j)));
    const sum = (list) => [...opened].reduce((s, k) => s + list[k], 0);
    const spent = sum(cost),
      staff = crews != null,
      over = spent > budget || (staff && tips.length > crews);
    const size = min(35, max(6, min(width * 0.32, height * 0.39)));
    heading(
      `Water ${spent} / ${budget}`,
      staff ? `Crews ${tips.length} / ${crews}` : `${tips.length} open tips`,
    );
    function turn(i) {
      if (ran && !trying) {
        hand = new Set(opened);
        trying = true;
        $("#message").classList.add("submittedPlan");
      }
      if (hand.has(i)) {
        function shut(k) {
          hand.delete(k);
          children[k].forEach(shut);
        }
        shut(i);
      } else for (let k = i; k !== -1; k = parents[k]) hand.add(k);
    }
    if (n > 14 || size <= 14) {
      const bad = seq.find((id) => id > 0 && id < n && !opened.has(parents[id]));
      const columns = [198, 296, 391, 491, 620];
      ["Gate", "Parent", "Cost", "Gain", "Flow"].forEach((v, j) => text(columns[j], 52, v, gold, 19));
      lakeTheatre.bird(c, time, art, 83, 213, 122 * stretch, 0);
      ledger(
        parents.map((_, i) => i),
        bad ?? seq.find((id) => id >= 0 && id < n) ?? 0,
        (i, y) => {
          const col = i === bad ? red : opened.has(i) ? green : cream;
          stamp(198, y, 68, 39, null, i, opened.has(i) ? "#217381" : "#52303b");
          [
            i ? parents[i] : "root",
            cost[i],
            `+${gain[i]}`,
            tips.includes(i) ? "tip" : opened.has(i) ? "open" : "closed",
          ].forEach((v, j) => text(columns[j + 1], y, v, col));
          spot(
            198,
            y,
            29,
            `Gate ${i}   ·   ${children[i].length ? "feeds " + children[i].slice(0, 10).join(", ") : "no children"}   ·   G to turn`,
            () => turn(i),
          );
        },
      );
      footer(
        `${replay ? "Your plan" : "By hand"}   ·   ${sum(gain)} squares${over ? "   ·   over limit" : ""}`,
        "Tap a gate or press G. Page Up and Page Down turn the page.",
      );
      return;
    }
    for (let i = 1; i < n; i++) {
      const j = parents[i],
        a = x(j),
        b = y(j),
        u = x(i),
        v = y(i);
      const fill = opened.has(i),
        flow = smooth((age - 0.55 * (depth[i] - 1)) / 0.59);
      const curve = (q) => [a + (u - a) * smooth(q), b + (v - b) * q];
      const ribbon = Array.from({ length: 23 }, (_, j) => curve(j / 22));
      path(ribbon, "#351c2b", 14);
      path(ribbon, "#ad5e38", 10);
      path(ribbon, "#4c3541", 6);
      if (fill) {
        path(ribbon.slice(0, replay ? round(23 * flow) : 23), opened.has(j) ? green : red, 5);
        const z = (time * 0.73 + i * 0.37) % 1;
        if (!replay || z < flow) ellipse(c, ...curve(z), 3.5, 3.5, cream);
      }
    }
    for (let i = 0; i < n; i++) {
      const a = x(i),
        b = y(i),
        on = opened.has(i),
        tip = tips.includes(i),
        wet = on && (!replay || age > depth[i] * 0.5);
      if (wet) glow(c, a, b, 1.65 * size, over ? "#ff6124" : "#44ffdb", 0.59);
      terrace(a, b, size, i, wet);
      if (size > 14) {
        text(a, b - 2, i, cream, 22);
        const tag = b + size * 0.78 + 12;
        c.fillStyle = "#101931";
        c.fillRect(a - 31, tag - 10, 62, 21);
        text(a, tag, `${cost[i]}  /  +${gain[i]}`, gold, 17, "center", min(60, width * 0.92));
        if (tip && staff) {
          path(
            [
              [a + 21, b - 9],
              [a + 29, b - 33],
            ],
            cream,
            2,
          );
          path(
            [
              [a + 29, b - 33],
              [a + 54, b - 26 + 3 * sin(time * 2 + i)],
              [a + 25, b - 20],
            ],
            null,
            0,
            over ? red : green,
          );
        }
      }
      spot(
        a,
        b,
        max(12, size + 7),
        `Gate ${i}  ·  ${i ? "parent " + parents[i] : "root"}  ·  costs ${cost[i]}  ·  adds ${gain[i]} squares`,
        () => turn(i),
      );
    }
    if (n <= 9 && !children.some((_, i) => x(i) > 492 && y(i) > 313)) {
      const nod = reduce.matches ? 0 : sin(PI * sat((t - lastTap) / 0.7));
      lakeTheatre.bird(c, time, art, 622, 366, 103 * stretch, nod);
    }
    footer(
      `${replay ? "Your plan" : trying ? "By hand  ·  Replay restores your plan" : "Try the gates"}   ·   ${sum(gain)} squares${over ? "   ·   over limit" : ""}`,
      "Tap a gate or press G to try it. Numbers below: cost / +squares.",
    );
  }
  function draw(r, panorama) {
    const canvas = $("#sky");
    c = canvas.getContext("2d");
    job = r?.level ?? stage();
    test = r?.problem ?? tests(stage())[selected];
    const show = !!r && !r.error && !dirty;
    if (reference !== test || selectedResult !== latest || show !== ran) {
      reset();
      reference = test;
      selectedResult = latest;
    }
    spots = [];
    receipts = show && !r.focus ? r.receipts : null;
    ran = show;
    answer = ran ? r.answer : undefined;
    seq = Array.isArray(answer) && answer.every(int) ? answer : [];
    grade = r?.pass ? green : red;
    time = reduce.matches ? 0 : t;
    age = ran ? (reduce.matches ? 50 : max(0, t - epoch)) : 0;
    small = canvas.clientWidth < 530;
    stretch = min(1.22, max(0.76, ((W / H) * canvas.clientHeight) / max(1, canvas.clientWidth)));
    c.save();
    c.setTransform(canvas.width / W, 0, 0, canvas.height / H, 0, 0);
    c.clearRect(0, 0, W, H);
    if (!panorama) theatre().sky(c, time, art, W, H, job, W / 2);
    const shade = c.createLinearGradient(0, 320, 0, 500);
    shade.addColorStop(0, "#101a3000");
    shade.addColorStop(1, "#081533c9");
    c.fillStyle = shade;
    c.fillRect(0, 320, W, 180);
    if (chapter === 3) (job < 4 ? loom : fleet)(test.args);
    else (job < 2 ? waterline : job < 5 ? survey : gates)(test.args);
    c.restore();
  }
  return { theatre, reset, draw, hit, key, pick };
})();
