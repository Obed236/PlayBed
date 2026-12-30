'use strict';
const assert = require('assert');
const R = require('../studio/games/boussole-des-articles/rules.js');

assert.strictEqual(R.LEVELS.length, 6, '6 niveaux');
const seenGlobally = new Set();
R.LEVELS.forEach((level, i) => {
  const names = level.words.map(w => w[0]);
  assert.strictEqual(new Set(names).size, names.length,
    'noms uniques niveau ' + (i + 1));
  names.forEach(n => {
    assert.ok(!seenGlobally.has(n), 'nom jamais repete : ' + n);
    seenGlobally.add(n);
  });
  // Equilibre un/une et articles valides : solution unique
  const uns = level.words.filter(w => w[1] === 'un').length;
  const unes = level.words.filter(w => w[1] === 'une').length;
  assert.strictEqual(uns + unes, names.length,
    'articles valides niveau ' + (i + 1));
  assert.strictEqual(uns, unes, 'equilibre un/une niveau ' + (i + 1));
  assert.ok(names.length >= 8 && names.length <= 12,
    'taille niveau ' + (i + 1));
  level.words.forEach(([name], j) => {
    assert.strictEqual(R.wordIndexOf(i, name), j);
  });
  assert.strictEqual(R.wordIndexOf(i, 'zèbre'), -1);
  // Ordre d'affichage : permutation, jamais plus de 2 articles
  // identiques a la suite (pas de serie devinable)
  assert.deepStrictEqual(level.order.slice().sort(), names.slice().sort(),
    'permutation niveau ' + (i + 1));
  const articles = level.order.map(
    n => level.words[R.wordIndexOf(i, n)][1]);
  for (let k = 0; k + 2 < articles.length; k++) {
    assert.ok(!(articles[k] === articles[k + 1] &&
      articles[k] === articles[k + 2]),
      'pas de serie de 3 niveau ' + (i + 1) + ' position ' + k);
  }
});

// Rejeu gagnant de chaque niveau, ordre inverse
R.LEVELS.forEach((level, i) => {
  const s = R.createState(i);
  level.words.slice().reverse().forEach(([name, article]) => {
    const res = R.choose(s, name, article);
    assert.ok(res.ok && res.correct, article + ' ' + name);
  });
  assert.ok(s.won, 'victoire niveau ' + (i + 1));
  assert.strictEqual(s.errors, 0);
  assert.strictEqual(
    R.choose(s, level.words[0][0], level.words[0][1]).ok, false,
    'grille fermee apres victoire');
});

// Erreurs sans perte, validations d'entree
const s = R.createState(0);
assert.strictEqual(R.choose(s, 'zèbre', 'une').ok, false, 'nom hors niveau');
assert.strictEqual(R.choose(s, 'chat', 'le').ok, false, 'article invalide');
let res = R.choose(s, 'chat', 'une');
assert.ok(res.ok && !res.correct && s.errors === 1, 'erreur comptee');
assert.strictEqual(R.foundCount(s), 0, 'erreur sans verrouillage');
res = R.choose(s, 'chat', 'un');
assert.ok(res.ok && res.correct, 'bonne reponse apres erreur');
assert.strictEqual(R.choose(s, 'chat', 'un').ok, false, 'carte deja trouvee');

// Annulation : defait la carte du joueur, jamais celle d'indice
assert.ok(R.undo(s).ok);
assert.strictEqual(R.foundCount(s), 0);
assert.strictEqual(R.undo(s).ok, false, 'rien a annuler');
const h = R.hint(s);
assert.ok(h.ok && s.found[h.index] && s.lockedByHint[h.index]);
assert.strictEqual(R.undo(s).ok, false, 'carte d indice non defaite');
assert.ok(s.found[h.index], 'carte d indice intacte');

// Indices jusqu'a la victoire sur chaque niveau
R.LEVELS.forEach((level, i) => {
  const t = R.createState(i);
  let guard = 0;
  while (!t.won && guard++ < 20) assert.ok(R.hint(t).ok);
  assert.ok(t.won, 'victoire par indices niveau ' + (i + 1));
  assert.strictEqual(t.hints, level.words.length);
  assert.strictEqual(R.hint(t).ok, false, 'indice apres victoire refuse');
});

// Melange joueur + indice + annulation + erreur : invariants
R.LEVELS.forEach((level, i) => {
  const t = R.createState(i);
  const [name, article] = level.words[level.words.length - 1];
  const wrong = article === 'un' ? 'une' : 'un';
  assert.ok(R.choose(t, name, wrong).correct === false);
  assert.ok(R.choose(t, name, article).correct);
  assert.ok(R.hint(t).ok);
  assert.ok(R.undo(t).ok, 'annule la carte joueur niveau ' + (i + 1));
  t.found.forEach((found, j) => {
    if (t.lockedByHint[j]) assert.ok(found, 'indice jamais defait');
  });
  assert.strictEqual(R.foundCount(t), 1, 'reste la carte d indice');
  assert.strictEqual(t.errors, 1);
});

console.log('boussole logic: OK (6 niveaux, equilibre un/une, rejeux, erreurs, indice, annulation)');
