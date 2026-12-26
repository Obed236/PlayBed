"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/marche-aux-epices/rules.js");

// Optimum indépendant par programmation dynamique : chaque jour, on peut
// rééquilibrer le stock aux prix du jour (bourse >= 0, capacité et
// quatre caisses par épice), liquidation au prix du sixième jour.
function optimum(level) {
  const memo = new Map();
  function best(day, cash, a, b, c) {
    const key = [day, cash, a, b, c].join(",");
    if (memo.has(key)) return memo.get(key);
    const p = level.prices[day];
    const wealth = cash + a * p[0] + b * p[1] + c * p[2];
    let result = wealth;
    if (day < level.prices.length - 1) {
      for (let x = 0; x <= Math.min(api.MAX_PER_GOOD, level.capacity); x++)
        for (let y = 0; y <= Math.min(api.MAX_PER_GOOD, level.capacity - x); y++)
          for (let z = 0; z <= Math.min(api.MAX_PER_GOOD, level.capacity - x - y); z++) {
            const cost = x * p[0] + y * p[1] + z * p[2];
            if (cost <= wealth)
              result = Math.max(result, best(day + 1, wealth - cost, x, y, z));
          }
    }
    memo.set(key, result);
    return result;
  }
  return best(0, level.cash, 0, 0, 0);
}

// Stratégie gloutonne jouable via l'API : chaque jour, vendre ce qui
// baissera demain, acheter ce qui montera (dans les limites).
function greedy(index) {
  let state = api.start(index);
  const level = api.levels[index];
  while (state.status === "playing") {
    const last = state.day === level.prices.length - 1;
    for (let good = 0; good < 3; good++) {
      const today = api.price(state, good);
      const tomorrow = last ? today : api.price(state, good, state.day + 1);
      while (tomorrow < today && state.stock[good] > 0)
        state = api.sell(state, good).state;
    }
    const rising = [0, 1, 2]
      .filter(g => !last && api.price(state, g, state.day + 1) > api.price(state, g))
      .sort((a, b) => (api.price(state, b, state.day + 1) / api.price(state, b)) -
                      (api.price(state, a, state.day + 1) / api.price(state, a)));
    for (const good of rising) {
      let outcome = api.buy(state, good);
      while (outcome.reason === "bought") {
        state = outcome.state;
        outcome = api.buy(state, good);
      }
    }
    state = api.nextDay(state).state;
  }
  return state;
}

assert.equal(api.levels.length, 6);
api.levels.forEach((level, index) => {
  assert.equal(level.prices.length, 6);
  level.prices.forEach(day => assert.equal(day.length, 3));
  const opt = optimum(level);
  assert.ok(opt >= level.target,
    "objectif atteignable, marché " + (index + 1) + " : optimum " + opt);
  assert.ok(level.target > level.cash, "objectif au-dessus du départ");
  const played = greedy(index);
  assert.equal(played.status, "won",
    "stratégie gloutonne gagnante, marché " + (index + 1) +
    " : " + played.finalCash + " / objectif " + level.target);
  console.log("Marché " + (index + 1) + " : départ " + level.cash +
    ", optimum " + opt + ", objectif " + level.target +
    ", glouton " + played.finalCash);
});

// Refus : vendre sans stock, épice inconnue, limites de stock et bourse.
let state = api.start(0);
assert.equal(api.sell(state, 0).reason, "refused");
assert.equal(api.buy(state, 9).reason, "refused");
for (let i = 0; i < api.MAX_PER_GOOD; i++) state = api.buy(state, 0).state;
assert.equal(state.stock[0], api.MAX_PER_GOOD);
assert.equal(api.buy(state, 0).reason, "refused"); // quatre caisses au plus
state = api.undo(state);
assert.equal(state.stock[0], api.MAX_PER_GOOD - 1);
state = api.sell(state, 0).state;
assert.equal(state.stock[0], api.MAX_PER_GOOD - 2);

// Défaite : ne rien faire pendant six jours laisse la bourse de départ.
state = api.start(0);
for (let i = 0; i < 6; i++) state = api.nextDay(state).state;
assert.equal(state.status, "lost");
assert.equal(state.finalCash, api.levels[0].cash);
assert.equal(api.nextDay(state).reason, "refused");
state = api.undo(state);
assert.equal(state.status, "playing");
assert.equal(state.day, 5);
assert.throws(() => api.start(99), RangeError);
console.log("Marché aux épices : optimum DP, glouton, refus, défaite et annulation OK");
