(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.MarcheEpices = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Six jours de négoce : acheter et vendre des caisses de trois épices
  // aux prix du jour, avec la prévision exacte du lendemain. Étal de
  // capacité limitée, quatre caisses au plus par épice. À la fermeture
  // du sixième jour, tout le stock est vendu au prix du jour ; il faut
  // atteindre l'objectif de bourse.
  const GOODS = ["Cannelle", "Poivre", "Safran"];
  const MAX_PER_GOOD = 4;
  const levels = [
    { name: "Premier marché", cash: 60, capacity: 10, target: 132,
      prices: [[5, 8, 12], [7, 6, 11], [9, 7, 14], [6, 10, 12], [11, 9, 10], [13, 12, 15]] },
    { name: "Épices rares", cash: 70, capacity: 10, target: 178,
      prices: [[6, 10, 14], [9, 8, 12], [7, 12, 16], [12, 10, 13], [10, 15, 11], [14, 13, 17]] },
    { name: "Semaine agitée", cash: 55, capacity: 12, target: 174,
      prices: [[4, 7, 10], [8, 5, 12], [6, 9, 8], [10, 7, 13], [7, 11, 10], [12, 9, 15]] },
    { name: "Port aux aromates", cash: 80, capacity: 12, target: 193,
      prices: [[8, 12, 16], [11, 9, 14], [9, 14, 18], [13, 11, 15], [11, 16, 13], [15, 14, 19]] },
    { name: "Crise et reprise", cash: 50, capacity: 10, target: 151,
      prices: [[5, 6, 9], [3, 8, 7], [7, 5, 11], [9, 8, 9], [6, 10, 13], [10, 12, 11]] },
    { name: "Grand bazar", cash: 90, capacity: 11, target: 208,
      prices: [[7, 11, 15], [10, 8, 13], [8, 13, 17], [12, 10, 14], [10, 15, 12], [14, 13, 18]] }
  ];
  function start(index = 0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Marché inconnu");
    return { index, day: 0, cash: levels[index].cash, stock: [0, 0, 0],
             history: [], status: "playing", finalCash: null };
  }
  function snapshot(state) {
    return { day: state.day, cash: state.cash, stock: state.stock.slice(),
             status: state.status, finalCash: state.finalCash };
  }
  function totalStock(state) {
    return state.stock.reduce((a, b) => a + b, 0);
  }
  function price(state, good, day = state.day) {
    return levels[state.index].prices[day][good];
  }
  function wealth(state) {
    return state.cash + state.stock.reduce(
      (sum, n, i) => sum + n * price(state, i), 0);
  }
  function buy(state, good) {
    const level = levels[state.index];
    if (state.status !== "playing" || !Number.isInteger(good) ||
        good < 0 || good >= GOODS.length ||
        state.stock[good] >= MAX_PER_GOOD ||
        totalStock(state) >= level.capacity ||
        state.cash < price(state, good))
      return { state, reason: "refused" };
    const stock = state.stock.slice();
    stock[good] += 1;
    return { state: { ...state, stock,
      cash: state.cash - price(state, good),
      history: [...state.history, snapshot(state)] }, reason: "bought" };
  }
  function sell(state, good) {
    if (state.status !== "playing" || !Number.isInteger(good) ||
        good < 0 || good >= GOODS.length || state.stock[good] <= 0)
      return { state, reason: "refused" };
    const stock = state.stock.slice();
    stock[good] -= 1;
    return { state: { ...state, stock,
      cash: state.cash + price(state, good),
      history: [...state.history, snapshot(state)] }, reason: "sold" };
  }
  function nextDay(state) {
    const level = levels[state.index];
    if (state.status !== "playing") return { state, reason: "refused" };
    if (state.day < level.prices.length - 1)
      return { state: { ...state, day: state.day + 1,
        history: [...state.history, snapshot(state)] }, reason: "next" };
    const finalCash = wealth(state);
    return { state: { ...state, cash: finalCash, stock: [0, 0, 0],
      finalCash, status: finalCash >= level.target ? "won" : "lost",
      history: [...state.history, snapshot(state)] },
      reason: finalCash >= level.target ? "won" : "lost" };
  }
  function undo(state) {
    if (!state.history.length) return state;
    const before = state.history[state.history.length - 1];
    return { ...state, ...before, stock: before.stock.slice(),
             history: state.history.slice(0, -1) };
  }
  return { GOODS, MAX_PER_GOOD, levels, start, totalStock, price, wealth,
           buy, sell, nextDay, undo };
});
