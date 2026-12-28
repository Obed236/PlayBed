"use strict";
// Oracle Chemin des nombres : solution unique par niveau
// (voisins du roi), rejeux gagnants par les placements
// publics, validation libre, indice, annulation, refus motivés.
const assert = require("node:assert");
const path = require("node:path");
const R = require(path.join(__dirname, "..", "studio", "games",
                            "chemin-des-nombres", "rules.js"));

assert.strictEqual(R.LEVELS.length, 6);
const expectedSizes = [[4, 4], [4, 5], [5, 5], [5, 6], [6, 6],
                       [6, 7]];
const expectedClues = [7, 9, 10, 12, 14, 16];

R.LEVELS.forEach((level, i) => {
  assert.deepStrictEqual([level.rows, level.cols],
                         expectedSizes[i], "niveau " + (i + 1));
  const n = R.size(level);
  assert.strictEqual(level.clues.length, n);
  assert.strictEqual(level.solution.length, n);
  assert.strictEqual(
    level.clues.filter((v) => v > 0).length, expectedClues[i],
    "indices niveau " + (i + 1));
  // Indices conformes à la solution, 1 et N toujours donnés.
  level.clues.forEach((v, cell) => {
    if (v > 0) assert.strictEqual(level.solution[cell], v);
  });
  assert.ok(level.clues.includes(1));
  assert.ok(level.clues.includes(n));
  // Unicité prouvée par l'oracle (comptage plafonné à 2),
  // et solution de l'oracle identique à celle embarquée.
  assert.strictEqual(R.countSolutions(level, 2), 1,
    "niveau " + (i + 1) + " non unique");
  assert.deepStrictEqual(R.solve(level), level.solution);
  assert.strictEqual(R.evaluate(level, level.solution).solved,
                     true);
  // Rejeu gagnant par l'API publique, dans l'ordre du chemin.
  const state = R.createState(i);
  assert.strictEqual(R.evaluate(level, state.grid).complete,
                     false);
  for (let v = 1; v <= n; v++) {
    const cell = level.solution.indexOf(v);
    if (R.isClue(level, cell)) continue;
    assert.strictEqual(R.place(state, cell, v), true,
      "placement " + v + " niveau " + (i + 1));
  }
  const result = R.validate(state);
  assert.strictEqual(result.solved, true);
  assert.strictEqual(state.status, "won");
  assert.strictEqual(R.nextSuggested(state), 0);
  // Après victoire, plus aucun placement.
  assert.strictEqual(R.place(state, 0, 2), false);
  assert.strictEqual(R.validate(state), null);
});

function fresh(levelIndex) { return R.createState(levelIndex); }

// Adjacence du roi : diagonale oui, distance 2 non, soi-même non.
{
  const lv = R.levelAt(0); // 4x4, cell = ligne*4+colonne
  assert.strictEqual(R.adjacent(lv, 0, 1), true);   // côté
  assert.strictEqual(R.adjacent(lv, 0, 5), true);   // diagonale
  assert.strictEqual(R.adjacent(lv, 0, 2), false);  // distance 2
  assert.strictEqual(R.adjacent(lv, 0, 10), false);
  assert.strictEqual(R.adjacent(lv, 5, 5), false);
}

// Validation libre : incomplète puis en conflit, jamais de
// perte, aucun essai consommé (modèle sans essais).
{
  const s = fresh(0);
  let r = R.validate(s);
  assert.strictEqual(r.complete, false);
  assert.strictEqual(s.status, "playing");
  // Grille complète mais chemin rompu : échanger 2 et 8 de la
  // solution (cases 14 et 1, toutes deux libres).
  const lv = R.levelAt(0);
  for (let v = 1; v <= 16; v++) {
    const cell = lv.solution.indexOf(v);
    if (!R.isClue(lv, cell)) R.place(s, cell, v);
  }
  R.place(s, 14, 8); // 8 déménage en case du 2
  R.place(s, 1, 2);
  r = R.evaluate(lv, s.grid);
  assert.strictEqual(r.complete, true);
  assert.strictEqual(r.solved, false);
  assert.ok(r.conflicts.length >= 2, JSON.stringify(r.conflicts));
  for (let k = 0; k < 5; k++) {
    assert.strictEqual(R.validate(s).solved, false);
    assert.strictEqual(s.status, "playing");
  }
  // Correction libre puis victoire.
  R.place(s, 1, 8);
  R.place(s, 14, 2);
  assert.strictEqual(R.validate(s).solved, true);
  assert.strictEqual(s.status, "won");
}

