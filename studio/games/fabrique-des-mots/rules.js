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
    { target: "invisiblement", clue: "D’une manière qui échappe à la vue.", explanation: "In marque la négation, visible est la base et ment forme un adverbe.",
      parts: ["in", "visible", "ment"],
      options: [["in", "re", "dé", "pré"], ["visible", "nation", "color", "commenc"],
                ["ment", "age", "al", "e"]] },
    { target: "incroyable", clue: "Que l’on a beaucoup de mal à croire.", explanation: "In marque la négation, croy évoque croire et able forme un adjectif.",
      parts: ["in", "croy", "able"],
      options: [["dé", "in", "pré", "sur"], ["croy", "visible", "charg", "color"],
                ["able", "age", "ance", "er"]] },
    { target: "surveillance", clue: "Action d’observer attentivement pour veiller à la sécurité.", explanation: "Sur et veill renvoient à surveiller ; ance forme le nom de l’action.",
      parts: ["sur", "veill", "ance"],
      options: [["sur", "sous", "inter", "re"], ["veill", "nation", "croy", "color"],
                ["ance", "e", "ment", "age"]] },
    { target: "recommencer", clue: "Commencer de nouveau.", explanation: "Re marque la répétition et er termine le verbe.",
      parts: ["re", "commenc", "er"],
      options: [["re", "in", "anti", "multi"], ["commenc", "veill", "visible", "nation"],
                ["er", "ement", "ance", "age"]] },
    { target: "débranchement", clue: "Action de retirer une prise de courant pour interrompre une connexion.", explanation: "Dé marque l’action inverse de brancher ; ement forme le nom de l’action.",
      parts: ["dé", "branch", "ement"],
      options: [["dé", "re", "pré", "multi"], ["branch", "croy", "color", "nation"],
                ["ement", "ment", "ance", "al"]] },
    { target: "préchauffage", clue: "Action de chauffer à l’avance, par exemple un four.", explanation: "Pré indique que l’on chauffe avant ; age forme le nom de l’action.",
      parts: ["pré", "chauff", "age"],
      options: [["pré", "sur", "in", "anti"], ["chauff", "veill", "nation", "croy"],
                ["age", "ance", "al", "ure"]] },
    { target: "international", clue: "Qui concerne plusieurs nations ou pays.", explanation: "Inter signifie entre, nation désigne un pays, al forme un adjectif.",
      parts: ["inter", "nation", "al"],
      options: [["inter", "anti", "pré", "dé"], ["nation", "veill", "croy", "branch"],
                ["al", "age", "ance", "ment"]] },
    { target: "multicolore", clue: "Qui présente plusieurs couleurs.", explanation: "Multi signifie plusieurs, color évoque les couleurs et e termine le mot.",
      parts: ["multi", "color", "e"],
      options: [["multi", "anti", "inter", "re"], ["color", "brouillard", "veill", "charg"],
                ["e", "able", "ance", "ment"]] }
  ];
  levels.forEach(level => {
    Object.freeze(level.parts);
    level.options.forEach(Object.freeze);
    Object.freeze(level.options);
    Object.freeze(level);
  });
  Object.freeze(levels);
  Object.freeze(SLOT_NAMES);
  const ATTEMPTS = 3;
  const HISTORY_LIMIT = 128;

  function shuffle(items, random) {
    const copy = items.slice();
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return Object.freeze(copy);
  }
  function start(index = 0, random = Math.random) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Mot inconnu");
    return { index, options: Object.freeze(levels[index].options.map(row => shuffle(row, random))),
      chosen: [null, null, null], history: [], hinted: [], rejected: [],
      attempts: ATTEMPTS, status: "playing" };
  }
  function word(state) {
    return state.chosen.some(part => part === null) ? null : state.chosen.join("");
  }
  function record(state, slot, part, byHint) {
    const chosen = state.chosen.slice();
    const previous = chosen[slot];
    chosen[slot] = part;
    const previousHint = state.hinted.includes(slot);
    const hinted = state.hinted.filter(index => index !== slot);
    if (byHint) hinted.push(slot);
    return { ...state, chosen, hinted,
      history: [...state.history, { slot, previous, previousHint }].slice(-HISTORY_LIMIT) };
  }
  function choose(state, slot, part) {
    if (state.status !== "playing" || !Number.isInteger(slot) ||
        slot < 0 || slot > 2 || !state.options[slot].includes(part) ||
        state.chosen[slot] === part) return { state, reason: "refused" };
    return { state: record(state, slot, part, false), reason: "chosen" };
  }
  function undo(state) {
    // Undo edits pieces only, never reopens a terminal game nor restores lives.
    if (state.status !== "playing" || !state.history.length) return state;
    const last = state.history[state.history.length - 1];
    const chosen = state.chosen.slice();
    chosen[last.slot] = last.previous;
    const hinted = state.hinted.filter(slot => slot !== last.slot);
    if (last.previousHint) hinted.push(last.slot);
    return { ...state, chosen, hinted, history: state.history.slice(0, -1) };
  }
  function hint(state) {
    if (state.status !== "playing") return { state, slot: null };
    const level = levels[state.index];
    const slot = level.parts.findIndex((part, i) => state.chosen[i] !== part);
    if (slot === -1) return { state, slot: null };
    return { state: record(state, slot, level.parts[slot], true), slot };
  }
  function validate(state) {
    if (state.status !== "playing" || state.attempts <= 0) return { state, reason: "refused" };
    const built = word(state);
    if (built === null) return { state, reason: "incomplete" };
    if (built === levels[state.index].target)
      return { state: { ...state, status: "won" }, reason: "won" };
    // A repeated submit of the exact rejected word must not burn another life.
    if (state.rejected.includes(built)) return { state, reason: "repeated" };
    const attempts = state.attempts - 1;
    return { state: { ...state, attempts, rejected: [...state.rejected, built],
      status: attempts > 0 ? "playing" : "lost" }, reason: "wrong" };
  }
  return Object.freeze({ SLOT_NAMES, levels, ATTEMPTS, start, word, choose, undo, hint, validate });
});
