// Paper theatre. Independent cutouts share the viewBox in observatory.svg.
// The draw order lets the tube pass behind the helmet while the bird unfolds.
const lunar = (() => {
  const pi = Math.PI,
    tau = 2 * pi,
    { sin, cos, min, max, exp } = Math;
  const sat = (x) => min(1, max(0, x)),
    smooth = (x) => sat(x) ** 2 * (3 - 2 * sat(x)),
    out = (x) => 1 - (1 - sat(x)) ** 3;
  function pose(t, keys) {
    if (t < keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) {
      const [end, b] = keys[i],
        [start, a] = keys[i - 1];
      if (t <= end) return a + (b - a) * smooth((t - start) / (end - start));
    }
    return keys.at(-1)[1];
  }
  function ellipse(c, x, y, w, h, color, a = 0) {
    c.fillStyle = color;
    c.beginPath();
    c.ellipse(x, y, w, h, a, 0, tau);
    c.fill();
  }
  function glow(c, x, y, r, color, p = 1) {
    if (p <= 0) return;
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, color);
    g.addColorStop(1, color + "00");
    c.save();
    c.globalAlpha *= p;
    c.fillStyle = g;
    c.fillRect(x - r, y - r, r * 2, r * 2);
    c.restore();
  }
  function star(c, x, y, r, col, turn = 0, points = 4) {
    c.beginPath();
    for (let k = 0; k < points * 2; k++) {
      const a = turn + (pi * k) / points,
        rad = k % 2 ? r * (points === 4 ? 0.28 : 0.51) : r;
      c.lineTo(x + sin(a) * rad, y - cos(a) * rad);
    }
    c.closePath();
    c.fillStyle = col;
    c.fill();
  }
  function ink(c, x, y, u, v, p, q, col, w) {
    c.strokeStyle = col;
    c.lineWidth = w;
    c.beginPath();
    c.moveTo(x, y);
    c.quadraticCurveTo(u, v, p, q);
    c.stroke();
  }
  function shape(c, x, y, w, h, r, col) {
    c.beginPath();
    c.roundRect(x, y, w, h, r);
    c.fillStyle = col;
    c.fill();
  }
  const image = (k) => art["toy-" + k];
  function backdrop(c, w, h, t, earth, day, parallax) {
    const sw = max(w, h * 1.3),
      x = (w - sw) * 0.5;
    c.drawImage(image("sky"), x, 0, sw, h);
    if (day) {
      c.fillStyle = ["", "#53247b24", "#2047bd26", "#12377940", "#08033366", "#c32f8428", "#ff71352b"][day];
      c.fillRect(0, 0, w, h);
    }
    for (let i = 0; i < 49; i++) {
      const u = ((i * 0.61803 + 0.013) % 1) * w,
        v = ((i * 0.3641 + 0.271) % 1) * h * 0.53;
      const tw = sin(i * 31.4 + t * (0.33 + (i % 5) * 0.17)) ** 12;
      c.globalAlpha = 0.41 + 0.56 * tw;
      star(c, u, v, ((1 + (i % 3) + tw * 2.4) * h) / 810, "#fff1c9", i * 0.2);
    }
    c.globalAlpha = 1;
    const [ex, ey, r] = earth;
    c.save();
    c.translate(ex + parallax, ey - day * h * 0.002);
    glow(c, 0, 0, r * 0.88, "#65bebe", 0.22);
    c.rotate(-0.25 + day * 0.11);
    c.drawImage(image("earth"), -r * 0.59, -r * 0.59, r * 1.18, r * 1.18);
    c.restore();
    const comet = (t + 2.7) % 23.8;
    if (comet < 1.43) {
      const x = w * (0.8 - 0.41 * comet),
        y = h * (0.039 + 0.183 * comet);
      c.globalAlpha = sin((pi * comet) / 1.43) ** 2;
      const g = c.createLinearGradient(x, y, x + w * 0.093, y - h * 0.041);
      g.addColorStop(0, "#feffea");
      g.addColorStop(1, "#affdff00");
      c.strokeStyle = g;
      c.lineWidth = 1.7;
      c.beginPath();
      c.moveTo(x, y);
      c.lineTo(x + w * 0.093, y - h * 0.041);
      c.stroke();
      star(c, x, y, 4, "#ffecca");
      c.globalAlpha = 1;
    }
    c.drawImage(image("town"), x, 0, sw, h);
    // One train makes the long run between the pressure domes. The next goes back.
    const tram = (t + 4) % 42;
    if (tram % 21 < 12) {
      const west = tram > 21;
      c.save();
      c.translate(west ? w : 0, 0.673 * h);
      c.scale(((west ? -1 : 1) * h) / 780, h / 780);
      c.translate(((tram % 21) / 12) * ((w * 780) / h + 340) - 52, 0);
      for (let i = 0; i < 5; i++) {
        const x = -i * 44;
        shape(c, x - 42, -13, 42, 12, [6, i ? 6 : 11, 2, 2], "#fbdb95");
        shape(c, x - 42, -7, 42, 6, 2, "#ba3b2c");
        for (let j = 0; j < 4; j++) shape(c, x - 36 + j * 8, -10, 5, 4, 1, "#172342");
      }
      glow(c, 1, -5, 24, "#ffb759", 0.68);
      ellipse(c, 0, -5, 2, 2, "#fff2c1");
      c.restore();
    }
  }
  function part(c, key) {
    const [x, y, w, h] = cuts[key];
    c.drawImage(image(key), x, y, w, h);
  }
  function turn(c, x, y, a, sx = 1, sy = 1) {
    c.translate(x, y);
    c.rotate(a);
    c.scale(sx, sy);
    c.translate(-x, -y);
  }
  function actors(c, time, p) {
    const { age: a, win, miss, pending, aim, look, select, tap, fire, motion } = p;
    const success = win ? 1 : 0,
      loss = miss ? 1 : 0,
      result = win || miss;
    const glance = motion ? (time + 4.35) % 18.84 : 0;
    const read = pose(glance, [
      [0, 0],
      [5.34, 0],
      [5.51, 1],
      [6.28, 1],
      [6.63, 0],
      [14, 0],
      [14.32, 0.55],
      [14.75, 0.55],
      [15, 0],
    ]);
    const blink = motion
      ? max(
          ...[1.93, 5.43, 9.62, 9.94, 14.1, 17.71].map((t) => 1 - sat(Math.abs(t - glance) / 0.091)),
          result ? 1 - sat(Math.abs(0.174 - a) / 0.11) : 0,
        )
      : 0;
    const pop = pose(a, [
      [0, 0],
      [0.12, -1],
      [0.31, 1],
      [0.55, -0.23],
      [0.76, 0],
    ]);
    const recoil = pose(fire, [
      [0, 0],
      [0.103, -0.26],
      [0.165, 1],
      [0.3, -0.09],
      [0.48, 0],
    ]);
    const hop =
      pose(a, [
        [0, 0],
        [0.12, -4],
        [0.31, 31],
        [0.52, -5],
        [0.63, 3],
        [0.79, 0],
      ]) * success;
    const puzzling =
      pose(a, [
        [0, 0],
        [0.28, 1],
        [1.15, 1],
        [1.78, 0.18],
      ]) * loss;
    const exchange = motion && fire > 4 && tap > 2 && p.beep > 2 && select > 3 ? time % 37.9 : -10;
    const wave =
      pose(tap, [
        [0, 0],
        [0.18, 1],
        [0.34, 0.77],
        [0.47, 1],
        [0.72, 0],
      ]) +
      pose(exchange, [
        [16.1, 0],
        [16.38, 0.8],
        [16.53, 0.57],
        [16.65, 0.84],
        [17.12, 0],
      ]);
    const nod = pose(select, [
      [0, 0],
      [0.16, 1],
      [0.36, -0.19],
      [0.55, 0],
    ]);
    c.save();
    c.lineCap = "round";
    part(c, "base");
    // The drive takes the slack out before the lens moves. Short shutter travel, heavier return.
    const angle = aim - 0.084 * recoil - 0.079 * pop * success + 0.119 * puzzling;
    c.save();
    turn(c, 480, 330, angle);
    c.translate(-12 * recoil, 7 * recoil);
    part(c, "tube");
    c.save();
    c.translate(652, 242);
    c.rotate(-0.47);
    c.scale(0.52, 1);
    const blast = motion ? max(0, 1 - Math.abs(fire - 0.166) / 0.165) : 0;
    if (win || blast || pending) {
      glow(c, 0, 0, 49, "#4cfaff", win ? 0.9 : 0.33);
      star(c, 0, 1, win ? 21 : 10, "#fffbd4", 0.22);
    }
    c.restore();
    if (blast) glow(c, 654, 237, 126, "#baffff", blast);
    c.restore();
    part(c, "hub");
    if (pending || result) {
      const color = miss ? "#ff633b" : pending ? "#ffb639" : "#5effde";
      glow(c, 480, 330, 37, color, 0.74);
      star(c, 480, 330, 21, color, recoil * 0.37);
    }
    for (let i = 0; i < 7; i++) {
      if (!p.wins.includes(i)) continue;
      const x = 357 + 41 * i,
        y = 563 + 8 * sin(i * 0.56);
      star(c, x, y, 12, "#17253a", 0.12);
      star(c, x, y, 8, "#fff2bf", 0.12);
    }
    // The stone stays beside the drive for the rest of the night.
    if (p.wins.includes(0)) {
      const drop = p.stone ?? 1;
      c.save();
      c.translate(611, 532 - 107 * (1 - drop));
      c.rotate(-0.28 - 0.62 * (1 - drop));
      c.globalAlpha = sat(drop * 3);
      ellipse(c, 0, 7 + 107 * (1 - drop), 43, 8, "#15112b94");
      c.drawImage(art["dawn-stone"], -47, -21, 94, 42);
      c.restore();
    }
    // A kick of the boots, then the head and glove catch up. No perpetual body bob.
    c.save();
    c.translate(-26, -hop);
    turn(c, 224, 535, -0.04 * pop * success + 0.026 * read, 1, 1 - 0.022 * recoil);
    part(c, "suit");
    c.save();
    turn(
      c,
      195,
      399,
      -0.74 *
        max(
          wave,
          success *
            pose(a, [
              [0, 0],
              [0.11, 0],
              [0.32, 1],
              [0.66, 0.89],
              [1, 0.23],
              [1.24, 0],
            ]),
        ) -
        0.08 * read +
        0.14 * puzzling +
        (p.writing ? 0.06 * sin(time * 19) : 0),
    );
    part(c, "hand");
    c.restore();
    c.translate(look * 3, -3 * read + 3 * nod + 2 * recoil);
    const seek = p.attention ?? 0;
    const focus = seek > 0.5,
      delighted = (win && a < 1.37) || wave > 0.38;
    const checkNotes = max(read, p.notes ?? 0) * (1 - seek);
    turn(
      c,
      218,
      357,
      -0.16 +
        0.32 * checkNotes +
        0.24 * puzzling -
        0.095 * success * pop -
        0.13 * wave +
        seek * (-0.21 + 0.17 * look) +
        (1 - seek) * 0.043 * look,
    );
    part(c, "head");
    const pen = "#16172c";
    ink(c, 240, 276 - 4 * puzzling, 249, 268 - 4 * puzzling, 260, 271 + 3 * puzzling, pen, 3.5);
    if (delighted || blink > 0.72) ink(c, 245, 286, 252, delighted ? 274 : 291, 262, 283, pen, 4);
    else {
      const h = 1 - blink;
      ellipse(c, 254, 284, 10, 8 * h, "#fff2c9", -0.26);
      ellipse(c, 257 + (focus ? 3 * look : 0), 283 + (focus ? -2 : checkNotes * 3), 4.6, 6 * h, pen);
    }
    if (delighted) {
      ink(c, 252, 305, 266, 321, 273, 301, pen, 5);
      ink(c, 253, 305, 262, 307, 273, 301, pen, 3);
    } else if (pending) ellipse(c, 267, 308, 4, 5, pen);
    else ink(c, 258, 306, 265, miss ? 302 : 312, 273, 304, pen, 3.2);
    c.restore();
    // The chassis is tethered. The folded wing conceals a paper register.
    part(c, "wheels");
    c.save();
    const peep = pose(exchange > 16.7 && exchange < 17.5 ? exchange - 16.7 : p.beep, [
      [0, 0],
      [0.084, -1],
      [0.24, 1],
      [0.47, -0.13],
      [0.69, 0],
    ]);
    c.translate(0, -pop * 8 - nod * 6 - peep * 11);
    turn(c, 701, 461, -0.11 * read - 0.17 * peep + 0.084 * nod - 0.21 * puzzling - 0.13 * pop);
    part(c, "buddy");
    const blinkBird = glance > 10.7 && glance < 10.86;
    ellipse(c, 665, 367, 12, 12, "#e8542c");
    ellipse(c, 665, 367, 9, 9, "#ffcc53");
    ellipse(c, 664 + 2 * look, 367 - (focus ? 3 : 0), 6, blinkBird ? 1 : 7, pen);
    if (!blinkBird) ellipse(c, 662 + 2 * look, 364 - (focus ? 3 : 0), 2, 2, "#fff5d5");
    // The paper advances sideways, out past the hinge. Retract it before closing.
    if (p.lift > 0.08) {
      c.save();
      c.globalAlpha = sat((p.lift - 0.08) * 2.7);
      c.translate(746 + 44 * smooth((p.lift - 0.27) / 0.72), 428);
      c.rotate(-0.055);
      shape(c, -56, -26, 112, 54, 2, pen);
      shape(c, -52, -22, 104, 46, 1, "#fff0c7");
      for (const x of [-46, 46]) for (let y = -15; y < 18; y += 10) ellipse(c, x, y, 2, 2, "#bd6d45");
      if (p.display != null) {
        c.font = "600 39px Text";
        c.textAlign = "center";
        c.fillStyle = pen;
        c.fillText(p.display, 0, 14, 80);
      } else star(c, 0, 0, 15, "#bb372c");
      c.restore();
    }
    turn(
      c,
      709,
      415,
      -1.17 * p.lift - 0.55 * max(0, peep) * (1 - p.lift) - 0.35 * success * pop * (1 - p.lift),
    );
    part(c, "wing");
    c.restore();
    c.restore();
    return [480 + cos(angle) * 172 + sin(angle) * 88, 330 + sin(angle) * 172 - cos(angle) * 88];
  }
  return { actors, backdrop, glow, ellipse, star, shape, ink, sat, smooth, pose, out };
})();
