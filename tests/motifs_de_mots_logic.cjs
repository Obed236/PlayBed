"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/motifs-de-mots/rules.js");

// Énumération indépendante des motifs : normalisation et calcul du motif
// refaits ici, sans passer par l'API, pour vérifier chaque manche.
function normalize(word) {
  return word.toLowerCase().normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "").replace(/œ/g, "oe").replace(/æ/g, "ae");
}
function patternOf(word) {
  const seen = new Map();
  return [...normalize(word)].map(letter => {
    if (!seen.has(letter)) seen.set(letter, seen.size + 1);
    return seen.get(letter);
  });
}

assert.equal(api.rounds.length, 8);
api.rounds.forEach((round, index) => {
  assert.equal(round.options.length, 6);
  assert.equal(new Set(round.options.map(normalize)).size, 6,
    "options distinctes, manche " + (index + 1));
  assert.ok(round.options.includes(round.answer));
  assert.deepEqual(patternOf(round.answer), round.pattern,
    "la réponse suit le motif, manche " + (index + 1));
  round.options.forEach(word =>
    assert.equal(normalize(word).length, round.pattern.length,
      "même longueur pour toutes les options, manche " + (index + 1)));
  const fitting = round.options.filter(word =>
    JSON.stringify(patternOf(word)) === JSON.stringify(round.pattern));
  assert.ok(fitting.length >= 2,
    "au moins un leurre respecte aussi le motif, manche " + (index + 1));
  assert.ok(fitting.includes(round.answer));
  let state = api.start(index);
  const outcome = api.choose(state, round.answer);
  assert.equal(outcome.reason, "won");
  assert.equal(outcome.state.status, "won");
  console.log("Manche " + (index + 1) + " : motif " + round.pattern.join("-") +
    ", " + fitting.length + " propositions au motif, réponse « " +
    round.answer + " »");
});

// Refus, indice, annulation, défaite après trois erreurs.
let state = api.start(0);
assert.equal(api.choose(state, "banane").reason, "refused");
const hinted = api.hint(state);
assert.equal(hinted.reason, "hint");
assert.ok(hinted.text.includes("P"));
assert.equal(api.hint(hinted.state).reason, "refused");
state = api.undo(hinted.state);
assert.equal(state.hinted, false);
const wrongWords = api.rounds[0].options
  .filter(word => word !== api.rounds[0].answer).slice(0, 3);
wrongWords.forEach(word => {
  const outcome = api.choose(state, word);
  assert.equal(outcome.reason, "wrong");
  state = outcome.state;
  assert.equal(api.choose(state, word).reason, "refused");
});
assert.equal(state.status, "lost");
assert.equal(api.choose(state, api.rounds[0].answer).reason, "refused");
state = api.undo(state);
assert.equal(state.status, "playing");
assert.equal(state.attempts, 1);
assert.throws(() => api.start(99), RangeError);
console.log("Motifs de mots : énumération, indice, défaite et annulation OK");
