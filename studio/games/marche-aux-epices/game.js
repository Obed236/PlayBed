"use strict";
const api = window.MarcheEpices;
const el = id => document.getElementById(id);
let state = api.start();

function draw(message = "") {
  const level = api.levels[state.index];
  const last = state.day === level.prices.length - 1;
  el("cash").textContent = state.cash + " pièces";
  el("goal").textContent = "Jour " + (state.day + 1) + "/" + level.prices.length +
    " · objectif " + level.target + " pièces · étal " + api.totalStock(state) +
    "/" + level.capacity + " caisses · valeur si tu vends tout : " +
    api.wealth(state) + " pièces.";
  const meter = document.querySelector(".meter");
  meter.setAttribute("aria-valuemax", level.target);
  meter.setAttribute("aria-valuenow", Math.min(api.wealth(state), level.target));
  meter.setAttribute("aria-valuetext", api.wealth(state) + " pièces sur " + level.target);
  meter.firstElementChild.style.width = Math.min(100, 100*api.wealth(state)/level.target) + "%";
  const goods = el("goods");
  const focus = document.activeElement;
  const previous = focus && focus.closest(".good button") ? focus.dataset.control : null;
  goods.replaceChildren();
  api.GOODS.forEach((name, i) => {
    const today = api.price(state, i);
    const tomorrow = last ? null : api.price(state, i, state.day + 1);
    const trend = tomorrow === null ? "dernier jour"
      : tomorrow > today ? "demain " + tomorrow + " (+" + (tomorrow-today) + ")"
      : tomorrow < today ? "demain " + tomorrow + " (" + (tomorrow-today) + ")"
      : "demain " + tomorrow + " (stable)";
    const row = document.createElement("div");
    row.className = "good";
    row.dataset.spice = String(i);
    const label = document.createElement("div");
    label.className = "good-label";
    label.innerHTML = "<span class=spice-mark aria-hidden=true></span><strong></strong><small></small>";
    label.querySelector("strong").textContent = name + " · " + today + " pièces";
    label.querySelector("small").textContent = trend + " · stock " +
      state.stock[i] + "/" + api.MAX_PER_GOOD;
    const sell = document.createElement("button");
    sell.type = "button";
    sell.dataset.control = "sell"+i;
    sell.textContent = "Vendre";
    sell.setAttribute("aria-label", "Vendre une caisse de " + name +
      " pour " + today + " pièces, stock " + state.stock[i]);
    sell.disabled = state.status !== "playing" || state.stock[i] <= 0;
    sell.addEventListener("click", () => act(api.sell(state, i),
      "Caisse de " + name + " vendue pour " + today + " pièces."));
    const buy = document.createElement("button");
    buy.type = "button";
    buy.dataset.control = "buy"+i;
    buy.textContent = "Acheter";
    buy.setAttribute("aria-label", "Acheter une caisse de " + name +
      " pour " + today + " pièces, stock " + state.stock[i] +
      " sur " + api.MAX_PER_GOOD);
    buy.disabled = state.status !== "playing" ||
      state.stock[i] >= api.MAX_PER_GOOD ||
      api.totalStock(state) >= level.capacity || state.cash < today;
    buy.addEventListener("click", () => act(api.buy(state, i),
      "Caisse de " + name + " achetée pour " + today + " pièces."));
    row.append(label, sell, buy);
    goods.append(row);
  });
  if (previous) {
    const target = goods.querySelector('[data-control="'+previous+'"]');
    const fallback = target?.parentElement.querySelector("button:enabled");
    (target && !target.disabled ? target : fallback || el("next-day")).focus({preventScroll:true});
  }
  el("undo").disabled = !state.history.length;
  el("next-day").disabled = state.status !== "playing";
  el("next-day").textContent = last ? "Fermer le marché" : "Jour suivant";
  el("next").hidden = state.status !== "won" || state.index === api.levels.length - 1;
  el("result").dataset.state = state.status;
  el("info").textContent = state.status === "won"
    ? "Victoire : bourse finale de " + state.finalCash +
      " pièces pour un objectif de " + level.target + "."
    : state.status === "lost"
      ? "Défaite : bourse finale de " + state.finalCash + " pièces, sous l'objectif de " +
        level.target + ". Annule ou recommence le marché."
      : message || "Achète et vends, puis passe au jour suivant quand tu es prêt.";
}
function act(outcome, message) {
  if (outcome.reason === "refused") {
    draw("Action impossible : bourse, étal ou stock à la limite.");
    return;
  }
  state = outcome.state;
  draw(message);
}
function reset(index = state.index) {
  state = api.start(index);
  el("level").value = String(index);
  draw();
}
api.levels.forEach((level, i) =>
  el("level").add(new Option((i + 1) + " · " + level.name, i)));
el("level").addEventListener("change", () => reset(Number(el("level").value)));
el("reset").addEventListener("click", () => reset());
el("undo").addEventListener("click", () => {
  state = api.undo(state); draw("Dernière action annulée.");
});
el("next-day").addEventListener("click", () => {
  const outcome = api.nextDay(state);
  state = outcome.state;
  if (outcome.reason === "next")
    draw("Jour " + (state.day + 1) + " : nouveaux prix affichés.");
  else draw();
  if (state.status !== "playing") (el("next").hidden ? el("undo") : el("next")).focus();
});
el("next").addEventListener("click", () => {
  if (state.status === "won" && state.index < api.levels.length - 1) { reset(state.index + 1); el("level").focus(); }
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && (event.key === "z" || event.key === "Z") &&
      !event.target.closest("input,textarea,[contenteditable]")) {
    event.preventDefault();
    state = api.undo(state);
    draw("Dernière action annulée.");
  }
});
reset();
