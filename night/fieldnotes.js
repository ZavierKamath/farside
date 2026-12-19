// The first test call is also the worked example. These layouts follow its geometry.
function fieldFigure(chapter, level, practice) {
  const { args, expected } = practice ? book.practice[level] : book.sets[level][0];
  const gold = "#ffd092",
    teal = "#92d6c7",
    ink = "#f4ede0",
    dim = "#bbb9b9",
    guide = "#74747c",
    faint = "#44464d",
    paper = "#1b1c21",
    rock = "#4c4749",
    water = "#2c5d64";
  const escape = (s) => String(s).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll('"', "&quot;");
  const each = (items, draw) => items.map(draw).join("");
  const repeat = (n, draw) => Array.from({ length: n }, (_, i) => draw(i)).join("");
  function figure(height, alt, drawing, caption) {
    return `<figure class="rule-figure"><svg viewBox="0 0 320 ${height}" role="img" aria-label="${escape(alt)}">${drawing}</svg><figcaption>${escape(caption)}</figcaption></figure>`;
  }
  const text = (x, y, s, color = ink, note = false) =>
    `<text x="${x}" y="${y + 5}" text-anchor="middle" fill="${color}"${note ? ' class="note"' : ""}>${escape(s)}</text>`;
  const label = (x, y, s, color = dim) => text(x, y, s, color, true);
  const path = (d, color = guide, width = 1.3, dash = "") =>
    `<path d="${d}" stroke="${color}" stroke-width="${width}"${dash ? ` stroke-dasharray="${dash}"` : ""}/>`;
  const rect = (x, y, w, h, fill, stroke = "none") =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" stroke="${stroke}"/>`;
  const ring = (x, y, color, r = 11) =>
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${paper}" stroke="${color}"/>`;
  const bracket = (x, end, y, color, h = 5) => path(`M${x} ${y + h}v${-h}H${end}v${h}`, color);
  function arrow(x, y, u, v, color) {
    const angle = (Math.atan2(v - y, u - x) * 180) / Math.PI;
    return (
      path(`M${x} ${y}L${u} ${v}`, color, 1.7) +
      `<g transform="translate(${u} ${v}) rotate(${angle})">${path("M-5 -3L0 0L-5 3", color, 1.7)}</g>`
    );
  }

  // The Way Home
  function unroll() {
    const [pulses] = args;
    const step = practice ? 60 : 27,
      start = 190 - (step * (expected.length - 1)) / 2;
    let offset = 0;
    return figure(
      118,
      practice
        ? "One 7 followed by two 3s makes 7, 3, 3."
        : "Three 2s, one 8, two 0s and three 5s make nine pixels.",
      label(29, 13, "Count", gold) +
        label(29, 41, "Shade", teal) +
        label(29, 96, "Strip") +
        repeat(pulses.length / 2, (i) => {
          const count = pulses[2 * i],
            shade = pulses[2 * i + 1];
          const a = start + step * offset,
            b = a + step * (count - 1),
            mid = (a + b) / 2;
          offset += count;
          return (
            text(mid, 13, count, gold) +
            text(mid, 41, shade, teal) +
            path(`M${mid} 54V64M${a} 64H${b}`, guide) +
            repeat(count, (j) => {
              const x = a + j * step,
                light = 11 + shade * 8;
              return (
                path(`M${x} 64V76`, teal) +
                rect(x - 12, 81, 24, 30, `hsl(37 24% ${light}%)`, guide) +
                text(x, 96, shade)
              );
            })
          );
        }),
      practice
        ? "Read the numbers in pairs. The pair 1, 7 gives one 7. The pair 2, 3 gives two 3s."
        : "The pair 2, 0 adds two dark pixels. Zero is the shade, not the count.",
    );
  }

  function collate() {
    const [n, slips] = args;
    if (practice) {
      const x = (i) => 105 + 84 * i;
      return figure(
        143,
        "The slips arrive in order 2, 0, 1 with shades 7, 4, 5. Sort by position to get 4, 5, 7.",
        label(33, 12, "Pixel") +
          label(33, 36, "Shade") +
          label(33, 105, "Pixel") +
          label(33, 129, "Shade") +
          each(slips, ([strip, , shade], i) => {
            const color = strip === 2 ? gold : teal;
            const d = `M${x(i)} 49C${x(i)} 72 ${x(strip)} 68 ${x(strip)} 89`;
            return (
              text(x(i), 12, strip, dim) +
              text(x(i), 36, shade, color) +
              path(d, paper, 6) +
              path(d, color, 1.7) +
              path(`M${x(strip) - 4} 84l4 5l4 -5`, color, 1.7) +
              text(x(strip), 105, strip, dim) +
              text(x(strip), 129, shade, color)
            );
          }),
        "All three slips have version 0. Shade 7 belongs to pixel 2, so it goes last.",
      );
    }
    const x = (i) => 79 + 43 * i;
    return figure(
      163,
      "Pixel 0 keeps version 2 because version 3 is unreadable. Pixel 2 uses version 1. Pixels 1 and 3 have no readable shade. The result is 4, minus 1, 6, minus 1, 2, 8.",
      label(29, 12, "Pixel") +
        label(29, 148, "Result") +
        path("M6 131H313") +
        repeat(4, (i) => label(29, 40 + 24 * i, `v${3 - i}`)) +
        repeat(
          n,
          (i) =>
            path(`M${x(i)} 28V124`, faint, 1, "2 4") +
            text(x(i), 12, i, dim) +
            text(x(i), 148, expected[i], expected[i] === -1 ? teal : gold),
        ) +
        each(slips, ([strip, version, shade]) => {
          const a = x(strip),
            b = 112 - 24 * version;
          return (
            text(a, b, shade, shade === -1 ? teal : shade === expected[strip] ? gold : dim) +
            (shade === -1 ? path(`M${a - 10} ${b + 7}l20 -14`, teal, 1.6) : "")
          );
        }),
      "Read each column from the newest version down. Skip −1. Pixel 1 has only a bad slip, and pixel 3 has no slip at all.",
    );
  }

  function stitch() {
    const [left, right] = args,
      start = expected.length - right.length;
    const x = (i) => (practice ? 95 + i * 62 : 76 + i * 37);
    const color = (i) => (i >= start && i < left.length ? gold : ink);
    return figure(
      145,
      practice
        ? "The last 7 on the left and the first 7 on the right share a position. Keep 1, 4, 7, 2."
        : "The last four shades 2, 5, 2, 5 match the first four on the right. Keep 7, 2, 5, 2, 5, 8, 9.",
      label(30, 48, "Left") +
        label(30, 85, "Right") +
        label(30, 130, "Joined") +
        label((x(start) + x(left.length - 1)) / 2, 12, practice ? "1 match" : "4 matches", gold) +
        bracket(x(start) - 12, x(left.length - 1) + 12, 27, gold) +
        each(left, (v, i) => text(x(i), 48, v, color(i)) + (i >= start ? path(`M${x(i)} 60V73`, gold) : "")) +
        each(right, (v, i) => text(x(start + i), 85, v, color(start + i))) +
        path("M65 107H311") +
        each(expected, (v, i) => text(x(i), 130, v, color(i))),
      practice
        ? "Line up the two 7s. Only the 2 sticks out past the end of the left strip."
        : "You could line up just the last 2 and 5. But four shades match, so only 8 and 9 need to be added.",
    );
  }

  function mend() {
    const [strip, sums] = args;
    const x = (i) => (practice ? 45 + 76 * i : 32 + 64 * i);
    const row = (y, solved) =>
      each(strip, (v, i) =>
        text(x(i), y, v === -1 ? (solved ? expected[i] : "?") : v, v === -1 ? gold : dim),
      );
    if (practice)
      return figure(
        133,
        "The first pair totals 5, so the gap is 5 minus 2. The second totals 9, so the gap is 9 minus 4. The strip is 2, 3, 4, 5.",
        row(47, false) +
          each(sums, ([, , v], i) => {
            const mid = x(i * 2) + 38;
            return (
              bracket(mid - 56, mid + 56, 26, teal) +
              text(mid, 12, v, teal) +
              text(mid, 79, `${v} − ${strip[i * 2]} = ${expected[i * 2 + 1]}`, gold)
            );
          }) +
          path("M15 99H305") +
          row(118, true),
        "Each total covers two places. Subtract the shade you know to find its neighbor.",
      );
    return figure(
      171,
      "The three gaps total 12. The first pair totals 7, leaving 5 on the right. The last pair totals 9, leaving 3 on the left. The strip is 2, 3, 4, 5, 5.",
      text(160, 13, "19 − 2 − 5 = 12", gold) +
        bracket(73, 247, 29, gold) +
        row(49, false) +
        bracket(78, 178, 78, teal, -6) +
        text(128, 78, 7, teal) +
        text(232, 78, "12−7=5", gold) +
        bracket(142, 242, 110, teal, -6) +
        text(192, 110, 9, teal) +
        text(88, 110, "12−9=3", gold) +
        path("M15 132H305") +
        row(153, true),
      "Subtract each pair from 12 to find the gap outside it. The middle shade is 7 − 3 = 4.",
    );
  }

  // Time runs left to right. A circle is a sail at a particular tick, not a link index.
  function schedule(end, bottom) {
    const links = args[1],
      x = (t) => 48 + (254 * t) / end;
    const ticks =
      label(18, 12, "Tick") +
      repeat(end + 1, (t) => text(x(t), 12, t, dim) + path(`M${x(t)} 27V${bottom}`, faint, 1, "2 4"));
    const sail = (t, y, id, color) => ring(x(t), y, color, 10) + text(x(t), y, id, color);
    function link(index, y, v, color, side) {
      const [, , from, to] = links[index],
        a = x(from),
        b = x(to),
        length = Math.hypot(b - a, v - y);
      const dx = (b - a) / length,
        dy = (v - y) / length;
      return (
        arrow(a + 11 * dx, y + 11 * dy, b - 13 * dx, v - 13 * dy, color) +
        (side ? text((a + b) / 2 + dy * side * 14, (y + v) / 2 - dx * side * 14, `#${index}`, color) : "")
      );
    }
    const wait = (from, to, y, v = y) => path(`M${x(from)} ${y}L${x(to)} ${v}`, dim, 1.5, "3 3");
    function route(ids, y, color, numbered = true) {
      let at = 0,
        stops = sail(0, y, 0, color),
        lines = "";
      for (const id of ids) {
        const [source, dest, from, to] = links[id];
        if (from > at) {
          lines += wait(at, from, y);
          stops += sail(from, y, source, color);
        }
        lines += link(id, y, y, color, numbered ? 1 : 0);
        stops += sail(to, y, dest, color);
        at = to;
      }
      return lines + stops;
    }
    function key(y) {
      return (
        ring(90, y, ink, 8) +
        label(117, y, "Sail", ink) +
        text(185, y, "#", ink) +
        label(224, y, "Contact", ink)
      );
    }
    return { ticks, sail, link, wait, route, key };
  }

  function arrival() {
    if (practice) {
      const { ticks, route } = schedule(5, 90);
      return figure(
        96,
        "Sail 0 sends at tick 0. Sail 1 receives at tick 2 and sends at tick 3. The Moon, sail 2, receives at tick 5.",
        ticks + label(19, 63, "Sail") + route([0, 1], 63, gold, false) + label(175, 39, "wait", dim),
        "Sail 1 holds the strip for one tick. Its next contact leaves at 3 and reaches the Moon at 5.",
      );
    }
    const { ticks, route, sail, link } = schedule(10, 164);
    return figure(
      174,
      "Sail 0 waits until tick 1. Sail 2 receives and forwards at tick 6. Sail 4 receives at tick 8. Sail 1 receives at 4, too late for the departure at 3. Going through sail 3 takes until tick 10.",
      ticks +
        label(19, 59, "Sail") +
        route([3, 0], 59, gold, false) +
        label(60, 35, "wait") +
        label(200, 82, "no wait", gold) +
        route([1, 4, 5], 106, teal, false) +
        label(19, 106, "Sail") +
        link(2, 150, 150, dim, 0) +
        sail(3, 150, 1, dim) +
        sail(5, 150, 4, dim) +
        path("M114 159l20 -18", ink, 2) +
        label(77, 150, "missed"),
      "Sail 1 gets the strip at tick 4, after the tick 3 departure. Sail 2 can send it on the very tick it arrives, reaching the Moon at 8.",
    );
  }

  function reserve() {
    const [n, , deadline] = args,
      top = 53,
      mid = 99,
      bottom = 145;
    const { ticks, link, sail, wait, key } = schedule(deadline, 166);
    const split = expected.indexOf(-1),
      upper = expected.slice(0, split),
      lower = expected.slice(split + 1);
    function arm(ids, y, color, side) {
      return each(ids, (id, i) => {
        const [, dest, , at] = args[1][id],
          last = at === deadline;
        return link(id, i ? y : mid, last ? mid : y, color, side) + (last ? "" : sail(at, y, dest, color));
      });
    }
    return figure(
      201,
      practice
        ? "Contacts 0 and 1 go through sail 1. Contacts 2 and 3 go through sail 2. Both routes reach sail 3 at tick 2, using four separate contacts."
        : "Use contacts 0, 3, 4, 5 and contacts 6, 7, 8, 2. Both routes reach sail 7 at tick 4 in eight contacts. Contact 1 crosses between routes and would prevent a second delivery.",
      ticks +
        (practice
          ? ""
          : link(1, top, mid, dim, -1) +
            wait(2, 3, mid, bottom) +
            sail(2, mid, 2, dim) +
            label(218, 108, "wait")) +
        arm(upper, top, gold, 1) +
        arm(lower, bottom, teal, -1) +
        sail(0, mid, 0, ink) +
        sail(deadline, mid, n - 1, ink) +
        key(187),
      practice
        ? "Both routes arrive at tick 2. Read the contact numbers along each route and put −1 between them: 0, 1, −1, 2, 3."
        : "The shortcut through #1 takes #0 from the top route and #2 from the bottom. That leaves no second route. Use four contacts on each arm instead.",
    );
  }

  function deliver() {
    const { ticks, route, key } = schedule(6, practice ? 124 : 293);
    if (practice)
      return figure(
        154,
        "Sail 0 waits one tick. Contacts 1 and 2 reach the Moon at tick 4. Direct contact 0 arrives at tick 6.",
        ticks + route(expected, 56, gold) + route([0], 104, dim) + label(69, 34, "wait") + key(140),
        "The direct contact takes six ticks. Even with a tick of waiting, contacts 1 and 2 get the strip there two ticks sooner.",
      );
    return figure(
      326,
      "Contact 9 arrives at tick 2. Contacts 0, 3, 4, 5 and contacts 6, 7, 8, 2 arrive at tick 4. Using 0, 1, 2 for B would force C to wait for contact 10, arriving at tick 6.",
      ticks +
        label(18, 54, "A", gold) +
        route([9], 54, gold) +
        label(18, 101, "B", gold) +
        route([0, 3, 4, 5], 101, gold) +
        label(18, 148, "C", teal) +
        route([6, 7, 8, 2], 148, teal) +
        path("M230 33V163", gold, 1.4, "3 4") +
        label(269, 80, "Last at 4", gold) +
        path("M8 185H75M245 185H312") +
        label(160, 185, "If B takes the shortcut", ink) +
        label(18, 230, "B") +
        route([0, 1, 2], 230, dim) +
        label(18, 277, "C") +
        route([10], 277, dim) +
        label(175, 259, "wait") +
        label(269, 240, "Last at 6", dim) +
        path("M302 251V261", dim) +
        key(312),
      "Keep A on #9. The top plan takes 1 + 4 + 4 = 9 contacts. The shortcut cuts that to 1 + 3 + 1 = 5, but the last strip arrives two ticks later.",
    );
  }

  // The First Skip
  function depth() {
    const [floor, surface] = args,
      y = (h) => 187 - 20 * h,
      top = y(surface),
      base = y(floor);
    const edge = practice ? 196 : 130;
    return figure(
      203,
      practice
        ? "The floor is at 3 and the surface at 8 on the same scale. Five steps of water lie above the rock."
        : "The floor at 7 stands three steps above the water at 4. The top is dry, so depth is zero.",
      rect(40, top, edge - 40, y(0) - top, water) +
        rect(130, base, 66, y(0) - base, rock) +
        path(`M40 ${top}H${edge}`, teal, 2) +
        path(`M130 ${y(0)}V${base}H196V${y(0)}`, gold, 1.6) +
        path(`M40 ${y(0)}H196M40 ${y(0)}V17`, dim) +
        repeat(9, (h) => {
          const c = h === floor ? gold : h === surface ? teal : dim;
          return (
            text(20, y(h), h, c) +
            path(`M36 ${y(h)}h8`, c) +
            (h === floor ? path(`M45 ${base}H130`, gold, 1, "3 4") : "")
          );
        }) +
        label(85, top - 12, "Surface", teal) +
        label(163, base + 13, "Floor", gold) +
        (practice
          ? path(`M201 ${top}h7V${base}h-7`, teal) +
            repeat(4, (i) => path(`M202 ${y(floor + i + 1)}h6`, teal)) +
            text(262, (top + base) / 2, "8 − 3 = 5", teal)
          : path(`M199 ${base}h21`, gold) +
            label(264, base, "Dry", gold) +
            text(260, base + 30, "Depth 0", gold)),
      practice
        ? "Count the spaces between marks 3 and 8. There are five, even though the surface reads 8."
        : "Water reaches only mark 4. None sits on top of the rock at 7, so the depth is 0, not −3.",
    );
  }

  function gauge() {
    const [floors, supply] = args,
      y = (h) => 137 - 20 * h,
      left = 40,
      w = practice ? 58 : 35,
      end = left + floors.length * w;
    const used = floors.reduce((n, h) => n + Math.max(0, expected - h), 0);
    return figure(
      170,
      practice
        ? "Three floors at 2 each hold two units. Six units bring the surface to 4. Another layer would need three more units."
        : "At surface 4 the depths are 0, 3, 1, 3, 0. Seven of eight units fit. Reaching 5 would need ten units.",
      repeat(
        7,
        (h) => text(20, y(h), h, h === expected ? teal : dim) + path(`M34 ${y(h)}H${end}`, faint, 1),
      ) +
        each(floors, (h, i) => {
          const x = left + i * w,
            d = Math.max(0, expected - h);
          return (
            rect(x, y(h), w, h * 20, rock, paper) +
            text(x + w / 2, y(h) + 10, h, gold) +
            repeat(d, (j) => rect(x, y(h + j + 1), w, 20, water, paper)) +
            (h <= expected ? path(`M${x + 2} 54V40h${w - 4}v14`, dim, 1, "3 3") : "") +
            text(x + w / 2, 154, d, d ? teal : dim)
          );
        }) +
        path(`M${left} 137V12M${end} 137V12`, guide, 2) +
        path(`M${left} 57H${end}`, teal, 1.8, "4 3") +
        label(266, 57, "Mark 4", teal) +
        text(265, 90, `${used} of ${supply}`, ink) +
        label(265, 110, "used") +
        label(266, 154, "Depth", teal),
      practice
        ? "Two layers of three use all 6 units. Add those two layers to the floor height of 2 to get mark 4."
        : "At mark 4 the wet columns hold 3 + 1 + 3 = 7. Mark 5 needs 7 + 3 = 10, more than the 8 available.",
    );
  }

  function sill() {
    const [ground] = args,
      cols = ground[0].length,
      size = practice ? 36 : 28,
      top = 31;
    function map(cx, output) {
      const left = cx - (size * cols) / 2;
      return each(ground.flat(), (floor, i) => {
        const x = left + size * (i % cols),
          y = top + size * Math.floor(i / cols),
          h = expected[i];
        const c = h === 4 ? gold : h === 3 ? teal : dim;
        return (
          rect(x, y, size, size, h === 4 ? "#614831" : h === 3 ? water : "#35353c", paper) +
          text(x + size / 2, y + size / 2, output ? h : floor, c)
        );
      });
    }
    return figure(
      155,
      practice
        ? "The center floor is 1. The lowest rim is the 4 above it. Only the center changes, from 1 to 4."
        : "From the two low floors on the left, cross the 4, then follow 1 and 2 to the edge at 3. Left escape levels are 4. Right escape levels are 3. Other floors stay unchanged.",
      label(76, 13, "Floor") +
        label(244, 13, "Escape level") +
        map(76, false) +
        map(244, true) +
        (practice
          ? arrow(76, 75, 76, 60, gold) + arrow(140, 85, 180, 85, dim)
          : arrow(48, 92, 48, 82, gold) +
            arrow(56, 73, 67, 73, gold) +
            arrow(84, 73, 95, 73, gold) +
            arrow(104, 81, 104, 92, teal) +
            arrow(112, 101, 123, 101, teal) +
            arrow(140, 101, 165, 101, teal)),
      practice
        ? "Water can leave through the 4 above the center before it reaches any of the 5s. The rim cells are already at the edge."
        : "The right pocket drains at 3. The left one has to spill over the 4 first. Read the right grid one row at a time.",
    );
  }

  function soundings() {
    const [, marks] = args;
    if (practice) {
      return figure(
        143,
        "At mark 2 the center holds 2 minus 1, or 1. At mark 5 water escapes at 4, so the center holds 4 minus 1, or 3.",
        each(marks, (mark, i) => {
          const x = 74 + i * 156;
          return (
            label(x, 12, `Mark ${mark}`) +
            rect(x - 23, 99, 46, 15, rock) +
            repeat(expected[i], (j) => rect(x - 23, 84 - 15 * j, 46, 15, water, paper)) +
            path(`M${x - 23} 39v75h46V54h40`, gold, 1.7) +
            path(`M${x - 34} ${114 - 15 * mark}h68`, teal, 1.5, "3 3") +
            text(x - 39, 99, 1, gold) +
            text(x + 36, 68, 4, gold) +
            (i ? arrow(x + 3, 53, x + 58, 53, teal) : "") +
            text(x, 131, `${Math.min(mark, 4)} − 1 = ${expected[i]}`, teal)
          );
        }),
        "The floor is at 1. A mark of 5 still leaves only three steps of water because the rim spills at 4.",
      );
    }
    const x = (i) => 97 + 49 * i;
    function pocket(y, cap, color, name) {
      return (
        label(38, y - 25, name, color) +
        label(38, y - 2, `cap ${cap}`, dim) +
        each(marks, (mark, i) => {
          const h = Math.min(mark, cap),
            a = x(i) - 16;
          return (
            each([1, 2], (floor, j) => {
              const u = a + 16 * j;
              return (
                rect(u, y - 8 * floor, 16, 8 * floor, rock, paper) +
                repeat(Math.max(0, h - floor), (k) => rect(u, y - 8 * (floor + k + 1), 16, 8, water, paper))
              );
            }) +
            path(`M${a - 1} ${y - 8 * cap}h34`, color, 1.5) +
            text(x(i), y + 12, `${Math.max(0, h - 1)}+${Math.max(0, h - 2)}`, color)
          );
        })
      );
    }
    return figure(
      194,
      "Each pocket has floors 1 and 2. For marks 0, 2, 3, 4, 7 the left pocket holds 0, 1, 3, 5, 5. The right holds 0, 1, 3, 3, 3. Totals are 0, 2, 6, 8, 8.",
      label(38, 12, "Mark") +
        each(marks, (m, i) => text(x(i), 12, m)) +
        pocket(63, 4, gold, "Left") +
        pocket(131, 3, teal, "Right") +
        path("M8 162H313") +
        label(38, 180, "Total") +
        each(expected, (v, i) => text(x(i), 180, v)),
      "Each pocket has floors at 1 and 2. At mark 4 the left holds 3 + 2, the right 2 + 1. Both spill before mark 7, so the total stays at 8.",
    );
  }

  function landing() {
    const [depths, minimum] = args,
      [top, left, bottom, right] = expected;
    const step = practice ? 43 : 29,
      start = practice ? 50 : 40,
      end = 34 + step * depths.length;
    const x = (i) => start + step * i,
      y = (i) => 34 + step * i;
    const w = right - left + 1,
      h = bottom - top + 1;
    return figure(
      end + 40,
      practice
        ? "Depths 2, 3, 2 all reach 2. The rectangle starts at row 0 column 1 and ends at row 0 column 3."
        : "Rows 1 through 3 and columns 2 through 4 have nine depths of at least 2. Depth 1 blocks both sides.",
      repeat(depths[0].length, (i) => text(x(i) + step / 2, 15, i, i >= left && i <= right ? gold : dim)) +
        each(
          depths,
          (row, r) =>
            text(18, y(r) + step / 2, r, r >= top && r <= bottom ? gold : dim) +
            each(row, (d, c) => {
              const inside = r >= top && r <= bottom && c >= left && c <= right;
              return (
                rect(x(c), y(r), step, step, inside ? "#614831" : d >= minimum ? water : "#35353c", paper) +
                text(x(c) + step / 2, y(r) + step / 2, d, inside ? gold : d >= minimum ? teal : dim)
              );
            }),
        ) +
        rect(x(left), y(top), step * w, step * h, "none", gold) +
        bracket(x(left), x(right + 1), end + 10, gold, -5) +
        text((x(left) + x(right + 1)) / 2, end + 26, `${h} × ${w} = ${h * w}`, gold) +
        (practice ? "" : path("M249 63h6v87h-6", gold) + label(286, 106, "3 rows", gold)),
      practice
        ? "Only columns 1 through 3 are at least 2 deep. The top and bottom are both row 0."
        : "The 1 at row 2 blocks a column on the left. The 1 at row 1 blocks one on the right. The nine squares run from (1, 2) to (3, 4).",
    );
  }

  function gates(crewed) {
    const [parent, cost, gain, budget, crews] = args;
    const pos = practice
      ? [
          [137, 47],
          [64, 104],
          [211, 104],
        ]
      : [
          [137, 47],
          [14, 96],
          [94, 96],
          [218, 96],
          [27, 145],
          [104, 145],
          [181, 145],
          [27, 194],
          [258, 145],
        ];
    const tips = expected.filter((i) => !expected.some((j) => parent[j] === i));
    const total = (values) => expected.reduce((n, i) => n + values[i], 0);
    function branch(i) {
      const [x, y] = pos[i],
        [u, v] = pos[parent[i]],
        mid = (v + y) / 2,
        open = expected.includes(i);
      return path(`M${u} ${v}V${mid}H${x}V${y}`, open ? gold : guide, open ? 1.8 : 1.3, open ? "" : "3 4");
    }
    function gate([x, y], i) {
      const open = expected.includes(i),
        c = open ? gold : dim;
      const crew = crewed && tips.includes(i);
      return (
        ring(x, y, open ? gold : guide) +
        text(x, y, i, c) +
        text(x + 23, y, cost[i], open ? teal : dim) +
        text(x + 46, y, `+${gain[i]}`, c) +
        (crew
          ? `<circle cx="${x}" cy="${y + 22}" r="3.5" fill="${ink}"/>` +
            `<path d="M${x - 6} ${y + 34}q0 -7 6 -7t6 7Z" fill="${ink}"/>` +
            label(x + 27, y + 27, "crew", ink)
          : "")
      );
    }
    const foot = (practice ? 142 : 232) + (crewed ? 22 : 0);
    return figure(
      foot + 16,
      `Open gates ${expected.join(", ")}. Spend ${total(cost)} of ${budget} units for ${total(gain)} squares.` +
        (crewed ? ` Only the open tips need a crew: ${tips.join(", ")}.` : ""),
      ring(65, 13, gold, 8) +
        label(94, 13, "Gate", gold) +
        label(157, 13, "Cost", teal) +
        label(228, 13, "+ Gain", gold) +
        each(pos, (_, i) => (i && !expected.includes(i) ? branch(i) : "")) +
        each(expected, (i) => (i ? branch(i) : "")) +
        each(pos, gate) +
        label(70, foot, `${total(cost)} of ${budget} units`, teal) +
        label(246, foot, `+${total(gain)} squares`, gold) +
        (crewed ? label(158, foot, `${crews} crew${crews === 1 ? "" : "s"}`, ink) : ""),
      crewed
        ? practice
          ? "One crew can watch only one tip. Open 0 and 2 for 2 + 5 = 7 squares. Gate 0 now has an open child, so it needs no crew."
          : "The crews watch gates 6 and 7. There is one unit left for gate 8, but opening it would make a third tip."
        : practice
          ? "Open 0 first, then both children. They cost 1 + 2 + 2 = 5 units and add 2 + 3 + 5 = 10 squares."
          : "Gates 0, 2, 4 and 7 cost 5 and add 26 squares. The other 5 units open 3, 6 and 8 for 17 more.",
    );
  }

  const jobs =
    chapter === 3
      ? [unroll, collate, stitch, mend, arrival, reserve, deliver]
      : [depth, gauge, sill, soundings, landing, () => gates(false), () => gates(true)];
  return jobs[level]();
}
