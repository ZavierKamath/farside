// Keep the print, program, clock, and deliveries together when changing chapters.
const practice = new URLSearchParams(location.hash.slice(1)).has('seed');
const saveKey = 'far-side.expedition.1';
let saved = {};
if (!practice)
  try {
    saved = JSON.parse(localStorage.getItem(saveKey)) || {};
  } catch {}
const games = saved.games || [],
  simulations = [];
let level = saved.level === 1 ? 1 : 0,
  g,
  paused = false,
  speed = 1;
let muted = saved.muted !== false;
const starter = [
  'function pick(sites) {\n  return sites[0];\n}',
  'function pick(vents) {\n  return vents[0];\n}',
];
const goals = [3, 9];
const places = [
  [
    [1230, 998, 'rock'],
    [866, 866, 'ice'],
    [1537, 1157, 'ice'],
    [937, 1210, 'ice'],
    [572, 1132, 'rock'],
    [1440, 851, 'rock'],
  ],
  [
    [1090, 1020],
    [761, 842],
    [1406, 864],
    [1513, 1204],
    [661, 1213],
    [1104, 1270],
  ],
];
const distance = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
function fresh(program = starter[level], draft = program) {
  return {
    program,
    draft,
    previous: starter[level],
    time: 0,
    loads: [],
    best: 0,
    won: null,
    ack: false,
    turn: 0,
    flights: 0,
    launch: null,
    sites: places[level].map(([x, y, kind], id) => ({ x, y, kind: kind || 'vent', id, ready: -1 })),
    fleet: (level
      ? [
          [403, 726],
          [498, 915],
          [384, 1107],
        ]
      : [[445, 982]]
    ).map(([x, y], id) => ({
      id,
      x,
      y,
      home: { x, y },
      phase: 'idle',
      target: null,
      retry: 0,
      face: 1,
      started: 0,
    })),
    last: [],
    notice: '',
    until: 0,
  };
}
function save() {
  if (practice) return;
  try {
    localStorage.setItem(saveKey, JSON.stringify({ games, level, muted }));
  } catch {}
}

