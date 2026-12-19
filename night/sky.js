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
