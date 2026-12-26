"use strict";
const api = window.Signaux;
const el = id => document.getElementById(id);
let state = api.start();
function draw(message = "") {
  const level = api.levels[state.index];
  el("left").textContent = level.budget - state.presses;
  el("goal").textContent = "Lampes allumées : " + api.litCount(state) +
    " / 16 · touches : " + state.presses + " / " + level.budget + ".";
  const grid = el("grid"); grid.replaceChildren();
  state.lamps.forEach((on, cell) => {
    const row = Math.floor(cell / api.SIZE) + 1, col = cell % api.SIZE + 1;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "lamp" + (on ? " on" : "");
    button.textContent = on ? "●" : "○";
    button.setAttribute("aria-label", "Lampe ligne " + row + ", colonne " + col +
      (on ? ", allumée" : ", éteinte") +
      ". Toucher inverse la ligne " + row + " et la colonne " + col + ".");
    button.setAttribute("aria-pressed", String(Boolean(on)));
    button.disabled = state.status !== "playing";
    button.addEventListener("click", () => {
      const outcome = api.press(state, cell); state = outcome.state;
      draw(outcome.reason === "pressed"
        ? "Ligne " + row + " et colonne " + col + " inversées : " +
          api.litCount(state) + " lampes allumées." : "");
      if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus();
    });
    grid.append(button);
  });
  el("undo").disabled = !state.history.length;
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Les seize lampes brillent en " + state.presses + " touches : le port est guidé !"
    : state.status === "lost"
      ? "Budget de touches épuisé avec " + api.litCount(state) +
        " lampes allumées. Annule un coup ou recommence le quai."
      : message || "Touche une lampe : sa ligne et sa colonne s'inversent. Vise les seize lampes allumées.";
}
function reset(index = state.index) {
  state = api.start(index); el("level").value = String(index); draw();
}
api.levels.forEach((level, i) =>
  el("level").add(new Option((i + 1) + " · " + level.name, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => { state = api.undo(state); draw("Dernière touche annulée."); });
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.levels.length - 1) reset(state.index + 1);
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault(); state = api.undo(state); draw("Dernière touche annulée.");
  }
});
reset();
