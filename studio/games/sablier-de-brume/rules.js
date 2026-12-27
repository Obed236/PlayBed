(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Sabliers = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Sabliers en relais : trois coupes, un stock de sable commun.
  // Au plus deux vannes ouvertes en même temps, et le flux total
  // se divise entre elles : ouvrir une vanne ralentit l'autre.
  // Il faut amener chaque coupe dans sa zone cible avant que le
  // stock ne s'épuise. La brume masque les niveaux par moments.
  const FLOW_PER_SEC = 14;
  const MAX_OPEN = 2;
  const CAPACITY = 45;
  const ROUNDS = [
    { name: "Premiers relais", stock: 90,
      zones: [[24, 32], [24, 32], [24, 32]], fogPeriod: 6, fogOn: 1.6 },
    { name: "Grande et petites", stock: 92,
      zones: [[18, 24], [32, 40], [24, 30]], fogPeriod: 5.5, fogOn: 1.8 },
    { name: "Stock compté", stock: 86,
      zones: [[26, 32], [20, 26], [30, 36]], fogPeriod: 5, fogOn: 2 },
    { name: "Brume épaisse", stock: 94,
      zones: [[30, 36], [30, 36], [18, 24]], fogPeriod: 4.5, fogOn: 2.2 },
    { name: "Dernier relais", stock: 88,
      zones: [[22, 27], [28, 33], [28, 33]], fogPeriod: 4, fogOn: 2.4 }
  ];
  const WIN_POINTS = 3200;
  function roundAt(index) {
    if (!Number.isInteger(index) || !ROUNDS[index])
      throw new RangeError("Manche inconnue");
    return ROUNDS[index];
  }
  function fogOn(index, elapsedSec) {
    const r = roundAt(index);
    if (!Number.isFinite(elapsedSec) || elapsedSec < 0) return false;
    return (elapsedSec % r.fogPeriod) >= r.fogPeriod - r.fogOn;
  }
  // Espace ne doit jamais voler l'action d'un bouton ou d'un lien
  // sélectionné, par exemple « Retenter la manche ».
  function isInteractiveTarget(tagName, isContentEditable) {
    if (isContentEditable) return true;
    return ["BUTTON", "A", "INPUT", "SELECT", "TEXTAREA", "SUMMARY"]
      .includes(String(tagName || "").toUpperCase());
  }
  function cupPoints(level, zone) {
    const low = zone[0], high = zone[1];
    if (level >= low && level <= high) return 300;
    const distance = level < low ? low - level : level - high;
    return Math.max(0, Math.round(300 - distance * 15));
  }
  function scoreRound(index, levels, overflow) {
    const r = roundAt(index);
    const cups = levels.map((level, i) => cupPoints(level, r.zones[i]));
    const allIn = levels.every(
      (level, i) => level >= r.zones[i][0] && level <= r.zones[i][1]);
    const bonus = allIn ? 100 : 0;
    const penalty = Math.min(300, Math.round((overflow || 0) * 10));
    const points = Math.max(0,
      cups.reduce((sum, x) => sum + x, 0) + bonus - penalty);
    return { cups, allIn, bonus, penalty, points };
  }
  function freshCurrent(index) {
    return { levels: [0, 0, 0], stockLeft: roundAt(index).stock,
             open: [false, false, false], overflow: 0, elapsed: 0 };
  }
  function start() {
    return { round: 0, status: "ready", results: [], total: 0,
             current: freshCurrent(0) };
  }
  function begin(state) {
    if (state.status !== "ready") return { state, reason: "refused" };
    return { state: { ...state, status: "running",
                      current: freshCurrent(state.round) },
             reason: "begun" };
  }
  function toggle(state, cup) {
    if (state.status !== "running") return { state, reason: "refused" };
    if (!Number.isInteger(cup) || cup < 0 || cup > 2)
      return { state, reason: "refused" };
    const open = [...state.current.open];
    if (!open[cup] && open.filter(Boolean).length >= MAX_OPEN)
      return { state, reason: "full" };
    open[cup] = !open[cup];
    return { state: { ...state, current: { ...state.current, open } },
             reason: open[cup] ? "opened" : "closed" };
  }
  function closeRound(state, reason) {
    const c = state.current;
    const scored = scoreRound(state.round, c.levels, c.overflow);
    const result = { round: state.round,
      levels: c.levels.map((x) => Math.round(x * 10) / 10),
      overflow: Math.round(c.overflow * 10) / 10, ...scored };
    const results = [...state.results, result];
    const last = state.round === ROUNDS.length - 1;
    return { state: { round: state.round,
                      status: last ? "finished" : "between",
                      results,
                      total: results.reduce((s, x) => s + x.points, 0),
                      current: { ...c, open: [false, false, false] } },
             reason, result };
  }
  // Le flux total est constant : il se divise à parts égales
  // entre les vannes ouvertes.
  function tick(state, dt) {
    if (state.status !== "running") return { state, reason: "refused" };
    if (!Number.isFinite(dt) || dt <= 0 || dt > 1)
      return { state, reason: "refused" };
    const c = state.current;
    const openCount = c.open.filter(Boolean).length;
    const elapsed = c.elapsed + dt;
    if (!openCount || c.stockLeft <= 0)
      return { state: { ...state, current: { ...c, elapsed } },
               reason: "ticked" };
    const flow = Math.min(FLOW_PER_SEC * dt, c.stockLeft);
    const each = flow / openCount;
    const levels = [...c.levels];
    let overflow = c.overflow;
    c.open.forEach((isOpen, i) => {
      if (!isOpen) return;
      const room = Math.max(0, CAPACITY - levels[i]);
      const kept = Math.min(each, room);
      levels[i] += kept;
      overflow += each - kept;
    });
    const next = { ...state, current: { levels,
      stockLeft: c.stockLeft - flow, open: [...c.open],
      overflow, elapsed } };
    if (next.current.stockLeft <= 0.000001)
      return closeRound(next, "empty");
    return { state: next, reason: "ticked" };
  }
  function finish(state) {
    if (state.status !== "running") return { state, reason: "refused" };
    return closeRound(state, "validated");
  }
  function next(state) {
    if (state.status !== "between") return { state, reason: "refused" };
    const round = state.round + 1;
    return { state: { ...state, round, status: "ready",
                      current: freshCurrent(round) },
             reason: "next" };
  }
  function undo(state) {
    if (!state.results.length || state.status === "running") return state;
    const results = state.results.slice(0, -1);
    return { round: results.length, status: "ready", results,
             total: results.reduce((s, x) => s + x.points, 0),
             current: freshCurrent(results.length) };
  }
  function verdict(state) {
    if (state.status !== "finished") return null;
    const best = state.results.reduce(
      (a, b) => (b.points > a.points ? b : a));
    return { won: state.total >= WIN_POINTS, total: state.total,
             maxTotal: ROUNDS.length * 1000, best };
  }
  return { ROUNDS, WIN_POINTS, FLOW_PER_SEC, MAX_OPEN, CAPACITY,
           fogOn, isInteractiveTarget, cupPoints, scoreRound,
           start, begin, toggle, tick, finish, next, undo, verdict };
});
