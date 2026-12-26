"use strict";
// Tests indépendants Sablier de brume : structure des manches,
// voile décroissant, seuils de grade, points monotones, rejeu
// parfait gagnant, rejeu imprécis perdant, refus d'états,
// temps écoulé plafonné, annulation et verdict.
const assert = require("node:assert");
const R = require("../studio/games/sablier-de-brume/rules.js");

assert.strictEqual(R.ROUNDS.length, 8, "huit manches");
let prevVeil = Infinity;
for (const [i, r] of R.ROUNDS.entries()) {
  assert.ok(r.targetMs >= 1500 && r.targetMs <= 5500, `cible manche ${i + 1}`);
  assert.ok(r.veilRatio > 0 && r.veilRatio < 1, "voile avant la cible");
  assert.ok(r.veilRatio < prevVeil, "voile de plus en plus précoce");
  prevVeil = r.veilRatio;
  assert.strictEqual(R.veilMs(i), Math.round(r.targetMs * r.veilRatio));
  assert.ok(R.veilMs(i) < r.targetMs, "le voile tombe avant la cible");
  assert.strictEqual(R.maxMs(i), Math.round(r.targetMs * 1.8));
}
assert.throws(() => R.veilMs(8), RangeError);
assert.throws(() => R.maxMs(-1), RangeError);

// Grades aux seuils exacts (cible 2000 ms).
assert.strictEqual(R.grade(0, 2000), "parfait");
assert.strictEqual(R.grade(40, 2000), "parfait");      // 2 %
assert.strictEqual(R.grade(-41, 2000), "excellent");
assert.strictEqual(R.grade(100, 2000), "excellent");   // 5 %
assert.strictEqual(R.grade(-200, 2000), "bien");       // 10 %
assert.strictEqual(R.grade(360, 2000), "proche");      // 18 %
assert.strictEqual(R.grade(-361, 2000), "loin");

// Points : 1000 au parfait, monotones décroissants, plancher 0.
assert.strictEqual(R.pointsFor(0, 2000), 1000);
let prev = Infinity;
for (const err of [0, 50, 100, 200, 400, 600, 666, 1000, 5000]) {
  const p = R.pointsFor(err, 2000);
  assert.ok(p <= prev && p >= 0, `points monotones à ${err} ms`);
  prev = p;
}
assert.strictEqual(R.pointsFor(200, 2000), 700); // 10 % d'écart

function play(errors) {
  let state = R.start();
  errors.forEach((err, i) => {
    assert.strictEqual(state.status, "ready");
    assert.strictEqual(state.round, i);
    state = R.begin(state).state;
    assert.strictEqual(state.status, "running");
    const out = R.stop(state, R.ROUNDS[i].targetMs + err);
    state = out.state;
    if (i < R.ROUNDS.length - 1) {
      assert.strictEqual(state.status, "between");
      state = R.next(state).state;
    }
  });
  return state;
}

// Rejeu parfait : 8 000 points, victoire.
{
  const state = play([0, 0, 0, 0, 0, 0, 0, 0]);
  assert.strictEqual(state.status, "finished");
  assert.strictEqual(state.total, 8000);
  const v = R.verdict(state);
  assert.strictEqual(v.won, true);
  assert.strictEqual(v.maxTotal, 8000);
  assert.strictEqual(Math.abs(v.best.errorMs), 0);
}
// Précision « bien » partout (10 %) : 700 × 8 = 5 600, victoire limite.
{
  const errs = R.ROUNDS.map((r) => Math.round(r.targetMs * 0.10));
  const state = play(errs);
  assert.strictEqual(state.total, R.WIN_POINTS);
  assert.strictEqual(R.verdict(state).won, true);
}
// Imprécis (30 % trop tôt) : défaite.
{
  const errs = R.ROUNDS.map((r) => -Math.round(r.targetMs * 0.30));
  const state = play(errs);
  assert.strictEqual(R.verdict(state).won, false);
  assert.ok(state.total < R.WIN_POINTS);
}
// Refus d'états et entrées invalides.
{
  let state = R.start();
  assert.strictEqual(R.stop(state, 1000).reason, "refused", "stop avant begin");
  assert.strictEqual(R.next(state).reason, "refused", "next avant manche");
  assert.strictEqual(R.verdict(state), null, "pas de verdict en cours");
  state = R.begin(state).state;
  assert.strictEqual(R.begin(state).reason, "refused", "double begin");
  assert.strictEqual(R.stop(state, NaN).reason, "refused");
  assert.strictEqual(R.stop(state, -5).reason, "refused");
  assert.strictEqual(R.stop(state, Infinity).reason, "refused");
  assert.strictEqual(R.undo(state), state, "pas d'annulation en cours de manche");
}
// Temps écoulé : plafonné à maxMs, marqué timedOut.
{
  let state = R.begin(R.start()).state;
  const out = R.stop(state, 999999);
  assert.strictEqual(out.reason, "timeout");
  assert.strictEqual(out.result.timedOut, true);
  assert.strictEqual(out.result.measuredMs, R.maxMs(0));
  assert.strictEqual(out.result.points, 0);
}
// Annulation : retenter la dernière manche, y compris après la fin.
{
  let state = R.begin(R.start()).state;
  state = R.stop(state, R.ROUNDS[0].targetMs).state;
  assert.strictEqual(state.total, 1000);
  state = R.undo(state);
  assert.strictEqual(state.status, "ready");
  assert.strictEqual(state.round, 0);
  assert.strictEqual(state.total, 0);
  assert.strictEqual(state.results.length, 0);
  assert.strictEqual(R.undo(state), state, "rien à annuler au départ");

  const done = play([0, 0, 0, 0, 0, 0, 0, 500]);
  const back = R.undo(done);
  assert.strictEqual(back.status, "ready");
  assert.strictEqual(back.round, 7);
  assert.strictEqual(back.results.length, 7);
}
console.log("sablier_de_brume_logic: OK (8 manches, seuils, rejeux gagnant/perdant, refus, annulation)");
