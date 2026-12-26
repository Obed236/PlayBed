"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/engrenages-du-moulin/rules.js");

// Solveur indépendant : énumère toutes les affectations du stock exact et
// recalcule les vitesses sans passer par l'API.
function solutions(level) {
  const found = [];
  const stock = { ...level.stock };
  const placed = [];
  (function visit(peg) {
    if (peg === level.pegs.length) {
      let rpm = 24, prev = 12, ok = true;
      placed.forEach((teeth, i) => {
        rpm = -rpm * prev / teeth;
        prev = teeth;
        if (teeth > level.pegs[i].maxTeeth || Math.abs(rpm) > level.pegs[i].maxRpm) ok = false;
      });
      if (ok) found.push(placed.slice());
      return;
    }
    for (const size of [8, 12, 16, 24]) {
      if (!stock[size]) continue;
      stock[size] -= 1;
      placed.push(size);
      visit(peg + 1);
      placed.pop();
      stock[size] += 1;
    }
  })(0);
  return found;
}

assert.equal(api.levels.length, 6);
api.levels.forEach((level, index) => {
  const total = Object.values(level.stock).reduce((a, b) => a + b, 0);
  assert.equal(total, level.pegs.length, "stock exact au niveau " + (index + 1));
  const found = solutions(level);
  assert.ok(found.length >= 1, "niveau " + (index + 1) + " soluble");
  // Jouer une solution du solveur doit gagner, meule à la vitesse visée.
  let state = api.start(index);
  found[0].forEach((size, peg) => {
    const outcome = api.place(state, peg, size);
    assert.equal(outcome.reason, "placed");
    state = outcome.state;
  });
  assert.equal(api.speeds(state).mill, api.targetRpm(index));
  assert.deepEqual(api.faults(state), []);
  const launched = api.launch(state);
  assert.equal(launched.reason, "won");
  assert.equal(launched.state.status, "won");
  console.log("Niveau " + (index + 1) + " : " + found.length +
    " solution(s), meule à " + api.targetRpm(index) + " tours/min");
});

// Refus : stock épuisé, axe occupé, taille inconnue, lancement incomplet.
let state = api.start(0);
assert.equal(api.launch(state).reason, "incomplete");
state = api.place(state, 0, 12).state;
assert.equal(api.place(state, 0, 8).reason, "refused"); // axe occupé
assert.equal(api.place(state, 1, 12).reason, "refused"); // stock épuisé
assert.equal(api.place(state, 1, 10).reason, "refused"); // taille inconnue
assert.equal(api.remaining(state, 12), 0);
state = api.undo(state);
assert.deepEqual(state.placed, [null, null, null]);
assert.equal(api.remaining(state, 12), 1);
// Retrait direct d'une roue posée.
state = api.place(state, 2, 24).state;
state = api.remove(state, 2).state;
assert.deepEqual(state.placed, [null, null, null]);

// Échecs : file complète mais fautive, trois lancements puis défaite,
// annulation restauratrice.
state = api.start(0);
[24, 12, 8].forEach((size, peg) => { state = api.place(state, peg, size).state; });
assert.ok(api.faults(state).length >= 1);
for (let i = 0; i < 3; i++) state = api.launch(state).state;
assert.equal(state.status, "lost");
assert.equal(api.launch(state).reason, "refused");
state = api.undo(state);
assert.equal(state.status, "playing");
assert.throws(() => api.start(99), RangeError);
console.log("Engrenages du moulin : solveur, refus, défaite et annulation OK");
