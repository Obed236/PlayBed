"use strict";
const api = window.Passerelle;
const el = id => document.getElementById(id);
let state = api.start();
let hinted = null;
let bankItems = [];

function wordTiles(word, changedAt = -1) {
  const box = document.createElement("span");
  box.className = "word";
  box.setAttribute("aria-hidden", "true");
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

function buildLevel() {
  const level = api.levels[state.index];
  el("start-word").replaceChildren(wordTiles(level.start));
  el("target-word").replaceChildren(wordTiles(level.target));
  el("start-word").setAttribute("aria-label", "Départ : " + level.start);
  el("target-word").setAttribute("aria-label", "Arrivée : " + level.target);
  const bank = el("bank");
  bank.replaceChildren();
  bankItems = level.bank.map((word, i) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "bank-word";
    button.dataset.word = word;
    const hint = document.createElement("span");
    hint.className = "bank-note";
    const key = document.createElement("small");
    key.className = "bank-key";
    key.textContent = i + 1;
    key.setAttribute("aria-hidden", "true");
    const box = wordTiles(word);
    button.append(key, box, hint);
    button.addEventListener("click", () => act(word));
    bank.append(button);
    return {word, button, box, hint};
  });
}

function draw(message = "", animate = false) {
  const level = api.levels[state.index];
  const remaining = level.limit - api.moves(state);
  el("left").textContent = remaining;
  el("budget-bar").max = level.limit;
  el("budget-bar").value = remaining;
  const chain = el("chain");
  chain.replaceChildren();
  state.chain.forEach((word, i) => {
    const item = document.createElement("li");
    const changedAt = i ? changedIndex(state.chain[i - 1], word) : -1;
    const note = document.createElement("span");
    note.className = "chain-note";
    const descriptor = i === 0 ? "Départ" : "Pas " + i;
    const changed = i ? ", " + state.chain[i - 1][changedAt] + " devient " + word[changedAt] : "";
    const last = i === state.chain.length - 1;
    note.textContent = descriptor + (last ? " · Actuel" : "");
    note.setAttribute("aria-hidden", "true");
    item.append(note, wordTiles(word, changedAt));
    item.setAttribute("aria-label", descriptor + " : " + word + changed + (last ? ", mot actuel" : ""));
    if (last) {
      item.className = animate ? "current arrived" : "current";
      item.setAttribute("aria-current", "step");
    }
    chain.append(item);
  });
  bankItems.forEach(item => {
    const {word, button, box, hint} = item;
    const used = state.chain.includes(word);
    const playable = api.canPlay(state, word);
    const isHint = word === hinted && playable;
    const nextBox = wordTiles(word, playable ? changedIndex(api.current(state), word) : -1);
    // Keep focus on the same button through rendering; only decorative tiles change.
    box.replaceWith(nextBox);
    item.box = nextBox;
    button.classList.toggle("used", used);
    button.classList.toggle("playable", playable);
    button.classList.toggle("hinted", isHint);
    button.disabled = used || state.status !== "playing";
    hint.textContent = used ? "Utilisé" : isHint ? "Indice" : playable ? "Jouable" :
      state.status === "playing" ? "Non jouable" : "Terminé";
    button.setAttribute("aria-label", word + ", " + hint.textContent +
      (playable ? ", " + api.current(state)[changedIndex(api.current(state), word)] +
      " devient " + word[changedIndex(api.current(state), word)] : ""));
  });
  el("undo").disabled = state.chain.length <= 1;
  el("hint").disabled = state.status !== "playing";
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? (state.index === api.levels.length - 1 ? "Dernière passerelle franchie !" : "Passerelle franchie !") +
      " De " + level.start + " à " + level.target + " en " + api.moves(state) + " pas."
    : state.status === "lost"
      ? (remaining === 0 ? "Plus de pas, et " + level.target + " n’est pas atteint." : "Impasse, aucun mot accessible.") + " Annule ou recommence."
      : message || "Mot actuel : " + api.current(state) + ". Change une seule lettre.";
}

function focusPlayable() {
  const candidate = bankItems.find(item => api.canPlay(state, item.word));
  if (candidate) candidate.button.focus({preventScroll:true});
}

function act(word) {
  const outcome = api.play(state, word);
  if (outcome.reason === "refused") {
    if (state.status !== "playing") return;
    draw(state.chain.includes(word) ? word + " a déjà été utilisé." :
      word + " ne diffère pas de " + api.current(state) + " par une seule lettre.");
    return;
  }
  state = outcome.state;
  hinted = null;
  draw("", true);
  if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus({preventScroll:true});
  else focusPlayable();
}

function reset(index = state.index, focus = false) {
  state = api.start(index);
  hinted = null;
  el("level").value = String(index);
  buildLevel();
  draw();
  if (focus) focusPlayable();
}

function undo() {
  const previous = api.undo(state);
  if (previous === state) return;
  state = previous;
  hinted = null;
  draw("Dernier pas annulé.");
  focusPlayable();
}

api.levels.forEach((level, i) =>
  el("level").add(new Option((i+1) + " / " + api.levels.length + " · " + level.start, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset(state.index, true));
el("undo").addEventListener("click", undo);
el("hint").addEventListener("click", () => {
  hinted = api.hint(state);
  draw(hinted ? "Indice : " + hinted + " mène vers " + api.levels[state.index].target + " dans les pas restants."
              : "Aucun chemin n’atteint l’arrivée dans les pas restants. Annule un pas.");
});
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.levels.length - 1) reset(state.index + 1, true);
});
document.addEventListener("keydown", event => {
  if (event.repeat || event.target.closest("input,textarea,select,[contenteditable=true]")) return;
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "z") {
    event.preventDefault();
    undo();
  } else if (!event.ctrlKey && !event.metaKey && !event.altKey) {
    const index = ["1","2","3","4","5","6"].indexOf(event.key);
    if (index >= 0 && bankItems[index]) {
      event.preventDefault();
      act(bankItems[index].word);
    }
  }
});
reset();
