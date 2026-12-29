"use strict";
// Tests indépendants Expressions en scène : oracle de cohérence
// (réponse unique parmi les choix, expression complétée, indice et
// sens présents), rejeu gagnant, erreurs, défaite et annulation.
const assert = require("node:assert");
const R = require("../studio/games/expressions-en-scene/rules.js");

assert.strictEqual(R.rounds.length, 8, "huit manches");
const expressions = new Set();
for (const [i, round] of R.rounds.entries()) {
  // Quatre choix distincts, réponse présente exactement une fois.
  assert.strictEqual(round.choices.length, 4, `manche ${i + 1} : quatre choix`);
  assert.strictEqual(new Set(round.choices).size, 4, `manche ${i + 1} : choix distincts`);
  assert.strictEqual(round.choices.filter(c => c === round.answer).length, 1,
    `manche ${i + 1} : réponse unique parmi les choix`);
  // Situation, indice et sens explicites et non vides.
  for (const field of ["situation", "before", "hint", "meaning"])
    assert.ok(typeof round[field] === "string" && round[field].length >= 10,
      `manche ${i + 1} : champ ${field} explicite`);
  // L'expression complétée contient la réponse et reste unique au lot.
  const done = R.completed(round);
  assert.ok(done.includes(round.answer), `manche ${i + 1} : expression complétée`);
  assert.ok(!expressions.has(done), `manche ${i + 1} : expression distincte`);
  expressions.add(done);
  // Aucun choix ne doit apparaître dans la situation (pas de fuite).
  for (const choice of round.choices)
    assert.ok(!round.situation.toLowerCase().includes(choice.toLowerCase()),
      `manche ${i + 1} : le choix « ${choice} » ne fuit pas dans la situation`);

  // Rejeu gagnant.
  let state = R.start(i);
  const out = R.pick(state, round.answer);
  assert.strictEqual(out.reason, "won", `manche ${i + 1} gagnée`);
  assert.strictEqual(out.state.status, "won");
  // Indice disponible en jeu, absent une fois terminé.
  assert.strictEqual(R.hint(R.start(i)), round.hint);
  assert.strictEqual(R.hint(out.state), null);

  // Erreurs : chaque mauvais choix compte, le troisième perd.
  const wrongs = round.choices.filter(c => c !== round.answer);
  let s = R.start(i);
  wrongs.forEach((choice, k) => {
    const o = R.pick(s, choice);
    s = o.state;
    assert.strictEqual(s.errors, k + 1);
    assert.strictEqual(o.reason, k + 1 >= R.MAX_ERRORS ? "lost" : "wrong");
  });
  assert.strictEqual(s.status, "lost", `manche ${i + 1} perdue après 3 erreurs`);
  // Choix déjà essayé ou inconnu refusé ; annulation relance.
  let s2 = R.pick(R.start(i), wrongs[0]).state;
  assert.strictEqual(R.pick(s2, wrongs[0]).reason, "refused");
  assert.strictEqual(R.pick(s2, "mot-inexistant").reason, "refused");
  s2 = R.undo(s2);
  assert.strictEqual(s2.errors, 0);
  assert.strictEqual(s2.status, "playing");
  assert.strictEqual(R.pick(s2, round.answer).reason, "won",
    `manche ${i + 1} gagnable après annulation`);
}
assert.ok(!R.rounds[3].choices.includes("brume") && R.rounds[3].choices.includes("neige"), "manche 4 : distracteur clairement faux");
assert.ok(!R.rounds[7].choices.includes("sujet") && R.rounds[7].choices.includes("rond"), "manche 8 : distracteur clairement faux");
console.log("expressions_en_scene_logic: OK (8 manches, réponses uniques, aucune fuite)");
