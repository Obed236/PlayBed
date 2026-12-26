(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.SolitaireBilles = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  const directions = [[-1, 0], [1, 0], [0, -1], [0, 1]];
  const scenarios = [
    { name: "Découverte", size: 5, pegs: [1, 2, 11, 14, 17, 18, 22] },
    { name: "Croisée", size: 5, pegs: [1, 6, 7, 8, 9, 10, 12, 14, 16, 18, 19, 21, 22] },
    { name: "Classique", size: 7, pegs: null }
  ].map(s => Object.freeze({
    ...s,
    pegs: s.pegs ? Object.freeze(s.pegs) : null,
    goal: Math.floor(s.size * s.size / 2)
  }));
  function hole(size, r, c) {
    if (!Number.isInteger(r) || !Number.isInteger(c) ||
        r < 0 || c < 0 || r >= size || c >= size) return false;
    return size === 7 ? (r >= 2 && r <= 4) || (c >= 2 && c <= 4)
      : Math.abs(r - 2) + Math.abs(c - 2) <= 3;
  }
  function count(board) { return board.reduce((n, value) => n + (value === 1 ? 1 : 0), 0); }
  function candidates(size, board, from) {
    if (!Number.isInteger(from) || from < 0 || from >= board.length || board[from] !== 1) return [];
    const r = Math.floor(from / size), c = from % size;
    const out = [];
    for (const [dr, dc] of directions) {
      const mr = r + dr, mc = c + dc, tr = r + 2 * dr, tc = c + 2 * dc;
      if (!hole(size, mr, mc) || !hole(size, tr, tc)) continue;
      const over = mr * size + mc, to = tr * size + tc;
      if (board[over] === 1 && board[to] === 0) out.push({ from, over, to });
    }
    return out;
  }
  function statusFor(size, board, goal) {
    if (count(board) === 1 && board[goal] === 1) return "won";
    return board.some((value, i) => value === 1 && candidates(size, board, i).length)
      ? "playing" : "lost";
  }
  function start(index = 0) {
    if (!Number.isInteger(index) || !scenarios[index]) throw new RangeError("Plateau inconnu");
    const s = scenarios[index], pegs = new Set(s.pegs || []);
    const board = Array.from({ length: s.size * s.size }, (_, i) => {
      if (!hole(s.size, Math.floor(i / s.size), i % s.size)) return -1;
      return (s.pegs ? pegs.has(i) : i !== s.goal) ? 1 : 0;
    });
    return { index, board, history: [], status: statusFor(s.size, board, s.goal), last: null };
  }
  function legalMoves(state, from) {
    if (state.status !== "playing") return [];
    const s = scenarios[state.index];
    if (from !== undefined) return candidates(s.size, state.board, from);
    return state.board.flatMap((v, i) => v === 1 ? candidates(s.size, state.board, i) : []);
  }
  function move(state, from, to) {
    if (!Number.isInteger(from) || !Number.isInteger(to)) return { state, reason: "refused" };
    const jump = legalMoves(state, from).find(j => j.to === to);
    if (!jump) return { state, reason: "refused" };
    const s = scenarios[state.index], board = [...state.board];
    board[jump.from] = 0;
    board[jump.over] = 0;
    board[jump.to] = 1;
    const status = statusFor(s.size, board, s.goal);
    return { state: { index: state.index, board, history: [...state.history, {
      from: jump.from, over: jump.over, to: jump.to
    }], status, last: jump.to }, reason: status === "playing" ? "moved" : status };
  }
  function undo(state) {
    const jump = state.history[state.history.length - 1];
    if (!jump) return state;
    const board = [...state.board], history = state.history.slice(0, -1);
    board[jump.from] = 1;
    board[jump.over] = 1;
    board[jump.to] = 0;
    const s = scenarios[state.index];
    return { index: state.index, board, history, status: statusFor(s.size, board, s.goal),
      last: history.length ? history[history.length - 1].to : null };
  }
  return Object.freeze({ scenarios: Object.freeze(scenarios), hole, count, start, legalMoves, move, undo });
});
