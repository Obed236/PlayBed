(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Passerelle = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Une passerelle relie un mot de départ à un mot d'arrivée. Chaque pas
  // change exactement une lettre, et chaque mot traversé vient de la réserve.
  const levels = [
    { start: "MONT", target: "PART", limit: 4,
      bank: ["PONT", "PORT", "PART", "PARE", "PORE", "MORT"] },
    { start: "ROSE", target: "LOGE", limit: 4,
      bank: ["ROBE", "LOBE", "LOGE", "RASE", "ROUE"] },
    { start: "VENT", target: "MURS", limit: 5,
      bank: ["VERT", "VERS", "MERS", "MURS", "MARS", "MORS"] },
    { start: "LITRE", target: "VIVRE", limit: 3,
      bank: ["VITRE", "VIVRE", "LIVRE", "VOTRE"] },
    { start: "PORTE", target: "LISTE", limit: 4,
      bank: ["POSTE", "PISTE", "LISTE", "FORTE", "LESTE"] },
    { start: "TERRE", target: "PORTE", limit: 5,
      bank: ["VERRE", "VERTE", "PERTE", "PORTE", "SERRE", "FORTE"] }
  ];
  function distance(a, b) {
    if (a.length !== b.length) return Infinity;
    let diff = 0;
    for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) diff += 1;
    return diff;
  }
  function start(index = 0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Passerelle inconnue");
    return { index, chain: [levels[index].start], status: "playing" };
  }
  function current(state) { return state.chain[state.chain.length - 1]; }
  function moves(state) { return state.chain.length - 1; }
  function canPlay(state, word) {
    const level = levels[state.index];
    return state.status === "playing" && level.bank.includes(word) &&
      !state.chain.includes(word) && distance(current(state), word) === 1;
  }
  function play(state, word) {
    if (!canPlay(state, word)) return { state, reason: "refused" };
    const level = levels[state.index];
    const chain = [...state.chain, word];
    let status = "playing";
    if (word === level.target) status = "won";
    else if (chain.length - 1 >= level.limit) status = "lost";
    return { state: { index: state.index, chain, status }, reason: "played" };
  }
  function undo(state) {
    if (state.chain.length <= 1) return state;
    return { index: state.index, chain: state.chain.slice(0, -1), status: "playing" };
  }
  // Plus court chemin restant vers la cible, ou null s'il n'en existe plus
  // avec les mots encore libres. Sert d'indice, jamais de solution imposée.
  function hint(state) {
    const level = levels[state.index];
    if (state.status !== "playing") return null;
    const seen = new Map([[current(state), null]]);
    const queue = [current(state)];
    while (queue.length) {
      const word = queue.shift();
      if (word === level.target) break;
      for (const next of level.bank) {
        if (seen.has(next) || state.chain.includes(next)) continue;
        if (distance(word, next) === 1) { seen.set(next, word); queue.push(next); }
      }
    }
    if (!seen.has(level.target)) return null;
    let step = level.target;
    while (seen.get(step) !== current(state)) step = seen.get(step);
    return step;
  }
  return { levels, distance, start, current, moves, canPlay, play, undo, hint };
});
