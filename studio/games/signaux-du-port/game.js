"use strict";
const api = window.Signaux;
const el = id => document.getElementById(id);
let state = api.start();
const lamps = Array.from({length: api.SIZE * api.SIZE}, (_, cell) => {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "lamp";
  const bulb = document.createElement("span");
  bulb.className = "bulb";
  bulb.setAttribute("aria-hidden", "true");
  button.append(bulb);
  button.addEventListener("click", () => touch(cell));
  button.addEventListener("keydown", event => {
    const row = Math.floor(cell / api.SIZE), col = cell % api.SIZE;
    const directions = {ArrowUp: [-1,0], ArrowDown: [1,0], ArrowLeft: [0,-1], ArrowRight: [0,1]};
    if (!directions[event.key] || event.ctrlKey || event.altKey || event.metaKey) return;
    event.preventDefault();
    const [dr,dc] = directions[event.key];
    const nr = row + dr, nc = col + dc;
    if (nr >= 0 && nr < api.SIZE && nc >= 0 && nc < api.SIZE) lamps[nr * api.SIZE + nc].focus();
  });
  el("grid").append(button);
  return button;
});
function draw(message = "") {
  const level = api.levels[state.index];
  el("left").textContent = level.budget - state.presses;
  el("goal").textContent = "Lampes allumées : " + api.litCount(state) +
    " / 16 · touches : " + state.presses + " / " + level.budget + ".";
  state.lamps.forEach((on, cell) => {
    const row = Math.floor(cell / api.SIZE) + 1, col = cell % api.SIZE + 1;
    const button = lamps[cell];
    button.classList.toggle("on", Boolean(on));
    button.setAttribute("aria-label", "Lampe ligne " + row + ", colonne " + col +
      (on ? ", allumée" : ", éteinte") + ".");
    button.setAttribute("aria-pressed", String(Boolean(on)));
    button.disabled = state.status !== "playing";
  });
  el("undo").disabled = !state.history.length;
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Les seize lampes brillent en " + state.presses + " touche" + (state.presses === 1 ? "" : "s") + ". " +
      (state.index === api.levels.length - 1 ? "Dernier quai réussi !" : "Quai réussi !")
    : state.status === "lost"
      ? "Budget épuisé avec " + api.litCount(state) +
        " lampes allumées. Annule un coup ou recommence le quai."
      : message || "Touche une lampe : sa ligne et sa colonne s'inversent. Vise les seize lampes allumées.";
}
function touch(cell) {
  const outcome = api.press(state, cell);
  if (outcome.reason === "refused") return;
  state = outcome.state;
  const row = Math.floor(cell / api.SIZE) + 1, col = cell % api.SIZE + 1;
  draw(outcome.reason === "pressed" ? "Ligne " + row + " et colonne " + col +
    " inversées : " + api.litCount(state) + " lampes allumées." : "");
  if (state.status === "lost") el("undo").focus();
  else if (state.status === "won") (el("next").hidden ? el("reset") : el("next")).focus();
}
function reset(index = state.index, focusGrid = false) {
  state = api.start(index); el("level").value = String(index); draw();
  if (focusGrid) lamps[0].focus();
}
function undo() {
  if (!state.history.length) return;
  const active = document.activeElement;
  state = api.undo(state);
  draw("Dernière touche annulée. Une touche récupérée.");
  if ((active === el("undo") && el("undo").disabled) || active === el("next")) lamps[0].focus();
}
api.levels.forEach((level, i) =>
  el("level").add(new Option((i + 1) + " · " + level.name, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset(state.index, true));
el("undo").addEventListener("click", undo);
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.levels.length - 1) reset(state.index + 1, true);
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && !event.altKey && !event.shiftKey &&
      event.key.toLowerCase() === "z" && !event.target.closest("input,textarea,select,[contenteditable]")) {
    if (state.history.length) { event.preventDefault(); undo(); }
  }
});
reset();
