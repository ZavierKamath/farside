// The photograph stops with the shutter. All motion is local to the shot clock.
var { drawPhotograph, drawSend } = (() => {
  const { sin, cos, exp, min, max, PI } = Math;
  const ease = (n) => {
    const k = min(1, max(0, n));
    return k * k * (3 - 2 * k);
  };

  function star(c, x, y, r, color = "#fff6bf") {
    c.save();
    c.translate(x, y);
    c.scale(r, r);
    c.fillStyle = color;
    c.beginPath();
    c.moveTo(-1, 0);
    c.lineTo(-0.16, -0.15);
    c.lineTo(0, -1.36);
    c.lineTo(0.14, -0.14);
    c.lineTo(1.05, 0);
    c.lineTo(0.16, 0.16);
    c.lineTo(0, 1.32);
    c.lineTo(-0.14, 0.16);
    c.fill();
    c.restore();
  }

  function light(c, x, y, r, hue) {
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, hue + "ec");
    g.addColorStop(0.24, hue + "61");
    g.addColorStop(1, hue + "00");
    c.fillStyle = g;
    c.fillRect(x - r, y - r, 2 * r, 2 * r);
  }

  function page(c) {
    c.save();
    c.scale(2, 2);
    c.imageSmoothingEnabled = true;
  }

  function foot(c) {
    const ink = c.createLinearGradient(0, 310, 0, 540);
    ink.addColorStop(0, "#0c102800");
    ink.addColorStop(0.31, "#0c1028a8");
    ink.addColorStop(0.67, "#0c1028f4");
    ink.addColorStop(1, "#0b0e22");
    c.fillStyle = ink;
    c.fillRect(0, 310, 960, 230);
  }

  function shadow(c, t, art) {
    c.save();
    c.translate(490 + 15.8 * t, 239 - 8.25 * t);
    c.rotate(-0.55 + 0.045 * sin(t));
    c.globalAlpha = 0.86;
    c.drawImage(art["return-shadow"], -40, -55, 80, 124);
    c.strokeStyle = "#261a35";
    c.lineWidth = 2;
    c.beginPath();
    c.moveTo(-7, 43);
    c.bezierCurveTo(-25, 38 + 7 * sin(t * 3), -40, 53, -72, 43 + 6 * sin(t * 2));
    c.stroke();
    c.restore();
  }

  function drawPhotograph(c, t, art) {
    page(c);
    const shutter = 7.8;
    const clock = min(shutter, max(0, t));
    const settle = ease(clock / shutter);
    c.save();
    c.translate(480 + 11 * (1 - settle), 270 - 7 * (1 - settle));
    const zoom = 1.03 + 0.058 * settle;
    c.scale(zoom, zoom);
    c.translate(-480, -270);
    c.drawImage(art["return-lake"], 0, 0, 960, 540);
    // The same four-point stars as on the little observatory telescope.
    for (const [x, y, r] of [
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
      const k = 0.77 + 0.23 * cos(2.2 * clock + x);
      light(c, x, y, 2.4 * r, "#58abcb");
      star(c, x, y, r * k);
    }
    for (let i = 0; i < 123; i++) {
      const wave = clock * 2.1 + 37 * i;
      const a = (0.5 + 0.5 * sin(wave)) ** 8;
      const y = 77 + ((i * 53) % 188);
      const x = 699 - 0.48 * y + 45 * sin(75 * i) + 2 * cos(wave);
      c.fillStyle = "#fffbd6";
      c.globalAlpha = a;
      c.fillRect(x - 6, y, 5 + 12 * a, 1.45);
      if (i % 5 === 0) star(c, x, y, 6 * a, "#fffde3");
    }
    c.globalAlpha = 1;
    shadow(c, clock, art);
    c.restore();

    // The closer bank comes across first. The two recede on different diagonals.
    for (const east of [true, false]) {
      c.save();
      if (east) {
        c.translate(960, 0);
        c.scale(-1, 1);
      }
      const drift = east ? ease((clock - 1.53) / 6.05) : 1 - (1 - min(clock / 6.35, 1)) ** 1.8;
      const x = east ? -82 - 467 * drift : -111 - 454 * drift;
      const y = east ? -240 + 213 * drift : -24 - 221 * drift;
      c.drawImage(art["return-cloud"], x, y, 780, 820);
      c.restore();
    }
    foot(c);
    const flash = ease((t - shutter + 0.1) / 0.1) * exp(-max(0, t - shutter) * 6);
    c.globalAlpha = 0.88 * flash;
    c.fillStyle = "#fff8dc";
    c.fillRect(0, 0, 960, 540);
    c.restore();
  }

  function pose(keys, t) {
    for (let i = 1; i < keys.length; i++) {
      const [b, finish] = keys[i];
      if (t <= b) {
        const [a, start] = keys[i - 1];
        return start + (finish - start) * max(0, (t - a) / (b - a));
      }
    }
    return keys[keys.length - 1][1];
  }

  const lamp = [
    [0, 0],
    [0.31, 0],
    [0.34, 0.81],
    [0.42, 0.8],
    [0.45, 0.09],
    [0.52, 0.03],
    [0.56, 1],
    [0.73, 0.96],
    [0.77, 0.16],
    [0.92, 0],
    [1.14, 0],
    [1.2, 1],
    [1.34, 0.96],
    [1.41, 0.72],
    [1.49, 0.85],
    [1.75, 0.82],
  ];
  const sail = [
    [0, 143],
    [1.02, 143],
    [1.38, 147],
    [1.82, 171],
    [2.38, 247],
    [3.12, 383],
    [3.77, 484],
    [4.41, 565],
    [4.95, 611],
    [5.36, 624],
    [5.56, 625],
    [5.91, 620],
    [6.28, 618],
    [6.87, 619],
  ];

  function launch(c, art, spread) {
    // Foil pulls out from the spar at the centre. The two wings catch up
    // with each other just before the little recoil in the stays.
    c.save();
    const x = 724 + 26 * spread,
      y = 205 - 50 * spread;
    c.strokeStyle = "#f8c363";
    c.lineWidth = 1.4;
    c.beginPath();
    c.moveTo(530, 85);
    c.lineTo(x, y);
    c.lineTo(586, 300);
    c.stroke();
    c.translate(x, y);
    c.rotate(-0.61 + 0.28 * spread);
    c.scale(0.91, 0.88 + 0.015 * spread);
    for (const side of [-1, 1]) {
      c.save();
      const pull = 0.045 + 0.955 * spread + side * 0.058 * sin(PI * spread);
      c.scale(side * pull, 1);
      for (const top of [-1, 1]) {
        c.save();
        c.scale(1, top);
        c.drawImage(art["return-sail"], 0, 0, 184, 142);
        if (top === side) {
          c.beginPath();
          c.moveTo(0, 0);
          c.lineTo(180, 0);
          c.quadraticCurveTo(68, 52, 0, 138);
          c.fillStyle = "#c831234f";
          c.fill();
        }
        c.restore();
      }
      c.fillStyle = "#7a2b34";
      c.fillRect(0, -2, 181, 4);
      c.fillStyle = "#ffef9b";
      c.fillRect(0, -2, 182, 1.7);
      c.restore();
      const glint = exp(-(((spread - 0.895) * 22) ** 2));
      star(c, side * pull * 180, 0, side > 0 ? 6 + spread * 5 + glint * 12 : 5);
    }
    c.fillStyle = "#642037";
    c.fillRect(-2, -140, 4, 280);
    c.fillStyle = "#fff0a2";
    c.fillRect(0, -140, 2, 280);
    c.fillStyle = "#25213a";
    c.fillRect(-10, -10, 20, 20);
    star(c, 0, 0, 9);
    star(c, 0, -139, 7);
    c.restore();
  }

  let exposure;
  function drawSend(c, t, art) {
    page(c);
    c.drawImage(art["return-recorder"], 0, 0, 960, 540);
    const edge = pose(sail, t);
    const spread = (edge - 143) / 476;
    launch(c, art, spread);
    // A narrow gold hem precedes the reflection of the opening sail.
    if (!exposure) {
      const sheet = document.createElement("canvas");
      sheet.width = 1210;
      sheet.height = 900;
      exposure = sheet.getContext("2d");
    }
    const p = exposure;
    p.clearRect(0, 0, 1210, 900);
    p.drawImage(art["return-light"], 0, 0);
    const slope = 0.59 + 0.15 * spread;
    const dx = 840 / (1 + slope * slope);
    const x = 2 * (0.72 * edge - 429);
    const beam = p.createLinearGradient(x, 0, x + dx, -dx * slope);
    for (const [stop, a] of [
      [0, 0],
      [0.08, 0.04],
      [0.11, 0.58],
      [0.14, 0.26],
      [0.21, 0.87],
      [0.33, 1],
      [0.84, 1],
      [0.935, 0.78],
      [0.956, 0.32],
      [0.973, 0.75],
      [1, 0],
    ]) {
      beam.addColorStop(stop, "rgba(0,0,0," + a + ")");
    }
    p.globalCompositeOperation = "destination-in";
    p.fillStyle = beam;
    p.fillRect(0, 0, 1210, 900);
    p.globalCompositeOperation = "source-over";
    c.drawImage(p.canvas, 0, 0, 605, 450);
    c.save();
    c.globalAlpha = pose(lamp, t);
    c.globalCompositeOperation = "lighter";
    light(c, 184, 287, 61, "#24e2ff");
    star(c, 184, 287, 20, "#c8fff5");
    c.restore();
    foot(c);
    c.restore();
  }

  return { drawPhotograph, drawSend };
})();