// Refus motivés : indice fixe, valeur indice, hors grille,
// doublon impossible par déménagement, retrait d'indice.
{
  const s = fresh(0);
  const lv = R.levelAt(0);
  const clueCell = lv.clues.indexOf(6); // case 2
  assert.strictEqual(R.place(s, clueCell, 3), false);
  assert.strictEqual(R.place(s, 0, 6), false); // valeur indice
  assert.strictEqual(R.place(s, -1, 3), false);
  assert.strictEqual(R.place(s, 16, 3), false);
  assert.strictEqual(R.place(s, 0, 0), false);
  assert.strictEqual(R.place(s, 0, 17), false);
  assert.strictEqual(R.remove(s, clueCell), false);
  assert.strictEqual(R.remove(s, 0), false); // vide
  // Déménagement : 3 placé puis déplacé, pas de doublon.
  assert.strictEqual(R.place(s, 0, 3), true);
  assert.strictEqual(R.place(s, 3, 3), true);
  assert.strictEqual(s.grid[0], 0);
  assert.strictEqual(s.grid[3], 3);
  assert.strictEqual(s.grid.filter((v) => v === 3).length, 1);
  // Remplacement : 4 prend la case de 3, 3 retourne en réserve.
  assert.strictEqual(R.place(s, 3, 4), true);
  assert.strictEqual(s.grid.includes(3), false);
  assert.strictEqual(R.nextSuggested(s), 2);
  // Retrait puis annulations en chaîne.
  assert.strictEqual(R.remove(s, 3), true);
  assert.strictEqual(R.undo(s), true);
  assert.strictEqual(s.grid[3], 4);
  assert.strictEqual(R.undo(s), true);
  assert.strictEqual(s.grid[3], 3);
  assert.strictEqual(R.undo(s), true);
  assert.strictEqual(s.grid[0], 3);
  assert.strictEqual(R.undo(s), true);
  assert.strictEqual(s.grid.includes(3), false);
  assert.strictEqual(R.undo(s), false);
}

// Conflits signalés en direct par evaluate, paires exactes.
{
  const lv = R.levelAt(0);
  const s = fresh(0);
  // 2 loin du 1 (case 15) et du 3 absent : conflit (1,2).
  R.place(s, 0, 2);
  let r = R.evaluate(lv, s.grid);
  assert.deepStrictEqual(r.conflicts, [[1, 2]]);
  // 2 à sa place (case 14, voisine du 1) : plus de conflit.
  R.place(s, 14, 2);
  r = R.evaluate(lv, s.grid);
  assert.deepStrictEqual(r.conflicts, []);
  // Doublon et indice modifié détectés sur grille brute.
  const raw = lv.solution.slice();
  raw[0] = raw[1];
  assert.strictEqual(R.evaluate(lv, raw).distinct, false);
  const raw2 = lv.solution.slice();
  raw2[lv.clues.indexOf(6)] = 9;
  assert.strictEqual(R.evaluate(lv, raw2).cluesOk, false);
  assert.strictEqual(R.evaluate(lv, raw2).solved, false);
}

// Indices suivis jusqu'à la victoire, sur chaque niveau :
// un indice par case libre, jamais sur une case indice.
R.LEVELS.forEach((level, i) => {
  const s = fresh(i);
  const free = R.size(level) - expectedClues[i];
  let guard = 0, applied;
  while ((applied = R.hint(s)) !== null && guard < 60) {
    assert.strictEqual(R.isClue(level, applied.cell), false);
    assert.strictEqual(level.solution[applied.cell],
                       applied.value);
    guard++;
  }
  assert.strictEqual(guard, free, "niveau " + (i + 1));
  assert.strictEqual(s.hints, free);
  assert.strictEqual(R.validate(s).solved, true);
});

// L'indice corrige un placement faux sans doublon.
{
  const s = fresh(0);
  R.place(s, 0, 2); // 2 en case du 9
  const applied = R.hint(s);
  // Première case différente : le 9 remplace le 2, qui
  // retourne dans la réserve sans doublon.
  assert.strictEqual(applied.value, 9);
  assert.strictEqual(applied.cell, 0);
  assert.strictEqual(s.grid[0], 9);
  assert.strictEqual(s.grid.includes(2), false);
  // Annuler l'indice restaure l'état précédent.
  assert.strictEqual(R.undo(s), true);
  assert.strictEqual(s.grid[0], 2);
}

assert.strictEqual(R.createState(6), null);
assert.strictEqual(R.createState(-1), null);
assert.strictEqual(R.levelAt(99), null);
console.log("chemin_des_nombres_logic OK");
