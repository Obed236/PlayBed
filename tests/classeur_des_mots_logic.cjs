'use strict';
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const R = require('../studio/games/classeur-des-mots/rules.js');

// Structure : 6 niveaux, tailles croissantes, 48 mots uniques.
assert.strictEqual(R.LEVELS.length, 6);
assert.deepStrictEqual(
  R.LEVELS.map((l) => l.words.length), [6, 7, 8, 8, 9, 10]);
const all = R.LEVELS.flatMap((l) => l.words);
assert.strictEqual(all.length, 48);
assert.strictEqual(new Set(all).size, 48, 'mot repete entre niveaux');
assert.strictEqual(
  new Set(all.map((w) => R.normalize(w))).size, 48,
  'forme normalisee repetee');

// Solution unique : chaque niveau est strictement trie selon la
// comparaison dictionnaire (accents ignores).
for (const level of R.LEVELS) {
  const sorted = [...level.words].sort(R.compareWords);
  assert.deepStrictEqual(sorted, level.words, level.title);
  for (let i = 1; i < level.words.length; i++) {
    assert.ok(R.compareWords(level.words[i - 1], level.words[i]) < 0,
      `${level.words[i - 1]} < ${level.words[i]}`);
  }
  // Affichage : permutation, aucun mot a sa place, pas deux mots
  // consecutifs de la solution cote a cote, premier affiche !=
  // premier de la solution.
  assert.deepStrictEqual(
    [...level.order].sort(), [...level.words].sort(), level.title);
  level.order.forEach((word, i) => {
    assert.notStrictEqual(word, level.words[i],
      `${word} deja a sa place`);
  });
  for (let i = 1; i < level.order.length; i++) {
    const prev = level.words.indexOf(level.order[i - 1]);
    const cur = level.words.indexOf(level.order[i]);
    assert.notStrictEqual(Math.abs(cur - prev), 1,
      'paire consecutive de la solution affichee, sens direct ou inverse');
  }
  assert.notStrictEqual(level.order[0], level.words[0]);
}

// Exemples d'aide hors des six listes : aucun mot cite entre
// guillemets dans la page ne doit appartenir aux niveaux, pour
// ne reveler aucun ordre a trouver.
{
  const html = fs.readFileSync(path.join(__dirname, '..', 'studio',
    'games', 'classeur-des-mots', 'index.html'), 'utf8');
  const cited = [...html.matchAll(/«\s*([^»]+?)\s*»/g)]
    .map((m) => m[1].trim());
  assert.ok(cited.length >= 4, 'exemples cites attendus');
  for (const word of cited) {
    assert.ok(!all.includes(word),
      `exemple d'aide present dans les niveaux : ${word}`);
  }
}

// Normalisation et comparaisons sensibles.
assert.strictEqual(R.normalize('école'), 'ecole');
assert.strictEqual(R.normalize('Château'), 'chateau');
assert.strictEqual(R.normalize('œuvre'), 'oeuvre');
assert.ok(R.compareWords('étoile', 'étude') < 0);
assert.ok(R.compareWords('chemin', 'chemise') < 0);
assert.ok(R.compareWords('loup', 'loutre') < 0);
assert.ok(R.compareWords('château', 'chaton') < 0);
assert.ok(R.compareWords('passage', 'passion') < 0);
assert.strictEqual(R.compareWords('école', 'ecole'), 0);

// Partie complete de chaque niveau, dans l'ordre solution.
for (let li = 0; li < R.LEVELS.length; li++) {
  const state = R.createState(li);
  // Mot hors niveau et mot trop tot : erreur seulement pour le second.
  assert.strictEqual(R.choose(state, 'introuvable').ok, false);
  const wrong = R.choose(state, R.LEVELS[li].words.at(-1));
  assert.strictEqual(wrong.correct, false);
  assert.strictEqual(state.errors, 1);
  assert.strictEqual(R.placedCount(state), 0);
  for (const word of R.LEVELS[li].words) {
    const res = R.choose(state, word);
    assert.strictEqual(res.correct, true, word);
  }
  assert.strictEqual(state.won, true);
  assert.strictEqual(R.nextWord(state), null);
  assert.strictEqual(R.choose(state, R.LEVELS[li].words[0]).ok, false);
  assert.strictEqual(R.hint(state).ok, false);
}

// Deja range, indice, annulation.
{
  const state = R.createState(0);
  assert.strictEqual(R.undo(state).ok, false);
  assert.strictEqual(R.choose(state, 'banane').correct, true);
  const again = R.choose(state, 'banane');
  assert.strictEqual(again.ok, false);
  assert.strictEqual(state.errors, 0);
  const h = R.hint(state);
  assert.strictEqual(h.word, 'citron');
  assert.strictEqual(state.hints, 1);
  // Le dernier range vient d'un indice : annulation refusee,
  // la file reste un prefixe de la solution.
  assert.strictEqual(R.undo(state).ok, false);
  assert.deepStrictEqual(state.placed, ['banane', 'citron']);
  assert.strictEqual(R.choose(state, 'fraise').correct, true);
  const u = R.undo(state);
  assert.strictEqual(u.word, 'fraise');
  assert.deepStrictEqual(state.placed, ['banane', 'citron']);
  assert.strictEqual(state.won, false);
  // Finir a l'indice : victoire, puis annulation refusee.
  while (!state.won) R.hint(state);
  assert.deepStrictEqual(state.placed, R.LEVELS[0].words);
  assert.strictEqual(R.undo(state).ok, false);
}

// Invariants sous operations deterministes pseudo-aleatoires :
// les mots ranges forment toujours un prefixe de la solution.
let seed = 20261229;
const rand = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
};
for (let li = 0; li < R.LEVELS.length; li++) {
  const state = R.createState(li);
  for (let step = 0; step < 400; step++) {
    const r = rand();
    if (r < 0.6) {
      const words = R.LEVELS[li].words;
      R.choose(state, words[Math.floor(rand() * words.length)]);
    } else if (r < 0.8) {
      R.hint(state);
    } else {
      R.undo(state);
    }
    assert.deepStrictEqual(
      state.placed, R.LEVELS[li].words.slice(0, state.placed.length));
    assert.strictEqual(state.history.length, state.placed.length);
    assert.strictEqual(
      state.won, state.placed.length === R.LEVELS[li].words.length);
    if (state.won) break;
  }
}

console.log('classeur_des_mots_logic OK');
