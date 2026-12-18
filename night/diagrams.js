// Small field sketches for the worked examples in both chapters of voice.json.
function ruleFigure(flight, level, practice) {
  const gold = "#ffd092",
    teal = "#92d6c7",
    ink = "#f4ede0",
    dim = "#bbb9b9",
    guide = "#66666c",
    faint = "#44464d",
    paper = "#1b1c21";

  function figure(height, alt, drawing, caption) {
    return `<figure class="rule-figure"><svg viewBox="0 0 320 ${height}" role="img" aria-label="${alt}">${drawing}</svg><figcaption>${caption}</figcaption></figure>`;
  }
  const each = (items, draw) => items.map(draw).join("");
  const repeat = (n, draw) => Array.from({ length: n }, (_, i) => draw(i)).join("");
  const text = (x, y, s, color = ink, note = false) =>
    `<text x="${x}" y="${y + 5}" text-anchor="middle" fill="${color}"${note ? ' class="note"' : ""}>${s}</text>`;
  const label = (x, y, s, color) => text(x, y, s, color, true);
  const path = (d, color = guide, width = 1.3, dash = "") =>
    `<path d="${d}" stroke="${color}" stroke-width="${width}"${dash ? ` stroke-dasharray="${dash}"` : ""}/>`;
  const dot = (x, y, color, r = 3.6) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}"/>`;
  const cross = (x, y, color) => path(`M${x - 4} ${y - 4}l8 8m0 -8l-8 8`, color, 1.8);
  const bracket = (a, b, y, color, h = 5) => path(`M${a} ${y + h}v${-h}H${b}v${h}`, color);
  function star(x, y, color, r = 7) {
    return `<g transform="translate(${x} ${y}) scale(${r / 8})">${dot(0, 0, color + "20", 8)}<path fill="${color}" d="M0 -9Q1 -1 8 0Q1 1 0 9Q-1 1 -8 0Q-1 -1 0 -9"/>${dot(0, 0, ink, 1.8)}</g>`;
  }
  function arrow(x, y, endX, endY, color) {
    const angle = (Math.atan2(endY - y, endX - x) * 180) / Math.PI;
    return (
      path(`M${x} ${y}L${endX} ${endY}`, color, 1.7) +
      `<g transform="translate(${endX} ${endY}) rotate(${angle})">${path("M-5 -3L0 0L-5 3", color, 1.7)}</g>`
    );
  }

  // The Long Night
  function clean() {
    if (practice) {
      return figure(
        122,
        "Readings 240 and 90 reach or exceed the cutoff. Keep 12, 11, 13, 12 and 14.",
        path("M6 96H314", guide) +
          path("M6 65H314", dim, 1, "3 4") +
          label(265, 46, "cutoff 90", dim) +
          each([12, 11, 240, 13, 12, 90, 14], (v, i) => {
            const x = 22 + 45 * i,
              y = 96 - (31 * v) / 90;
            return (
              path(`M${x} 95V${y}`, v >= 90 ? guide : gold, 2) +
              (v >= 90 ? cross(x, y, teal) : dot(x, y, gold)) +
              text(x, 111, v, v >= 90 ? teal : gold)
            );
          }),
        "Leave out 240 and 90. The other five average 12.4, which rounds to 12.",
      );
    }
    return figure(
      100,
      "Two groups of four span two units each. The group starting at 11 wins the tie.",
      bracket(8, 163, 25, gold) +
        label(85, 11, "4 starting at 11", gold) +
        each([11, 12, 12, 13, 14, 90, 240], (v, i) => {
          const x = 22 + 42 * i + (i > 4 ? 10 : 0);
          return (
            text(x, 49, v, i < 4 ? gold : dim) +
            (i < 4 ? dot(x, 34, gold, 2.5) : "") +
            (i > 0 && i < 5 ? dot(x, 64, teal, 2.5) : "")
          );
        }) +
        bracket(50, 205, 73, teal, -5) +
        label(127, 87, "4 starting at 12", teal),
      "Both groups span 2. Take the lower one: 11, 12, 12 and 13 average 12.",
    );
  }

  function stars() {
    return figure(
      127,
      "Clean brightnesses are 3, 12, 16, 4 and 11. Pixels 1 and 2 form one star. Pixel 4 stands alone.",
      path("M40 96H309") +
        path("M40 56H309", teal, 1, "3 4") +
        text(20, 56, 10, teal) +
        label(20, 114, "x", dim) +
        each([3, 12, 16, 4, 11], (v, i) => {
          const x = 65 + i * 55,
            y = 96 - 4 * v,
            peak = i === 2 || i === 4;
          return (
            path(`M${x} 96V${y}`, peak ? gold : guide, 2) +
            (peak ? star(x, y, gold, 10) : dot(x, y, v >= 10 ? teal : dim)) +
            text(x, y - (v < 10 ? 13 : 19), v, peak ? gold : ink) +
            text(x, 114, i, peak ? gold : dim)
          );
        }),
      "A brightness of 10 lights a pixel. Take the brightest in each run: x = 2 and x = 4.",
    );
  }

  function align() {
    const x = (v) => 49 + v * 4;
    return figure(
      139,
      "Slide shot positions 7, 22, 37 and 50 right by 3. The first three now line up with base stars.",
      label(26, 31, "Base", dim) +
        label(26, 116, "Shot", dim) +
        text(26, 77, "+3", teal) +
        each(
          [10, 25, 40, 61],
          (v, i) =>
            text(x(v), 12, v, i < 3 ? gold : dim) +
            star(x(v), 32, i < 3 ? gold : dim) +
            (i < 3 ? path(`M${x(v)} 43V57`, teal, 1.3, "2 4") : ""),
        ) +
        each(
          [7, 22, 37, 50],
          (v, i) =>
            text(x(v), 125, v, dim) +
            dot(x(v), 106, dim) +
            arrow(x(v) + 1, 100, x(v + 3) - 2, 78, teal) +
            star(x(v + 3), 68, i < 3 ? gold : dim),
        ) +
        text(x(53) + 19, 68, 53, dim),
      "Shift the shot by +3. Three stars line up, but 53 and 61 have no partner.",
    );
  }

  function track() {
    const positions = practice ? [8, 6, 4, 2, 0] : [10, 12, 14, 16, 18];
    const x = (v) => (practice ? 77 + v * 14 : 81 + (v - 10) * 12);
    const y = (i) => 32 + i * 24;
    return figure(
      146,
      practice
        ? "The stars at 3, 10 and 15 stay put. The other dot moves from 8 to 6, 4, 2 and 0."
        : "After alignment and star removal, the dot moves from 10 to 18. Position 12 is missing. The point at 27 is a speck.",
      label(21, 11, "Tick", dim) +
        label(55, 11, "x", dim) +
        each(practice ? [0, 2, 3, 4, 6, 8, 10, 15] : positions.concat(27), (v) =>
          text(x(v), 11, v, positions.includes(v) ? gold : dim),
        ) +
        each(
          positions,
          (_, i) =>
            text(21, y(i), i, dim) +
            path(`M46 ${y(i)}H306`, faint, 1) +
            (practice ? each([3, 10, 15], (v) => star(x(v), y(i), dim, 5)) : ""),
        ) +
        path(`M${x(positions[0])} 32L${x(positions[4])} 128`, gold, 1.5, "4 4") +
        each(positions, (v, i) =>
          !practice && i === 1
            ? `<circle cx="${x(v)}" cy="${y(i)}" r="5" fill="${paper}" stroke="${gold}"/>` +
              label(146, y(i), "missing", gold)
            : dot(x(v), y(i), gold, 4.5),
        ) +
        (practice ? "" : dot(x(27), y(3), dim) + label(251, y(3), "speck", dim)),
      practice
        ? "Ignore the fixed stars. Start at 8 and move 2 left each tick."
        : "The dot moves 2 right each tick, even when the camera misses it at 12.",
    );
  }

  function period() {
    const x = (t) => 7 + 9 * t;
    return figure(
      123,
      "Dips at ticks 2, 7, 12, 22, 27 and 32 fit a gap of 5. The dip at 17 went unseen." +
        (practice ? "" : " Tick 16 is off the beat."),
      bracket(x(2), x(7), 26, gold) +
        label(48, 12, "5 ticks", gold) +
        (practice
          ? bracket(x(12), x(22), 26, teal) + label(160, 12, "10 ticks", teal)
          : label(121, 12, "16 off beat", teal) + path("M131 24L151 36", teal) + cross(151, 36, teal)) +
        each([2, 7, 12, 17, 22, 27, 32], (t) => {
          const a = x(t),
            seen = t !== 17;
          return (
            (seen ? "" : path(`M${a - 18} 43h36`, guide)) +
            path(
              `M${a - 18} 43h6c8 0 4 25 12 25s4 -25 12 -25h6`,
              seen ? gold : teal,
              1.8,
              seen ? "" : "3 4",
            ) +
            text(a, 88, t, seen ? ink : teal) +
            (t < 32 ? path(`M${a + 18} 43h9`, gold, 1.8) : "")
          );
        }) +
        label(160, 110, "missed", teal),
      "Start at 2 and count by 5. The 10 ticks from 12 to 22 cover two beats.",
    );
  }

  function plan() {
    if (practice) {
      const minute = (x, y, color) =>
        `<circle cx="${x}" cy="${y}" r="10" stroke="${color}"/>` + path(`M${x} ${y - 6}v6l4 2`, color, 1.6);
      return figure(
        112,
        "Slots 0 and 1 fill all four minutes for 11 value. Slot 2 alone uses three minutes for 9 value.",
        label(38, 12, "Slots", dim) +
          label(159, 12, "Minutes", dim) +
          label(280, 12, "Value", dim) +
          text(38, 42, "0 + 1", gold) +
          text(38, 86, "2", teal) +
          text(280, 42, "5+6=11", gold) +
          text(280, 86, 9, teal) +
          repeat(4, (i) => minute(102 + i * 38, 42, gold)) +
          repeat(3, (i) => minute(102 + i * 38, 86, teal)) +
          '<circle cx="216" cy="86" r="10" stroke="#88878a" stroke-dasharray="2 4"/>' +
          bracket(88, 154, 60, gold, -4) +
          bracket(164, 230, 60, gold, -4) +
          bracket(88, 192, 104, teal, -4),
        "Slots 0 and 1 fit together. Slot 2 leaves just one minute, too little for another photo.",
      );
    }
    return figure(
      132,
      "Slot 0 at tick 0 points at 0. After one tick to reset and one tick to move, slot 2 at tick 2 points at 1. Slot 1 is too far away.",
      label(20, 119, "Tick", dim) +
        each(
          [0, 1, 4],
          (v) => text(19, 96 - v * 20, `x=${v}`, dim) + path(`M38 ${96 - v * 20}H299`, faint, 1),
        ) +
        each([0, 1, 2], (i) => text(61 + i * 104, 119, i, dim)) +
        path("M61 96L165 16", guide, 1.5, "3 5") +
        cross(165, 16, teal) +
        label(199, 15, "slot 1", teal) +
        arrow(61, 96, 164, 96, gold) +
        arrow(165, 96, 262, 77, gold) +
        dot(61, 96, gold) +
        dot(269, 76, gold) +
        label(113, 83, "reset", gold) +
        label(209, 69, "move", gold) +
        label(57, 68, "slot 0", gold) +
        label(269, 57, "slot 2", gold),
      "Two ticks let the telescope reset and move one position. Reaching slot 1 would take five ticks.",
    );
  }

  function watch() {
    if (practice) {
      return figure(
        130,
        "At tick 2 the star is at 12 and the aim is 14, within two pixels. At tick 14 the star is at 24 and the aim is 30, too far away.",
        each([2, 14], (t, i) => {
          const y = 34 + 61 * i,
            x = i ? 290 : 202;
          return (
            label(30, y, `Tick ${t}`, dim) +
            path(`M70 ${y}H308`) +
            path(`M114 ${y}h88`, gold, 3) +
            repeat(11, (j) => path(`M${70 + j * 22} ${y - 3}v6`, dim, 1)) +
            star(158, y, gold, 10) +
            label(158, y - 21, `star ${10 + t}`, gold) +
            path(`M${x - 5} ${y + 10}l5 -7l5 7`, teal, 2) +
            label(x, y + 22, `aim ${i ? 30 : 14}`, teal)
          );
        }),
        "Both ticks are crossings. Only the first aim is within 2 pixels of the star.",
      );
    }
    return figure(
      111,
      "Slots 1 and 4 lose 12 and keep 2. Slots 2 and 3 lose 5 and keep 5.",
      label(34, 12, "Slots", dim) +
        label(143, 12, "Value lost", dim) +
        label(269, 12, "Kept", dim) +
        each(
          [
            [12, 2],
            [5, 5],
          ],
          ([lost, kept], i) => {
            const y = 43 + i * 42;
            return (
              text(34, y, i ? "2 + 3" : "1 + 4", i ? gold : ink) +
              repeat(lost, (j) => star(83 + 9 * j, y, dim, 4)) +
              path(`M79 ${y + 5}l${lost * 9} -10`, teal, 1.8) +
              text(207, y, lost, teal) +
              repeat(kept, (j) => star(237 + j * 11, y, gold, 5)) +
              text(298, y, kept, gold)
            );
          },
        ),
      "If a flare ruins the best photo, slots 2 and 3 still earn 5 points instead of 2.",
    );
  }

  // Above the Lake
  function balloon(x, y) {
    return (
      `<g transform="translate(${x} ${y})"><path d="M-4 7C-18 -7 -9 -15 0 -15S18 -7 4 7Z" fill="${gold}"/>` +
      path("M-2 7C-7 -3 -5 -12 0 -15C5 -12 7 -3 2 7M-4 7l2 5h4l2 -5", "#a76c48", 1) +
      path("M-2 13h4", gold, 3) +
      "</g>"
    );
  }
  function lanes(y, gap) {
    return repeat(3, (i) => text(12, y + i * gap, i, dim) + path(`M27 ${y + i * gap}H309`, faint, 1, "3 5"));
  }

  function trim() {
    const from = practice ? 40 : 76,
      entered = practice ? 76 : 40;
    return figure(
      136,
      practice
        ? "Vent from lane 0 to lane 1. Wind there pushes down one lane to 2."
        : "Burn from lane 1 to lane 0. Wind there pushes down two lanes to 2.",
      lanes(40, 36) +
        label(54, 12, "Start", dim) +
        label(169, 12, practice ? "Vent +1" : "Burn −1", gold) +
        label(284, 12, practice ? "Wind +1" : "Wind +2", teal) +
        balloon(54, from) +
        arrow(70, from, 158, entered, gold) +
        dot(169, entered, gold, 5) +
        arrow(180, entered, 269, 112, teal) +
        balloon(284, 112),
      practice
        ? "Read the wind in lane 1, not lane 0. It pushes the balloon down to lane 2."
        : "Use the wind in the lane you enter. In lane 0 it pushes down two lanes.",
    );
  }

  function forecast() {
    if (practice) {
      return figure(
        113,
        "A front pushes up one lane in columns 1, 2 and 3. Columns 0 and 4 are still.",
        label(31, 12, "Column", dim) +
          label(31, 99, "Wind", dim) +
          bracket(114, 268, 32, teal) +
          repeat(5, (i) => {
            const x = 85 + 53 * i,
              moving = i > 0 && i < 4;
            return (
              text(x, 12, i, dim) +
              (moving ? arrow(x, 77, x, 43, teal) : path(`M${x - 6} 60h12`, guide)) +
              text(x, 99, moving ? "−1" : "0", moving ? teal : ink)
            );
          }),
        "Count both ends of the front. It pushes up from column 1 through column 3.",
      );
    }
    const x = (i) => 72 + 38 * i;
    return figure(
      150,
      "Four fronts overlap. Column 2 adds to 3 and is limited to 2. Column 3 adds to 1. Final winds are 2, 2, 2, 1, −1, 1, −1.",
      label(26, 12, "Column", dim) +
        label(23, 135, "Wind", dim) +
        each(
          [2, 2, 2, 1, -1, 1, -1],
          (v, i) =>
            text(x(i), 12, i, dim) +
            path(`M${x(i)} 27V116`, faint, 1, "2 3") +
            text(x(i), 135, v < 0 ? "−1" : v, i === 2 ? gold : ink),
        ) +
        each(
          [
            [0, 3, "+2"],
            [2, 5, "+1"],
            [3, 4, "−2"],
            [6, 6, "−1"],
          ],
          ([a, b, v], i) => {
            const y = 39 + 22 * i,
              color = i < 2 ? gold : teal;
            return (
              text(24, y, v, color) +
              path(`M${x(a)} ${y}H${x(b)}`, color, 1.6) +
              repeat(b - a + 1, (j) => dot(x(a + j), y, color, 3.5))
            );
          },
        ) +
        path("M57 118H313"),
      "Add first, then limit. Column 2 gets 2 + 1, capped at 2. Column 3 gets 2 + 1 − 2 = 1.",
    );
  }

  function route() {
    const end = practice ? 115 : 77;
    return figure(
      141,
      practice
        ? "From lane 0, vent once in each column to reach the lane 2 gate."
        : "Coast in lane 0 and let the wind carry you down one lane. Coast again to reach the lane 1 gate.",
      lanes(39, 38) +
        label(49, 12, "Start", dim) +
        label(153, 12, "Column 0", dim) +
        label(267, 12, "Column 1", dim) +
        balloon(49, 39) +
        (practice
          ? arrow(64, 41, 148, 75, gold) + label(116, 44, "vent", gold)
          : arrow(64, 39, 119, 39, gold) +
            label(93, 57, "coast", gold) +
            arrow(121, 40, 148, 73, teal) +
            label(172, 50, "+1 wind", teal)) +
        dot(155, 77, gold) +
        arrow(162, 77, 258, end, gold) +
        label(217, practice ? 80 : 61, practice ? "vent" : "coast", gold) +
        path(`M260 ${end - 9}h14m-14 18h14`, teal, 2.7) +
        dot(267, end, gold) +
        label(295, end, "gate", teal),
      practice
        ? "In still air, vent twice to drop two lanes. That costs two pulses."
        : "The wind does the work. Two coasts reach the gate without a pulse.",
    );
  }

  function shutter() {
    const values = practice ? [2, 2, 4, 4, 4, 3] : [8, 5, 6, 4, 5, 9, 8, 7, 9];
    const x = (i) => 45 + (255 * i) / (values.length - 1),
      y = (v) => (practice ? 113 - v * 20 : 114 - v * 9);
    const start = practice ? 2 : 1;
    return figure(
      143,
      practice
        ? "Three consecutive readings of 4 run from beat 2 to beat 4, longer than the pair of 2s."
        : "Beats 1 to 4 and beats 5 to 8 both stay within a spread of 2. Choose the earlier stretch.",
      label(18, 101, "Beat", dim) +
        each(values, (v, i) => {
          const color = i < start || (practice && i > 4) ? dim : i <= 4 ? gold : teal;
          return (
            path(`M${x(i)} ${y(v) + 5}V88`, faint, 1) +
            text(x(i), 101, i, color) +
            (i
              ? path(
                  `M${x(i - 1)} ${y(values[i - 1])}L${x(i)} ${y(v)}`,
                  i === start || i === 5 ? guide : color,
                  1.7,
                )
              : "") +
            dot(x(i), y(v), color) +
            text(x(i), y(v) - 18, v, color)
          );
        }) +
        bracket(x(start) - 7, x(4) + 7, 117, gold, -5) +
        label((x(start) + x(4)) / 2, 131, practice ? "3 equal" : "4 beats", gold) +
        (practice
          ? ""
          : bracket(x(5) - 7, x(8) + 7, 117, teal, -5) + label((x(5) + x(8)) / 2, 131, "4 beats", teal)),
      practice
        ? "With a limit of 0, the longest steady stretch starts at 2 and ends at 4."
        : "Both stretches span 2 and last four beats. The earlier one wins.",
    );
  }

  function basin() {
    const width = practice ? 5 : 4,
      cell = 27,
      left = 35,
      top = 26;
    const dark = practice ? [6, 7, 12] : [0, 1, 4, 10];
    return figure(
      142,
      practice
        ? "In a scan five cells wide, dark cells at row 1 columns 1 and 2 and row 2 column 2 have indices 6, 7 and 12."
        : "In a scan four cells wide, cells 0, 1 and 4 touch the edge as a group. Only cell 10 is enclosed.",
      repeat(width, (c) => text(left + (c + 0.5) * cell, 12, c, dim)) +
        repeat(4, (r) => text(18, top + (r + 0.5) * cell, r, dim)) +
        repeat(4 * width, (n) => {
          const x = left + (n % width) * cell,
            y = top + Math.floor(n / width) * cell,
            on = dark.includes(n);
          return (
            `<rect x="${x}" y="${y}" width="27" height="27" fill="${on ? "#121318" : "#9db9b5"}" stroke="${paper}"/>` +
            (on ? text(x + 13.5, y + 13.5, n, practice || n === 10 ? gold : dim) : "")
          );
        }) +
        (practice
          ? path("M62 53h54v54H89V80H62Z", gold, 1.7) +
            path("M116 93h70", gold) +
            label(249, 70, "Row 2, column 2", dim) +
            text(249, 94, "2 × 5 + 2 = 12", gold)
          : path("M35 26h54v27H62v27H35Z", dim) +
            path("M89 80h27v27H89Z", gold, 1.7) +
            path("M89 39H170", dim) +
            label(227, 39, "Touches edge", dim) +
            path("M116 94h53", gold) +
            label(238, 70, "Enclosed", gold) +
            text(238, 95, "2 × 4 + 2 = 10", gold)),
      practice
        ? "Count five cells per row, starting at 0. The dark patch covers 6, 7 and 12."
        : "Ignore the whole patch at the corner. Only cell 10 stays inside the scan.",
    );
  }

  // A point on a flight path shows the light gathered after all movement.
  function light(x, y, v, color) {
    return dot(x, y, paper, 13) + dot(x, y, color + "24", 12) + text(x, y, v, color);
  }
  function survey() {
    if (practice) {
      return figure(
        138,
        "Burning first reaches lane 0 for 2, 6 and 0 light. Staying in lane 1 earns 1, 2 and 3.",
        lanes(42, 39) +
          balloon(43, 81) +
          label(43, 12, "Start", dim) +
          label(112, 12, "Burn", gold) +
          label(173, 12, "Coast", gold) +
          label(234, 12, "Coast", gold) +
          label(292, 12, "Light", dim) +
          path("M57 81H250", teal, 1.5, "4 4") +
          path("M57 77L112 42H250", gold, 2) +
          each(
            [
              [2, 1, 0],
              [6, 2, 0],
              [0, 3, 1],
            ],
            ([a, b, c], i) => {
              const x = 112 + 61 * i;
              return light(x, 42, a, gold) + light(x, 81, b, teal) + text(x, 120, c, dim);
            },
          ) +
          text(292, 42, 8, gold) +
          text(292, 81, 6, teal),
        "Burn in column 0 for 8 light. Coasting all the way earns only 6.",
      );
    }
    return figure(
      138,
      "A burn for 4 light forces a coast for 0. The vent back to lane 1 is forbidden. Two coasts earn 5.",
      lanes(42, 39) +
        balloon(43, 81) +
        label(43, 12, "Start", dim) +
        label(130, 12, "Column 0", dim) +
        label(230, 12, "Column 1", dim) +
        label(292, 12, "Light", dim) +
        path("M56 76L130 42H250", teal, 1.5) +
        path("M56 81H250", gold, 2) +
        path("M130 42L230 81", dim, 1, "3 4") +
        cross(180, 61, ink) +
        light(130, 42, 4, teal) +
        light(230, 42, 0, teal) +
        light(130, 81, 0, gold) +
        light(230, 81, 5, gold) +
        text(292, 42, 4, teal) +
        text(292, 81, 5, gold) +
        text(130, 120, 0, dim) +
        text(230, 120, 0, dim),
      "After a burn you must coast, so you cannot collect both 4 and 5. Coasting twice earns 5.",
    );
  }

  function pilot() {
    const header =
      label(43, 12, "Start", dim) +
      label(122, 12, practice ? "Burn" : "Coast", gold) +
      label(221, 12, "Coast", gold) +
      label(291, 12, "Light", dim);
    if (practice) {
      return figure(
        137,
        "With no gust, burn from lane 1 to lane 0 for 3 light, then coast for another 3.",
        header +
          lanes(42, 39) +
          balloon(43, 81) +
          path("M56 77L122 42H243", gold, 2) +
          each([122, 221], (x) => light(x, 42, 3, gold) + text(x, 81, 1, dim) + text(x, 120, 0, dim)) +
          text(291, 42, 6, gold),
        "With no gust, one burn puts both 3s within reach.",
      );
    }
    return figure(
      137,
      "Two coasts earn 1 plus 1 in calm air. If the gust lifts the balloon, the same plan earns 1 plus 3.",
      header +
        lanes(42, 39) +
        balloon(43, 81) +
        path("M56 81H246", gold, 2) +
        path("M154 81C187 81 177 42 221 42H246", teal, 1.7, "4 3") +
        label(152, 43, "gust −1", teal) +
        light(122, 81, 1, gold) +
        light(221, 81, 1, gold) +
        light(221, 42, 3, teal) +
        text(291, 42, 4, teal) +
        text(291, 81, 2, gold) +
        label(193, 119, "2 guaranteed", gold),
      "Two coasts earn 2 in calm air or 4 with a gust. Burning first risks flying out of the sky.",
    );
  }

  const jobs = flight
    ? [trim, forecast, route, shutter, basin, survey, pilot]
    : [clean, stars, align, track, period, plan, watch];
  return jobs[level]();
}
