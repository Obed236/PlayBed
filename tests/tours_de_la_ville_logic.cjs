"use strict";
// Tests indépendants Tours de la ville : solveur exhaustif par
// permutations de lignes, unicité de chaque grille, rejeu gagnant,
// validations ratées, indice et annulation.
const assert = require("node:assert");
const R = require("../studio/games/tours-de-la-ville/rules.js");

function visible(seq) {
  let best = 0, count = 0;
  for (const v of seq) if (v > best) { best = v; count++; }
  return count;
}
function permutations(values) {
  if (values.length <= 1) return [values];
  const out = [];
  values.forEach((v, i) => {
    const rest = [...values.slice(0, i), ...values.slice(i + 1)];
    for (const p of permutations(rest)) out.push([v, ...p]);
  });
  return out;
}
// Solveur indépendant : énumère les grilles compatibles avec les
// indices gauche/droite et l'unicité par colonne, puis filtre haut/bas.
function solveAll(level) {
  const n = level.size;
  const perms = permutations(Array.from({length: n}, (_, i) => i + 1));
  const rowCandidates = [];
  for (let r = 0; r < n; r++)
    rowCandidates.push(perms.filter(p =>
      visible(p) === level.left[r] &&
      visible([...p].reverse()) === level.right[r]));
  const solutions = [];
  const chosen = [];
  const usedCols = Array.from({length: n}, () => new Set());
  (function bt(r) {
    if (solutions.length > 1) return;
    if (r === n) {
      for (let c = 0; c < n; c++) {
        const col = chosen.map(row => row[c]);
        if (visible(col) !== level.top[c]) return;
        if (visible([...col].reverse()) !== level.bottom[c]) return;
      }
      solutions.push(chosen.map(row => [...row]));
      return;
    }
    for (const p of rowCandidates[r]) {
      if (p.some((v, c) => usedCols[c].has(v))) continue;
      p.forEach((v, c) => usedCols[c].add(v));
      chosen.push(p); bt(r + 1); chosen.pop();
      p.forEach((v, c) => usedCols[c].delete(v));
    }
  })(0);
  return solutions;
}

assert.strictEqual(R.levels.length, 6, "six grilles");
for (const [i, level] of R.levels.entries()) {
  const solutions = solveAll(level);
  assert.strictEqual(solutions.length, 1,
    `grille ${i + 1} (${level.name}) : solution unique`);
  assert.deepStrictEqual(solutions[0], level.solution,
    `grille ${i + 1} : la solution déclarée est celle du solveur`);
  assert.ok(R.isSolved(level, level.solution), `grille ${i + 1} conforme`);

  // Rejeu gagnant case par case via l'API publique.
  let state = R.start(i);
  for (let r = 0; r < level.size; r++)
    for (let c = 0; c < level.size; c++) {
      const out = R.setCell(state, r, c, level.solution[r][c]);
      assert.notStrictEqual(out.reason, "refused");
      state = out.state;
    }
  assert.strictEqual(state.status, "won", `grille ${i + 1} gagnée au rejeu`);

  // Une hauteur fausse empêche la victoire ; l'indice la désigne.
  let wrong = R.start(i);
  const bad = level.solution[0][0] === 1 ? 2 : 1;
  wrong = R.setCell(wrong, 0, 0, bad).state;
  assert.strictEqual(wrong.status, "playing");
  const h = R.hint(wrong);
  assert.deepStrictEqual(h, {r: 0, c: 0, value: level.solution[0][0]});

  // Trois validations ratées font perdre, l'annulation relance.
  let checked = R.start(i);
  for (let k = 0; k < R.MAX_CHECKS; k++) checked = R.check(checked).state;
  assert.strictEqual(checked.status, "lost", `grille ${i + 1} perdue après 3 validations`);
  checked = R.undo(checked);
  assert.strictEqual(checked.status, "playing");
  assert.strictEqual(checked.checks, R.MAX_CHECKS - 1);

  // Refus : hors grille, hauteur invalide, cycle complet.
  const s0 = R.start(i);
  assert.strictEqual(R.setCell(s0, -1, 0, 1).reason, "refused");
  assert.strictEqual(R.setCell(s0, 0, 0, level.size + 1).reason, "refused");
  let cyc = s0;
  for (let k = 0; k <= level.size; k++) cyc = R.cycle(cyc, 0, 0).state;
  assert.strictEqual(cyc.grid[0][0], 0, "le cycle revient à la case vide");
  // Annulation d'un placement.
  const placed = R.setCell(s0, 0, 0, 1).state;
  assert.strictEqual(R.undo(placed).grid[0][0], 0);
}
console.log("tours_de_la_ville_logic: OK (6 grilles à solution unique prouvée)");
