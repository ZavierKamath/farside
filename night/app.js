const $ = (s) => document.querySelector(s),
  art = {},
  token = location.hash.slice(1),
  recording = window.FILM === true;
const esc = (s) => String(s).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
const prose = (s) => esc(s).replace(/`([^`]+)`/g, "<code>$1</code>");
// Only the game text can supply structure. Escape everything before adding markup.
function instructions(text, diagram = "") {
  let html = "",
    steps = false,
    headings = 0;
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    const item = line.match(/^(\d+)\. (.+)$/);
    if (item) {
      if (!steps) html += "<ol>";
      html += `<li value="${item[1]}">${prose(item[2])}</li>`;
      steps = true;
      continue;
    }
    if (steps) html += "</ol>";
    steps = false;
    if (line.startsWith("## ")) {
      if (++headings === 2) html += diagram;
      html += `<h4>${prose(line.slice(3))}</h4>`;
      continue;
    }
    const example = line.match(/^`(\w+\(.*\))` returns `([^`]+)`\.?\s*(.*)$/);
    if (example) {
      let [, call, answer, why] = example;
      if (call.length > 68) call = call.replace(/\], \[/g, "],\n  [");
      html += `<div class="example"><code>${esc(call)}</code> <span class="answer">returns <code>${esc(answer)}</code></span></div>`;
      if (why) html += `<p>${prose(why)}</p>`;
    } else html += `<p>${prose(line)}</p>`;
  }
  return html + (steps ? "</ol>" : "");
}
const icon = (d) => `<svg viewBox="0 0 24 24"><path d="${d}"/></svg>`;
const dlg = $("dialog"),
  editor = makeEditor($("#editor"));
initWindows();
let ui = { ...moonVoice.ui, ...voice.ui },
  syncTimer;
let info,
  book,
  lang,
  active,
  ended = false,
  vimMode = "normal",
  docs = Object.create(null),
  trusted = false,
  latest = null,
  selected = 0,
  dirty = false,
  busy = false,
  watch = false;
let t = 0,
  epoch = 0,
  paused = false,
  vim = false,
  sound = true,
  ctx,
  requestId = 0,
  saveTimer,
  saving = null,
  conflict = false;
const prefs = {
  get(k) {
    try {
      return localStorage.getItem(k);
    } catch {}
  },
  set(k, v) {
    try {
      localStorage.setItem(k, v);
    } catch {}
  },
};
let external = false,
  diversion = true,
  branchIndex = null;
