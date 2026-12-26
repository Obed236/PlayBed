(function () {
  "use strict";
  const R = window.Tours;
  const $ = id => document.getElementById(id);
  const select = $("level"), gridEl = $("grid"), info = $("info"),
        result = $("result"), left = $("left"), goal = $("goal"), next = $("next");
  R.levels.forEach((level, i) => {
    const o = document.createElement("option");
    o.value = i; o.textContent = (i + 1) + ". " + level.name + " (" + level.size + "×" + level.size + ")";
    select.appendChild(o);
  });
  let state = R.start(0), hinted = null, renderedIndex = -1, cells = [];
  function say(msg) { info.textContent = msg; }
  // Build once per level; subsequent actions update the same native buttons.
  function build(level) {
    const n = level.size;
    renderedIndex = state.index;
    cells = [];
    gridEl.style.gridTemplateColumns = "20px repeat(" + n + ", minmax(44px, 1fr)) 20px";
    gridEl.replaceChildren();
    const clue = v => { const d = document.createElement("div"); d.className = "clue"; d.textContent = v; d.setAttribute("aria-hidden", "true"); return d; };
    const corner = () => clue("");
    gridEl.appendChild(corner());
    level.top.forEach(v => gridEl.appendChild(clue(v)));
    gridEl.appendChild(corner());
    for (let r = 0; r < n; r++) {
      gridEl.appendChild(clue(level.left[r]));
      const row = [];
      for (let c = 0; c < n; c++) {
        const b = document.createElement("button");
        b.type = "button";
        b.dataset.r = r; b.dataset.c = c;
        const bar = document.createElement("span"); bar.className = "bar";
        const num = document.createElement("span"); num.className = "num";
        b.append(bar, num);
        b.addEventListener("click", () => act(R.cycle(state, r, c), b));
        row.push({b, bar, num});
        gridEl.appendChild(b);
      }
      cells.push(row);
      gridEl.appendChild(clue(level.right[r]));
    }
    gridEl.appendChild(corner());
    level.bottom.forEach(v => gridEl.appendChild(clue(v)));
    gridEl.appendChild(corner());
  }
  function focusFirst() { cells[0][0].b.focus(); }
  function render() {
    const level = R.levels[state.index], n = level.size;
    if (renderedIndex !== state.index) build(level);
    select.value = state.index;
    left.textContent = R.MAX_CHECKS - state.checks;
    goal.textContent = "Hauteurs de 1 à " + n + ", chacune une fois par ligne et par colonne. Les nombres au bord comptent les immeubles visibles depuis ce côté.";
    result.dataset.state = state.status;
    next.hidden = !(state.status === "won" && state.index + 1 < R.levels.length);
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
      const v = state.grid[r][c], {b, bar, num} = cells[r][c];
      b.className = "cell" + (v ? "" : " empty") +
        (hinted && hinted.r === r && hinted.c === c ? " hinted" : "");
      b.setAttribute("aria-label", "Ligne " + (r + 1) + ", colonne " + (c + 1) +
        (v ? ", hauteur " + v : ", case vide") +
        ". Indices : " + level.left[r] + " à gauche, " + level.right[r] +
        " à droite, " + level.top[c] + " en haut, " + level.bottom[c] + " en bas.");
      bar.style.height = v ? (18 + v * 14) + "%" : "0%";
      num.textContent = v || "·";
      b.disabled = state.status !== "playing";
    }
  }
  function act(out, cell = null) {
    if (out.reason === "refused") return;
    state = out.state; hinted = null;
    if (out.reason === "won") say("Ville terminée : chaque hauteur est unique par ligne et par colonne, et toutes les silhouettes correspondent. Bravo !");
    else if (out.reason === "lost") say("Trois validations ratées : la grille est perdue. Annule un coup ou recommence pour retenter.");
    else if (out.reason === "wrong") say("Pas encore : la grille est incomplète ou un indice ne correspond pas. Il reste " + (R.MAX_CHECKS - state.checks) + " validation(s).");
    render();
    if (state.status !== "playing") {
      // A solved last cell becomes disabled, so move focus to a valid control.
      if (cell || out.reason === "lost") (next.hidden ? $("undo") : next).focus();
    } else if (cell) cell.focus();
  }
  select.addEventListener("change", () => {
    state = R.start(Number(select.value)); hinted = null;
    say("Nouvelle grille : touche une case pour faire défiler la hauteur de l'immeuble.");
    render();
  });
  $("check").addEventListener("click", () => act(R.check(state)));
  $("hint").addEventListener("click", () => {
    const h = R.hint(state);
    if (!h) {
      say(state.status === "playing" ? "Aucun indice à donner : la grille est déjà conforme." : "La grille est terminée. Annule ou recommence.");
      return;
    }
    hinted = h;
    say("Indice : ligne " + (h.r + 1) + ", colonne " + (h.c + 1) +
        ", l'immeuble fait " + h.value + " étage(s). La case est entourée en jaune.");
    render();
  });
  function undo() {
    if (!state.history.length) { say("Aucun coup à annuler."); return; }
    const wasNext = document.activeElement === next;
    state = R.undo(state); hinted = null;
    say("Dernier coup annulé."); render();
    if (wasNext && next.hidden) focusFirst();
  }
  $("undo").addEventListener("click", undo);
  $("reset").addEventListener("click", () => {
    state = R.start(state.index); hinted = null;
    say("Grille recommencée : toutes les cases sont vides."); render();
  });
  next.addEventListener("click", () => {
    if (state.status !== "won" || state.index + 1 >= R.levels.length) return;
    state = R.start(state.index + 1); hinted = null;
    say("Grille suivante : " + R.levels[state.index].name + "."); render(); focusFirst();
  });
  document.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && e.target !== select) {
      e.preventDefault(); undo(); return;
    }
    const cell = document.activeElement;
    if (!cell || !cell.classList.contains("cell") || !gridEl.contains(cell)) return;
    const r = Number(cell.dataset.r), c = Number(cell.dataset.c);
    const arrows = { ArrowUp: [-1,0], ArrowDown: [1,0], ArrowLeft: [0,-1], ArrowRight: [0,1] };
    if (arrows[e.key]) {
      e.preventDefault();
      const [dr,dc] = arrows[e.key], target = cells[r+dr]?.[c+dc]?.b;
      if (target && !target.disabled) target.focus();
    } else if (/^[0-9]$/.test(e.key)) { e.preventDefault(); act(R.setCell(state,r,c,Number(e.key)),cell); }
    else if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); act(R.setCell(state,r,c,0),cell); }
  });
  say("Touche une case pour faire défiler la hauteur de l'immeuble, puis valide quand la ville te semble juste.");
  render();
})();
