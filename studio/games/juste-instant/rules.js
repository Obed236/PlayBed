(function (root, factory) {
  "use strict";
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  root.JusteInstantRules = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Six niveaux originaux : un curseur visible oscille de 0 à 100, le joueur
  // l'arrête dans la zone cible. Trois arrêts dans la zone valident un niveau.
  // Centres et largeurs fixes et déterministes, zone qui se resserre.
  const levels = [
    { title: "Premier balancier", width: 26, need: 3, centers: [50, 35, 65, 45, 58, 40, 62, 50, 55] },
    { title: "Marée montante", width: 22, need: 3, centers: [42, 63, 30, 55, 70, 38, 60, 47, 66] },
    { title: "Aiguille du quai", width: 18, need: 3, centers: [58, 33, 72, 46, 64, 28, 52, 68, 41] },
    { title: "Balancier du phare", width: 15, need: 3, centers: [47, 69, 31, 60, 38, 74, 53, 44, 66] },
    { title: "Fil de l'horizon", width: 12, need: 3, centers: [62, 36, 78, 49, 57, 26, 71, 43, 65] },
    { title: "Instant parfait", width: 10, need: 3, centers: [54, 29, 81, 44, 68, 35, 76, 51, 60] }
  ];
  function centerAt(level, attempt) {
    return level.centers[attempt % level.centers.length];
  }
  function zone(level, attempt) {
    const center = centerAt(level, attempt);
    return { center, from: center - level.width / 2, to: center + level.width / 2 };
  }
  // Position triangulaire 0 → 100 → 0 sur une période complète (aller-retour).
  function positionAt(elapsedMs, periodMs) {
    if (!(periodMs > 0)) return 0;
    const phase = ((elapsedMs % periodMs) + periodMs) % periodMs / periodMs;
    return phase < 0.5 ? phase * 200 : (1 - phase) * 200;
  }
  function inZone(level, attempt, position) {
    const z = zone(level, attempt);
    return position >= z.from && position <= z.to;
  }
  function distance(level, attempt, position) {
    return Math.abs(position - centerAt(level, attempt));
  }
  function verdict(level, attempt, position) {
    if (inZone(level, attempt, position)) {
      return distance(level, attempt, position) <= level.width / 6 ? "parfait" : "dans-la-zone";
    }
    return position < zone(level, attempt).from ? "trop-tot" : "trop-tard";
  }
  return { levels, centerAt, zone, positionAt, inZone, distance, verdict };
});
