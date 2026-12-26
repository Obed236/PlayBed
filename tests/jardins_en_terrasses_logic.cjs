"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/jardins-en-terrasses/rules.js");

// Solveur indépendant : recherche exhaustive des poses, dans l'ordre de la
// file, avec mémoïsation sur (prochaine tuile, plateau). Il prouve que
// chaque terrasse peut être complétée et compte les solutions trouvées.
function countSolutions(level, cap = 200) {
  const seen = new Set();
  let found = 0;
  function search(state) {
    if (found >= cap) return;
    if (state.status === "won") { found += 1; return; }
    if (state.status !== "playing") return;
    const key = state.next + "|" + state.board.map(t => t ? t.join("") : "....").join("/");
    if (seen.has(key)) return;
    seen.add(key);
    for (let cell = 0; cell < state.board.length; cell++) {
      for (let rotation = 0; rotation < 4; rotation++) {
        if (api.placementScore(state, cell, rotation) < 0) continue;
        search(api.place(state, cell, rotation).state);
        if (found >= cap) return;
      }
    }
  }
  search(api.start(api.levels.indexOf(level)));
  return found;
}

assert.equal(api.levels.length, 4);
for (const [index, level] of api.levels.entries()) {
  assert.equal(level.queue.length, level.cols * level.rows, "une tuile par case");
  for (const tile of level.queue) {
    assert.equal(tile.length, 4);
    for (const edge of tile) assert.ok(Number.isInteger(edge) && edge >= 0 && edge <= 4);
  }
  const solutions = countSolutions(level);
  assert.ok(solutions >= 1, "terrasse " + (index + 1) + " soluble");
  console.log("Terrasse " + (index + 1) + " : au moins " + solutions + " solution(s)");
}

// Règles de pose : première tuile libre, ensuite contact obligatoire et
// bords assortis, refus sans consommer la tuile, annulation restauratrice.
let state = api.start(0);
assert.equal(api.place(state, 99, 0).reason, "refused");
let outcome = api.place(state, 4, 0);
assert.equal(outcome.reason, "placed");
state = outcome.state;
assert.equal(state.next, 1);
const far = api.place(state, 8, 0); // case 8 ne touche pas la case 4
assert.equal(far.reason, "refused");
assert.equal(far.state.next, 1, "un refus ne consomme pas la tuile");
let refusedMismatch = false;
for (let cell = 0; cell < 9 && !refusedMismatch; cell++) {
  for (let rotation = 0; rotation < 4; rotation++) {
    const touching = [1, 3, 5, 7].includes(cell);
    if (touching && api.placementScore(state, cell, rotation) < 0) refusedMismatch = true;
  }
}
assert.ok(refusedMismatch, "un bord contradictoire doit être refusé");
const before = JSON.stringify(state.board);
state = api.undo(state);
assert.equal(state.next, 0);
assert.ok(state.board.every(cell => cell === null));
assert.notEqual(JSON.stringify(state.board), before);
assert.equal(api.score(state), 0);
assert.throws(() => api.start(99), RangeError);
console.log("Jardins en terrasses : règles, refus, annulation et solubilité OK");
