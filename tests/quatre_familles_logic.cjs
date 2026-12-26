"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/quatre-familles/rules.js");

// Énumération indépendante : les 1 820 choix de quatre mots parmi seize
// ne contiennent que les quatre familles déclarées.
function combinations(items, k) {
  const out = [];
  (function visit(start, chosen) {
    if (chosen.length === k) { out.push(chosen.slice()); return; }
    for (let i = start; i < items.length; i++) {
      chosen.push(items[i]); visit(i + 1, chosen); chosen.pop();
    }
  })(0, []);
  return out;
}

assert.equal(api.puzzles.length, 6);
api.puzzles.forEach((puzzle, index) => {
  assert.equal(puzzle.groups.length, 4);
  const all = puzzle.groups.flatMap(g => g.words);
  assert.equal(all.length, 16);
  assert.equal(new Set(all).size, 16, "mots uniques, grille " + (index + 1));
  assert.equal(new Set(puzzle.groups.map(g => g.theme)).size, 4,
    "thèmes uniques, grille " + (index + 1));
  const shown = api.words(puzzle);
  assert.deepEqual(shown.slice().sort(), all.slice().sort(),
    "affichage = seize mots, grille " + (index + 1));
  const families = puzzle.groups.map(g => g.words.slice().sort().join("|"));
  const exact = combinations(all, 4)
    .map(c => c.slice().sort().join("|"))
    .filter(key => families.includes(key));
  assert.equal(exact.length, 4, "quatre familles exactes, grille " + (index + 1));
  // Jouer les quatre familles gagne.
  let state = api.start(index);
  puzzle.groups.forEach(group => {
    group.words.forEach(word => {
      const outcome = api.toggle(state, word);
      assert.equal(outcome.reason, "added");
      state = outcome.state;
    });
    const outcome = api.submit(state);
    assert.equal(outcome.reason, "found");
    state = outcome.state;
  });
  assert.equal(state.status, "won");
  console.log("Grille " + (index + 1) + " : 16 mots uniques, 4 familles, victoire OK");
});

// Sélection, plein, annulation, validation incomplète.
let state = api.start(0);
assert.equal(api.submit(state).reason, "incomplete");
assert.equal(api.toggle(state, "mot-absent").reason, "refused");
["violon", "flûte", "trompette", "chêne"].forEach(word => {
  state = api.toggle(state, word).state;
});
assert.equal(api.toggle(state, "harpe").reason, "full");
state = api.undo(state);
assert.deepEqual(state.selected, ["violon", "flûte", "trompette"]);
state = api.toggle(state, "flûte").state;
assert.deepEqual(state.selected, ["violon", "trompette"]);

// À un mot près, erreurs et défaite.
state = api.start(0);
["violon", "flûte", "trompette", "chêne"].forEach(word => {
  state = api.toggle(state, word).state;
});
let outcome = api.submit(state);
assert.equal(outcome.reason, "one-away");
state = outcome.state;
assert.equal(state.errors, api.ERRORS - 1);
for (let i = 0; i < 3; i++) {
  ["violon", "chêne", "brie", "Mars"].forEach(word => {
    state = api.toggle(state, word).state;
  });
  outcome = api.submit(state);
  assert.equal(outcome.reason, "wrong");
  state = outcome.state;
}
assert.equal(state.status, "lost");
assert.equal(api.submit(state).reason, "refused");
assert.throws(() => api.start(99), RangeError);
console.log("Quatre familles : énumération, refus, défaite et annulation OK");
