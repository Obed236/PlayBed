"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/perles-des-abysses/rules.js");

// Optimum indépendant : exploration exhaustive des descentes possibles
// (colonne -1/0/+1 par palier), coût 2 + courant, remontée 1 par palier.
// Ne réutilise pas l'API de jeu pour décider du meilleur résultat.
function optimum(level) {
  let best = { pearls: -1, path: null };
  (function visit(row, col, oxygen, pearls, path) {
    if (row >= 0 && oxygen >= row + 1 && pearls > best.pearls)
      best = { pearls, path: path.slice() };
    if (row + 1 >= level.grid.length) return;
    for (let dc = -1; dc <= 1; dc++) {
      const nextCol = col + dc;
      if (nextCol < 0 || nextCol >= 5) continue;
      const [cellPearls, current] = level.grid[row + 1][nextCol];
      const cost = 2 + current;
      if (oxygen >= cost)
        visit(row + 1, nextCol, oxygen - cost, pearls + cellPearls,
              [...path, nextCol]);
    }
  })(-1, 2, level.oxygen, 0, []);
  return best;
}

assert.equal(api.levels.length, 6);
api.levels.forEach((level, index) => {
  assert.equal(level.grid.length, 6);
  level.grid.forEach(row => assert.equal(row.length, 5));
  const best = optimum(level);
  assert.ok(best.pearls > level.target,
    "objectif atteignable mais pas maximal, plongée " + (index + 1));
  assert.ok(level.target >= Math.floor(best.pearls * 0.6),
    "objectif exigeant, plongée " + (index + 1));
  let state = api.start(index);
  best.path.forEach(col => {
    const outcome = api.dive(state, col);
    assert.equal(outcome.reason, "dived");
    state = outcome.state;
  });
  assert.equal(state.pearls, best.pearls);
  assert.ok(api.canSurface(state));
  const surfaced = api.surface(state);
  assert.equal(surfaced.reason, "won");
  assert.equal(surfaced.state.status, "won");
  console.log("Plongée " + (index + 1) + " : optimum " + best.pearls +
    " perles, objectif " + level.target + ", oxygène " + level.oxygen);
});

// Refus, annulation, remontée trop tôt (défaite), oxygène insuffisant.
let state = api.start(0);
assert.equal(api.surface(state).reason, "refused");
assert.equal(api.dive(state, 0).reason, "refused"); // trop loin latéralement
assert.equal(api.dive(state, 9).reason, "refused");
const firstCol = api.moves(state)[0];
state = api.dive(state, firstCol).state;
assert.equal(state.row, 0);
const oxygenAfterDive = state.oxygen;
state = api.undo(state);
assert.equal(state.row, -1);
assert.equal(state.oxygen, api.levels[0].oxygen);
state = api.dive(state, firstCol).state;
assert.equal(state.oxygen, oxygenAfterDive);
const early = api.surface(state);
assert.equal(early.reason, "short");
assert.equal(early.state.status, "lost");
state = api.undo(early.state);
assert.equal(state.status, "playing");

// Descente jusqu'à l'épuisement : sans oxygène pour remonter ni descendre,
// la plongée est perdue, puis l'annulation rouvre la partie.
let stranded = null;
(function search(s) {
  if (stranded) return;
  for (const col of api.moves(s)) {
    const outcome = api.dive(s, col);
    if (outcome.reason === "stranded") { stranded = outcome.state; return; }
    search(outcome.state);
    if (stranded) return;
  }
})(api.start(0));
assert.ok(stranded, "un chemin d'épuisement existe");
assert.equal(stranded.status, "lost");
assert.equal(api.undo(stranded).status, "playing");
assert.throws(() => api.start(99), RangeError);
console.log("Perles des abysses : optimum, refus, défaite et annulation OK");
