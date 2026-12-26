"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/ordre-du-defile/rules.js");

// Solveur indépendant : énumère toutes les permutations des participants
// et ne garde que celles qui respectent chaque indice, sans passer par
// l'API de jeu pour décider.
function holds(clue, order) {
  const pos = {};
  order.forEach((name, i) => { pos[name] = i; });
  const [kind, a, b, c] = clue;
  if (kind === "pos") return pos[a] === b;
  if (kind === "before") return pos[a] < pos[b];
  if (kind === "just") return pos[b] === pos[a] + 1;
  if (kind === "adj") return Math.abs(pos[a] - pos[b]) === 1;
  if (kind === "apart") return Math.abs(pos[a] - pos[b]) > 1;
  if (kind === "between")
    return (pos[b] < pos[a] && pos[a] < pos[c]) ||
           (pos[c] < pos[a] && pos[a] < pos[b]);
  throw new Error("indice inconnu " + kind);
}
function permutations(items) {
  if (items.length <= 1) return [items];
  const result = [];
  items.forEach((item, i) => {
    const rest = items.filter((_, j) => j !== i);
    permutations(rest).forEach(tail => result.push([item, ...tail]));
  });
  return result;
}

assert.equal(api.levels.length, 6);
api.levels.forEach((level, index) => {
  assert.ok(level.people.length >= 6 && level.people.length <= 7);
  assert.equal(new Set(level.people).size, level.people.length);
  const solutions = permutations(level.people)
    .filter(order => level.clues.every(clue => holds(clue, order)));
  assert.equal(solutions.length, 1, "solution unique, défilé " + (index + 1));
  let state = api.start(index);
  solutions[0].forEach(person => {
    const outcome = api.place(state, person);
    assert.equal(outcome.reason, "placed");
    state = outcome.state;
  });
  assert.deepEqual(api.faults(state), []);
  const validated = api.validate(state);
  assert.equal(validated.reason, "won");
  assert.equal(validated.state.status, "won");
  console.log("Défilé " + (index + 1) + " : " + level.people.length +
    " participants, " + level.clues.length + " indices, ordre unique " +
    solutions[0].join(" > "));
});

// Refus, retrait, annulation, validation incomplète.
let state = api.start(0);
assert.equal(api.validate(state).reason, "incomplete");
assert.equal(api.place(state, "Zorro").reason, "refused");
state = api.place(state, "Alba").state;
assert.equal(api.place(state, "Alba").reason, "refused");
state = api.place(state, "Bruno").state;
state = api.remove(state, 0).state;
assert.deepEqual(state.order, ["Bruno"]);
assert.equal(api.remove(state, 5).reason, "refused");
state = api.undo(state);
assert.deepEqual(state.order, ["Alba", "Bruno"]);
state = api.undo(state);
assert.deepEqual(state.order, ["Alba"]);

// Défaite : ordre complet fautif, trois validations, annulation.
state = api.start(0);
[...api.levels[0].people].reverse().forEach(person => {
  state = api.place(state, person).state;
});
assert.ok(api.faults(state).length >= 1);
for (let i = 0; i < 3; i++) state = api.validate(state).state;
assert.equal(state.status, "lost");
assert.equal(api.validate(state).reason, "refused");
assert.equal(api.undo(state),state);
assert.equal(state.attempts,0);
assert.equal(api.remove(state,0).reason,"refused");
state=api.start();
assert.equal(state.status,"playing");
assert.equal(state.attempts,3);
assert.throws(() => api.start(99), RangeError);
console.log("Ordre du défilé : solveur, refus, défaite et annulation OK");
