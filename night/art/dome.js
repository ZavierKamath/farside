// The motor, piston and cable all follow the same altitude shaft. No frame history.
function drawDome(c, t, aim, lock, art) {
  const angle = -.8 + .54 * aim;
  const sx = Math.cos(angle), sy = Math.sin(angle);
  const breath = Math.sin(2.1 * t) + .25 * Math.sin(4.2 * t);
  const lift = lock * (1 + 1.5 * (1 - lock));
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

  // Zavier lifts his chin and breaks into a smile as the image resolves.
  c.save();
  c.translate(15, 0);
  wheel(582, 930, aim * 2.43, .88);
  glow(592, 885, 68, .31 + .26 * lock);
  const rise = 1.45 * breath - 4.5 * lift;
  c.save();
  c.translate(421 + 4 * lift, 822 + rise);
  c.rotate(.016 * Math.sin(t * 1.5) + .038 * (aim - .5) - .109 * lift);
  c.translate(-421, -822);
  part('head', 330, 670);

  // Brief blink. The catchlight and gaze stay under the upper lid.
  const lid = Math.max(0, 1 - Math.abs(((t + .14) % 5.3) - 3.6) * 9);
  const blink = lid * lid * (3 - 2 * lid);
  c.save();
  c.translate(472, 772);
  c.scale(1, (1 - blink) * (.89 + .21 * lift));
  c.beginPath();
  c.moveTo(-6, 1);
  c.quadraticCurveTo(0, -6, 6, -3);
  c.quadraticCurveTo(5, 5, -6, 1);
  c.fillStyle = '#f3a458';
  c.fill();
  disk(2.1, -.75, 3.52, dark);
  disk(3.25, -1.7 + aim - lift, 1.15, '#fff6cb');
  c.restore();
  c.beginPath();
  c.moveTo(465, 773);
  c.quadraticCurveTo(472, 765 + 9 * blink, 479, 769 + blink * 3);
  c.strokeStyle = '#301021';
  c.lineWidth = 1.8;
  c.stroke();
  c.beginPath();
  c.moveTo(482, 797);
  c.quadraticCurveTo(476, 799, 475 - 6 * lift, 796 - 3 * lift);
  c.strokeStyle = '#541527';
  c.stroke();
  glow(485, 783, 49, .08 + .21 * lock);
  c.restore();

  c.save();
  c.translate(0, rise * .71);
  part('coat', 272, 798);
  c.restore();
  // The fingertips stay on the wheel as his shoulder drops.
  c.translate(582 + (aim - .5) * 11, 930);
  c.rotate(.105 * (aim - .5) - .019 * lift);
  c.translate(-582, -930);
  part('arm', 335, 840);
  c.restore();

  glow(422, 697, 54, .22);
  glow(638, 907, 44, .2 + .6 * lock);
  glow(1144, 920, 27, .38);
  c.restore();
}
