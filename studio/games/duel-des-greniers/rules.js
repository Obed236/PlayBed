(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Greniers = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Draft de lots de récolte : à tour de rôle, chaque joueur prend un
  // lot. Score = valeurs + 3 points par paire complète d'une même
  // famille. Solo contre un robot glouton, ou duel local à deux.
  const FAMILIES = Object.freeze(["Blé", "Pommes", "Miel", "Noix"]);
  const levels = Object.freeze([
    { name: "Petit marché", lots: [[0,5],[1,5],[2,4],[3,4],[0,3],[1,3],[2,3],[3,3],[0,2],[1,2],[2,2],[3,2]] },
    { name: "Récolte d'automne", lots: [[0,6],[1,4],[2,5],[3,3],[0,4],[1,6],[2,2],[3,5],[0,2],[1,3],[2,4],[3,2]] },
    { name: "Grande foire", lots: [[0,7],[1,3],[2,6],[3,4],[0,3],[1,5],[2,3],[3,6],[0,4],[1,2],[2,5],[3,2]] },
    { name: "Année de miel", lots: [[2,7],[2,5],[0,6],[1,4],[3,4],[2,3],[0,3],[1,5],[3,3],[0,2],[1,2],[3,2]] },
    { name: "Verger partagé", lots: [[1,7],[1,5],[3,6],[0,4],[2,4],[1,3],[3,3],[0,5],[2,3],[0,2],[2,2],[3,2]] },
    { name: "Dernier grenier", lots: [[0,8],[2,7],[1,6],[3,5],[0,4],[2,4],[1,4],[3,4],[0,3],[1,3],[2,2],[3,2]] }
  ].map(level=>Object.freeze({...level,lots:Object.freeze(level.lots.map(Object.freeze))})));
  function scoreDetails(picks, level) {
    let base = 0; const counts = [0, 0, 0, 0];
    picks.forEach(i => { base += level.lots[i][1]; counts[level.lots[i][0]]++; });
    const pairs = counts.reduce((total,n)=>total+Math.floor(n/2),0),bonus=pairs*3;
    return {base,counts,pairs,bonus,total:base+bonus};
  }
  function scoreOf(picks, level) { return scoreDetails(picks,level).total; }
  function start(index = 0, mode = "solo") {
    if (!Number.isInteger(index) || !levels[index]) throw new RangeError("Marché inconnu");
    if (mode !== "solo" && mode !== "duo") throw new RangeError("Mode inconnu");
    return { index, mode, taken: [], picks: [[], []], turn: 0,
             history: [], status: "playing" };
  }
  function scores(state) {
    const level = levels[state.index];
    return [scoreOf(state.picks[0], level), scoreOf(state.picks[1], level)];
  }
  function finish(state) {
    if (state.taken.length < levels[state.index].lots.length) return state;
    const [a, b] = scores(state);
    return { ...state, status: a > b ? "won" : a < b ? "lost" : "draw" };
  }
  function take(state, lot) {
    const level = levels[state.index];
    if (state.status !== "playing" || ![0,1].includes(state.turn) ||
        (state.mode === "solo" && state.turn !== 0) || !Number.isInteger(lot) ||
        lot < 0 || lot >= level.lots.length || state.taken.includes(lot))
      return { state, reason: "refused" };
    const picks = state.picks.map(p => p.slice());
    picks[state.turn].push(lot);
    let next = finish({ ...state, taken: [...state.taken, lot], picks,
      turn: 1 - state.turn,
      history: [...state.history,
        { taken: state.taken, picks: state.picks, turn: state.turn }] });
    let robotLot = null;
    if (next.mode === "solo" && next.status === "playing") {
      robotLot = robotChoice(next);
      const rp = next.picks.map(p => p.slice());
      rp[1].push(robotLot);
      next = finish({ ...next, taken: [...next.taken, robotLot], picks: rp, turn: 0 });
    }
    return { state: next, reason: next.status === "playing" ? "taken" : next.status,
             robotLot };
  }
  function robotChoice(state) {
    if(state.status!=="playing")return null;
    const level = levels[state.index];
    let best = null, bestGain = -Infinity;
    level.lots.forEach((_, lot) => {
      if (state.taken.includes(lot)) return;
      const gain = scoreOf([...state.picks[1], lot], level) -
                   scoreOf(state.picks[1], level);
      if (gain > bestGain) { bestGain = gain; best = lot; }
    });
    return best;
  }
  function undo(state) {
    if (!state.history.length) return state;
    const last = state.history[state.history.length - 1];
    return { ...state, ...last, history: state.history.slice(0, -1),
             status: "playing" };
  }
  return Object.freeze({ levels, FAMILIES, start, scoreOf, scoreDetails, scores, take, robotChoice, undo });
});
