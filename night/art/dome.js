// Keys are [seconds, position, optional velocity per second]. A breakdown
// can carry speed through a pose. Matching stopped keys give a true hold.
function domeTrack(keys) {
  return time => {
    if (time <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) {
      if (time > keys[i][0]) continue;
      const [a, from, out = 0] = keys[i - 1], [b, to, into = 0] = keys[i];
      const u = (time - a) / (b - a), v = 1 - u;
      return from + (to - from) * u * u * (1 + 2 * v)
        + (b - a) * u * v * (v * out - u * into);
    }
    return keys.at(-1)[1];
  };
}

// Two readings. Check the dial, follow the glint, lean in for a second
// look. The eyes arrive first. The scarf takes the weight a few frames later.
const domeGaze = domeTrack([
  [.23, 0], [.31, 1], [.83, 1], [.91, -.35], [1.78, -.35], [1.86, -.06],
  [3.88, -.06], [3.96, -.8], [5.07, -.8], [5.14, -.5], [6.08, -.5], [6.18, 0],
  [7.3, 0], [7.38, .32], [8.52, .32], [8.61, -.28], [10.74, -.28],
  [10.83, .92], [11.26, .92], [11.35, -.6], [12.96, -.6], [13.05, 0],
]);
const domeNod = domeTrack([
  [.35, 0], [.54, .083, .28], [.67, .098], [.9, .089], [1.16, -.041, -.16],
  [1.29, -.05], [1.74, -.033], [2.8, -.025], [3.6, -.022],
  [4.04, -.022], [4.39, -.075, -.045], [4.91, -.083], [5.54, -.055],
  [6.29, -.055], [6.69, 0], [7.46, 0], [7.87, .027], [8.74, .027],
  [9.04, -.022, -.055], [9.76, -.032], [10.85, -.032], [11.09, .066],
  [11.39, .061], [11.62, -.057, -.12], [11.76, -.064], [12.37, -.052],
  [13.12, -.052], [13.55, 0],
]);
const domeLean = domeTrack([
  [.44, 0], [.82, -1.2], [1.16, 2.3, 7], [1.62, 3.6], [2.27, 3],
  [3.87, 3], [4.16, 3.65], [4.72, -1, -3], [5.27, -1.6], [6.91, 0],
  [7.48, 0], [7.7, -1], [8.16, 4.6, 5], [8.52, 5.4], [9.8, 4.9],
  [11.07, 4.9], [11.53, 2.6, -8], [12.02, -.9], [13.42, 0],
]);
const domeBlink = domeTrack([
  [3.79, 0], [3.86, 1], [3.9, 1], [3.99, .16, -4], [4.08, 0],
  [10.68, 0], [10.74, 1], [10.77, 1], [10.91, 0],
]);
// Respiration continues across a new run. Let the shoulders stay down
// between breaths, with very little of their travel reaching the chin.
const domeBreath = domeTrack([
  [0, 0], [.62, .9, .9], [1.08, 1.12], [1.47, 1.05, -.57], [3.08, 0],
  [3.65, 0], [4.55, .72], [6.74, .03], [7.93, .03], [8.92, 1.28, .46],
  [9.3, 1.35], [9.94, 1.09, -.91], [11.83, 0], [12.42, 0],
  [13.16, .84], [13.47, .77, -.51], [15.26, 0],
]);
const domeFocus = domeTrack([[.42, 0], [.51, 1], [.79, 1], [1.35, .78]]);
const domeLift = domeTrack([[.37, 0], [.48, -.08], [.78, .94, 2], [.93, 1.09], [1.62, .86]]);
const domeSmile = domeTrack([[.81, 0], [1.11, .85, 1.3], [1.45, 1]]);

