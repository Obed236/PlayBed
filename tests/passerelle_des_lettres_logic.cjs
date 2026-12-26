"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/passerelle-des-lettres/rules.js");

// Oracle indépendant : plus court chemin dans le graphe des mots, calculé
// sans l'API. Chaque passerelle doit être franchissable dans sa limite.
function shortest(level) {
  const words = [level.start, ...level.bank];
  const dist = new Map([[level.start, 0]]);
  const queue = [level.start];
  while (queue.length) {
    const word = queue.shift();
    for (const next of words) {
      if (dist.has(next)) continue;
      let diff = 0;
      for (let i = 0; i < word.length; i++) if (word[i] !== next[i]) diff += 1;
      if (diff === 1) { dist.set(next, dist.get(word) + 1); queue.push(next); }
    }
  }
  return dist.get(level.target);
}

assert.equal(api.levels.length, 6);
for (const [index, level] of api.levels.entries()) {
  assert.equal(new Set(level.bank).size, level.bank.length, "réserve sans doublon");
  assert.ok(level.bank.includes(level.target));
  assert.ok(!level.bank.includes(level.start));
  for (const word of level.bank) assert.equal(word.length, level.start.length);
  const best = shortest(level);
  assert.ok(best !== undefined && best <= level.limit,
    "passerelle " + (index + 1) + " franchissable en " + best + " pas");
  // L'indice répété mène toujours à l'arrivée dans la limite.
  let state = api.start(index);
  while (state.status === "playing") {
    const next = api.hint(state);
    assert.ok(next, "un indice existe tant que la partie est gagnable");
    state = api.play(state, next).state;
  }
  assert.equal(state.status, "won");
  assert.equal(api.moves(state), best);
  console.log("Passerelle " + (index + 1) + " : " + level.start + " → " + level.target +
    " en " + best + " pas (limite " + level.limit + ")");
}

// Refus : deux lettres changées, mot hors réserve, mot déjà utilisé.
let state = api.start(0); // MONT
assert.equal(api.play(state, "PORT").reason, "refused"); // 2 lettres
assert.equal(api.play(state, "XXXX").reason, "refused");
state = api.play(state, "PONT").state;
assert.equal(api.play(state, "PONT").reason, "refused"); // déjà utilisé
assert.equal(api.current(state), "PONT");
state = api.undo(state);
assert.equal(api.current(state), "MONT");
assert.equal(api.moves(state), 0);
// Défaite par épuisement des pas, puis annulation restauratrice.
state = api.start(0);
for (const word of ["MORT", "PORT", "PORE", "PARE"]) {
  if (state.status === "playing") state = api.play(state, word).state;
}
assert.ok(["won", "lost"].includes(state.status));
if (state.status === "lost") assert.equal(api.undo(state).status, "playing");
assert.throws(() => api.start(99), RangeError);
console.log("Passerelle des lettres : oracle, indice, refus et annulation OK");
