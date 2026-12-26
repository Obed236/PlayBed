(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Abysses = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Plongée palier par palier sur cinq colonnes. Chaque case visitée
  // rapporte ses perles et coûte 2 d'oxygène, plus la force du courant.
  // Remonter coûte 1 d'oxygène par palier descendu : la récolte ne compte
  // que si l'on refait surface avec au moins l'objectif de perles.
  // Grille : [perles, courant] par case, six paliers de profondeur.
  const levels = [
    { name: "Première plongée", oxygen: 22, target: 14, grid: [
      [[2,1],[1,0],[0,0],[2,1],[2,0]], [[0,0],[2,0],[2,0],[2,1],[2,0]],
      [[2,2],[3,1],[1,2],[3,0],[3,2]], [[1,1],[2,0],[3,1],[4,0],[0,1]],
      [[4,0],[1,0],[4,1],[0,0],[4,0]], [[4,2],[1,1],[3,0],[3,0],[3,0]]] },
    { name: "Récif clair", oxygen: 24, target: 12, grid: [
      [[2,1],[0,1],[0,1],[2,1],[3,0]], [[0,0],[0,0],[1,1],[0,0],[1,2]],
      [[0,1],[1,1],[0,0],[2,0],[2,1]], [[1,1],[1,0],[2,2],[3,1],[0,0]],
      [[2,0],[2,2],[4,1],[2,1],[0,1]], [[4,0],[1,1],[1,1],[4,2],[1,0]]] },
    { name: "Courants croisés", oxygen: 25, target: 13, grid: [
      [[2,0],[0,0],[0,1],[0,0],[0,1]], [[1,0],[2,1],[2,1],[0,0],[2,2]],
      [[2,2],[3,1],[1,0],[4,1],[3,1]], [[3,0],[1,0],[3,1],[0,1],[3,1]],
      [[4,1],[2,0],[1,0],[2,1],[4,0]], [[2,1],[1,2],[1,0],[0,0],[2,0]]] },
    { name: "Faille sombre", oxygen: 26, target: 15, grid: [
      [[2,1],[1,0],[2,0],[0,1],[1,0]], [[1,0],[3,0],[0,0],[0,0],[1,0]],
      [[3,1],[3,1],[3,0],[0,1],[0,0]], [[2,2],[0,1],[2,1],[3,1],[0,0]],
      [[2,1],[2,1],[4,1],[0,0],[3,2]], [[2,0],[2,0],[2,0],[4,1],[4,0]]] },
    { name: "Jardin de nacre", oxygen: 27, target: 14, grid: [
      [[0,0],[1,0],[2,1],[2,0],[3,0]], [[1,0],[1,0],[0,0],[0,0],[1,1]],
      [[2,2],[1,1],[2,2],[2,2],[2,0]], [[0,2],[1,0],[2,1],[3,0],[1,0]],
      [[1,1],[2,1],[1,2],[3,1],[3,1]], [[4,0],[3,1],[5,0],[1,2],[0,1]]] },
    { name: "Profondeurs", oxygen: 28, target: 16, grid: [
      [[1,0],[1,0],[1,1],[0,0],[1,1]], [[3,1],[1,1],[1,0],[2,1],[1,0]],
      [[3,2],[2,0],[1,1],[3,1],[2,2]], [[3,1],[2,0],[0,2],[1,2],[0,0]],
      [[0,0],[4,0],[0,2],[1,1],[4,1]], [[2,1],[3,1],[2,2],[2,2],[2,2]]] }
  ];
  const COLS = 5, START_COL = 2, BASE_COST = 2;
  function start(index = 0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Plongée inconnue");
    return { index, row: -1, col: START_COL, oxygen: levels[index].oxygen,
             pearls: 0, path: [], history: [], returned: false, status: "playing" };
  }
  function cellCost(level, row, col) { return BASE_COST + level.grid[row][col][1]; }
  function surfaceCost(state) { return state.row + 1; }
  function canSurface(state) {
    return state.status === "playing" && state.row >= 0 && state.oxygen >= surfaceCost(state);
  }
  function moves(state) {
    const level = levels[state.index];
    if (state.status !== "playing" || state.row + 1 >= level.grid.length) return [];
    const result = [];
    for (let dc = -1; dc <= 1; dc++) {
      const col = state.col + dc, row = state.row + 1;
      if (col < 0 || col >= COLS) continue;
      if (state.oxygen >= cellCost(level, row, col)) result.push(col);
    }
    return result;
  }
  function snapshot(state) {
    return { row: state.row, col: state.col, oxygen: state.oxygen,
             pearls: state.pearls, path: state.path, returned: state.returned };
  }
  function dive(state, col) {
    const level = levels[state.index];
    if (!moves(state).includes(col)) return { state, reason: "refused" };
    const row = state.row + 1;
    const next = { ...state, row, col,
      oxygen: state.oxygen - cellCost(level, row, col),
      pearls: state.pearls + level.grid[row][col][0],
      path: [...state.path, [row, col]],
      history: [...state.history, snapshot(state)] };
    if (!canSurface(next))
      return { state: { ...next, status: "lost" }, reason: "stranded" };
    return { state: next, reason: "dived" };
  }
  function surface(state) {
    if (state.status !== "playing" || !canSurface(state))
      return { state, reason: "refused" };
    const won = state.pearls >= levels[state.index].target;
    return { state: { ...state, oxygen: state.oxygen - surfaceCost(state),
             history: [...state.history, snapshot(state)],
             returned: true, status: won ? "won" : "lost" },
             reason: won ? "won" : "short" };
  }
  function undo(state) {
    if (!state.history.length) return state;
    const last = state.history[state.history.length - 1];
    return { ...state, ...last, path: last.path,
             history: state.history.slice(0, -1), status: "playing" };
  }
  return { levels, COLS, START_COL, BASE_COST, start, cellCost, surfaceCost,
           canSurface, moves, dive, surface, undo };
});
