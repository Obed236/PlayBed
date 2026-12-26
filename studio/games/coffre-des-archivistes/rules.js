(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Archivistes = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Cinq archivistes, une clé disparue, exactement une personne qui ment :
  // sa déclaration est fausse, les quatre autres sont vraies. Le coupable
  // peut aussi être la personne qui ment. Chaque affaire a une solution
  // unique (coupable, menteur), vérifiée par énumération complète.
  const people = ["Alba", "Bruno", "Célia", "Dorian", "Émile"];
  // Déclarations formalisées : kind + personnes visées (indices).
  const cases = [
    { title: "La clé du registre", culprit: 2, liar: 0, claims: [
      { kind: "culprit_in", a: 0, b: 4 }, { kind: "culprit_not_in", a: 1, b: 3 },
      { kind: "culprit_not", a: 0 }, { kind: "culprit_in", a: 1, b: 2 },
      { kind: "culprit_not_in", a: 3, b: 4 } ] },
    { title: "Le coffre des cartes", culprit: 4, liar: 1, claims: [
      { kind: "culprit_in", a: 1, b: 4 }, { kind: "culprit_in", a: 2, b: 3 },
      { kind: "liar_not", a: 0 }, { kind: "culprit_in", a: 2, b: 4 },
      { kind: "culprit_not_in", a: 2, b: 3 } ] },
    { title: "L'armoire des sceaux", culprit: 0, liar: 3, claims: [
      { kind: "culprit_not_in", a: 1, b: 3 }, { kind: "culprit_in", a: 0, b: 1 },
      { kind: "culprit_not_in", a: 2, b: 4 }, { kind: "culprit_is", a: 2 },
      { kind: "culprit_not", a: 4 } ] },
    { title: "Le tiroir des lettres", culprit: 3, liar: 3, claims: [
      { kind: "culprit_not_in", a: 0, b: 1 }, { kind: "same" },
      { kind: "culprit_not", a: 1 }, { kind: "liar_is", a: 4 },
      { kind: "liar_not", a: 1 } ] },
    { title: "La réserve des plans", culprit: 1, liar: 4, claims: [
      { kind: "culprit_not_in", a: 0, b: 2 }, { kind: "culprit_in", a: 1, b: 3 },
      { kind: "culprit_not_in", a: 2, b: 3 }, { kind: "different" },
      { kind: "liar_is", a: 0 } ] },
    { title: "Le coffre de nuit", culprit: 4, liar: 2, claims: [
      { kind: "liar_not", a: 1 }, { kind: "culprit_not_in", a: 0, b: 2 },
      { kind: "culprit_in", a: 0, b: 2 }, { kind: "culprit_in", a: 0, b: 4 },
      { kind: "culprit_in", a: 3, b: 4 } ] }
  ];
  const ATTEMPTS = 3;
  function claimText(claim) {
    const A = people[claim.a], B = people[claim.b];
    switch (claim.kind) {
      case "culprit_is": return "C’est " + A + " qui a pris la clé.";
      case "culprit_not": return A + " n’a pas pris la clé.";
      case "liar_is": return A + " ment.";
      case "liar_not": return A + " dit la vérité.";
      case "culprit_in": return "La clé a été prise par " + A + " ou par " + B + ".";
      case "culprit_not_in": return "Ni " + A + " ni " + B + " n’ont pris la clé.";
      case "same": return "La personne qui ment est aussi celle qui a pris la clé.";
      case "different": return "La personne qui ment n’est pas celle qui a pris la clé.";
      default: throw new RangeError("Déclaration inconnue");
    }
  }
  function claimTruth(claim, culprit, liar) {
    switch (claim.kind) {
      case "culprit_is": return culprit === claim.a;
      case "culprit_not": return culprit !== claim.a;
      case "liar_is": return liar === claim.a;
      case "liar_not": return liar !== claim.a;
      case "culprit_in": return culprit === claim.a || culprit === claim.b;
      case "culprit_not_in": return culprit !== claim.a && culprit !== claim.b;
      case "same": return culprit === liar;
      case "different": return culprit !== liar;
      default: throw new RangeError("Déclaration inconnue");
    }
  }
  function solutions(index) {
    const found = [];
    for (let culprit = 0; culprit < people.length; culprit++)
      for (let liar = 0; liar < people.length; liar++)
        if (cases[index].claims.every((claim, speaker) =>
              claimTruth(claim, culprit, liar) === (speaker !== liar)))
          found.push({ culprit, liar });
    return found;
  }
  function start(index = 0) {
    if (!Number.isInteger(index) || !cases[index]) throw new RangeError("Affaire inconnue");
    return { index, culprit: null, liar: null, history: [], rejected: [],
             attempts: ATTEMPTS, status: "playing" };
  }
  function validPerson(person) {
    return Number.isInteger(person) && person >= 0 && person < people.length;
  }
  function choose(state, field, person) {
    if (state.status !== "playing" || !["culprit", "liar"].includes(field) ||
        !validPerson(person) || state[field] === person)
      return { state, reason: "refused" };
    return { state: { ...state, [field]: person,
      history: [...state.history, { field, previous: state[field] }] },
      reason: "chosen" };
  }
  function undo(state) {
    if (state.status !== "playing" || !state.history.length) return state;
    const last = state.history[state.history.length - 1];
    return { ...state, [last.field]: last.previous,
             history: state.history.slice(0, -1) };
  }
  function alreadyRejected(state) {
    return state.rejected.some(pair => pair.culprit === state.culprit && pair.liar === state.liar);
  }
  function accuse(state) {
    if (state.status !== "playing") return { state, reason: "refused" };
    if (state.culprit === null || state.liar === null)
      return { state, reason: "incomplete" };
    if (alreadyRejected(state)) return { state, reason: "duplicate" };
    const answer = cases[state.index];
    if (state.culprit === answer.culprit && state.liar === answer.liar)
      return { state: { ...state, status: "won" }, reason: "won" };
    const attempts = state.attempts - 1;
    return { state: { ...state, attempts,
      rejected: [...state.rejected, {culprit: state.culprit, liar: state.liar}],
      status: attempts > 0 ? "playing" : "lost" }, reason: "wrong" };
  }
  return { people, cases, ATTEMPTS, claimText, claimTruth, solutions,
           start, choose, undo, alreadyRejected, accuse };
});
