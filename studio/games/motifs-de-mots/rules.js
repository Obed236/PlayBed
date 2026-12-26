(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Motifs = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Retrouver le mot d'une définition dont les lettres suivent un motif
  // de répétitions imposé (même chiffre = même lettre, chiffres différents
  // = lettres différentes). Parmi les propositions, une seule répond à la
  // fois à la définition et au motif.
  const rounds = [
    { definition: "Fruit croquant, rouge, vert ou jaune.",
      pattern: [1, 2, 3, 3, 4], answer: "pomme",
      options: ["poire", "pomme", "balle", "prune", "melon", "figue"] },
    { definition: "Fruit tropical à chair orange, plein de graines noires.",
      pattern: [1, 2, 1, 2, 3, 4], answer: "papaye",
      options: ["citron", "orange", "tatane", "papaye", "cerise", "banane"] },
    { definition: "Embarcation étroite que l'on pagaie assis.",
      pattern: [1, 2, 3, 2, 1], answer: "kayak",
      options: ["radar", "canoë", "kayak", "selle", "maman", "voile"] },
    { definition: "Mère, en langage familier et affectueux.",
      pattern: [1, 2, 1, 2, 3], answer: "maman",
      options: ["lilas", "nanar", "panda", "maman", "radar", "sœur"] },
    { definition: "Lueur qui précède le lever du soleil.",
      pattern: [1, 2, 3, 4, 3, 5], answer: "aurore",
      options: ["comète", "étoile", "orbite", "soleil", "aurore", "raisin"] },
    { definition: "Lieu de culte chrétien, souvent avec un clocher.",
      pattern: [1, 2, 3, 4, 5, 1], answer: "église",
      options: ["érable", "avocat", "citron", "église", "banane", "soleil"] },
    { definition: "Animal à carapace articulée, cousin du fourmilier.",
      pattern: [1, 2, 1, 3, 4], answer: "tatou",
      options: ["pépin", "panda", "koala", "tatou", "bison", "zèbre"] },
    { definition: "Agrume jaune, très acide.",
      pattern: [1, 2, 3, 4, 5, 6], answer: "citron",
      options: ["banane", "cerise", "citron", "orange", "raisin", "soleil"] }
  ];
  const ATTEMPTS = 3;
  function normalize(word) {
    return word.toLowerCase().normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "").replace(/œ/g, "oe").replace(/æ/g, "ae");
  }
  function patternOf(word) {
    const seen = new Map();
    return [...normalize(word)].map(letter => {
      if (!seen.has(letter)) seen.set(letter, seen.size + 1);
      return seen.get(letter);
    });
  }
  function matches(word, pattern) {
    const actual = patternOf(word);
    return actual.length === pattern.length &&
      actual.every((value, i) => value === pattern[i]);
  }
  function start(index = 0) {
    if (!Number.isInteger(index) || !rounds[index]) throw new RangeError("Manche inconnue");
    return { index, attempts: ATTEMPTS, wrong: [], hinted: false,
             history: [], status: "playing" };
  }
  function choose(state, word) {
    const round = rounds[state.index];
    if (state.status !== "playing" || !round.options.includes(word) ||
        state.wrong.includes(word))
      return { state, reason: "refused" };
    if (normalize(word) === normalize(round.answer))
      return { state: { ...state, status: "won",
               history: [...state.history, { wrong: state.wrong,
                 attempts: state.attempts, hinted: state.hinted }] },
               reason: "won" };
    const attempts = state.attempts - 1;
    return { state: { ...state, attempts, wrong: [...state.wrong, word],
             history: [...state.history, { wrong: state.wrong,
               attempts: state.attempts, hinted: state.hinted }],
             status: attempts > 0 ? "playing" : "lost" },
             reason: "wrong" };
  }
  function hint(state) {
    if (state.status !== "playing" || state.hinted)
      return { state, reason: "refused", text: "" };
    const round = rounds[state.index];
    const groups = {};
    round.pattern.forEach((value, i) => {
      (groups[value] = groups[value] || []).push(i + 1);
    });
    const repeated = Object.values(groups).filter(g => g.length > 1)
      .map(g => "les lettres " + g.join(" et ") + " sont identiques");
    const text = "Le mot commence par « " +
      normalize(round.answer)[0].toUpperCase() + " »" +
      (repeated.length ? " et " + repeated.join(", ") : "") + ".";
    return { state: { ...state, hinted: true,
             history: [...state.history, { wrong: state.wrong,
               attempts: state.attempts, hinted: state.hinted }] },
             reason: "hint", text };
  }
  function undo(state) {
    if (!state.history.length) return state;
    const last = state.history[state.history.length - 1];
    return { ...state, wrong: last.wrong, attempts: last.attempts,
             hinted: last.hinted, history: state.history.slice(0, -1),
             status: "playing" };
  }
  return { rounds, ATTEMPTS, normalize, patternOf, matches, start, choose,
           hint, undo };
});
