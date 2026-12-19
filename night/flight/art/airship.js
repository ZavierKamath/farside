// Paper balloon with the shorebird camera. Same units, origins and motion as
// scene.js balloon(); c is already scaled by two, so plates print at 2px/unit.
// Only this declaration runs at load; the kit is built on the first call.
function paperBalloon(c, t, x, y, scale, fire, lean, swing, art, flash) {
  const k =
    paperBalloon.kit ||
    (paperBalloon.kit = (() => {
      const { sin, cos, floor, min, max, abs, PI } = Math;
      const col = {
        ink: "#141a2e",
        ivory: "#fbeccb",
        ivoryD: "#e3c995",
        ver: "#ec4a26",
        verD: "#a92e1a",
        pet: "#0f4c5c",
        petL: "#1d7f84",
        gold: "#f2b437",
        goldL: "#ffd36b",
      };
      const clamp = (v, a = 0, b = 1) => min(b, max(a, v));
      const fract = (v) => v - floor(v);
      const seed = (n) => fract(sin(n * 239.47 + 2) * 9943.5);
      // The same seamless silk as scene.js, so the pennant flies identically.
      function drift(s, o = 0) {
        const j = floor(s),
          f = fract(s),
          v = (n) => seed(n + o) * 2 - 1;
        const [a, b, cc, d] = [v(j - 1), v(j), v(j + 1), v(j + 2)];
        return b + 0.5 * f * (cc - a + f * (2 * a - 5 * b + 4 * cc - d + f * (3 * (b - cc) + d - a)));
      }
      function glow(c, x, y, r, hex, s) {
        if (s <= 0) return;
        const g = c.createRadialGradient(x, y, 0, x, y, r);
        g.addColorStop(0, hex);
        g.addColorStop(1, hex + "00");
        c.save();
        c.globalAlpha *= clamp(s);
        c.fillStyle = g;
        c.fillRect(x - r, y - r, 2 * r, 2 * r);
        c.restore();
      }
      function glint(c, x, y, r, hex) {
        c.fillStyle = hex;
        c.beginPath();
        c.moveTo(x - r, y);
        c.lineTo(x - r * 0.12, y - r * 0.12);
        c.lineTo(x, y - r);
        c.lineTo(x + r * 0.12, y - r * 0.12);
        c.lineTo(x + r, y);
        c.lineTo(x + r * 0.12, y + r * 0.12);
        c.lineTo(x, y + r);
        c.lineTo(x - r * 0.12, y + r * 0.12);
        c.fill();
      }
      // A paper cord: ink edge, gold body, ivory stitches along the seam.
      function cord(c, x0, y0, x1, y1, w = 1) {
        c.lineCap = "round";
        c.strokeStyle = col.ink;
        c.lineWidth = 2.6 * w;
        c.beginPath();
        c.moveTo(x0, y0);
        c.lineTo(x1, y1);
        c.stroke();
        c.strokeStyle = col.gold;
        c.lineWidth = 1.1 * w;
        c.stroke();
        c.strokeStyle = col.goldL;
        c.lineWidth = 0.5 * w;
        c.setLineDash([1.2, 3.4]);
        c.stroke();
        c.setLineDash([]);
      }
      function poly(c, pts, fill, stroke, w = 1) {
        c.beginPath();
        for (const [px, py] of pts) c.lineTo(px, py);
        c.closePath();
        if (fill) {
          c.fillStyle = fill;
          c.fill();
        }
        if (stroke) {
          c.strokeStyle = stroke;
          c.lineWidth = w;
          c.lineJoin = "round";
          c.stroke();
        }
      }
      // The long pennant: a twisting paper ribbon with a swallowtail.
      function pennant(c, t, swing) {
        const top = [],
          bot = [],
          faces = [];
        for (let i = 0; i <= 156; i += 3) {
          const q = i / 156,
            s = t * 5.15 - i * 0.074,
            f = 10 * drift(s) + 3 * drift(s * 2.47, 504) + swing * 0.58,
            h = (1 - q) * swing,
            cy = 136.5 - (8 + f) * q + 3 * q,
            twist = cos(i * 0.045 - t * 2.3 + drift(s * 0.5, 77)),
            w = (4.2 - 1.2 * q) * (0.35 + 0.65 * abs(twist));
          top.push([-i + h, cy - w]);
          bot.push([-i + h, cy + w]);
          faces.push(twist);
        }
        const n = top.length - 1,
          [tx, ty] = top[n],
          [bx, by] = bot[n],
          mx = (tx + bx) / 2 + 5,
          my = (ty + by) / 2;
        // ink silhouette first, so the ribbon reads against any sky
        c.save();
        c.translate(0.8, 0.8);
        poly(
          c,
          [...top, [tx - 7, ty - 2], [mx, my], [bx - 7, by + 2], ...bot.reverse()],
          col.ink,
          col.ink,
          2.4,
        );
        bot.reverse();
        c.restore();
        for (let j = 0; j < n; j++) {
          const i = j * 3,
            band = i % 28 < 5,
            front = faces[j] >= 0;
          let fill = band ? (front ? col.ivory : col.ivoryD) : front ? col.ver : col.verD;
          if (i % 56 > 41 && i % 56 < 47) fill = front ? col.pet : "#0a3442";
          poly(c, [top[j], top[j + 1], bot[j + 1], bot[j]], fill, fill, 0.4);
        }
        poly(c, [top[n], [tx - 7, ty - 2], [mx, my], [bx - 7, by + 2], bot[n]], col.ver, col.ink, 0.8);
        // gold selvage along the lower edge, as on the old streamer
        c.strokeStyle = col.gold;
        c.lineWidth = 0.9;
        c.beginPath();
        for (let j = 0; j <= min(n, 39); j++) c.lineTo(bot[j][0], bot[j][1] - 0.5);
        c.stroke();
      }
      function flame(c, t, fire) {
        const f = 0.09 + fire * 0.91;
        c.save();
        c.globalCompositeOperation = "lighter";
        glow(c, 0, 106, 100, "#ff5619", f);
        glow(c, 0, 126, 39, "#ffee92", f);
        c.restore();
        const layers = [
          [1, "#ff5a1f", 9.5],
          [0.74, "#ffb22e", 6.6],
          [0.46, "#fff3c8", 3.8],
        ];
        for (const [m, hex, w] of layers) {
          const h = (36 * f + 3) * m * (0.86 + 0.22 * drift(t * 11 + m * 7, 31)),
            lean = 3.2 * drift(t * 7.3, 12) * f,
            ww = w * (0.55 + 0.45 * f);
          c.fillStyle = hex;
          c.beginPath();
          c.moveTo(-ww, 134);
          c.bezierCurveTo(-ww * 1.25, 134 - h * 0.45, lean - ww * 0.35, 134 - h * 0.7, lean, 134 - h);
          c.bezierCurveTo(lean + ww * 0.35, 134 - h * 0.7, ww * 1.25, 134 - h * 0.45, ww, 134);
          c.closePath();
          c.fill();
        }
        // sparks lifted on a hard burn
        for (let j = 0; j < 5; j++) {
          const q = fract(t * 1.7 + seed(j)),
            a = fire * (1 - q);
          if (a < 0.05) continue;
          c.fillStyle = `rgba(255,214,120,${a.toFixed(2)})`;
          c.fillRect(drift(t * 3 + j * 9, 5) * 6 - 0.6, 126 - q * 22 - 30 * fire, 1.2, 1.2);
        }
      }
      function burner(c) {
        poly(
          c,
          [
            [-18, 134],
            [19, 134],
            [17, 141],
            [-16, 141],
          ],
          col.gold,
          col.ink,
          1.6,
        );
        c.fillStyle = col.pet;
        for (const bx of [-12, -4, 4, 12]) c.fillRect(bx - 1.5, 136, 3, 3);
        c.fillStyle = col.goldL;
        c.fillRect(-16, 134.6, 33, 0.8);
        cord(c, -16, 134, -17, 114, 0.7);
        cord(c, 17, 134, 18, 114, 0.7);
      }
      // A tiny shorebird weathervane with its own pennant above the crown.
      function crown(c, t) {
        cord(c, 0, -113, 0, -128, 0.9);
        const turn = 0.15 * drift(t * 0.6, 9);
        c.save();
        c.translate(0, -130);
        c.scale(cos(turn * 3), 1);
        poly(
          c,
          [
            [-7, 1],
            [-5, -3],
            [1, -4],
            [4, -6],
            [7, -4],
            [12, -3],
            [7, -1],
            [5, 2],
            [-4, 3],
            [-9, 5],
          ],
          col.ivory,
          col.ink,
          1.1,
        );
        poly(
          c,
          [
            [1, -4],
            [4, -6],
            [7, -4],
            [4, -3],
          ],
          col.ink,
        );
        poly(
          c,
          [
            [7, -4],
            [12, -3],
            [7, -2],
          ],
          col.gold,
        );
        poly(
          c,
          [
            [-4, -1],
            [2, -1.5],
            [3, 1],
            [-4, 1.5],
          ],
          col.ver,
        );
        c.restore();
        const wave = sin(t * 7.1) * 1.6;
        poly(
          c,
          [
            [0, -126],
            [-11, -123 + wave],
            [-8, -121.5 + wave * 0.6],
            [-11, -120 + wave],
            [0, -121],
          ],
          col.ver,
          col.ink,
          0.8,
        );
      }
      function lens(c, t, flash, cx, cy) {
        const r = 11.6;
        c.save();
        c.beginPath();
        c.arc(cx, cy, r, 0, 2 * PI);
        c.clip();
        c.fillStyle = "#2b2342";
        c.fillRect(cx - r, cy - r, 2 * r, 2 * r);
        const ap = r * clamp(0.56 + 0.12 * sin(t * 0.9) + 0.05 * drift(t * 0.4, 3) - 0.42 * flash, 0.12, 0.8),
          rot = t * 0.25;
        // six iris blades, edges sweeping tangent to the aperture
        c.strokeStyle = "#5a4d74";
        c.lineWidth = 0.7;
        for (let j = 0; j < 6; j++) {
          const a = rot + (j * PI) / 3;
          c.beginPath();
          c.moveTo(cx + cos(a) * ap, cy + sin(a) * ap);
          c.lineTo(
            cx + cos(a) * ap + cos(a + PI / 2) * r * 1.4,
            cy + sin(a) * ap + sin(a + PI / 2) * r * 1.4,
          );
          c.stroke();
        }
        const g = c.createRadialGradient(cx - 2, cy - 2, 0, cx, cy, ap);
        g.addColorStop(0, "#2aa1a0");
        g.addColorStop(0.6, "#0e4d5c");
        g.addColorStop(1, "#06202b");
        c.beginPath();
        for (let j = 0; j < 6; j++) {
          const a = rot + (j * PI) / 3;
          c.lineTo(cx + cos(a) * ap, cy + sin(a) * ap);
        }
        c.closePath();
        c.fillStyle = g;
        c.fill();
        // reflections cut from tissue: a crescent, a dot and the burner's ember
        c.fillStyle = "rgba(255,248,228,0.55)";
        c.beginPath();
        c.arc(cx, cy, r * 0.78, PI * 1.05, PI * 1.55);
        c.arc(cx + 1.4, cy + 1.4, r * 0.62, PI * 1.55, PI * 1.05, true);
        c.fill();
        c.fillStyle = "#fffdf2";
        c.beginPath();
        c.arc(cx - r * 0.42, cy - r * 0.38, 1.3, 0, 2 * PI);
        c.fill();
        c.fillStyle = "rgba(255,160,70,0.6)";
        c.beginPath();
        c.arc(cx + r * 0.45, cy + r * 0.4, 0.9, 0, 2 * PI);
        c.fill();
        c.restore();
        // focus ring index creeping as it hunts
        const fa = -PI / 2 + 0.6 * drift(t * 0.35, 41);
        c.fillStyle = col.ver;
        c.beginPath();
        c.arc(cx + cos(fa) * 14.2, cy + sin(fa) * 14.2, 1.1, 0, 2 * PI);
        c.fill();
      }
      function eye(c, t, flash, ex, ey) {
        const b = (t + 0.7) % 4.6,
          b2 = (t + 0.7) % 13.1;
        let lid = b < 0.16 ? sin((b / 0.16) * PI) : 0;
        if (b2 > 0.3 && b2 < 0.44) lid = max(lid, sin(((b2 - 0.3) / 0.14) * PI));
        lid = max(lid, clamp(flash * 1.6));
        c.fillStyle = col.ivory;
        c.beginPath();
        c.arc(ex, ey, 2.7, 0, 2 * PI);
        c.fill();
        c.fillStyle = col.ink;
        c.beginPath();
        c.arc(ex + 0.5, ey, 1.6, 0, 2 * PI);
        c.fill();
        c.fillStyle = "#fffdf2";
        c.fillRect(ex, ey - 1, 0.8, 0.8);
        if (lid > 0.02) {
          c.save();
          c.beginPath();
          c.arc(ex, ey, 2.9, 0, 2 * PI);
          c.clip();
          c.fillStyle = col.pet;
          c.fillRect(ex - 3, ey - 3, 6, 6 * lid);
          c.fillStyle = col.goldL;
          c.fillRect(ex - 3, ey - 3 + 6 * lid - 0.5, 6, 0.6);
          c.restore();
        }
      }
      function legs(c, t, swing, hop) {
        c.lineCap = "round";
        for (const [lx, ph] of [
          [-8, 0],
          [6, 1.7],
        ]) {
          const dangle = 0.12 * sin(t * 2.2 + ph) - swing * 0.01 + hop * 0.04;
          const fx = lx + sin(dangle) * 8,
            fy = 24 + cos(dangle) * 8;
          c.strokeStyle = col.ink;
          c.lineWidth = 2.4;
          c.beginPath();
          c.moveTo(lx, 22);
          c.lineTo(fx, fy);
          c.lineTo(fx + 3.5, fy + 0.6);
          c.stroke();
          c.strokeStyle = col.gold;
          c.lineWidth = 1;
          c.stroke();
        }
      }
      return { col, clamp, drift, glow, glint, cord, pennant, flame, burner, crown, lens, eye, legs };
    })());
  const { sin } = Math;
  const kick = k.clamp(flash);
  c.save();
  c.imageSmoothingEnabled = true;
  c.imageSmoothingQuality = "high";
  c.translate(x, y);
  c.scale(scale, scale);
  c.rotate(lean);
  for (const sign of [-1, 1])
    for (const [a, b, h] of [
      [80, 26, 28],
      [47, 62, 22],
      [16, 100, 10],
    ])
      k.cord(c, sign * a, b, sign * h + swing, 152);
  k.pennant(c, t, swing);
  const env = art["airship-envelope"];
  if (env) c.drawImage(env, -104, -117, 208, 236);
  k.crown(c, t);
  const beacon = t % 3.76;
  if (beacon < 0.12 || (beacon > 0.23 && beacon < 0.3)) {
    k.glow(c, 0, -134, 9, "#ffe8a0", 0.9);
    k.glint(c, 0, -134, 5, "#fff6d8");
  }
  k.flame(c, t, fire);
  k.burner(c);
  c.translate(swing, 169);
  c.rotate(-lean - swing * 0.007);
  // Reaction: the shutter makes the little bird hop, ruffle and squint.
  const hop = kick * (1 - kick) * 4;
  c.translate(0, -2.5 * hop);
  c.scale(1 + 0.05 * hop, 1 - 0.05 * hop);
  k.legs(c, t, swing, hop);
  const body = art["airship-camera"];
  if (body) c.drawImage(body, -50, -30, 100, 63);
  k.eye(c, t, kick, 25, -6);
  k.lens(c, t, kick, 16, 8);
  const wing = art["airship-wing"];
  if (wing) {
    c.save();
    c.translate(-2, 7);
    c.rotate(-0.06 - 0.55 * hop - 0.05 * sin(t * 2.6) - swing * 0.004);
    c.drawImage(wing, -38, -14, 46, 26);
    c.restore();
  }
  k.glow(c, 16, 8, 105, "#efffff", flash);
  if (flash > 0.1) k.glint(c, 16, 8, 42 * flash, "#ffffff");
  c.restore();
}
