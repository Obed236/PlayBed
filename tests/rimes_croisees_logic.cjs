"use strict";
// Oracle Rimes croisées : solution unique par niveau, rejeux
// gagnants par les placements publics, défaite, indice,
// annulation, refus motivés.
const assert = require("node:assert");
const path = require("node:path");
const R = require(path.join(__dirname, "..", "studio", "games",
                            "rimes-croisees", "rules.js"));

assert.strictEqual(R.LEVELS.length, 6);
const expectedWords = [
  ["jour", "fleur", "toujours", "douceur"],
  ["pin", "eau", "jardin", "bateau"],
  ["vent", "jour", "chant", "toujours"],
  ["soleil", "bois", "sommeil", "voix"],
  ["horizon", "voyage", "maison", "message"],
  ["lumière", "île", "rivière", "tranquille"]
];

R.LEVELS.forEach((level, i) => {
  assert.strictEqual(level.lines.length, 4, "niveau " + (i + 1));
  assert.ok(level.words.length >= 4 && level.words.length <= 6);
  const sols = R.oracle(level);
  assert.strictEqual(sols.length, 1,
    "niveau " + (i + 1) + " : " + sols.length + " solutions");
  assert.deepStrictEqual(
    sols[0].map((w) => level.words[w].word), expectedWords[i]);
  // Rejeu gagnant par l'API publique.
  const state = R.createState(i);
  assert.strictEqual(R.evaluate(level, state.placements).filled,
                     false);
  sols[0].forEach((w, line) =>
    assert.strictEqual(R.place(state, line, w), true));
  const result = R.validate(state);
  assert.strictEqual(result.solved, true);
  assert.strictEqual(state.status, "won");
  assert.strictEqual(R.place(state, 0, sols[0][1]), false);
});

function fresh(levelIndex) { return R.createState(levelIndex); }

// Validation incomplète : aucun essai consommé.
{
  const s = fresh(0);
  R.place(s, 0, 0);
  const r = R.validate(s);
  assert.strictEqual(r.filled, false);
  assert.strictEqual(s.attempts, 0);
  assert.strictEqual(s.status, "playing");
}

// Défaite après trois validations complètes ratées.
{
  const s = fresh(0);
  // fleur, jour, douceur, toujours : rimes croisées inversées.
  [1, 0, 3, 2].forEach((w, line) => R.place(s, line, w));
  for (let k = 0; k < 3; k++) {
    const r = R.validate(s);
    assert.strictEqual(r.solved, false);
  }
  assert.strictEqual(s.attempts, 3);
  assert.strictEqual(s.status, "lost");
  assert.strictEqual(R.validate(s), null);
}

// Raisons distinctes : rime A, rime B, rimes identiques,
// syllabes, thème.
{
  const level = R.levelAt(0);
  // jour, fleur, douceur, toujours : A our/eur, B eur/our.
  let r = R.evaluate(level, [0, 1, 3, 2]);
  assert.strictEqual(r.rhymeA, false);
  assert.strictEqual(r.rhymeB, false);
  // jour, toujours, toujours impossible (doublon) : distinct.
  r = R.evaluate(level, [0, 2, 2, 3]);
  assert.strictEqual(r.distinct, false);
  assert.strictEqual(r.solved, false);
  // douceur au vers 1 : syllabes et thème faux.
  r = R.evaluate(level, [3, 1, 0, 2]);
  assert.strictEqual(r.lines[0].syllableOk, false);
  assert.strictEqual(r.lines[0].themeOk, false);
}

// Déménagement, remplacement, retrait, annulation.
{
  const s = fresh(2);
  assert.strictEqual(R.place(s, 0, 0), true);   // vent vers 1
  assert.strictEqual(R.place(s, 2, 0), true);   // déménage
  assert.deepStrictEqual(s.placements, [-1, -1, 0, -1]);
  assert.strictEqual(R.place(s, 2, 2), true);   // chant remplace
  assert.deepStrictEqual(s.placements, [-1, -1, 2, -1]);
  assert.strictEqual(R.remove(s, 2), true);
  assert.deepStrictEqual(s.placements, [-1, -1, -1, -1]);
  assert.strictEqual(R.undo(s), true);
  assert.deepStrictEqual(s.placements, [-1, -1, 2, -1]);
  assert.strictEqual(R.place(s, 9, 0), false);
  assert.strictEqual(R.place(s, 0, 99), false);
  assert.strictEqual(R.remove(s, 0), false);
}

// Indices suivis jusqu'à la victoire, sur chaque niveau.
R.LEVELS.forEach((level, i) => {
  const s = fresh(i);
  let guard = 0, applied;
  while ((applied = R.hint(s)) !== null && guard < 8) {
    assert.ok(applied.word);
    guard++;
  }
  assert.strictEqual(guard, 4, "niveau " + (i + 1));
  assert.strictEqual(R.validate(s).solved, true);
  assert.strictEqual(s.hints, 4);
});

// L'indice corrige un placement faux sans doublon.
{
  const s = fresh(5);
  R.place(s, 0, 4); // clairière au vers 1
  const applied = R.hint(s);
  assert.strictEqual(applied.line, 0);
  assert.strictEqual(applied.word, "lumière");
  assert.strictEqual(new Set(s.placements.filter((p) => p >= 0))
    .size, 1);
}

// Correction phonétique Neo : œil /œj/ ne rime pas avec
// soleil/sommeil /ɛj/ ; lumière compte deux syllabes en
// prononciation courante, comme la contrainte du vers 1.
{
  const l4 = R.levelAt(3);
  const oeil = l4.words.find((w) => w.word === "œil");
  assert.ok(oeil);
  assert.strictEqual(oeil.syllables, 1);
  assert.notStrictEqual(oeil.rhyme,
    l4.words.find((w) => w.word === "soleil").rhyme);
  assert.notStrictEqual(oeil.rhyme,
    l4.words.find((w) => w.word === "sommeil").rhyme);
  const l6 = R.levelAt(5);
  assert.strictEqual(l6.lines[0].syllables, 2);
  assert.strictEqual(
    l6.words.find((w) => w.word === "lumière").syllables, 2);
}

assert.strictEqual(R.createState(6), null);
assert.strictEqual(R.createState(-1), null);
console.log("rimes_croisees_logic OK");
