// The film and its wake share one seekable curve. Knots are physical events:
// entering the wind, taking a gust, and finally exposing the photograph.
function flightSheet(test, result, diversion) {
  const [start, wind, light, fuel, gust] = test.args,
    f = result?.flight;
  const branch = !!(diversion && (f?.recovery?.length || f?.diversion));
  const path = branch ? f.diversion || f.recovery : f?.path || [];
  const commands = branch ? f.diverted || f.commands : Array.isArray(result?.answer) ? result.answer : [];
  const scale = Math.min(1, 13 / wind.length + 0.16),
    beats = [];
  let clock = 0.3,
    total = 0,
    spent = 0,
    lane = start;
  let tail = { at: clock, lane, slope: 0 };
  // Harmonic means keep velocities continuous even across very unequal
  // intervals. An actual reversal has a moment of weightlessness at its apex.
  function knot(at, lane, bias) {
    const span = at - tail.at,
      rate = (lane - tail.lane) / span;
    if (rate * tail.rate > 0) tail.slope = (2 * rate * tail.rate) / (rate + tail.rate);
    return (tail = { at, lane, slope: 0, rate, bias });
  }
  if (f)
    for (let j = 0; j < wind.length && (j < path.length || j === f.crash); j++) {
      const stop = f.crash === j && (branch || !f.diversion),
        cmd = commands[j];
      const blocked = stop && j === path.length && !!f.reason;
      const entry = blocked ? lane : lane + cmd,
        push = wind[j][entry],
        storm = !blocked && push === 9;
      const offset = blocked || storm || push == null ? 0 : push;
      const kick = branch && j === f.worst ? gust[j] : 0,
        end = path[j] ?? entry + offset + kick;
      const reason = stop ? f.reason || (storm ? "Entered a storm lane" : "Left the sky") : "";
      const action = blocked ? 0.47 : cmd < 0 ? 0.69 : cmd > 0 ? 0.48 : offset ? 0.13 : 0.55;
      const crossing = offset ? 0.32 + 0.15 * Math.abs(offset) : cmd ? 0.16 : 0;
      const duration = scale * (action + crossing + (kick ? 0.56 : 0) + (stop ? 0.2 : 0));
      const act = action * scale,
        air = crossing * scale;
      const knots = [tail];
      if (cmd && offset) knots.push(knot(clock + act, entry, cmd < 0 ? -2 : 1.1));
      if (kick) knots.push(knot(clock + act + air, entry + offset, offset ? 1 : 0));
      knots.push(knot(clock + duration, end, kick ? 3 : offset ? 1 : cmd < 0 ? -2 : 1.1));
      if (!blocked) spent += Math.abs(cmd);
      if (!stop && fuel != null) total += light[j][end];
      beats.push({
        j,
        lane,
        entry,
        end,
        cmd,
        offset,
        kick,
        blocked,
        stop,
        reason,
        storm,
        spent,
        total,
        at: clock,
        duration,
        act,
        air,
        knots,
        travel: blocked ? 0.24 : storm ? 0.54 : 1,
      });
      lane = end;
      clock += duration;
    }
  for (const [j, b] of beats.entries()) {
    const speed = b.travel / b.duration,
      prev = beats[j - 1];
    b.out = 0;
    if (prev) {
      const prior = prev.travel / prev.duration;
      b.into = prev.out = (2 * speed * prior) / (speed + prior);
    } else b.into = 0;
  }
  return { branch, beats, commands, path };
}

function flightPoint(beat, phase) {
  const { at, duration, j, travel, knots, into, out } = beat;
  const t = at + phase * duration;
  const curve = (q, d, a, b) => q * q * (3 - 2 * q) * d + q * (1 - q) * ((1 - q) * a - q * b);
  const x = j - 1 + curve(phase, travel, into * duration, out * duration);
  let k = 1;
  while (k < knots.length - 1 && t > knots[k].at) k++;
  const a = knots[k - 1],
    b = knots[k];
  const span = b.at - a.at,
    q = (t - a.at) / span,
    d = b.lane - a.lane;
  // Heat takes time to lift the envelope. Venting and gusts bite early.
  // The extra term has zero derivative at both ends of the interval.
  const bias = a.slope || b.slope ? 0 : b.bias;
  return [x, a.lane + curve(q, d, a.slope * span, b.slope * span) + d * bias * q * q * (1 - q) * (1 - q)];
}

