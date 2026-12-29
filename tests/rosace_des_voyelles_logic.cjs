'use strict';
const assert = require('node:assert');
const R = require('../studio/games/rosace-des-voyelles/rules.js');

// Oracle independant : extraction des voyelles reimplementee ici.
function oracleVowels(word) {
  const folded = word.toLowerCase().replace(/œ/g, 'oe').replace(/æ/g, 'ae')
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  return [...folded].filter((c) => 'aeiou'.includes(c));
}

assert.strictEqual(R.LEVELS.length, 6);
const seen = new Set();
R.LEVELS.forEach((level, i) => {
  assert.strictEqual(level.words.length, 10, `niveau ${i + 1}: 10 mots`);
  const targets = level.words.filter(
    (w) => oracleVowels(w).join() === level.pattern.join());
  assert.strictEqual(targets.length, R.TARGETS_PER_LEVEL,
    `niveau ${i + 1}: exactement 4 cibles (${targets})`);
  level.words.forEach((w) => {
    assert.ok(!seen.has(w), `mot repete: ${w}`);
    seen.add(w);
    assert.deepStrictEqual(R.vowelsOf(w), oracleVowels(w), w);
    assert.strictEqual(R.isTarget(i, w),
      oracleVowels(w).join() === level.pattern.join(), w);
    assert.ok(!w.includes('y'), `pas de y ambigu: ${w}`);
  });
  // Jamais deux cibles cote a cote dans l'affichage.
  for (let k = 1; k < level.words.length; k++) {
    assert.ok(!(targets.includes(level.words[k]) &&
      targets.includes(level.words[k - 1])),
      `niveau ${i + 1}: cibles adjacentes`);
  }
});
assert.strictEqual(seen.size, 60);

// Partie complete niveau 1 : leurre, cibles, victoire.
let s = R.createState(0);
let decoy = R.LEVELS[0].words.find((w) => !R.isTarget(0, w));
let r = R.choose(s, decoy);
assert.strictEqual(r.correct, false);
assert.strictEqual(s.errors, 1);
assert.ok(r.reason.includes('pas A → E'), r.reason);
const targets0 = R.LEVELS[0].words.filter((w) => R.isTarget(0, w));
targets0.forEach((w, k) => {
  r = R.choose(s, w);
  assert.strictEqual(r.correct, true, w);
  assert.strictEqual(r.won, k === targets0.length - 1, w);
});
assert.strictEqual(s.won, true);
assert.strictEqual(R.choose(s, decoy).ok, false);
assert.strictEqual(R.hint(s).ok, false);

// Indice puis annulation : le petale d'indice reste, celui du
// joueur part, et la victoire s'annule proprement.
s = R.createState(5);
r = R.hint(s);
assert.strictEqual(r.ok, true);
assert.ok(R.isTarget(5, r.word));
assert.strictEqual(R.undo(s).ok, false, 'indice non annulable');
const rest = R.LEVELS[5].words.filter(
  (w) => R.isTarget(5, w) && !s.found.includes(w));
rest.forEach((w) => R.choose(s, w));
assert.strictEqual(s.won, true);
r = R.undo(s);
assert.strictEqual(r.ok, true);
assert.strictEqual(s.won, false);
assert.strictEqual(s.found.length, 3);
r = R.choose(s, r.word);
assert.strictEqual(r.won, true);

// Mot hors niveau et doublon refuses sans erreur comptee.
s = R.createState(2);
assert.strictEqual(R.choose(s, 'introuvable').ok, false);
const t = R.LEVELS[2].words.find((w) => R.isTarget(2, w));
R.choose(s, t);
assert.strictEqual(R.choose(s, t).ok, false);
assert.strictEqual(s.errors, 0);

// Invariants sur operations pseudo-aleatoires deterministes.
let seed = 42;
const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
for (let lvl = 0; lvl < 6; lvl++) {
  s = R.createState(lvl);
  for (let step = 0; step < 20000; step++) {
    const w = R.LEVELS[lvl].words[Math.floor(rnd() * 10)];
    const pick = rnd();
    if (pick < 0.7) R.choose(s, w);
    else if (pick < 0.85) R.hint(s);
    else R.undo(s);
    assert.ok(s.found.length <= R.TARGETS_PER_LEVEL);
    assert.strictEqual(new Set(s.found).size, s.found.length);
    s.found.forEach((f) => assert.ok(R.isTarget(lvl, f), f));
    assert.strictEqual(s.won, s.found.length === R.TARGETS_PER_LEVEL);
    assert.strictEqual(s.history.length, s.found.length);
  }
}

console.log('rosace-des-voyelles logic OK');
