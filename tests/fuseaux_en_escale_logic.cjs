"use strict";
const assert = require("node:assert");
const path = require("node:path");
const R = require(path.join(__dirname, "..", "studio", "games",
                            "fuseaux-en-escale", "rules.js"));

assert.strictEqual(R.LEVELS.length, 6);
R.LEVELS.forEach((level, i) => {
  // Oracle exhaustif : exactement une solution par niveau.
  const sols = R.oracle(level);
  assert.strictEqual(sols.length, 1, "niveau " + (i + 1));
  const sol = sols[0];
  const won = R.evaluate(level, sol.departure, sol.layovers);
  assert.ok(won.solved);
  assert.ok(won.stops.every((s) => s.ok));
  assert.ok(won.total <= level.budget);
  // État initial jamais résolu, escales à 1 h.
  const st = R.createState(i);
  assert.ok(st);
  assert.ok(!R.evaluate(level, st.departure, st.layovers).solved);
  assert.ok(st.layovers.every((v) => v === 1));
  // Rejeu gagnant par les réglages publics.
  assert.ok(R.setDeparture(st, sol.departure) ||
            st.departure === sol.departure);
  sol.layovers.forEach((v, k) => {
    if (st.layovers[k] !== v) assert.ok(R.setLayover(st, k, v));
  });
  const res = R.validate(st);
  assert.ok(res.solved);
  assert.strictEqual(st.status, "won");
  // Terminal : plus aucun réglage accepté.
  assert.strictEqual(R.shiftDeparture(st, 1), false);
  assert.strictEqual(R.undo(st), false);
  assert.strictEqual(R.hint(st), null);
  assert.strictEqual(R.validate(st), null);
});

// Fenêtre : début inclus, fin exclue (niveau 1, départ Almaty).
{
  const level = R.LEVELS[0];
  // Départ UTC 22 h : Almaty (UTC+6) à 4 h, début de fenêtre.
  let ev = R.evaluate(level, 22, [1]);
  assert.strictEqual(ev.stops[0].local, 4);
  assert.ok(ev.stops[0].ok);
  // Départ UTC 2 h : Almaty à 8 h, fin exclue.
  ev = R.evaluate(level, 2, [1]);
  assert.strictEqual(ev.stops[0].local, 8);
  assert.ok(!ev.stops[0].ok);
  // Budget : escale maximale dépasse le budget du niveau 1 ?
  // vols 11 h + escale 3 h = 14 h, budget 16 h : jamais dépassé ici.
  assert.ok(R.evaluate(level, 1, [3]).budgetOk);
}

// Défaite après trois validations, refus motivés par evaluate.
{
  const st = R.createState(0);
  for (let k = 0; k < 3; k++) {
    const res = R.validate(st);
    assert.ok(!res.solved);
  }
  assert.strictEqual(st.status, "lost");
  assert.strictEqual(st.attempts, 3);
  assert.strictEqual(R.validate(st), null);
  assert.strictEqual(R.shiftDeparture(st, 1), false);
}

// Annulation et bornes des escales.
{
  const st = R.createState(5);
  const dep0 = st.departure;
  assert.ok(R.shiftDeparture(st, 1));
  assert.ok(R.setLayover(st, 0, 3));
  assert.strictEqual(R.setLayover(st, 0, 4), false); // max 3
  assert.strictEqual(R.setLayover(st, 0, 0), false);
  assert.strictEqual(R.setLayover(st, 99, 2), false);
  assert.strictEqual(R.setLayover(st, 0, 2.5), false);
  assert.ok(R.undo(st));
  assert.strictEqual(st.layovers[0], 1);
  assert.ok(R.undo(st));
  assert.strictEqual(st.departure, dep0);
  assert.strictEqual(R.undo(st), false);
  // Départ modulo 24.
  assert.ok(R.setDeparture(st, 25));
  assert.strictEqual(st.departure, 1);
  assert.ok(R.setDeparture(st, -1));
  assert.strictEqual(st.departure, 23);
}

// Indice : applique une valeur de la solution, mène à la victoire.
R.LEVELS.forEach((level, i) => {
  const st = R.createState(i);
  let guard = 0;
  while (R.hint(st) !== null) {
    guard++;
    assert.ok(guard <= 10);
  }
  assert.ok(st.hints >= 1);
  const res = R.validate(st);
  assert.ok(res.solved, "indices niveau " + (i + 1));
  assert.strictEqual(st.status, "won");
});

// Entrées invalides.
assert.strictEqual(R.createState(-1), null);
assert.strictEqual(R.createState(6), null);
assert.strictEqual(R.createState("0"), null);
assert.strictEqual(R.levelAt(1.5), null);
assert.strictEqual(R.formatHour(4), "04 h");
assert.strictEqual(R.formatHour(23), "23 h");
assert.strictEqual(R.formatOffset(0), "UTC");
assert.strictEqual(R.formatOffset(9), "UTC+9");
assert.strictEqual(R.formatOffset(-5), "UTC-5");

console.log("fuseaux_en_escale_logic OK");
