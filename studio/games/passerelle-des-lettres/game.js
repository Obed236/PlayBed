"use strict";
const api = window.Passerelle;
const el = id => document.getElementById(id);
let state = api.start();
let hinted = null;

function wordTiles(word, changedAt = -1) {
  const box = document.createElement("span");
  box.className = "word";
  [...word].forEach((letter, i) => {
    const tile = document.createElement("i");
    tile.textContent = letter;
    if (i === changedAt) tile.className = "changed";
    box.append(tile);
  });
  return box;
}
function changedIndex(a, b) {
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return i;
  return -1;
}
function draw(message = "") {
  const level = api.levels[state.index];
  el("left").textContent = level.limit - api.moves(state);
  el("start-word").replaceChildren(wordTiles(level.start));
  el("target-word").replaceChildren(wordTiles(level.target));
  el("start-word").setAttribute("aria-label", "Départ : " + level.start);
  el("target-word").setAttribute("aria-label", "Arrivée : " + level.target);
  const chain = el("chain");
  chain.replaceChildren();
  state.chain.forEach((word, i) => {
    const item = document.createElement("li");
    item.append(wordTiles(word, i ? changedIndex(state.chain[i - 1], word) : -1));
    item.setAttribute("aria-label", (i === 0 ? "Départ : " : "Pas " + i + " : ") + word);
    if (i === state.chain.length - 1) item.className = "current";
    chain.append(item);
  });
  const bank = el("bank");
  bank.replaceChildren();
  level.bank.forEach(word => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "bank-word";
    button.append(wordTiles(word, api.canPlay(state, word) ? changedIndex(api.current(state), word) : -1));
    const used = state.chain.includes(word);
    button.classList.toggle("used", used);
    button.classList.toggle("playable", api.canPlay(state, word));
    button.classList.toggle("hinted", word === hinted);
    button.disabled = used || state.status !== "playing";
    button.setAttribute("aria-label", word + (used ? ", déjà utilisé"
      : api.canPlay(state, word) ? ", jouable maintenant" : ", pas jouable depuis " + api.current(state)));
    button.addEventListener("click", () => act(word));
    bank.append(button);
  });
  el("undo").disabled = state.chain.length <= 1;
  el("hint").disabled = state.status !== "playing";
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? (state.index === api.levels.length - 1 ? "Dernière passerelle franchie !" : "Passerelle franchie !") +
      " De " + level.start + " à " + level.target + " en " + api.moves(state) + " pas."
    : state.status === "lost"
      ? "Plus de pas, et " + level.target + " n’est pas atteint. Annule ou recommence."
      : message || "Mot actuel : " + api.current(state) + ". Choisis un mot qui ne change qu’une lettre.";
}
function act(word) {
  const outcome = api.play(state, word);
  if (outcome.reason === "refused") {
    draw(word + " ne diffère pas de " + api.current(state) + " par une seule lettre.");
    return;
  }
  state = outcome.state;
  hinted = null;
  draw();
  if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus();
}
function reset(index = state.index) {
  state = api.start(index);
  hinted = null;
  el("level").value = String(index);
  draw();
}
api.levels.forEach((level, i) =>
  el("level").add(new Option(level.start + " → " + level.target, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => { state = api.undo(state); hinted = null; draw("Dernier pas annulé."); });
el("hint").addEventListener("click", () => {
  hinted = api.hint(state);
  draw(hinted ? "Indice : " + hinted + " garde un chemin vers " + api.levels[state.index].target + "."
              : "Aucun chemin ne mène plus à l’arrivée avec les mots restants. Annule un pas.");
});
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.levels.length - 1) reset(state.index + 1);
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault();
    state = api.undo(state);
    hinted = null;
    draw("Dernier pas annulé.");
  }
});
reset();
