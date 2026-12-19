// The controls are the real editor, dialogs and run buttons,
// moved into the scene, not a second (and inevitably different) code path.
const workshop = (() => {
  const { sin, cos, PI, min, max, abs } = Math,
    { smooth, sat, out, star, glow, ellipse } = lunar;
  const fits = matchMedia("(min-width:970px) and (min-height:580px)");
  let wide = false,
    installed = false,
    oldInfo = "",
    lastResult,
    view,
    items = [],
    drag = null,
    dragged = false,
    travel = null;
  let shot = -100,
    arrival = -100,
    select = -100,
    head = -100,
    beep = -100,
    win = false,
    miss = false,
    index = -1,
    hover = 0;
  let az = 0,
    velocity = 0,
    lift = 0,
    notes = 0,
    attention = 0,
    lastFrame = 0,
    parallax = 0,
    lightUp = -1,
    focusBrief = true,
    acquired = -100;
  const q = (s) => document.querySelector(s);
  const world = () => q("#sky");
  const el = (id, label) => {
    const b = document.createElement("button");
    b.id = id;
    b.textContent = label;
    return b;
  };
  // Mechanical clack on contact, two tuned reeds on release. No timers survive a pause or rerun.
  function tone(f, to, decay = 0.14, level = 0.032, type = "sine") {
    if (!sound || recording || paused) return;
    ctx ??= new AudioContext();
    if (ctx.state === "suspended") ctx.resume();
    const o = ctx.createOscillator(),
      g = ctx.createGain(),
      z = ctx.currentTime;
    o.type = type;
    o.frequency.setValueAtTime(f, z);
    o.frequency.exponentialRampToValueAtTime(to, z + decay * 0.82);
    g.gain.setValueAtTime(0.0001, z);
    g.gain.exponentialRampToValueAtTime(level, z + 0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, z + decay);
    o.connect(g).connect(ctx.destination);
    o.start();
    o.stop(z + decay + 0.02);
  }
  function clear() {
    acquired = -100;
    drawFlight.reset();
    fieldStage.reset();
    q("#probe").textContent = "";
    drag = null;
    dragged = false;
    travel = null;
    shot = arrival = select = head = beep = -100;
    index = -1;
    miss = win = false;
    items = [];
    velocity = az = hover = lift = attention = notes = 0;
    lightUp = -1;
    focusBrief = true;
    lastResult = undefined;
  }
  function fire() {
    if (paused) togglePause();
    shot = t;
    index = -1;
    win = miss = false;
    lightUp = -1;
    arrival = -100;
    tone(175, 60, 0.115, 0.044, "triangle");
  }
  function receive(r) {
    if (r.pass && !stage() && !info.practice && !info.wins.includes(0)) acquired = t;
    win = !!r.pass;
    miss = !win;
    arrival = reduce.matches ? t : t + 0.04;
    focusBrief = false;
    if (miss) tone(280, 168, 0.33, 0.045, "triangle");
    else tone(493.88, 493.88, 0.39, 0.045);
  }
  function choose(i) {
    index = i;
    select = t;
    const m = items[i];
    const pitch = 294 * 2 ** (Math.min(17, Math.log2(1 + Math.abs(Number(m?.display) || 0)) * 2) / 12);
    tone(pitch, m?.hot ? pitch * 0.71 : pitch, 0.158, 0.038, m?.hot ? "triangle" : "sine");
    if (q("#probe")) q("#probe").textContent = m?.detail || "";
    if (paused) paint();
  }
  function point(e) {
    const rect = world().getBoundingClientRect();
    if (!view || !rect.width) return;
    const x = ((e.clientX - rect.left) * view.w) / rect.width - view.left,
      y = ((e.clientY - rect.top) * view.h) / rect.height;
    const near = items
      .map((m, i) => ({ i, d: Math.hypot((m.x - x) * 1.2, m.y + 7 - y) }))
      .sort((a, b) => a.d - b.d)[0];
    if (near?.d < max(32, view.size * 43)) return near.i;
    const u = (x - view.width / 2) / view.size + 480,
      v = (y - view.base) / view.size + 340;
    const dx = u - 480,
      dy = v - 330;
    const along = dx * cos(az - 0.47) + dy * sin(az - 0.47),
      offset = dy * cos(az - 0.47) - dx * sin(az - 0.47);
    if (along > 0 && along < 232 && abs(offset) < 70) return "scope";
    if (Math.hypot(u - 196, v - 297) < 89 || (u > 125 && u < 312 && v > 355 && v < 550)) return "zavier";
    if (Math.hypot(u - 708, v - 424) < 110 || (u > 710 && u < 840 && v > 364 && v < 530)) return "bird";
    if (Math.hypot(u - 517, v - 323) < 156) return "scope";
  }
  function readFlight(target) {
    const probe = q("#probe");
    if (target === "balloon") {
      if (!paused && !reduce.matches) drawFlight.tap = t;
      tone(840, 1270, 0.16, 0.033);
      probe.textContent = "Camera bird";
    } else {
      drawFlight.probe = target;
      probe.textContent = drawFlight.grid.read(target);
      const freq = 320 * 2 ** ((target % 12) / 12);
      tone(freq, freq * 1.09, 0.17);
    }
    paint();
  }
  function projectButton() {
    if (wide && !q("#log").hidden) q("#closeLog").before(q("#project"));
    else q("nav").append(q("#project"));
  }
  function install() {
    installed = true;
    new MutationObserver(projectButton).observe(q("#log"), { attributes: true, attributeFilter: ["hidden"] });
    const b = el("flip", "Brief");
    b.onclick = () => {
      focusBrief = !focusBrief;
      dialogue();
    };
    q("#heading").append(b);
    const row = el("routeLights", "");
    row.title = "Choose a job";
    row.onclick = () => q("#chapters").click();
    q("#chapters").after(row);
    const sensor = el("signal", "");
    sensor.onclick = () => inspect();
    sensor.title = "Inspect this call";
    q("#editor").after(sensor);
    const probe = document.createElement("span");
    probe.id = "probe";
    probe.setAttribute("role", "status");
    q("#view").append(probe);
    const lens = world();
    lens.addEventListener("pointerdown", (e) => {
      dragged = false;
      if (field || flight || busy || e.button || !items.length || point(e) !== "scope") return;
      drag = { id: e.pointerId, x: e.clientX, y: e.clientY };
      lens.setPointerCapture(e.pointerId);
    });
    lens.addEventListener("lostpointercapture", () => (drag = null));
    lens.addEventListener(
      "click",
      (e) => {
        if (field) {
          if (fieldStage.pick(e, tone)) e.stopImmediatePropagation();
          return;
        }
        if (flight) {
          const target = drawFlight.hit(e);
          if (target != null) {
            e.stopImmediatePropagation();
            readFlight(target);
          }
          return;
        }
        if (dragged) {
          dragged = false;
          e.stopImmediatePropagation();
          return;
        }
        const target = point(e);
        if (target == null) return;
        e.stopImmediatePropagation();
        if (typeof target === "number") choose(index === target ? -1 : target);
        if (target === "zavier") {
          head = t;
          beep = t + 0.36;
          tone(445, 665, 0.21);
        }
        if (target === "bird") {
          beep = t;
          tone(1024, 675, 0.166);
          index = -1;
        }
        if (target === "scope") {
          if (busy) return;
          if (paused) togglePause();
          if (lastResult || !q("#error").hidden) replay();
          else choose((index + 1) % items.length);
        }
        paint();
      },
      true,
    );
    lens.addEventListener(
      "pointermove",
      (e) => {
        if (field) {
          lens.style.cursor = fieldStage.hit(e) === -1 ? "zoom-in" : "pointer";
          return;
        }
        if (flight || !view) return;
        const pick = point(e);
        hover = (e.clientX / innerWidth - 0.5) * 2;
        if (
          drag &&
          drag.id === e.pointerId &&
          (dragged || Math.hypot(e.clientX - drag.x, e.clientY - drag.y) > 5)
        ) {
          dragged = true;
          lens.style.cursor = "grabbing";
          const box = lens.getBoundingClientRect(),
            dx = e.clientX - box.left - view.left - view.width / 2,
            dy = Math.min(-18, e.clientY - box.top - view.base);
          const aim = Math.atan2(dy, dx);
          let distance = 10,
            best = 0;
          items.forEach((m, i) => {
            const diff = abs(Math.atan2(m.y - view.base, m.x - view.width / 2) - aim);
            if (diff < distance) {
              best = i;
              distance = diff;
            }
          });
          if (best !== index) choose(best);
        } else lens.style.cursor = pick === "scope" ? "grab" : pick == null ? "zoom-in" : "pointer";
      },
      true,
    );
    lens.addEventListener("pointerleave", () => (hover = 0));
    lens.addEventListener("keydown", (e) => {
      if (field) return fieldStage.key(e, tone);
      if (flight) {
        const g = drawFlight.grid;
        if (!g || e.defaultPrevented) return;
        const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -g.cols, ArrowDown: g.cols }[e.key];
        if (!step) return;
        e.preventDefault();
        const n = g.cols * g.rows;
        readFlight(drawFlight.probe == null ? 0 : (drawFlight.probe + step + n) % n);
        return;
      }
      if (!["ArrowLeft", "ArrowRight"].includes(e.key) || !items.length) return;
      e.preventDefault();
      choose((index + (e.key === "ArrowLeft" ? (index < 0 ? 0 : -1) : 1) + items.length) % items.length);
    });
    q("#replay").addEventListener("click", () => {
      if (field) fieldStage.reset();
      else if (!flight) replay();
    });
    fits.addEventListener("change", layout);
    window.addEventListener("resize", () => {
      if (paused && info) paint();
    });
  }
  function replay() {
    if (paused) togglePause();
    shot = t;
    arrival = t + 0.34;
    lightUp = -1;
    index = -1;
    tone(170, 82, 0.13);
  }
  function layout() {
    const on = fits.matches;
    if (on !== wide) {
      wide = on;
      projectButton();
      document.body.classList.toggle("cabinet", on);
      if (on) {
        q("#bench").append(q("#mission"));
        q("#transport").after(q("#codeBack"));
        q("#brief").after(q("#inspect"));
        q("#signal").append(q("#call"));
      } else {
        q("#desk").prepend(q("#mission"));
        q("#heading").append(q("#codeBack"));
        q("#monitor").append(q("#inspect"));
        q("#inspect").prepend(q("#call"));
      }
    }
    if (info) dialogue();
  }
  function chapter() {
    if (!installed) install();
    clear();
    oldInfo = "";
    document.body.classList.add("workshop");
    layout();
    if (flight || field) {
      q("#inspect").hidden = q("#brief").hidden = false;
      world().width = 1200;
      world().height = 960;
      world().style.cursor = "";
    } else
      world().setAttribute(
        "aria-label",
        "Select a reading with Left and Right. Enter inspects the current call. Click Zavier, the mechanical bird or the telescope to see them react.",
      );
  }
  function dialogue() {
    const reply = (!q("#error").hidden || lastResult) && !dirty;
    const brief = !reply || focusBrief;
    q("#brief").hidden = wide && !brief;
    q("#inspect").hidden = wide && brief;
    q("#flip").hidden = !wide || !reply;
    q("#flip").textContent = brief ? "Result" : "Brief";
    if (wide) {
      q("#mission").classList.toggle("landed", !brief && win);
      q("#mission").classList.toggle("misread", !brief && miss);
    }
  }
  function update(r) {
    const tag = `${lang}/${stage()}/${info.practice}`;
    if (oldInfo !== tag) {
      clear();
      oldInfo = tag;
    }
    lastResult = r;
    if (!busy && !r && q("#error").hidden) win = miss = false;
    if (!busy && dirty && arrival > -10) {
      index = -1;
      arrival = shot = -100;
      win = miss = false;
    }
    if (!busy && arrival < 0) shot = -100;
    const id = `${info.wins}/${stage()}`;
    const route = q("#routeLights");
    if (route.dataset.key !== id) {
      route.dataset.key = id;
      route.setAttribute("aria-label", `${info.wins.length} of 7 jobs complete. Choose a job`);
      route.innerHTML = voice.levels
        .map(
          (o, i) =>
            `<svg viewBox="0 0 24 24" aria-hidden="true" class="${info.wins.includes(i) ? "done" : i === stage() ? "here" : ""}"><path d="M12 1L15.4 8.05L23 9.2L17.5 14.6L18.8 22.2L12 18.6L5.2 22.2L6.5 14.6L1 9.2L8.6 8.05Z"/></svg>`,
        )
        .join("");
    }
    if (!flight && !field) q("#replay").hidden = !(r || !q("#error").hidden);
    dialogue();
  }
  function cues(a) {
    if (lightUp === -1 && a >= 0) {
      lightUp = 0;
      return;
    }
    const beats = win ? [0.136, 0.296, 0.51] : [0.154];
    if (lightUp < 0 || lightUp >= beats.length || a < beats[lightUp]) return;
    const f = win ? [622.25, 739.99, 987.77][lightUp] : 195;
    if (a - beats[lightUp] < 0.14) tone(f, f, win ? 0.56 : 0.19, 0.034);
    lightUp++;
  }
  function celebration(c, origin, goal, a, s) {
    if (a < 0 || a > 1.65) return;
    for (let i = 0; i < 24; i++) {
      const t = sat((a - 0.19 - (i % 5) * 0.029) / (0.58 + 0.031 * (i % 12)));
      if (t <= 0 || t >= 1) continue;
      const angle = i * 2.39996,
        spread = (76 + ((i * 31) % 121)) * s;
      const x = origin[0] + cos(angle) * out(t) * spread,
        y = origin[1] - sin(angle) * out(t) * spread + s * (158 * t * t - 72 * t);
      c.globalAlpha = 1 - t ** 3;
      star(
        c,
        x,
        y,
        (3 + (i % 7)) * s * (1 - t * 0.56),
        ["#ffdc73", "#fffbe9", "#7ffdec"][i % 3],
        angle + 3 * t,
        i % 3 === 0 ? 5 : 4,
      );
    }
    c.globalAlpha = 1;
    if (goal && a > 0.26) {
      const k = smooth((a - 0.26) / 0.97),
        x = origin[0] + (goal[0] - origin[0]) * k - sin(k * PI) * 240 * s,
        y = origin[1] + (goal[1] - origin[1]) * k - sin(k * PI) * 84 * s;
      c.globalAlpha = sat((1.51 - a) * 4);
      glow(c, x, y, 69 * s, "#ffd24b", 0.75);
      star(c, x, y, (11 + 22 * sin(k * PI)) * s, "#ffe59b", k * PI * 2, 5);
      c.globalAlpha = 1;
    }
  }
  function title(c) {
    const time = reduce.matches ? 0 : t;
    c.save();
    lunar.backdrop(c, 1920, 1080, time, [1670, 214, 257], 0, 0);
    c.translate(1400, 593);
    c.scale(1.21, 1.21);
    c.translate(-480, -340);
    lunar.actors(c, time, {
      age: 100,
      fire: 100,
      tap: 100,
      beep: 100,
      select: 100,
      look: -0.3,
      aim: -0.13,
      motion: !reduce.matches,
      wins: [],
      level: 0,
      lift: 0,
    });
    c.restore();
  }
  function draw(r) {
    const canvas = world(),
      c = canvas.getContext("2d"),
      magnified = !!q("#magnified");
    const w = canvas.clientWidth,
      h = canvas.clientHeight;
    if (!(w && h)) return;
    const ratio = min(2, Math.max(devicePixelRatio, 1.22), 2560 / w);
    if (canvas.width !== max(1, round(w * ratio)) || canvas.height !== max(1, round(h * ratio))) {
      canvas.width = max(1, round(w * ratio));
      canvas.height = max(1, round(h * ratio));
    }
    c.setTransform(canvas.width / w, 0, 0, canvas.height / h, 0, 0);
    const large = wide && !magnified,
      centered = external || !large;
    const end = centered ? w : q("#desk").offsetLeft;
    const targetWidth = min(end, (centered ? 1.45 : 1.25) * h);
    if (!travel || travel.w !== w || travel.h !== h || reduce.matches || paused)
      travel = { w, h, width: targetWidth, mid: end / 2 };
    const dt = min(0.066, max(0, t - lastFrame));
    lastFrame = t;
    travel.width += (targetWidth - travel.width) * (1 - exp(-dt * 13));
    travel.mid += (end / 2 - travel.mid) * (1 - exp(-dt * 13));
    const width = travel.width,
      left = travel.mid - width / 2;
    const top = large ? max(63, h * 0.109) : h * 0.079;
    const bottom = large ? q("#mission").offsetTop : h;
    const base = top + (bottom - top) * 0.568,
      size = min(width / 902, (bottom - top) / 785),
      height = (base - 168 * size - top) * 0.92;
    view = { w, h, width, left, base, size };
    const motion = !reduce.matches;
    const time = motion ? t : 0,
      job = r?.level ?? stage(),
      test = r?.problem ?? tests(stage())[selected];
    const age = t - arrival,
      actual = arrival > -10,
      elapsed = t - shot;
    const p = {
      motion,
      win,
      miss,
      pending: busy && shot > 0,
      fire: motion ? elapsed : 10,
      time,
      age: motion ? age : 10,
      index,
      level: stage(),
      wins: info.wins,
      select: motion ? t - select : 10,
      tap: motion ? t - head : 10,
      beep: motion ? t - beep : 10,
    };
    if (actual) cues(age);
    p.writing = motion && !busy && modified.size > 0;
    notes += (Number(p.writing) - notes) * (1 - exp(-dt * 13));
    p.notes = notes;
    if (acquired > 0 && motion)
      p.stone = lunar.pose(t - acquired, [
        [0, 0],
        [0.37, 0],
        [0.76, 1],
        [0.85, 0.89],
        [0.99, 1],
      ]);
    parallax += ((motion ? hover : 0) - parallax) * (1 - exp(-dt * 4));
    lunar.backdrop(
      c,
      w,
      h,
      time,
      [max(0, left) + width * 0.096, h * 0.388, min(0.155 * h, 0.15 * width)],
      stage(),
      parallax * 8,
    );
    c.save();
    c.translate(left, 0);
    items = sight(c, width, top, height, test, job, dirty || p.pending ? null : r, p);
    const m = items[index];
    const scanning = elapsed < 0.81 ? sin(PI * sat(elapsed / 0.81)) ** 2 : 0;
    const target = m
      ? Math.atan2(m.y - base + 10 * size, m.x - width / 2) + 0.47
      : scanning
        ? -0.36 * scanning
        : win
          ? -0.115
          : 0.035;
    if (motion) {
      const steps = max(1, Math.ceil(dt / 0.012));
      for (let i = 0; i < steps; i++) {
        velocity += (((target - az) * 143 - velocity * 18) * dt) / steps;
        az += (velocity * dt) / steps;
      }
    } else az = target;
    p.aim = az;
    p.look = m ? (m.x / width) * 2 - 1 : parallax;
    const contact = reduce.matches || paused || p.select > 0.27;
    p.display = m
      ? contact
        ? m.display
        : null
      : actual && job === 0 && Number.isInteger(r?.answer) && age > 0.7 && age < 3.6
        ? r.answer
        : null;
    const tracking = Number(!!m || p.pending);
    attention = motion && !paused ? attention + (tracking - attention) * (1 - exp(-dt * 13)) : tracking;
    p.attention = attention;
    const unfold = Number(p.display != null);
    lift = motion && !paused ? lift + (unfold - lift) * (1 - exp(-dt * 17)) : unfold;
    p.lift = lift;
    if (m) {
      p.miss = false;
      p.win = false;
      p.age = 100;
      p.fire = 100;
    }
    if (!motion || paused) {
      p.aim = az = target;
      velocity = 0;
    }
    c.save();
    c.translate(width / 2, base);
    c.scale(size, size);
    c.translate(-480, -340);
    const [cx, cy] = lunar.actors(c, time, p);
    c.restore();
    const lens = [width / 2 + (cx - 480) * size, base + (cy - 340) * size];
    const shown =
      m ??
      (motion && elapsed > 0.18 && elapsed < 0.78
        ? items[Math.floor((items.length * (elapsed - 0.18)) / 0.6)]
        : null);
    if (shown) {
      const k = m && motion && !paused ? out((t - select) / 0.32) : 1,
        x = shown.x,
        y = shown.y;
      const col = shown.color;
      c.save();
      c.globalAlpha = 0.76;
      c.setLineDash([4, 6]);
      c.lineWidth = 1.8;
      c.strokeStyle = col;
      c.beginPath();
      c.moveTo(...lens);
      c.lineTo(lens[0] + (x - lens[0]) * k, lens[1] + (y - lens[1]) * k);
      c.stroke();
      c.restore();
      glow(c, ...lens, 36 * size, col, 0.78);
    }
    if (m && motion && !paused && p.select < 0.45) {
      const k = smooth((p.select - 0.1) / 0.29),
        ex = width / 2 + 305 * size,
        ey = base + 90 * size;
      const x = lens[0] + (ex - lens[0]) * k,
        y = lens[1] + (ey - lens[1]) * k - sin(k * PI) * 65 * size;
      glow(c, x, y, 30 * size, m.color, 0.89);
      star(c, x, y, 13 * size, m.color, k * PI);
    }
    if (motion && win && age < 1.65) {
      const dest =
        large && !info.practice ? q("#routeLights").children[stage()]?.getBoundingClientRect() : null;
      celebration(
        c,
        lens,
        dest ? [dest.x + dest.width / 2 - left, dest.y + dest.height / 2] : null,
        age,
        size,
      );
    }
    c.restore();
  }
  const { exp, round } = Math;
  // On a wide desk the instruments occupy just the left-hand field. The
  // uninterrupted landscape passes under them, the mission paper and editor.
  function flightSky(r) {
    const broad = wide && !q("#magnified");
    if (arrival > -10) cues(t - arrival);
    if (!broad) return false;
    const canvas = q("#weather"),
      w = canvas.clientWidth,
      h = canvas.clientHeight;
    if (!w || !h) return false;
    const d = min(2, max(1, devicePixelRatio), 2240 / w);
    if (canvas.width !== round(w * d) || canvas.height !== round(h * d)) {
      canvas.width = round(w * d);
      canvas.height = round(h * d);
    }
    const c = canvas.getContext("2d");
    c.setTransform(canvas.width / w, 0, 0, canvas.height / h, 0, 0);
    const s = world(),
      job = r?.level ?? stage();
    const progress = r?.flight
      ? smooth((t - epoch) / max(1, r.flight.commands?.length || r.problem.args[1]?.length || 1))
      : 0;
    const focusX = s.offsetLeft + s.clientWidth / 2;
    if (field) {
      c.fillStyle = "#10182a";
      c.fillRect(0, 0, w, h);
      fieldStage.theatre().sky(c, reduce.matches ? 0 : t, art, w, h, job, focusX);
    } else paperSky(c, art, w, h, reduce.matches ? 0 : t, job, false, focusX, progress);
    if (win && !reduce.matches && t - arrival < 1.65) {
      const dest = q("#routeLights").children[stage()]?.getBoundingClientRect();
      celebration(
        c,
        [s.offsetLeft + s.clientWidth * 0.42, s.offsetTop + s.clientHeight * 0.33],
        !info.practice && dest?.width ? [dest.x + dest.width / 2, dest.y + dest.height / 2] : null,
        t - arrival,
        s.clientWidth / 940,
      );
    }
    return true;
  }
  return { chapter, draw, title, fire, receive, update, flightSky };
})();
