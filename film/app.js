const $ = (q) => document.querySelector(q),
  ui = voice.ui,
  recording = location.hash === '#record';
const arrow = '<svg viewBox="0 0 24 24"><path d="M3 12h17m-7-7 7 7-7 7"/></svg>';
const down = '<svg viewBox="0 0 24 24"><path d="m5 9 7 7 7-7"/></svg>';
const prose = (text) => text.replace(/`([^`]+)`/g, '<code>$1</code>');
const gameKey = 'farside.lake.1';
let memory = { drafts: {}, live: {}, wins: [], level: 0, vim: false, story: 0 };
if (!recording)
  try {
    Object.assign(memory, JSON.parse(localStorage.getItem(gameKey)));
  } catch {}
function save() {
  if (!recording)
    try {
      localStorage.setItem(gameKey, JSON.stringify(memory));
    } catch {}
}
let index = 0,
  time = 0,
  epoch = 0,
  story = -1,
  storyStart = 0,
  paused = false,
  trial = null,
  result = { pass: false },
  error = '',
  vimMode = 'normal';
const canvas = $('#world'),
  c = canvas.getContext('2d'),
  movie = $('#movie').getContext('2d');
const dialog = $('dialog');
const natural = (x) => x[0].toUpperCase() + x.slice(1);
function fit() {
  document.documentElement.style.fontSize =
    (innerWidth <= innerHeight ? 16 : min(innerWidth / 120, innerHeight / 67.5)) + 'px';
}
fit();
addEventListener('resize', fit);
if (recording) document.body.classList.add('recording');
const editor = CodeMirror($('#code'), {
  mode: 'javascript',
  lineNumbers: true,
  indentUnit: 2,
  tabSize: 2,
  matchBrackets: true,
  smartIndent: true,
  cursorBlinkRate: recording ? 0 : 530,
  screenReaderLabel: 'JavaScript',
  extraKeys: {
    'Ctrl-Enter': run,
    'Cmd-Enter': run,
    'Ctrl-S': run,
    'Cmd-S': run,
    Tab: (cm) => cm.execCommand('insertSoftTab'),
  },
});
CodeMirror.commands.save = run;
function mode() {
  const pos = editor.getCursor();
  $('#mode').textContent = memory.vim ? natural(vimMode) : 'JavaScript';
  $('#position').textContent = `${pos.line + 1}:${pos.ch + 1}`;
}
editor.on('vim-mode-change', (data) => {
  vimMode = data.mode;
  mode();
});
editor.getInputField().id = 'program';
editor.on('cursorActivity', mode);
function toggleVim(on) {
  memory.vim = on;
  vimMode = 'normal';
  editor.setOption('keyMap', on ? 'vim' : 'default');
  $('#vim').setAttribute('aria-checked', String(on));
  $('#vim').title = on ? ui.vimOn : ui.vimOff;
  mode();
  save();
}
$('#vim').onclick = () => {
  toggleVim(!memory.vim);
  editor.focus();
};
editor.on('change', (_, change) => {
  if (change.origin === 'setValue') return;
  memory.drafts[index] = editor.getValue();
  error = '';
  hud();
  save();
});
function hud() {
  const p = pack[index],
    total = p.cases.length,
    dirty = editor.getValue() !== memory.live[index];
  const { answer, pass, score } = result;
  const text = JSON.stringify(answer) ?? 'undefined';
  const args = p.cases[0].args;
  const short = (v) => JSON.stringify(v).replaceAll(',', ', ');
  let readout;
  if (index === 0) readout = `clean(${short(args[0])}) → ${text}`;
  else if (index === 1) readout = `align(base, shot) → ${text}`;
  else if (index === 2) readout = `track(frames) → ${text}`;
  else if (index === 3) readout = `steer(start, wind, gates) → ${text}`;
  else if (index === 4) readout = `shutter(samples) → ${text}`;
  else if (index === 5) {
    const f = flight(args, answer);
    readout = `fly(…) → ${text}    ${f.used ?? 0}/${args[3]} energy`;
  } else if (index === 6)
    readout = `unpack(251, packets) → ${Array.isArray(answer) ? answer.length : 0} / 36 bytes`;
  else if (index === 7)
    readout = `repair(data, checks) → ${Array.isArray(answer) ? answer.filter((n) => n != null).length : 0} / 16 bytes`;
  else readout = `route(links) → ${text}`;
  $('#example').textContent = readout;
  $('#report').textContent = pass
    ? p.win
    : result.verdicts?.[0]
      ? `${ui.retry}. ${ui.tests}: ${score}/${total}`
      : p.fail;
  $('#report').className = pass ? 'good' : '';
  $('#tests').textContent = trial
    ? ui.checking
    : dirty
      ? ui.tests
      : `${ui.tests}   ${score ?? 0}/${total}`;
  $('#tests').className = !dirty && pass ? 'good' : '';
  $('#next').hidden = !pass || dirty || !!trial;
  $('#run').disabled = !!trial;
  $('#error').hidden = !error;
  $('#error').textContent = error;
  mode();
}
function stopJob() {
  if (trial) {
    trial.worker.terminate();
    clearTimeout(trial.timer);
    trial = null;
  }
}
// Each run tests a snapshot in a disposable worker. Only inputs go to that
// worker. Never pass DOM objects, target scores, or the grading functions.
function run() {
  if (story < 0) check(editor.getValue());
}
function check(code, restore = false) {
  stopJob();
  error = '';
  const p = pack[index];
  const script = `'use strict';\n${code}\n;self.onmessage=({data})=>{try{
    const answers=data.map(args=>${p.name}(...args));
    const json=JSON.stringify(answers);
    if(json.length>1500000)throw Error('Output too large');
    postMessage({json});
  }catch(e){postMessage({error:String(e).slice(0,110)})}}`;
  const url = URL.createObjectURL(new Blob([script], { type: 'text/javascript' }));
  const worker = new Worker(url);
  URL.revokeObjectURL(url);
  const job = (trial = { worker });
  function reject(message) {
    if (job !== trial) return;
    stopJob();
    if (restore && code !== p.start) {
      check(p.start);
      return;
    }
    error = message;
    hud();
  }
  job.timer = setTimeout(() => reject(ui.timeout), 1800);
  worker.onerror = (e) => {
    e.preventDefault();
    reject(`${ui.badCode} ${e.message}`);
  };
  worker.onmessage = ({ data }) => {
    if (job !== trial) return;
    if (typeof data?.json !== 'string' || data.json.length > 1500000) {
      reject(`${ui.badCode} ${typeof data?.error === 'string' ? data.error : ''}`);
      return;
    }
    let answers, verdicts;
    try {
      answers = JSON.parse(data.json);
      if (!Array.isArray(answers) || answers.length !== p.cases.length) throw Error();
      verdicts = p.cases.map((test, j) => valid(index, test, answers[j]));
    } catch {
      reject(ui.badCode);
      return;
    }
    stopJob();
    const pass = verdicts.every(Boolean);
    result = { answer: answers[0], answers, verdicts, score: verdicts.filter(Boolean).length, pass };
    memory.live[index] = code;
    epoch = time;
    paused = false;
    if (pass && !memory.wins.includes(index)) memory.wins.push(index);
    if (!restore) editor.focus();
    updatePause();
    hud();
    save();
    paint();
  };
  worker.postMessage(p.cases.map((test) => test.args));
  hud();
}
function updatePause() {
  $('#pause').innerHTML = paused
    ? '<svg viewBox="0 0 24 24"><path d="m7 4 12 8-12 8Z"/></svg>'
    : '<svg viewBox="0 0 24 24"><path d="M8 5v14M16 5v14" stroke-width="3.2"/></svg>';
  $('#pause').title = paused ? 'Resume animation' : 'Pause animation';
  $('#pause').setAttribute('aria-label', $('#pause').title);
}
$('#pause').onclick = () => {
  paused = !paused;
  updatePause();
};
function load(i) {
  stopJob();
  dialog.close();
  story = -1;
  memory.story = -1;
  index = memory.level = i;
  error = '';
  paused = false;
  epoch = time;
  $('#story').hidden = true;
  $('#play').hidden = false;
  const p = pack[index];
  $('#where').innerHTML =
    `${voice.chapters[Math.floor(i / 3)].name} <span>${1 + (i % 3)} / 3</span>${down}`;
  $('h1').textContent = p.title;
  $('#brief').innerHTML = prose(p.brief);
  $('#file').textContent = p.name + '.js';
  $('#code').className = [5, 7, 8].includes(i) ? 'compact' : [2, 3, 4, 6].includes(i) ? 'medium' : '';
  if (memory.vim && vimMode !== 'normal') CodeMirror.Vim.handleKey(editor, '<Esc>');
  editor.setValue(memory.drafts[i] ?? memory.live[i] ?? p.start);
  editor.clearHistory();
  editor.refresh();
  editor.setCursor({ line: 0, ch: 0 });
  editor.scrollTo(0, 0);
  result = { pass: false, score: 0 };
  check(memory.live[i] ?? p.start, true);
  save();
  window.scrollTo(0, 0);
}
const screens = [
  [voice.title, voice.opening],
  ['', voice.chapters[0].intro],
  ['', voice.chapters[0].outro],
  ['', voice.chapters[1].intro],
  ['', voice.chapters[1].outro],
  ['', voice.chapters[2].intro],
  ['', voice.chapters[2].outro],
  ['', voice.ending],
];
function cut(n) {
  stopJob();
  dialog.close();
  paused = false;
  story = memory.story = n;
  storyStart = time;
  $('#play').hidden = true;
  $('#story').hidden = false;
  $('#story').className = n === 0 ? 'opening' : n === 7 ? 'photo' : '';
  $('#title').textContent = screens[n][0];
  $('#caption').textContent = screens[n][1];
  $('#continue').innerHTML = (n === 7 ? ui.done : ui.next) + arrow;
  save();
  paint();
}
function next() {
  if (story === 7) {
    load(8);
    chapters();
    return;
  }
  if (story >= 0) {
    if (story % 2 === 0) cut(story + 1);
    else load((story - 1) * 1.5);
    return;
  }
  if (result.pass && !$('#next').hidden) {
    if (index % 3 === 2) cut((index + 1) / 1.5);
    else load(index + 1);
  }
}
function paint() {
  if (story < 0) {
    sceneAt(c, index, time, time - epoch, result);
    return;
  }
  const n = story,
    t = time - storyStart;
  const scale = 1 + 0.068 * smooth(t / 11);
  movie.save();
  movie.translate(960, 540);
  movie.scale(scale, scale);
  movie.translate(-960, -540);
  if (n === 7) movie.drawImage(art.lake, 0, 0, 1920, 1080);
  else {
    movie.scale(1.6, 1.6);
    movie.translate(0, [-206, -206, -138, -98, -216, -146, -146][n]);
    if (n <= 1) sceneAt(movie, 0, time, t, { pass: true, answer: 12 }, true);
    if (n === 2) sceneAt(movie, 2, time, t + 6, { pass: true, answer: [28, 6] }, true);
    if (n === 3 || n === 4) {
      const u = n === 3 ? 0.16 + 0.05 * t : 0.77 + 0.018 * t;
      const x = 120 + min(u, 1) * 932,
        y = n === 3 ? 276 + 110 * sin(t * 0.39) : 560 + 35 * sin(t * 0.36);
      drawWinds(
        movie,
        time,
        { stage: 1, x, y, path: [], goal: null, blocked: [], success: true, hit: false, flash: 0 },
        art,
      );
    }
    if (n === 5 || n === 6) sceneAt(movie, 6, time, t + 3, { pass: n === 6 }, true);
  }
  movie.restore();
  $('#copy').style.opacity = smooth((t - 0.12) / 0.66);
}
function modal(title, content) {
  $('h2').textContent = title;
  $('article').innerHTML = content;
  dialog.showModal();
  dialog.scrollTop = 0;
}
function chapters() {
  let content = '<button id="intro">' + voice.title + arrow + '</button>';
  voice.chapters.forEach((ch, j) => {
    content += `<div class="section">${ch.name}</div>`;
    for (let i = j * 3; i < j * 3 + 3; i++)
      content += `<button class="entry" data-i="${i}" ${i && !memory.wins.includes(i - 1) ? 'disabled' : ''}>${pack[i].title}<span>${memory.wins.includes(i) ? ui.done : ''}</span></button>`;
  });
  modal('Far Side', content);
  $('#intro').onclick = () => cut(0);
  for (const b of dialog.querySelectorAll('[data-i]')) b.onclick = () => load(+b.dataset.i);
}
function trials() {
  const p = pack[index];
  modal(
    ui.tests,
    `<select aria-label="${ui.tests}">${p.cases.map((_, i) => `<option value="${i}">${i + 1} / ${p.cases.length}  ${result.verdicts?.[i] ? '✓' : '×'}</option>`).join('')}</select><div>${ui.showInput}</div><pre id="input"></pre><div>${p.name}()</div><pre id="output"></pre>`,
  );
  const s = $('select');
  s.value = Math.max(0, result.verdicts?.indexOf(false) ?? 0);
  s.onchange = () => {
    const args = p.cases[+s.value].args,
      names = p.start.split('(')[1].split(')')[0].split(', ');
    $('#input').textContent = args.map((a, i) => names[i] + ' = ' + JSON.stringify(a)).join('\n');
    const answer = result.answers?.[+s.value];
    let text = JSON.stringify(answer) ?? '';
    if (index === 8) {
      const times = arrivals(args[0], answer),
        best = p.cases[+s.value].expected;
      if (times)
        text += `\nmax(${times.join(', ')}) = ${Math.max(...times)} ${Math.max(...times) === best ? '✓' : `> ${best} ×`}`;
    }
    $('#output').textContent = text;
  };
  s.onchange();
}
$('#rules').textContent = ui.rules;
$('#hint').textContent = ui.hint;
$('#next').innerHTML = ui.next + arrow;
$('#run').innerHTML = ui.run + '<small>Ctrl + Enter</small>';
$('#run').onclick = run;
$('#continue').onclick = next;
$('#next').onclick = next;
$('#where').onclick = chapters;
$('#tests').onclick = trials;
$('#rules').onclick = () =>
  modal(
    pack[index].title,
    pack[index].help
      .split('\n')
      .map((line) => `<p>${prose(line)}</p>`)
      .join('') + `<p>${ui.introTip}</p>`,
  );
$('#hint').onclick = () => modal(ui.hint, `<p>${prose(pack[index].hint)}</p>`);
$('#reset').onclick = () => {
  modal(ui.reset + '?', `<button id="confirm" class="primary">${ui.reset}</button>`);
  $('#confirm').onclick = () => {
    dialog.close();
    editor.replaceRange(pack[index].start, { line: 0, ch: 0 }, { line: editor.lineCount(), ch: 0 });
    editor.focus();
  };
};
$('#close').onclick = () => dialog.close();
dialog.onclick = (e) => {
  const r = dialog.getBoundingClientRect();
  if (
    e.target === dialog &&
    (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
  )
    dialog.close();
};
addEventListener('keydown', (e) => {
  if (dialog.open || e.repeat) return;
  if (story >= 0 && ['Enter', ' '].includes(e.key)) {
    e.preventDefault();
    next();
  } else if (story < 0 && !editor.hasFocus() && e.key === 'Enter' && (e.metaKey || e.ctrlKey)) run();
});
let last = 0;
function frame(ms) {
  const dt = min(0.08, (ms - last) / 1000);
  last = ms;
  if (!paused) {
    time += dt;
    paint();
  }
  requestAnimationFrame(frame);
}
const ready = Promise.all([
  ...Object.entries(images).map(([key, url]) => {
    const img = (art[key] = new Image());
    img.src = url;
    return img.decode();
  }),
  document.fonts.load('24px Code'),
  document.fonts.load('26px Text'),
  document.fonts.load('600 40px Text'),
]).then(() => {
  toggleVim(memory.vim);
  if (memory.story >= 0) cut(memory.story);
  else load(memory.level);
  if (!recording) requestAnimationFrame(frame);
});
