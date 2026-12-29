const assert = require("node:assert/strict");
const R = require("../studio/games/juste-instant/rules.js");
assert.equal(R.levels.length, 6);
let widths = [];
for (const level of R.levels) {
  assert.equal(level.need, 3);
  widths.push(level.width);
  for (const [attempt, center] of level.centers.entries()) {
    const z = R.zone(level, attempt);
    assert.equal(z.center, center);
    assert.ok(z.from >= 0 && z.to <= 100, "zone entièrement sur la piste");
    assert.ok(R.inZone(level, attempt, center));
    assert.ok(R.inZone(level, attempt, z.from) && R.inZone(level, attempt, z.to), "bords inclus");
    assert.ok(!R.inZone(level, attempt, z.from - 0.01));
    assert.ok(!R.inZone(level, attempt, z.to + 0.01));
    assert.equal(R.verdict(level, attempt, center), "parfait");
    assert.equal(R.verdict(level, attempt, z.from - 1), "trop-tot");
    assert.equal(R.verdict(level, attempt, z.to + 1), "trop-tard");
    // Au retour (100 → 0), le verdict s'inverse : à droite = pas encore
    // atteint, à gauche = déjà dépassé.
    assert.equal(R.verdict(level, attempt, z.to + 1, "retour"), "trop-tot");
    assert.equal(R.verdict(level, attempt, z.from - 1, "retour"), "trop-tard");
    assert.equal(R.verdict(level, attempt, center, "retour"), "parfait");
    assert.equal(R.distance(level, attempt, center), 0);
  }
  assert.equal(R.centerAt(level, level.centers.length), level.centers[0], "bouclage déterministe");
}
assert.deepEqual(widths, [...widths].sort((a, b) => b - a), "zone qui se resserre");
// Oscillation triangulaire : bornes, symétrie, périodicité, continuité.
for (const period of [3600, 2600, 1800]) {
  assert.equal(R.positionAt(0, period), 0);
  assert.equal(R.positionAt(period / 2, period), 100);
  assert.equal(R.positionAt(period, period), 0);
  assert.equal(R.positionAt(period / 4, period), 50);
  assert.equal(R.positionAt(3 * period / 4, period), 50);
  assert.equal(R.positionAt(period + period / 4, period), 50);
  let previous = 0;
  for (let t = 0; t <= period; t += period / 200) {
    const p = R.positionAt(t, period);
    assert.ok(p >= 0 && p <= 100);
    assert.ok(Math.abs(p - previous) <= 1.01, "pas de saut du curseur");
    previous = p;
  }
}
assert.equal(R.directionAt(2600 / 4, 2600), "aller");
assert.equal(R.directionAt(3 * 2600 / 4, 2600), "retour");
assert.equal(R.phaseAt(650, 2600), 0.25);
console.log("Logique Le juste instant : 6 niveaux, zones resserrées, oscillation triangulaire continue vérifiée");