function navigateFlight(kit, c, t, age, i, test, result, diversion, art) {
  const {
    p,
    rect,
    glint,
    light,
    stitch,
    key,
    balloon,
    drift,
    show,
    text,
    line,
    clamp,
    seed,
    fract,
    windArrow,
  } = kit;
  const { min, max, abs, floor, ceil, round, sin, exp } = Math;
  const gold = "#ffd17c",
    aqua = "#74ffeb",
    hot = "#ff8468",
    white = "#fff3d3",
    ink = "#171128";
  const [start, wind, values, fuel, gust] = test.args,
    n = wind.length,
    lanes = wind[0].length;
  const { beats, commands, branch, path } = flightSheet(test, result, diversion);
  const b = beats.find((v) => age < v.at + v.duration) || beats.at(-1);
  const dt = b ? max(0, age - b.at) : 0,
    phase = b ? clamp(dt / b.duration) : 0;
  const here = b?.j ?? 0,
    complete = phase >= 0.955,
    failed = b?.stop && complete;
  const ground = i >= 5 && test.patch != null;
  const [column, lane] = b ? flightPoint(b, phase) : [-1, start];
  if (i >= 5) {
    // The oblique strip under the altitude lanes is the camera's footprint.
    const passage = clamp((column + 1) / n),
      sun = i === 5 ? 114 + passage * 38 : 145 + passage * 46;
    p.drawImage(art["cinema-orbit"], -7, round(sun - 258), 696, 402);
    p.drawImage(art["cinema-anvils"], -48 + round(drift(t * 0.1) * 12), -44, 714, 295);
    p.drawImage(art["cinema-buttes"], -81, 107, 768, 199);
    p.drawImage(art["cinema-trade"], -56 + round(drift(t * 0.18) * 11), 49, 714, 231);
    const dusk = p.createLinearGradient(0, 25, 0, 230);
    dusk.addColorStop(0, "#1c0f3488");
    dusk.addColorStop(0.48, "#33122d22");
    dusk.addColorStop(1, "#181434ca");
    rect(0, 0, 600, 238, dusk);
    const terrain = art[i === 5 ? "terrain-ground" : "terrain-night"];
    p.drawImage(terrain, 76, 225, 510, 100);
    p.save();
    p.scale(-1, 1);
    p.drawImage(terrain, -76, 225, 510, 100);
    p.drawImage(terrain, -1096, 225, 510, 100);
    p.restore();
    const haze = p.createLinearGradient(0, 225, 0, 289);
    haze.addColorStop(0, "#251831ff");
    haze.addColorStop(0.23, "#291838cb");
    haze.addColorStop(1, "#2a142022");
    rect(0, 225, 600, 67, haze);
    p.drawImage(art["terrain-mist"], -round(22 * drift(t * 0.23, 101)) - 23, 214, 650, 123);
    p.globalAlpha = (i === 5 ? 0.04 : 0.23) + passage * 0.16;
    rect(0, 0, 600, 325, "#100f42");
    p.globalAlpha = 1;
  }
  // Ease the tracking camera into and out of a pan over one column.
  const count = min(n, 10),
    dx = 510 / count,
    span = n - count;
  const ramp = (s) => (s < 0 ? 0 : s < 1 ? s * s * 0.5 : s - 0.5);
  const scroll = ramp(column - 3.5) - ramp(column - 3.5 - span);
  const first = max(0, floor(scroll) - 1),
    limit = min(n, ceil(scroll) + count + 1);
  const X = (j) => 76 + (j - scroll + 0.5) * dx + max(0, -j) ** 2 * (dx * 0.5 - 28);
  const Y = (k) => (i >= 5 ? 75 + (141 * k) / max(1, lanes - 1) : 81 + (197 * k) / max(1, lanes - 1));
  const height = (k) => clamp(Y(k), 45, i >= 5 ? 278 : 296);
  const x = X(column),
    y = height(lane);
  const patch = (j, k) => test.patch?.includes((k + 1) * 9 + j) && values[j][k] > 0;
  const arrow = (x, y, w, color) => windArrow(x, y, w, t + x * 0.03 + y, 0.77, color);
  function bolt(x, y) {
    p.drawImage(art["winds-squall"], round(x) - 16, y - 12, 32, 24);
    stitch(x + 2, y - 8, x - 4, y, gold, 2);
    stitch(x - 4, y, x + 2, y, gold, 2);
    stitch(x + 2, y, x - 4, y + 8, gold, 2);
  }
  function gate(x, y, color, size) {
    for (const side of [-1, 1]) {
      const tip = y + side * size;
      stitch(x - 7, tip + side * 5, x, tip, color, 2);
      stitch(x, tip, x + 7, tip + side * 5, color, 2);
    }
  }
  // The weather belongs to the *entry* lane. Leave space to its right
  // for the gate or reading at the final landing, even on a storm row.
  p.save();
  p.beginPath();
  p.rect(24, 36, 576, 284);
  p.clip();
  for (let k = 0; k < lanes; k++) {
    const yy = Y(k);
    rect(24, yy, 576, 1, "#fff6c335");
    for (let j = first; j < limit; j++) {
      const xx = X(j),
        wx = xx - min(31, dx * 0.46),
        w = wind[j][k];
      if (ground && patch(j, k)) {
        light(xx, yy, 25, "#ffad30", 0.46);
        for (const s of [-1, 1]) {
          rect(xx + s * 13, yy - 7, 1, 14, gold);
          rect(xx + s * 11 - 2, yy - 7 * s, 5, 1, gold);
        }
      }
      const entering = here === j && b?.entry === k && !b.blocked;
      if (w === 9) bolt(wx, yy);
      else if (w) arrow(wx, yy, w, entering ? aqua : white);
      if (i === 2 && values[j] === k) {
        const color = failed && here === j && !b.storm ? hot : aqua;
        const open = lanes <= 5 ? clamp(1 - abs(x - xx) / 36) * clamp(1 - abs(y - yy) / 42) : 0;
        gate(xx, yy, color, lanes > 5 ? 10 : 15 + open * 22);
        light(xx, yy, 25 + open * 16, color, 0.52);
      }
      if (gust?.[j] && k === 0) windArrow(xx, 48, gust[j], t, 0.52, hot);
    }
  }

  // Sample exactly the same curve up to the playhead, including reversals.
  // Only visible columns are tessellated, regardless of flight length.
  function wake(sheet, calm) {
    p.save();
    p.lineJoin = "round";
    p.lineCap = "round";
    p.beginPath();
    let begun = false;
    for (let j = first; j < min(sheet.length, limit); j++) {
      const beat = sheet[j],
        until = calm || j < here ? 1 : phase;
      if (!calm && j > here) break;
      if (!begun) {
        p.moveTo(X(j - 1), height(beat.lane));
        begun = true;
      }
      for (let r = 1; r <= ceil(until * 32); r++) {
        const [col, k] = flightPoint(beat, min(until, r / 32));
        p.lineTo(X(col), height(k));
      }
    }
    if (calm) p.setLineDash([3, 5]);
    p.strokeStyle = ink;
    p.lineWidth = 3.5;
    p.stroke();
    p.strokeStyle = calm ? gold : aqua;
    p.lineWidth = calm ? 1.25 : 1.6;
    p.stroke();
    p.restore();
  }
  if (branch) wake(flightSheet(test, result, false).beats, true);
  if (b) wake(beats, false);
  let force = 0,
    heat = 0,
    pulse = 0;
  if (b) {
    const a = clamp(dt / b.act),
      kick = b.kick ? clamp((dt - b.act - b.air) / (b.duration - b.act - b.air)) : 0;
    if (b.cmd < 0 && !b.blocked) {
      heat = key(a, [
        [0, 0],
        [0.07, 1],
        [0.31, 0.86],
        [0.48, 0.22],
        [0.56, 0],
      ]);
      light(x, y + 12, 38, "#ff7824", heat * 0.75);
    }
    if (b.cmd > 0 && !b.blocked && a < 0.58) {
      for (let r = 0; r < 7; r++) {
        const q = clamp(a * 2.6 - seed(r) * 0.5);
        p.globalAlpha = sin(Math.PI * q) * 0.7;
        rect(x - 18 * q + seed(r + 8) * 9, y - 30 - q * 18, 3 + 4 * q, 2, white);
      }
      p.globalAlpha = 1;
    }
    // Let the hanging camera ring down through later commands. The time
    // window, rather than frame history, also works when seeking backwards.
    function residual(at, strength, span) {
      const elapsed = age - at;
      if (elapsed > 0 && elapsed < 2.6)
        force +=
          strength *
          key(elapsed / span, [
            [0, 0],
            [0.25, 0.63],
            [0.41, 0.72],
            [0.67, 0.34],
            [0.93, -0.13],
            [1.08, -0.155],
            [1.44, 0.018],
            [1.94, 0],
          ]);
    }
    for (let j = here; j >= 0; j--) {
      const beat = beats[j];
      if (j < first && age - beat.at - beat.duration > 2.6) break;
      // The camera lags a change in forward speed, not a vertical push.
      const brake = (beat.into - beat.out) * 5;
      residual(beat.at + beat.act * 0.24, brake, 0.5 + beat.air * 0.3);
      residual(beat.at + beat.act + beat.air, beat.kick * 36, 0.89);
      if (j >= first && (j < here || complete) && !beat.stop) glint(X(j), height(beat.end), 3, aqua);
    }
    if (kick > 0 && kick < 1) {
      for (let r = 0; r < 13; r++) {
        const q = fract(kick + r * 0.47),
          xs = x + seed(r) * 60 - 30,
          ys = y + (q * 70 - 32) * b.kick;
        p.globalAlpha = clamp((1 - kick) * 1.5);
        stitch(xs, ys, xs - 4, ys + b.kick * 18, white, 1);
      }
      p.globalAlpha = 1;
    }
    if (i >= 5 && !b.stop)
      pulse = key(phase, [
        [0, 0],
        [0.84, 0],
        [0.94, 1],
        [1, 0],
      ]);
  }
  p.restore();
  if (failed) light(x, y, 59, "#ff391b", 0.88);
  if (i >= 5 && !failed) {
    const footprint = 250 + clamp(lane, 0, lanes - 1) * 16,
      spot = x + 7;
    p.save();
    p.fillStyle = "#fff1ba30";
    p.beginPath();
    p.moveTo(x, y + 45);
    p.lineTo(spot - 15, footprint);
    p.lineTo(spot + 15, footprint);
    p.fill();
    p.restore();
    light(spot, footprint, 13 + pulse * 21, "#fff4ab", 0.56 + pulse);
    stitch(spot - 10, footprint, spot + 10, footprint, white);
  }
  balloon(t, x, y - 6, i >= 5 ? 0.3 : 0.258, heat, force * 0.008, force, art, pulse);
  if (failed) {
    if (b.storm) bolt(x, y);
    else
      for (const sign of [-1, 1]) {
        stitch(x - 8, y + sign * 8, x + 8, y - sign * 8, ink, 5);
        stitch(x - 7, y + sign * 8 + 1, x + 9, y - sign * 8 + 1, hot, 3);
      }
  }
  const grad = p.createLinearGradient(0, 289, 0, 350);
  grad.addColorStop(0, "#100e1c00");
  grad.addColorStop(0.77, "#100e1cf3");
  grad.addColorStop(1, "#100e1c");
  rect(0, 289, 600, 191, grad);
  if (i === 2) {
    arrow(45, 338, -1, white);
    bolt(145, 338);
    gate(373, 338, aqua, 5);
  }
  show(c);
  for (let k = 0; k < lanes; k++) {
    text(c, 23, Y(k) * 2 + 8, k, gold, 25);
    if (i >= 5)
      for (let j = first; j < limit; j++) {
        const xx = X(j),
          yy = Y(k),
          mark = path[j] === k && (j < here || (j === here && complete)) && !beats[j]?.stop;
        if (xx < 32 || xx > 588) continue;
        // Keep the camera, envelope and instrument readouts legible as they cross.
        const useful = j === (drawFlight.hover ?? here) || (mark && j === here - 1);
        if (!useful) continue;
        c.globalAlpha = clamp(max((abs(xx - x) - 29) / 10, (abs(yy - y) - 42) / 10)) * (b ? 1 : 0.83);
        text(c, xx * 2, yy * 2 + 8, values[j][k], patch(j, k) ? gold : mark ? aqua : white, mark ? 26 : 23);
        c.globalAlpha = 1;
      }
  }
  const spent = b && !b.blocked && dt > 0 ? b.spent : beats[here - 1]?.spent || 0;
  const total = (complete ? b : beats[here - 1])?.total || 0;
  const title = failed
    ? b.reason
    : branch
      ? here < result.flight.worst
        ? "Gust ahead"
        : `Gust at column ${result.flight.worst}`
      : i === 6
        ? "No gust"
        : i === 5
          ? "Survey pass"
          : "Pass the gates";
  const right =
    i === 2
      ? `${spent} pulse${spent === 1 ? "" : "s"} used`
      : `${total} light   ·   ${fuel - spent} fuel left`;
  text(c, 42, 52, title, failed ? hot : branch ? gold : white, 25, "left");
  text(c, 1156, 52, right, white, 25, "right");
  let legend = "Storm: lost if you enter · Gate: checked after wind";
  if (i === 2) {
    text(c, 116, 683, "Wind", white, 22, "left");
    text(c, 332, 683, "Storm: lost if you enter", white, 22, "left");
    text(c, 776, 683, "Gate: checked after wind", aqua, 22, "left");
  } else {
    if (branch) {
      c.save();
      c.setLineDash([6, 8]);
      line(
        c,
        [
          [46, 676],
          [99, 676],
        ],
        gold,
        3,
      );
      c.restore();
      text(c, 115, 683, "No gust", gold, 22, "left");
      line(
        c,
        [
          [224, 676],
          [278, 676],
        ],
        aqua,
        3,
      );
      text(c, 294, 683, "With gust", aqua, 22, "left");
    } else text(c, 45, 683, "Each column: command, wind, then light", white, 22, "left", 515);
    const loss = result?.loss;
    let note = "Light counts where the column ends";
    if (ground)
      note = test.patch.length
        ? `Gold: +3 dark-patch bonus  ·  ${test.patch.length}/7 cells found`
        : "Dark patch not found  ·  no +3 bonus";
    if (loss) note = `Wrong sensor readings  ·  −${loss} light on the map`;
    legend = (branch ? "No gust ╌  With gust ─   " : "") + note;
    text(
      c,
      1156,
      683,
      note,
      loss || (ground && !test.patch.length) ? hot : gold,
      22,
      "right",
      branch ? 690 : 565,
    );
  }
  const label = (n) => (n > 0 ? "+" + n : String(n));
  let caption = "";
  if (!b)
    caption =
      i === 2 ? "Run your code to fly through the blue gates." : "Run your code to fly and collect light.";
  else if (b.blocked) caption = `Column ${here}   ·   ${b.reason}`;
  else {
    const action = ["Burn", "Coast", "Vent"][b.cmd + 1];
    caption = `Column ${here}   ${action}: lane ${b.lane} → ${b.entry}`;
    if (b.storm) caption += "   ·   Storm";
    else if (b.entry >= 0 && b.entry < lanes) caption += `   Wind ${label(b.offset)} → ${b.entry + b.offset}`;
    if (b.kick && dt >= b.act + b.air) caption += `   Gust ${label(b.kick)} → ${b.end}`;
    if (complete && !b.stop && i >= 5) caption += `   +${values[here][b.end]} light`;
    if (i === 2 && values[here] >= 0) caption += `   Gate: lane ${values[here]}`;
  }
  text(c, 600, 766, caption, failed ? hot : white, 31, "center", 1120);
  const cols = min(n, 10),
    from = clamp(here - 5, 0, n - cols),
    gap = 1020 / cols;
  const log = { from, cols, beats, here, legend, caption, failed, x: x / 600, y: y / 480 };
  if (!b) return log;
  text(c, 35, 857, "Column", "#d6c7bd", 26, "left");
  for (let j = from; j < from + cols; j++) {
    const cx = 152 + (j - from + 0.5) * gap,
      hover = drawFlight.hover === j && beats[j],
      active = j === here && b;
    const half = gap * 0.47;
    const accent = hover ? aqua : active ? (failed ? hot : gold) : j < here ? "#83d4cb" : "#bdb2c8";
    c.globalAlpha = beats[j] ? 1 : 0.29;
    c.fillStyle = hover ? "#74ffeb24" : active ? "#ffcf7c1a" : "#f2daff0c";
    c.fillRect(cx - half, 810, 2 * half, 72);
    if (hover || active || j < here)
      line(
        c,
        [
          [cx - half, 882],
          [cx + half, 882],
        ],
        accent,
        active ? 4 : 2,
      );
    text(c, cx, 857, j, accent, 30);
    c.globalAlpha = 1;
  }
  text(c, 600, 936, "Click a column to review", beats[drawFlight.hover] ? aqua : "#c2b7ce", 24);
  return log;
}