const compact = matchMedia("(max-width:720px)");
function visibleResult() {
  return chapter > 1 && latest?.focus ? { ...latest, ...latest.focus } : latest;
}
let changing = false;
const instrument = () => ["", "Telescope", "Flight", "Fleet", "Lake"][chapter];
function chapterLinks() {
  return volumes
    .slice(1)
    .map(
      ({ title }, i) =>
        `<button class="level" data-book="${i + 1}" ${i + 1 === chapter ? 'aria-current="page" disabled' : ""} ${i + 1 === (chapter === 1 ? 2 : chapter - 1) ? 'id="switchChapter"' : ""}>${i + 1}. ${esc(title)}</button>`,
    )
    .join("");
}
function bindChapters() {
  for (const button of dlg.querySelectorAll("[data-book]"))
    button.onclick = () => switchChapter(+button.dataset.book);
}
function chapterTitle() {
  document.title = `Far Side · ${voice.title}`;
  document.body.classList.toggle("flight", flight || field);
  document.body.dataset.chapter = chapter;
  $("#sky").setAttribute(
    "aria-label",
    field
      ? "Use the arrow keys to inspect the machine. Space pauses and Enter opens the call."
      : flight
        ? "Flight rehearsal. Use the arrows to read the instruments or review a flight column. Space pauses or plays. Enter shows the call."
        : "Telescope view. Press Enter to see the call behind it.",
  );
  $("#other").textContent = "Chapters";
  $("#other").title = "Choose a chapter";
  $("h2").textContent = voice.title;
  $("#line").textContent = voice.opening;
  workshop.chapter();
}
const switchChapter = async (target) => {
  if (changing || busy || conflict || !volumes[target] || chapter === target) return;
  changing = true;
  try {
    if (!(await flush())) return;
    // Decode the artwork once. Keep the old chapter live until the new
    // catalog is ready; switching chapters must still require fresh trust.
    const next = await api("catalog", { chapter: target });
    if (busy || !(await flush())) return;
    const change = () => {
      requestId++;
      clearInterval(syncTimer);
      clearTimeout(saveTimer);
      languageTools.leave();
      dlg.close();
      for (const name of panes.keys()) removePane(name);
      info = active = latest = null;
      docs = Object.create(null);
      external = previousWatch = watch = trusted = paused = ended = dirty = false;
      t = epoch = 0;
      book = next;
      chapter = target;
      flight = chapter === 2;
      field = chapter > 2;
      voice = volumes[chapter];
      ui = { ...moonVoice.ui, ...voice.ui };
      $("#bench").hidden = true;
      $("#log").hidden = true;
      $("#output").setAttribute("aria-expanded", "false");
      $("#pocket").hidden = true;
      $("#story").className = "";
      $("#story").hidden = false;
      $("#language").hidden = false;
      $("#other").hidden = false;
      $("#begin").textContent = "Begin →";
      $("main").scrollTop = 0;
      chapterTitle();
      pauseIcon();
      resize();
      paint();
      history.replaceState(
        null,
        "",
        location.pathname + (chapter > 1 ? `?chapter=${chapter}` : "") + location.hash,
      );
      $("#begin").focus({ preventScroll: true });
    };
    if (document.startViewTransition && !recording && !reduce.matches)
      await document.startViewTransition(change).updateCallbackDone;
    else change();
  } catch (e) {
    report(e);
  } finally {
    changing = false;
  }
};
$("#other").onclick = () => {
  if (ended === "dawn" && chapter < 4) return switchChapter(chapter + 1);
  modal("Chapters", chapterLinks());
  bindChapters();
};
$("#replay").onclick = () => {
  if (paused) togglePause();
  epoch = t;
  paint();
};
$("#gust").onclick = () => {
  diversion = !diversion;
  hud();
  $("#replay").click();
};
const reduce = matchMedia("(prefers-reduced-motion: reduce)");
function animate(el, frames, duration = 175) {
  if (!recording && !reduce.matches) el.animate(frames, { duration, easing: "cubic-bezier(.16,.75,.28,1)" });
}
function reflow(change) {
  const sky = $("#sky"),
    old = sky.getBoundingClientRect();
  change();
  const box = sky.getBoundingClientRect();
  if (!box.width || !old.width) return;
  const before = `translate(${old.left - box.left}px,${old.top - box.top}px) scale(${old.width / box.width})`;
  animate(
    sky,
    [
      { transformOrigin: "0 0", transform: before },
      { transformOrigin: "0 0", transform: "none" },
    ],
    300,
  );
}
function diskStatus() {
  if (!info) return;
  const el = $("#saveState");
  el.textContent = conflict
    ? "Save conflict"
    : modified.size
      ? "Unsaved"
      : watch
        ? ui.watchOn || flightVoice.ui.watchOn
        : external
          ? ui.watchOff || flightVoice.ui.watchOff
          : ui.draftSaved;
  el.title = info.path + "/" + (currentEditor().state.file || info.main);
  for (const [name, panel] of panes)
    panel.el.querySelector("small").textContent = modified.has(name) ? "Unsaved" : "";
}
function resize() {
  document.body.classList.toggle("external", external && $("#story").hidden);
  const button = $("#codeBack"),
    label = external ? "Show editor" : "Hide editor";
  button.title =
    (external
      ? "Bring back the built-in editor. Run on save goes back to how it was before."
      : field
        ? ui.watchTip
        : flightVoice.ui.watchTip.replace("flight", instrument().toLowerCase())) + " · Ctrl + Shift + E";
  button.setAttribute("aria-label", label);
  button.setAttribute("aria-expanded", String(!external));
  button.innerHTML =
    icon("M4 4H20V20H4Z M14 4V20 " + (external ? "M10 9L7 12L10 15" : "M7 9L10 12L7 15")) +
    `<span>${label}</span>`;
  if (info) fitFiles();
  editor.refresh();
}
function fitFiles() {
  const root = $("#tabs"),
    menu = $("#fileMenu");
  if (!root.children.length || external) return;
  root.hidden = false;
  menu.hidden = true;
  if (root.scrollWidth > root.clientWidth + 1) {
    root.hidden = true;
    menu.hidden = false;
  }
}
$("#fileMenu").onchange = async (e) => {
  const name = e.currentTarget.value;
  if (await flush()) selectFile(name);
  else $("#fileMenu").value = active ?? "";
};
function jumpToCode(on) {
  const pane = $("main");
  if (on && !external) {
    const cm = currentEditor();
    bringToFront(cm);
    cm.scrollIntoView(null, cm.getOption("cursorScrollMargin"));
    if (cm !== editor) return;
  }
  pane.scrollTo({ top: on ? pane.scrollHeight : 0, behavior: reduce.matches ? "instant" : "smooth" });
}
$("#jump").onclick = () => jumpToCode($("main").scrollTop < 45);
$("main").onscroll = () => {
  const code = $("main").scrollTop < 45,
    btn = $("#jump");
  btn.textContent = code ? "Code" : chapter === 1 ? "Sky" : instrument();
  btn.setAttribute("aria-label", "Jump to " + btn.textContent);
};
new ResizeObserver(() => {
  if (!external && info) {
    const pane = $("main"),
      pos = pane.scrollTop;
    fitFiles();
    fitEditor(editor);
    if (compact.matches) pane.scrollTop = pos > 45 ? pane.scrollHeight : 0;
  }
}).observe($("#editor"));
// Allocate a natural 5:4 viewport after reserving the controls and Output.
// The editor receives the remaining width; its font size never scales with it.
function fitScene() {
  if (external || $("#bench").hidden) return;
  const log = $("#log"),
    monitor = $("#monitor");
  const room = monitor.offsetHeight + (log.hidden ? 0 : Math.min(log.scrollHeight, innerHeight * 0.24));
  const bench = $("#bench");
  bench.style.setProperty("--rail-height", `${Math.round(room * 1.25)}px`);
  bench.style.setProperty("--stage-height", `${bench.clientHeight}px`);
}
const rails = new ResizeObserver(fitScene);
for (const sel of ["#bench", "#monitor", "#log", "#print"]) rails.observe($(sel));
for (const [id, path] of Object.entries({
  rules: "M12 6Q8 3 3 5V19Q8 17 12 20Q16 17 21 19V5Q16 3 12 6V20",
  hint: "M9 17C9 13 5 13 5 9A7 7 0 0119 9C19 13 15 13 15 17Z M10 21H14",
  project: "M3 5H10L12 8H21V19H3Z",
  replay: "M4 10A8 8 0 1 1 5 17 M4 4V10H10",
  add: "M5 12H19M12 5V19",
  popFile: "M12 5H4V20H19V12M14 3H21V10M21 3L11 13",
  dockAll: "M3 5H21V19H3Z M13 5V19 M6 12H10 M8 10L10 12L8 14",
  wrap: "M3 6H21M3 11H17A3 3 0 0 1 17 17H11M14 14L11 17L14 20M3 17H6",
  close: "M6 6L18 18M18 6L6 18",
  closeLog: "M6 6L18 18M18 6L6 18",
})) {
  const b = $("#" + id);
  b.innerHTML = icon(path) + (["project", "rules", "hint"].includes(id) ? b.textContent : "");
  if (id === "popFile") b.innerHTML += "<span>Pop out</span>";
}
document.addEventListener(
  "click",
  (e) => {
    const btn = e.target.closest("button");
    if (!btn || btn.disabled || btn === $("#inspect")) return;
    animate(
      btn,
      [
        { transform: "translateY(1px) scale(.966)", filter: "brightness(1.25)" },
        { transform: "none", filter: "none" },
      ],
      170,
    );
  },
  true,
);
addEventListener("resize", resize);
resize();
async function api(op, data = {}) {
  const res = await fetch("/play", {
    method: "POST",
    headers: { "X-Far-Side": token, "Content-Type": "application/json" },
    body: JSON.stringify({ op, lang, chapter, rev: info?.rev, ...data }),
  });
  const r = await res.json();
  if (!res.ok) throw Object.assign(Error(r.error), { status: res.status });
  return r;
}
function modal(title, html) {
  if ($("#magnified")) $("#view").append($("#sky"));
  $("h3").textContent = title;
  $("article").innerHTML = html;
  $("#jumpExample").hidden = true;
  dlg.onscroll = null;
  dlg.showModal();
  dlg.scrollTop = 0;
}
function showError(text) {
  if (!text && $("#error").hidden) return;
  delete $("#error").dataset.full;
  delete $("#error").dataset.short;
  $("#error").textContent = text;
  $("#error").hidden = !text;
  editor.refresh();
  if (text && (compact.matches || external)) {
    $("#error").scrollTop = 0;
    requestAnimationFrame(() => {
      const gap = $("#error").getBoundingClientRect().bottom - $("footer").getBoundingClientRect().top;
      if (gap > 0) $("main").scrollTop += Math.ceil(gap);
    });
  }
}
function report(e) {
  showError(e.message || String(e));
  if ($("#bench").hidden) modal("Far Side", `<p>${esc(e.message)}</p>`);
}
function note(notes) {
  if (!sound || recording) return;
  try {
    ctx ??= new AudioContext();
    notes.forEach((hz, i) => {
      const osc = ctx.createOscillator(),
        g = ctx.createGain(),
        s = ctx.currentTime + i * 0.107;
      osc.frequency.value = hz;
      osc.connect(g);
      g.connect(ctx.destination);
      g.gain.setValueAtTime(0.0001, s);
      g.gain.exponentialRampToValueAtTime(0.055, s + 0.015);
      g.gain.exponentialRampToValueAtTime(0.0001, s + 1.15);
      osc.start(s);
      osc.stop(s + 1.2);
    });
  } catch {}
}
function soundIcon() {
  $("#sound").innerHTML = icon(
    "M3 9h4l5-4v14l-5-4H3Z " + (sound ? "M15 8q4 4 0 8m3-11q7 7 0 14" : "M16 9l6 6m0-6-6 6"),
  );
  $("#sound").title = sound ? "Mute" : "Unmute";
  $("#sound").setAttribute("aria-label", $("#sound").title);
}
$("#sound").onclick = () => {
  sound = !sound;
  soundIcon();
  note([440]);
};
soundIcon();
function togglePause() {
  paused = !paused;
  pauseIcon();
}
function pauseIcon() {
  const b = $("#pause");
  b.innerHTML = icon(paused ? "M6 4L19 12L6 20Z" : "M8 5V19M16 5V19");
  b.title = paused ? ui.play : ui.pause;
  b.setAttribute("aria-label", b.title);
  b.setAttribute("aria-pressed", String(paused));
}
pauseIcon();
$("#pause").onclick = togglePause;
const stage = () => info.level,
  mission = () => (info.practice ? voice.practice[stage()] : voice.levels[stage()]);
