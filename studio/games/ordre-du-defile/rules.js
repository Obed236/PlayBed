(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Defile = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Six à sept participants à placer dans l'ordre du défilé. Les indices
  // parlent de position, d'antériorité et de voisinage ; chaque défilé
  // n'admet qu'un seul ordre valable (vérifié par énumération complète).
  const levels = Object.freeze([
    { name: "Fanfare du matin",
      people: ["Alba", "Bruno", "Célia", "Dario", "Elsa", "Félix"],
      clues: [["pos", "Elsa", 0], ["adj", "Célia", "Elsa"],
              ["between", "Alba", "Bruno", "Elsa"], ["before", "Dario", "Alba"],
              ["between", "Dario", "Alba", "Félix"]] },
    { name: "Cortège des lanternes",
      people: ["Alba", "Bruno", "Célia", "Dario", "Elsa", "Félix"],
      clues: [["pos", "Dario", 4], ["before", "Dario", "Alba"],
              ["between", "Bruno", "Célia", "Félix"],
              ["between", "Félix", "Célia", "Elsa"],
              ["between", "Bruno", "Dario", "Félix"]] },
    { name: "Parade des métiers",
      people: ["Alba", "Bruno", "Célia", "Dario", "Elsa", "Félix", "Gina"],
      clues: [["pos", "Dario", 1], ["before", "Célia", "Dario"],
              ["adj", "Dario", "Félix"], ["between", "Bruno", "Alba", "Elsa"],
              ["between", "Alba", "Elsa", "Gina"],
              ["between", "Alba", "Bruno", "Célia"]] },
    { name: "Défilé des saisons",
      people: ["Alba", "Bruno", "Célia", "Dario", "Elsa", "Félix", "Gina"],
      clues: [["pos", "Célia", 3], ["between", "Félix", "Célia", "Elsa"],
              ["between", "Elsa", "Célia", "Dario"], ["before", "Célia", "Bruno"],
              ["between", "Bruno", "Alba", "Elsa"],
              ["between", "Alba", "Félix", "Gina"]] },
    { name: "Carnaval des quartiers",
      people: ["Alba", "Bruno", "Célia", "Dario", "Elsa", "Félix", "Gina"],
      clues: [["pos", "Gina", 5], ["before", "Gina", "Célia"],
              ["adj", "Félix", "Gina"], ["between", "Alba", "Bruno", "Dario"],
              ["between", "Dario", "Bruno", "Célia"],
              ["between", "Elsa", "Alba", "Dario"]] },
    { name: "Grande parade du soir",
      people: ["Alba", "Bruno", "Célia", "Dario", "Elsa", "Félix", "Gina"],
      clues: [["pos", "Dario", 5], ["before", "Dario", "Félix"],
              ["adj", "Dario", "Gina"], ["between", "Alba", "Bruno", "Elsa"],
              ["between", "Elsa", "Bruno", "Célia"],
              ["between", "Elsa", "Bruno", "Félix"]] }
  ].map(level=>Object.freeze({...level,people:Object.freeze(level.people),clues:Object.freeze(level.clues.map(Object.freeze))})));
  const ATTEMPTS = 3;
  function clueText(clue) {
    const [kind, a, b, c] = clue;
    if (kind === "pos") return a + " passe en position " + (b + 1) + ".";
    if (kind === "before") return a + " passe avant " + b + ".";
    if (kind === "just") return a + " passe juste avant " + b + ".";
    if (kind === "adj") return a + " et " + b + " se suivent, dans un sens ou l'autre.";
    if (kind === "apart") return a + " et " + b + " ne se suivent pas.";
    if (kind === "between")
      return a + " passe entre " + b + " et " + c + " (pas forcément juste entre eux).";
    return "";
  }
  function holds(clue, order) {
    const pos = Object.create(null);
    order.forEach((name, i) => { pos[name] = i; });
    const [kind, a, b, c] = clue;
    if (!(a in pos)) return false;
    if (kind === "pos") return pos[a] === b;
    if (!(b in pos)) return false;
    if (kind === "before") return pos[a] < pos[b];
    if (kind === "just") return pos[b] === pos[a] + 1;
    if (kind === "adj") return Math.abs(pos[a] - pos[b]) === 1;
    if (kind === "apart") return Math.abs(pos[a] - pos[b]) > 1;
    if (kind === "between") {
      if (!(c in pos)) return false;
      return (pos[b] < pos[a] && pos[a] < pos[c]) ||
             (pos[c] < pos[a] && pos[a] < pos[b]);
    }
    return false;
  }
  function start(index = 0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Défilé inconnu");
    return { index, order: [], history: [], attempts: ATTEMPTS, status: "playing" };
  }
  function place(state, person) {
    const level = levels[state.index];
    if (state.status !== "playing" || state.attempts <= 0 || !level.people.includes(person) ||
        state.order.includes(person))
      return { state, reason: "refused" };
    return { state: { ...state, order: [...state.order, person],
             history: [...state.history, state.order] }, reason: "placed" };
  }
  function remove(state, position) {
    if (state.status !== "playing" || state.attempts <= 0 || !Number.isInteger(position) ||
        position < 0 || position >= state.order.length)
      return { state, reason: "refused" };
    return { state: { ...state,
             order: state.order.filter((_, i) => i !== position),
             history: [...state.history, state.order] }, reason: "removed" };
  }
  function undo(state) {
    if (state.status !== "playing" || state.attempts <= 0 || !state.history.length) return state;
    return { ...state, order: state.history[state.history.length - 1],
             history: state.history.slice(0, -1) };
  }
  function faults(state) {
    if (state.order.length !== levels[state.index].people.length) return [];
    return levels[state.index].clues
      .map((clue, i) => holds(clue, state.order) ? null : i)
      .filter(i => i !== null);
  }
  function validate(state) {
    if (state.status !== "playing" || state.attempts <= 0) return { state, reason: "refused", faults: [] };
    if (state.order.length !== levels[state.index].people.length)
      return { state, reason: "incomplete", faults: [] };
    const people=levels[state.index].people;
    if(new Set(state.order).size!==people.length||!state.order.every(name=>people.includes(name)))
      return {state,reason:"refused",faults:[]};
    const list = faults(state);
    if (!list.length)
      return { state: { ...state, status: "won" }, reason: "won", faults: [] };
    const attempts = state.attempts - 1;
    return { state: { ...state, attempts, status: attempts > 0 ? "playing" : "lost" },
             reason: "fault", faults: list };
  }
  return { levels, ATTEMPTS, clueText, holds, start, place, remove, undo,
           faults, validate };
});
