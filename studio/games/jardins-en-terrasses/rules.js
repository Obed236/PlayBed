(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Jardins = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Chaque tuile décrit ses quatre bords dans l'ordre nord, est, sud, ouest.
  // Les files ont été construites à partir d'une terrasse complète, puis
  // ordonnées de façon que chaque nouvelle tuile touche la partie déjà posée
  // dans la solution de référence : chaque niveau est donc soluble.
  const levels = [
    { cols: 3, rows: 3, frame: {"north":[0,3,1],"south":[0,1,3],"west":[3,0,1],"east":[0,0,0]}, queue: [[1,1,3,0],[0,1,3,0],[0,3,3,0],[3,3,0,3],[2,0,1,3],[1,3,0,3],[3,1,0,3],[1,1,1,3],[2,1,0,1]] },
    { cols: 3, rows: 4, frame: {"north":[3,0,3],"south":[1,2,2],"west":[3,0,0,1],"east":[2,1,2,2]}, queue: [[3,1,3,0],[0,3,3,2],[2,3,1,3],[0,1,2,2],[3,2,3,0],[0,3,0,0],[0,2,2,0],[3,2,1,3],[0,0,1,0],[1,1,0,2],[1,0,2,2],[0,2,2,1]] },
    { cols: 4, rows: 4, frame: {"north":[4,2,4,0],"south":[0,0,4,0],"west":[4,4,4,0],"east":[4,1,3,2]}, queue: [[3,0,2,4],[3,0,3,2],[4,4,2,2],[0,4,4,3],[4,0,3,2],[2,1,1,0],[0,4,3,0],[4,4,0,3],[0,3,3,0],[4,0,4,3],[4,2,3,0],[3,2,0,2],[2,0,3,4],[3,4,4,4],[4,3,0,0],[0,4,1,4]] },
    { cols: 4, rows: 4, frame: {"north":[2,2,4,3],"south":[4,3,3,1],"west":[4,2,1,3],"east":[0,2,0,1]}, queue: [[3,1,0,1],[1,2,3,1],[1,1,2,1],[1,3,0,1],[0,3,0,1],[3,1,0,4],[2,2,3,1],[3,4,1,2],[1,3,0,4],[1,0,2,1],[3,2,4,2],[3,3,0,1],[4,0,2,1],[2,4,2,1],[4,2,4,1],[3,0,1,4]] }
  ];
  levels.forEach(level => { level.queue.forEach(Object.freeze); Object.freeze(level.queue);
    Object.values(level.frame).forEach(Object.freeze); Object.freeze(level.frame); Object.freeze(level); });
  Object.freeze(levels);
  const DIRS = [[0,-1,0,2],[1,0,1,3],[0,1,2,0],[-1,0,3,1]]; // dx, dy, bord, bord opposé
  function rotated(tile, rotation) {
    if (!Number.isInteger(rotation) || rotation < 0 || rotation > 3) throw new RangeError("Rotation inconnue");
    const r = rotation;
    return tile.map((_, i) => tile[(i - r + 4) % 4]);
  }
  function start(index = 0) {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Terrasse inconnue");
    const level = levels[index];
    return { index, board: Array(level.cols * level.rows).fill(null), next: 0, history: [], status: "playing" };
  }
  function neighbours(level, cell) {
    const x = cell % level.cols, y = Math.floor(cell / level.cols), out = [];
    for (const [dx, dy, edge, opposite] of DIRS) {
      const nx = x + dx, ny = y + dy;
      if (nx >= 0 && ny >= 0 && nx < level.cols && ny < level.rows)
        out.push({ cell: ny * level.cols + nx, edge, opposite });
    }
    return out;
  }
  // Renvoie le nombre de bords assortis, ou -1 si la pose est interdite.
  function placementScore(state, cell, rotation) {
    const level = levels[state.index];
    if (state.status !== "playing" || !Number.isInteger(cell) || cell < 0 || cell >= state.board.length) return -1;
    if (state.board[cell] || state.next >= level.queue.length || !Number.isInteger(rotation) || rotation < 0 || rotation > 3) return -1;
    const tile = rotated(level.queue[state.next], rotation);
    const x = cell % level.cols, y = Math.floor(cell / level.cols);
    let touching = 0, matched = 0;
    // La bordure de la terrasse impose le symbole des bords extérieurs.
    const frame = [[y === 0, level.frame.north[x], 0], [x === level.cols - 1, level.frame.east[y], 1],
                   [y === level.rows - 1, level.frame.south[x], 2], [x === 0, level.frame.west[y], 3]];
    for (const [onFrame, wanted, edge] of frame) {
      if (!onFrame) continue;
      if (tile[edge] !== wanted) return -1;
      matched += 1;
    }
    for (const n of neighbours(level, cell)) {
      const other = state.board[n.cell];
      if (!other) continue;
      touching += 1;
      if (tile[n.edge] !== other[n.opposite]) return -1;
      matched += 1;
    }
    if (state.next > 0 && touching === 0) return -1;
    return matched;
  }
  function hasMove(state) {
    for (let cell = 0; cell < state.board.length; cell++)
      for (let rotation = 0; rotation < 4; rotation++)
        if (placementScore(state, cell, rotation) >= 0) return true;
    return false;
  }
  function place(state, cell, rotation) {
    const matched = placementScore(state, cell, rotation);
    if (matched < 0) return { state, reason: "refused", matched: 0 };
    const level = levels[state.index];
    const board = state.board.slice();
    board[cell] = rotated(level.queue[state.next], rotation);
    const next = state.next + 1;
    const history = [...state.history, { cell, matched, rotation }];
    let status = "playing";
    if (next >= level.queue.length) status = board.every(Boolean) ? "won" : "lost";
    const draft = { index: state.index, board, next, history, status };
    if (status === "playing" && !hasMove(draft)) draft.status = "lost";
    return { state: draft, reason: "placed", matched };
  }
  function undo(state) {
    if (!state.history.length) return state;
    const history = state.history.slice(0, -1);
    const board = state.board.slice();
    board[state.history[state.history.length - 1].cell] = null;
    return { index: state.index, board, next: state.next - 1, history, status: "playing" };
  }
  function score(state) {
    return state.history.reduce((total, step) => total + 10 + 15 * step.matched, 0);
  }
  return { levels, rotated, start, placementScore, hasMove, place, undo, score };
});
