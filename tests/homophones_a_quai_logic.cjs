"use strict";
// Homophones a quai : 6 niveaux x 5 phrases, reponse unique
// parmi les options, explications presentes, validation libre,
// indice, refus apres victoire.
const assert = require("node:assert");
const path = require("node:path");
const R = require(path.join(__dirname, "..", "studio", "games",
                            "homophones-a-quai", "rules.js"));

assert.strictEqual(R.LEVELS.length, 6);
const seenSentences = new Set();
R.LEVELS.forEach((level, li) => {
  assert.strictEqual(level.questions.length, 5, "niveau " + (li + 1));
  level.questions.forEach((q) => {
    assert.ok(q.options.length >= 2 && q.options.length <= 3);
    assert.strictEqual(new Set(q.options).size, q.options.length,
      "options distinctes");
    assert.strictEqual(q.options.filter((o) => o === q.answer).length, 1,
      "reponse unique parmi les options");
    assert.ok(q.why.length > 20, "explication presente");
    const sentence = q.before + "___" + q.after;
    assert.ok(!seenSentences.has(sentence), "phrase en double");
    seenSentences.add(sentence);
    // Casse coherente avec la position dans la phrase (signal
    // Helios/Neo) : majuscule seulement en debut de phrase,
    // minuscule en milieu de phrase, pour toutes les options.
    q.options.forEach((option) => {
      const first = option.charAt(0);
      if (q.before === "") {
        assert.strictEqual(first, first.toUpperCase(),
          "majuscule en debut de phrase : " + sentence);
      } else {
        assert.strictEqual(first, first.toLowerCase(),
          "minuscule en milieu de phrase : " + sentence);
      }
    });
  });
  // Rejeu gagnant par l'API publique.
  const state = R.createState(li);
  assert.strictEqual(R.answered(state), 0);
  level.questions.forEach((q, qi) => {
    assert.strictEqual(R.choose(state, qi, q.answer), true);
  });
  assert.strictEqual(R.answered(state), 5);
  const result = R.validate(state);
  assert.strictEqual(result.solved, true);
  assert.strictEqual(result.correct, 5);
  assert.strictEqual(state.status, "won");
  assert.strictEqual(R.choose(state, 0, level.questions[0].options[0]),
                     false, "aucun choix apres victoire");
  assert.strictEqual(R.validate(state), null);
  assert.strictEqual(R.hint(state), -1);
});

// Validation incomplete puis fausse, sans perte.
{
  const state = R.createState(0);
  let result = R.validate(state);
  assert.strictEqual(result.complete, false);
  assert.deepStrictEqual(result.missing, [0, 1, 2, 3, 4]);
  const q0 = R.levelAt(0).questions[0];
  const wrongOption = q0.options.find((o) => o !== q0.answer);
  R.choose(state, 0, wrongOption);
  R.levelAt(0).questions.slice(1).forEach((q, i) =>
    R.choose(state, i + 1, q.answer));
  result = R.validate(state);
  assert.strictEqual(result.solved, false);
  assert.deepStrictEqual(result.wrong, [0]);
  assert.strictEqual(result.correct, 4);
  assert.strictEqual(state.status, "playing");
  // Indice : remplit la premiere phrase fausse, puis victoire.
  assert.strictEqual(R.hint(state), 0);
  assert.strictEqual(state.hints, 1);
  assert.strictEqual(R.validate(state).solved, true);
}
// Choix invalides refuses, reset propre, niveaux hors bornes.
{
  const state = R.createState(2);
  assert.strictEqual(R.choose(state, 0, "mot-inexistant"), false);
  assert.strictEqual(R.choose(state, 99, "mais"), false);
  R.choose(state, 0, R.levelAt(2).questions[0].answer);
  const fresh = R.reset(state);
  assert.strictEqual(R.answered(fresh), 0);
  assert.strictEqual(fresh.levelIndex, 2);
  assert.strictEqual(R.createState(6), null);
  assert.strictEqual(R.createState(-1), null);
}
// Message de victoire du dernier niveau (signal Vega) : le texte
// final ne doit pas annoncer un niveau suivant inexistant, il doit
// s'aligner sur le bouton « Rejouer le niveau 1 ».
{
  const fs = require("node:fs");
  const gameSrc = fs.readFileSync(path.join(__dirname, "..", "studio",
    "games", "homophones-a-quai", "game.js"), "utf8");
  assert.ok(gameSrc.includes("Dernier niveau terminé"),
            "message final du niveau 6 present");
  assert.ok(gameSrc.includes("rejoue le niveau 1"),
            "message final aligne sur le bouton de rejeu");
  const solvedAt = gameSrc.indexOf("Bravo, cinq sur cinq");
  const branchAt = gameSrc.indexOf(
    "state.levelIndex + 1 < R.LEVELS.length", solvedAt);
  const nextAt = gameSrc.indexOf("passe au niveau suivant", solvedAt);
  const finalAt = gameSrc.indexOf("Dernier niveau terminé", solvedAt);
  assert.ok(solvedAt >= 0 && branchAt > solvedAt,
            "message de victoire conditionne au niveau");
  assert.ok(nextAt > branchAt && finalAt > nextAt,
            "niveau suivant seulement hors dernier niveau");
}
console.log("homophones_a_quai_logic OK : 6 niveaux, 30 phrases");
