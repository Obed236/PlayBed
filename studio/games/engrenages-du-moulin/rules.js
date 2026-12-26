(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Engrenages = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Le moteur (12 dents, +24 tours/min) entraîne une file de roues
  // intermédiaires puis la meule (16 dents). Chaque engrènement inverse le
  // sens et multiplie la vitesse par le rapport des dents. Chaque axe a une
  // vitesse maximale et une place maximale (dents) à respecter, et le stock
  // de roues est exact : toutes les roues du stock doivent être posées.
  const MOTOR = Object.freeze({ teeth: 12, rpm: 24 });
  const MILL = Object.freeze({ teeth: 16 });
  const SIZES = Object.freeze([8, 12, 16, 24]);
  const levels = [
    { name: "Premier entraînement", pegs: [{ maxRpm: 26, maxTeeth: 24 }, { maxRpm: 38, maxTeeth: 16 }, { maxRpm: 20, maxTeeth: 24 }],
      stock: { 8: 1, 12: 1, 24: 1 } },
    { name: "Axe étroit", pegs: [{ maxRpm: 20, maxTeeth: 24 }, { maxRpm: 38, maxTeeth: 12 }, { maxRpm: 26, maxTeeth: 16 }],
      stock: { 8: 1, 16: 1, 24: 1 } },
    { name: "Quatre roues", pegs: [{ maxRpm: 26, maxTeeth: 16 }, { maxRpm: 20, maxTeeth: 24 }, { maxRpm: 38, maxTeeth: 12 }, { maxRpm: 26, maxTeeth: 24 }],
      stock: { 8: 1, 12: 1, 16: 1, 24: 1 } },
    { name: "La petite d'abord", pegs: [{ maxRpm: 38, maxTeeth: 12 }, { maxRpm: 20, maxTeeth: 16 }, { maxRpm: 26, maxTeeth: 24 }, { maxRpm: 20, maxTeeth: 24 }],
      stock: { 8: 1, 12: 1, 16: 1, 24: 1 } },
    { name: "Deux roues de douze", pegs: [{ maxRpm: 20, maxTeeth: 24 }, { maxRpm: 38, maxTeeth: 12 }, { maxRpm: 26, maxTeeth: 16 }, { maxRpm: 20, maxTeeth: 16 }, { maxRpm: 26, maxTeeth: 24 }],
      stock: { 8: 1, 12: 2, 16: 1, 24: 1 } },
    { name: "Le grand moulin", pegs: [{ maxRpm: 26, maxTeeth: 12 }, { maxRpm: 20, maxTeeth: 24 }, { maxRpm: 38, maxTeeth: 16 }, { maxRpm: 26, maxTeeth: 16 }, { maxRpm: 20, maxTeeth: 16 }],
      stock: { 8: 1, 12: 1, 16: 2, 24: 1 } }
  ];
  levels.forEach(level=>{level.pegs.forEach(Object.freeze);Object.freeze(level.pegs);Object.freeze(level.stock);Object.freeze(level);});
  Object.freeze(levels);
  const ATTEMPTS = 3;
  function start(index = 0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Niveau inconnu");
    return { index, placed: levels[index].pegs.map(() => null), history: [],
             attempts: ATTEMPTS, status: "playing" };
  }
  function used(state, size) { return state.placed.filter(t => t === size).length; }
  function remaining(state, size) {
    return (levels[state.index].stock[size] || 0) - used(state, size);
  }
  function canPlace(state, peg, size) {
    const level = levels[state.index];
    return state.status === "playing" && Number.isInteger(peg) &&
      peg >= 0 && peg < level.pegs.length && SIZES.includes(size) &&
      state.placed[peg] === null && remaining(state, size) > 0;
  }
  function place(state, peg, size) {
    if (!canPlace(state, peg, size)) return { state, reason: "refused" };
    const placed = state.placed.slice();
    placed[peg] = size;
    return { state: { ...state, placed, history: [...state.history, peg] }, reason: "placed" };
  }
  function remove(state, peg) {
    if (state.status !== "playing" || !Number.isInteger(peg) || peg < 0 || peg >= state.placed.length || state.placed[peg] === null ||
        state.placed[peg] === undefined) return { state, reason: "refused" };
    const placed = state.placed.slice();
    placed[peg] = null;
    return { state: { ...state, placed,
      history: state.history.filter(p => p !== peg) }, reason: "removed" };
  }
  function undo(state) {
    if (state.status !== "playing" || !state.history.length || state.attempts <= 0) return state;
    const peg = state.history[state.history.length - 1];
    const placed = state.placed.slice();
    placed[peg] = null;
    return { ...state, placed, history: state.history.slice(0, -1), status: "playing" };
  }
  // Vitesses signées des roues posées (null si la chaîne est interrompue
  // avant cet axe) et de la meule si la file est complète.
  function speeds(state) {
    const result = [];
    let rpm = MOTOR.rpm, prev = MOTOR.teeth, broken = false;
    for (const teeth of state.placed) {
      if (teeth === null) { broken = true; result.push(null); continue; }
      if (broken) { result.push(null); continue; }
      rpm = -rpm * prev / teeth;
      prev = teeth;
      result.push(rpm);
    }
    const mill = !broken && state.placed.length
      ? -rpm * prev / MILL.teeth : null;
    return { pegs: result, mill };
  }
  function targetRpm(index) {
    // Produit télescopique : la meule tourne à 18 tours/min, sens selon la
    // parité du nombre de roues intermédiaires.
    const n = levels[index].pegs.length;
    return (n % 2 === 1 ? 1 : -1) * MOTOR.rpm * MOTOR.teeth / MILL.teeth;
  }
  function faults(state) {
    const level = levels[state.index];
    const { pegs } = speeds(state);
    const list = [];
    state.placed.forEach((teeth, i) => {
      if (teeth === null) { list.push({ peg: i, kind: "empty" }); return; }
      if (teeth > level.pegs[i].maxTeeth) list.push({ peg: i, kind: "size" });
      if (pegs[i] !== null && Math.abs(pegs[i]) > level.pegs[i].maxRpm)
        list.push({ peg: i, kind: "speed" });
    });
    return list;
  }
  function launch(state) {
    if (state.status !== "playing") return { state, reason: "refused", faults: [] };
    if (state.placed.some(t => t === null))
      return { state, reason: "incomplete", faults: faults(state) };
    const list = faults(state);
    if (!list.length)
      return { state: { ...state, status: "won" }, reason: "won", faults: [] };
    const attempts = state.attempts - 1;
    return { state: { ...state, attempts, status: attempts > 0 ? "playing" : "lost" },
             reason: "fault", faults: list };
  }
  return { MOTOR, MILL, SIZES, levels, ATTEMPTS, start, used, remaining,
           canPlace, place, remove, undo, speeds, targetRpm, faults, launch };
});
