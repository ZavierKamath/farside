const source = $('#source'),
  dialog = $('dialog'),
  contents = $('#contents');
const icon = (id) => `<svg aria-hidden="true"><use href="#${id}"/></svg>`;
const inline = (text) => text.replace(/`([^`]+)`/g, '<code>$1</code>');
const label = (button, id, text) => {
  button.innerHTML = icon(id);
  button.title = text;
  button.setAttribute('aria-label', text);
};
let audio;
function unlock() {
  if (muted) return;
  try {
    audio ??= new AudioContext();
    audio.resume();
  } catch {}
}
function tone(hz, duration, end, delay = 0) {
  if (muted || audio?.state !== 'running') return;
  const t = audio.currentTime + delay,
    osc = audio.createOscillator(),
    vol = audio.createGain();
  osc.frequency.value = hz;
  osc.frequency.exponentialRampToValueAtTime(end, t + duration);
  vol.gain.setValueAtTime(0.072, t);
  vol.gain.exponentialRampToValueAtTime(0.0001, t + duration);
  osc.connect(vol).connect(audio.destination);
  osc.start(t);
  osc.stop(t + duration);
}
function rumble() {
  if (muted || audio?.state !== 'running') return;
  const buf = audio.createBuffer(1, audio.sampleRate * 3, audio.sampleRate),
    data = buf.getChannelData(0);
  for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  const sound = audio.createBufferSource(),
    filter = audio.createBiquadFilter(),
    vol = audio.createGain();
  sound.buffer = buf;
  filter.frequency.value = 410;
  vol.gain.setValueAtTime(0.03, audio.currentTime);
  vol.gain.linearRampToValueAtTime(0.49, audio.currentTime + 0.77);
  vol.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 3);
  sound.connect(filter).connect(vol).connect(audio.destination);
  sound.start();
}
function audioIcon() {
  label($('#sound'), muted ? 'off' : 'on', muted ? 'Enable sound' : 'Mute sound');
}
function mute() {
  muted = !muted;
  unlock();
  audioIcon();
  tone(520, 0.19, 710);
  save();
}
$('#sound').onclick = mute;
addEventListener('pointerdown', unlock);
addEventListener('keydown', unlock);
$('#full').hidden = !document.fullscreenEnabled;
$('#full').onclick = () =>
  document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
function fullIcon() {
  label(
    $('#full'),
    document.fullscreenElement ? 'shrink' : 'expand',
    document.fullscreenElement ? 'Exit full screen' : 'Full screen',
  );
}
document.addEventListener('fullscreenchange', fullIcon);

// Paint syntax under a native textarea, keeping selection, IME and undo native.
function highlight() {
  const value = source.value;
  const pattern =
    /\/\/[^\n]*|\/\*[\s\S]*?(?:\*\/|$)|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`|\b(?:function|const|let|var|return|if|else|for|of|in|while|break|continue|switch|case|new|throw)\b|=>|\b(?:false|true|null|undefined|\d+(?:\.\d+)?)\b|[a-zA-Z_$][\w$]*(?=\s*\()|\b(?:sites|vents|kind|claimed|distance)\b/g;
  const frag = document.createDocumentFragment();
  let pos = 0;
  for (const { 0: word, index } of value.matchAll(pattern)) {
    frag.append(value.slice(pos, index));
    const span = document.createElement('span');
    span.className = word.startsWith('/')
      ? 'comment'
      : /^["'`]/.test(word)
        ? 'lit'
        : /^(function|const|let|var|return|if|else|for|of|in|while|break|continue|switch|case|new|throw|=>)$/.test(
              word,
            )
          ? 'kw'
          : /^(\d|true|false|null|undefined)/.test(word)
            ? 'num'
            : /^(sites|vents|kind|claimed|distance)$/.test(word)
              ? 'arg'
              : 'fn';
    span.textContent = word;
    frag.append(span);
    pos = index + word.length;
  }
  frag.append(value.slice(pos) + '\n');
  $('#tokens').replaceChildren(frag);
  $('#numbers').textContent = value
    .split('\n')
    .map((_, i) => i + 1)
    .join('\n');
  syncScroll();
}
function syncScroll() {
  $('#numbers').scrollTop = $('#tokens').scrollTop = source.scrollTop;
  $('#tokens').scrollLeft = source.scrollLeft;
}
function report(text, bad = false) {
  g.error = bad ? text : '';
  $('#error').hidden = !bad;
  $('#error').textContent = text;
  status();
}
function status() {
  const dirty = source.value !== g.program,
    bad = !$('#error').hidden;
  const cls = bad ? 'bad' : dirty ? 'dirty' : '';
  if ($('#state').className !== cls) $('#state').className = cls;
  updateText(
    '#state',
    bad
      ? 'Error'
      : simulations[level]?.checking
        ? 'Checking'
        : dirty
          ? 'Edited'
          : paused
            ? 'Paused'
            : 'Running',
  );
}
function edit() {
  g.draft = source.value;
  highlight();
  report('');
  save();
}
function insert(text) {
  if (!document.execCommand('insertText', false, text)) {
    source.setRangeText(text, source.selectionStart, source.selectionEnd, 'end');
    edit();
  }
}
function replaceCode(value) {
  dialog.close();
  source.focus();
  source.select();
  insert(value);
  source.setSelectionRange(0, 0);
  source.scrollTop = source.scrollLeft = 0;
  syncScroll();
}
function run() {
  report('');
  simulations[level].install(source.value, true);
  status();
}
source.oninput = edit;
source.onscroll = syncScroll;
source.onkeydown = (e) => {
  if (e.key === 'Tab' && !e.shiftKey && !e.ctrlKey && !e.metaKey) {
    e.preventDefault();
    insert('  ');
  }
  if (e.key === 'Enter' && !e.ctrlKey && !e.metaKey) {
    e.preventDefault();
    const line = source.value.slice(0, source.selectionStart).split('\n').pop();
    insert('\n' + line.match(/^\s*/)[0] + (line.trimEnd().endsWith('{') ? '  ' : ''));
  }
};
$('#run').onclick = run;
if (/Mac|iPhone|iPad/.test(navigator.platform)) $('kbd').textContent = '⌘ ↵';
$('#undoCode').onclick = () => replaceCode(starter[level]);
function briefing() {
  const v = voice[level];
  const text = g.program === starter[level] ? v.brief : v.guide[level ? 3 : 2];
  $('#brief').innerHTML = inline(text);
}
function showCall() {
  const last = g.last.filter(Boolean);
  let s = level ? 'pick(vents)' : 'pick(sites)';
  if (last.length) {
    if (level) s += ` → ${new Set(last.map((c) => c.id).filter((id) => id !== null)).size} / 3 vents`;
    else s += ' → ' + (last[0].id === null ? 'wait' : g.sites[last[0].id].kind);
  }
  $('#trace span').textContent = s;
}
function modal(title, body) {
  $('#heading').textContent = title;
  contents.innerHTML = body;
  dialog.showModal();
  dialog.scrollTop = 0;
}
$('#close').onclick = () => dialog.close();
dialog.onclick = (e) => {
  if (e.target === dialog) {
    const r = dialog.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
  }
};
function chapters() {
  const flights = games[0]?.flights || 0;
  const stats = [
    flights ? `${flights} ${flights === 1 ? 'flight' : 'flights'}` : '',
    games[1]?.best ? `Best: ${games[1].best} in 30 s` : '',
  ];
  modal(
    'Chapters',
    voice
      .map(
        (v, i) =>
          `<button class="chapter" data-id="${i}"><img alt="" src="${art[i ? 'saturn' : 'moon'].src}"><span>0${i + 1} · ${v.title}<small>${v.place}</small><small>${stats[i]}</small></span>${games[i]?.won != null ? icon('tick') : level === i ? icon('signal') : ''}</button>`,
      )
      .join(''),
  );
  for (const btn of contents.querySelectorAll('button'))
    btn.onclick = () => {
      dialog.close();
      const i = +btn.dataset.id;
      if (i !== level) openChapter(i);
    };
}
$('#chapters').onclick = chapters;
$('#guide').onclick = () => {
  modal(
    'Field guide · ' + voice[level].title,
    voice[level].guide.map((p) => `<p>${inline(p)}</p>`).join('') +
      '<div class="option"><button class="primary">View example</button><button id="keys">Keyboard shortcuts</button></div>',
  );
  contents.querySelector('button').onclick = example;
  $('#keys').onclick = () =>
    modal(
      'Keyboard shortcuts',
      '<p><code>Ctrl / Cmd + Enter</code> &nbsp; Run code</p><p><code>Esc</code> &nbsp; Exit the editor or close a panel</p><p><code>Space / P</code> &nbsp; Pause or resume</p><p><code>M</code> &nbsp; Sound</p><p><code>?</code> &nbsp; Field guide</p>',
    );
};
function example() {
  modal(
    'Example program',
    '<pre></pre><div class="option"><button class="primary">Load into editor</button><button id="cancel">Cancel</button></div>',
  );
  contents.querySelector('pre').textContent = voice[level].example;
  contents.querySelector('button').onclick = () => replaceCode(voice[level].example);
  $('#cancel').onclick = () => dialog.close();
}
$('#hint').onclick = () => {
  modal(
    'Hint · ' + voice[level].title,
    `<p>${inline(voice[level].hint)}</p><div class="option"><button class="primary">View example</button><button id="back">Back to code</button></div>`,
  );
  contents.querySelector('button').onclick = example;
  $('#back').onclick = () => {
    dialog.close();
    source.focus();
  };
};
$('#trace').onclick = () => {
  const calls = g.last
    .map((call, i) =>
      !call
        ? ''
        : `<div class="label">${level ? 'Probe ' + (i + 1) : 'Rover'} · ${call.id === null ? 'Wait' : (level ? 'vents' : 'sites') + '[' + call.rows.findIndex((r) => r.id === call.id) + ']'}</div>
    <table><thead><tr><th>Index</th><th>${level ? 'claimed' : 'kind'}</th><th>distance</th></tr></thead><tbody>${call.rows.map(({ id, data }, n) => `<tr class="${id === call.id ? 'chosen' : ''}"><td>${n}</td><td>${data.kind ?? data.claimed}</td><td>${data.distance}</td></tr>`).join('')}</tbody></table>`,
    )
    .join('');
  modal('Last decisions', calls || '<p>Waiting for the first call to <code>pick</code>.</p>');
};
function togglePause() {
  paused = !paused;
  playIcon();
  refresh();
}
function playIcon() {
  label($('#playback'), paused ? 'play' : 'pause', paused ? 'Resume' : 'Pause');
  status();
}
$('#playback').onclick = togglePause;
$('#speed').onclick = () => {
  speed = speed === 4 ? 1 : speed * 2;
  $('#speed').textContent = speed + '×';
};
$('#reset').onclick = () => {
  modal(
    'Restart chapter?',
    `<p>Reset deliveries and time for ${voice[level].title}. Your code stays in the editor.</p><div class="option"><button class="primary">Restart</button><button id="cancel">Cancel</button></div>`,
  );
  contents.querySelector('button').onclick = () => {
    dialog.close();
    openChapter(level, true);
  };
  $('#cancel').onclick = () => dialog.close();
};
$('#next').onclick = () => {
  if (level) {
    g.ack = true;
    refresh();
    save();
  } else openChapter(1);
};
addEventListener('keydown', (e) => {
  if (dialog.open) return;
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
    e.preventDefault();
    run();
    return;
  }
  if (e.target === source) {
    if (e.key === 'Escape') source.blur();
    return;
  }
  if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) return;
  if (e.key === '?') $('#guide').click();
  if (e.code === 'KeyM') mute();
  if (e.code === 'KeyP' || e.code === 'Escape' || (e.code === 'Space' && !e.target.closest('button'))) {
    e.preventDefault();
    togglePause();
  }
  if (e.code === 'KeyQ' && paused && history.length > 1) history.back();
});
function updateText(selector, value) {
  const el = $(selector);
  if (el.textContent !== value) el.textContent = value;
}
function message() {
  if (paused) return 'Paused';
  if (!level && g.launch != null) return `${voice[0].successTitle} · Flight ${g.flights}`;
  if (level && g.ack) return `Best: ${g.best} samples in 30 seconds`;
  if (g.time < g.until) return g.notice;
  if (g.fleet.every((v) => v.phase === 'idle')) return 'Waiting for a target';
  if (level) {
    if (g.fleet.some((v) => v.phase === 'wait')) return voice[1].stuck;
    const n = g.fleet.filter((v) => v.phase === 'dig').length;
    if (g.won !== null) return `Best: ${g.best} samples in 30 seconds`;
    return n ? `${n} of 3 probes sampling` : 'Probes in flight';
  }
  const v = g.fleet[0],
    kind = v.cargo || g.sites[v.target]?.kind;
  return {
    out: `Rover heading to ${kind}`,
    dig: `Rover digging ${kind}`,
    home: `Rover returning with ${kind}`,
  }[v.phase];
}
function refresh() {
  const n = g.loads.length,
    won = g.won !== null && !g.ack && (level || g.time - g.won > 2.7);
  if ($('#mission').hidden !== !!won) {
    $('#mission').hidden = !!won;
    $('#finish').hidden = !won;
  }
  updateText('#message', message());
  updateText('#amount b', String(n));
  const meter = $('#meter');
  const progress = Math.min(goals[level], n);
  if (+meter.getAttribute('aria-valuenow') !== progress) meter.setAttribute('aria-valuenow', progress);
  for (let i = 0; i < meter.children.length; i++) {
    const cls = i < n ? (level && g.time - g.loads[i] > 26 ? 'filled expiring' : 'filled') : '';
    if (meter.children[i].className !== cls) meter.children[i].className = cls;
  }
  const seconds = Math.floor(g.time);
  updateText('time', [Math.floor(seconds / 60), seconds % 60].map((x) => String(x).padStart(2, '0')).join(':'));
  status();
}
function openChapter(i, restart = false) {
  level = i;
  if (restart) {
    simulations[i].stop();
    simulations[i] = null;
    games[i] = fresh(g.program, g.draft);
  }
  g = games[i] ??= fresh();
  tracks = [];
  dust = [];
  lastPuff = -1;
  paused = false;
  const v = voice[i];
  document.title = `Far Side · ${v.title}`;
  $('#chapter').textContent = 'Chapter 0' + (i + 1);
  $('h1').textContent = v.title;
  $('#place span').textContent = v.place;
  $('#goal').textContent = v.goal;
  briefing();
  $('#amount span').textContent = ' / ' + goals[i];
  $('#meter').setAttribute('aria-valuemax', goals[i]);
  $('#meter').setAttribute('aria-valuenow', '0');
  $('#meter').innerHTML = '<i></i>'.repeat(goals[i]);
  $('#successTitle').textContent = v.successTitle;
  $('#success').textContent = v.success;
  $('#next span').textContent = i ? 'Keep sampling' : 'Continue to Enceladus';
  $('#filebar strong').textContent = i ? 'probes.js' : 'rover.js';
  $('#inspect').hidden = true;
  source.value = g.draft;
  highlight();
  showCall();
  report(g.error || '', !!g.error);
  playIcon();
  refresh();
  fit();
  games.forEach((game, index) => {
    if (game) simulations[index] ??= createSimulation(index, game, () => g === game);
  });
  $('#desk').scrollTop = 0;
  window.scrollTo(0, 0);
  save();
}
scene.onpointermove = (e) => {
  if (!view) return;
  const rect = scene.getBoundingClientRect(),
    x = e.clientX - rect.left,
    y = e.clientY - rect.top;
  const p = { x: (x * view.w) / view.width + view.left, y: (y * view.h) / view.height + view.top };
  const obj = [...g.fleet, ...g.sites].find(
    (o) => distance({ x: o.x, y: o.y - (o.phase && level ? 0 : 54) }, p) < 91,
  );
  const box = $('#inspect');
  box.hidden = !obj;
  if (!obj) return;
  if (obj.phase)
    box.textContent =
      (level ? `Probe ${obj.id + 1}` : 'Rover') +
      ' · ' +
      {
        idle: 'Waiting',
        out: 'En route',
        dig: level ? 'Sampling' : 'Digging',
        home: 'Returning',
        wait: 'Vent busy',
      }[obj.phase];
  else if (level)
    box.textContent = `Vent ${obj.id + 1} · ${obj.ready > g.time ? 'Dormant' : g.fleet.some((v) => v.target === obj.id) ? 'Claimed' : 'Free'}`;
  else box.textContent = `kind: '${obj.kind}'`;
  box.style.left = Math.min(view.width - box.offsetWidth - 8, x + 10) + 'px';
  box.style.top = Math.max(y - box.offsetHeight - 24, 4) + 'px';
};
scene.onpointerleave = () => ($('#inspect').hidden = true);
let previous = 0,
  remaining = 0,
  nextSave = 0;
function frame(ms) {
  const elapsed = Math.min(0.1, (ms - previous) / 1000);
  previous = ms;
  if (!paused) {
    remaining += elapsed * speed;
    while (remaining >= 1 / 60) {
      advance(1 / 60);
      remaining -= 1 / 60;
    }
    paint();
    refresh();
    if (ms >= nextSave) {
      save();
      nextSave = ms + 2000;
    }
  }
  requestAnimationFrame(frame);
}
addEventListener('pagehide', save);
Promise.all(
  Object.entries(urls).map(([name, url]) => {
    const img = (art[name] = new Image());
    img.src = url;
    return img.decode();
  }),
).then(() => {
  audioIcon();
  fullIcon();
  openChapter(level);
  new ResizeObserver(fit).observe(scene);
  requestAnimationFrame(frame);
});
