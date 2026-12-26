"use strict";
const api = window.Fabrique;
const el = id => document.getElementById(id);
let state = api.start();

function draw(message = "") {
  const level = api.levels[state.index];
  el("left").textContent = state.attempts;
  el("clue").textContent = "Définition : " + level.clue;
  const built = el("built");
  built.replaceChildren();
  state.chosen.forEach((part, slot) => {
    const box = document.createElement("span");
    box.className = "part" + (part ? " filled" : "") +
      (state.hinted.includes(slot) ? " hinted" : "");
    box.textContent = part || "···";
    box.setAttribute("aria-label", api.SLOT_NAMES[slot] + " : " + (part || "à choisir"));
    built.append(box);
  });
  const slots = el("slots");
  slots.replaceChildren();
  level.options.forEach((options, slot) => {
    const group = document.createElement("div");
    group.className = "slot";
    const label = document.createElement("span");
    label.className = "eyebrow";
    label.id = "slot-label-" + slot;
    label.textContent = api.SLOT_NAMES[slot];
    const row = document.createElement("div");
    row.className = "options";
    row.setAttribute("role", "group");
    row.setAttribute("aria-labelledby", label.id);
    options.forEach(part => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "option" + (state.chosen[slot] === part ? " selected" : "");
      button.textContent = part;
      button.setAttribute("aria-pressed", state.chosen[slot] === part ? "true" : "false");
      button.setAttribute("aria-label", api.SLOT_NAMES[slot] + " : " + part);
      button.disabled = state.status !== "playing";
      button.addEventListener("click", () => {
        const outcome = api.choose(state, slot, part);
        if (outcome.reason === "chosen") {
          state = outcome.state;
          draw();
        }
      });
      row.append(button);
    });
    group.append(label, row);
    slots.append(group);
  });
  el("undo").disabled = !state.history.length;
  el("hint").disabled = state.status !== "playing";
  el("validate").disabled = state.status !== "playing";
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  const builtWord = api.word(state);
  el("info").textContent = state.status === "won"
    ? "Mot fabriqué : « " + level.target + " » — " + level.parts.join(" + ") + "."
    : state.status === "lost"
      ? "Trois validations ratées. Annule ou recommence ce mot."
      : message || (builtWord
        ? "Tu as fabriqué « " + builtWord + " ». Valide si la définition correspond."
        : "Choisis une pièce par emplacement pour fabriquer le mot.");
}
function reset(index = state.index) {
  state = api.start(index);
  el("level").value = String(index);
  draw();
}
api.levels.forEach((level, i) =>
  el("level").add(new Option("Mot " + (i + 1), i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => {
  state = api.undo(state); draw("Dernier choix annulé.");
});
el("hint").addEventListener("click", () => {
  const outcome = api.hint(state);
  state = outcome.state;
  draw(outcome.slot === null
    ? "Toutes les pièces sont déjà les bonnes : valide ton mot."
    : "Indice : la pièce « " + api.levels[state.index].parts[outcome.slot] +
      " » va dans l'emplacement " + api.SLOT_NAMES[outcome.slot].toLowerCase() + ".");
});
el("validate").addEventListener("click", () => {
  const outcome = api.validate(state);
  state = outcome.state;
  if (outcome.reason === "incomplete")
    draw("Il manque une pièce : choisis un début, une racine et une fin.");
  else if (outcome.reason === "wrong")
    draw("Ce mot ne répond pas à la définition. Validations restantes : " +
      state.attempts + ".");
  else draw();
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
    draw("Dernier choix annulé.");
  }
});
reset();
