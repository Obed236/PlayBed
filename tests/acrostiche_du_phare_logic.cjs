'use strict';
const assert = require('assert');
const R = require('../studio/games/acrostiche-du-phare/rules.js');

assert.strictEqual(R.LEVELS.length, 6, '6 niveaux');
R.LEVELS.forEach((level, i) => {
  assert.strictEqual(level.rows.length, R.normalize(level.target).length,
    'une ligne par lettre, niveau ' + (i + 1));
  level.rows.forEach((row, j) => {
    assert.strictEqual(R.initial(row[1]), R.normalize(level.target)[j],
      'initiale juste niveau ' + (i + 1) + ' ligne ' + (j + 1));
    assert.notStrictEqual(R.initial(row[2]), R.normalize(level.target)[j],
      'initiale leurre differente niveau ' + (i + 1) + ' ligne ' + (j + 1));
    assert.deepStrictEqual(R.optionsFor(i, j).slice().sort(),
      [row[1], row[2]].sort(), 'options niveau ' + (i + 1));
  });
  assert.strictEqual(R.countSolutions(i), 1,
    'solution unique (oracle exhaustif) niveau ' + (i + 1));
});

// Rejeu gagnant + validation libre
R.LEVELS.forEach((level, i) => {
  const s = R.createState(i);
  assert.strictEqual(R.validate(s).ok, false, 'incomplet refuse sans perte');
  level.rows.forEach((row, j) => assert.ok(R.choose(s, j, row[2]).ok));
  assert.strictEqual(R.validate(s).ok, false, 'tout-leurre refuse');
  level.rows.forEach((row, j) => assert.ok(R.choose(s, j, row[1]).ok));
  const res = R.validate(s);
  assert.ok(res.ok && s.won, 'victoire niveau ' + (i + 1));
  assert.strictEqual(R.spelled(s), R.normalize(level.target));
});

// Refus, annulation, indice verrouille
const s = R.createState(0);
assert.strictEqual(R.choose(s, 0, 'Banane').ok, false, 'mot non propose');
assert.ok(R.choose(s, 0, 'Voilier').ok);
assert.ok(R.undo(s).ok);
assert.strictEqual(s.picks[0], null);
assert.strictEqual(R.undo(s).ok, false, 'rien a annuler');
const h = R.hint(s);
assert.ok(h.ok && s.locked[h.row] && s.picks[h.row] === R.LEVELS[0].rows[h.row][1]);
assert.strictEqual(R.choose(s, h.row, R.LEVELS[0].rows[h.row][2]).ok, false,
  'ligne verrouillee par indice');
// Indices jusqu'a la victoire
let guard = 0;
while (!R.validate(s).ok && guard++ < 20) R.hint(s);
assert.ok(s.won, 'victoire par indices');

console.log('acrostiche logic: OK (6 niveaux, unicite oracle, rejeux, indice)');
