(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Fabrique = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Chaque mot se fabrique en trois pièces : un début, une racine et une
  // fin, choisies parmi quatre propositions par emplacement. La définition
  // désigne le mot à construire ; une seule combinaison la satisfait.
  const SLOT_NAMES = ["Début", "Racine", "Fin"];
  const levels = [
    { target: "invisiblement", clue: "Sans pouvoir être vu.",
      parts: ["in", "visible", "ment"],
      options: [["in", "re", "dé", "pré"], ["visible", "nation", "color", "commenc"],
                ["ment", "age", "al", "e"]] },
    { target: "incroyable", clue: "Difficile à croire.",
      parts: ["in", "croy", "able"],
      options: [["dé", "in", "pré", "sur"], ["croy", "visible", "charg", "color"],
                ["able", "age", "ance", "er"]] },
    { target: "surveillance", clue: "Observation attentive pour protéger.",
      parts: ["sur", "veill", "ance"],
      options: [["sur", "sous", "inter", "re"], ["veill", "nation", "croy", "color"],
                ["ance", "e", "ment", "age"]] },
    { target: "recommencer", clue: "Commencer de nouveau.",
      parts: ["re", "commenc", "er"],
      options: [["re", "in", "anti", "multi"], ["commenc", "veill", "visible", "nation"],
                ["er", "ement", "ance", "age"]] },
    { target: "débranchement", clue: "Action de retirer une prise.",
      parts: ["dé", "branch", "ement"],
      options: [["dé", "re", "pré", "multi"], ["branch", "croy", "color", "nation"],
                ["ement", "ment", "age", "al"]] },
    { target: "préchauffage", clue: "Chauffage effectué à l'avance.",
      parts: ["pré", "chauff", "age"],
      options: [["pré", "sur", "in", "anti"], ["chauff", "veill", "nation", "croy"],
                ["age", "ment", "al", "e"]] },
    { target: "international", clue: "Qui concerne plusieurs pays.",
      parts: ["inter", "nation", "al"],
      options: [["inter", "anti", "pré", "dé"], ["nation", "veill", "croy", "branch"],
                ["al", "age", "ance", "ment"]] },
    { target: "multicolore", clue: "Qui présente plusieurs couleurs.",
      parts: ["multi", "color", "e"],
      options: [["multi", "anti", "inter", "re"], ["color", "brouillard", "veill", "charg"],
                ["e", "able", "ance", "ment"]] }
  ];
  const ATTEMPTS = 3;
  function start(index = 0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Mot inconnu");
    return { index, chosen: [null, null, null], history: [], hinted: [],
             attempts: ATTEMPTS, status: "playing" };
  }
  function word(state) {
    return state.chosen.some(part => part === null) ? null : state.chosen.join("");
  }
  function choose(state, slot, part) {
    const level = levels[state.index];
    if (state.status !== "playing" || !Number.isInteger(slot) ||
        slot < 0 || slot > 2 || !level.options[slot].includes(part) ||
        state.chosen[slot] === part)
      return { state, reason: "refused" };
    const chosen = state.chosen.slice();
    const previous = chosen[slot];
    chosen[slot] = part;
    return { state: { ...state, chosen,
      history: [...state.history, { slot, previous }] }, reason: "chosen" };
  }
  function undo(state) {
    if (!state.history.length) return state;
    const last = state.history[state.history.length - 1];
    const chosen = state.chosen.slice();
    chosen[last.slot] = last.previous;
    return { ...state, chosen, history: state.history.slice(0, -1),
             status: "playing" };
  }
  // Indice : révèle la première pièce encore fausse ou absente, sans
  // pénalité d'essai. Renvoie l'emplacement révélé, ou null.
  function hint(state) {
    if (state.status !== "playing") return { state, slot: null };
    const level = levels[state.index];
    const slot = level.parts.findIndex((part, i) => state.chosen[i] !== part);
    if (slot === -1) return { state, slot: null };
    const chosen = state.chosen.slice();
    const previous = chosen[slot];
    chosen[slot] = level.parts[slot];
    return { state: { ...state, chosen,
      hinted: [...new Set([...state.hinted, slot])],
      history: [...state.history, { slot, previous }] }, slot };
  }
  function validate(state) {
    if (state.status !== "playing") return { state, reason: "refused" };
    if (word(state) === null) return { state, reason: "incomplete" };
    if (word(state) === levels[state.index].target)
      return { state: { ...state, status: "won" }, reason: "won" };
    const attempts = state.attempts - 1;
    return { state: { ...state, attempts,
      status: attempts > 0 ? "playing" : "lost" }, reason: "wrong" };
  }
  return { SLOT_NAMES, levels, ATTEMPTS, start, word, choose, undo, hint, validate };
});
