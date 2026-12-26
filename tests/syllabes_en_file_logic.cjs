"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/syllabes-en-file/rules.js");
// Énumération indépendante : parmi toutes les suites de tuiles de la
// longueur du mot, une seule forme le mot de la définition, et les
// leurres ne peuvent pas s'y glisser.
assert.equal(api.rounds.length, 8);
api.rounds.forEach((round, index) => {
  const tiles = api.tilesOf(round);
  assert.equal(tiles.length, round.syllables.length + round.decoys.length);
  const word = round.syllables.join("");
  let solutions = 0;
  (function visit(chosen, used) {
    if (chosen.length === round.syllables.length) {
      if (chosen.map(i => tiles[i].text).join("") === word) solutions++;
      return;
    }
    tiles.forEach((_, i) => {
      if (!used.includes(i)) visit([...chosen, i], [...used, i]);
    });
  })([], []);
  assert.equal(solutions, 1, "mot unique, manche " + (index + 1));
  // Partie gagnante via l'API, dans l'ordre des syllabes.
  let state = api.start(index);
  round.syllables.forEach((syllable, order) => {
    assert.equal(api.hint(state), syllable);
    const tileIndex = tiles.findIndex(t => t.order === order);
    const outcome = api.pick(state, tileIndex);
    assert.ok(["placed", "won"].includes(outcome.reason));
    state = outcome.state;
  });
  assert.equal(state.status, "won");
  assert.equal(api.wordOf(round), word);
  console.log("Manche " + (index + 1) + " : " + word + " (" +
    round.syllables.length + " syllabes, " + round.decoys.length + " leurres)");
});
let state = api.start(0);
const tiles = api.tilesOf(api.rounds[0]);
const decoy = tiles.findIndex(t => t.order === -1);
assert.equal(api.pick(state, 99).reason, "refused");
let wrong = api.pick(state, decoy);
assert.equal(wrong.reason, "wrong");
assert.equal(wrong.state.errors, 1);
state = api.undo(wrong.state);
assert.equal(state.errors, 0);
// Trois erreurs perdent la manche, annulation rouvre.
let lost = api.start(0);
for (let i = 0; i < api.MAX_ERRORS; i++) lost = api.pick(lost, decoy).state;
assert.equal(lost.status, "lost");
assert.equal(api.pick(lost, decoy).reason, "refused");
assert.equal(api.undo(lost).status, "playing");
assert.throws(() => api.start(99), RangeError);
console.log("Syllabes en file : unicité, leurres, défaite et annulation OK");
