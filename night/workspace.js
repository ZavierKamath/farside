// One document per project file. Moving a file between the desk and a window
// transfers the document itself, including undo history, selection and scroll.
const panes = new Map();
let lastEditor,
  topWindow = 50,
  wrapping = true;
function currentEditor() {
  if (lastEditor?.state.file && lastEditor.getWrapperElement().isConnected) return lastEditor;
  return active ? editor : (panes.values().next().value?.cm ?? editor);
}
function editors() {
  return [editor, ...Array.from(panes.values(), (p) => p.cm)];
}
function makeEditor(container) {
  const cm = CodeMirror(container, {
    lineNumbers: true,
    lineWrapping: wrapping,
    indentUnit: 4,
    tabSize: 4,
    matchBrackets: true,
    cursorBlinkRate: recording ? 0 : 530,
    screenReaderLabel: "Code",
    cursorScrollMargin: 56,
    extraKeys: {
      "Ctrl-Enter": run,
      "Cmd-Enter": run,
      "Ctrl-S": run,
      "Cmd-S": run,
      Tab: (cm) => cm.execCommand("insertSoftTab"),
    },
  });
  cm.state.modeName = "normal";
  cm.on("focus", () => {
    lastEditor = cm;
    const panel = panes.get(cm.state.file);
    if (panel) raise(panel);
    pos();
  });
  cm.on("vim-mode-change", (s) => {
    cm.state.modeName = s.mode;
    if (cm === currentEditor()) pos();
  });
  cm.on("renderLine", (view, line, element) => {
    if (!view.getOption("lineWrapping")) return;
    const columns = Math.min(10, CodeMirror.countColumn(line.text, null, view.getOption("tabSize")) + 2);
    const indent = columns * view.defaultCharWidth();
    element.style.textIndent = `-${indent}px`;
    element.style.paddingLeft = `${indent + 4}px`;
  });
  languageTools.bind(cm);
  cm.on("change", edited);
  cm.on("cursorActivity", () => {
    if (cm === currentEditor()) pos();
    // Pasted soft wraps can be taller than CM's estimate. Measure once the
    // browser has laid them out. Never snap back during wheel scrolling.
    if (cm.hasFocus()) followTyping(cm);
  });
  return cm;
}
function followTyping(cm) {
  if (cm.state.follow) return;
  cm.state.follow = requestAnimationFrame(() => {
    cm.state.follow = null;
    if (!cm.hasFocus() || !cm.state.file || cm.somethingSelected()) return;
    const box = cm.getWrapperElement().getBoundingClientRect();
    if (!box.height) return;
    const caret = cm.cursorCoords(null, "window");
    const margin = cm.getOption("cursorScrollMargin");
    if (
      caret.top < box.top + margin ||
      caret.bottom > box.bottom - margin ||
      caret.left < box.left ||
      caret.right > box.right - 6
    )
      cm.scrollIntoView(null, margin);
    if (!cm.getOption("lineWrapping")) {
      // CodeMirror stops at the last glyph when a line grows. Use the
      // extra space at its right edge so the next few keys fit too.
      const room = box.right - cm.cursorCoords(null, "window").right;
      if (room < 32) cm.scrollTo(cm.getScrollInfo().left + 64 - room, null);
    }
  });
}
function fitEditor(cm) {
  const node = cm.getWrapperElement(),
    h = node.clientHeight;
  if (!h) return;
  // Keep a few lines of context above and below the caret, including at EOF.
  node.style.setProperty("--tail", Math.round(h * 0.42) + "px");
  const margin = Math.min(Math.round(h * 0.18), Math.round(cm.defaultTextHeight() * 3));
  if (cm.getOption("cursorScrollMargin") !== margin) cm.setOption("cursorScrollMargin", margin);
  cm.refresh();
  if (cm.hasFocus()) followTyping(cm);
}
function attach(cm, name) {
  const doc = name
    ? (docs[name] ??= new CodeMirror.Doc(info.files[name] ?? "", book.languages[lang].mode))
    : null;
  if (doc && cm.getDoc() === doc) return;
  if (vim && cm.state.modeName !== "normal") CodeMirror.Vim.handleKey(cm, "<Esc>");
  cm.state.file = name;
  cm.swapDoc(doc || new CodeMirror.Doc(""));
  cm.setOption("screenReaderLabel", name ? `Edit ${name}` : "Code");
}
function bringToFront(cm) {
  const pane = panes.get(cm.state.file);
  if (pane) {
    pane.el.hidden = false;
    raise(pane);
    fitEditor(cm);
  }
  cm.focus();
}
function raise(pane) {
  if (+pane.el.style.zIndex !== topWindow) pane.el.style.zIndex = ++topWindow;
}
function editorBar() {
  $("#popFile").disabled = !active;
  $("#popFile").title = active ? `Pop out ${active} in a draggable window` : "All files are in windows";
  $("#dockAll").hidden = !panes.size;
  $("#editor").classList.toggle("vacant", !active);
  $("#emptyDesk").hidden = !!active;
}
function removePane(name) {
  const pane = panes.get(name);
  if (!pane) return;
  pane.observer.disconnect();
  panes.delete(name);
  attach(pane.cm, null);
  pane.el.remove();
  if (lastEditor === pane.cm) lastEditor = editor;
}
function dockFile(name) {
  removePane(name);
  openFile(name);
  editor.focus();
}
function dockAll() {
  const name = currentEditor().state.file || panes.keys().next().value;
  for (const key of panes.keys()) removePane(key);
  if (name) dockFile(name);
}
function panelBounds() {
  let bottom = $("footer").getBoundingClientRect().top;
  if (!$("#error").hidden) bottom = Math.min(bottom, $("#error").getBoundingClientRect().top);
  return { w: innerWidth, h: bottom > 210 ? Math.min(innerHeight, bottom) : innerHeight };
}
function placePane(pane) {
  let { w, h } = panelBounds();
  const r = pane.rect;
  if (!$("#log").hidden && !external && w >= 971 && w >= 1.2 * innerHeight) {
    const log = $("#log").getBoundingClientRect();
    const strip = $(document.body.classList.contains("cabinet") ? "#log" : "#strip").getBoundingClientRect();
    // Keep Output readable while working in a floating file. Restore its
    // previous bounds on close, even after expanding the drawer.
    if (pane.full || (strip.top < 220 && r.x < log.right)) {
      Object.assign(pane.el.style, {
        left: log.right + "px",
        top: "0px",
        width: w - log.right + "px",
        height: h + "px",
      });
      return;
    }
    if (r.x < log.right) h = Math.min(h, strip.top);
  }
  const width = Math.min(w - 12, Math.max(300, r.w));
  const height = Math.min(h - 12, Math.max(180, r.h));
  const left = Math.max(6, Math.min(w - width - 6, r.x));
  const top = Math.max(6, Math.min(h - height - 6, r.y));
  Object.assign(pane.el.style, {
    left: (pane.full ? 0 : left) + "px",
    top: (pane.full ? 0 : top) + "px",
    width: (pane.full ? w : width) + "px",
    height: (pane.full ? h : height) + "px",
  });
}
function repositionPanes() {
  if (!external && !$("#bench").hidden) panes.forEach(placePane);
}
function popFile() {
  const name = active;
  if (!name || external || panes.has(name)) return;
  const { w, h } = panelBounds(),
    count = panes.size;
  const dock = $("#editor").getBoundingClientRect();
  const el = document.createElement("section");
  el.className = "fileWindow";
  el.setAttribute("role", "region");
  el.setAttribute("aria-label", name);
  el.innerHTML = `<div class="windowBar"><span class="handle" tabindex="0" title="Drag to move, double-click to maximize. Arrow keys move, Shift + arrows resize.">${icon("M5 9h2m4 0h2m4 0h2M5 15h2m4 0h2m4 0h2")}<span></span></span><small></small><button class="minimize" title="Minimize to the file bar" aria-label="Minimize">${icon("M5 17H19")}</button><button class="maximize"></button><button class="dock" title="Return this file to the editor" aria-label="Dock file">${icon("M4 4H20V20H4Z M15 4V20 M7 12H12 M9 9L12 12L9 15")}</button></div><div class="source"></div><div class="grip" title="Resize window"></div>`;
  const handle = el.querySelector(".handle"),
    maximize = el.querySelector(".maximize");
  handle.querySelector("span").textContent = name;
  const room = $("#view").getBoundingClientRect();
  const workshopDesk = document.body.classList.contains("cabinet");
  const width = Math.min(Math.max(420, room.width - 28), w * 0.55, 840, workshopDesk ? dock.left - 30 : w);
  // Leave the file bar accessible. When both files are out, put the second
  // over the now-empty desk instead of hiding the first window behind it.
  const last = Object.keys(info.files).length === count + 1;
  let rect = {
    x: 14 + (count % 7) * 32,
    y: (workshopDesk ? $("#strip").getBoundingClientRect().bottom + 8 : 14) + (count % 7) * 34,
    w: w < 780 ? w - 24 : width,
    h: Math.min(h * 0.78, Math.max(360, room.height - 30)),
  };
  if (last && (count || workshopDesk) && dock.left > 300 && dock.height >= 218) {
    rect = { x: dock.left + 8, y: dock.top + 8, w: dock.width - 16, h: dock.height - 16 };
  }
  if (workshopDesk && count && last) {
    const first = panes.values().next().value;
    if (first.el.getBoundingClientRect().right > dock.left) {
      first.rect = { x: 16, y: 70, w: Math.min(width, first.rect.w), h: first.rect.h };
      placePane(first);
    }
  }
  const pane = { el, rect };
  $("#windows").append(el);
  placePane(pane);
  const cm = (pane.cm = makeEditor(el.querySelector(".source")));
  panes.set(name, pane);
  // Detach before reattaching: CodeMirror rejects a Doc owned by two views.
  openFile(Object.keys(info.files).find((n) => !panes.has(n)) || null);
  attach(cm, name);
  if (vim) cm.setOption("keyMap", "vim");
  pane.observer = new ResizeObserver(() => fitEditor(cm));
  pane.observer.observe(el.querySelector(".source"));
  el.addEventListener("pointerdown", () => raise(pane), true);
  const expand = (full) => {
    pane.full = full;
    el.classList.toggle("maximized", full);
    maximize.title = full ? "Restore size" : "Maximize";
    maximize.setAttribute("aria-label", maximize.title);
    maximize.innerHTML = icon(full ? "M4 8H16V20H4Z M8 8V4H20V16H16" : "M4 4H20V20H4Z");
    placePane(pane);
  };
  expand(false);
  maximize.onclick = handle.ondblclick = () => {
    expand(!pane.full);
    cm.focus();
  };
  el.querySelector(".dock").onclick = () => dockFile(name);
  el.querySelector(".minimize").onclick = () => {
    el.hidden = true;
    if (active) editor.focus();
    else {
      const visible = [...panes.values()].filter((p) => !p.el.hidden);
      if (visible.length) bringToFront(visible.at(-1).cm);
      else $("#dockAll").focus();
    }
  };
  handle.onkeydown = (e) => {
    const direction = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[e.key];
    if (!direction || pane.full) return;
    e.preventDefault();
    const r = el.getBoundingClientRect();
    pane.rect = { x: r.x, y: r.y, w: r.width, h: r.height };
    pane.rect[e.shiftKey ? "w" : "x"] += direction[0] * 24;
    pane.rect[e.shiftKey ? "h" : "y"] += direction[1] * 24;
    placePane(pane);
  };
  function drag(target, resizing) {
    target.onpointerdown = (e) => {
      if (e.button || pane.full) return;
      e.preventDefault();
      const r = el.getBoundingClientRect(),
        x = e.clientX,
        y = e.clientY;
      target.setPointerCapture(e.pointerId);
      target.onpointermove = (event) => {
        const dx = event.clientX - x,
          dy = event.clientY - y;
        const bounds = panelBounds();
        pane.rect = resizing
          ? {
              x: r.x,
              y: r.y,
              w: Math.min(bounds.w - r.x - 6, r.width + dx),
              h: Math.min(bounds.h - r.y - 6, r.height + dy),
            }
          : { x: r.x + dx, y: r.y + dy, w: r.width, h: r.height };
        placePane(pane);
      };
      target.onlostpointercapture = () => (target.onpointermove = null);
    };
  }
  drag(handle, false);
  drag(el.querySelector(".grip"), true);
  bringToFront(cm);
  cm.scrollIntoView(null, cm.getOption("cursorScrollMargin"));
}
function initWindows() {
  $("#popFile").onclick = popFile;
  $("#dockAll").onclick = $("#emptyDesk button").onclick = dockAll;
  $("#wrap").onclick = () => {
    wrapping = !wrapping;
    $("#wrap").setAttribute("aria-pressed", String(wrapping));
    for (const cm of editors()) {
      cm.setOption("lineWrapping", wrapping);
      cm.scrollIntoView(null, cm.getOption("cursorScrollMargin"));
    }
    bringToFront(currentEditor());
  };
  addEventListener("resize", repositionPanes);
  const observer = new ResizeObserver(repositionPanes);
  for (const sel of ["footer", "#error", "#log"]) observer.observe($(sel));
}
