"use strict";
const api = window.Abysses;
const el = id => document.getElementById(id);
let state = api.start();

function draw(message = "") {
  const level = api.levels[state.index];
  el("left").textContent = state.oxygen;
  el("goal").textContent = "Perles : " + state.pearls + " / " + level.target +
    " · palier " + (state.returned ? "surface" : Math.max(0, state.row + 1) + "/6") +
    " · retour : " + (state.returned ? 0 : api.surfaceCost(state)) + " unités";
  const reserve=document.querySelector(".reserve");
  reserve.setAttribute("aria-valuemax",level.oxygen);reserve.setAttribute("aria-valuenow",state.oxygen);
  reserve.firstElementChild.style.width=(100*state.oxygen/level.oxygen)+"%";
  reserve.dataset.warning=state.status==="lost"&&!state.returned||state.status==="playing"&&state.oxygen-api.surfaceCost(state)<=3?"yes":"no";
  const sea = el("sea");
  sea.replaceChildren();
  const surface = document.createElement("div");
  surface.className = "surface-row";
  for (let col = 0; col < api.COLS; col++) {
    const cell = document.createElement("span");
    cell.className = "surface-cell" + ((state.row === -1 || state.returned) && col === (state.returned ? 2 : state.col) ? " here" : "");
    cell.innerHTML = "<span></span>";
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
      const here = !state.returned && state.row === row && state.col === col;
      const canDive = row === state.row + 1 && reachable.includes(col);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "cell depth" + row + (visited ? " visited" : "") +
        (here ? " here" : "") + (canDive ? " reachable" : "");
      button.dataset.row=String(row);button.dataset.col=String(col);
      button.innerHTML='<span class="pearls"><i aria-hidden="true"></i><b></b></span><small></small>';
      button.querySelector("b").textContent=String(pearls);
      button.querySelector("small").textContent="−"+api.cellCost(level,row,col);
      if(here)button.dataset.active="yes";
      if(canDive&&state.oxygen-api.cellCost(level,row,col)<row+1){button.dataset.danger="yes";button.querySelector("small").textContent+=" !";}
      button.setAttribute("aria-label", "Palier " + (row + 1) + ", colonne " +
        (col + 1) + " : " + pearls + " perle(s), courant " + current +
        ", coût " + api.cellCost(level, row, col) + " d'oxygène" +
        (here ? ". Tu es ici." : visited ? ". Déjà visitée." :
         canDive ? (button.dataset.danger==="yes" ? ". Réserve insuffisante pour le retour après ce choix." : ". Toucher pour descendre.") : ". Hors de portée."));
      button.disabled = !canDive;
      button.addEventListener("click", () => descend(col));
      rowEl.append(button);
    });
    sea.append(rowEl);
  });
  el("undo").disabled = !state.history.length;
  el("surface").disabled = state.status !== "playing" || !api.canSurface(state);
  el("surface").textContent = state.returned ? "Surface atteinte" : state.status==="lost" ? "Retour impossible" : state.row < 0
    ? "Remonter à la surface"
    : "Remonter (" + api.surfaceCost(state) + " d'oxygène)";
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Victoire ! Surface atteinte avec " + state.pearls + " perles sur " + level.target + "."
    : state.status === "lost"
      ? state.returned ? "Défaite : surface atteinte avec " + state.pearls + " perles sur " + level.target + "."
        : "Défaite : réserve insuffisante pour remonter. Les " + state.pearls + " perles ne sont pas récoltées."
      : message || "Choisis ta première descente : les perles profondes valent plus, mais le retour se paie.";
}
function descend(col) {
  const outcome=api.dive(state,col);
  if(outcome.reason==="refused")return;
  state=outcome.state;
  draw("Palier "+(state.row+1)+" : "+state.pearls+" perles. Retour : "+api.surfaceCost(state)+" unités.");
  if(state.status!== "playing")el("undo").focus({preventScroll:true});
  else {
    const target=el("sea").querySelector('[data-col="'+col+'"]:enabled')||el("sea").querySelector("button:enabled")||el("surface");
    target.focus({preventScroll:true});
  }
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
  if(!state.history.length)return;
  state = api.undo(state); draw("Dernier pas annulé.");
  if(el("undo").disabled)el("sea").querySelector("button:enabled")?.focus({preventScroll:true});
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
  if (state.status === "won" && state.index < api.levels.length - 1) {reset(state.index + 1);el("sea").querySelector("button:enabled").focus({preventScroll:true});}
});
document.addEventListener("keydown", event => {
  if (!event.ctrlKey&&!event.metaKey&&!event.altKey&&!event.repeat&&!event.target.closest("input,textarea,select,[contenteditable]")) {
    if(/^[1-5]$/.test(event.key)){event.preventDefault();descend(Number(event.key)-1);return;}
    if(event.key.toLowerCase()==="r"){event.preventDefault();el("surface").click();return;}
  }
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault();
    if(!state.history.length)return;
    state = api.undo(state);
    draw("Dernier pas annulé.");
    (el("sea").querySelector("button:enabled")||el("surface")).focus({preventScroll:true});
  }
});
reset();
