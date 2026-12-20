// The editor and the runner share files, not a lifecycle. No LSP response
// can save a file, move a job, run code, or replace the game's Output.
const languageTools = (() => {
  let client,
    tip,
    hoverTimer,
    tipId = 0;
  const cmPos = (p) => ({ line: p.line, ch: p.character });
  const position = (p) => ({ line: p.line, character: p.ch });
  const enabled = () => !recording && prefs.get("lsp:" + lang) !== "off";
  const showHints = () => (prefs.get("inlays:" + lang) ?? (lang === "rust" ? "on" : "off")) === "on";
  const online = (s) => s === client && s?.status?.running && !!s.session;
  const setting = (id, text, checked) =>
    `<label class="lsOption"><input type="checkbox" id="${id}" ${checked ? "checked" : ""}>${text}</label>`;
  function consent() {
    return recording
      ? ""
      : setting(
          "allowLsp",
          "Start a local language server if installed. It can run project tools with your permissions.",
          enabled(),
        );
  }
  function approve() {
    if ($("#allowLsp")) prefs.set("lsp:" + lang, $("#allowLsp").checked ? "on" : "off");
  }
  function snapshot() {
    const files = { ...info.files };
    for (const [name, doc] of Object.entries(docs))
      if (Object.hasOwn(files, name)) files[name] = doc.getValue();
    return files;
  }
  const send = (s, action, extra = {}) =>
    api("lsp", { lang: s.lang, chapter: s.chapter, session: s.session, action, ...extra });
  function stop(s) {
    if (!s.session) return;
    fetch("/play", {
      method: "POST",
      keepalive: true,
      headers: { "X-Far-Side": token, "Content-Type": "application/json" },
      body: JSON.stringify({
        op: "lsp",
        lang: s.lang,
        chapter: s.chapter,
        action: "stop",
        session: s.session,
      }),
    }).catch(() => {});
  }
  function dismiss() {
    clearTimeout(hoverTimer);
    tipId++;
    tip?.remove();
    tip = null;
  }
  function clear(cm, kind) {
    const old = cm.state[kind];
    if (!old) return;
    cm.state[kind] = null;
    cm.operation(() => old.marks.forEach((m) => m.clear()));
  }
  function clean(cm) {
    clearTimeout(cm.state.lsTimer);
    clear(cm, "lsIssues");
    clear(cm, "lsHints");
  }
  function leave() {
    const s = client;
    client = null;
    dismiss();
    if (!s) return;
    clearTimeout(s.wake);
    clearTimeout(s.poll);
    for (const cm of editors()) {
      cm.closeHint();
      clean(cm);
    }
    stop(s);
  }
  function issues(s) {
    if (!online(s) || s.sent !== s.version) return [];
    return Object.entries(s.status.diagnostics || {})
      .flatMap(([name, items]) =>
        (Object.hasOwn(info.files, name) ? items : [])
          .filter((item) => item.range && item.message)
          .map((item) => ({ ...item, name })),
      )
      .sort(
        (a, b) =>
          (a.severity || 1) - (b.severity || 1) ||
          a.name.localeCompare(b.name) ||
          a.range.start.line - b.range.start.line,
      );
  }
  function label(s) {
    if (s.error) return s.error;
    if (!s.status) return enabled() ? "Starting language server…" : "Checking for a local language server…";
    if (!s.status.available) return s.status.message || "No language server found.";
    if (!enabled()) return "Off";
    if (!online(s)) return s.status.message || "Server stopped. Try restarting it.";
    return s.status.server + " · Connected";
  }
  function render(s) {
    if (s !== client) return;
    const b = $("#languageTools"),
      items = issues(s);
    const important = items.filter((d) => (d.severity || 1) < 3);
    const previous = b.dataset.count;
    b.dataset.count = important.length ? String(important.length) : "";
    b.dataset.state = important.length
      ? "issues"
      : online(s)
        ? "on"
        : s.error
          ? "error"
          : !s.status && enabled()
            ? "starting"
            : "off";
    b.title = label(s) + (important.length ? ` · ${important.length} diagnostics` : "");
    b.setAttribute("aria-label", "Language server: " + b.title);
    if (previous !== b.dataset.count) fitFiles();
    for (const cm of editors()) decorate(cm, items);
    if (dlg.open && $("#lsState")) panelStatus(s, items);
  }
  function failed(s, e) {
    if (s !== client) return;
    s.error = e.message || String(e);
    s.status = { ...s.status, running: false };
    for (const cm of editors()) clean(cm);
    render(s);
  }
  async function enter() {
    leave();
    if (!info || !trusted || external || recording) return;
    const s = (client = { lang, chapter, version: 0, sent: -1, session: null, checks: 0 });
    render(s);
    const start = enabled();
    try {
      const r = await send(s, start ? "start" : "status", start ? { files: snapshot() } : {});
      if (start) s.session = r.session;
      if (client !== s) {
        if (start) stop(s);
        return;
      }
      s.status = r;
      if (start) s.sent = 0;
      render(s);
      if (!online(s)) return;
      await sync(s);
      for (const cm of editors()) scheduleHints(cm);
      poll(s, 450);
    } catch (e) {
      failed(s, e);
    }
  }
  function poll(s, delay = 1600) {
    if (!online(s)) return;
    clearTimeout(s.poll);
    s.poll = setTimeout(async () => {
      if (!online(s)) return;
      if (!document.hidden && !s.sending && s.version === s.sent) {
        const version = s.version;
        try {
          const reply = await send(s, "status");
          if (!online(s) || version !== s.version) return poll(s);
          s.status = reply;
          render(s);
          // Some servers only discover their workspace several seconds after initialize.
          if (++s.checks <= 5) for (const cm of editors()) scheduleHints(cm);
        } catch (e) {
          return failed(s, e);
        }
      }
      poll(s);
    }, delay);
  }
  async function sync(s) {
    if (!online(s)) return;
    if (s.sending) return s.sending;
    s.sending = (async () => {
      while (online(s) && s.sent !== s.version) {
        const v = s.version;
        s.status = await send(s, "sync", { files: snapshot() });
        s.sent = v;
        if (v === s.version) render(s);
      }
    })()
      .catch((e) => failed(s, e))
      .finally(() => {
        s.sending = null;
      });
    return s.sending;
  }
  function changed() {
    const s = client;
    if (!s) return;
    dismiss();
    s.version++;
    clearTimeout(s.wake);
    for (const cm of editors()) clean(cm);
    s.wake = setTimeout(async () => {
      if (!online(s)) return;
      await sync(s);
      if (!online(s)) return;
      for (const cm of editors()) scheduleHints(cm);
      poll(s, 500);
    }, 310);
  }
  // A pending request belongs to this version of this Doc in this view. A
  // reply to an older buffer must not decorate a different file after swapDoc.
  async function query(cm, action, extra) {
    const s = client,
      name = cm.state.file,
      doc = cm.getDoc();
    if (!online(s) || !name) return;
    const v = s.version;
    const valid = () => online(s) && s.version === v && cm.getDoc() === doc && cm.state.file === name;
    try {
      await sync(s);
      if (!valid()) return;
      for (let retry = 0; valid(); retry++) {
        try {
          const r = await send(s, action, { name, ...extra });
          if (valid()) return r.result ?? null;
        } catch (e) {
          // The workspace can change underneath rust-analyzer while it indexes.
          if (retry >= 3 || !/content modified|request cancelle?d/i.test(e.message)) throw e;
          await new Promise(resolve => setTimeout(resolve, 125 * (retry+1)));
        }
      }
    } catch (e) {
      if (valid() && action !== "hints") return null;
    }
  }
  function decorate(cm, items) {
    const local = items.filter((d) => d.name === cm.state.file).slice(0, 250);
    const key = JSON.stringify(local);
    if (cm.state.lsIssues?.key === key) return;
    clear(cm, "lsIssues");
    if (!local.length) return;
    const marks = [];
    cm.operation(() => {
      for (const d of local) {
        const a = cmPos(d.range.start),
          b = cmPos(d.range.end);
        if (a.line > cm.lastLine()) continue;
        if (CodeMirror.cmpPos(a, b) === 0) {
          if (a.ch < cm.getLine(a.line).length) b.ch++;
          else if (a.ch) a.ch--;
        }
        marks.push(cm.markText(a, b, { className: "lsIssue lsSeverity" + (d.severity || 1) }));
      }
    });
    cm.state.lsIssues = { key, marks };
  }
  function scheduleHints(cm) {
    const s = client;
    clearTimeout(cm.state.lsTimer);
    if (!online(s) || !showHints() || !cm.state.file) return;
    cm.state.lsTimer = setTimeout(async () => {
      if (!online(s) || !cm.state.file || !showHints() || !cm.getWrapperElement().offsetHeight) return;
      const view = cm.getViewport(),
        end = Math.min(cm.lastLine(), view.to);
      const range = {
        start: { line: view.from, character: 0 },
        end: { line: end, character: cm.getLine(end).length },
      };
      const hints = await query(cm, "hints", { range });
      if (!online(s) || !showHints() || !Array.isArray(hints)) return;
      const key = JSON.stringify(hints);
      if (cm.state.lsHints?.key === key) return;
      clear(cm, "lsHints");
      const marks = [];
      cm.operation(() => {
        for (const h of hints.slice(0, 150)) {
          const text = typeof h.label === "string" ? h.label : h.label.map((p) => p.value).join("");
          if (!text || !h.position || h.position.line > cm.lastLine()) continue;
          const tag = document.createElement("span");
          tag.className = "lsInlay";
          tag.title = text;
          tag.textContent = text.length > 37 ? text.slice(0, 36) + "…" : text;
          marks.push(cm.setBookmark(cmPos(h.position), { widget: tag, insertLeft: true }));
        }
      });
      cm.state.lsHints = { key, marks };
    }, 380);
  }
  function textOf(contents) {
    if (Array.isArray(contents)) return contents.map(textOf).join("\n");
    const value = typeof contents === "string" ? contents : contents?.value || "";
    return value.replace(/^```[^\n]*\n?/gm, "").trim();
  }
  function bubble(cm, p, text) {
    dismiss();
    if (!text || dlg.open || cm.state.completionActive?.widget) return;
    const a = cm.charCoords(p, "window");
    tip = document.createElement("div");
    tip.id = "lsTip";
    tip.role = "tooltip";
    tip.textContent = text.slice(0, 5000);
    tip.onmouseleave = dismiss;
    document.body.append(tip);
    tip.style.left = Math.max(6, Math.min(innerWidth - tip.offsetWidth - 8, a.left)) + "px";
    tip.style.top =
      Math.max(
        6,
        a.bottom + tip.offsetHeight + 12 > innerHeight ? a.top - tip.offsetHeight - 5 : a.bottom + 4,
      ) + "px";
  }
  async function hover(cm, p, explicit) {
    const s = client,
      id = ++tipId;
    if (!online(s)) return;
    const m = issues(s).filter(
      (d) =>
        d.name === cm.state.file &&
        CodeMirror.cmpPos(cmPos(d.range.start), p) <= 0 &&
        CodeMirror.cmpPos(cmPos(d.range.end), p) >= 0,
    );
    const text = m.map((d) => d.message).join("\n");
    if (text && !explicit) return bubble(cm, p, text);
    const result = await query(cm, "hover", { position: position(p) });
    if (tipId === id && result !== undefined)
      bubble(
        cm,
        p,
        [text, textOf(result?.contents)].filter(Boolean).join("\n\n") ||
          (explicit ? "No information here." : ""),
      );
  }
  function jump(name, p) {
    if (!Object.hasOwn(info.files, name)) return;
    selectFile(name);
    const cm = panes.get(name)?.cm || editor;
    cm.setCursor(cmPos(p));
    cm.scrollIntoView(null, 75);
  }
  async function definition(cm, p) {
    const before = cm.getCursor();
    const locations = await query(cm, "definition", { position: position(p) });
    if (locations === undefined || !cm.hasFocus() || CodeMirror.cmpPos(before, cm.getCursor())) return;
    if (locations?.length) jump(locations[0].name, locations[0].position);
    else bubble(cm, p, "No definition in this project.");
  }
  async function completions(cm) {
    const at = cm.getCursor();
    const result = await query(cm, "completion", { position: position(at) });
    if (!result || !cm.hasFocus() || CodeMirror.cmpPos(at, cm.getCursor())) return;
    const prefix = cm
      .getLine(at.line)
      .slice(0, at.ch)
      .match(/[\w$]*$/)[0];
    const from = { line: at.line, ch: at.ch - prefix.length };
    const items = Array.isArray(result) ? result : result.items || [];
    const list = [];
    for (const item of items) {
      const edit = item.textEdit;
      const range = edit?.range || edit?.insert || result.itemDefaults?.editRange;
      const text = edit?.newText ?? item.textEditText ?? item.insertText ?? item.label;
      if (typeof text !== "string" || (item.insertTextFormat === 2 && /\$[{\d]/.test(text))) continue;
      const match = (item.filterText || item.label).toLowerCase().indexOf(prefix.toLowerCase());
      if (match < 0) continue;
      const span = range?.insert || range;
      list.push({
        text,
        displayText: item.label,
        from: span ? cmPos(span.start) : from,
        to: span ? cmPos(span.end) : at,
        match,
        sort: item.sortText || item.label,
      });
    }
    list.sort((a, b) => a.match - b.match || a.sort.localeCompare(b.sort));
    return { list: list.slice(0, 100), from, to: at };
  }
  function complete(cm) {
    dismiss();
    cm.showHint({ hint: completions, completeSingle: false, closeOnUnfocus: true });
  }
  function bind(cm) {
    const el = cm.getWrapperElement();
    // Capture shortcuts before Vim. All other keys, including :w, stay with CM.
    el.addEventListener(
      "keydown",
      (e) => {
        if (e.key === "Escape") dismiss();
        if (e.isComposing || !cm.state.file || !online(client)) return;
        const action =
          e.key === "F12" && !e.shiftKey
            ? definition
            : e.ctrlKey && e.code === "Space"
              ? complete
              : e.altKey && e.code === "KeyK"
                ? hover
                : null;
        if (!action) return;
        e.stopPropagation();
        e.preventDefault();
        action(cm, cm.getCursor(), true);
      },
      true,
    );
    el.addEventListener("mousemove", (e) => {
      dismiss();
      if (
        !online(client) ||
        e.buttons ||
        !e.target.closest(".CodeMirror-line") ||
        e.target.closest(".lsInlay")
      )
        return;
      const p = cm.coordsChar({ left: e.clientX, top: e.clientY }, "window");
      if (!p.outside) hoverTimer = setTimeout(() => hover(cm, p, false), 480);
    });
    el.addEventListener("mouseleave", (e) => {
      if (!tip?.contains(e.relatedTarget)) dismiss();
    });
    el.addEventListener(
      "mousedown",
      (e) => {
        dismiss();
        if (!(e.ctrlKey || e.metaKey) || !online(client) || !e.target.closest(".CodeMirror-line")) return;
        e.preventDefault();
        e.stopPropagation();
        cm.focus();
        definition(cm, cm.coordsChar({ left: e.clientX, top: e.clientY }, "window"));
      },
      true,
    );
    cm.on("cursorActivity", dismiss);
    cm.on("blur", dismiss);
    cm.on("scroll", dismiss);
    cm.on("viewportChange", () => scheduleHints(cm));
    cm.on("swapDoc", () => {
      cm.closeHint();
      clean(cm);
      dismiss();
      if (online(client)) {
        decorate(cm, issues(client));
        scheduleHints(cm);
      }
    });
    cm.on("inputRead", (_, change) => {
      if (change.origin !== "+input" || !online(client) || cm.state.completionActive) return;
      const p = cm.getCursor();
      if (/(?:\.|::)$/.test(cm.getLine(p.line).slice(0, p.ch))) complete(cm);
    });
  }
  function panelStatus(s, items) {
    $("#lsState").textContent = label(s);
    const container = $("#lsProblems");
    const key = JSON.stringify(items);
    if (container.lsKey === key) return;
    container.lsKey = key;
    container.replaceChildren();
    for (const d of items.slice(0, 150)) {
      const b = document.createElement("button"),
        p = d.range.start;
      b.textContent = `${d.name}:${p.line + 1}:${p.character + 1}   ${d.message}`;
      b.onclick = () => {
        dlg.close();
        jump(d.name, p);
      };
      container.append(b);
    }
  }
  function panel() {
    const s = client;
    if (!s) return;
    modal(
      "Language server",
      `<p id="lsState" role="status"></p>
      <div class="row"><button id="lsToggle">${enabled() ? "Turn off" : "Turn on"}</button><button id="lsRestart">Restart</button></div>
      ${setting("lsInlays", "Show inlay hints when the server provides them", showHints())}
      <p>Point at a name or press <code>Alt + K</code> to inspect it. Press <code>Ctrl + Space</code> for completions. Use <code>F12</code> or Ctrl-click to find a definition in this project.</p>
      <p>These suggestions come from local tools, not the game’s tests. Your other editor uses its own server.</p><div id="lsProblems"></div>`,
    );
    panelStatus(s, issues(s));
    $("#lsInlays").onchange = (e) => {
      prefs.set("inlays:" + lang, e.target.checked ? "on" : "off");
      for (const cm of editors()) {
        clear(cm, "lsHints");
        scheduleHints(cm);
      }
    };
    function restart(on) {
      prefs.set("lsp:" + lang, on ? "on" : "off");
      dlg.close();
      enter();
      bringToFront(currentEditor());
    }
    $("#lsToggle").onclick = () => restart(!enabled());
    $("#lsRestart").onclick = () => restart(true);
  }
  return { bind, approve, consent, enter, leave, changed, panel };
})();
