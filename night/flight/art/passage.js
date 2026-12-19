// The same plates fill the stage, the viewfinder and the opening shot. Use
// elapsed time rather than accumulated offsets so replay can seek backwards.
function paperSky(c, art, w, h, t, job, opening = false, focus = w / 2, progress = 0) {
  const { min, max, cos, sin, exp } = Math;
  const drift = drawFlight.drift;
  c.save();
  const storm = job === 2,
    late = job >= 5;
  const descent = opening ? 1 - exp(-t * 0.44) : 0;
  const span = max(w, h * 1.68),
    xx = (w - span) * 0.5;
  const floor = h * (opening ? 0.66 - 0.065 * descent : late ? 0.395 : job === 4 ? 0.53 : 0.48);
  const offset = [0, 0.12, 0.36, 0.19, 0.49, 0.57, 0.7][job];
  c.drawImage(art["passage-sky"], xx, 0, span, h);
  // The giant hangs in almost the same place while the near ribs slide by.
  const size = h * (opening ? 0.96 : 0.58);
  const planetX = opening ? w * 0.78 : min(w - size * 0.24, focus + h * (job === 3 ? 0.12 : 0.23));
  const y = h * (opening ? 0.25 - 0.06 * descent : 0.285 + 0.027 * job);
  c.drawImage(art["passage-giant"], planetX - size / 2, y - size * 0.272, size, size * 0.545);
  function plate(name, travel, top, width, height) {
    const mod = ((travel % (2 * width)) + 2 * width) % (2 * width);
    for (let j = 0; j * width - mod < w; j++) {
      const left = j * width - mod;
      if (left + width < 0) continue;
      c.save();
      c.translate(j % 2 ? left + width : left, top);
      if (j % 2) c.scale(-1, 1);
      c.drawImage(art["passage-" + name], 0, 0, width + 0.6, height);
      c.restore();
    }
  }
  const pan = offset * span + h * (progress * 0.21 + 0.048 * descent);
  plate("distance", -xx + pan, floor - h * 0.133, span, h * 0.684);
  plate(
    "bank",
    h * (t * 0.011 + 0.056 * descent) + pan * 0.58,
    floor - h * (storm ? 0.31 : 0.24),
    h * 2.04,
    h * 0.32,
  );
  plate(
    "arches",
    -xx + pan * 1.24 + h * (0.035 * descent + 0.18 * progress),
    floor - h * 0.03,
    span,
    h * 0.685,
  );
  c.globalAlpha = 0.46;
  plate("bank", h * (t * 0.022 + 0.36) + pan, floor + h * 0.184, h * 1.1, h * 0.116);
  c.globalAlpha = 1;
  if (!opening) {
    c.fillStyle = ["#121c421d", "#6814282b", "#161737a6", "#43113636", "#19213e6a", "#30153760", "#0f16377a"][
      job
    ];
    c.fillRect(0, 0, w, h);
    if (storm) {
      const f = t % 12.9;
      const strength = exp(-(((f - 2.3) * 11) ** 2)) + 0.49 * exp(-(((f - 2.57) * 22) ** 2));
      if (strength > 0.005) lunar.glow(c, focus + h * 0.24, h * 0.31, h * 0.4, "#fae9ff", strength * 0.55);
    }
    const bottom = c.createLinearGradient(0, h * 0.438, 0, h * 0.676);
    bottom.addColorStop(0, "#101a3100");
    bottom.addColorStop(0.7, "#101a31bf");
    bottom.addColorStop(1, "#101a31f5");
    c.fillStyle = bottom;
    c.fillRect(0, h * 0.438, w, h * 0.57);
  }
  // Narrow ribbons of mist peel away from a thermal. The leading and trailing
  // ends come off the plate at different times, like a stroke of a dry brush.
  for (let i = 0; i < 26; i++) {
    const r = (i * 0.618) % 1,
      period = 8 + 14 * r,
      q = (i * 0.371 + t / period) % 1;
    const x = w * (1.14 - 1.45 * q),
      y = h * (0.22 + 0.38 * ((i * 0.79) % 1) + 0.031 * drift(i + q * 3, 42));
    const l = h * (0.013 + 0.091 * r * r);
    c.globalAlpha = 0.21 * Math.sin(q * Math.PI) ** 2;
    lunar.ink(
      c,
      x,
      y,
      x + l * 0.64,
      y + (storm ? -7 : 3),
      x + l,
      y + (storm ? -14 : 1),
      "#fff4ce",
      h * 0.0022,
    );
  }
  c.restore();
}

function drawArrival(c, t, art) {
  if (reduce.matches) t = 6;
  const drift = drawFlight.drift;
  const close = 1 - Math.exp(-t / 2.1),
    brake = Math.max(0, t - 2.3);
  const kick = Math.exp(-brake * 1.3) * Math.sin(brake * 4.5);
  const gust = drift(t * 0.44, 31) - drift(t * 0.44 - 0.2, 31);
  const x = 1130 + 170 * close + 14 * drift(t * 0.19, 93),
    y = 310 + 215 * close - 62 * (1 - Math.exp(-brake)) + 12 * drift(t * 0.27, 6);
  c.save();
  paperSky(c, art, 1920, 1080, t, 0, true);
  const flame = 0.13 + 0.85 * lunar.smooth((t - 1.79) * 6) * lunar.smooth((2.4 - t) * 4);
  paperBalloon(
    c,
    t,
    x,
    y,
    0.95 + 1.4 * close,
    flame,
    0.012 * gust - 0.045 * kick + 0.083 * (1 - close),
    12 * kick - 10 * (1 - close) - 5 * gust,
    art,
    0,
  );
  c.restore();
}
