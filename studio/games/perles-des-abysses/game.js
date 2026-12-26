"use strict";
const api = window.Abysses;
const el = id => document.getElementById(id);
let state = api.start();

function draw(message = "") {
  const level = api.levels[state.index];
  el("left").textContent = state.oxygen;
  el("goal").textContent = "Perles : " + state.pearls + " / objectif " +
    level.target + " · profondeur : " + Math.max(0, state.row + 1) +
    " palier(s) · remontée : " + Math.max(0, api.surfaceCost(state)) + " d'oxygène.";
  const sea = el("sea");
  sea.replaceChildren();
  const surface = document.createElement("div");
  surface.className = "surface-row";
  for (let col = 0; col < api.COLS; col++) {
    const cell = document.createElement("span");
    cell.className = "surface-cell" + (state.row === -1 && col === state.col ? " here" : "");
    cell.textContent = state.row === -1 && col === state.col ? "⛵" : "~";
    cell.setAttribute("aria-hidden", "true");
    surface.append(cell);
  }
  sea.append(surface);
  const reachable = api.moves(state);
  level.grid.forEach((rowCells, row) => {
    const rowEl = document.createElement("div");
    rowEl.className = "sea-row";
    rowCells.forEach(([pearls, current], col) => {
      const visited = state.path.some(([r, c]) => r === row && c === col);
      const here = state.row === row && state.col === col;
      const canDive = row === state.row + 1 && reachable.includes(col);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "cell depth" + row + (visited ? " visited" : "") +
        (here ? " here" : "") + (canDive ? " reachable" : "");
      button.textContent = (here ? "🤿 " : "") + "●" + pearls +
        (current ? " " + "~".repeat(current) : "");
      button.setAttribute("aria-label", "Palier " + (row + 1) + ", colonne " +
        (col + 1) + " : " + pearls + " perle(s), courant " + current +
        ", coût " + api.cellCost(level, row, col) + " d'oxygène" +
        (here ? ". Tu es ici." : visited ? ". Déjà visitée." :
         canDive ? ". Toucher pour descendre." : ". Hors de portée."));
      button.disabled = !canDive;
      button.addEventListener("click", () => {
        const outcome = api.dive(state, col);
        state = outcome.state;
        draw(outcome.reason === "stranded"
          ? "Plus assez d'oxygène pour descendre ni remonter : la récolte est perdue."
          : "Palier " + (row + 1) + " : +" + pearls + " perle(s). " +
            (api.canSurface(state)
              ? "Tu peux encore remonter."
              : "Attention : la remontée dépasse ta réserve !"));
      });
      rowEl.append(button);
    });
    sea.append(rowEl);
  });
  el("undo").disabled = !state.history.length;
  el("surface").disabled = state.status !== "playing" || !api.canSurface(state);
  el("surface").textContent = state.row < 0
    ? "Remonter à la surface"
    : "Remonter (" + api.surfaceCost(state) + " d'oxygène)";
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Surface atteinte avec " + state.pearls + " perles : objectif dépassé, belle plongée !"
    : state.status === "lost"
      ? "Plongée perdue avec " + state.pearls + " perle(s) pour un objectif de " +
        level.target + ". Annule ou recommence."
      : message || "Choisis ta première descente : les perles profondes valent plus, mais le retour se paie.";
}
function reset(index = state.index) {
  state = api.start(index);
  el("level").value = String(index);
  draw();
}
api.levels.forEach((level, i) =>
  el("level").add(new Option((i + 1) + " · " + level.name, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => {
  state = api.undo(state); draw("Dernier pas annulé.");
});
el("surface").addEventListener("click", () => {
  const outcome = api.surface(state);
  state = outcome.state;
  draw(outcome.reason === "short"
    ? "Remontée réussie, mais la récolte est sous l'objectif."
    : "");
  if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus();
});
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.levels.length - 1) reset(state.index + 1);
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault();
    state = api.undo(state);
    draw("Dernier pas annulé.");
  }
});
reset();
