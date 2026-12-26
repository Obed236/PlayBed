"use strict";
const api = window.Jardins;
const el = id => document.getElementById(id);
const NAMES = ["source", "soleil", "feuille", "pierre", "braise"];
const MARKS = ["●", "▲", "■", "◆", "✦"];
const grid = el("grid");
let state = api.start();
let rotation = 0;
let cells = [];

function tileElement(tile) {
  const box = document.createElement("span");
  box.className = "tile";
  tile.forEach((color, edge) => {
    const band = document.createElement("i");
    band.className = "edge e" + edge + " c" + color;
    band.textContent = MARKS[color];
    band.setAttribute("aria-hidden", "true");
    box.append(band);
  });
  const heart = document.createElement("i");
  heart.className = "heart";
  heart.setAttribute("aria-hidden", "true");
  box.append(heart);
  return box;
}
function describe(tile) {
  return "nord " + NAMES[tile[0]] + ", est " + NAMES[tile[1]] +
    ", sud " + NAMES[tile[2]] + ", ouest " + NAMES[tile[3]];
}
function frameStrip(id, values) {
  const strip = el(id);
  strip.replaceChildren();
  values.forEach(color => {
    const cell = document.createElement("span");
    cell.className = "frame-cell c" + color;
    cell.textContent = MARKS[color];
    strip.append(cell);
  });
}
function buildGrid() {
  const level = api.levels[state.index];
  frameStrip("frame-north", level.frame.north);
  frameStrip("frame-south", level.frame.south);
  frameStrip("frame-west", level.frame.west);
  frameStrip("frame-east", level.frame.east);
  document.querySelector(".grid-wrap").dataset.cols = String(level.cols);
  grid.setAttribute("aria-label", "Terrasse de " + level.rows + " lignes et " + level.cols + " colonnes");
  cells = [];
  grid.replaceChildren();
  for (let cell = 0; cell < level.cols * level.rows; cell++) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "cell";
    button.addEventListener("click", () => act(cell));
    cells.push(button);
    grid.append(button);
  }
}
function edgeRequirements(level,cell) {
  const x=cell%level.cols,y=Math.floor(cell/level.cols);
  const borders=[];
  if(y===0)borders.push("nord "+NAMES[level.frame.north[x]]);
  if(x===level.cols-1)borders.push("est "+NAMES[level.frame.east[y]]);
  if(y===level.rows-1)borders.push("sud "+NAMES[level.frame.south[x]]);
  if(x===0)borders.push("ouest "+NAMES[level.frame.west[y]]);
  const adjacent=[[y>0,cell-level.cols,2,"nord"],[x<level.cols-1,cell+1,3,"est"],[y<level.rows-1,cell+level.cols,0,"sud"],[x>0,cell-1,1,"ouest"]];
  for(const [inside,index,edge,direction] of adjacent) {
    if(inside&&state.board[index])borders.push(direction+" "+NAMES[state.board[index][edge]]);
  }
  return borders.length ? ". Bords imposés : "+borders.join(", ") : "";
}
function draw(message = "", placedCell = -1, rotating=false) {
  const level = api.levels[state.index];
  el("score").textContent = api.score(state);
  el("progress").max=level.queue.length;el("progress").value=state.next;
  const current = el("current");
  current.replaceChildren();
  if (state.next < level.queue.length) {
    const tile = api.rotated(level.queue[state.next], rotation);
    current.append(tileElement(tile));
    if(rotating) current.firstChild.classList.add("rotating");
    current.setAttribute("aria-label", "Parcelle à poser : " + describe(tile));
    el("queue").textContent = "Parcelle " + (state.next + 1) + " sur " + level.queue.length;
  } else {
    current.setAttribute("aria-label", "Plus aucune parcelle à poser");
    el("queue").textContent = "File terminée";
  }
  cells.forEach((button, cell) => {
    const placed = state.board[cell];
    const row = Math.floor(cell / level.cols) + 1, col = cell % level.cols + 1;
    button.replaceChildren();
    button.classList.toggle("filled", Boolean(placed));
    button.classList.toggle("newly-placed",cell===placedCell);
    if (placed) button.append(tileElement(placed));
    const legal = !placed && state.status === "playing" &&
      [0, 1, 2, 3].some(r => api.placementScore(state, cell, r) >= 0);
    const ready=legal&&api.placementScore(state,cell,rotation)>=0;
    button.classList.toggle("legal", legal);
    button.classList.toggle("ready",ready);
    button.classList.toggle("needs-turn",legal&&!ready);
    button.disabled = Boolean(placed) || state.status !== "playing";
    button.setAttribute("aria-label", "Ligne " + row + ", colonne " + col + (placed
      ? " : parcelle posée, " + describe(placed)
      : ready ? " : pose possible dans cette orientation" : legal ? " : pose possible après rotation" : " : case libre") + edgeRequirements(level,cell));
  });
  el("rotate").disabled = state.status !== "playing";
  el("undo").disabled = !state.history.length;
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? (state.index === api.levels.length - 1 ? "Dernière terrasse complétée !" : "Terrasse complétée !") +
      " Score : " + api.score(state) + " points."
    : state.status === "lost"
      ? "La parcelle en main ne trouve plus sa place. Annule un coup ou recommence la terrasse."
      : message || "Choisis une case marquée d’un point. Les tirets signalent une pose possible après rotation.";
}
function act(cell) {
  if(state.status!=="playing" || state.board[cell])return;
  const outcome = api.place(state, cell, rotation);
  if (outcome.reason === "refused") {
    draw("Pose refusée : un bord contredit un voisin ou la bordure, ou la case ne touche pas encore le jardin.");
    return;
  }
  state = outcome.state;
  rotation = 0;
  draw(outcome.matched > 1 ? "Belle jonction : " + outcome.matched + " bords assortis d’un coup." : "",cell);
  if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus();
}
function reset(index = state.index) {
  state = api.start(index);
  rotation = 0;
  el("level").value = String(index);
  buildGrid();
  draw();
}
api.levels.forEach((level, i) =>
  el("level").add(new Option("Terrasse " + (i + 1) + " · " + level.cols + "×" + level.rows, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
function rotate() {
  if(state.status!=="playing")return;
  rotation=(rotation+1)%4;draw("",-1,true);
}
function undo() {
  if(!state.history.length)return;
  const last=state.history[state.history.length-1];
  state=api.undo(state);rotation=last.rotation;draw("Dernière parcelle retirée.");
  cells[last.cell].focus();
}
el("rotate").addEventListener("click",rotate);
el("undo").addEventListener("click",undo);
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.levels.length - 1) reset(state.index + 1);
});
document.addEventListener("keydown", event => {
  if (event.target.closest("select,input,textarea,[contenteditable]")) return;
  if (event.repeat && ["r","R","Enter"," ","z","Z"].includes(event.key)) {event.preventDefault();return;}
  if ((event.key === "r" || event.key === "R") && !event.ctrlKey && !event.metaKey && !event.altKey) {
    event.preventDefault();rotate();
  } else if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z")) {
    event.preventDefault();
    undo();
  }
});
reset();
