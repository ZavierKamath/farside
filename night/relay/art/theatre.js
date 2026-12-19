// The Way Home. All joints, windings and exposures are functions of the shot clock.
// The three spreads share 960 × 540 cutting coordinates, printed at twice size.
const relayTheatre = (() => {
  const { sin, cos, exp, PI, max, min, abs } = Math;
  const gold = "#ffcb60",
    ivory = "#fff8ce",
    night = "#0c102a";
  const clamp = (x) => min(1, max(0, x));
  function ease(x) {
    x = clamp(x);
    return x * x * (3 - 2 * x);
  }
  function line(c, d, color, width, dash = []) {
    c.strokeStyle = color;
    c.lineWidth = width;
    c.setLineDash(dash);
    c.stroke(d);
  }
  function star(c, x, y, r, color = ivory) {
    if (r < 0.001) return;
    c.save();
    c.translate(x, y);
    c.scale(r, r);
    c.fillStyle = color;
    c.fill(new Path2D("M0-1.32L.14-.15 1 0 .17.16 0 1.34-.15.15-1 0-.14-.14Z"));
    c.restore();
  }
  function glow(c, x, y, r, hue, power = 1) {
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, hue + "ff");
    g.addColorStop(0.24, hue + "74");
    g.addColorStop(1, hue + "00");
    c.save();
    c.globalAlpha *= power;
    c.fillStyle = g;
    c.fillRect(x - r, y - r, r * 2, r * 2);
    c.restore();
  }
  function pin(c, x, y, r) {
    glow(c, x, y, r * 3.3, "#ffb63c", 0.59);
    star(c, x, y, r);
  }
  function paper(c, art, name, x, y, w, h) {
    c.drawImage(art["relay-" + name], x, y, w, h);
  }
  function foot(c) {
    const g = c.createLinearGradient(0, 301, 0, 484);
    for (const [q, a] of [
      [0, "00"],
      [0.2, "3c"],
      [0.42, "b2"],
      [0.64, "ee"],
      [1, "ff"],
    ])
      g.addColorStop(q, "#0b0d24" + a);
    c.fillStyle = g;
    c.fillRect(0, 301, 960, 239);
  }

  // A taut stay has a dark underside and an intermittent strand of specular gold.
  function twist(c, path, weight = 1) {
    line(c, path, "#15142ad5", weight * 3.2);
    line(c, path, "#e28835", weight * 2);
    line(c, path, "#fff1a2", weight * 1.7, [3.2 * weight, 1.45 * weight]);
    c.setLineDash([]);
  }

  const tilt = (t) => -0.32 + 0.043 * sin(0.77 * t);
  function sail(c, t, art, x, y, size, signal = 0) {
    if (size <= 0) return;
    c.save();
    c.translate(x, y);
    // Shorten the projected crossbar as the foil turns. Compensate for the
    // rotation so the tips still register with both ends of a plotted link.
    const angle = tilt(t);
    const scale = size / (448 * cos(angle));
    c.rotate(angle);
    c.scale(scale, scale);
    for (const side of [-1, 1]) {
      for (const top of [-1, 1]) {
        c.save();
        c.scale(side, top * (0.97 + 0.031 * sin(t * 0.91 + side)));
        paper(c, art, "foil", -4, -4, 232, 178);
        if (side === top) {
          c.fillStyle = "#c4222544";
          c.fill(new Path2D("M1 1H222Q89 55 1 167Z"));
        }
        c.restore();
      }
      pin(c, 222 * side, 0, 7 + 3 * sin(t + side));
      star(c, 0, side * 162, 6);
    }
    // The flasher is set in an eight-sided brass grommet.
    const rim = new Path2D("M-24-10L-10-24H10L24-10V10L10 24H-10L-24 10Z");
    c.fillStyle = night;
    c.fill(rim);
    line(c, rim, gold, 3.2);
    glow(c, 0, 0, 24, "#35cddd", 0.75);
    star(c, 0, 0, 13);
    if (signal > 0) {
      c.globalAlpha *= clamp(signal);
      glow(c, 0, 0, 144, "#fff3a0");
      glow(c, 0, 0, 61, "#ffffff");
      star(c, 0, 0, 76);
    }
    c.restore();
  }

  function constellations(c, t) {
    c.save();
    for (const points of [
      [
        [-9, 99],
        [60, 58],
        [123, 73],
        [194, 22],
        [233, 36],
        [241, 62],
      ],
      [
        [454, 7],
        [486, 42],
        [531, 39],
        [551, 73],
        [607, 54],
        [668, -9],
      ],
      [
        [802, 454],
        [858, 433],
        [911, 464],
        [954, 430],
        [983, 450],
      ],
      [
        [-4, 426],
        [66, 395],
        [129, 422],
        [168, 407],
        [216, 439],
        [239, 437],
      ],
      [
        [808, 344],
        [863, 339],
        [906, 306],
        [931, 326],
        [974, 307],
      ],
    ]) {
      const seam = new Path2D();
      for (const [x, y] of points) seam.lineTo(x, y);
      line(c, seam, "#82c4c583", 1, [3.8, 3]);
      for (const [x, y] of points) pin(c, x, y, 2.5 + 2.1 * cos(t * 0.7 + x) ** 2);
    }
    c.restore();
  }

  // Flash the sections in succession. A tail of five short stitches follows the leading one.
  function thread(c, a, b, m, travel, weight) {
    const arc = new Path2D();
    arc.moveTo(...a);
    arc.quadraticCurveTo(...m, ...b);
    twist(c, arc, weight);
    for (let i = 5; i >= 0; i--) {
      const q = travel - 0.018 * i;
      if (q < 0 || q > 1) continue;
      const u = 1 - q;
      const on = (j) => u * u * a[j] + 2 * u * q * m[j] + q * q * b[j];
      pin(c, on(0), on(1), (i ? 5 - i * 0.78 : 9) * weight);
    }
  }

  function title(c, t, art) {
    c.save();
    c.scale(2, 2);
    paper(c, art, "atlas", 0, 0, 960, 540);
    constellations(c, t);
    const arc = new Path2D("M-38 493C133 679 333 348 647 356S930 536 1020 406M377 5Q605 118 744-16");
    line(c, arc, "#88cdcb66", 1.3, [5, 4]);
    const shade = c.createRadialGradient(175, 222, 40, 175, 222, 313);
    shade.addColorStop(0, "#10112cb0");
    shade.addColorStop(1, "#10112c00");
    c.fillStyle = shade;
    c.fillRect(0, 0, 495, 540);
    const wave = sin(t * 0.6);
    const home = [881, 79];
    glow(c, ...home, 151, "#7dd6dc", 0.44);
    paper(c, art, "moon", home[0] - 71, home[1] - 71, 142, 142);
    const hero = [658 + 8 * cos(0.35 * t), 231 + 6 * wave];
    const box = [hero[0] - 97 + 10 * sin(0.66 * t), hero[1] + 153 + 4 * sin(t * 0.7)];
    const path = [
      box,
      [339, 449 + 6 * sin(0.28 * t)],
      [737, 469 + 6 * cos(0.52 * t)],
      [898, 357 + 5 * wave],
      [893, 121],
    ];
    const timing = ((t + 0.9) % 7.5) - 0.9;
    for (const [j, bend] of [
      [0, [469, 378]],
      [1, [496, 591]],
      [2, [878, 456]],
      [3, [1014, 200]],
    ]) {
      thread(c, path[j], path[j + 1], bend, (timing - 1.29 * j - 0.39) / 1.29, 1.24);
    }
    const backs = new Path2D(
      "M-12 466C120 566 327 391 276 425C242 445 316 468 339 449M-14 502Q38 560 198 516T472 542",
    );
    twist(c, backs, 0.8);
    c.save();
    c.translate(74, 501);
    c.rotate(0.39);
    paper(c, art, "spool", -47, -64, 94, 128);
    c.restore();
    c.save();
    c.translate(148, 508);
    c.rotate(-0.36);
    paper(c, art, "spool", -36, -49, 72, 98);
    c.restore();
    for (let j = 1; j < 4; j++) {
      sail(c, t + j, art, ...path[j], [0, 122, 87, 56][j], exp(-(((timing - 0.39 - j * 1.29) * 4.4) ** 2)));
    }
    pin(c, 893, 121, 3.9 + 12 * exp(-(((timing - 5.55) * 3) ** 2)));
    const size = 421 + 10 * sin(0.34 * t);
    const pitch = Math.tan(tilt(t));
    for (const s of [-1, 1]) {
      const cord = new Path2D();
      cord.moveTo(hero[0] + s * size * 0.489, hero[1] + s * size * 0.489 * pitch);
      cord.lineTo(box[0] + s * 58, box[1] - 23);
      cord.lineTo(hero[0], hero[1]);
      twist(c, cord, 0.97);
    }
    glow(c, ...hero, 237, "#ff8736", 0.25);
    sail(c, t, art, ...hero, size, exp(-(((timing - 0.33) * 3.8) ** 2)));
    c.save();
    c.translate(...box);
    c.rotate(-0.17 + 0.064 * sin(0.66 * t + 0.65));
    paper(c, art, "case", -73, -59, 146, 118);
    const flash = exp(-(((timing - 0.49) * 5) ** 2));
    glow(c, -41, 7, 29, "#38d4fa", 0.43 + 0.56 * flash);
    star(c, -41, 7, 5 + 8 * flash);
    c.restore();
    c.restore();
  }

  function sky(c, t, art, w, h, i, focusX = w * 0.32) {
    if (w <= 0 || h <= 0) return;
    c.save();
    const frame = new Path2D();
    frame.rect(0, 0, w, h);
    c.clip(frame);
    const span = max(w, h * 1.77);
    paper(c, art, "atlas", (w - span) * (0.21 + 0.082 * i), 0, span, h);
    const area = c.createRadialGradient(focusX, 0.42 * h, 0, focusX, 0.42 * h, h * 0.64);
    area.addColorStop(0, "#090d29c7");
    area.addColorStop(1, "#0b11351f");
    c.fillStyle = area;
    c.fillRect(0, 0, w, h);
    // On a single instrument sheet the Moon and sails already appear as
    // contact targets. Keep the extra sky figures out of the network.
    if (i >= 4 && focusX === w / 2) {
      c.restore();
      return;
    }
    const right = focusX < w * 0.5;
    if (!right) {
      c.translate(w, 0);
      c.scale(-1, 1);
    }
    const unit = min(h / 540, w / 740);
    c.translate(w, 0);
    c.scale(unit, unit);
    const drift = 4 * cos(t * 0.31);
    const moon = [-72 - 8 * i, 91 + 14 * i + drift];
    const spanMoon = 67 + i * 12;
    paper(c, art, "moon", moon[0] - spanMoon, moon[1] - spanMoon, spanMoon * 2, spanMoon * 2);
    const p = (t / 2.9) % 3;
    const town = [moon[0] + spanMoon * 0.17, moon[1] + spanMoon * 0.586];
    const dot = [-123, 326 + 6 * sin(0.41 * t)];
    thread(c, [-419, 562], dot, [-144, 454], p, 0.63);
    thread(c, dot, town, [11, 285], p - 1, 0.63);
    pin(c, ...town, 2.2 + 6 * exp(-(((p - 2) * 8) ** 2)));
    sail(c, t, art, ...dot, 71, exp(-(((p - 1) * 10) ** 2)));
    for (let j = 0; j < 23; j++) {
      const x = ((j * 0.618) % 1) * w;
      if (abs(x - focusX) < 0.21 * h) continue;
      const y = ((j * 0.372 + 0.11) % 1) * h;
      star(c, -(right ? w - x : x) / unit, y / unit, 1.2 + sin(t * 0.7 + j) ** 6 * 2.7);
    }
    c.fillStyle = "#10153445";
    c.fillRect(-w / unit, 0, w / unit, h / unit);
    c.restore();
  }

  // The reflection is always the same exposure. Its stars are registered
  // to the lake, even when the camera moves from the loom to the wall.
  function photo(c, art, x, y, w) {
    c.save();
    c.translate(x, y);
    c.scale(w / 960, w / 960);
    c.drawImage(art["return-lake"], 0, 0, 960, 540);
    for (const [a, b, r] of [
      [222, 163, 4],
      [278, 173, 7],
      [254, 230, 4],
      [208, 248, 8],
      [290, 271, 3],
      [315, 304, 9],
      [399, 313, 5],
      [434, 337, 9],
      [374, 352, 3],
      [493, 272, 4],
      [460, 127, 5],
      [415, 111, 3],
      [247, 323, 5],
      [281, 348, 3],
      [167, 237, 3],
      [519, 158, 6],
    ]) {
      glow(c, a, b, r * 2.7, "#58abcb", 0.79);
      star(c, a, b, r);
    }
    c.restore();
  }

  function discovery(c, t, art) {
    c.save();
    c.scale(2, 2);
    paper(c, art, "atlas", 0, 0, 960, 540);
    constellations(c, t);
    c.save();
    const push = ease((t - 6.28) / 3.72);
    c.translate(480, 193 + 19 * push);
    c.scale(0.88 + 0.57 * push, 0.88 + 0.57 * push);
    c.translate(-480, -215);
    const progress = (t - 0.46) / 0.78;
    const index = min(7, max(0, Math.floor(progress)));
    const sweep = ease((progress - index) / 0.81);
    const q = index % 2 ? 1 - sweep : sweep;
    const x = 130 + 700 * q;
    // The top two strips have arrived. Feed the remaining eight from top to bottom.
    const strip = 378 / 10;
    const edge = 22 + (2 + index) * strip;
    const y = edge + strip * (0.5 + ease((progress - index - 0.79) / 0.21));
    c.fillStyle = "#10162edb";
    c.fillRect(136, 14, 688, 394);
    // Warp. Each unfilled strip is open to the dark sheet behind it.
    for (let j = 0; j <= 56; j++) {
      const xp = 144 + 12 * j;
      const threads = new Path2D();
      threads.moveTo(xp, 16);
      threads.lineTo(xp + (j % 2 ? 1 : -1) * 4 * exp(-(((x - xp) / 52) ** 2)), y);
      threads.lineTo(xp, 405);
      line(c, threads, j % 4 ? "#6ca0ab47" : "#ffcc6b85", 0.91);
    }
    // One clip is shared by all the strips. At the finish there are no
    // fractional seams in the photograph, even at odd canvas scales.
    c.save();
    const mask = new Path2D();
    if (progress >= 8) mask.rect(144, 22, 672, 378);
    else {
      mask.rect(144, 22, 672, edge - 22);
      const l = min(816, max(144, x));
      if (index % 2) mask.rect(l, edge, 816 - l, strip);
      else mask.rect(144, edge, l - 144, strip);
    }
    c.clip(mask);
    photo(c, art, 144, 22, 672);
    c.restore();
    c.save();
    c.globalAlpha *= 1 - ease((t - 6.57) / 1.39);
    for (let j = 1; j < 10; j++) {
      const seam = new Path2D();
      seam.moveTo(143, 22 + j * strip);
      seam.lineTo(817, 22 + j * strip);
      line(c, seam, "#25183285", 1.7);
      line(c, seam, "#ffe79575", 0.85, [4, 3]);
    }
    for (const s of [-1, 1]) {
      c.save();
      c.translate(480, 0);
      c.scale(s, 1);
      const lacing = new Path2D("M344 8V411M337 13V408M0 17H356M0 406H356");
      line(c, lacing, night, 7);
      twist(c, lacing, 1.6);
      for (let j = 0; j < 10; j++) {
        const row = 22 + (j + 0.5) * strip;
        const loop = new Path2D();
        loop.moveTo(331, row - 5);
        loop.quadraticCurveTo(358, row, 331, row + 5);
        line(c, loop, gold, 2);
      }
      const threadPath = new Path2D();
      threadPath.moveTo(445, -25);
      threadPath.bezierCurveTo(319, 68, 490, 146, 394, 205);
      threadPath.bezierCurveTo(303, 275, 503, 318, 404, 481);
      twist(c, threadPath, 1.3);
      c.translate(415, 196 + s * 3 * sin(PI * sweep));
      c.rotate(-0.07 * s + 0.093 * sin(s * PI * sweep));
      paper(c, art, "spool", -53, -72, 106, 144);
      c.restore();
    }
    c.restore();
    if (progress < 8.14) {
      c.save();
      c.globalAlpha *= 1 - ease((progress - 7.81) / 0.33);
      const active = new Path2D();
      active.moveTo(index % 2 ? 866 : 94, 193);
      active.lineTo(index % 2 ? 825 : 135, y);
      active.lineTo(x, y);
      c.save();
      const rowTime = progress - index;
      c.globalAlpha *= ease(rowTime / 0.074) * (1 - ease((rowTime - 0.81) / 0.16));
      twist(c, active, 1.4);
      c.restore();
      c.translate(x, y);
      c.rotate(0.038 * sin(2 * PI * sweep));
      paper(c, art, "shuttle", -56, -14, 112, 28);
      pin(c, index % 2 ? -46 : 46, 0, 7 + 6 * sin(PI * sweep));
      c.restore();
    }
    glow(c, 553, 159, 317, "#ffb442", 0.42 * exp(-(((t - 6.7) * 2.8) ** 2)));
    c.restore();
    foot(c);
    c.restore();
  }

  function joint(c, x, y, angle, dy = 0, scale = 1) {
    c.save();
    c.translate(x, y + dy);
    c.rotate(angle);
    c.scale(scale, scale);
    c.translate(-x, -y);
  }
  function eye(c, t, x, y, size, pupilX, pupilY, blink) {
    c.save();
    c.translate(x, y);
    const lid = 1 - exp(-(((t - blink) * 14) ** 2)) - exp(-(((t - blink - 4.7) * 14) ** 2));
    c.scale(size, size * max(0.04, lid));
    const white = new Path2D("M-11 1Q-8-11 1-10Q11-9 11 1Q7 13-3 10Q-9 9-11 1Z");
    c.fillStyle = "#fff1b0";
    c.fill(white);
    c.clip(white);
    c.fillStyle = "#15172c";
    const pupil = new Path2D();
    pupil.ellipse(pupilX, pupilY, 7.2, 9, 0, 0, 2 * PI);
    c.fill(pupil);
    c.fillStyle = ivory;
    const glint = new Path2D();
    glint.arc(pupilX - 1.4, pupilY - 2.5, 1.89, 0, 2 * PI);
    c.fill(glint);
    c.restore();
    const lash = new Path2D();
    lash.moveTo(x - 11 * size, y + size);
    lash.quadraticCurveTo(x, y + size * (5 - 25 * lid), x + 11 * size, y);
    line(c, lash, "#25162b", 2.9 * size);
  }

  function ending(c, t, art) {
    c.save();
    c.scale(2, 2);
    paper(c, art, "atlas", 0, 0, 960, 540);
    const push = ease(t / 10);
    c.save();
    c.translate(480, 216);
    c.scale(1 + 0.046 * push, 1 + 0.046 * push);
    c.translate(-480, -216);

    // The warm, slightly uneven rectangle is the projector's gate.
    c.fillStyle = "#090e29a8";
    c.fillRect(0, 0, 960, 540);
    for (const x of [19, 808]) {
      c.save();
      c.translate(x, 0);
      for (let j = 0; j < 5; j++) {
        const rib = new Path2D();
        rib.moveTo(j * 31, 0);
        rib.lineTo(j * 31 + 14, 330);
        line(c, rib, "#17304b", 9);
        line(c, rib, "#35607a", 1.6, [5, 4]);
      }
      c.restore();
    }
    const screen = new Path2D("M170 27L810 26 806 398 166 398Z");
    line(c, screen, "#0b122b", 27);
    line(c, screen, "#31717f", 12);
    line(c, screen, "#ffb950", 3);
    const top = new Path2D("M143 20L832 18M148 407L825 406");
    line(c, top, night, 14);
    line(c, top, "#a53a32", 6);
    line(c, top, "#ffb442", 2, [8, 5]);
    c.save();
    c.clip(screen);
    photo(c, art, 158, 25, 664);
    c.fillStyle = "#ffd56e1c";
    c.fillRect(150, 24, 670, 376);
    c.restore();

    // Light in the room catches a few flakes of dust above the screen.
    c.save();
    c.translate(120, -14);
    paper(c, art, "projector", -9, -5, 194, 108);
    const flare = 0.81 + 0.09 * sin(11 * t) + 0.05 * cos(15 * t);
    c.save();
    c.globalAlpha *= flare;
    const beam = c.createLinearGradient(148, 31, 552, 163);
    beam.addColorStop(0, "#fff69ecb");
    beam.addColorStop(1, "#ffcb6200");
    c.fillStyle = beam;
    c.fill(new Path2D("M145 16L727 37 673 316 154 63Z"));
    c.fill(new Path2D("M145 17L628 72 582 129 148 29Z"));
    glow(c, 152, 39, 90, "#ffc244", 0.91);
    star(c, 153, 38, 19);
    const lamp = c.globalAlpha;
    for (let j = 1; j <= 64; j++) {
      const x = 162 + ((j * 79.69) % 424) + 11 * sin(t * 0.51 + j);
      const y = 25 + (x - 130) * (0.14 + 0.13 * cos(j * 47)) + 12 * cos(t * 0.7 + j * 7);
      c.fillStyle = ivory;
      c.globalAlpha = lamp * (0.19 + 0.66 * sin(t * 0.92 + j) ** 4);
      c.fillRect(x, y, 1 + (j % 3) * 0.64, 1.8);
    }
    c.restore();

    c.restore();
    const tap = 3.42;
    const look = ease((t - 1.21) / 1.25);
    const question = ease((t - 5.91) / 1.06);
    const listen = ease((t - 6.88) / 1.3);
    const nod = sin(PI * ease((t - 7.9) / 1.05));
    const breath = sin(t * 1.84);
    paper(c, art, "coat", -8, 137, 337, 314);
    joint(c, 142, 178, -0.08 + 0.151 * look + 0.094 * listen + 0.049 * nod + 0.008 * breath, 1.52 * breath);
    paper(c, art, "zavier", 32, 20, 239, 234);
    eye(c, t, 207, 111, 0.95, 3.6, 2.5 + 1.68 * look + 1.67 * listen, 1.26);
    c.restore();

    paper(c, art, "shawl", 686, 209, 292, 245);
    joint(c, 836, 205, 0.017 - 0.065 * look - 0.172 * question + 0.009 * cos(1.62 * t), -1.7 * sin(t * 1.39));
    paper(c, art, "noor", 713, 34, 266, 259);
    eye(c, t, 777, 150, 0.89, -4 + 1.7 * question, 1.86 + 2.9 * question, 3.85);
    const glint = sin(t * 0.74) ** 8;
    pin(c, 757, 132, 2.1 + glint * 5.6);
    c.restore();

    // Pinch, raise, touch, recoil. The hand's offset shadow meets its edge
    // on contact. There is no change in the water on the screen.
    const raise = ease((t - 0.82) / 2.22);
    const touch = ease((t - 3.14) / 0.28) - ease((t - tap) / 0.33);
    const withdraw = ease((t - 4.33) / 1.9);
    const hold = 1.02 - 0.9 * raise - 0.076 * touch + 0.096 * withdraw;
    const reach = 1 + 0.19 * raise + 0.05 * touch - 0.13 * withdraw;
    const distance = 1 - touch + 1 - raise;
    c.save();
    c.clip(screen);
    c.translate(11 * distance, 8 * distance);
    joint(c, 266, 357, hold, 0, reach);
    c.globalAlpha *= 0.54;
    paper(c, art, "shadow", 237, 204, 236, 201);
    c.restore();
    c.restore();
    joint(c, 266, 357, hold, 0, reach);
    paper(c, art, "tap", 237, 204, 236, 201);
    glow(c, 447, 217, 19, "#ffdb72", 0.37 * touch);
    star(c, 447, 217, 5.5 * touch);
    c.restore();

    // The child leans in, then lifts their chin to speak to Zavier.
    c.save();
    c.translate(-12 * look - 6 * question, 7 - 9 * look + sin(1.47 * t));
    paper(c, art, "jumper", 563, 318, 219, 154);
    joint(c, 678, 329, 0.043 + 0.116 * look + 0.15 * question - 0.03 * nod);
    paper(c, art, "child", 562, 190, 218, 207);
    eye(c, t, 630, 287, 1.11, -3.6, -2.5 + 1.34 * look - 2.3 * question, 2.61);
    const ask = ease((t - 6.64) / 0.32) * (1 - ease((t - 8.18) / 0.44));
    const mouth = ask * (0.55 + 0.45 * cos(t * 12));
    c.fillStyle = "#551d29";
    const lips = new Path2D();
    lips.moveTo(613, 314);
    lips.quadraticCurveTo(621, 317 - mouth * 6, 627, 312);
    lips.quadraticCurveTo(622, 325 + mouth * 8, 613, 314);
    c.fill(lips);
    c.restore();
    c.restore();
    c.restore();
    foot(c);
    c.restore();
  }
  return { title, sky, sail, discovery, ending };
})();
