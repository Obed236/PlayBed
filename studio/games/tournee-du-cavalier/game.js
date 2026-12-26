(function () {
  "use strict";
  const R = window.Cavalier;
  const $ = id => document.getElementById(id);
  const select = $("level"), gridEl = $("grid"), info = $("info"),
        result = $("result"), left = $("left"), goal = $("goal"), next = $("next");
  R.levels.forEach((level, i) => {
    const o = document.createElement("option");
    o.value = i; o.textContent = (i + 1) + ". " + level.name;
    select.appendChild(o);
  });
  let state = R.start(0), hinted = null, renderedIndex = -1, cells = [];
  function say(msg) { info.textContent = msg; }
  function build(level) {
    renderedIndex = state.index; cells = [];
    gridEl.style.gridTemplateColumns = "repeat(" + level.cols + ", minmax(44px, 1fr))";
    gridEl.replaceChildren();
    const blocked = new Set(level.blocked.map(([r,c]) => r + "," + c));
    for (let r = 0; r < level.rows; r++) for (let c = 0; c < level.cols; c++) {
      if (blocked.has(r + "," + c)) {
        const d = document.createElement("div");
        d.className = "blocked"; d.setAttribute("aria-hidden", "true");
        gridEl.appendChild(d); continue;
      }
      const b = document.createElement("button");
      b.type = "button"; b.dataset.r = r; b.dataset.c = c;
      b.addEventListener("click", () => act(R.move(state,r,c),b));
      cells.push({b,r,c});
      gridEl.appendChild(b);
    }
  }
  function render() {
    const level = R.levels[state.index];
    if (renderedIndex !== state.index) build(level);
    const total = R.totalCells(level);
    select.value = state.index;
    left.textContent = state.path.length + " / " + total;
    goal.textContent = "Visite les " + total + " cases accessibles en sautant en L, sans repasser sur une case.";
    result.dataset.state = state.status;
    next.hidden = !(state.status === "won" && state.index + 1 < R.levels.length);
    const order = new Map(state.path.map(([r,c],i) => [r + "," + c,i + 1]));
    const [cr,cc] = state.path[state.path.length - 1];
    const seen = new Set(state.path.map(([r,c]) => r + "," + c));
    const reachable = new Set(R.jumpsFrom(level,cr,cc,seen).map(([r,c]) => r + "," + c));
    for (const {b,r,c} of cells) {
      const k = r + "," + c, isCurrent = r === cr && c === cc, available = reachable.has(k);
      b.className = "cell" + ((r + c) % 2 ? " dark" : "") +
        (order.has(k) && !isCurrent ? " visited" : "") +
        (isCurrent ? " current" : "") + (available ? " reachable" : "") +
        (hinted && hinted.r === r && hinted.c === c ? " hinted" : "");
      b.textContent = isCurrent ? "♞" : (order.has(k) ? String(order.get(k)) : "");
      b.setAttribute("aria-label", "Ligne " + (r + 1) + ", colonne " + (c + 1) +
        (isCurrent ? ", cavalier ici" : order.has(k) ? ", visitée en position " + order.get(k) :
          available ? ", saut possible" : ", non visitée"));
      b.disabled = state.status !== "playing" || !available;
    }
  }
  // After a jump its button becomes disabled. Continue at the next *valid*
  // destination in reading order, wrapping once, rather than losing focus.
  function focusPlayable(from = null) {
    const index = cells.findIndex(cell => cell.b === from);
    for (let offset = 1; offset <= cells.length; offset++) {
      const candidate = cells[(index + offset) % cells.length].b;
      if (!candidate.disabled) { candidate.focus(); return; }
    }
    (next.hidden ? $("undo") : next).focus();
  }
  function act(out, cell) {
    if (out.reason === "refused") return;
    state = out.state; hinted = null;
    if (out.reason === "won") say("Tournée complète : toutes les cases visitées exactement une fois. Beau parcours !");
    else if (out.reason === "lost") say("Le cavalier est bloqué avant la fin de la tournée. Annule un saut pour tenter une autre route.");
    else say("Saut effectué. " + state.path.length + " cases visitées.");
    render(); focusPlayable(cell);
  }
  select.addEventListener("change", () => {
    state = R.start(Number(select.value)); hinted = null;
    say("Nouveau plateau : le cavalier part du coin, à toi de le guider."); render();
  });
  $("hint").addEventListener("click", () => {
    const report = R.hintDetail(state);
    if (report.status !== "found") {
      hinted = null; render();
      if (report.status === "cutoff") say("Aucune tournée complète n'a été trouvée dans la limite de recherche. Essaie un autre saut ou annule.");
      else if (report.status === "exhausted") say("Aucune tournée complète ne reste possible depuis cette position : annule un ou plusieurs sauts.");
      else say("La tournée est terminée. Annule ou recommence.");
      return;
    }
    hinted = report.move;
    say("Indice : saute en ligne " + (hinted.r + 1) + ", colonne " + (hinted.c + 1) +
        " (case entourée). Une tournée complète reste possible par là.");
    render();
  });
  function undo() {
    if (state.path.length <= 1) { say("Aucun saut à annuler."); return; }
    const active = document.activeElement, onBoard = gridEl.contains(active);
    state = R.undo(state); hinted = null; say("Dernier saut annulé."); render();
    if (onBoard && active.disabled || active === next && next.hidden) focusPlayable(onBoard ? active : null);
  }
  $("undo").addEventListener("click", undo);
  $("reset").addEventListener("click", () => {
    state = R.start(state.index); hinted = null;
    say("Tournée recommencée depuis la case de départ."); render();
  });
  next.addEventListener("click", () => {
    if (state.status !== "won" || state.index + 1 >= R.levels.length) return;
    state = R.start(state.index + 1); hinted = null;
    say("Plateau suivant : " + R.levels[state.index].name + "."); render(); focusPlayable();
  });
  document.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && e.target !== select) {
      e.preventDefault(); undo();
    }
  });
  say("Touche une case en L pour faire sauter le cavalier. Vise les cases avec le moins de sorties !");
  render();
})();