// The motor, piston and cable all follow the same altitude shaft. No frame history.
function drawDome(c, t, aim, lock, art, beat, resolvedAge) {
  const angle = -.8 + .54 * aim;
  const sx = Math.cos(angle), sy = Math.sin(angle);
  const amber = '#ffac5d', dark = '#090819';
  function part(name, x, y, size = 1) {
    const img = art['dome-' + name];
    c.drawImage(img, x, y, img.width * .5 * size, img.height * .5 * size);
  }
  function disk(x, y, r, fill) {
    c.fillStyle = fill;
    c.beginPath();
    c.arc(x, y, r, 0, 2 * Math.PI);
    c.fill();
  }
  function glow(x, y, r, power) {
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, 'rgba(255,172,74,' + power + ')');
    g.addColorStop(.31, 'rgba(255,90,35,' + power * .41 + ')');
    g.addColorStop(1, 'rgba(253,80,38,0)');
    disk(x, y, r, g);
  }
  function wheel(x, y, rotation, scale) {
    c.save();
    c.translate(x, y);
    c.rotate(rotation);
    part('wheel', -55 * scale, -55 * scale, scale);
    c.restore();
  }
  c.save();
  c.beginPath();
  c.rect(0, 645, 1200, 315);
  c.clip();
  part('glass', 0, 645);
  // The corona washes through the glass directly behind the crown.
  glow(472, 688, 41, .98);

  // Curled detector leads and sliding lift rod, in bearing coordinates.
  c.save();
  c.translate(840, 858);
  for (let k = 0; k < 2; k++) {
    const x = (-156 + k * 17) * sx - 12 * sy;
    const y = (-156 + k * 17) * sy + 12 * sx;
    c.beginPath();
    c.moveTo(x, y);
    c.bezierCurveTo(x - 5, y + 67, -87, 135 - k * 31, -30, 69);
    c.strokeStyle = dark;
    c.lineWidth = 7;
    c.stroke();
    c.strokeStyle = k ? '#873946' : '#50344a';
    c.lineWidth = 1.8;
    c.stroke();
  }
  const x = 121 * sx - 43 * sy, y = 121 * sy + 43 * sx;
  const length = Math.hypot(x - 52, y - 87);
  c.save();
  c.translate(52, 87);
  c.rotate(Math.atan2(y - 87, x - 52));
  for (const [h, w, color] of [[10,length,dark], [7,length,'#794757'], [4,length,'#e19562'],
                               [20,58,dark], [16,53,'#46263b'], [9,53,'#21162d']]) {
    c.fillStyle = color;
    c.fillRect(0, -h * .5, w, h);
  }
  c.fillStyle = amber;
  c.fillRect(1, -9, 52, 1.6);
  c.fillRect(47, -10, 3, 14);
  c.restore();
  c.save();
  c.rotate(angle);
  part('tube', -185, -82);
  disk(121, 43, 8, dark);
  disk(121, 43, 5, '#77394a');
  disk(120, 42, 2, amber);
  glow(203, -22, 24, .28 + .55 * lock);
  if (lock > 0) {
    c.save();
    c.globalAlpha *= lock;
    c.lineWidth = 1.5;
    c.strokeStyle = '#ffdc95';
    c.beginPath();
    c.ellipse(212, 0, 9, 42, 0, 3.3, 4.82);
    c.stroke();
    glow(208, -34, 34, .74);
    c.restore();
  }
  glow(-163, -13, 13, .32 + .35 * lock);
  c.restore();
  part('mount', -90, 0);
  wheel(0, 0, angle, 1);
  wheel(42, 54, -3.3 * angle, .32);
  glow(-30, -36, 33, .35);
  c.restore();

  // On a hit the gaze leaves the dial, then the chin lifts, then he smiles.
  const lift = domeLift(resolvedAge), smile = domeSmile(resolvedAge);
  const focus = domeFocus(resolvedAge);
  const gaze = domeGaze(beat) * (1 - focus) - .7 * focus;
  const shoulderRise = domeBreath(t % 15.8) + 2.6 * smile;
  const lean = domeLean(beat) * (1 - .67 * lock) + 2.2 * smile;
  const nod = domeNod(beat) * (1 - .8 * lock) - .109 * lift;
  const turn = (aim - .5) * .44;
  c.save();
  c.translate(15, 0);
  wheel(582, 930, turn, .88);
  glow(592, 885, 68, .31 + .26 * lock);
  c.save();
  c.translate(421 + lean + 2 * lift, 822 - .41 * shoulderRise - 3.4 * lift);
  c.rotate(nod);
  c.translate(-421, -822);
  part('head', 330, 670);

  // The lid passes over the pupil without squashing the catchlight.
  const blink = domeBlink(beat);
  const upper = -6 - 1.4 * lift + .8 * gaze;
  const lid = upper + (5 - upper) * blink;
  c.save();
  c.translate(472, 772);
  c.beginPath();
  c.moveTo(-6, 1);
  c.quadraticCurveTo(2, lid, 6, -3);
  c.quadraticCurveTo(2, 5, -6, 1);
  c.fillStyle = '#f3a458';
  c.fill();
  c.clip();
  const eyeX = 2.3 - 1.55 * gaze, eyeY = -.75 + 1.8 * gaze;
  disk(eyeX, eyeY, 3.52, dark);
  disk(eyeX + .85, eyeY - .44, 1.15, '#fff6cb');
  c.restore();
  c.beginPath();
  c.moveTo(465, 773);
  c.quadraticCurveTo(474, 772 + lid, 479, 769);
  c.strokeStyle = '#301021';
  c.lineWidth = 1.8;
  c.stroke();
  c.beginPath();
  c.moveTo(482, 797);
  c.quadraticCurveTo(476, 799, 475 - 6 * smile, 796 - 3 * smile);
  c.strokeStyle = '#541527';
  c.stroke();
  glow(485, 783, 49, .08 + .21 * lock);
  c.restore();

  c.save();
  c.translate(400, 960);
  c.rotate(lean / 138);
  c.scale(1, 1 + shoulderRise / 138);
  c.translate(-400, -960);
  part('coat', 272, 798);
  c.restore();
  // The knuckle at (582,887) rides one point on the rim. Pivot the
  // sleeve there so the shoulder can still rise underneath the scarf.
  const gripX = 582 + 43 * Math.sin(turn), gripY = 930 - 43 * Math.cos(turn);
  c.translate(gripX, gripY);
  c.rotate(Math.atan2(gripY - 862 + shoulderRise, gripX - 400 - lean)
    - Math.atan2(25, 182));
  c.translate(-582, -887);
  part('arm', 335, 840);
  c.restore();

  glow(422, 697, 54, .22);
  glow(638, 907, 44, .2 + .6 * lock);
  glow(1144, 920, 27, .38);
  c.restore();
}
