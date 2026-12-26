"use strict";
const assert = require("node:assert/strict");
const api = require("../studio/games/fabrique-des-mots/rules.js");

// Dictionnaire de contrôle : les huit mots visés plus des mots réels
// voisins qui ne doivent apparaître dans aucune combinaison proposée.
const DICTIONARY = new Set([
  "invisiblement", "incroyable", "surveillance", "recommencer",
  "débranchement", "préchauffage", "international", "multicolore",
  "rechargeable", "débrancher", "recharger", "incroyablement",
  "invisible", "surveiller", "préchauffer", "multicolores"
]);

assert.equal(api.levels.length, 8);
api.levels.forEach((level, index) => {
  assert.equal(level.parts.join(""), level.target, "pièces du mot " + (index + 1));
  level.options.forEach((options, slot) => {
    assert.equal(options.length, 4, "quatre propositions par emplacement");
    assert.equal(new Set(options).size, 4, "propositions sans doublon");
    assert.ok(options.includes(level.parts[slot]), "pièce visée proposée");
  });
  // Énumération des 64 combinaisons : une seule forme un mot du
  // dictionnaire de contrôle, et c'est le mot de la définition.
  const formed = [];
  for (const a of level.options[0])
    for (const b of level.options[1])
      for (const c of level.options[2])
        if (DICTIONARY.has(a + b + c)) formed.push(a + b + c);
  assert.deepEqual(formed, [level.target],
    "mot " + (index + 1) + " unique parmi les combinaisons");
  // Fabriquer le mot visé gagne.
  let state = api.start(index);
  level.parts.forEach((part, slot) => {
    const outcome = api.choose(state, slot, part);
    assert.equal(outcome.reason, "chosen");
    state = outcome.state;
  });
  assert.equal(api.word(state), level.target);
  assert.equal(api.validate(state).reason, "won");
  console.log("Mot " + (index + 1) + " : " + level.target +
    " (" + level.parts.join(" + ") + "), unique sur 64 combinaisons");
});

// Refus, validation incomplète, indice répété jusqu'au mot.
let state = api.start(0);
assert.equal(api.validate(state).reason, "incomplete");
assert.equal(api.choose(state, 0, "anti").reason, "refused"); // non proposé
assert.equal(api.choose(state, 5, "in").reason, "refused"); // emplacement invalide
state = api.choose(state, 0, "re").state;
assert.equal(api.choose(state, 0, "re").reason, "refused"); // déjà choisi
state = api.undo(state);
assert.deepEqual(state.chosen, [null, null, null]);
for (let i = 0; i < 3; i++) {
  const outcome = api.hint(state);
  assert.notEqual(outcome.slot, null);
  state = outcome.state;
}
assert.equal(api.word(state), "invisiblement");
assert.equal(api.hint(state).slot, null);
assert.equal(api.validate(state).reason, "won");

// Trois validations fausses puis défaite, annulation restauratrice.
state = api.start(1);
["dé", "visible", "age"].forEach((part, slot) => {
  state = api.choose(state, slot, part).state;
});
for (let i = 0; i < 3; i++) {
  const outcome = api.validate(state);
  assert.equal(outcome.reason, "wrong");
  state = outcome.state;
}
assert.equal(state.status, "lost");
assert.equal(api.validate(state).reason, "refused");
state = api.undo(state);
assert.equal(state.status, "playing");
assert.throws(() => api.start(99), RangeError);
console.log("Fabrique des mots : énumération, indice, refus, défaite et annulation OK");
