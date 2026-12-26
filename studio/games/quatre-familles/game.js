"use strict";
const api = window.QuatreFamilles;
const el = id => document.getElementById(id);
let state = api.start();

function draw(message = "") {
  const puzzle = api.puzzles[state.index];
  el("left").textContent = state.errors;
  el("goal").textContent = "Familles trouvées : " + state.found.length +
    "/4 · mots sélectionnés : " + state.selected.length + "/4.";
  const found = el("found");
  found.replaceChildren();
  state.found.forEach(g => {
    const box = document.createElement("div");
    box.className = "family g" + g;
    const title = document.createElement("strong");
    title.textContent = puzzle.groups[g].theme;
    const list = document.createElement("small");
    list.textContent = puzzle.groups[g].words.join(" · ");
    box.append(title, list);
    found.append(box);
  });
  const grid = el("grid");
  grid.replaceChildren();
  api.words(puzzle).forEach(word => {
    if (state.found.includes(api.groupOf(state, word))) return;
    const chosen = state.selected.includes(word);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "word" + (chosen ? " selected" : "");
    button.textContent = word;
    button.setAttribute("aria-pressed", chosen ? "true" : "false");
    button.setAttribute("aria-label", "Mot " + word +
      (chosen ? ", sélectionné. Toucher pour retirer" : ". Toucher pour sélectionner"));
    button.disabled = state.status !== "playing";
    button.addEventListener("click", () => {
      const outcome = api.toggle(state, word);
      if (outcome.reason === "full") {
        draw("Quatre mots déjà sélectionnés : valide ou retire-en un.");
        return;
      }
      if (outcome.reason === "refused") return;
      state = outcome.state;
      draw(state.selected.length === 4
        ? "Quatre mots choisis : valide la famille quand tu es prêt."
        : "Sélection : " + state.selected.join(", ") + ".");
    });
    grid.append(button);
  });
  el("undo").disabled = !state.history.length;
  el("submit").disabled = state.status !== "playing";
  el("next").hidden = state.status !== "won" || state.index === api.puzzles.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Les quatre familles sont retrouvées, thèmes compris. Bravo !"
    : state.status === "lost"
      ? "Quatre erreurs : les familles restent cachées. Recommence la grille."
      : message || "Sélectionne quatre mots qui partagent un thème.";
}
function reset(index = state.index) {
  state = api.start(index);
  el("level").value = String(index);
  draw();
}
api.puzzles.forEach((puzzle, i) =>
  el("level").add(new Option((i + 1) + " · " + puzzle.name, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => {
  state = api.undo(state); draw("Dernière sélection annulée.");
});
el("submit").addEventListener("click", () => {
  const outcome = api.submit(state);
  if (outcome.reason === "incomplete") {
    draw("Sélectionne exactement quatre mots avant de valider.");
    return;
  }
  state = outcome.state;
  if (outcome.reason === "found")
    draw("Famille trouvée : " +
      api.puzzles[state.index].groups[outcome.group].theme + " !");
  else if (outcome.reason === "one-away")
    draw("À un mot près : trois de ces mots partagent un thème. Erreurs restantes : " +
      state.errors + ".");
  else if (outcome.reason === "wrong")
    draw("Ce n'est pas une famille. Erreurs restantes : " + state.errors + ".");
  else draw();
  if (state.status !== "playing") (el("next").hidden ? el("reset") : el("next")).focus();
});
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.puzzles.length - 1) reset(state.index + 1);
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault();
    state = api.undo(state);
    draw("Dernière sélection annulée.");
  }
});
reset();
