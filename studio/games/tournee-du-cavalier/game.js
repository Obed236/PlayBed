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
  let state = R.start(0), hinted = null;
  function say(msg) { info.textContent = msg; }
  function render() {
    const level = R.levels[state.index];
    const total = R.totalCells(level);
    select.value = state.index;
    left.textContent = state.path.length + " / " + total;
    goal.textContent = "Visite les " + total + " cases accessibles en sautant en L, sans repasser sur une case.";
    result.dataset.state = state.status;
    next.hidden = !(state.status === "won" && state.index + 1 < R.levels.length);
    gridEl.style.gridTemplateColumns = "repeat(" + level.cols + ", minmax(44px, 1fr))";
    gridEl.innerHTML = "";
    const order = new Map(state.path.map(([r, c], i) => [r + "," + c, i + 1]));
    const [cr, cc] = state.path[state.path.length - 1];
    const seen = new Set(state.path.map(([r, c]) => r + "," + c));
    const reachable = new Set(R.jumpsFrom(level, cr, cc, seen).map(([r, c]) => r + "," + c));
    const blocked = new Set(level.blocked.map(([r, c]) => r + "," + c));
    for (let r = 0; r < level.rows; r++) {
      for (let c = 0; c < level.cols; c++) {
        const k = r + "," + c;
        if (blocked.has(k)) {
          const d = document.createElement("div");
          d.className = "blocked"; d.setAttribute("aria-hidden", "true");
          gridEl.appendChild(d); continue;
        }
        const b = document.createElement("button");
        b.type = "button";
        const isCurrent = r === cr && c === cc;
        b.className = "cell" + ((r + c) % 2 ? " dark" : "") +
          (order.has(k) && !isCurrent ? " visited" : "") +
          (isCurrent ? " current" : "") +
          (reachable.has(k) ? " reachable" : "") +
          (hinted && hinted.r === r && hinted.c === c ? " hinted" : "");
        b.textContent = isCurrent ? "♞" : (order.has(k) ? String(order.get(k)) : "");
        b.setAttribute("aria-label", "Ligne " + (r + 1) + ", colonne " + (c + 1) +
          (isCurrent ? ", cavalier ici" :
           order.has(k) ? ", visitée en position " + order.get(k) :
           reachable.has(k) ? ", saut possible" : ", non visitée"));
        b.disabled = state.status !== "playing" || !reachable.has(k);
        b.addEventListener("click", () => act(R.move(state, r, c)));
        gridEl.appendChild(b);
      }
    }
  }
  function act(out) {
    if (out.reason === "refused") return;
    state = out.state; hinted = null;
    if (out.reason === "won") say("Tournée complète : toutes les cases visitées exactement une fois. Beau parcours !");
    else if (out.reason === "lost") say("Le cavalier est bloqué avant la fin de la tournée. Annule un saut pour tenter une autre route.");
    render();
  }
  select.addEventListener("change", () => {
    state = R.start(Number(select.value)); hinted = null;
    say("Nouveau plateau : le cavalier part du coin, à toi de le guider."); render();
  });
  $("hint").addEventListener("click", () => {
    const h = R.hint(state);
    if (!h) {
      say("Aucune tournée complète ne reste possible depuis cette position : annule un ou plusieurs sauts.");
      return;
    }
    hinted = h;
    say("Indice : saute en ligne " + (h.r + 1) + ", colonne " + (h.c + 1) +
        " (case entourée). Une tournée complète reste possible par là.");
    render();
  });
  $("undo").addEventListener("click", () => {
    state = R.undo(state); hinted = null; say("Dernier saut annulé."); render();
  });
  $("reset").addEventListener("click", () => {
    state = R.start(state.index); hinted = null;
    say("Tournée recommencée depuis la case de départ."); render();
  });
  next.addEventListener("click", () => {
    state = R.start(state.index + 1); hinted = null;
    say("Plateau suivant : " + R.levels[state.index].name + "."); render();
  });
  document.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
      e.preventDefault(); state = R.undo(state); hinted = null;
      say("Dernier saut annulé."); render();
    }
  });
  say("Touche une case en L pour faire sauter le cavalier. Vise les cases avec le moins de sorties !");
  render();
})();
