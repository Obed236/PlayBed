"use strict";
const api = window.Greniers;
const el = id => document.getElementById(id);
let state = api.start();
const icons = ["🌾", "🍎", "🍯", "🌰"];
function draw(message = "") {
  const level = api.levels[state.index];
  const [a, b] = api.scores(state);
  el("left").textContent = a + " – " + b;
  el("goal").textContent = (state.mode === "solo"
    ? "Toi " + a + " · Robot " + b
    : "Joueur 1 " + a + " · Joueur 2 " + b) +
    " · lots restants : " + (level.lots.length - state.taken.length) +
    (state.status === "playing"
      ? " · au tour " + (state.mode === "solo" ? "à toi" :
          "du joueur " + (state.turn + 1)) : "") + ".";
  const grid = el("grid"); grid.replaceChildren();
  level.lots.forEach(([family, value], lot) => {
    const owner = state.picks[0].includes(lot) ? 0 :
                  state.picks[1].includes(lot) ? 1 : -1;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "lot" + (owner >= 0 ? " taken owner" + owner : "");
    button.textContent = icons[family] + " " + api.FAMILIES[family] + " · " + value +
      (owner >= 0 ? (state.mode === "solo"
        ? (owner === 0 ? " (toi)" : " (robot)")
        : " (J" + (owner + 1) + ")") : "");
    button.setAttribute("aria-label", "Lot de " + api.FAMILIES[family] +
      ", valeur " + value + (owner >= 0 ? ", déjà pris" : ". Toucher pour le prendre."));
    button.disabled = owner >= 0 || state.status !== "playing";
    button.addEventListener("click", () => {
      const outcome = api.take(state, lot); state = outcome.state;
      let text = "Lot pris : " + api.FAMILIES[family] + " (" + value + ").";
      if (outcome.robotLot !== null && outcome.robotLot !== undefined) {
        const [rf, rv] = level.lots[outcome.robotLot];
        text += " Le robot prend " + api.FAMILIES[rf] + " (" + rv + ").";
      }
      draw(text);
      if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus();
    });
    grid.append(button);
  });
  el("undo").disabled = !state.history.length;
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status === "draw" ? "playing" : state.status;
  const [fa, fb] = api.scores(state);
  el("info").textContent = state.status === "won"
    ? (state.mode === "solo" ? "Marché gagné " : "Joueur 1 gagne ") + fa + " à " + fb + " : beau grenier !"
    : state.status === "lost"
      ? (state.mode === "solo" ? "Le robot l'emporte " : "Joueur 2 gagne ") + fb + " à " + fa + ". Annule ou recommence."
      : state.status === "draw"
        ? "Égalité parfaite, " + fa + " partout : les greniers se valent !"
        : message || "Prends un lot : sa valeur compte, et chaque paire d'une même famille rapporte 3 points bonus.";
}
function reset(index = state.index, mode = state.mode) {
  state = api.start(index, mode);
  el("level").value = String(index); el("mode").value = mode; draw();
}
api.levels.forEach((level, i) =>
  el("level").add(new Option((i + 1) + " · " + level.name, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("mode").addEventListener("change", () => reset(state.index, el("mode").value));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => { state = api.undo(state); draw("Dernier tour annulé."); });
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.levels.length - 1) reset(state.index + 1);
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault(); state = api.undo(state); draw("Dernier tour annulé.");
  }
});
reset();