// Each program has its own worker. A candidate must answer before replacing the
// current program. Never transfer a live game object to player code.
const bridge = `
const send=self.postMessage.bind(self);
self.onmessage=({data:rows})=>{
  try {
    const used=new Set();
    send({answers:rows.map(row=>{
      const points=row.map(({id,data})=>('claimed' in data ? {...data,claimed:data.claimed||used.has(id)} : data));
      const ids=new Map(points.map((p,index)=>[p,row[index].id]));
      const answer=pick(points);
      if(answer==null)return null;
      if(!ids.has(answer))throw Error('Return an item from the list, or nothing to wait.');
      const id=ids.get(answer);used.add(id);return id;
    })});
  }catch(e){send({error:String(e).slice(0,150)})}
};`;
// A visited base owns its worker and simulation, even when another chapter is
// on screen. Only the foreground simulation emits particles, sound and UI.
function createSimulation(level, g, visible) {
  let active = null,
    trial = null;
  function terminate(job) {
    if (job) {
      clearTimeout(job.timer);
      job.worker.terminate();
    }
  }
  function rejected(job, reason) {
    if (job !== trial && job !== active) return;
    terminate(job);
    if (job === trial) trial = null;
    else active = null;
    if (!active && !trial) {
      const fallback = g.previous === g.program ? starter[level] : g.previous;
      g.previous = starter[level];
      g.program = fallback;
      if (job.code !== starter[level]) install(fallback, false);
    }
    g.error = reason.replace(/^Uncaught /, '').replace(/\.?$/, '.') + ' Last working code kept.';
    if (visible()) report(g.error, true);
  }
  function choices(v) {
    const open = g.sites.filter((s) => s.ready <= g.time);
    if (level) open.sort((a, b) => (a.order || 0) - (b.order || 0));
    else {
      // Rotate deposits so the test is about material rather than a fixed index.
      const rocks = open.filter((p) => p.kind === 'rock'),
        ice = open.filter((p) => p.kind === 'ice');
      const rotate = (a) => a.slice(g.turn % a.length).concat(a.slice(0, g.turn % a.length));
      const [first, ...rest] = rotate(rocks);
      open.splice(0, open.length, first, ...rotate(ice));
      open.splice(1 + (g.turn % 3), 0, ...rest);
    }
    return open.map((s) => {
      const d = Math.round(distance(v, s) / 10);
      const claimed = g.fleet.some((o) => o !== v && o.target === s.id);
      return { id: s.id, data: level ? { distance: d, claimed } : { distance: d, kind: s.kind } };
    });
  }
  function ask(job) {
    if (!job || job.busy) return;
    const idle = g.fleet.filter((v) => v.phase === 'idle' && v.retry <= g.time);
    if (!idle.length && job !== trial) return;
    // A test call can check an edit mid-flight without re-routing a loaded machine.
    job.idle = idle;
    job.rows = (idle.length ? idle : [g.fleet[0]]).map(choices);
    job.busy = true;
    job.timer = setTimeout(() => rejected(job, 'Program took too long. Check your loop.'), 1200);
    job.worker.postMessage(job.rows);
  }
  function install(code, manual) {
    terminate(trial);
    const url = URL.createObjectURL(
      new Blob([`'use strict';\n`, code, '\n', bridge], { type: 'text/javascript' }),
    );
    const job = (trial = { worker: new Worker(url), busy: false, code });
    URL.revokeObjectURL(url);
    job.worker.onerror = (e) => {
      e.preventDefault();
      rejected(job, e.message || 'Check the syntax of pick().');
    };
    job.worker.onmessage = ({ data }) => {
      if ((job !== active && job !== trial) || !job.busy) return;
      clearTimeout(job.timer);
      job.busy = false;
      const answers = data?.answers;
      if (
        !Array.isArray(answers) ||
        answers.length !== job.rows.length ||
        answers.some((a, i) => a !== null && !job.rows[i].some((p) => p.id === a))
      ) {
        rejected(job, String(data?.error || 'Invalid response.'));
        return;
      }
      const accepted = job === trial;
      if (accepted) {
        terminate(active);
        active = trial;
        trial = null;
        if (code !== g.program) g.previous = g.program;
        g.program = code;
        if (manual && visible()) {
          tone(490, 0.13, 740);
          report('');
          announce(job.idle.length ? 'New code running.' : 'New code ready for the next trip.', 2);
          for (const v of g.fleet) v.retry = 0;
          if (paused) togglePause();
        }
      }
      if (job.idle.length) {
        const reserved = new Set();
        job.idle.forEach((v, i) => {
          if (v.phase !== 'idle') return;
          const rows = job.rows[i],
            id = answers[i];
          if (level) for (const row of rows) row.data.claimed ||= reserved.has(row.id);
          g.last[v.id] = { rows, id };
          if (id === null) {
            v.retry = g.time + 0.55;
            return;
          }
          reserved.add(id);
          v.phase = 'out';
          v.target = id;
          v.reservedAt = g.time;
          v.started = g.time;
        });
        if (visible()) showCall();
      }
      if (accepted) {
        if (visible()) {
          briefing();
          refresh();
        }
        save();
      }
    };
    ask(job);
  }
  function announce(text, seconds) {
    g.notice = text;
    g.until = g.time + seconds;
  }
  function deliver(v) {
    const text = voice[level],
      time = g.time;
    v.phase = 'idle';
    v.retry = time + 0.32;
    v.started = time;
    v.face = 1;
    if (v.cargo !== 'rock') {
      g.loads.push(time);
      if (visible()) {
        burst(v.x, v.y, 19, '#96fbea');
        tone(650, 0.32, 980);
      }
      announce(text.improved, 2.25);
      g.best = Math.max(g.best, g.loads.length);
      if (g.loads.length >= goals[level]) {
        if (!level) {
          g.flights++;
          g.launch = time;
          if (visible()) rumble();
        }
        if (g.won === null) {
          g.won = time;
          if (visible()) for (const [i, hz] of [392, 494, 587, 784, 988].entries()) tone(hz, 1.2, hz, i * 0.18);
        }
      }
    } else {
      if (visible()) {
        burst(v.x, v.y, 10, '#c09b84');
        tone(180, 0.24, 105);
      }
      announce(text.stuck, 2.8);
    }
    v.cargo = null;
    save();
  }
  function advance(dt) {
    // Only the simulation clock waits for real decisions, never the renderer or UI.
    if (active?.busy || trial?.idle.length) return;
    g.time += dt;
    if (level) while (g.loads.length && g.time - g.loads[0] > 30) g.loads.shift();
    if (!level && g.launch != null) {
      if (g.time - g.launch < 5) return;
      g.launch = null;
      g.loads = [];
    }
    for (const v of g.fleet) {
      if (v.phase === 'idle') continue;
      const site = g.sites[v.target];
      if (v.phase === 'dig') {
        if (g.time - v.started < (level ? 3.15 : 1.6)) continue;
        v.phase = 'home';
        v.started = g.time;
        v.cargo = site.kind;
        v.target = null;
        site.ready = g.time + (level ? 5.4 : 3.5);
        g.turn++;
        // Move spent vents to the back of the queue. Keep stable site IDs.
        if (level) site.order = g.turn;
        for (const o of g.fleet)
          if (o.target === site.id) {
            o.phase = 'idle';
            o.target = null;
            o.retry = 0;
          }
        if (visible()) {
          burst(v.x, v.y, 18, v.cargo === 'rock' ? '#cab8a4' : '#c2fcff');
          tone(390, 0.12, 610);
        }
        continue;
      }
      const back = v.phase === 'home';
      const p = back ? v.home : destination(v, site);
      const d = distance(v, p),
        rate = level ? 371 : 242;
      if (d > rate * dt) {
        v.face = p.x >= v.x ? 1 : -1;
        v.x += ((p.x - v.x) * rate * dt) / d;
        v.y += ((p.y - v.y) * rate * dt) / d;
        if (visible()) trail(v);
        continue;
      }
      v.x = p.x;
      v.y = p.y;
      if (back) {
        deliver(v);
        continue;
      }
      if (p.wait) {
        v.phase = 'wait';
        continue;
      }
      v.phase = 'dig';
      v.started = g.time;
      if (visible()) tone(290, 0.12, 185);
    }
    if (!trial && g.fleet.some((v) => v.phase === 'idle' && v.retry <= g.time)) ask(active);
  }
  function destination(v, s) {
    if (!level) return { x: s.x - 96, y: s.y };
    // One sampling berth, two holding positions. The first reservation gets
    // the berth even when another craft is physically closer.
    const queue = g.fleet
      .filter((o) => o.target === s.id)
      .sort((a, b) => a.reservedAt - b.reservedAt || a.id - b.id);
    const i = queue.indexOf(v);
    return { x: s.x - [5, 168, 173][i], y: s.y - [103, 182, 40][i], wait: i > 0 };
  }
  install(g.program, false);
  return {
    advance,
    install,
    get checking() {
      return !!trial;
    },
    stop() {
      terminate(active);
      terminate(trial);
      active = trial = null;
    },
  };
}
function advance(dt) {
  for (const sim of simulations) sim?.advance(dt);
}
