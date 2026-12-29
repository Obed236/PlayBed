const assert = require("node:assert/strict");
const R = require("../studio/games/eclat-repere/rules.js");
assert.equal(R.levels.length, 6);
let transitions = 0;
for (const level of R.levels) {
  assert.equal(level.need, 3);
  assert.ok(level.targets.length >= 9, "assez de manches pour erreurs et réussites");
  for (const [attempt, target] of level.targets.entries()) {
    assert.ok(Number.isInteger(target) && target >= 0 && target < R.size(level), "cible dans la grille");
    assert.equal(R.targetAt(level, attempt), target);
    assert.ok(R.isCorrect(level, attempt, target));
    const wrong = (target + 1) % R.size(level);
    assert.ok(!R.isCorrect(level, attempt, wrong));
    assert.ok(!R.isCorrect(level, attempt, -1));
    assert.ok(!R.isCorrect(level, attempt, R.size(level)));
    const c = R.coords(level, target);
    assert.ok(c.row >= 1 && c.row <= level.rows && c.col >= 1 && c.col <= level.cols);
    assert.equal(R.hintRow(level, attempt), c.row);
    if (attempt > 0) assert.notEqual(target, level.targets[attempt - 1], "pas de répétition immédiate");
    transitions++;
  }
  // Bouclage déterministe au-delà de la liste.
  assert.equal(R.targetAt(level, level.targets.length), level.targets[0]);
}
console.log(`Logique Éclat repéré : 6 niveaux, ${transitions} cibles vérifiées, aucune répétition immédiate`);
