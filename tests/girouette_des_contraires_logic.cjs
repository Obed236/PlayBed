'use strict';
const assert = require('assert');
const R = require('../studio/games/girouette-des-contraires/rules.js');

assert.strictEqual(R.LEVELS.length, 6, '6 niveaux');
R.LEVELS.forEach((level, i) => {
  const words = R.allWords(i);
  assert.strictEqual(new Set(words).size, words.length,
    'mots uniques niveau ' + (i + 1));
  assert.strictEqual(level.intruders.length, 2, '2 intrus niveau ' + (i + 1));
  assert.strictEqual(words.length, level.pairs.length * 2 + 2,
    'taille grille niveau ' + (i + 1));
  // Unicite par construction : dimensions des paires toutes
  // distinctes, dimensions des intrus hors de celles des paires.
  const dims = level.pairs.map(p => p[2]);
  assert.strictEqual(new Set(dims).size, dims.length,
    'dimensions distinctes niveau ' + (i + 1));
  level.intruders.forEach(([word, dim]) => {
    assert.ok(!dims.includes(dim),
      'intrus ' + word + ' hors dimensions niveau ' + (i + 1));
    assert.strictEqual(R.pairIndexOf(i, word), -1,
      'intrus sans paire ' + word);
  });
  level.pairs.forEach(([a, b], j) => {
    assert.notStrictEqual(a, b, 'paire non triviale');
    assert.strictEqual(R.pairIndexOf(i, a), j);
    assert.strictEqual(R.pairIndexOf(i, b), j);
  });
  // Ordre d'affichage : permutation, aucune paire adjacente.
  assert.deepStrictEqual(level.order.slice().sort(), words.slice().sort(),
    'permutation niveau ' + (i + 1));
  for (let k = 0; k + 1 < level.order.length; k++) {
    const x = R.pairIndexOf(i, level.order[k]);
    const y = R.pairIndexOf(i, level.order[k + 1]);
    assert.ok(x === -1 || x !== y,
      'paire non adjacente niveau ' + (i + 1) + ' position ' + k);
  }
});

// Rejeu gagnant de chaque niveau, dans l'ordre inverse des paires
R.LEVELS.forEach((level, i) => {
  const s = R.createState(i);
  level.pairs.slice().reverse().forEach(([a, b]) => {
    assert.ok(R.choose(s, b).ok);
    const res = R.choose(s, a);
    assert.ok(res.ok && res.paired, 'paire ' + a + '/' + b);
  });
  assert.ok(s.won, 'victoire niveau ' + (i + 1));
  assert.strictEqual(s.errors, 0);
  assert.strictEqual(R.choose(s, level.intruders[0][0]).ok, false,
    'grille fermee apres victoire');
});

// Erreurs sans perte, selection, intrus
const s = R.createState(0);
assert.strictEqual(R.choose(s, 'banane').ok, false, 'mot hors grille');
assert.ok(R.choose(s, 'chaud').ok);
assert.strictEqual(s.selected, 'chaud');
assert.ok(R.choose(s, 'chaud').ok, 'retoucher deselectionne');
assert.strictEqual(s.selected, null);
assert.ok(R.choose(s, 'chaud').ok);
let res = R.choose(s, 'rond');
assert.ok(res.ok && !res.paired && s.errors === 1, 'intrus refuse sans perte');
assert.strictEqual(s.selected, null);
assert.ok(R.choose(s, 'grand').ok);
res = R.choose(s, 'haut');
assert.ok(res.ok && !res.paired && s.errors === 2, 'croisement refuse');
assert.ok(R.choose(s, 'chaud').ok);
res = R.choose(s, 'froid');
assert.ok(res.ok && res.paired, 'vraie paire apres erreurs');
assert.strictEqual(R.choose(s, 'chaud').ok, false, 'paire deja trouvee');

// Annulation : defait la paire du joueur, jamais celle d'indice
assert.ok(R.undo(s).ok);
assert.strictEqual(R.foundCount(s), 0);
assert.strictEqual(R.undo(s).ok, false, 'rien a annuler');
const h = R.hint(s);
assert.ok(h.ok && s.found[h.pair] && s.lockedByHint[h.pair]);
assert.strictEqual(R.undo(s).ok, false, 'paire d indice non defaite');
assert.ok(s.found[h.pair], 'paire d indice intacte');

// Indices jusqu'a la victoire sur chaque niveau
R.LEVELS.forEach((level, i) => {
  const t = R.createState(i);
  let guard = 0;
  while (!t.won && guard++ < 20) assert.ok(R.hint(t).ok);
  assert.ok(t.won, 'victoire par indices niveau ' + (i + 1));
  assert.strictEqual(t.hints, level.pairs.length);
  assert.strictEqual(R.hint(t).ok, false, 'indice apres victoire refuse');
});

// Melange joueur + indice + annulation : invariant
R.LEVELS.forEach((level, i) => {
  const t = R.createState(i);
  const [a, b] = level.pairs[level.pairs.length - 1];
  assert.ok(R.choose(t, a).ok && R.choose(t, b).paired);
  assert.ok(R.hint(t).ok);
  assert.ok(R.undo(t).ok, 'annule la paire joueur niveau ' + (i + 1));
  t.found.forEach((found, j) => {
    if (t.lockedByHint[j]) assert.ok(found, 'indice jamais defait');
  });
  assert.strictEqual(R.foundCount(t), 1, 'reste la paire d indice');
});

console.log('girouette logic: OK (6 niveaux, unicite par dimensions, rejeux, erreurs, indice, annulation)');
