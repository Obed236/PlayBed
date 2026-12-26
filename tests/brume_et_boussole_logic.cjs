"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/brume-et-boussole/rules.js");

// Oracle indépendant : énumère les 2^10 suites de décisions et rejoue les
// jauges sans passer par l'API, puis compare avec l'état final de l'API.
function oracle(voyage, choices) {
  const gauges = voyage.start.slice();
  for (let night = 0; night < choices.length; night++) {
    const delta = voyage.nights[night].choices[choices[night]].delta;
    for (let i = 0; i < 3; i++) gauges[i] += delta[i];
    if (gauges.some(v => v < 1 || v > 9)) return { status: "lost", gauges, night: night + 1 };
  }
  return { status: "won", gauges, night: choices.length };
}

assert.equal(api.voyages.length, 3);
for (const [index, voyage] of api.voyages.entries()) {
  assert.equal(voyage.nights.length, 10);
  let wins = 0;
  for (let mask = 0; mask < 1024; mask++) {
    const choices = Array.from({ length: 10 }, (_, i) => (mask >> i) & 1);
    const expected = oracle(voyage, choices);
    let state = api.start(index);
    for (const choice of choices) {
      if (state.status !== "playing") break;
      state = api.choose(state, choice).state;
    }
    assert.equal(state.status, expected.status, "statut, traversée " + (index + 1));
    assert.deepEqual(state.gauges, expected.gauges);
    assert.equal(state.night, expected.night);
    if (expected.status === "won") wins += 1;
  }
  // Ni impossible, ni gagné d'avance : une minorité de routes arrive au port.
  assert.ok(wins > 50 && wins < 600, "routes gagnantes : " + wins);
  console.log("Traversée " + (index + 1) + " : " + wins + " routes gagnantes sur 1024");
}

// Annulation après naufrage, choix invalides, jauge fragile.
let state = api.start(0);
for (let i = 0; i < 10 && state.status === "playing"; i++) state = api.choose(state, 0).state;
if (state.status === "lost") {
  const back = api.undo(state);
  assert.equal(back.status, "playing");
  assert.equal(back.night, state.night - 1);
}
assert.equal(api.choose(api.start(0), 2).reason, "unavailable");
assert.equal(api.choose(api.start(0), -1).reason, "unavailable");
assert.throws(() => api.start(99), RangeError);
const fragile = api.start(0);
fragile.gauges = [9, 5, 5];
assert.equal(api.weakest(fragile), 0);
fragile.gauges = [5, 1, 5];
assert.equal(api.weakest(fragile), 1);
console.log("Brume et boussole : oracle exhaustif, annulation et jauges OK");
