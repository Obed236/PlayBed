"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/coffre-des-archivistes/rules.js");

// Oracle indépendant : réévalue les déclarations formalisées pour les
// 25 couples (coupable, menteur) sans utiliser claimTruth de l'API.
function truth(claim, culprit, liar) {
  switch (claim.kind) {
    case "culprit_is": return culprit === claim.a;
    case "culprit_not": return culprit !== claim.a;
    case "liar_is": return liar === claim.a;
    case "liar_not": return liar !== claim.a;
    case "culprit_in": return [claim.a, claim.b].includes(culprit);
    case "culprit_not_in": return ![claim.a, claim.b].includes(culprit);
    case "same": return culprit === liar;
    case "different": return culprit !== liar;
    default: throw new Error("kind inconnu " + claim.kind);
  }
}

assert.equal(api.people.length, 5);
assert.equal(api.cases.length, 6);
api.cases.forEach((affair, index) => {
  assert.equal(affair.claims.length, 5, "cinq déclarations");
  affair.claims.forEach(claim => {
    assert.ok(api.claimText(claim).length > 5, "texte de déclaration");
  });
  const found = [];
  for (let culprit = 0; culprit < 5; culprit++)
    for (let liar = 0; liar < 5; liar++)
      if (affair.claims.every((claim, speaker) =>
            truth(claim, culprit, liar) === (speaker !== liar)))
        found.push({ culprit, liar });
  assert.deepEqual(found, [{ culprit: affair.culprit, liar: affair.liar }],
    "affaire " + (index + 1) + " à solution unique");
  assert.deepEqual(api.solutions(index), found);
  // Accuser la solution de l'oracle gagne.
  let state = api.start(index);
  state = api.choose(state, "culprit", found[0].culprit).state;
  state = api.choose(state, "liar", found[0].liar).state;
  const outcome = api.accuse(state);
  assert.equal(outcome.reason, "won");
  console.log("Affaire " + (index + 1) + " : coupable " +
    api.people[affair.culprit] + ", menteur " + api.people[affair.liar] +
    " (solution unique sur 25 couples)");
});

// Refus et accusation incomplète.
let state = api.start(0);
assert.equal(api.accuse(state).reason, "incomplete");
assert.equal(api.choose(state, "culprit", 9).reason, "refused");
assert.equal(api.choose(state, "juge", 1).reason, "refused");
state = api.choose(state, "culprit", 0).state;
assert.equal(api.choose(state, "culprit", 0).reason, "refused"); // déjà choisi
state = api.undo(state);
assert.equal(state.culprit, null);

// Trois accusations fausses puis défaite, annulation restauratrice.
state = api.start(0);
state = api.choose(state, "culprit", 0).state; // vraie coupable : Célia (2)
state = api.choose(state, "liar", 1).state;
for (let i = 0; i < 3; i++) {
  const outcome = api.accuse(state);
  assert.equal(outcome.reason, "wrong");
  state = outcome.state;
}
assert.equal(state.status, "lost");
assert.equal(api.accuse(state).reason, "refused");
state = api.undo(state);
assert.equal(state.status, "playing");
assert.throws(() => api.start(99), RangeError);
console.log("Coffre des archivistes : oracle, refus, défaite et annulation OK");
