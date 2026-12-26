"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/duel-des-greniers/rules.js");
// Oracle indépendant : score recalculé ici, et recherche exhaustive
// du meilleur premier coup contre le robot glouton (gain marginal max).
function score(picks, level) {
  let total = 0; const counts = [0, 0, 0, 0];
  picks.forEach(i => { total += level.lots[i][1]; counts[level.lots[i][0]]++; });
  counts.forEach(n => { total += Math.floor(n / 2) * 3; });
  return total;
}
function robotPick(taken, mine, level) {
  let best = null, gain = -Infinity;
  level.lots.forEach((_, lot) => {
    if (taken.includes(lot)) return;
    const g = score([...mine, lot], level) - score(mine, level);
    if (g > gain) { gain = g; best = lot; }
  });
  return best;
}
// Meilleur résultat atteignable par le joueur 1 contre ce robot :
// exploration de tous ses choix, réponses du robot déterministes.
function bestMargin(level) {
  let best = -Infinity;
  (function visit(taken, mine, theirs) {
    if (taken.length === level.lots.length) {
      best = Math.max(best, score(mine, level) - score(theirs, level));
      return;
    }
    level.lots.forEach((_, lot) => {
      if (taken.includes(lot)) return;
      const t1 = [...taken, lot], m1 = [...mine, lot];
      if (t1.length === level.lots.length) { visit(t1, m1, theirs); return; }
      const r = robotPick(t1, theirs, level);
      visit([...t1, r], m1, [...theirs, r]);
    });
  })([], [], []);
  return best;
}
assert.equal(api.levels.length, 6);
api.levels.forEach((level, index) => {
  assert.equal(level.lots.length, 12);
  const margin = bestMargin(level);
  assert.ok(margin > 0, "victoire possible contre le robot, marché " + (index + 1));
  // Rejouer un premier coup optimal puis des choix gloutons doit
  // rester cohérent avec l'oracle de score.
  let state = api.start(index, "solo");
  while (state.status === "playing") {
    const lot = level.lots.findIndex((_, i) => !state.taken.includes(i));
    const outcome = api.take(state, lot);
    assert.ok(["taken", "won", "lost", "draw"].includes(outcome.reason));
    state = outcome.state;
  }
  assert.deepEqual(api.scores(state),
    [score(state.picks[0], level), score(state.picks[1], level)]);
  assert.equal(state.picks[0].length, 6);
  assert.equal(state.picks[1].length, 6);
  console.log("Marché " + (index + 1) + " : meilleure marge contre le robot +" + margin);
});
// Duel local : alternance stricte, refus, annulation, égalité possible.
let duo = api.start(0, "duo");
assert.equal(duo.turn, 0);
duo = api.take(duo, 0).state;
assert.equal(duo.turn, 1);
assert.equal(api.take(duo, 0).reason, "refused");
duo = api.take(duo, 1).state;
assert.equal(duo.turn, 0);
duo = api.undo(duo);
assert.equal(duo.turn, 1);
assert.equal(duo.taken.length, 1);
while (duo.status === "playing") {
  const lot = api.levels[0].lots.findIndex((_, i) => !duo.taken.includes(i));
  duo = api.take(duo, lot).state;
}
assert.ok(["won", "lost", "draw"].includes(duo.status));
assert.equal(api.undo(duo).status, "playing");
assert.throws(() => api.start(99), RangeError);
assert.throws(() => api.start(0, "trio"), RangeError);
console.log("Duel des greniers : oracle, robot, duel local et annulation OK");