const tests = (idx) => (info.practice && idx === stage() ? [book.practice[idx]] : book.sets[idx]);
function pos() {
  const cm = currentEditor(),
    p = cm.getCursor();
  vimMode = cm.state.modeName;
  $("#mode").dataset.vim = String(vim);
  $("#mode").textContent = vim
    ? vimMode[0].toUpperCase() + vimMode.slice(1)
    : book?.languages[lang]?.name || "";
  $("#pos").textContent = `${p.line + 1}:${p.ch + 1}`;
}
function toggleVim(on) {
  vim = on;
  vimMode = "normal";
  for (const cm of editors()) {
    cm.state.modeName = "normal";
    cm.setOption("keyMap", on ? "vim" : "default");
  }
  $("#vim").setAttribute("aria-checked", String(vim));
  prefs.set("vim", on ? "yes" : "no");
  pos();
}
$("#vim").onclick = () => {
  toggleVim(!vim);
  bringToFront(currentEditor());
};
function focusControls() {
  if (!$("#next").hidden) {
    $("#next").focus();
    return;
  }
  $("#rules").focus();
  if (compact.matches) $("#rules").scrollIntoView({ block: "center" });
}
$("#leaveCode").onclick = focusControls;
addEventListener(
  "keydown",
  (e) => {
    if (e.key !== "F6" || dlg.open || $("#bench").hidden || external) return;
    e.preventDefault();
    e.stopPropagation();
    if (currentEditor().hasFocus()) focusControls();
    else jumpToCode(true);
  },
  true,
);
CodeMirror.commands.save = run;
function selectFile(name) {
  const panel = panes.get(name);
  if (!panel) openFile(name);
  bringToFront(panel?.cm ?? editor);
  if (panel) $("#fileMenu").value = active ?? "";
}
function tabs() {
  const root = $("#tabs");
  root.replaceChildren();
  for (const name of [info.main, ...Object.keys(info.files).filter((n) => n !== info.main)]) {
    const b = document.createElement("button");
    b.textContent = name;
    b.className = name === active ? "current" : panes.has(name) ? "detached" : "";
    b.title = panes.has(name) ? `Show ${name} in its window` : name;
    b.setAttribute("aria-current", String(name === active));
    b.onclick = async () => {
      if (await flush()) selectFile(name);
    };
    root.append(b);
  }
  const menu = $("#fileMenu");
  menu.replaceChildren(...Array.from(root.children, (b) => new Option(b.textContent, b.textContent)));
  if (!active) menu.add(new Option("Open windows", ""), 0);
  if (!active) menu.options[0].disabled = true;
  for (const option of menu.options) if (panes.has(option.value)) option.textContent += " ↗";
  menu.value = active ?? "";
  editorBar();
  fitFiles();
  const tab = root.querySelector(".current");
  if (tab)
    root.scrollLeft =
      tab.offsetLeft - root.offsetLeft - Math.max(0, (root.clientWidth - tab.offsetWidth) / 2);
}
function openFile(name, jump = false) {
  const panel = panes.get(name);
  if (!panel) {
    active = name;
    lastEditor = editor;
    attach(editor, name);
  }
  const cm = panel?.cm ?? editor;
  tabs();
  fitEditor(cm);
  if (jump) {
    const lines = cm.getValue().split("\n"),
      found = lines.findIndex((s) => new RegExp("\\b" + book.hooks[stage()] + "\\s*\\(").test(s));
    cm.setCursor(Math.max(0, found), 0);
    cm.scrollIntoView(null, 90);
    requestAnimationFrame(() => {
      if (cm.state.file === name && !external) cm.scrollIntoView(null, 65);
    });
  }
  pos();
}
function loadLevel(state) {
  reconcile(state);
  dirty = !!modified.size;
  conflict = false;
  latest = null;
  diversion = true;
  branchIndex = null;
  drawFlight.hover = null;
  selected = 0;
  $("main").scrollTop = 0;
  epoch = t;
  output("");
  showError("");
  $("h1").textContent = mission().title;
  $("#brief").innerHTML = prose(mission().brief);
  $("#desk").className = stage() >= 2 ? "dense" : "";
  $("#chapters").innerHTML =
    `<strong class="title">${voice.title}</strong><span>${stage() + 1} / 7</span>` + icon("m5 9 7 7 7-7");
  $("#chapters").setAttribute("aria-label", `${voice.title}, ${stage() + 1} / 7. Chapters and jobs`);
  animate($("#mission"), [
    { opacity: 0.35, transform: "translateX(6px)" },
    { opacity: 1, transform: "none" },
  ]);
  $("#story").hidden = true;
  $("#bench").hidden = false;
  resize();
  openFile(info.main, true);
  if (panes.has(info.main) && !external) {
    const pane = panes.get(info.main);
    pane.el.hidden = false;
    raise(pane);
    lastEditor = pane.cm;
    fitEditor(pane.cm);
  }
  hud();
  paint();
}
function summary(s) {
  return s.length < 70 ? s : s.slice(0, 67) + "…";
}
function describeCall(test, names, idx) {
  if (flight && [2, 5, 6].includes(idx)) {
    const [start, wind, values, fuel, gust] = test.args;
    const columns = [
      ["wind", wind],
      [idx === 2 ? "gates" : "light", values],
    ];
    if (gust) columns.push(["gust", gust]);
    // Read across a beat. Keep signed values in the same lane aligned.
    const cells = columns.map(([name, data]) => {
      let strings = data.map(String);
      if (Array.isArray(data[0])) {
        const widths = data[0].map((_, i) => Math.max(...data.map((row) => String(row[i]).length)));
        strings = data.map((row) => "[" + row.map((v, i) => String(v).padStart(widths[i])).join(",") + "]");
      }
      const width = Math.max(name.length, ...strings.map((s) => s.length));
      return [name, ...strings].map((s) => s.padEnd(width));
    });
    const first = `start = ${start}` + (fuel === undefined ? "" : `   fuel = ${fuel}`);
    return (
      first +
      "\n\n" +
      Array.from({ length: wind.length + 1 }, (_, j) =>
        [j ? String(j - 1).padStart(2) : "  ", ...cells.map((c) => c[j])].join("  ").trimEnd(),
      ).join("\n")
    );
  }
  return test.args
    .map((v, i) => {
      if (Array.isArray(v?.[0]))
        return (
          names[i] +
          " = [\n  " +
          v.map((row) => JSON.stringify(row).replaceAll(",", ", ")).join(",\n  ") +
          "\n]"
        );
      return `${names[i]} = ${JSON.stringify(v).replaceAll(",", ", ")}`;
    })
    .join("\n");
}
// Score jobs accept any plan that reaches the best score. Name that score
// with its unit, so a returned plan is never read as the expected one.
function bestScore(idx, test) {
  const score = test.score;
  if (chapter === 3)
    return idx === 6 ? `Target: tick ${score[0]}, ${score[1]} contacts` : `Target: ${score} contacts`;
  if (chapter === 4) return `Target: ${score} squares`;
  if (!flight)
    return idx === 6 && !test.practice
      ? `Most value kept after the flare: ${score}`
      : `Best possible value: ${score}`;
  if (idx === 2) return `Fewest pulses possible: ${score}`;
  if (idx === 6 && !test.practice) return `Most light guaranteed: ${score}`;
  return `Most light possible: ${score}`;
}
function hud() {
  if (!info) return;
  const l = stage(),
    r = visibleResult(),
    idx = r?.level ?? l,
    test = r?.problem || tests(l)[selected],
    answer = JSON.stringify(r?.answer),
    title = book.hooks[idx];
  const names = book.args[idx].split(" "),
    args = test.args.map((v, j) =>
      JSON.stringify(v).length <= 30 ? JSON.stringify(v).replaceAll(",", ", ") : names[j],
    );
  const got =
    answer === undefined
      ? ""
      : r.pass
        ? " → " + answer
        : "score" in test
          ? field
            ? ` → ${answer} · ${bestScore(idx, test)}`
            : ` · ${bestScore(idx, test)} · You returned ${answer}`
          : ` · Got ${answer} · Expected ${JSON.stringify(test.expected)}`;
  const call = `${title}(${args.join(", ")})`;
  const signature = call.length + got.length > 78 ? title + "(…)" : call;
  $("#call").textContent = signature + (got.length > 80 ? summary(got) : got);
  $("#call").title = call + got;
  const input = $("#arguments");
  if (input.test !== test) {
    input.test = test;
    input.textContent = describeCall(test, names, idx);
    input.classList.toggle("matrix", flight && [2, 5, 6].includes(idx));
    input.scrollTop = 0;
  }
  let msg = l === 0 && info.practice ? ui.firstRun : mission().nudge;
  if (r)
    msg = r.pass
      ? mission().win
      : r.level !== l
        ? ui.earlierBroken.replace("{name}", title)
        : r.prior
          ? `${ui.failedCase} · ${title} · ${"score" in test ? bestScore(idx, test) : `${ui.expected} ${summary(JSON.stringify(test.expected))}`}`
          : mission().fail;
  if (r?.prior && idx === l) msg = mission().fail;
  if (r?.detail) msg = r.level !== l && r.case != null ? `${msg} ${r.detail}` : r.detail;
  if (chapter > 1 && r?.focus)
    msg = (ui.otherCall || "Showing call {n}. Select call 1 to see the original input.").replace(
      "{n}",
      r.case + 1,
    );
  if (branchIndex !== null && diversion && r?.flight?.branches) {
    const branch = r.flight.branches[branchIndex];
    msg = `Replaying a gust at column ${branch.worst}: your plan still collects ${branch.score} light. The best plan collects at least ${r.problem.score} light, wherever the gust comes.`;
  }
  if (r?.preview)
    msg = ui.badSensor
      .replace("{name}", title)
      .replace("{actual}", summary(answer))
      .replace("{expected}", JSON.stringify(test.expected))
      .replace("{loss}", r.loss);
  if (r?.error || !$("#error").hidden) msg = ui.crash;
  $("#message").textContent = dirty ? ui.pending : msg.replaceAll("`", "");
  $("#message").className = !dirty && r ? (r.pass ? "pass" : "fail") : "";
  $("#cases").textContent =
    info.practice && idx === l
      ? (r?.pass && !dirty ? "✓ " : "") + ui.practice
      : r?.pass && !dirty
        ? `✓ ${r.checked} calls`
        : r
          ? r.case == null
            ? "Input call"
            : `Call ${r.case + 1} / ${tests(idx).length}`
          : ui.tests;
  $("#cases").title =
    r?.case === null && r?.problem
      ? "A call your code made while building this job's real input. Open it to see the arguments and your result."
      : "Test calls for this job: arguments, what your code returned and what was expected";
  $("#cases").className = r?.pass && !dirty ? "pass" : "";
  $("#replay").hidden = !(chapter > 1 && r && !r.error);
  $("#gust").hidden = !(r?.flight?.recovery?.length || r?.flight?.ordinary);
  $("#gust").textContent = diversion ? "No gust" : "With gust";
  $("#gust").title = diversion
    ? "Replay your plan with no gust. The wind still blows."
    : branchIndex === null
      ? "Replay your plan with the gust that costs it the most light"
      : "Replay your plan with the gust you picked";
  $("#next").hidden = !r?.pass || dirty || busy;
  const finish = chapter === 3 ? "See photo" : chapter === 4 ? "Open gate" : "Look";
  const destination = $("#next").hidden ? "Controls" : info.practice ? "Continue" : l === 6 ? "Look" : "Next";
  $("#leaveCode").dataset.destination = destination;
  $("#leaveCode").title = $("#editor").title = `F6 · ${destination}`;
  $("#leaveCode").setAttribute("aria-label", `F6 · ${destination}`);
  $("#skip").hidden = !info.practice || !!r?.pass;
  $("#skip").textContent = ui.practiceSkip;
  $("#next").textContent =
    (info.practice ? "Continue" : l === 6 && !compact.matches ? finish : l === 6 ? "Look" : "Next") + " →";
  $("#next").title = info.practice
    ? "Leave the warm-up and run the full job"
    : l === 6
      ? "Finish the chapter and see the result"
      : `Go to job ${l + 2}: ${voice.levels[l + 1].title}`;
  $("#run").disabled = busy || conflict;
  $("#run").setAttribute("aria-busy", String(busy));
  $("#run").innerHTML = busy
    ? ui.checking
    : icon("M6 4L19 12L6 20Z") + ui.run + " <small>Ctrl + Enter</small>";
  diskStatus();
  $("#hint").title = r ? ui.hint : ui.hintLocked;
  workshop.update(r);
}
function output(log) {
  const text = (log || "").trimEnd();
  $("#log strong").textContent = ui.output;
  $("#print").textContent = text || ui.printEmpty;
  const tail = text.split("\n").at(-1);
  $("#output").innerHTML =
    icon("m4 6 6 6-6 6m9 0h7") +
    ui.output +
    (text && tail.length <= 10 ? ` <small>${esc(tail)}</small>` : "");
  $("#output").title = "F8 · Show or hide Output" + (tail ? `\n${tail}` : "");
}
function logOpen(open) {
  const drawer = $("#log");
  if (open === !drawer.hidden) return;
  const err = $("#error");
  if (!err.hidden && err.dataset.full) err.textContent = open ? err.dataset.short : err.dataset.full;
  reflow(() => {
    drawer.hidden = !open;
    repositionPanes();
    $("#output").setAttribute("aria-expanded", String(open));
    fitScene();
  });
  if (!open && document.activeElement === document.body) $("#output").focus({ preventScroll: true });
}
$("#output").onclick = () => logOpen($("#log").hidden);
$("#closeLog").onclick = () => logOpen(false);
function retainLog() {
  if (!$("#error").hidden) {
    const error = $("#error");
    output(error.dataset.full || error.textContent);
  }
  if ($("#print").textContent !== ui.printEmpty) $("#log strong").textContent = ui.output + " · Last run";
}
const modified = new Set();
function edited(cm) {
  if (!info || !cm.state.file) return;
  modified.add(cm.state.file);
  languageTools.changed();
  if (!dirty) retainLog();
  dirty = true;
  clearTimeout(saveTimer);
  saveTimer = setTimeout(flush, 420);
  showError("");
  hud();
}
// Preserve independent scroll, selections and undo when another file changes.
function reconcile(state) {
  info = state;
  for (const [name, doc] of Object.entries(docs)) {
    if (modified.has(name) || doc.getValue() === state.files[name]) continue;
    const cm = doc.getEditor();
    delete docs[name];
    if (!(name in state.files)) {
      removePane(name);
      continue;
    }
    if (!cm) continue;
    const { left, top } = cm.getScrollInfo();
    attach(cm, name);
    cm.setCursor(doc.getCursor(), null, { scroll: false });
    cm.scrollTo(left, top);
  }
  if (!active || !(active in state.files))
    openFile(Object.keys(state.files).find((n) => !panes.has(n)) ?? null);
  else tabs();
  languageTools.changed();
}
async function askConflict() {
  conflict = true;
  hud();
  try {
    const state = await api("load");
    const collisions = [...modified].filter(
      (n) => state.files[n] !== info.files[n] && docs[n].getValue() !== state.files[n],
    );
    function resolve(keep) {
      if (!keep) modified.delete(collisions[0]);
      collisions.shift();
      if (collisions.length) return choose();
      conflict = false;
      dlg.close();
      reconcile(state);
      retainLog();
      dirty = true;
      hud();
      return flush();
    }
    function choose() {
      modal(
        ui.diskTitle,
        `<p>${esc(ui.diskConflict.replace("{file}", collisions[0]))}</p><div class="row"><button id="disk">${ui.keepDisk}</button><button id="local">${ui.keepHere}</button></div>`,
      );
      $("#disk").onclick = () => resolve(false);
      $("#local").onclick = () => resolve(true);
    }
    if (collisions.length) choose();
    else resolve(true);
  } catch (e) {
    conflict = false;
    report(e);
  }
}
async function flush() {
  clearTimeout(saveTimer);
  if (saving) return saving;
  if (conflict) return false;
  if (!info || !modified.size) return true;
  // The server revisions cover the whole project. Drain edits in order,
  // including keystrokes that arrived while a previous save was in flight.
  saving = (async () => {
    while (modified.size) {
      const name = modified.values().next().value;
      const text = docs[name].getValue();
      if (text !== info.files[name]) info = await api("save", { name, text });
      if (docs[name].getValue() === text) modified.delete(name);
    }
    diskStatus();
    return true;
  })()
    .catch((e) => {
      if (e.status === 409) askConflict();
      else report(e);
      return false;
    })
    .finally(() => (saving = null));
  return saving;
}
async function sync() {
  if (!info || busy || saving || conflict || changing || dlg.open || $("#bench").hidden || modified.size)
    return;
  const rev = info.rev,
    id = ++requestId;
  try {
    const state = await api("sync", { level: stage() });
    if (!state.rev || id !== requestId || busy || saving || info.rev !== rev) return;
    if (modified.size) {
      askConflict();
      return;
    }
    if (state.level !== stage() || state.practice !== info.practice) {
      loadLevel(state);
    } else {
      // An external save is an edit, not a new observation. Keep the selected
      // call, live telescope and Output drawer in place while the code runs.
      reconcile(state);
      retainLog();
      dirty = true;
      showError("");
      hud();
    }
    if (watch && trusted) await run();
    else $("#message").textContent = "Loaded the file you saved outside the game. Press Run to test it.";
  } catch (e) {
    report(e);
  }
}
async function run() {
  if (busy || !info || $("#bench").hidden || conflict) return;
  if (!trusted) return;
  busy = true;
  requestId++;
  workshop.fire();
  hud();
  showError("");
  try {
    if (!(await flush())) return;
    const rev = info.rev,
      result = await api(info.practice ? "practice" : "run", { case: selected });
    if (rev !== info.rev || modified.size) return;
    workshop.receive(result);
    output(result.focus?.log ?? result.log);
    animate($("#inspect"), [
      { opacity: 0.42, transform: "translateY(3px)" },
      { opacity: 1, transform: "none" },
    ]);
    dirty = false;
    if (result.error) {
      latest = result.problem ? result : null;
      if (chapter === 1 && result.level === stage() && result.case != null) selected = result.case;
      const log = result.log?.trim();
      const error =
        log && result.error.endsWith(log)
          ? log.split("\n").at(-1).includes("Error")
            ? log.split("\n").at(-1)
            : result.error.slice(0, -log.length).trim()
          : result.error;
      if (log && log.endsWith(error) && log.length > error.length) output(log.slice(0, -error.length));
      showError($("#log").hidden ? result.error : error);
      $("#error").dataset.full = result.error;
      $("#error").dataset.short = error;
      return;
    }
    latest = result;
    diversion = true;
    branchIndex = null;
    drawFlight.hover = null;
    info.wins = result.wins;
    // An automatic failure opens its own inspector but does not pin that
    // edge case to the instrument. Only an explicit rerun pins a test flight.
    if (chapter === 1 && result.level === stage() && result.case != null)
      selected = result.focus?.case ?? result.case;
    if (paused) togglePause();
    epoch = t;
    paint();
    const cm = currentEditor();
    if (compact.matches && !cm.hasFocus()) jumpToCode(false);
    else if (
      !external &&
      !dlg.open &&
      !$("#log").contains(document.activeElement) &&
      cm.getWrapperElement().offsetHeight
    ) {
      cm.focus();
      cm.scrollIntoView(null, cm.getOption("cursorScrollMargin"));
    }
  } catch (e) {
    if (e.status === 409) askConflict();
    else report(e);
  } finally {
    busy = false;
    hud();
  }
}
$("#run").onclick = run;
// Opening a job can append a new function to the main file. Don't let a
// late keystroke race that write or a sync replace the arriving project.
async function changeJob(op, data) {
  if (busy || changing || conflict) return false;
  busy = true;
  requestId++;
  try {
    if (!(await flush())) return false;
    $("#bench").inert = $("#windows").inert = true;
    dlg.close();
    const state = await api(op, data);
    loadLevel(state);
    return true;
  } catch (e) {
    if (e.status === 409) askConflict();
    else report(e);
    return false;
  } finally {
    $("#bench").inert = $("#windows").inert = false;
    busy = false;
    hud();
  }
}
async function move(level) {
  if (await changeJob("move", { level })) note([392, 440]);
}
function ending(scene) {
  ended = scene;
  if (paused) togglePause();
  $("#bench").hidden = true;
  $("#story").hidden = false;
  resize();
  $("#story").className = "end " + scene;
  $("#language").hidden = true;
  $("h2").textContent = "";
  const line = $("#line");
  line.textContent = scene === "dawn" ? voice.ending : voice.discovery;
  if (flight && scene === "discovery") {
    // Explain the time jump immediately. Reveal the lake with the shutter.
    const [arrival, photograph] = voice.discovery.split("\n");
    const reveal = document.createElement("span");
    reveal.textContent = photograph;
    line.replaceChildren(arrival + "\n", reveal);
  }
  $("#other").hidden = scene !== "dawn";
  $("#other").textContent = chapter < 4 ? `${volumes[chapter + 1].title} →` : "Chapters";
  $("#begin").textContent =
    scene === "dawn"
      ? "Back to the jobs"
      : ["", "Dawn →", "The flight recorder →", "The projection room →", "The stone →"][chapter];
  epoch = t;
  if (scene === "dawn") note([392, 440, 587, 659]);
  paint();
}
async function full() {
  if ((await changeJob("full")) && trusted) await run();
}
$("#skip").onclick = full;
$("#next").onclick = async () => {
  if (info.practice) return full();
  if (stage() === 6) ending("discovery");
  else await move(stage() + 1);
};
$("#chapters").onclick = () => {
  modal(
    voice.title,
    `<p>Jobs open in order: solve one to open the next. ✓ marks a solved job.</p>` +
      voice.levels
        .map(
          (l, i) =>
            `<button class="level" aria-current="${i === stage() ? "step" : "false"}" data-i="${i}" ${i && !info.wins.includes(i - 1) ? `disabled title="Solve job ${i} first"` : ""}>${i + 1}. ${l.title}<small>${info.wins.includes(i) ? "✓" : ""}</small></button>`,
        )
        .join("") +
      "<h4>Chapters</h4>" +
      chapterLinks(),
  );
  bindChapters();
  for (const b of dlg.querySelectorAll(".level[data-i]")) b.onclick = () => move(+b.dataset.i);
};
$("#rules").onclick = () => {
  const diagram = field
    ? fieldFigure(chapter, stage(), info.practice)
    : ruleFigure(flight, stage(), info.practice);
  modal(
    mission().title,
    instructions(mission().rules, diagram) + `<p class="nudge">${prose(mission().nudge)}</p>`,
  );
  const button = $("#jumpExample");
  const first = $("article .example");
  if (!first || dlg.scrollHeight <= dlg.clientHeight) return;
  button.hidden = false;
  const target = first.previousElementSibling?.matches("h4") ? first.previousElementSibling : first;
  const offset = () => target.getBoundingClientRect().top - $("header").getBoundingClientRect().bottom;
  const atExample = () => offset() <= 16 || dlg.scrollTop + dlg.clientHeight >= dlg.scrollHeight - 1;
  button.onclick = () => {
    dlg.scrollTop = atExample() ? 0 : dlg.scrollTop + offset() - 12;
    dlg.onscroll();
  };
  dlg.onscroll = () => {
    button.textContent = atExample() ? "Rules ↑" : "Example ↓";
  };
  dlg.onscroll();
};
$("#hint").onclick = () =>
  modal(ui.hint, instructions(latest || info.wins.includes(stage()) ? mission().hint : ui.hintLocked));
