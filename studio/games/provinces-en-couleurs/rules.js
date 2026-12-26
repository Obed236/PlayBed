(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Provinces = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Carte schématique : chaque lettre est une province (plusieurs cases).
  // Quatre couleurs, quotas exacts par couleur, provinces voisines de
  // couleurs différentes, quelques provinces déjà coloriées (indices
  // verrouillés). Chaque carte admet une seule coloration valable.
  const COLORS = Object.freeze([
    { name: "rouge", symbol: "●" },
    { name: "bleu", symbol: "▲" },
    { name: "vert", symbol: "■" },
    { name: "jaune", symbol: "◆" }
  ].map(Object.freeze));
  const levels = Object.freeze([
    { name: "Petite carte", rows: ["AAB", "ACC", "DDC"],
      quota: [1, 1, 1, 1], clues: { A: 0, B: 2, C: 1 } },
    { name: "Vallée partagée", rows: ["AAAB", "ACBB", "ACDD", "EEDD"],
      quota: [1, 2, 1, 1], clues: { B: 2, C: 0 } },
    { name: "Côte découpée", rows: ["AABB", "ACDB", "ECDD", "EEFF"],
      quota: [1, 1, 1, 3], clues: { A: 0, D: 1 } },
    { name: "Plaine et lacs", rows: ["AAABBC", "ADDBBC", "ADEECC", "FFEEGG"],
      quota: [1, 1, 3, 2], clues: { A: 0 } },
    { name: "Monts du nord", rows: ["AAABBB", "ACCDDB", "ECCFDB", "EEFFGG", "HHFFGG"],
      quota: [2, 3, 2, 1], clues: { G: 3, A: 0 } },
    { name: "Grande carte", rows: ["AAABBBCC", "ADDBEECC", "ADFFEEGG", "HHFFIIGG", "HHJJIIKK"],
      quota: [3, 3, 4, 1], clues: { C: 3, A: 0 } }
  ].map(l => Object.freeze({...l, rows:Object.freeze(l.rows), quota:Object.freeze(l.quota), clues:Object.freeze(l.clues)})));
  const ATTEMPTS = 3;
  function regions(level) {
    return [...new Set(level.rows.join(""))].sort();
  }
  function neighbours(level) {
    const adj = {};
    regions(level).forEach(r => { adj[r] = new Set(); });
    level.rows.forEach((row, y) => {
      [...row].forEach((ch, x) => {
        [[1, 0], [0, 1]].forEach(([dx, dy]) => {
          const nx = x + dx, ny = y + dy;
          if (ny < level.rows.length && nx < level.rows[ny].length) {
            const other = level.rows[ny][nx];
            if (other !== ch) { adj[ch].add(other); adj[other].add(ch); }
          }
        });
      });
    });
    return adj;
  }
  function start(index = 0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Carte inconnue");
    const colors = {};
    regions(levels[index]).forEach(r => {
      colors[r] = r in levels[index].clues ? levels[index].clues[r] : null;
    });
    return { index, colors, history: [], attempts: ATTEMPTS, status: "playing" };
  }
  function isClue(state, region) {
    return Object.hasOwn(levels[state.index].clues, region);
  }
  function counts(state) {
    const result = [0, 0, 0, 0];
    Object.values(state.colors).forEach(c => { if (c !== null) result[c] += 1; });
    return result;
  }
  function paint(state, region, color) {
    const level = levels[state.index];
    if (state.status !== "playing" || state.attempts <= 0 || !Object.hasOwn(state.colors, region) ||
        isClue(state, region) ||
        !(color === null || (Number.isInteger(color) && color >= 0 && color < 4)))
      return { state, reason: "refused" };
    if (state.colors[region] === color) return { state, reason: "unchanged" };
    return { state: { ...state,
      colors: { ...state.colors, [region]: color },
      history: [...state.history, { region, before: state.colors[region] }] },
      reason: color === null ? "erased" : "painted" };
  }
  function undo(state) {
    if (state.status !== "playing" || state.attempts <= 0 || !state.history.length) return state;
    const last = state.history[state.history.length - 1];
    return { ...state,
      colors: { ...state.colors, [last.region]: last.before },
      history: state.history.slice(0, -1) };
  }
  function faults(state) {
    const level = levels[state.index];
    const adj = neighbours(level);
    const list = [];
    regions(level).forEach(r => {
      if (state.colors[r] === null) list.push({ kind: "empty", region: r });
    });
    regions(level).forEach(r => {
      adj[r].forEach(other => {
        if (r < other && state.colors[r] !== null &&
            state.colors[r] === state.colors[other])
          list.push({ kind: "neighbours", regions: [r, other] });
      });
    });
    const used = counts(state);
    used.forEach((n, color) => {
      if (n !== level.quota[color])
        list.push({ kind: "quota", color, used: n, quota: level.quota[color] });
    });
    return list;
  }
  function validate(state) {
    if (state.status !== "playing" || state.attempts <= 0) return { state, reason: "refused", faults: [] };
    if (Object.values(state.colors).some(c => c === null))
      return { state, reason: "incomplete", faults: faults(state) };
    const list = faults(state);
    if (!list.length)
      return { state: { ...state, status: "won" }, reason: "won", faults: [] };
    const attempts = state.attempts - 1;
    return { state: { ...state, attempts, status: attempts > 0 ? "playing" : "lost" },
             reason: "fault", faults: list };
  }
  return { COLORS, levels, ATTEMPTS, regions, neighbours, start, isClue,
           counts, paint, undo, faults, validate };
});
