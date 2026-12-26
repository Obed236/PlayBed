"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/signaux-du-port/rules.js");
// Solveur indépendant : énumération des 2^16 suites de touches,
// bascule ligne+colonne recalculée ici sans réutiliser l'API.
function apply(start, presses) {
  const g = start.split("").map(Number);
  for (const p of presses) {
    const r = Math.floor(p / 4), c = p % 4;
    for (let i = 0; i < 16; i++)
      if (Math.floor(i / 4) === r || i % 4 === c) g[i] ^= 1;
  }
  return g;
}
assert.equal(api.levels.length, 6);
api.levels.forEach((level, index) => {
  let best = 99, count = 0, solution = null;
  for (let mask = 0; mask < 65536; mask++) {
    const presses = [];
    for (let i = 0; i < 16; i++) if (mask >> i & 1) presses.push(i);
    if (presses.length > best) continue;
    if (apply(level.start, presses).every(v => v === 1)) {
      if (presses.length < best) { best = presses.length; count = 1; solution = presses; }
      else count++;
    }
  }
  assert.equal(count, 1, "solution minimale unique, quai " + (index + 1));
  assert.ok(level.budget >= best && level.budget <= best + 2,
    "budget serré, quai " + (index + 1));
  let state = api.start(index);
  solution.forEach(cell => {
    const outcome = api.press(state, cell);
    assert.ok(["pressed", "won"].includes(outcome.reason));
    state = outcome.state;
  });
  assert.equal(state.status, "won");
  assert.equal(api.litCount(state), 16);
  console.log("Quai " + (index + 1) + " : solution unique en " + best +
    " touches, budget " + level.budget);
});
let state = api.start(0);
assert.equal(api.press(state, 99).reason, "refused");
assert.equal(api.press(state, -1).reason, "refused");
state = api.press(state, 0).state;
assert.equal(state.presses, 1);
state = api.undo(state);
assert.equal(state.presses, 0);
assert.deepEqual(state.lamps, api.start(0).lamps);
// Épuisement du budget sans gagner, puis annulation.
let lost = api.start(0);
for (let i = 0; i < api.levels[0].budget; i++)
  lost = api.press(lost, 0).state;
assert.equal(lost.status, "lost");
assert.equal(api.press(lost, 1).reason, "refused");
assert.equal(api.undo(lost).status, "playing");
assert.throws(() => api.start(99), RangeError);
console.log("Signaux du port : solveur, refus, défaite et annulation OK");
