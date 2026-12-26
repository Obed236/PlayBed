(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Tours = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Immeubles de hauteurs distinctes par ligne/colonne ; les indices
  // au bord comptent les silhouettes visibles depuis chaque côté.
  const levels = [
    { name: "Quartier des halles", size: 4,
      top: [2,1,2,2], bottom: [1,4,2,3], left: [2,3,3,1], right: [3,1,2,3],
      solution: [[3,4,2,1],[2,3,1,4],[1,2,4,3],[4,1,3,2]] },
    { name: "Rue des ateliers", size: 4,
      top: [3,2,1,2], bottom: [1,2,3,2], left: [3,4,2,1], right: [2,1,2,2],
      solution: [[2,3,4,1],[1,2,3,4],[3,4,1,2],[4,1,2,3]] },
    { name: "Place du marché", size: 4,
      top: [3,1,2,3], bottom: [1,4,2,2], left: [2,3,2,1], right: [3,2,1,2],
      solution: [[2,4,3,1],[1,3,4,2],[3,2,1,4],[4,1,2,3]] },
    { name: "Avenue des brumes", size: 5,
      top: [4,2,4,2,1], bottom: [1,2,2,3,3], left: [4,4,2,2,1], right: [1,2,4,3,3],
      solution: [[2,3,1,4,5],[1,2,3,5,4],[3,5,4,2,1],[4,1,5,3,2],[5,4,2,1,3]] },
    { name: "Colline des vents", size: 5,
      top: [3,2,4,1,2], bottom: [3,4,1,2,2], left: [3,2,1,3,2], right: [2,3,5,1,3],
      solution: [[1,3,2,5,4],[4,5,1,3,2],[5,4,3,2,1],[3,2,4,1,5],[2,1,5,4,3]] },
    { name: "Grande esplanade", size: 5,
      top: [2,3,1,2,2], bottom: [3,2,4,1,2], left: [2,1,4,2,3], right: [3,5,1,2,2],
      solution: [[3,1,5,4,2],[5,4,3,2,1],[1,2,4,3,5],[4,5,2,1,3],[2,3,1,5,4]] }
  ];
  const MAX_CHECKS = 3;
  function visible(seq) {
    let best = 0, count = 0;
    for (const v of seq) if (v > best) { best = v; count++; }
    return count;
  }
  function isSolved(level, grid) {
    const n = level.size;
    for (let r = 0; r < n; r++) {
      if (new Set(grid[r]).size !== n || grid[r].some(v => v < 1 || v > n)) return false;
      if (visible(grid[r]) !== level.left[r]) return false;
      if (visible([...grid[r]].reverse()) !== level.right[r]) return false;
    }
    for (let c = 0; c < n; c++) {
      const col = grid.map(row => row[c]);
      if (new Set(col).size !== n) return false;
      if (visible(col) !== level.top[c]) return false;
      if (visible([...col].reverse()) !== level.bottom[c]) return false;
    }
    return true;
  }
  function start(index = 0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Grille inconnue");
    const n = levels[index].size;
    return { index, grid: Array.from({length: n}, () => Array(n).fill(0)),
             checks: 0, history: [], status: "playing" };
  }
  function snapshot(state) {
    return { grid: state.grid.map(row => [...row]), checks: state.checks };
  }
  function setCell(state, r, c, value) {
    const level = levels[state.index], n = level.size;
    if (state.status !== "playing" || !Number.isInteger(r) || !Number.isInteger(c) ||
        r < 0 || c < 0 || r >= n || c >= n ||
        !Number.isInteger(value) || value < 0 || value > n)
      return { state, reason: "refused" };
    const grid = state.grid.map(row => [...row]);
    grid[r][c] = value;
    const won = isSolved(level, grid);
    return { state: { ...state, grid,
      history: [...state.history, snapshot(state)],
      status: won ? "won" : "playing" }, reason: won ? "won" : "placed" };
  }
  function cycle(state, r, c) {
    const n = levels[state.index].size;
    if (!state.grid[r] || state.grid[r][c] === undefined)
      return { state, reason: "refused" };
    return setCell(state, r, c, (state.grid[r][c] + 1) % (n + 1));
  }
  function check(state) {
    const level = levels[state.index];
    if (state.status !== "playing") return { state, reason: "refused" };
    if (isSolved(level, state.grid))
      return { state: { ...state, status: "won" }, reason: "won" };
    const checks = state.checks + 1;
    const lost = checks >= MAX_CHECKS;
    return { state: { ...state, checks,
      history: [...state.history, snapshot(state)],
      status: lost ? "lost" : "playing" }, reason: lost ? "lost" : "wrong" };
  }
  function hint(state) {
    const level = levels[state.index];
    if (state.status !== "playing") return null;
    for (let r = 0; r < level.size; r++)
      for (let c = 0; c < level.size; c++)
        if (state.grid[r][c] !== level.solution[r][c])
          return { r, c, value: level.solution[r][c] };
    return null;
  }
  function undo(state) {
    if (!state.history.length) return state;
    const last = state.history[state.history.length - 1];
    return { ...state, grid: last.grid.map(row => [...row]), checks: last.checks,
             history: state.history.slice(0, -1), status: "playing" };
  }
  return { levels, MAX_CHECKS, visible, isSolved, start, setCell, cycle, check, hint, undo };
});
