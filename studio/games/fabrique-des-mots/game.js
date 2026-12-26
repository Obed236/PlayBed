"use strict";
const api = window.Fabrique;
const el = id => document.getElementById(id);
let state = api.start();
let buttons = [];
const pieces = [];

function buildBoard() {
  const built = el("built");
  built.replaceChildren();
  pieces.length = 0;
  api.SLOT_NAMES.forEach((name, slot) => {
    const box = document.createElement("div");
    box.className = "part";
    box.dataset.slot = slot;
    const label = document.createElement("small");
    label.textContent = name;
    const value = document.createElement("strong");
    const note = document.createElement("span");
    note.className = "part-note";
    box.append(label, value, note);
    built.append(box);
    pieces.push({box, value, note});
  });
  const slots = el("slots");
  slots.replaceChildren();
  buttons = state.options.map((options, slot) => {
    const group = document.createElement("div");
    group.className = "slot";
    group.dataset.slot = slot;
    const label = document.createElement("span");
    label.className = "slot-title";
    label.id = "slot-label-" + slot;
    label.textContent = api.SLOT_NAMES[slot];
    const row = document.createElement("div");
    row.className = "options";
    row.setAttribute("role", "group");
    row.setAttribute("aria-labelledby", label.id);
    const entries = options.map(part => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "option";
      button.dataset.part = part;
      button.dataset.slot = slot;
      button.textContent = part;
      button.setAttribute("aria-label", api.SLOT_NAMES[slot] + " : " + part);
      button.addEventListener("click", () => {
        const outcome = api.choose(state, slot, part);
        if (outcome.reason !== "chosen") return;
        state = outcome.state;
        draw("", slot);
      });
      row.append(button);
      return {button, part};
    });
    group.append(label, row);
    slots.append(group);
    return entries;
  });
}

function draw(message = "", animatedSlot = -1) {
  const level = api.levels[state.index];
  el("left").textContent = state.attempts;
  el("attempt-progress").value = state.attempts;
  el("clue").textContent = level.clue;
  state.chosen.forEach((part, slot) => {
    const {box, value, note} = pieces[slot];
    box.className = "part" + (part ? " filled" : "") +
      (state.hinted.includes(slot) ? " hinted" : "");
    value.textContent = part || "···";
    note.textContent = state.hinted.includes(slot) ? "Indice" : part ? "Choisi" : "À choisir";
    if (slot === animatedSlot) {
      void box.offsetWidth;
      box.classList.add("inserted");
    }
  });
  buttons.forEach((entries, slot) => entries.forEach(({button,part}) => {
    const selected = state.chosen[slot] === part;
    button.classList.toggle("selected", selected);
    button.setAttribute("aria-pressed", String(selected));
    button.disabled = state.status !== "playing";
  }));
  const builtWord = api.word(state);
  el("word-preview").textContent = builtWord || "Le mot complet apparaîtra ici.";
  el("undo").disabled = state.status !== "playing" || !state.history.length;
  el("hint").disabled = state.status !== "playing";
  el("validate").disabled = state.status !== "playing";
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("explanation").hidden = state.status === "playing";
  el("explanation").textContent = state.status === "playing" ? "" :
    "Le mot : " + level.target + ". " + level.explanation;
  el("info").textContent = state.status === "won"
    ? (state.index === api.levels.length - 1 ? "Dernier mot fabriqué !" : "Mot fabriqué !") + " " + level.parts.join(" + ") + " = " + level.target + "."
    : state.status === "lost"
      ? "Trois validations ratées. Recommence ce mot pour réessayer."
      : message || (builtWord
        ? "Ton mot est prêt. Valide s’il correspond à la définition."
        : "Choisis une pièce par emplacement.");
}

function reset(index = state.index, focus = false) {
  state = api.start(index);
  el("level").value = String(index);
  buildBoard();
  draw();
  if (focus) buttons[0][0].button.focus({preventScroll:true});
}

function undo() {
  const previous = api.undo(state);
  if (previous === state) return;
  state = previous;
  draw("Dernier choix annulé.");
}

api.levels.forEach((_, i) =>
  el("level").add(new Option((i + 1) + " / " + api.levels.length, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset(state.index, true));
el("undo").addEventListener("click", undo);
el("hint").addEventListener("click", () => {
  const outcome = api.hint(state);
  state = outcome.state;
  draw(outcome.slot === null
    ? "Toutes les pièces sont bonnes. Valide ton mot."
    : "Indice : « " + api.levels[state.index].parts[outcome.slot] +
      " » complète la partie " + api.SLOT_NAMES[outcome.slot].toLowerCase() + ".",
    outcome.slot === null ? -1 : outcome.slot);
});
el("validate").addEventListener("click", () => {
  const outcome = api.validate(state);
  state = outcome.state;
  if (outcome.reason === "incomplete")
    draw("Il manque une pièce. Choisis un début, une racine et une fin.");
  else if (outcome.reason === "repeated")
    draw("Ce mot a déjà été essayé. Change une pièce avant de valider.");
  else if (outcome.reason === "wrong")
    draw("Ce mot ne répond pas à la définition. Validations restantes : " + state.attempts + ".");
  else draw();
  if (state.status !== "playing") (el("next").hidden ? el("reset") : el("next")).focus({preventScroll:true});
});
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.levels.length - 1) reset(state.index + 1, true);
});
document.addEventListener("keydown", event => {
  if (event.repeat || event.target.closest("input,textarea,select,[contenteditable=true]")) return;
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "z") {
    event.preventDefault();
    undo();
  }
});
reset();
