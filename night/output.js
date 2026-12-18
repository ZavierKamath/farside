(() => {
  const log = $("#log"),
    grip = document.createElement("div"),
    expand = document.createElement("button");
  grip.id = "sizeLog";
  grip.tabIndex = 0;
  grip.title = "Drag or use the arrow keys to resize Output. Double-click to reset.";
  grip.setAttribute("role", "separator");
  grip.setAttribute("aria-label", "Output height");
  grip.setAttribute("aria-controls", "print");
  grip.setAttribute("aria-valuemin", "20");
  grip.setAttribute("aria-valuemax", "70");
  expand.id = "expandLog";
  expand.setAttribute("aria-controls", "print");
  $("#closeLog").before(grip, expand);

  function setHeight(value) {
    const height = Math.max(20, Math.min(70, Math.round(value)));
    log.style.setProperty("--output-height", `${height}dvh`);
    grip.setAttribute("aria-valuenow", height);
    grip.setAttribute("aria-valuetext", `${height}% of screen height`);
  }
  setHeight(50);
  grip.onkeydown = (e) => {
    const height = Number(grip.getAttribute("aria-valuenow"));
    if (e.key === "ArrowUp") setHeight(height + 5);
    else if (e.key === "ArrowDown") setHeight(height - 5);
    else if (e.key === "Home") setHeight(20);
    else if (e.key === "End") setHeight(70);
    else return;
    e.preventDefault();
  };
  grip.ondblclick = () => setHeight(50);
  grip.onpointerdown = (e) => {
    if (e.button || !e.isPrimary) return;
    const y = e.clientY,
      height = log.getBoundingClientRect().height;
    grip.setPointerCapture(e.pointerId);
    grip.onpointermove = (move) => {
      if (move.pointerId === e.pointerId) setHeight(((height + y - move.clientY) * 100) / innerHeight);
    };
  };
  grip.onlostpointercapture = () => (grip.onpointermove = null);

  function toggle(expanded) {
    log.classList.toggle("expanded", expanded);
    expand.textContent = expanded ? "Restore" : "Expand";
    expand.setAttribute("aria-label", expand.textContent + " output");
  }
  // Only scroll the stacked layout on a deliberate open or expand. A rerun
  // or a save must not pull the user away from the editor or an error.
  function reveal(el) {
    const footer = $("footer");
    if (log.hidden || el.hidden || getComputedStyle(footer).position === "static") return;
    const { top, bottom } = el.getBoundingClientRect(),
      gap = bottom - footer.getBoundingClientRect().top;
    if (top < 0 || gap > 0) $("main").scrollTop += top < 0 ? Math.floor(top) : Math.ceil(gap);
  }
  expand.onclick = () => {
    toggle(!log.classList.contains("expanded"));
    reveal(log);
  };
  toggle(false);
  const hidden = { attributes: true, attributeFilter: ["hidden"] };
  new MutationObserver(() => {
    if (log.hidden) toggle(false);
    // Wait for the editor's resize observer to finish positioning the cursor.
    else requestAnimationFrame(() => requestAnimationFrame(() => reveal(log)));
  }).observe(log, hidden);
  new MutationObserver(() => {
    if (!external && !compact.matches && !$("#error").hidden)
      requestAnimationFrame(() => reveal($("#error")));
  }).observe($("#error"), hidden);
})();
