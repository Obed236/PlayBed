(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Cavalier = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Parcours de sauts de cavalier : visiter chaque case accessible
  // exactement une fois. Aucun adversaire, c'est un puzzle de parcours.
  const levels = [
    { name: "Petite cour", rows: 4, cols: 5, blocked: [], start: [0, 0] },
    { name: "Jardin fermé", rows: 5, cols: 5, blocked: [[2, 2]], start: [0, 0] },
    { name: "Place carrée", rows: 5, cols: 5, blocked: [], start: [0, 0] },
    { name: "Longue galerie", rows: 4, cols: 6, blocked: [], start: [0, 0] },
    { name: "Grande cour", rows: 5, cols: 6, blocked: [], start: [0, 0] },
    { name: "Esplanade", rows: 6, cols: 6, blocked: [], start: [0, 0] }
  ];
  const JUMPS = [[1,2],[2,1],[-1,2],[-2,1],[1,-2],[2,-1],[-1,-2],[-2,-1]];
  function key(r, c) { return r + "," + c; }
  function blockedSet(level) { return new Set(level.blocked.map(([r, c]) => key(r, c))); }
  function totalCells(level) { return level.rows * level.cols - level.blocked.length; }
  function jumpsFrom(level, r, c, seen) {
    const blocked = blockedSet(level), out = [];
    for (const [dr, dc] of JUMPS) {
      const nr = r + dr, nc = c + dc;
      if (nr < 0 || nc < 0 || nr >= level.rows || nc >= level.cols) continue;
      if (blocked.has(key(nr, nc)) || seen.has(key(nr, nc))) continue;
      out.push([nr, nc]);
    }
    return out;
  }
  function start(index = 0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Plateau inconnu");
    return { index, path: [[...levels[index].start]], status: "playing" };
  }
  function move(state, r, c) {
    const level = levels[state.index];
    if (state.status !== "playing") return { state, reason: "refused" };
    const seen = new Set(state.path.map(([pr, pc]) => key(pr, pc)));
    const [cr, cc] = state.path[state.path.length - 1];
    const legal = jumpsFrom(level, cr, cc, seen)
      .some(([nr, nc]) => nr === r && nc === c);
    if (!legal) return { state, reason: "refused" };
    const path = [...state.path, [r, c]];
    const newSeen = new Set(path.map(([pr, pc]) => key(pr, pc)));
    let status = "playing", reason = "moved";
    if (path.length === totalCells(level)) { status = "won"; reason = "won"; }
    else if (!jumpsFrom(level, r, c, newSeen).length) { status = "lost"; reason = "lost"; }
    return { state: { ...state, path, status }, reason };
  }
  // Recherche d'une tournée complète depuis l'état courant
  // (backtracking ordonné par Warnsdorff, borné). Renvoie le
  // prochain saut d'une solution et distingue l'arrêt au plafond
  // d'une recherche exhaustive sans solution. hint() conserve son API historique.
  const MAX_HINT_NODES = 200000;
  function hintDetail(state, limit = MAX_HINT_NODES) {
    if (!Number.isInteger(limit) || limit < 1 || limit > MAX_HINT_NODES)
      throw new RangeError("Limite de recherche invalide");
    const level = levels[state.index];
    if (state.status !== "playing") return { status: "ended", move: null };
    const total = totalCells(level);
    const seen = new Set(state.path.map(([r, c]) => key(r, c)));
    const path = state.path.map(p => [...p]);
    let nodes = 0;
    function bt() {
      if (path.length === total) return true;
      if (++nodes > limit) return false;
      const [cr, cc] = path[path.length - 1];
      const cand = jumpsFrom(level, cr, cc, seen)
        .sort((a, b) => jumpsFrom(level, a[0], a[1], seen).length -
                        jumpsFrom(level, b[0], b[1], seen).length);
      for (const [nr, nc] of cand) {
        seen.add(key(nr, nc)); path.push([nr, nc]);
        if (bt()) return true;
        path.pop(); seen.delete(key(nr, nc));
        if (nodes > limit) return false;
      }
      return false;
    }
    if (!bt()) return { status: nodes > limit ? "cutoff" : "exhausted", move: null };
    const nextCell = path[state.path.length];
    return nextCell ? { status: "found", move: { r: nextCell[0], c: nextCell[1] } }
      : { status: "ended", move: null };
  }
  function hint(state) { return hintDetail(state).move; }
  function undo(state) {
    if (state.path.length <= 1) return state;
    return { ...state, path: state.path.slice(0, -1), status: "playing" };
  }
  return { levels, JUMPS, totalCells, jumpsFrom, start, move, hint, hintDetail, undo };
});
