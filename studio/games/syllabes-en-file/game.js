"use strict";
const api = window.Syllabes;
const el = id => document.getElementById(id);
let state = api.start();
function draw(message = "") {
  const round = api.rounds[state.index];
  const tiles = api.tilesOf(round);
  el("left").textContent = api.MAX_ERRORS - state.errors;
  el("goal").textContent = "« " + round.clue + " » · syllabes placées : " +
    state.placed.length + " / " + round.syllables.length +
    " · erreurs : " + state.errors + " / " + api.MAX_ERRORS + ".";
  el("word").textContent = state.placed.length
    ? state.placed.map(i => tiles[i].text).join(" · ") +
      (state.status === "won" ? "  →  " + api.wordOf(round) : " · …")
    : "Le mot se construira ici, syllabe après syllabe.";
  const grid = el("grid"); grid.replaceChildren();
  tiles.forEach((tile, i) => {
    const placed = state.placed.includes(i);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "tile" + (placed ? " placed" : "");
    button.textContent = tile.text;
    button.setAttribute("aria-label", "Syllabe " + tile.text +
      (placed ? ", déjà placée" : ". Toucher pour la placer à la suite."));
    button.disabled = placed || state.status !== "playing";
    button.addEventListener("click", () => {
      const outcome = api.pick(state, i); state = outcome.state;
      draw(outcome.reason === "wrong"
        ? "« " + tile.text + " » n'est pas la syllabe suivante. Plus que " +
          (api.MAX_ERRORS - state.errors) + " erreur(s) permise(s)."
        : outcome.reason === "placed"
          ? "« " + tile.text + " » en place. À la suivante !" : "");
      if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus();
    });
    grid.append(button);
  });
  el("undo").disabled = !state.history.length;
  el("hint").disabled = state.status !== "playing";
  el("next").hidden = state.status !== "won" || state.index === api.rounds.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Mot trouvé : " + api.wordOf(round) + " ! Les syllabes sont en file."
    : state.status === "lost"
      ? "Trois erreurs : le mot était " + api.wordOf(round) +
        ". Annule un coup ou recommence la manche."
      : message || "Touche les syllabes dans l'ordre du mot. Attention aux leurres !";
}
function reset(index = state.index) {
  state = api.start(index); el("level").value = String(index); draw();
}
api.rounds.forEach((_, i) =>
  el("level").add(new Option("Manche " + (i + 1), i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => { state = api.undo(state); draw("Dernier coup annulé."); });
el("hint").addEventListener("click", () => {
  const next = api.hint(state);
  if (next) draw("Indice sans pénalité : la prochaine syllabe est « " + next + " ».");
});
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.rounds.length - 1) reset(state.index + 1);
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault(); state = api.undo(state); draw("Dernier coup annulé.");
  }
});
reset();
