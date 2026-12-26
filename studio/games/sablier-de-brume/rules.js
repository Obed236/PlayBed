(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Sablier = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Sablier de brume : estimer une durée cible au jugé. Le sable
  // coule à vue pendant une fraction de la manche, puis la brume
  // voile le sablier : il faut arrêter à l'instinct, au plus près
  // de la cible. Huit manches, voile de plus en plus précoce.
  const ROUNDS = [
    { name: "Première brume", targetMs: 1800, veilRatio: 0.55 },
    { name: "Sable clair", targetMs: 2600, veilRatio: 0.50 },
    { name: "Nappe basse", targetMs: 3400, veilRatio: 0.45 },
    { name: "Retour de brume", targetMs: 2200, veilRatio: 0.40 },
    { name: "Longue coulée", targetMs: 4200, veilRatio: 0.35 },
    { name: "Voile épais", targetMs: 3000, veilRatio: 0.30 },
    { name: "Grande marée de sable", targetMs: 5000, veilRatio: 0.25 },
    { name: "Dernière lueur", targetMs: 3800, veilRatio: 0.20 }
  ];
  const WIN_POINTS = 5600; // sur 8 000 : précision moyenne ≈ 10 %
  function roundAt(index) {
    if (!Number.isInteger(index) || !ROUNDS[index])
      throw new RangeError("Manche inconnue");
    return ROUNDS[index];
  }
  function veilMs(index) {
    const r = roundAt(index);
    return Math.round(r.targetMs * r.veilRatio);
  }
  // Au-delà, la manche est arrêtée d'office (temps écoulé).
  function maxMs(index) { return Math.round(roundAt(index).targetMs * 1.8); }
  function grade(errorMs, targetMs) {
    const ratio = Math.abs(errorMs) / targetMs;
    if (ratio <= 0.02) return "parfait";
    if (ratio <= 0.05) return "excellent";
    if (ratio <= 0.10) return "bien";
    if (ratio <= 0.18) return "proche";
    return "loin";
  }
  function pointsFor(errorMs, targetMs) {
    const ratio = Math.abs(errorMs) / targetMs;
    return Math.max(0, Math.round(1000 * (1 - ratio * 3)));
  }
  function start() {
    return { round: 0, status: "ready", results: [], total: 0 };
  }
  function begin(state) {
    if (state.status !== "ready") return { state, reason: "refused" };
    return { state: { ...state, status: "running" }, reason: "begun" };
  }
  // Arrêt du sablier : elapsedMs mesuré par l'interface (horloge
  // monotone). Un dépassement du plafond vaut temps écoulé.
  function stop(state, elapsedMs) {
    if (state.status !== "running") return { state, reason: "refused" };
    if (!Number.isFinite(elapsedMs) || elapsedMs < 0)
      return { state, reason: "refused" };
    const r = roundAt(state.round);
    const cap = maxMs(state.round);
    const timedOut = elapsedMs >= cap;
    const measured = Math.min(Math.round(elapsedMs), cap);
    const errorMs = measured - r.targetMs;
    const result = {
      round: state.round, targetMs: r.targetMs, measuredMs: measured,
      errorMs, grade: grade(errorMs, r.targetMs),
      points: pointsFor(errorMs, r.targetMs), timedOut
    };
    const results = [...state.results, result];
    const total = results.reduce((sum, x) => sum + x.points, 0);
    const last = state.round === ROUNDS.length - 1;
    return {
      state: { round: state.round, status: last ? "finished" : "between",
               results, total },
      reason: timedOut ? "timeout" : "stopped", result
    };
  }
  function next(state) {
    if (state.status !== "between") return { state, reason: "refused" };
    return { state: { ...state, round: state.round + 1, status: "ready" },
             reason: "next" };
  }
  // Annuler la dernière manche jouée pour la retenter.
  function undo(state) {
    if (!state.results.length || state.status === "running") return state;
    const results = state.results.slice(0, -1);
    return {
      round: results.length, status: "ready", results,
      total: results.reduce((sum, x) => sum + x.points, 0)
    };
  }
  function verdict(state) {
    if (state.status !== "finished") return null;
    const best = state.results.reduce(
      (a, b) => (Math.abs(b.errorMs) < Math.abs(a.errorMs) ? b : a));
    return { won: state.total >= WIN_POINTS, total: state.total,
             maxTotal: ROUNDS.length * 1000, best };
  }
  return { ROUNDS, WIN_POINTS, veilMs, maxMs, grade, pointsFor,
           start, begin, stop, next, undo, verdict };
});
