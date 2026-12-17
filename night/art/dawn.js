// A slow push across the sill. The sun clears the saddle while the shadow
// retreats across the graph paper. Each exposure can be drawn independently.
function drawDawn(c, t, art) {
  const {sin, cos, exp, PI} = Math;
  const rise = 1 - exp(-Math.max(0, t) / 9);
  const sunX = 1191 + 11 * rise, sunY = 339 - 51 * rise;
  function glow(x, y, w, h, color, power) {
    c.save();
    c.translate(x, y);
    c.scale(w, h);
    const g = c.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0, color);
    g.addColorStop(.36, color + '70');
    g.addColorStop(1, color + '00');
    c.globalAlpha *= power;
    c.fillStyle = g;
    c.fillRect(-1, -1, 2, 2);
    c.restore();
  }
  function gleam(x, y, size, power) {
    glow(x, y, 7 * size, 7 * size, '#ff9952', .48 * power);
    glow(x, y, size * 7, size * .54, '#fffbd0', power);
    glow(x, y, size * .53, size * 5, '#fff2c2', power);
    glow(x, y, size * 1.72, size * 1.72, '#fffef1', power);
  }
  function push(scale, dx, dy) {
    c.translate(960 + dx * rise, 540 + dy * rise);
    c.scale(1 + scale * rise, 1 + scale * rise);
    c.translate(-960, -540);
  }
  c.save();
  c.save();
  push(.037, -5, -7);
  c.drawImage(art['dawn-sky'], 0, 0);
  for (const [x, y, s] of [[274, 82, 3], [760, 40, 1.7], [879, 106, 2], [1521, 74, 2.6]]) {
    gleam(x, y, s, (.38 + .43 * sin(x + t * .62) ** 2) * (1 - rise * .56));
  }
  glow(sunX, sunY, 245, 203, '#ffb343', .46);
  glow(sunX, sunY, 119, 107, '#fff2aa', .9);
  c.fillStyle = '#fffef5';
  c.beginPath();
  c.arc(sunX, sunY, 52, 0, PI * 2);
  c.fill();
  c.drawImage(art['dawn-town'], 0, 0);
  for (const [x, y] of [[223,204], [625,256], [1524,226], [1742,222]]) {
    glow(x, y, 16, 16, '#ff4a27', .32 + .6 * cos(t * 1.45 + x) ** 8);
  }
  for (const [x, y] of [[350,365], [591,390], [1498,397], [1584,383], [905,405]]) {
    glow(x, y, 38, 30, '#ff872e', .3 + .17 * sin(t * .93 + x));
  }
  c.globalCompositeOperation = 'lighter';
  glow(sunX, sunY, 322, 170, '#ff6b32', .3 + .14 * rise);
  glow(sunX, sunY, 86, 96, '#ffba6d', .62);
  glow(sunX, sunY, 509, 6, '#ffaf70', .36);
  glow(sunX, sunY, 4, 174, '#fff192', .35);
  c.restore();

  push(.103, -21, -10);
  c.drawImage(art['dawn-desk'], 0, 0);
  c.save();
  c.globalCompositeOperation = 'lighter';
  glow(1167, 439, 306, 159, '#ff672c', .21 + .16 * rise);
  glow(1080 - 96 * rise, 524, 412, 140, '#ff833a', .13 + .17 * rise);
  c.restore();
  c.save();
  c.translate(1210, 578);
  c.scale(1 - .106 * rise, 1 - .137 * rise);
  c.drawImage(art['dawn-shadow'], -830, -188);
  c.restore();
  c.drawImage(art['dawn-stone'], 600, 390);
  c.save();
  c.globalCompositeOperation = 'lighter';
  glow(1089 + rise * 44, 462, 172, 74, '#ff952c', .2 + rise * .15);
  gleam(905, 493, 3.1, .29 + .67 * sin(.41 * t + .16) ** 8);
  gleam(1119, 469, 2, .76 * sin(.69 * t + .42) ** 10);
  gleam(1430, 647, 2.6, .68 * sin(.5 * t + .8) ** 8);
  // Dust in the light inside the pressure glass.
  for (let i = 1; i <= 63; i++) {
    const a = i * 97.1, phase = .17 * t + a;
    const x = 926 + 813 * sin(a) + 26 * cos(phase * 1.5);
    const y = 335 + 274 * cos(2.27 * a) + 22 * sin(phase);
    const radius = 1.4 + (i % 7) * .62;
    glow(x, y, radius, radius, '#ffca78', .39 * sin(phase * 1.77) ** 4);
  }
  c.restore();
  c.restore();

  c.save();
  const fade = c.createLinearGradient(0, 587, 0, 963);
  for (const [stop, a] of [[0, '00'], [.23, '15'], [.43, '86'], [.59, 'dd'], [.78, 'f6'], [1, 'ff']]) {
    fade.addColorStop(stop, '#0a091a' + a);
  }
  c.fillStyle = fade;
  c.fillRect(0, 587, 1920, 493);
  c.restore();
}
