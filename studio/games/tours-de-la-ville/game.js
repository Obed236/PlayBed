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
  let state = R.start(0), hinted = null;
  function say(msg) { info.textContent = msg; }
  function render() {
    const level = R.levels[state.index], n = level.size;
    select.value = state.index;
    left.textContent = R.MAX_CHECKS - state.checks;
    goal.textContent = "Hauteurs de 1 à " + n + ", chacune une fois par ligne et par colonne. Les nombres au bord comptent les immeubles visibles depuis ce côté.";
    result.dataset.state = state.status;
    next.hidden = !(state.status === "won" && state.index + 1 < R.levels.length);
    gridEl.style.gridTemplateColumns = "20px repeat(" + n + ", minmax(44px, 1fr)) 20px";
    gridEl.innerHTML = "";
    const clue = v => { const d = document.createElement("div"); d.className = "clue"; d.textContent = v; d.setAttribute("aria-hidden", "true"); return d; };
    const corner = () => { const d = document.createElement("div"); d.className = "clue"; return d; };
    gridEl.appendChild(corner());
    level.top.forEach(v => gridEl.appendChild(clue(v)));
    gridEl.appendChild(corner());
    for (let r = 0; r < n; r++) {
      gridEl.appendChild(clue(level.left[r]));
      for (let c = 0; c < n; c++) {
        const v = state.grid[r][c];
        const b = document.createElement("button");
        b.type = "button";
        b.className = "cell" + (v ? "" : " empty") +
          (hinted && hinted.r === r && hinted.c === c ? " hinted" : "");
        b.dataset.r = r; b.dataset.c = c;
        b.setAttribute("aria-label", "Ligne " + (r + 1) + ", colonne " + (c + 1) +
          (v ? ", hauteur " + v : ", case vide") +
          ". Indices : " + level.left[r] + " à gauche, " + level.right[r] +
          " à droite, " + level.top[c] + " en haut, " + level.bottom[c] + " en bas.");
        const bar = document.createElement("span");
        bar.className = "bar";
        bar.style.height = v ? (18 + v * 14) + "%" : "0%";
        const num = document.createElement("span");
        num.className = "num"; num.textContent = v || "·";
        b.append(bar, num);
        b.disabled = state.status !== "playing";
        b.addEventListener("click", () => act(R.cycle(state, r, c)));
        gridEl.appendChild(b);
      }
      gridEl.appendChild(clue(level.right[r]));
    }
    gridEl.appendChild(corner());
    level.bottom.forEach(v => gridEl.appendChild(clue(v)));
    gridEl.appendChild(corner());
  }
  function act(out) {
    if (out.reason === "refused") return;
    state = out.state;
    if (out.reason === "won") say("Ville terminée : chaque hauteur est unique par ligne et par colonne, et toutes les silhouettes correspondent. Bravo !");
    else if (out.reason === "lost") say("Trois validations ratées : la grille est perdue. Annule un coup ou recommence pour retenter.");
    else if (out.reason === "wrong") say("Pas encore : la grille est incomplète ou un indice ne correspond pas. Il reste " + (R.MAX_CHECKS - state.checks) + " validation(s).");
    render();
  }
  select.addEventListener("change", () => {
    state = R.start(Number(select.value)); hinted = null;
    say("Nouvelle grille : touche une case pour faire défiler la hauteur de l'immeuble.");
    render();
  });
  $("check").addEventListener("click", () => act(R.check(state)));
  $("hint").addEventListener("click", () => {
    const h = R.hint(state);
    if (!h) { say("Aucun indice à donner : la grille est déjà conforme."); return; }
    hinted = h;
    say("Indice : ligne " + (h.r + 1) + ", colonne " + (h.c + 1) +
        ", l'immeuble fait " + h.value + " étage(s). La case est entourée en jaune.");
    render();
  });
  $("undo").addEventListener("click", () => {
    state = R.undo(state); say("Dernier coup annulé."); render();
  });
  $("reset").addEventListener("click", () => {
    state = R.start(state.index); hinted = null;
    say("Grille recommencée : toutes les cases sont vides."); render();
  });
  next.addEventListener("click", () => {
    state = R.start(state.index + 1); hinted = null;
    say("Grille suivante : " + R.levels[state.index].name + "."); render();
  });
  document.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
      e.preventDefault(); state = R.undo(state); say("Dernier coup annulé."); render(); return;
    }
    const cell = document.activeElement;
    if (!cell || !cell.classList.contains("cell")) return;
    const r = Number(cell.dataset.r), c = Number(cell.dataset.c);
    if (/^[0-9]$/.test(e.key)) { e.preventDefault(); act(R.setCell(state, r, c, Number(e.key))); }
    else if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); act(R.setCell(state, r, c, 0)); }
  });
  say("Touche une case pour faire défiler la hauteur de l'immeuble, puis valide quand la ville te semble juste.");
  render();
})();