function inspect() {
  const r = latest,
    idx = r?.level ?? stage(),
    sensor = r?.case === null && r?.problem,
    list = sensor ? [sensor] : tests(idx),
    n = sensor ? 0 : (r?.focus?.case ?? r?.case ?? selected);
  modal(
    idx === stage() ? mission().title : voice.levels[idx].title,
    `<div class="row"><select aria-label="Call" id="sample">${list.map((_, j) => `<option value="${j}">Call ${j + 1} / ${list.length}</option>`).join("")}</select><button id="again">${ui.rerun}</button></div><pre id="input"></pre><div id="result"></div><div class="row"><button id="copy">${ui.copyCall}</button></div>`,
  );
  const s = $("#sample");
  s.value = n;
  if (sensor) {
    s.options[0].textContent = "Call that built this input";
    s.disabled = true;
  }
  function update() {
    const shown = r?.focus?.case === +s.value ? { ...r, ...r.focus } : r;
    const current = shown && (shown.case ?? n) === +s.value,
      test = current ? shown.problem : list[+s.value],
      names = book.args[idx].split(" ");
    $("#input").textContent = test.args.map((v, j) => names[j] + " = " + JSON.stringify(v)).join("\n");
    let out = current
      ? `<p class="${r.pass ? "ok" : "bad"}">${r.error ? ui.crash : `${"score" in test ? "You returned" : ui.got} <code>${esc(JSON.stringify(shown.answer))}</code>`}</p>`
      : "";
    if (current && r.detail) out += `<p>${esc(r.detail)}</p>`;
    if (current || idx < stage()) {
      if ("score" in test)
        out += `<p>${bestScore(idx, test)}. Any valid plan with this score passes. You can compare yours with one possible answer below.</p><button id="bestPlan" aria-expanded="false">Show one best plan</button><pre id="reference" hidden>${JSON.stringify(test.expected)}</pre>`;
      else out += `<p>${ui.expected} <code>${JSON.stringify(test.expected)}</code></p>`;
    }
    if (current && shown.log) out += `<p>Printed by your code</p><pre>${esc(shown.log)}</pre>`;
    if (current && shown.flight?.branches?.length) {
      out += `<p>Replay your plan with a gust at one column. Each button shows the column, then the light your plan still collects.</p><div id="branches" class="row">${shown.flight.branches.map(({ worst, score }, i) => `<button data-index="${i}" aria-label="Gust at column ${worst}, ${score} light">${worst} → ${score} light</button>`).join("")}</div>`;
    }
    if (current && r.trace?.length && !shown.case)
      out += `<details><summary>How your code made this input</summary>${r.trace.map(({ name, count, sample, note }) => `<p><code>${name}</code> ran ${count} ${count === 1 ? "time" : "times"}. Its first call:</p><pre>${name}(${esc(sample.args.map((v) => JSON.stringify(v)).join(", "))}) → ${esc(JSON.stringify(sample.expected))}</pre>${note ? `<p>${esc(note)}</p>` : ""}`).join("")}</details>`;
    $("#result").innerHTML = out;
    for (const btn of dlg.querySelectorAll("#branches button"))
      btn.onclick = () => {
        branchIndex = +btn.dataset.index;
        diversion = true;
        dlg.close();
        hud();
        $("#replay").click();
      };
    const reference = $("#reference");
    if (reference)
      $("#bestPlan").onclick = () => {
        reference.hidden = !reference.hidden;
        $("#bestPlan").setAttribute("aria-expanded", String(!reference.hidden));
        $("#bestPlan").textContent = reference.hidden ? "Show one best plan" : "Hide plan";
      };
    $("#again").textContent = idx === stage() ? ui.rerun : `Go to ${voice.levels[idx].title} →`;
    $("#copy").onclick = async () => {
      await navigator.clipboard.writeText(
        book.hooks[idx] + "(" + test.args.map((v) => JSON.stringify(v)).join(", ") + ")",
      );
      $("#copy").textContent = "Copied";
    };
  }
  s.onchange = update;
  update();
  $("#again").onclick = () => {
    dlg.close();
    if (idx !== stage()) move(idx);
    else {
      selected = +s.value;
      run();
    }
  };
}
$("#cases").onclick = $("#inspect").onclick = $("#sky").onclick = inspect;
$("#project").onclick = () => {
  modal(
    ui.diskTitle,
    `<p>Your code is ordinary files in this folder. You can edit them here, or open the folder in any editor you like.</p><p>When you edit outside the game, save the file, then press Run here. Or turn on <strong>Run on save</strong>, and each save runs your code by itself.</p><p><strong>${instrument()} only</strong> hides the editor on this page, gives the ${instrument().toLowerCase()} more room, runs your code now and turns on Run on save. <strong>Show editor</strong> (Ctrl + Shift + E) brings the editor back.</p>${info.inherited ? "<p>This project started as a copy of your finished code from The Long Night. That project itself is unchanged. The flight camera still calls your <code>clean</code> from it to read the ground scan, so keep <code>clean</code> working.</p>" : ""}<pre>${esc(info.path)}</pre><div class="row"><button id="copyPath">Copy path</button><button id="external" class="primary">${external ? "Show editor" : instrument() + " only"}</button><button id="watch">${watch ? "Stop running on save" : "Run on save"}</button></div><p>${ui.printTip} ${ui.progressSaved}</p><div class="row"><button id="switch" title="Back to the title screen to pick a language. Your code is saved first.">Change language</button>${info.wins.length ? '<button id="restore" title="Replace the open file with the version from your last solved job">Restore this file</button>' : ""}</div>`,
  );
  $("#copyPath").onclick = async () => {
    await navigator.clipboard.writeText(info.path);
    $("#copyPath").textContent = "Copied";
  };
  $("#external").onclick = async () => {
    await switchEditor(true);
  };
  $("#watch").onclick = () => {
    watch = !watch;
    diskStatus();
    dlg.close();
    if (watch) run();
  };
  $("#switch").onclick = async () => {
    if (!(await flush())) return;
    dlg.close();
    location.reload();
  };
  if ($("#restore"))
    $("#restore").onclick = async () => {
      const last = Math.max(...info.wins),
        saved = await api("read_win", { level: last });
      const target = currentEditor(),
        name = target.state.file;
      if (!(name in saved.files))
        return modal(
          ui.restore,
          `<p>${esc(name)} didn't exist yet when you solved job ${last + 1}, ${esc(voice.levels[last].title)}. There is no saved version to restore.</p>`,
        );
      const old = saved.files[name];
      modal(
        ui.restore,
        `<p>Replace everything in <code>${esc(name)}</code> with the version below? It was saved when you solved job ${last + 1}, ${esc(voice.levels[last].title)}. You can undo this in the editor.</p><pre>${esc(old)}</pre><button id="apply" class="primary">${ui.restore}</button>`,
      );
      $("#apply").onclick = () => {
        dlg.close();
        target.replaceRange(old, { line: 0, ch: 0 }, { line: target.lineCount(), ch: 0 });
        bringToFront(target);
      };
    };
};
let previousWatch = false;
async function switchEditor(startRun = false) {
  if (!info || busy || !(await flush())) return;
  if (dlg.open) dlg.close();
  if (!external) previousWatch = watch;
  external = !external;
  if (external) languageTools.leave();
  else languageTools.enter();
  watch = external || previousWatch;
  const previous = $("#mission").getBoundingClientRect();
  reflow(() => {
    resize();
    fitScene();
  });
  diskStatus();
  if (compact.matches) jumpToCode(!external);
  const after = $("#mission").getBoundingClientRect();
  animate(
    $("#mission"),
    [
      {
        opacity: 0.42,
        transform: `translate(${Math.max(-42, Math.min(42, previous.left - after.left))}px,${Math.max(-24, Math.min(24, previous.top - after.top))}px)`,
      },
      { opacity: 1, transform: "none" },
    ],
    225,
  );
  if (external) {
    $("#codeBack").focus({ preventScroll: true });
    if (startRun) await run();
  } else {
    animate($("#editor"), [
      { opacity: 0.3, transform: "translateX(12px)" },
      { opacity: 1, transform: "none" },
    ]);
    repositionPanes();
    bringToFront(currentEditor());
    currentEditor().scrollIntoView(null, 48);
  }
}
$("#codeBack").onclick = () => switchEditor();
$("#add").onclick = () => {
  modal(
    "New file",
    `<p>Add an empty file to your project folder. To use its code, import it from <code>${esc(info.main)}</code> the usual way for your language.</p><input aria-label="File name" id="filename" placeholder="optics.${info.main.split(".").at(-1)}"><p class="bad" id="fileerror"></p><button class="primary" id="create">Create file</button>`,
  );
  const input = $("#filename");
  input.focus();
  input.onkeydown = (e) => {
    if (e.key === "Enter") $("#create").click();
  };
  $("#create").onclick = async () => {
    if (!(await flush())) return;
    const name = input.value.trim();
    try {
      info = await api("save", { name, text: "", create: true });
      languageTools.changed();
      dlg.close();
      openFile(name);
      editor.focus();
      dirty = true;
      hud();
      $("#message").textContent =
        stage() === 1 && lang === "py" && /^[a-zA-Z_]\w*\.py$/.test(name)
          ? ui.importClean.replaceAll("clean", book.hooks[0]).replaceAll("{module}", name.slice(0, -3))
          : stage() === 1
            ? `Move ${book.hooks[0]} into ${name}, then import it from ${info.main}.`
            : `Write a helper in ${name}, then import it in ${info.main}.`;
    } catch (e) {
      $("#fileerror").textContent = e.message;
    }
  };
};
$("#close").onclick = () => dlg.close();
$("#zoom").innerHTML = icon("M3 10V4H9 M15 4H21V10 M21 14V20H15 M9 20H3V14");
$("#zoom").onclick = () => {
  modal(
    voice.title,
    '<div id="magnified"></div><div id="pan"><button aria-label="Pan left">←</button>Drag or use the arrows to look around<button aria-label="Pan right">→</button></div>',
  );
  const port = $("#magnified"),
    sky = $("#sky");
  port.append(sky);
  paint();
  const log = flight && drawFlight.log;
  const x = log?.x ?? 0.5,
    y = log?.y ?? 0.45;
  port.scrollLeft = x * sky.clientWidth - port.clientWidth / 2;
  port.scrollTop = y * sky.clientHeight - port.clientHeight / 2;
  $("#pan").hidden = port.scrollWidth <= port.clientWidth;
  $("#pan")
    .querySelectorAll("button")
    .forEach(
      (btn, i) =>
        (btn.onclick = () =>
          port.scrollBy({
            left: (i ? 1 : -1) * port.clientWidth * 0.7,
            behavior: reduce.matches ? "instant" : "smooth",
          })),
    );
};
dlg.onclose = () => {
  if ($("#magnified")) {
    $("#view").append($("#sky"));
    $("article").replaceChildren();
    paint();
  }
  if (conflict && !dlg.open) askConflict();
};
dlg.onclick = (e) => {
  const r = dlg.getBoundingClientRect();
  if (
    e.target === dlg &&
    (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
  )
    dlg.close();
};
const phone = matchMedia("(max-width:530px)");
function pocketLog(log) {
  const root = $("#pocket");
  if (!phone.matches || !log) {
    root.hidden = true;
    return;
  }
  root.hidden = false;
  if (
    root.caption === log.caption &&
    root.legend === log.legend &&
    root.from === log.from &&
    root.length === log.beats.length
  )
    return;
  root.caption = log.caption;
  root.legend = log.legend;
  root.from = log.from;
  root.length = log.beats.length;
  $("#legend").textContent = log.legend;
  $("#action").textContent = log.caption;
  $("#action").classList.toggle("fail", !!log.failed);
  const row = $("#columns");
  if (row.children.length !== log.cols) {
    row.replaceChildren(...Array.from({ length: log.cols }, () => document.createElement("button")));
  }
  Array.from(row.children).forEach((btn, n) => {
    const j = n + log.from;
    btn.textContent = j;
    btn.disabled = !log.beats[j];
    btn.setAttribute("aria-label", `Review column ${j}`);
    btn.setAttribute("aria-pressed", String(log.here === j));
    btn.onclick = () => seekColumn(j);
  });
}
phone.addEventListener("change", () => {
  if (info) paint();
});
function paint() {
  if (!$("#story").hidden) {
    const c = $("#movie").getContext("2d");
    if (field) {
      const scene = ended === "dawn" ? "ending" : ended || "title";
      const time = reduce.matches ? (ended ? 12 : 5) : t - epoch;
      // The pressed plates have translucent edges. Never inherit ink from
      // the last exposure (or from the previous chapter's last spread).
      c.fillStyle = "#10182a";
      c.fillRect(0, 0, c.canvas.width, c.canvas.height);
      fieldStage.theatre()[scene](c, time, art);
      return;
    }
    if (flight) {
      if (!ended) drawArrival(c, t, art);
      else if (ended === "discovery") drawPhotograph(c, t - epoch, art);
      else drawSend(c, t - epoch, art);
      if (ended === "discovery") {
        $("#line span").style.opacity = Math.max(0, Math.min(1, (t - epoch - 7.85) * 2));
      }
      return;
    }
    if (ended === "dawn") {
      drawDawn(c, t - epoch, art);
      return;
    }
    if (ended === "discovery") {
      discover(c, t - epoch);
      return;
    }
    return workshop.title(c);
  }
  let r = latest?.preview || visibleResult();
  if (branchIndex !== null && r?.flight?.branches?.[branchIndex])
    r = { ...r, flight: { ...r.flight, ...r.flight.branches[branchIndex] } };
  if (latest?.preview) r = { ...r, loss: latest.loss };
  if (!diversion && r?.flight?.ordinary) r = { ...r, flight: r.flight.ordinary };
  if (field) {
    fieldStage.draw(r, workshop.flightSky(r));
    return;
  }
  if (flight) {
    const panorama = workshop.flightSky(r);
    drawFlight(
      $("#sky").getContext("2d"),
      t,
      t - epoch,
      r?.level ?? stage(),
      r?.problem ?? tests(stage())[selected],
      r,
      diversion,
      art,
      panorama,
    );
    pocketLog(drawFlight.log);
    return;
  }
  workshop.draw(r);
}
function seekColumn(j) {
  const beat = drawFlight.log?.beats[j];
  if (!beat) return;
  drawFlight.hover = j;
  if (!paused) togglePause();
  epoch = t - 0.38 - beat.at - beat.duration * 0.967;
  paint();
  const port = $("#magnified");
  if (port) port.scrollLeft = drawFlight.log.x * $("#sky").clientWidth - port.clientWidth / 2;
}
function column(e) {
  const log = flight && drawFlight.log,
    el = e.currentTarget;
  if (!log || e.offsetY / el.clientHeight < 0.82 || e.offsetY / el.clientHeight > 0.94) return null;
  const i = Math.floor((((1200 * e.offsetX) / el.clientWidth - 152) * log.cols) / 1020);
  return i >= 0 && i < log.cols && log.beats[log.from + i] ? log.from + i : null;
}
$("#sky").addEventListener(
  "click",
  (e) => {
    const j = column(e);
    if (j === null) return;
    e.stopImmediatePropagation();
    seekColumn(j);
  },
  true,
);
$("#sky").onpointermove = (e) => {
  const j = column(e);
  if (!flight) return;
  e.currentTarget.style.cursor = j == null && drawFlight.hit(e) == null ? "zoom-in" : "pointer";
  if (drawFlight.hover === j) return;
  drawFlight.hover = j;
  if (paused) paint();
};
$("#sky").onpointerleave = () => {
  drawFlight.hover = null;
  if (paused) paint();
};
$("#sky").onkeydown = (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    inspect();
  }
  if (e.key === " ") {
    e.preventDefault();
    togglePause();
  }
  if (!flight || !drawFlight.log || !["ArrowRight", "ArrowLeft"].includes(e.key)) return;
  e.preventDefault();
  const beats = drawFlight.log.beats;
  const here = beats.findIndex((b) => b.at + b.duration > t - epoch - 0.38);
  seekColumn(
    Math.min(
      beats.length - 1,
      Math.max(0, (here < 0 ? beats.length : here) + (e.key === "ArrowRight" ? 1 : -1)),
    ),
  );
};
let last = 0;
function frame(ms) {
  if (!paused && !document.hidden) {
    t += Math.min(0.08, (ms - last) / 1000);
    paint();
  }
  last = ms;
  requestAnimationFrame(frame);
}
async function start() {
  if (ended === "discovery") {
    ending("dawn");
    return;
  }
  if (ended) {
    $("#story").hidden = true;
    $("#bench").hidden = false;
    ended = false;
    resize();
    $("#chapters").click();
    return;
  }
  lang = $("#language").value;
  if (!book.languages[lang].available) {
    modal(book.languages[lang].name, "<p>" + esc(book.languages[lang].requires) + "</p>");
    return;
  }
  prefs.set("language", lang);
  try {
    const state = await api("load");
    const enter = () => {
      dlg.close();
      loadLevel(state);
      toggleVim(prefs.get("vim") === "yes");
      languageTools.enter();
      note([293.66, 392]);
      if (!recording) {
        clearInterval(syncTimer);
        syncTimer = setInterval(sync, 1100);
      }
    };
    modal(
      ui.trustTitle,
      `<p>${ui.trust}</p><pre>${esc(state.path)}</pre>${languageTools.consent()}<div class="row"><button class="primary" id="trust">${ui.trustYes}</button><button id="cancel">${ui.trustNo}</button></div>`,
    );
    $("#cancel").onclick = () => dlg.close();
    $("#trust").onclick = () => {
      languageTools.approve();
      trusted = true;
      enter();
    };
  } catch (e) {
    report(e);
  }
}
$("#languageTools").onclick = languageTools.panel;
addEventListener("pagehide", languageTools.leave);
addEventListener("pageshow", (e) => {
  if (e.persisted && trusted && !external) languageTools.enter();
});
$("#begin").onclick = start;
addEventListener("beforeunload", (e) => {
  if (info && modified.size) {
    e.preventDefault();
    e.returnValue = true;
  }
});
addEventListener("keydown", (e) => {
  if (dlg.open || e.repeat) return;
  if (e.ctrlKey && e.shiftKey && e.code === "KeyE" && $("#story").hidden) {
    e.preventDefault();
    switchEditor();
    return;
  }
  if (e.key === "F8" && !$("#bench").hidden) {
    e.preventDefault();
    logOpen($("#log").hidden);
    return;
  }
  if (e.key === "Enter" && !$("#story").hidden && !e.target.matches("select,button")) {
    e.preventDefault();
    start();
  } else if (e.key === "Enter" && (e.metaKey || e.ctrlKey) && !currentEditor().hasFocus()) run();
  else if (e.key === "Escape" && !(vim && currentEditor().hasFocus())) logOpen(false);
});
const ready = (async () => {
  if (recording) document.body.classList.add("recording");
  chapterTitle();
  book = await api("catalog");
  await Promise.all([
    ...Object.entries(images).map(([name, url]) => {
      const img = (art[name] = new Image());
      img.src = url;
      return img.decode();
    }),
    document.fonts.load("23px Code"),
    document.fonts.load("27px Text"),
    document.fonts.load("600 43px Text"),
  ]);
  for (const [id, lang] of Object.entries(book.languages))
    $("#language").add(new Option(lang.name + (lang.available ? "" : " · needs " + lang.requires), id));
  $("#story").setAttribute("aria-busy", "false");
  $("#language").value = prefs.get("language") || "py";
  paint();
  if (!recording) requestAnimationFrame(frame);
})().catch(report);
